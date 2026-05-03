"""
Core analysis orchestration for FLoRa JSON exports.

This module intentionally mirrors the ns-3 LoRa analysis framework API so that
the same plot set (and naming) can be produced for fair, side-by-side comparison.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List
import pandas as pd

from .config import Config, Scenario, Profile
from .loaders import BaseLoader, CollisionLoader, CaptureLoader, AdroptLoader
from .loaders.common import detect_scenario
from .metrics.common import add_common_metrics, create_summary_table
from .metrics.collision import compute_collision_metrics, compute_capture_efficiency
from .metrics.capture import compute_capture_metrics, compute_dominance
from .plots import heatmaps, lineplots, distributions
from .tools.packet_loss_breakdown import generate_loss_breakdown
from .exporters.csv_export import export_summary_csv, export_detailed_csv
from .exporters.markdown_export import export_markdown_report


def analyze(
    input_path: str,
    scenario: str = "auto",
    output: str = "plots",
    profile: str = "standard",
    ini_path: str | None = None,
    **kwargs,
) -> Dict:
    """
    Main analysis entry point.

    Parameters
    ----------
    input_path : str
        Path to FLoRa JSON export directory.
    scenario : str
        'base', 'collision', 'capture', or 'auto' (auto-detect).
    output : str
        Output directory for plots and CSVs.
    profile : str
        'minimal', 'standard', or 'full'.
    ini_path : str, optional
        Optional OMNeT++ .ini path to extract propagation parameters (gamma, d0, PL(d0), etc.)
    kwargs : dict
        Additional Config options.

    Returns
    -------
    dict
        Analysis results, including generated file paths.
    """
    input_p = Path(input_path)

    # Auto-detect scenario if requested
    if scenario == "auto":
        detected = detect_scenario(input_p)
        if detected:
            print(f"[AUTO] Detected scenario type: {detected}")
            scenario = detected
        else:
            print("[AUTO] Could not detect scenario type, defaulting to 'base'")
            scenario = "base"

    config = Config(
        input_path=input_p,
        output_path=Path(output),
        ini_path=Path(ini_path).expanduser().resolve() if ini_path else None,
        scenario=Scenario[scenario.upper()],
        profile=Profile[profile.upper()],
        **kwargs,
    )

    return run_analysis(config)


def run_analysis(config: Config) -> Dict:
    """Run analysis with the given configuration."""
    print(f"\n{'='*60}")
    print("FLoRa Analysis Framework")
    print(f"{'='*60}")
    print(f"Scenario: {config.scenario.name}")
    print(f"Input: {config.input_path}")
    print(f"Output: {config.output_path}")
    print(f"Profile: {config.profile.name}")
    if config.ini_path:
        print(f"INI: {config.ini_path}")
    print(f"{'='*60}\n")

    if config.scenario == Scenario.BASE:
        return _analyze_base(config)
    if config.scenario == Scenario.COLLISION:
        return _analyze_collision(config)
    if config.scenario == Scenario.CAPTURE:
        return _analyze_capture(config)
    if config.scenario == Scenario.ADROPT:
        return _analyze_adropt(config)

    raise ValueError(f"Unknown scenario: {config.scenario}")


def _analyze_base(config: Config) -> Dict:
    print("Loading BASE scenario data...")

    loader = BaseLoader(config.input_path, recursive=config.recursive, sent_packets=config.sent_packets)
    df = loader.load(model_filter=config.model_filter, sf_filter=config.sf_filter, tp_filter=config.tp_filter)

    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}

    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")

    df = add_common_metrics(df, payload_bytes=config.payload_bytes)

    config.output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'scenario': 'base',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'files': [],
    }

    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nProcessing model: {model}")

        files = _generate_base_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)

        # Exports
        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf')
        export_summary_csv(model_df, model_dir / 'summary_by_tp.csv', group_by='tp')
        export_detailed_csv(model_df, model_dir / 'detailed.csv')

        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='base',
            metadata={'model': model, 'ini_path': str(config.ini_path) if config.ini_path else None},
            include_plots=True,
            plots_dir=model_dir,
        )


    # Loss breakdown parity (ns-3 style filenames) - one folder per analysis run
    lb_dir = config.output_path / "loss_breakdown"
    try:
        rc = generate_loss_breakdown(config.input_path, lb_dir, debug=False)
        if rc == 0:
            for fn in ["loss_breakdown_absolute.png", "loss_breakdown_percent.png", "loss_waterfall.png", "loss_by_layer.png", "loss_breakdown.csv"]:
                p = lb_dir / fn
                if p.exists():
                    results["files"].append(p)
    except Exception as e:
        print(f"[warn] Loss breakdown skipped: {e}")

    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}\n")
    return results


def _analyze_collision(config: Config) -> Dict:
    print("Loading COLLISION scenario data...")

    loader = CollisionLoader(config.input_path, recursive=config.recursive, sent_packets=config.sent_packets)
    df = loader.load(ed2_config=config.ed2_config, model_filter=config.model_filter, sf_filter=config.sf_filter, tp_filter=config.tp_filter, pathloss_kwargs=config.pathloss_params)

    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}

    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")

    df = add_common_metrics(df, payload_bytes=config.payload_bytes)
    df = compute_collision_metrics(df)

    config.output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'scenario': 'collision',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'capture_efficiency': compute_capture_efficiency(df),
        'files': [],
    }

    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nProcessing model: {model}")

        files = _generate_collision_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)

        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf',
                          metrics=['der', 'plr', 'collision_rate', 'total_collisions'])
        export_detailed_csv(model_df, model_dir / 'detailed.csv')

        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='collision',
            metadata={
                'model': model,
                'ed2_distance': config.ed2_distance,
                'ini_path': str(config.ini_path) if config.ini_path else None,
                'layering': 'phy_/mac_/ns_/app_',
            },
            include_plots=True,
            plots_dir=model_dir,
        )


    # Loss breakdown parity (ns-3 style filenames) - one folder per analysis run
    lb_dir = config.output_path / "loss_breakdown"
    try:
        rc = generate_loss_breakdown(config.input_path, lb_dir, debug=False)
        if rc == 0:
            for fn in ["loss_breakdown_absolute.png", "loss_breakdown_percent.png", "loss_waterfall.png", "loss_by_layer.png", "loss_breakdown.csv"]:
                p = lb_dir / fn
                if p.exists():
                    results["files"].append(p)
    except Exception as e:
        print(f"[warn] Loss breakdown skipped: {e}")

    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}\n")
    return results


def _analyze_capture(config: Config) -> Dict:
    print("Loading CAPTURE scenario data...")

    loader = CaptureLoader(config.input_path, recursive=config.recursive, sent_packets=config.sent_packets)
    df = loader.load(ed2_config=config.ed2_config, model_filter=config.model_filter, sf_filter=config.sf_filter, tp_filter=config.tp_filter, pathloss_kwargs=config.pathloss_params)

    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}

    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")

    df = add_common_metrics(df, payload_bytes=config.payload_bytes)
    df = compute_capture_metrics(df)
    dominance_stats = compute_dominance(df)

    config.output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'scenario': 'capture',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'dominance': dominance_stats,
        'files': [],
    }

    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nProcessing model: {model}")

        files = _generate_capture_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)

        print(f"[DEBUG] Capture export: model_df has {len(model_df)} rows, columns: {list(model_df.columns)}")
        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf')
        export_detailed_csv(model_df, model_dir / 'detailed.csv')

        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='capture',
            metadata={
                'model': model,
                'ed2_distance': config.ed2_distance,
                'ed2_sf': config.ed2_sf,
                'ed2_tp': config.ed2_tp,
                'ini_path': str(config.ini_path) if config.ini_path else None,
                'layering': 'phy_/mac_/ns_/app_',
            },
            include_plots=True,
            plots_dir=model_dir,
        )


    # Loss breakdown parity (ns-3 style filenames) - one folder per analysis run
    lb_dir = config.output_path / "loss_breakdown"
    try:
        rc = generate_loss_breakdown(config.input_path, lb_dir, debug=False)
        if rc == 0:
            for fn in ["loss_breakdown_absolute.png", "loss_breakdown_percent.png", "loss_waterfall.png", "loss_by_layer.png", "loss_breakdown.csv"]:
                p = lb_dir / fn
                if p.exists():
                    results["files"].append(p)
    except Exception as e:
        print(f"[warn] Loss breakdown skipped: {e}")

    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}\n")
    return results


def _generate_base_plots(df: pd.DataFrame, output_dir: Path,
                         model: str, profile: Profile) -> List[str]:
    files: List[str] = []

    f = heatmaps.plot_der_heatmap(df, output_dir / "der_heatmap.png",
                                  title=f"DER Heatmap - {model}")
    if f: files.append(str(f))

    f = lineplots.plot_der_vs_distance(df, output_dir / "der_vs_distance.png",
                                       title=f"DER vs Distance - {model}")
    if f: files.append(str(f))

    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_rssi_heatmap(df, output_dir / "rssi_heatmap.png",
                                       title=f"RSSI Heatmap - {model}")
        if f: files.append(str(f))

        f = heatmaps.plot_snr_heatmap(df, output_dir / "snr_heatmap.png",
                                      title=f"SNR Heatmap - {model}")
        if f: files.append(str(f))

        f = lineplots.plot_rssi_vs_distance(df, output_dir / "rssi_vs_distance.png",
                                            title=f"RSSI vs Distance - {model}")
        if f: files.append(str(f))

        f = lineplots.plot_snr_vs_distance(df, output_dir / "snr_vs_distance.png",
                                           title=f"SNR vs Distance - {model}")
        if f: files.append(str(f))

    if profile == Profile.FULL:
        f = distributions.plot_rssi_distribution(df, output_dir / "rssi_distribution.png",
                                                 title=f"RSSI Distribution - {model}")
        if f: files.append(str(f))

        f = distributions.plot_snr_distribution(df, output_dir / "snr_distribution.png",
                                                title=f"SNR Distribution - {model}")
        if f: files.append(str(f))

        f = distributions.plot_der_distribution(df, output_dir / "der_distribution.png",
                                                title=f"DER Distribution - {model}")
        if f: files.append(str(f))

        for tp in sorted(df['tp'].dropna().unique()):
            tp_dir = output_dir / f"tp{int(tp)}"
            tp_dir.mkdir(exist_ok=True)

            f = heatmaps.plot_der_heatmap(df, tp_dir / "der_heatmap.png",
                                          title=f"DER - {model} TP={int(tp)}dBm", tp_filter=int(tp))
            if f: files.append(str(f))

    return files


def _generate_collision_plots(df: pd.DataFrame, output_dir: Path,
                              model: str, profile: Profile) -> List[str]:
    files: List[str] = []

    f = lineplots.plot_collision_vs_distance(df, output_dir / "collision_vs_distance.png",
                                             title=f"Collision Analysis - {model}", ed2_distance=float(df['d2'].iloc[0]) if 'd2' in df.columns and len(df) else 3000.0)
    if f: files.append(str(f))

    f = distributions.plot_outcome_distribution(df, output_dir / "outcome_distribution.png",
                                                title=f"Collision Outcomes - {model}")
    if f: files.append(str(f))

    f = lineplots.plot_theoretical_vs_actual(df, output_dir / "theoretical_vs_actual.png",
                                             title=f"Theoretical vs Actual - {model}", ed2_distance=float(df['d2'].iloc[0]) if 'd2' in df.columns and len(df) else 3000.0)
    if f: files.append(str(f))

    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_collision_heatmap(df, output_dir / "collision_heatmap.png",
                                            title=f"Collision Rate - {model}")
        if f: files.append(str(f))

        f = distributions.plot_delta_rssi_histogram(df, output_dir / "delta_rssi_histogram.png",
                                                    title=f"ΔRSSI Distribution - {model}")
        if f: files.append(str(f))

        f = heatmaps.plot_outcome_heatmap(df, output_dir / "outcome_heatmap.png",
                                          title=f"Outcome Heatmap - {model}")
        if f: files.append(str(f))

    if profile == Profile.FULL:
        # ns-3 parity: capture vs ΔRSSI is parameterized only by the ΔRSSI axis
        # (actual or predicted). It does not require ED2 distance.
        f = lineplots.plot_capture_vs_delta_rssi(
            df,
            output_dir / "capture_vs_delta_rssi.png",
            title=f"Capture vs ΔRSSI - {model}",
        )
        if f: files.append(str(f))

    return files


def _generate_capture_plots(df: pd.DataFrame, output_dir: Path,
                            model: str, profile: Profile) -> List[str]:
    files: List[str] = []

    # ns-3 parity: capture vs ΔRSSI does not require ED2 distance.
    f = lineplots.plot_capture_vs_delta_rssi(
        df,
        output_dir / "capture_vs_delta_rssi.png",
        title=f"Capture vs ΔRSSI - {model}",
    )
    if f: files.append(str(f))

    f = distributions.plot_outcome_distribution(df, output_dir / "outcome_distribution.png",
                                                title=f"Capture Outcomes - {model}")
    if f: files.append(str(f))

    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_dominance_heatmap(df, output_dir / "dominance_heatmap.png",
                                            title=f"Dominance Regions - {model}")
        if f: files.append(str(f))

        f = distributions.plot_delta_rssi_histogram(df, output_dir / "delta_rssi_histogram.png",
                                                    title=f"ΔRSSI Distribution - {model}")
        if f: files.append(str(f))

    if profile == Profile.FULL:
        f = lineplots.plot_der_vs_distance(df, output_dir / "der_vs_distance.png",
                                           title=f"DER vs Distance - {model}")
        if f: files.append(str(f))

    return files


# =============================================================================
# ADROPT SCENARIO (mirrors ns-3 lora_analysis _analyze_adropt)
# =============================================================================

def _analyze_adropt(config: Config) -> Dict:
    """Analyze ADRopt scenario (N EDs, K GWs, optional inter-packet FEC)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    print("Loading ADROPT scenario data...")
    loader = AdroptLoader(config.input_path)
    df = loader.load()

    if df.empty:
        print("[ERROR] No data loaded")
        return {"error": "No data loaded"}

    print(f"Loaded {len(df)} rows")
    print(f"Summary: {loader.summary()}")
    config.output_path.mkdir(parents=True, exist_ok=True)

    files: List[str] = []

    # ------------------------------------------------------------------ helpers
    def savefig(fig, name: str) -> str:
        path = config.output_path / name
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        files.append(str(path))
        return str(path)

    def pivot_mean(df_sub: pd.DataFrame, index: str, columns: str, values: str):
        return df_sub.pivot_table(index=index, columns=columns, values=values, aggfunc="mean")

    has_fec_col = "fec" in df.columns
    has_fec_recovered = "fec_recovered" in df.columns
    has_der_extr = "der_extr" in df.columns
    has_der_err = "der_err" in df.columns
    has_sim_hours = "simHours" in df.columns

    gateways = sorted(df["nGateways"].dropna().unique()) if "nGateways" in df.columns else []
    sim_hours_vals = sorted(df["simHours"].dropna().unique()) if has_sim_hours else []
    per_max_vals = sorted(df["perMax"].dropna().unique()) if "perMax" in df.columns else []
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    # ------------------------------------------------------------------ Plot 1: PLR vs nGateways (no-FEC)
    df_nofec = df[~df["fec"]] if has_fec_col else df
    if not df_nofec.empty and "plr" in df_nofec.columns and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        if has_sim_hours and len(sim_hours_vals) > 1:
            for i, sh in enumerate(sim_hours_vals):
                sub = df_nofec[df_nofec["simHours"] == sh].groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
                if sub.empty:
                    continue
                ax.plot(sub["nGateways"], sub["plr"] * 100, marker="o",
                        color=colors[i % len(colors)], label=f"simHours={int(sh)}")
        else:
            grp = df_nofec.groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
            ax.plot(grp["nGateways"], grp["plr"] * 100, marker="o", color=colors[0])
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title("PLR vs Gateways (ADRopt, no FEC)")
        if has_sim_hours and len(sim_hours_vals) > 1:
            ax.legend(title="Sim Duration")
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "plr_vs_gateways.png")

    # ------------------------------------------------------------------ Plot 2: DER_extr vs nGateways (FEC on vs off)
    if has_fec_col and has_der_extr and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
            sub_fec = df[df["fec"] == fec_val]
            grp = (
                sub_fec.groupby("nGateways")["der_extr"]
                .mean()
                .reset_index()
                .sort_values("nGateways")
            )
            if grp.empty:
                continue
            ax.plot(grp["nGateways"], grp["der_extr"] * 100, marker="s",
                    linestyle=ls, label=label_suffix)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Data Extraction Rate (%)")
        ax.set_title("DER_extr vs Gateways — FEC on vs off (ADRopt)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 105)
        savefig(fig, "der_extr_vs_gateways_fec_comparison.png")

    # ------------------------------------------------------------------ Plot 3: DER_err vs nGateways (FEC on vs off)
    if has_fec_col and has_der_err and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
            sub_fec = df[df["fec"] == fec_val]
            grp = (
                sub_fec.groupby("nGateways")["der_err"]
                .mean()
                .reset_index()
                .sort_values("nGateways")
            )
            if grp.empty:
                continue
            ax.plot(grp["nGateways"], grp["der_err"] * 100, marker="^",
                    linestyle=ls, label=label_suffix)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Data Error Rate (%)")
        ax.set_title("DER_err vs Gateways — FEC on vs off (ADRopt)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "der_err_vs_gateways_fec_comparison.png")

    # ------------------------------------------------------------------ Plot 4: Heatmap PLR (perMax x nGateways, no FEC)
    if not df_nofec.empty and "plr" in df_nofec.columns and len(per_max_vals) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_nofec, "perMax", "nGateways", "plr") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn_r",
                           vmin=0, vmax=100)
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([str(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([str(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("PER Target (perMax)")
            ax.set_title("PLR (%) — ADRopt, no FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.1f}", ha="center", va="center", fontsize=9)
            fig.colorbar(im, ax=ax, label="PLR (%)")
            savefig(fig, "heatmap_plr.png")
        except Exception as e:
            print(f"[adropt] PLR heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 5: Heatmap DER_extr (perMax x nGateways, with FEC)
    df_fec = df[df["fec"]] if has_fec_col else pd.DataFrame()
    if not df_fec.empty and has_der_extr and len(per_max_vals) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_fec, "perMax", "nGateways", "der_extr") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn",
                           vmin=0, vmax=max(piv.values.max(), 1))
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([str(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([str(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("PER Target (perMax)")
            ax.set_title("DER_extr (%) — ADRopt + FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.2f}", ha="center", va="center", fontsize=9)
            fig.colorbar(im, ax=ax, label="DER_extr (%)")
            savefig(fig, "heatmap_der_extr_fec.png")
        except Exception as e:
            print(f"[adropt] DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 6: Delta DER_extr heatmap (FEC - no FEC)
    if has_fec_col and has_der_extr and len(per_max_vals) > 1 and len(gateways) > 1:
        try:
            piv_fec = pivot_mean(df[df["fec"]], "perMax", "nGateways", "der_extr") * 100
            piv_nofec = pivot_mean(df[~df["fec"]], "perMax", "nGateways", "der_extr") * 100
            piv_delta = piv_fec.subtract(piv_nofec, fill_value=np.nan)

            finite_vals = piv_delta.values[np.isfinite(piv_delta.values)]
            vmax = np.max(np.abs(finite_vals)) if finite_vals.size else 1.0
            vmax = max(vmax, 1.0)

            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv_delta.values, aspect="auto", cmap="RdYlGn",
                           vmin=-vmax, vmax=vmax)
            ax.set_xticks(range(len(piv_delta.columns)))
            ax.set_xticklabels([str(c) for c in piv_delta.columns])
            ax.set_yticks(range(len(piv_delta.index)))
            ax.set_yticklabels([str(r) for r in piv_delta.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("PER Target (perMax)")
            ax.set_title("Delta DER_extr (%) — FEC minus no FEC")
            for r in range(len(piv_delta.index)):
                for c in range(len(piv_delta.columns)):
                    val = piv_delta.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:+.2f}", ha="center", va="center", fontsize=9)
            fig.colorbar(im, ax=ax, label="Delta DER_extr (%)")
            savefig(fig, "heatmap_delta_der_extr_fec_vs_nofec.png")
        except Exception as e:
            print(f"[adropt] Delta DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 7: PLR vs perMax (grouped by nGateways, no FEC)
    if not df_nofec.empty and len(per_max_vals) > 1 and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        for i, ngw in enumerate(gateways):
            sub = df_nofec[df_nofec["nGateways"] == ngw].groupby("perMax")["plr"].mean().reset_index().sort_values("perMax")
            if sub.empty:
                continue
            ax.plot(sub["perMax"], sub["plr"] * 100, marker="o",
                    color=colors[i % len(colors)], label=f"{int(ngw)} GW")
        ax.set_xlabel("PER Target (perMax)")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title("PLR vs PER Target — by Gateway Count (no FEC)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "plr_vs_permax.png")

    # ------------------------------------------------------------------ Plot 8 (standard+): FEC recovered vs PLR scatter
    if (config.profile in [Profile.STANDARD, Profile.FULL]
            and has_fec_col and has_fec_recovered
            and not df_fec.empty):
        fig, ax = plt.subplots(figsize=(7, 5))
        sc = ax.scatter(df_fec["plr"] * 100, df_fec["fec_recovered"],
                        c=df_fec["nGateways"].astype(float), cmap="viridis",
                        alpha=0.7, edgecolors="k", linewidths=0.4)
        fig.colorbar(sc, ax=ax, label="nGateways")
        ax.set_xlabel("Pre-FEC PLR (%)")
        ax.set_ylabel("FEC Recovered Packets")
        ax.set_title("FEC Recovery vs Pre-FEC PLR")
        ax.grid(True, alpha=0.3)
        savefig(fig, "fec_recovery_vs_plr.png")

    # ------------------------------------------------------------------ Plot 9 (full): Per-simHours breakdown
    if config.profile == Profile.FULL and has_sim_hours and len(sim_hours_vals) > 1:
        for sh in sim_hours_vals:
            sh_df = df[df["simHours"] == sh]
            if sh_df.empty:
                continue
            fig, axes = plt.subplots(1, 2, figsize=(12, 5))
            # Left: PLR by nGateways (FEC on/off)
            ax = axes[0]
            for fec_val, ls, lbl in [(False, "--", "no FEC"), (True, "-", "FEC")]:
                sub = sh_df[sh_df["fec"] == fec_val].groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
                if not sub.empty:
                    ax.plot(sub["nGateways"], sub["plr"] * 100, marker="o", linestyle=ls, label=lbl)
            ax.set_xlabel("nGateways")
            ax.set_ylabel("PLR (%)")
            ax.set_title(f"PLR — simHours={int(sh)}")
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.set_ylim(bottom=0)
            # Right: DER_extr by nGateways (FEC on/off)
            ax = axes[1]
            if has_der_extr:
                for fec_val, ls, lbl in [(False, "--", "no FEC"), (True, "-", "FEC")]:
                    sub = sh_df[sh_df["fec"] == fec_val].groupby("nGateways")["der_extr"].mean().reset_index().sort_values("nGateways")
                    if not sub.empty:
                        ax.plot(sub["nGateways"], sub["der_extr"] * 100, marker="s", linestyle=ls, label=lbl)
            ax.set_xlabel("nGateways")
            ax.set_ylabel("DER_extr (%)")
            ax.set_title(f"DER_extr — simHours={int(sh)}")
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 105)
            fig.tight_layout()
            savefig(fig, f"breakdown_simhours_{int(sh)}.png")

    # ------------------------------------------------------------------ CSV export
    csv_path = config.output_path / "adropt_analysis.csv"
    df.to_csv(csv_path, index=False)
    files.append(str(csv_path))

    # Markdown summary
    md_path = config.output_path / "adropt_report.md"
    _write_adropt_markdown(df, md_path, loader.summary())
    files.append(str(md_path))

    print(f"\n{'='*60}")
    print(f"ADRopt analysis complete! Generated {len(files)} files")
    print(f"Output directory: {config.output_path}")
    print(f"{'='*60}")

    return {
        "scenario": "adropt",
        "rows": len(df),
        "models": ["ADRopt"],
        "summary": loader.summary(),
        "files": files,
    }


def _write_adropt_markdown(df: pd.DataFrame, path: Path, summary: dict) -> None:
    """Write a markdown report summarizing ADRopt results."""
    lines = [
        "# ADRopt Analysis Report",
        "",
        "## Summary",
        "",
        f"- **Rows**: {summary.get('rows', len(df))}",
        f"- **Gateways**: {summary.get('gateways', [])}",
        f"- **Sim Hours**: {summary.get('simHours', [])}",
        f"- **PER Targets**: {summary.get('perMax', [])}",
        f"- **FEC Modes**: {summary.get('fec_modes', [])}",
        "",
        "## PLR Summary (by nGateways, no FEC)",
        "",
    ]

    if "fec" in df.columns:
        df_nofec = df[~df["fec"]]
    else:
        df_nofec = df

    if not df_nofec.empty and "nGateways" in df_nofec.columns:
        grp = df_nofec.groupby("nGateways").agg(
            plr_mean=("plr", "mean"),
            plr_std=("plr", "std"),
            mac_sent=("mac_sent", "sum"),
            mac_received=("mac_received", "sum"),
        ).reset_index()
        lines.append("| nGateways | PLR Mean (%) | PLR Std (%) | Total Sent | Total Received |")
        lines.append("|-----------|-------------|------------|-----------|---------------|")
        for _, row in grp.iterrows():
            lines.append(
                f"| {int(row['nGateways'])} | {row['plr_mean']*100:.2f} | "
                f"{row['plr_std']*100:.2f} | {int(row['mac_sent'])} | {int(row['mac_received'])} |"
            )
        lines.append("")

    if "fec" in df.columns and "der_extr" in df.columns:
        lines.append("## DER_extr Summary (FEC on vs off)")
        lines.append("")
        lines.append("| FEC | nGateways | DER_extr Mean (%) |")
        lines.append("|-----|-----------|------------------|")
        grp = df.groupby(["fec", "nGateways"])["der_extr"].mean().reset_index()
        for _, row in grp.iterrows():
            lines.append(f"| {row['fec']} | {int(row['nGateways'])} | {row['der_extr']*100:.2f} |")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
