"""
Core analysis orchestration.
"""

from pathlib import Path
from typing import Optional, Dict, List
import pandas as pd

from .config import Config, Scenario, Profile
from .loaders import BaseLoader, CollisionLoader, CaptureLoader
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
