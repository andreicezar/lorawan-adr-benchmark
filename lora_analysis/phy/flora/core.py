"""
Core analysis orchestration for FLoRa JSON exports: the PHY scenarios of article 1
(base, collision, capture).

This module intentionally mirrors the ns-3 LoRa analysis framework API so that
the same plot set (and naming) can be produced for fair, side-by-side comparison.
The ADRopt sweeps (SNR, multi-device) go through lora_analysis.snr / lora_analysis.ned,
the same code as ns-3.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List
import pandas as pd

from .config import Config, Scenario, Profile
from .loaders import BaseLoader, CollisionLoader, CaptureLoader
from .loaders.common import detect_scenario
from .metrics.common import add_common_metrics, create_summary_table
from .metrics.collision import compute_collision_metrics, compute_capture_efficiency
from .metrics.capture import compute_capture_metrics, compute_dominance
from .plots import heatmaps, lineplots, distributions
from .packet_loss_breakdown import generate_loss_breakdown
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

    # Default output: plots/<input_dir_name>/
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

    raise ValueError(f"Not a PHY scenario: {config.scenario.name} (the ADRopt sweeps: "
                     "python3 -m lora_analysis snr|ned --sim flora)")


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
