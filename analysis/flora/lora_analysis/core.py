"""
FLoRa Analysis - Core Module
============================
Main orchestration functions for running FLoRa simulation analysis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from .config import Config, Scenario, Profile
from .loaders import BaseLoader, CollisionLoader, CaptureLoader
from .metrics.common import add_common_metrics, create_summary_table
from .metrics.collision import compute_collision_metrics
from .metrics.capture import compute_capture_metrics
from .exporters.csv_export import (
    export_summary_csv,
    export_detailed_csv,
    export_sf_distance_table,
    export_max_range_table,
    export_collision_summary,
    export_capture_summary,
)
from .exporters.markdown_export import export_markdown_report
from .plots.heatmaps import (
    plot_der_heatmap,
    plot_rssi_heatmap,
    plot_snr_heatmap,
    plot_collision_heatmap,
    plot_dominance_heatmap,
)
from .plots.lineplots import (
    plot_der_vs_distance,
    plot_rssi_vs_distance,
    plot_snr_vs_distance,
    plot_collision_vs_distance,
    plot_capture_vs_delta_rssi,
)
from .plots.distributions import (
    plot_rssi_distribution,
    plot_snr_distribution,
    plot_der_distribution,
    plot_outcome_distribution,
    plot_delta_rssi_histogram,
)


def analyze(
    input_path: Union[str, Path],
    scenario: str = "base",
    output: Union[str, Path] = "plots",
    profile: str = "standard",
    **kwargs,
) -> Dict[str, Any]:
    """
    Main entry point for FLoRa analysis.
    
    Parameters
    ----------
    input_path : str or Path
        Directory containing FLoRa JSON exports
    scenario : str
        Analysis scenario: 'base', 'collision', 'capture'
    output : str or Path
        Output directory for plots and reports
    profile : str
        Analysis profile: 'minimal', 'standard', 'full'
    **kwargs
        Additional configuration:
        - ed2_distance: float - ED2 distance for collision/capture (default: 3000.0)
        - ed2_sf: int - ED2 spreading factor (default: 12)
        - ed2_tp: int - ED2 transmit power (default: 14)
        - model_filter: str - Filter to specific model
        - sf_filter: int - Filter to specific SF
        - tp_filter: int - Filter to specific TP
    
    Returns
    -------
    dict
        Results dictionary containing:
        - 'scenario': scenario name
        - 'rows': number of data rows
        - 'files': list of generated file paths
        - 'summary': summary statistics
        - additional scenario-specific keys
    """
    # Parse scenario enum
    scenario_map = {
        'base': Scenario.BASE,
        'collision': Scenario.COLLISION,
        'capture': Scenario.CAPTURE,
    }
    scenario_enum = scenario_map.get(scenario.lower(), Scenario.BASE)
    
    # Parse profile enum
    profile_map = {
        'minimal': Profile.MINIMAL,
        'standard': Profile.STANDARD,
        'full': Profile.FULL,
    }
    profile_enum = profile_map.get(profile.lower(), Profile.STANDARD)
    
    # Build config
    config = Config(
        input_path=Path(input_path),
        output_path=Path(output),
        scenario=scenario_enum,
        profile=profile_enum,
        ed2_distance=kwargs.get('ed2_distance', 3000.0),
        ed2_sf=kwargs.get('ed2_sf', 12),
        ed2_tp=kwargs.get('ed2_tp', 14),
        model_filter=kwargs.get('model_filter'),
        sf_filter=kwargs.get('sf_filter'),
        tp_filter=kwargs.get('tp_filter'),
    )
    
    return run_analysis(config)


def run_analysis(config: Config) -> Dict[str, Any]:
    """
    Run analysis based on configuration.
    
    Dispatches to scenario-specific analyzer.
    
    Parameters
    ----------
    config : Config
        Analysis configuration
    
    Returns
    -------
    dict
        Results dictionary
    """
    config.output_path.mkdir(parents=True, exist_ok=True)
    
    if config.scenario == Scenario.BASE:
        return _analyze_base(config)
    elif config.scenario == Scenario.COLLISION:
        return _analyze_collision(config)
    elif config.scenario == Scenario.CAPTURE:
        return _analyze_capture(config)
    else:
        raise ValueError(f"Unknown scenario: {config.scenario}")


def _analyze_base(config: Config) -> Dict[str, Any]:
    """
    Analyze BASE scenario: 1 ED → 1 GW coverage analysis.
    
    Parameters
    ----------
    config : Config
        Analysis configuration
    
    Returns
    -------
    dict
        Results with 'scenario', 'rows', 'files', 'summary', 'models'
    """
    print(f"[FLoRa Analysis] BASE scenario")
    print(f"  Input: {config.input_path}")
    print(f"  Output: {config.output_path}")
    
    # Load data
    loader = BaseLoader(config.input_path)
    df = loader.load()
    
    if df.empty:
        print("  WARNING: No data loaded!")
        return {'scenario': 'base', 'rows': 0, 'files': [], 'summary': {}}
    
    print(f"  Loaded {len(df)} rows")
    
    # Apply filters
    df = _apply_filters(df, config)
    
    # Add derived metrics
    df = add_common_metrics(df)
    
    # Track generated files
    generated_files: List[Path] = []
    
    # Get models for processing
    models = df['model'].unique().tolist() if 'model' in df.columns else ['default']
    
    for model in models:
        model_df = df[df['model'] == model] if 'model' in df.columns and len(models) > 1 else df
        
        if model_df.empty:
            continue
        
        model_dir = config.output_path / _sanitize_name(model)
        model_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"  Processing model: {model}")
        
        # Generate plots based on profile
        if config.profile in [Profile.MINIMAL, Profile.STANDARD, Profile.FULL]:
            # Always generate these
            plot_der_vs_distance(model_df, model_dir / 'der_vs_distance.png')
            generated_files.append(model_dir / 'der_vs_distance.png')
            
            plot_der_heatmap(model_df, model_dir / 'der_heatmap.png')
            generated_files.append(model_dir / 'der_heatmap.png')
        
        if config.profile in [Profile.STANDARD, Profile.FULL]:
            # Standard profile adds RSSI/SNR plots
            if 'rssi_dbm' in model_df.columns:
                plot_rssi_vs_distance(model_df, model_dir / 'rssi_vs_distance.png')
                generated_files.append(model_dir / 'rssi_vs_distance.png')
                
                plot_rssi_heatmap(model_df, model_dir / 'rssi_heatmap.png')
                generated_files.append(model_dir / 'rssi_heatmap.png')
                
                plot_rssi_distribution(model_df, model_dir / 'rssi_distribution.png')
                generated_files.append(model_dir / 'rssi_distribution.png')
            
            if 'snr_db' in model_df.columns:
                plot_snr_vs_distance(model_df, model_dir / 'snr_vs_distance.png')
                generated_files.append(model_dir / 'snr_vs_distance.png')
                
                plot_snr_heatmap(model_df, model_dir / 'snr_heatmap.png')
                generated_files.append(model_dir / 'snr_heatmap.png')
                
                plot_snr_distribution(model_df, model_dir / 'snr_distribution.png')
                generated_files.append(model_dir / 'snr_distribution.png')
        
        if config.profile == Profile.FULL:
            # Full profile adds per-TP breakdowns
            if 'tp' in model_df.columns:
                for tp in sorted(model_df['tp'].dropna().unique()):
                    tp_int = int(tp)
                    tp_df = model_df[model_df['tp'] == tp]
                    tp_dir = model_dir / f'tp{tp_int}'
                    tp_dir.mkdir(parents=True, exist_ok=True)
                    
                    plot_der_heatmap(tp_df, tp_dir / f'der_heatmap_tp{tp_int}.png', tp_filter=tp_int)
                    generated_files.append(tp_dir / f'der_heatmap_tp{tp_int}.png')
            
            plot_der_distribution(model_df, model_dir / 'der_distribution.png')
            generated_files.append(model_dir / 'der_distribution.png')
        
        # Export CSVs
        export_detailed_csv(model_df, model_dir / 'detailed_results.csv')
        generated_files.append(model_dir / 'detailed_results.csv')
        
        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf')
        generated_files.append(model_dir / 'summary_by_sf.csv')
        
        export_sf_distance_table(model_df, model_dir / 'sf_distance_table.csv')
        generated_files.append(model_dir / 'sf_distance_table.csv')
        
        if 'der' in model_df.columns:
            export_max_range_table(model_df, model_dir / 'max_range_table.csv')
            generated_files.append(model_dir / 'max_range_table.csv')
        
        # Export Markdown report
        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='base',
            metadata={'model': model, 'profile': config.profile.name},
            plots_dir=model_dir,
        )
        generated_files.append(model_dir / 'report.md')
    
    # Summary
    summary = loader.summary()
    
    print(f"  Generated {len(generated_files)} files")
    
    return {
        'scenario': 'base',
        'rows': len(df),
        'files': [str(f) for f in generated_files],
        'summary': summary,
        'models': models,
    }


def _analyze_collision(config: Config) -> Dict[str, Any]:
    """
    Analyze COLLISION scenario: 2 EDs with same SF/TP.
    
    Parameters
    ----------
    config : Config
        Analysis configuration
    
    Returns
    -------
    dict
        Results with collision-specific data
    """
    print(f"[FLoRa Analysis] COLLISION scenario")
    print(f"  Input: {config.input_path}")
    print(f"  Output: {config.output_path}")
    print(f"  ED2 distance: {config.ed2_distance}m")
    
    # Load data
    loader = CollisionLoader(config.input_path)
    df = loader.load(ed2_distance=config.ed2_distance)
    
    if df.empty:
        print("  WARNING: No data loaded!")
        return {'scenario': 'collision', 'rows': 0, 'files': [], 'summary': {}}
    
    print(f"  Loaded {len(df)} rows")
    
    # Apply filters
    df = _apply_filters(df, config)
    
    # Compute collision metrics
    df = compute_collision_metrics(df)
    
    # Track generated files
    generated_files: List[Path] = []
    
    collision_dir = config.output_path / 'collision'
    collision_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate plots
    if config.profile in [Profile.MINIMAL, Profile.STANDARD, Profile.FULL]:
        if 'd1' in df.columns:
            plot_collision_vs_distance(df, collision_dir / 'collision_vs_d1.png', ed2_distance=config.ed2_distance)
            generated_files.append(collision_dir / 'collision_vs_d1.png')
        
        plot_collision_heatmap(df, collision_dir / 'collision_heatmap.png')
        generated_files.append(collision_dir / 'collision_heatmap.png')
    
    if config.profile in [Profile.STANDARD, Profile.FULL]:
        if 'outcome' in df.columns:
            plot_dominance_heatmap(df, collision_dir / 'dominance_heatmap.png')
            generated_files.append(collision_dir / 'dominance_heatmap.png')
            
            plot_outcome_distribution(df, collision_dir / 'outcome_distribution.png')
            generated_files.append(collision_dir / 'outcome_distribution.png')
        
        if 'delta_rssi_predicted' in df.columns:
            plot_delta_rssi_histogram(df, collision_dir / 'delta_rssi_histogram.png', 
                                      column='delta_rssi_predicted')
            generated_files.append(collision_dir / 'delta_rssi_histogram.png')
    
    # Export CSVs
    export_detailed_csv(df, collision_dir / 'collision_detailed.csv')
    generated_files.append(collision_dir / 'collision_detailed.csv')
    
    export_collision_summary(df, collision_dir / 'collision_summary.csv', ed2_distance=config.ed2_distance)
    generated_files.append(collision_dir / 'collision_summary.csv')
    
    # Export Markdown report
    export_markdown_report(
        df,
        collision_dir / 'report.md',
        scenario='collision',
        metadata={
            'ed2_distance': config.ed2_distance,
            'profile': config.profile.name,
        },
        plots_dir=collision_dir,
    )
    generated_files.append(collision_dir / 'report.md')
    
    # Get collision zone info
    collision_zone = loader.get_collision_zone()
    
    print(f"  Generated {len(generated_files)} files")
    
    return {
        'scenario': 'collision',
        'rows': len(df),
        'files': [str(f) for f in generated_files],
        'summary': loader.summary() if hasattr(loader, 'summary') else {},
        'collision_zone': collision_zone,
        'ed2_distance': config.ed2_distance,
    }


def _analyze_capture(config: Config) -> Dict[str, Any]:
    """
    Analyze CAPTURE scenario: 2 EDs with different SF/TP.
    
    Parameters
    ----------
    config : Config
        Analysis configuration
    
    Returns
    -------
    dict
        Results with capture-specific data
    """
    print(f"[FLoRa Analysis] CAPTURE scenario")
    print(f"  Input: {config.input_path}")
    print(f"  Output: {config.output_path}")
    print(f"  ED2 config: d={config.ed2_distance}m, SF{config.ed2_sf}, TP{config.ed2_tp}")
    
    # Load data
    loader = CaptureLoader(config.input_path)
    df = loader.load(ed2_config=config.ed2_config)
    
    if df.empty:
        print("  WARNING: No data loaded!")
        return {'scenario': 'capture', 'rows': 0, 'files': [], 'summary': {}}
    
    print(f"  Loaded {len(df)} rows")
    
    # Apply filters
    df = _apply_filters(df, config)
    
    # Compute capture metrics
    df = compute_capture_metrics(df)
    
    # Track generated files
    generated_files: List[Path] = []
    
    capture_dir = config.output_path / 'capture'
    capture_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate plots
    if config.profile in [Profile.MINIMAL, Profile.STANDARD, Profile.FULL]:
        if 'delta_rssi' in df.columns:
            plot_capture_vs_delta_rssi(df, capture_dir / 'capture_vs_delta_rssi.png')
            generated_files.append(capture_dir / 'capture_vs_delta_rssi.png')
            
            plot_delta_rssi_histogram(df, capture_dir / 'delta_rssi_histogram.png')
            generated_files.append(capture_dir / 'delta_rssi_histogram.png')
    
    if config.profile in [Profile.STANDARD, Profile.FULL]:
        if 'dominant' in df.columns:
            plot_outcome_distribution(df, capture_dir / 'dominance_distribution.png', 
                                      outcome_column='dominant')
            generated_files.append(capture_dir / 'dominance_distribution.png')
        
        plot_dominance_heatmap(df, capture_dir / 'dominance_heatmap.png')
        generated_files.append(capture_dir / 'dominance_heatmap.png')
    
    # Export CSVs
    export_detailed_csv(df, capture_dir / 'capture_detailed.csv')
    generated_files.append(capture_dir / 'capture_detailed.csv')
    
    export_capture_summary(df, capture_dir / 'capture_summary.csv')
    generated_files.append(capture_dir / 'capture_summary.csv')
    
    # Export Markdown report
    export_markdown_report(
        df,
        capture_dir / 'report.md',
        scenario='capture',
        metadata={
            'ed2_distance': config.ed2_distance,
            'ed2_sf': config.ed2_sf,
            'ed2_tp': config.ed2_tp,
            'profile': config.profile.name,
        },
        plots_dir=capture_dir,
    )
    generated_files.append(capture_dir / 'report.md')
    
    # Get capture threshold info
    capture_threshold = loader.get_capture_threshold()
    dominance_zones = loader.get_dominance_zones()
    
    print(f"  Generated {len(generated_files)} files")
    
    return {
        'scenario': 'capture',
        'rows': len(df),
        'files': [str(f) for f in generated_files],
        'summary': loader.summary() if hasattr(loader, 'summary') else {},
        'capture_threshold': capture_threshold,
        'dominance_zones': dominance_zones,
        'ed2_config': config.ed2_config,
    }


def _apply_filters(df: pd.DataFrame, config: Config) -> pd.DataFrame:
    """Apply configured filters to DataFrame."""
    if df.empty:
        return df
    
    if config.model_filter and 'model' in df.columns:
        df = df[df['model'] == config.model_filter]
    
    if config.sf_filter is not None and 'sf' in df.columns:
        df = df[df['sf'] == config.sf_filter]
    
    if config.tp_filter is not None and 'tp' in df.columns:
        df = df[df['tp'] == config.tp_filter]
    
    return df


def _sanitize_name(name: str) -> str:
    """Sanitize name for use as directory/filename."""
    import re
    return re.sub(r'[^\w\-_]', '_', str(name))
