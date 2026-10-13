"""
Core analysis orchestration for FLoRa JSON exports.

This module intentionally mirrors the ns-3 LoRa analysis framework API so that
the same plot set (and naming) can be produced for fair, side-by-side comparison.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List
import pandas as pd

from .config import Config, Scenario, Profile, TOA_MS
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

    # Default output: plots/<input_dir_name>/ so core and paper_plots share one folder
    output_p = Path(output)
    if output == "plots":
        output_p = output_p / input_p.resolve().name

    config = Config(
        input_path=input_p,
        output_path=output_p,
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
    if config.scenario == Scenario.ADRTTN:
        return _analyze_adropt(config)
    if config.scenario == Scenario.NED:
        return _analyze_ned(config)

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
                                  title=f"DER_extr Heatmap - {model}")
    if f: files.append(str(f))

    f = lineplots.plot_der_vs_distance(df, output_dir / "der_vs_distance.png",
                                       title=f"DER_extr vs Distance - {model}")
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
                                                title=f"DER_extr Distribution - {model}")
        if f: files.append(str(f))

        for tp in sorted(df['tp'].dropna().unique()):
            tp_dir = output_dir / f"tp{int(tp)}"
            tp_dir.mkdir(exist_ok=True)

            f = heatmaps.plot_der_heatmap(df, tp_dir / "der_heatmap.png",
                                          title=f"DER_extr - {model} TP={int(tp)}dBm", tp_filter=int(tp))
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
                                           title=f"DER_extr vs Distance - {model}")
        if f: files.append(str(f))

    return files


# =============================================================================
# ADROPT SCENARIO (mirrors ns-3 lora_analysis _analyze_adropt)
# =============================================================================

def _analyze_ned(config: Config) -> Dict:
    """Analyze the multi-ED scaling sweep: DER / extraction rate vs nED.

    The ADROPT analyzer groups by (snr, nGateways, adr, fec) only, so on a sweep
    that also varies the device count it BLENDS all nED values into one point.
    This routine instead puts the number of end devices (nED = nDevices) on the
    x-axis, so the scaling question — does adding contending EDs erode the
    extraction rate? — is visible. One figure per metric per SNR; lines split by
    (nGateways, adr_type, fec); means over repeats. Also writes ned_summary.csv.

    Loader-agnostic: works for both simulators (ns-3 SNR column 'meanSnrDb',
    FLoRa 'snrDb'); all other columns are already canonical (der_extr, der_err,
    fec bool, adr_type, nDevices, nGateways).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    def _plain_ticks(v, _pos):
        # Plain decimal log-axis labels (0.0001, 0.001, 0.01, ...) not 10^-n.
        if v <= 0:
            return "0"
        return f"{v:.10f}".rstrip("0").rstrip(".")

    print("Loading NED (multi-ED scaling) scenario data...")
    loader = AdroptLoader(config.input_path)
    df = loader.load()
    if df.empty:
        print("[ERROR] No data loaded")
        return {"error": "No data loaded"}

    # Conditioning axis: SNR when populated (fixed-SNR sweeps), else physical
    # distance (real-path-loss sweeps, where meanSnrDb/snrDb is empty). nED is
    # always the x-axis; this only decides what each curve is conditioned on.
    axis_col = axis_name = axis_unit = axis_tag = None
    for c in ("snrDb", "meanSnrDb", "snr"):
        if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any():
            axis_col, axis_name, axis_unit, axis_tag = c, "SNR", "dB", "snr"
            break
    if axis_col is None:
        for c in ("distance_m", "distance", "dist"):
            if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any():
                axis_col, axis_name, axis_unit, axis_tag = c, "distance", "m", "d"
                break
    if axis_col is None:
        df["__cond"] = 0.0
        axis_col, axis_name, axis_unit, axis_tag = "__cond", "condition", "", "c"
    df[axis_col] = pd.to_numeric(df[axis_col], errors="coerce")
    print(f"[ned] conditioning axis: {axis_name} ({axis_col})")

    if "adr_type" not in df.columns:
        df["adr_type"] = "adropt"
    if "fec" not in df.columns:
        df["fec"] = False
    if "nDevices" not in df.columns or df["nDevices"].nunique() < 2:
        print("[WARN] nDevices is missing or single-valued — this does not look "
              "like a multi-ED (nED) sweep; the DER-vs-nED plots will be degenerate.")

    ned_vals = sorted(df["nDevices"].dropna().unique().tolist()) if "nDevices" in df.columns else []
    print(f"Loaded {len(df)} rows; nED values: {ned_vals}")
    config.output_path.mkdir(parents=True, exist_ok=True)
    files: List[str] = []

    def savefig(fig, name: str) -> str:
        path = config.output_path / name
        fig.savefig(path, dpi=getattr(config, "dpi", 150), bbox_inches="tight")
        plt.close(fig)
        return str(path)

    keys = [axis_col, "nGateways", "adr_type", "fec", "nDevices"]
    metric_cols = [c for c in ("der_err", "der_extr") if c in df.columns]
    if not metric_cols:
        print("[ERROR] neither der_err nor der_extr present")
        return {"error": "no DER columns"}
    g = df.groupby(keys, as_index=False)[metric_cols].mean()

    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    # Distinct color per (GW, algorithm, FEC) curve so every legend entry is
    # separable even when only one GW is swept (color-by-GW alone collides when
    # GW is fixed). Algorithm also maps to linestyle (adropt solid / adrttn
    # dashed) and FEC to marker (^ on / o off) for redundancy. Stable across the
    # per-SNR / per-distance subplots.
    combos = sorted(
        g[["nGateways", "adr_type", "fec"]]
        .drop_duplicates().itertuples(index=False, name=None)
    )
    combo_color = {c: colors[i % len(colors)] for i, c in enumerate(combos)}

    # (metric, y-label, file stem, log-y?)  DER_extr is the extraction rate target.
    plot_specs = []
    if "der_err" in metric_cols:
        plot_specs.append(("der_err", "after-FEC DER_err", "der_err_vs_ned", True))
    if "der_extr" in metric_cols:
        plot_specs.append(("der_extr", "extraction rate (DER_extr)", "der_extr_vs_ned", False))

    for metric, ylab, fname, logy in plot_specs:
        for val in sorted(g[axis_col].dropna().unique()):
            sub = g[g[axis_col] == val]
            if sub.empty:
                continue
            fig, ax = plt.subplots(figsize=(8, 5))
            for (gw, adr, fec), s in sub.groupby(["nGateways", "adr_type", "fec"]):
                s = s.sort_values("nDevices")
                ls = "-" if str(adr) == "adropt" else "--"   # algorithm
                mk = "^" if fec else "o"                       # FEC on/off
                lbl = f"{int(gw)}GW {adr}{'+FEC' if fec else ''}"
                color = combo_color.get((gw, adr, fec), colors[0])
                y = s[metric].clip(lower=1e-5) if logy else s[metric] * 100
                ax.plot(s["nDevices"], y, marker=mk, linestyle=ls,
                        color=color, label=lbl, markersize=5)
            ax.set_xlabel("number of end devices (nED)")
            if logy:
                ax.axhline(0.01, ls=":", color="gray", alpha=0.6)
                ax.set_yscale("log")
                ax.set_ylim(1e-5, 1.2)
                ax.yaxis.set_major_formatter(FuncFormatter(_plain_ticks))
                ax.set_ylabel(ylab)
            else:
                ax.set_ylabel(ylab + " (%)")
                # Auto-zoom: keep 100% as the ceiling and pull the floor up to
                # just below the lowest curve, so sub-percent extraction deficits
                # are visible (a fixed 0-100% axis hides them). The truncated
                # axis is intentional here.
                lo = float((sub[metric] * 100.0).min())
                margin = max(0.05, (100.0 - lo) * 0.15)
                ax.set_ylim(max(0.0, lo - margin), 100.0 + margin)
            ax.set_title(f"{ylab} vs nED ({axis_name} {val:g} {axis_unit})".rstrip())
            ax.legend(fontsize=8, ncol=2)
            ax.grid(True, alpha=0.3, which="both")
            files.append(savefig(fig, f"{fname}_{axis_tag}{val:g}.png"))

    out = g.rename(columns={"nDevices": "nED", "adr_type": "adr"})
    csv_path = config.output_path / "ned_summary.csv"
    out.to_csv(csv_path, index=False)
    files.append(str(csv_path))
    print(f"[ned] {len(df)} rows -> {len(out)} grouped points; "
          f"wrote {len(files)} files to {config.output_path}")

    return {
        "scenario": config.scenario.name,
        "rows": len(df),
        "models": sorted(df["adr_type"].dropna().unique().tolist()) if "adr_type" in df.columns else [],
        "files": files,
    }


def _analyze_adropt(config: Config) -> Dict:
    """Analyze ADRopt scenario (N EDs, K GWs, optional inter-packet FEC)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import json
    import math
    import re

    print("Loading ADROPT scenario data...")
    loader = AdroptLoader(config.input_path)
    df = loader.load()

    if df.empty:
        print("[ERROR] No data loaded")
        return {"error": "No data loaded"}

    print(f"Loaded {len(df)} rows")
    print(f"Summary: {loader.summary()}")
    config.output_path.mkdir(parents=True, exist_ok=True)

    # T7: Warn about 1h simulations (ADR warm-up typically needs ~1h)
    if "simHours" in df.columns:
        short_runs = df[df["simHours"] <= 1]
        if not short_runs.empty:
            print("[WARN] Dataset includes simHours <= 1. "
                  "ADR convergence typically needs ~1h warm-up; these results may be unreliable.")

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

    def _extract_series_from_app_vectors(input_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Extract per-node ADR series and erasure bursts from *_app_vectors.json files."""
        app_files = sorted(input_path.glob("*_app_vectors.json"))
        if not app_files:
            app_files = sorted(input_path.rglob("*_app_vectors.json"))

        node_rows: List[dict] = []
        burst_rows: List[dict] = []
        node_re = re.compile(r"loRaNodes\[(\d+)\]\.app\[0\]")

        for app_file in app_files:
            try:
                with app_file.open("r", encoding="utf-8") as f:
                    payload = json.load(f)
            except Exception as e:
                print(f"[adropt] Failed reading {app_file.name}: {e}")
                continue

            if not isinstance(payload, dict):
                continue

            for run_data in payload.values():
                if not isinstance(run_data, dict):
                    continue

                itervars = run_data.get("itervars", {})
                vectors = run_data.get("vectors", [])
                if not isinstance(vectors, list) or not vectors:
                    continue

                try:
                    ngw = int(itervars.get("ngw", 0))
                except Exception:
                    ngw = 0

                try:
                    per_max = float(itervars.get("perMax", math.nan))
                except Exception:
                    per_max = math.nan

                try:
                    sim_hours = float(itervars.get("simHours", math.nan))
                except Exception:
                    sim_hours = math.nan

                fec_val = str(itervars.get("fec", "false")).lower() in ("true", "1")

                adr_method = str(itervars.get("adrMethod", "ADRopt")).strip()

                node_data: Dict[int, dict] = {}
                current_node: int | None = None

                for vec in vectors:
                    module = str(vec.get("module", ""))
                    name = str(vec.get("name", ""))
                    values = vec.get("value", [])
                    if not isinstance(values, list):
                        values = []

                    m = node_re.search(module)
                    if m:
                        current_node = int(m.group(1))
                        nd = node_data.setdefault(current_node, {
                            "sf": [],
                            "tp": [],
                            "nbtrans": [],
                            "rx_seq": [],
                            "snir": [],
                        })

                        if name == "SF Vector":
                            nd["sf"] = values
                        elif name == "TP Vector":
                            nd["tp"] = values
                        elif name == "NbTrans Vector":
                            nd["nbtrans"] = values
                        continue

                    if current_node is None or "networkServer.app[0]" not in module:
                        continue

                    nd = node_data.setdefault(current_node, {
                        "sf": [],
                        "tp": [],
                        "nbtrans": [],
                        "rx_seq": [],
                        "snir": [],
                    })

                    if name == "Received Sequence number":
                        nd["rx_seq"] = values
                    elif name == "Vector of SNIR per node":
                        nd["snir"] = values

                for node_id, nd in node_data.items():
                    sf_vals = [int(v) for v in nd["sf"] if isinstance(v, (int, float))]
                    tp_vals = [float(v) for v in nd["tp"] if isinstance(v, (int, float))]
                    nb_vals = [int(v) for v in nd["nbtrans"] if isinstance(v, (int, float))]
                    rx_seq = [int(v) for v in nd["rx_seq"] if isinstance(v, (int, float))]
                    snir_vals = [float(v) for v in nd["snir"] if isinstance(v, (int, float))]

                    sent = max(len(sf_vals), len(tp_vals), len(nb_vals), len(rx_seq))
                    if sent <= 0:
                        continue

                    rx_valid = [s for s in rx_seq if 0 <= s < sent]
                    received = len(rx_valid)
                    der = (received / sent) if sent > 0 else math.nan
                    fer = 1.0 - der if pd.notna(der) else math.nan

                    final_sf = sf_vals[-1] if sf_vals else math.nan
                    final_tp = tp_vals[-1] if tp_vals else math.nan
                    final_nb = nb_vals[-1] if nb_vals else 1
                    mean_snir = float(np.mean(snir_vals)) if snir_vals else math.nan

                    ref_toa = TOA_MS.get(7, 1)
                    if pd.notna(final_sf) and int(final_sf) in TOA_MS and final_nb > 0:
                        toa_norm = (TOA_MS[int(final_sf)] * float(final_nb)) / float(ref_toa)
                    else:
                        toa_norm = math.nan

                    node_rows.append({
                        "source_file": app_file.name,
                        "node_id": node_id,
                        "nGateways": ngw,
                        "perMax": per_max,
                        "simHours": sim_hours,
                        "fec": fec_val,
                        "adrMethod": adr_method,
                        "sent": sent,
                        "received": received,
                        "der": der,
                        "fer": fer,
                        "final_sf": final_sf,
                        "final_tp": final_tp,
                        "final_nbtrans": final_nb,
                        "mean_snir": mean_snir,
                        "toa_norm": toa_norm,
                    })

                    rx_set = set(rx_valid)
                    run_len = 0
                    for seq in range(sent):
                        if seq not in rx_set:
                            run_len += 1
                        elif run_len > 0:
                            burst_rows.append({
                                "source_file": app_file.name,
                                "node_id": node_id,
                                "nGateways": ngw,
                                "fec": fec_val,
                                "adrMethod": adr_method,
                                "final_sf": final_sf,
                                "final_tp": final_tp,
                                "burst_len": run_len,
                            })
                            run_len = 0
                    if run_len > 0:
                        burst_rows.append({
                            "source_file": app_file.name,
                            "node_id": node_id,
                            "nGateways": ngw,
                                "fec": fec_val,
                            "final_sf": final_sf,
                            "final_tp": final_tp,
                            "burst_len": run_len,
                        })

        return pd.DataFrame(node_rows), pd.DataFrame(burst_rows)

    has_fec_col = "fec" in df.columns
    has_fec_recovered = "fec_recovered" in df.columns
    has_der_extr = "der_extr" in df.columns
    has_der_err = "der_err" in df.columns
    has_sim_hours = "simHours" in df.columns

    # Scenario-aware label for plot titles (T2)
    scenario_label = "ADR-TTN" if config.scenario == Scenario.ADRTTN else "ADRopt"

    gateways = sorted(df["nGateways"].dropna().unique()) if "nGateways" in df.columns else []
    sim_hours_vals = sorted(df["simHours"].dropna().unique()) if has_sim_hours else []
    per_max_vals = sorted(df["perMax"].dropna().unique()) if "perMax" in df.columns else []
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    # ------------------------------------------------------------------ Plot 1: PLR vs nGateways (no-FEC)
    df_nofec = df[~df["fec"]] if has_fec_col else df
    if not df_nofec.empty and "plr" in df_nofec.columns and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(10, 6))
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
        fec_suffix = ", no FEC" if has_fec_col else ""
        ax.set_title(f"PLR vs Gateways ({scenario_label}{fec_suffix})")
        if has_sim_hours and len(sim_hours_vals) > 1:
            ax.legend(title="Sim Duration")
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "plr_vs_gateways.png")

    # ------------------------------------------------------------------ Plot 2: DER_extr vs nGateways (FEC on vs off, or single line)
    if has_der_extr and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(10, 6))
        if has_fec_col:
            for fec_val, ls, mk, label_suffix in [
                (False, "--", "o", "no FEC"),
                (True, "-", "^", "with FEC"),
            ]:
                sub_fec = df[df["fec"] == fec_val]
                grp = (
                    sub_fec.groupby("nGateways")["der_extr"]
                    .mean()
                    .reset_index()
                    .sort_values("nGateways")
                )
                if grp.empty:
                    continue
                ax.plot(grp["nGateways"], grp["der_extr"] * 100, marker=mk,
                        linestyle=ls, label=label_suffix, markersize=8, linewidth=2)
        else:
            grp = (
                df.groupby("nGateways")["der_extr"]
                .mean()
                .reset_index()
                .sort_values("nGateways")
            )
            if not grp.empty:
                ax.plot(grp["nGateways"], grp["der_extr"] * 100, marker="o", markersize=8, linewidth=2)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Data Delivery Rate (%)")
        ax.set_title(f"DER_extr vs Gateways — {scenario_label}")
        if has_fec_col:
            ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 105)
        savefig(fig, "der_extr_vs_gateways_fec_comparison.png")

    # ------------------------------------------------------------------ Plot 3: DER_err vs nGateways (FEC on vs off, or single line)
    if has_der_err and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(10, 6))
        if has_fec_col:
            for fec_val, ls, mk, label_suffix in [
                (False, "--", "o", "no FEC"),
                (True, "-", "^", "with FEC"),
            ]:
                sub_fec = df[df["fec"] == fec_val]
                grp = (
                    sub_fec.groupby("nGateways")["der_err"]
                    .mean()
                    .reset_index()
                    .sort_values("nGateways")
                )
                if grp.empty:
                    continue
                ax.plot(grp["nGateways"], grp["der_err"] * 100, marker=mk,
                        linestyle=ls, label=label_suffix, markersize=8, linewidth=2)
        else:
            grp = (
                df.groupby("nGateways")["der_err"]
                .mean()
                .reset_index()
                .sort_values("nGateways")
            )
            if not grp.empty:
                ax.plot(grp["nGateways"], grp["der_err"] * 100, marker="o", markersize=8, linewidth=2)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Data Error Rate (%)")
        ax.set_title(f"DER_err vs Gateways — {scenario_label}")
        if has_fec_col:
            ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "der_err_vs_gateways_fec_comparison.png")

    # ------------------------------------------------------------------ Plot 4: Heatmap PLR (nDevices x nGateways, no FEC)
    devices = sorted(df["nDevices"].dropna().unique()) if "nDevices" in df.columns else []
    if config.profile != Profile.ADROPT and not df_nofec.empty and "plr" in df_nofec.columns and len(devices) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_nofec, "nDevices", "nGateways", "plr")
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn_r",
                           vmin=0, vmax=max(piv.values.max(), 0.01))
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([int(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([int(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title(f"PLR (%) — {scenario_label}, no FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.4f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="PLR")
            savefig(fig, "heatmap_plr.png")
        except Exception as e:
            print(f"[adropt] PLR heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 5: Heatmap DER_extr (nDevices x nGateways, with FEC)
    df_fec = df[df["fec"]] if has_fec_col else pd.DataFrame()
    if config.profile != Profile.ADROPT and not df_fec.empty and has_der_extr and len(devices) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_fec, "nDevices", "nGateways", "der_extr")
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn",
                           vmin=0, vmax=1)
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([int(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([int(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title(f"DER_extr (%) — {scenario_label} + FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.4f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="DER_extr")
            savefig(fig, "heatmap_der_extr_fec.png")
        except Exception as e:
            print(f"[adropt] DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 6: Heatmap delta DER_extr (FEC - no FEC)
    if config.profile != Profile.ADROPT and has_fec_col and has_der_extr and len(devices) > 1 and len(gateways) > 1:
        try:
            piv_fec = pivot_mean(df[df["fec"]], "nDevices", "nGateways", "der_extr")
            piv_nofec = pivot_mean(df[~df["fec"]], "nDevices", "nGateways", "der_extr")
            piv_delta = piv_fec.subtract(piv_nofec, fill_value=np.nan)

            finite_vals = piv_delta.values[np.isfinite(piv_delta.values)]
            vmax = np.max(np.abs(finite_vals)) if finite_vals.size else 0.01
            vmax = max(vmax, 0.01)

            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv_delta.values, aspect="auto", cmap="RdYlGn",
                           vmin=-vmax, vmax=vmax)
            ax.set_xticks(range(len(piv_delta.columns)))
            ax.set_xticklabels([int(c) for c in piv_delta.columns])
            ax.set_yticks(range(len(piv_delta.index)))
            ax.set_yticklabels([int(r) for r in piv_delta.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title("Delta DER_extr — FEC minus no FEC")
            for r in range(len(piv_delta.index)):
                for c in range(len(piv_delta.columns)):
                    val = piv_delta.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:+.4f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="Delta DER_extr")
            savefig(fig, "heatmap_delta_der_extr_fec_vs_nofec.png")
        except Exception as e:
            print(f"[adropt] Delta DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 7 (standard+): FEC recovered vs PLR scatter
    if (config.profile in [Profile.STANDARD, Profile.FULL]
            and has_fec_col and has_fec_recovered
            and not df_fec.empty):
        fig, ax = plt.subplots(figsize=(7, 5))
        sc = ax.scatter(df_fec["plr"], df_fec["fec_recovered"],
                        c=df_fec["nGateways"].astype(float), cmap="viridis",
                        alpha=0.7, edgecolors="k", linewidths=0.4)
        fig.colorbar(sc, ax=ax, label="nGateways")
        ax.set_xlabel("Pre-FEC PLR")
        ax.set_ylabel("FEC Recovered Packets")
        ax.set_title("FEC Recovery vs Pre-FEC PLR")
        ax.grid(True, alpha=0.3)
        savefig(fig, "fec_recovery_vs_plr.png")

    # ------------------------------------------------------------------ Plot 8: DER_extr vs simHours (ADR convergence)
    has_simtime = has_sim_hours and len(sim_hours_vals) > 1
    if config.profile != Profile.ADROPT and has_simtime and has_der_extr:
        fig, ax = plt.subplots(figsize=(8, 5))
        fec_variants = [(False, "--", "no FEC"), (True, "-", "FEC")] if has_fec_col else [(None, "-", "")]
        for fec_val, ls, fec_label in fec_variants:
            df_sub = df[df["fec"] == fec_val] if fec_val is not None else df
            for i, ngw in enumerate(gateways):
                sub = df_sub[df_sub["nGateways"] == ngw]
                grp = (
                    sub.groupby("simHours")["der_extr"]
                    .mean()
                    .reset_index()
                    .sort_values("simHours")
                )
                if grp.empty:
                    continue
                lbl = f"{int(ngw)} GW" + (f" ({fec_label})" if fec_label else "")
                ax.plot(grp["simHours"], grp["der_extr"] * 100, marker="o",
                        linestyle=ls, color=colors[i % len(colors)], label=lbl)
        ax.set_xlabel("Simulation Time (hours)")
        ax.set_ylabel("Data Delivery Rate (%)")
        ax.set_title(f"DER_extr vs Simulation Time ({scenario_label} convergence)")
        ax.legend(title="Gateways / FEC", fontsize=8)
        ax.grid(True, alpha=0.3)
        savefig(fig, "der_extr_vs_simtime.png")

    # ------------------------------------------------------------------ Plot 9: PLR vs simHours grouped by nGateways
    if config.profile != Profile.ADROPT and has_simtime and "plr" in df.columns:
        fig, ax = plt.subplots(figsize=(8, 5))
        fec_variants = [(False, "--", "no FEC"), (True, "-", "FEC")] if has_fec_col else [(None, "-", "")]
        for fec_val, ls, fec_label in fec_variants:
            df_sub = df[df["fec"] == fec_val] if fec_val is not None else df
            for i, ngw in enumerate(gateways):
                sub = df_sub[df_sub["nGateways"] == ngw]
                grp = (
                    sub.groupby("simHours")["plr"]
                    .mean()
                    .reset_index()
                    .sort_values("simHours")
                )
                if grp.empty:
                    continue
                lbl = f"{int(ngw)} GW" + (f" ({fec_label})" if fec_label else "")
                ax.plot(grp["simHours"], grp["plr"] * 100, marker="s",
                        linestyle=ls, color=colors[i % len(colors)], label=lbl)
        ax.set_xlabel("Simulation Time (hours)")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title(f"PLR vs Simulation Time ({scenario_label} convergence)")
        ax.legend(title="Gateways / FEC", fontsize=8)
        ax.grid(True, alpha=0.3)
        savefig(fig, "plr_vs_simtime.png")

    # ------------------------------------------------------------------ Plot 10: DER_extr vs PERmax (threshold sensitivity)
    has_permax = "perMax" in df.columns and df["perMax"].nunique() > 1
    if config.profile != Profile.ADROPT and has_permax and has_der_extr:
        fig, ax = plt.subplots(figsize=(8, 5))
        if has_fec_col:
            for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
                sub_fec = df[df["fec"] == fec_val]
                grp = (
                    sub_fec.groupby("perMax")["der_extr"]
                    .mean()
                    .reset_index()
                    .sort_values("perMax")
                )
                if grp.empty:
                    continue
                ax.plot(grp["perMax"], grp["der_extr"] * 100, marker="D",
                        linestyle=ls, label=label_suffix)
        else:
            grp = (
                df.groupby("perMax")["der_extr"]
                .mean()
                .reset_index()
                .sort_values("perMax")
            )
            ax.plot(grp["perMax"], grp["der_extr"] * 100, marker="D")
        ax.set_xlabel("PERmax Threshold")
        ax.set_ylabel("Data Delivery Rate (%)")
        ax.set_title(f"DER_extr vs PERmax ({scenario_label} threshold sensitivity)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        savefig(fig, "der_extr_vs_permax.png")

    # ------------------------------------------------------------------ Plot 11: PLR vs PERmax (threshold sensitivity)
    if config.profile != Profile.ADROPT and has_permax and "plr" in df.columns:
        fig, ax = plt.subplots(figsize=(8, 5))
        if has_fec_col:
            for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
                sub_fec = df[df["fec"] == fec_val]
                grp = (
                    sub_fec.groupby("perMax")["plr"]
                    .mean()
                    .reset_index()
                    .sort_values("perMax")
                )
                if grp.empty:
                    continue
                ax.plot(grp["perMax"], grp["plr"] * 100, marker="^",
                        linestyle=ls, label=label_suffix)
        else:
            grp = (
                df.groupby("perMax")["plr"]
                .mean()
                .reset_index()
                .sort_values("perMax")
            )
            ax.plot(grp["perMax"], grp["plr"] * 100, marker="^")
        ax.set_xlabel("PERmax Threshold")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title(f"PLR vs PERmax ({scenario_label} threshold sensitivity)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        savefig(fig, "plr_vs_permax.png")

    # ------------------------------------------------------------------ Plot 12: DER_err vs SNR (paper Fig 3)
    snr_col = "snrDb" if "snrDb" in df.columns else ("meanSnrDb" if "meanSnrDb" in df.columns else None)
    has_snr = snr_col is not None and df[snr_col].notna().any() and df[snr_col].nunique() > 1
    # One plot per ADR algorithm: a dataset that sweeps adrMethod contains both
    # adropt and adrttn rows, and averaging them into one curve blends two
    # different algorithms (mirrors ns-3 lora_analysis/core.py plots 13/14).
    _adr_titles = {"adropt": "ADRopt", "adrttn": "ADR-TTN"}
    if "adr_type" in df.columns and df["adr_type"].nunique() > 1:
        adr_groups = [(a, df[df["adr_type"] == a]) for a in sorted(df["adr_type"].dropna().unique())]
    else:
        adr_groups = [(None, df)]
    if has_snr and has_der_err:
        for adr_val, df_adr in adr_groups:
            adr_label = _adr_titles.get(adr_val, adr_val) if adr_val else scenario_label
            n_snr = df_adr[snr_col].nunique()
            me = max(1, n_snr // 20)  # thin markers for dense sweeps
            fig, ax = plt.subplots(figsize=(14, 6))
            if has_fec_col:
                for fec_val, ls, mk, label_suffix in [
                    (False, "--", "o", "no FEC"),
                    (True, "-", "^", "with FEC"),
                ]:
                    sub_fec = df_adr[df_adr["fec"] == fec_val]
                    for i, ngw in enumerate(gateways):
                        sub = sub_fec[sub_fec["nGateways"] == ngw]
                        grp = (
                            sub.groupby(snr_col)["der_err"]
                            .mean()
                            .reset_index()
                            .sort_values(snr_col)
                        )
                        if grp.empty:
                            continue
                        lbl = f"{int(ngw)} GW ({label_suffix})"
                        ax.plot(grp[snr_col], grp["der_err"] * 100, marker=mk,
                                linestyle=ls, color=colors[i % len(colors)], label=lbl,
                                markersize=5, markevery=me, linewidth=1.5)
            else:
                for i, ngw in enumerate(gateways):
                    sub = df_adr[df_adr["nGateways"] == ngw]
                    grp = (
                        sub.groupby(snr_col)["der_err"]
                        .mean()
                        .reset_index()
                        .sort_values(snr_col)
                    )
                    if grp.empty:
                        continue
                    ax.plot(grp[snr_col], grp["der_err"] * 100, marker="o",
                            color=colors[i % len(colors)], label=f"{int(ngw)} GW",
                            markersize=5, markevery=me, linewidth=1.5)
            ax.axhline(y=1, color="gray", linestyle=":", alpha=0.5, label="1% threshold")
            ax.set_xlabel("Mean SNR (dB)")
            ax.set_ylabel(r"$DER_{err}$ (%)")
            ax.set_title(f"DER_err vs SNR — {adr_label} (Paper Fig. 3)")
            ax.legend(fontsize=8, ncol=2)
            ax.grid(True, alpha=0.3)
            savefig(fig, f"der_err_vs_snr_{adr_val}.png" if adr_val else "der_err_vs_snr.png")

    # ------------------------------------------------------------------ Plot 13: PLR vs SNR (paper Fig 4)
    if has_snr and "plr" in df.columns:
        for adr_val, df_adr in adr_groups:
            adr_label = _adr_titles.get(adr_val, adr_val) if adr_val else scenario_label
            n_snr = df_adr[snr_col].nunique()
            me = max(1, n_snr // 20)
            fig, ax = plt.subplots(figsize=(14, 6))
            if has_fec_col:
                for fec_val, ls, mk, label_suffix in [
                    (False, "--", "o", "no FEC"),
                    (True, "-", "s", "with FEC"),
                ]:
                    sub_fec = df_adr[df_adr["fec"] == fec_val]
                    for i, ngw in enumerate(gateways):
                        sub = sub_fec[sub_fec["nGateways"] == ngw]
                        grp = (
                            sub.groupby(snr_col)["plr"]
                            .mean()
                            .reset_index()
                            .sort_values(snr_col)
                        )
                        if grp.empty:
                            continue
                        lbl = f"{int(ngw)} GW ({label_suffix})"
                        ax.plot(grp[snr_col], grp["plr"] * 100, marker=mk,
                                linestyle=ls, color=colors[i % len(colors)], label=lbl,
                                markersize=5, markevery=me, linewidth=1.5)
            else:
                for i, ngw in enumerate(gateways):
                    sub = df_adr[df_adr["nGateways"] == ngw]
                    grp = (
                        sub.groupby(snr_col)["plr"]
                        .mean()
                        .reset_index()
                        .sort_values(snr_col)
                    )
                    if grp.empty:
                        continue
                    ax.plot(grp[snr_col], grp["plr"] * 100, marker="o",
                            color=colors[i % len(colors)], label=f"{int(ngw)} GW",
                            markersize=5, markevery=me, linewidth=1.5)
            ax.set_xlabel("Mean SNR (dB)")
            ax.set_ylabel("Packet Loss Rate (%)")
            ax.set_title(f"PLR vs SNR — {adr_label} (Paper Fig. 4)")
            ax.legend(fontsize=8, ncol=2)
            ax.grid(True, alpha=0.3)
            savefig(fig, f"plr_vs_snr_{adr_val}.png" if adr_val else "plr_vs_snr.png")

    # ------------------------------------------------------------------ Plots 12-13: FER vs SF + Burst length (from app_vectors)
    if config.profile != Profile.ADROPT:
        try:
            series_df, burst_df = _extract_series_from_app_vectors(config.input_path)
        except Exception as e:
            print(f"[adropt] App vector extraction failed: {e}")
            series_df, burst_df = pd.DataFrame(), pd.DataFrame()
    else:
        series_df, burst_df = pd.DataFrame(), pd.DataFrame()

    if not series_df.empty and "final_sf" in series_df.columns and "fer" in series_df.columns:
        print(f"App vectors: {len(series_df)} node-series extracted")

        # --- Plot 12: FER vs SF (grouped by TX power)
        fer_data = series_df.groupby(["final_sf", "final_tp"]).agg(
            fer_mean=("fer", "mean"),
        ).reset_index()

        if not fer_data.empty:
            fig, ax = plt.subplots(figsize=(8, 5))
            tx_powers = sorted(fer_data["final_tp"].dropna().unique())
            for i, tp in enumerate(tx_powers):
                sub = fer_data[fer_data["final_tp"] == tp].sort_values("final_sf")
                ax.plot(sub["final_sf"], sub["fer_mean"] * 100, marker="o",
                        color=colors[i % len(colors)], label=f"PTx={int(tp)} dBm")
            ax.set_xlabel("Spreading Factor")
            ax.set_ylabel("Frame Error Rate (%)")
            ax.set_title("FER vs SF (per TX power)")
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.set_xticks(sorted(fer_data["final_sf"].dropna().unique()))
            savefig(fig, "fer_vs_sf.png")

    # --- Plot 13: Burst length distribution (consecutive lost frames per node)
    if not burst_df.empty and "burst_len" in burst_df.columns:
        burst_lengths = burst_df["burst_len"].tolist()
        if burst_lengths:
            fig, ax = plt.subplots(figsize=(8, 5))
            max_burst = min(max(burst_lengths), 30)
            bins = range(1, max_burst + 2)
            ax.hist(burst_lengths, bins=bins, edgecolor="black", alpha=0.7, density=True)
            ax.set_xlabel("Burst Length (consecutive lost frames)")
            ax.set_ylabel("Probability")
            ax.set_title("Error Burst Length Distribution")
            ax.grid(True, alpha=0.3)
            savefig(fig, "burst_length_distribution.png")

    # ------------------------------------------------------------------ Paper figures (Fig 3 DER panels + Fig 4 ToA overhead, 99% CI)
    if has_snr:
        try:
            from . import paper_figures
            files += paper_figures.generate_all(df, config.output_path, simname="FLoRa")
        except Exception as e:
            print(f"[adropt] paper_figures skipped: {e}")

    # ------------------------------------------------------------------ CSV export
    scenario_label = config.scenario.name.lower()  # 'adropt' or 'adrttn'
    csv_path = config.output_path / f"{scenario_label}_analysis.csv"
    df.to_csv(csv_path, index=False)
    files.append(str(csv_path))

    # Markdown summary
    md_path = config.output_path / f"{scenario_label}_report.md"
    _write_adropt_markdown(df, md_path, loader.summary(),
                           scenario_label=scenario_label)
    files.append(str(md_path))

    print(f"\n{'='*60}")
    print(f"{scenario_label.upper()} analysis complete! Generated {len(files)} files")
    print(f"Output directory: {config.output_path}")
    print(f"{'='*60}")

    return {
        "scenario": scenario_label,
        "rows": len(df),
        "models": [scenario_label.upper()],
        "summary": loader.summary(),
        "files": files,
    }


def _write_adropt_markdown(
    df: pd.DataFrame,
    path: Path,
    summary: dict,
    extra_figures: List[str] | None = None,
    scenario_label: str = "adropt",
) -> None:
    """Write a markdown report summarizing ADRopt/ADR-TTN results."""
    title = "ADRopt" if scenario_label == "adropt" else "ADR-TTN"
    lines = [
        f"# {title} Analysis Report",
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

    if extra_figures:
        lines.append("## Additional Figures")
        lines.append("")
        for name in extra_figures:
            lines.append(f"- `{name}`")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
