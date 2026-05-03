"""
Core analysis orchestration.
"""

from pathlib import Path
from typing import Optional, Dict, List
import pandas as pd

from .config import Config, Scenario, Profile
from .loaders import BaseLoader, CollisionLoader, CaptureLoader, AdroptLoader
from .loaders.common import detect_scenario
from .metrics.common import add_common_metrics, create_summary_table
from .metrics.collision import compute_collision_metrics, compute_capture_efficiency
from .metrics.capture import compute_capture_metrics, compute_dominance
from .plots import heatmaps, lineplots, distributions, comparison
from .exporters import export_summary_csv, export_detailed_csv, export_markdown_report


def analyze(input_path: str, 
            scenario: str = "auto",
            output: str = "plots",
            profile: str = "standard",
            **kwargs) -> Dict:
    """
    Main analysis entry point.
    
    Args:
        input_path: Path to simulation results
        scenario: One of "base", "collision", "capture", or "auto" (auto-detect)
        output: Output directory for plots and CSVs
        profile: Output profile ("minimal", "standard", "full")
        **kwargs: Additional configuration options
    
    Returns:
        Dict with analysis results and generated file paths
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
        scenario=Scenario[scenario.upper()],
        profile=Profile[profile.upper()],
        **kwargs
    )
    
    return run_analysis(config)


def run_analysis(config: Config) -> Dict:
    """
    Run analysis with given configuration.
    """
    print(f"\n{'='*60}")
    print(f"LoRa Analysis Framework")
    print(f"{'='*60}")
    print(f"Scenario: {config.scenario.name}")
    print(f"Input: {config.input_path}")
    print(f"Output: {config.output_path}")
    print(f"Profile: {config.profile.name}")
    print(f"{'='*60}\n")
    
    # Select appropriate loader
    if config.scenario == Scenario.BASE:
        return _analyze_base(config)
    elif config.scenario == Scenario.COLLISION:
        return _analyze_collision(config)
    elif config.scenario == Scenario.CAPTURE:
        return _analyze_capture(config)
    elif config.scenario == Scenario.ADROPT:
        return _analyze_adropt(config)
    else:
        raise ValueError(f"Unknown scenario: {config.scenario}")


def _analyze_base(config: Config) -> Dict:
    """Analyze base scenario (1 ED -> 1 GW)."""
    print("Loading BASE scenario data...")
    
    loader = BaseLoader(config.input_path)
    df = loader.load()
    
    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}
    
    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")
    
    # Add computed metrics
    df = add_common_metrics(df)
    
    # Create output directories
    config.output_path.mkdir(parents=True, exist_ok=True)
    
    results = {
        'scenario': 'base',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'files': [],
    }
    
    # Generate outputs for each model
    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\nProcessing model: {model}")
        
        # Generate plots based on profile
        files = _generate_base_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)
        
        # Export CSVs
        csv_path = model_dir / "summary_by_sf.csv"
        export_summary_csv(model_df, csv_path, group_by='sf')
        results['files'].append(str(csv_path))
        
        # Export markdown report
        md_path = model_dir / "report.md"
        export_markdown_report(model_df, md_path, scenario='base', metadata={'model': model})
        results['files'].append(str(md_path))
    
    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"Output directory: {config.output_path}")
    print(f"{'='*60}")
    
    return results


def _analyze_collision(config: Config) -> Dict:
    """Analyze collision scenario (2 EDs, same config)."""
    print("Loading COLLISION scenario data...")
    
    loader = CollisionLoader(config.input_path)
    df = loader.load(ed2_distance=config.ed2_distance)
    
    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}
    
    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")
    
    # Compute collision metrics
    df = compute_collision_metrics(df)
    
    config.output_path.mkdir(parents=True, exist_ok=True)
    
    results = {
        'scenario': 'collision',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'collision_zones': loader.get_collision_zone(),
        'files': [],
    }
    
    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\nProcessing model: {model}")
        
        files = _generate_collision_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)
        
        # Collision-specific CSVs
        csv_path = model_dir / "collision_summary.csv"
        export_summary_csv(model_df, csv_path, group_by='d1')
        results['files'].append(str(csv_path))
        
        md_path = model_dir / "collision_report.md"
        export_markdown_report(model_df, md_path, scenario='collision', 
                               metadata={'model': model, **results['collision_zones']})
        results['files'].append(str(md_path))
    
    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}")
    
    return results


def _analyze_capture(config: Config) -> Dict:
    """Analyze capture effect scenario (2 EDs, different config)."""
    print("Loading CAPTURE scenario data...")
    
    loader = CaptureLoader(config.input_path)
    df = loader.load(ed2_config=config.ed2_config)
    
    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}
    
    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")
    
    # Compute capture metrics
    df = compute_capture_metrics(df)
    
    config.output_path.mkdir(parents=True, exist_ok=True)
    
    results = {
        'scenario': 'capture',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'capture_threshold': loader.get_capture_threshold(),
        'dominance_zones': loader.get_dominance_zones(),
        'files': [],
    }
    
    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\nProcessing model: {model}")
        
        files = _generate_capture_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)
        
        csv_path = model_dir / "capture_summary.csv"
        export_summary_csv(model_df, csv_path, group_by='d1')
        results['files'].append(str(csv_path))
        
        md_path = model_dir / "capture_report.md"
        export_markdown_report(model_df, md_path, scenario='capture',
                               metadata={'model': model, **results['capture_threshold']})
        results['files'].append(str(md_path))
    
    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}")
    
    return results


def _generate_base_plots(df: pd.DataFrame, output_dir: Path, 
                         model: str, profile: Profile) -> List[str]:
    """Generate plots for base scenario."""
    files = []
    
    # Minimal profile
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
        
        # Per-TP plots
        for tp in sorted(df['tp'].unique()):
            tp_dir = output_dir / f"tp{tp}"
            tp_dir.mkdir(exist_ok=True)
            
            f = heatmaps.plot_der_heatmap(df, tp_dir / "der_heatmap.png",
                                           title=f"DER - {model} TP={tp}dBm", tp_filter=tp)
            if f: files.append(str(f))
    
    return files


def _generate_collision_plots(df: pd.DataFrame, output_dir: Path,
                              model: str, profile: Profile) -> List[str]:
    """Generate plots for collision scenario."""
    files = []
    
    # Core collision plots
    f = lineplots.plot_collision_vs_distance(df, output_dir / "collision_vs_distance.png",
                                              title=f"Collision Analysis - {model}")
    if f: files.append(str(f))
    
    f = distributions.plot_outcome_distribution(df, output_dir / "outcome_distribution.png",
                                                 title=f"Collision Outcomes - {model}")
    if f: files.append(str(f))
    
    # NEW: Theoretical vs actual comparison
    f = lineplots.plot_theoretical_vs_actual(df, output_dir / "theoretical_vs_actual.png",
                                              title=f"Theoretical vs Actual - {model}")
    if f: files.append(str(f))
    
    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_collision_heatmap(df, output_dir / "collision_heatmap.png",
                                             title=f"Collision Rate - {model}")
        if f: files.append(str(f))
        
        f = distributions.plot_delta_rssi_histogram(df, output_dir / "delta_rssi_histogram.png",
                                                     title=f"ΔRSSI Distribution - {model}")
        if f: files.append(str(f))
        
        # NEW: Outcome heatmap
        f = heatmaps.plot_outcome_heatmap(df, output_dir / "outcome_heatmap.png",
                                           title=f"Outcome Heatmap - {model}")
        if f: files.append(str(f))
    
    if profile == Profile.FULL:
        f = lineplots.plot_capture_vs_delta_rssi(df, output_dir / "capture_vs_delta_rssi.png",
                                                  title=f"Capture vs ΔRSSI - {model}")
        if f: files.append(str(f))
    
    return files


def _analyze_adropt(config: Config) -> dict:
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
    config.output_path.mkdir(parents=True, exist_ok=True)

    files: List[str] = []

    # ------------------------------------------------------------------ helpers
    def savefig(fig, name: str) -> str:
        path = config.output_path / name
        fig.savefig(path, dpi=config.dpi, bbox_inches="tight")
        plt.close(fig)
        return str(path)

    def pivot_mean(df_sub: pd.DataFrame, index: str, columns: str, values: str):
        return df_sub.pivot_table(index=index, columns=columns, values=values, aggfunc="mean")

    has_fec_col = "fec" in df.columns
    has_fec_recovered = "fec_recovered" in df.columns
    has_der_extr = "der_extr" in df.columns
    has_der_err = "der_err" in df.columns

    devices = sorted(df["nDevices"].dropna().unique()) if "nDevices" in df.columns else []
    gateways = sorted(df["nGateways"].dropna().unique()) if "nGateways" in df.columns else []
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    # ------------------------------------------------------------------ Plot 1: PLR vs nGateways (no-FEC)
    df_nofec = df[~df["fec"]] if has_fec_col else df
    if not df_nofec.empty and "plr" in df_nofec.columns:
        fig, ax = plt.subplots(figsize=(8, 5))
        for i, ndev in enumerate(devices):
            sub = df_nofec[df_nofec["nDevices"] == ndev].sort_values("nGateways")
            if sub.empty:
                continue
            ax.plot(sub["nGateways"], sub["plr"] * 100, marker="o",
                    color=colors[i % len(colors)], label=f"{ndev} devices")
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title("PLR vs Gateways (ADRopt, no FEC)")
        ax.legend(title="End Devices")
        ax.grid(True, alpha=0.3)
        files.append(savefig(fig, "plr_vs_gateways.png"))

    # ------------------------------------------------------------------ Plot 2: DER_extr vs nGateways (FEC on vs off)
    if has_fec_col and has_der_extr:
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
        files.append(savefig(fig, "der_extr_vs_gateways_fec_comparison.png"))

    # ------------------------------------------------------------------ Plot 3: DER_err vs nGateways (FEC on vs off)
    if has_fec_col and has_der_err:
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
        files.append(savefig(fig, "der_err_vs_gateways_fec_comparison.png"))

    # ------------------------------------------------------------------ Plot 4: Heatmap PLR (nDevices x nGateways, no FEC)
    if not df_nofec.empty and "plr" in df_nofec.columns and len(devices) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_nofec, "nDevices", "nGateways", "plr") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn_r",
                           vmin=0, vmax=100)
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([int(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([int(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title("PLR (%) — ADRopt, no FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.1f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="PLR (%)")
            files.append(savefig(fig, "heatmap_plr.png"))
        except Exception as e:
            print(f"[adropt] PLR heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 5: Heatmap DER_extr (nDevices x nGateways, with FEC)
    df_fec = df[df["fec"]] if has_fec_col else pd.DataFrame()
    if not df_fec.empty and has_der_extr and len(devices) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_fec, "nDevices", "nGateways", "der_extr") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn_r",
                           vmin=0, vmax=max(piv.values.max(), 1))
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([int(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([int(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title("DER_extr (%) — ADRopt + FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.2f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="DER_extr (%)")
            files.append(savefig(fig, "heatmap_der_extr_fec.png"))
        except Exception as e:
            print(f"[adropt] DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 6: Heatmap DER_err (nDevices x nGateways, with FEC)
    if not df_fec.empty and has_der_err and len(devices) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_fec, "nDevices", "nGateways", "der_err") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn_r",
                           vmin=0, vmax=max(piv.values.max(), 1))
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([int(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([int(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title("DER_err (%) — ADRopt + FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.2f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="DER_err (%)")
            files.append(savefig(fig, "heatmap_der_err_fec.png"))
        except Exception as e:
            print(f"[adropt] DER_err heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 7: Heatmap delta DER_extr (FEC - no FEC)
    if has_fec_col and has_der_extr and len(devices) > 1 and len(gateways) > 1:
        try:
            piv_fec = pivot_mean(df[df["fec"]], "nDevices", "nGateways", "der_extr") * 100
            piv_nofec = pivot_mean(df[~df["fec"]], "nDevices", "nGateways", "der_extr") * 100
            piv_delta = piv_fec.subtract(piv_nofec, fill_value=np.nan)

            finite_vals = piv_delta.values[np.isfinite(piv_delta.values)]
            vmax = np.max(np.abs(finite_vals)) if finite_vals.size else 1.0
            vmax = max(vmax, 1.0)

            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv_delta.values, aspect="auto", cmap="RdYlGn",
                           vmin=-vmax, vmax=vmax)
            ax.set_xticks(range(len(piv_delta.columns)))
            ax.set_xticklabels([int(c) for c in piv_delta.columns])
            ax.set_yticks(range(len(piv_delta.index)))
            ax.set_yticklabels([int(r) for r in piv_delta.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("Number of Devices")
            ax.set_title("Delta DER_extr (%) — FEC minus no FEC")
            for r in range(len(piv_delta.index)):
                for c in range(len(piv_delta.columns)):
                    val = piv_delta.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:+.2f}", ha="center", va="center", fontsize=8)
            fig.colorbar(im, ax=ax, label="Delta DER_extr (%)")
            files.append(savefig(fig, "heatmap_delta_der_extr_fec_vs_nofec.png"))
        except Exception as e:
            print(f"[adropt] Delta DER_extr heatmap skipped: {e}")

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
        files.append(savefig(fig, "fec_recovery_vs_plr.png"))

    # ------------------------------------------------------------------ CSV export
    csv_path = config.output_path / "adropt_analysis.csv"
    df.to_csv(csv_path, index=False)
    files.append(str(csv_path))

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


def _generate_capture_plots(df: pd.DataFrame, output_dir: Path,
                            model: str, profile: Profile) -> List[str]:
    """Generate plots for capture effect scenario."""
    files = []
    
    # Core capture plots
    f = lineplots.plot_capture_vs_delta_rssi(df, output_dir / "capture_vs_delta_rssi.png",
                                              title=f"Capture Effect - {model}")
    if f: files.append(str(f))
    
    f = distributions.plot_outcome_distribution(df, output_dir / "outcome_distribution.png",
                                                 title=f"Capture Outcomes - {model}")
    if f: files.append(str(f))
    
    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_dominance_heatmap(df, output_dir / "dominance_heatmap.png",
                                             title=f"Dominance Zones - {model}")
        if f: files.append(str(f))
        
        f = distributions.plot_delta_rssi_histogram(df, output_dir / "delta_rssi_histogram.png",
                                                     title=f"ΔRSSI Distribution - {model}")
        if f: files.append(str(f))
    
    if profile == Profile.FULL:
        f = lineplots.plot_der_vs_distance(df, output_dir / "der_vs_distance.png",
                                            title=f"DER vs Distance - {model}")
        if f: files.append(str(f))
    
    return files
