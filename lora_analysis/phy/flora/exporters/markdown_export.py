"""
FLoRa Analysis - Markdown Export
================================
Functions for generating Markdown reports from analysis results.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd


def export_markdown_report(
    df: pd.DataFrame,
    output_path: Path,
    scenario: str = 'base',
    metadata: Optional[Dict[str, Any]] = None,
    include_plots: bool = True,
    plots_dir: Optional[Path] = None,
) -> Path:
    """
    Export comprehensive Markdown report.
    
    Parameters
    ----------
    df : DataFrame
        Analysis data
    output_path : Path
        Output file path for the Markdown report
    scenario : str
        Scenario type: 'base', 'collision', 'capture'
    metadata : dict, optional
        Additional metadata to include (e.g., simulation parameters)
    include_plots : bool
        If True, include plot image references
    plots_dir : Path, optional
        Directory containing plots (relative paths used)
    
    Returns
    -------
    Path
        Path to the created Markdown file
    """
    if df.empty:
        content = f"# FLoRa Analysis Report\n\n*No data available*\n"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding='utf-8')
        return output_path
    
    lines = []
    
    # Header
    lines.append(f"# FLoRa Analysis Report")
    lines.append("")
    lines.append(f"**Scenario:** {scenario.upper()}")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Total Records:** {len(df)}")
    lines.append("")
    
    # Metadata section
    if metadata:
        lines.append("## Configuration")
        lines.append("")
        for key, value in metadata.items():
            lines.append(f"- **{key}:** {value}")
        lines.append("")
    
    # Data overview
    lines.append("## Data Overview")
    lines.append("")
    
    if 'model' in df.columns:
        models = df['model'].dropna().unique().tolist()
        lines.append(f"**Models:** {', '.join(str(m) for m in models)}")
    
    if 'sf' in df.columns:
        sfs = sorted(df['sf'].dropna().unique())
        lines.append(f"**Spreading Factors:** {', '.join(f'SF{int(s)}' for s in sfs)}")
    
    if 'tp' in df.columns:
        tps = sorted(df['tp'].dropna().unique())
        lines.append(f"**Transmit Powers:** {', '.join(f'{int(t)} dBm' for t in tps)}")
    
    if 'distance' in df.columns:
        lines.append(f"**Distance Range:** {df['distance'].min():.0f}m - {df['distance'].max():.0f}m")
    
    lines.append("")
    
    # Scenario-specific sections
    if scenario == 'base':
        lines.extend(_generate_base_section(df))
    elif scenario == 'collision':
        lines.extend(_generate_collision_section(df))
    elif scenario == 'capture':
        lines.extend(_generate_capture_section(df))
    
    # Summary statistics
    lines.append("## Summary Statistics")
    lines.append("")
    lines.append(format_summary_markdown(df))
    lines.append("")
    
    # SF vs Distance table
    if all(c in df.columns for c in ['sf', 'distance']):
        lines.append("## SF vs Distance Table")
        lines.append("")
        
        metric = 'received' if 'received' in df.columns else ('der' if 'der' in df.columns else None)
        
        if metric:
            lines.append(export_markdown_table(df, index='distance', columns='sf', values=metric))
        lines.append("")
    
    # Plot references
    if include_plots and plots_dir:
        lines.append("## Visualizations")
        lines.append("")
        
        # List available plots
        if plots_dir.exists():
            for plot_file in sorted(plots_dir.glob("*.png")):
                rel_path = plot_file.name
                plot_name = plot_file.stem.replace('_', ' ').title()
                lines.append(f"### {plot_name}")
                lines.append(f"![{plot_name}]({rel_path})")
                lines.append("")
    
    content = '\n'.join(lines)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding='utf-8')
    
    return output_path


def _generate_base_section(df: pd.DataFrame) -> List[str]:
    """Generate base scenario specific report sections."""
    lines = []
    
    lines.append("## Base Scenario Analysis")
    lines.append("")
    lines.append("Single end device to single gateway coverage analysis.")
    lines.append("")
    
    # Key metrics
    if 'der' in df.columns:
        lines.append(f"**Overall DER:** {df['der'].mean():.3f} ± {df['der'].std():.3f}")
    
    if 'received' in df.columns and 'sent' in df.columns:
        total_sent = df['sent'].sum()
        total_recv = df['received'].sum()
        lines.append(f"**Total Packets:** {total_recv:,.0f} / {total_sent:,.0f} "
                     f"({total_recv/total_sent*100:.1f}%)")
    
    if 'rssi_dbm' in df.columns:
        lines.append(f"**RSSI Range:** {df['rssi_dbm'].min():.1f} to {df['rssi_dbm'].max():.1f} dBm")
    
    if 'snr_db' in df.columns:
        lines.append(f"**SNR Range:** {df['snr_db'].min():.1f} to {df['snr_db'].max():.1f} dB")
    
    lines.append("")
    
    # Max range by SF
    if 'der' in df.columns and 'distance' in df.columns and 'sf' in df.columns:
        lines.append("### Maximum Range (DER ≥ 90%)")
        lines.append("")
        lines.append("| SF | Max Distance |")
        lines.append("|----|--------------|")
        
        for sf in sorted(df['sf'].dropna().unique()):
            subset = df[(df['sf'] == sf) & (df['der'] >= 0.9)]
            max_dist = subset['distance'].max() if not subset.empty else 0
            lines.append(f"| SF{int(sf)} | {max_dist:.0f}m |")
        
        lines.append("")
    
    return lines


def _generate_collision_section(df: pd.DataFrame) -> List[str]:
    """Generate collision scenario specific report sections."""
    lines = []
    
    lines.append("## Collision Scenario Analysis")
    lines.append("")
    lines.append("Two end devices with identical SF/TP competing for gateway reception.")
    lines.append("")
    lines.append("Note: `sent` and `received` are interpreted as TOTAL packet counts across both end devices.")

    # Provenance / layer selection diagnostics (helps validate correct counters)
    if 'sent_source' in df.columns or 'received_source' in df.columns:
        lines.append("")
        lines.append("### Counter Sources (Diagnostics)")
        lines.append("")
        lines.append("| Counter | Top sources (value count) |")
        lines.append("|---------|---------------------------|")
        if 'sent_source' in df.columns:
            top = df['sent_source'].value_counts().head(5)
            lines.append(f"| sent | {', '.join([f'{k}={int(v)}' for k, v in top.items()])} |")
        if 'received_source' in df.columns:
            top = df['received_source'].value_counts().head(5)
            lines.append(f"| received | {', '.join([f'{k}={int(v)}' for k, v in top.items()])} |")
        lines.append("")
    lines.append("")
    
    # Collision statistics
    if 'collision_rate' in df.columns:
        lines.append(f"**Average Collision Rate:** {df['collision_rate'].mean():.2f}")
    
    if 'd1' in df.columns and 'd2' in df.columns:
        lines.append(f"**ED1 Distance Range:** {df['d1'].min():.0f}m - {df['d1'].max():.0f}m")
        lines.append(f"**ED2 Distance:** {df['d2'].iloc[0]:.0f}m")
    
    lines.append("")
    
    # Outcome distribution
    if 'outcome' in df.columns:
        lines.append("### Outcome Distribution")
        lines.append("")
        lines.append("| Outcome | Count | Percentage |")
        lines.append("|---------|-------|------------|")
        
        total = len(df)
        for outcome in df['outcome'].unique():
            count = (df['outcome'] == outcome).sum()
            pct = count / total * 100
            lines.append(f"| {outcome} | {count} | {pct:.1f}% |")
        
        lines.append("")
    
    return lines


def _generate_capture_section(df: pd.DataFrame) -> List[str]:
    """Generate capture effect scenario specific report sections."""
    lines = []
    
    lines.append("## Capture Effect Analysis")
    lines.append("")
    lines.append("Two end devices with different SF/TP configurations, studying capture behavior.")
    lines.append("")
    lines.append("Note: `sent` and `received` are interpreted as TOTAL packet counts across both end devices.")

    # Provenance / layer selection diagnostics (helps validate correct counters)
    if 'sent_source' in df.columns or 'received_source' in df.columns:
        lines.append("")
        lines.append("### Counter Sources (Diagnostics)")
        lines.append("")
        lines.append("| Counter | Top sources (value count) |")
        lines.append("|---------|---------------------------|")
        if 'sent_source' in df.columns:
            top = df['sent_source'].value_counts().head(5)
            lines.append(f"| sent | {', '.join([f'{k}={int(v)}' for k, v in top.items()])} |")
        if 'received_source' in df.columns:
            top = df['received_source'].value_counts().head(5)
            lines.append(f"| received | {', '.join([f'{k}={int(v)}' for k, v in top.items()])} |")
        lines.append("")
    lines.append("")
    
    # Capture statistics
    if 'delta_rssi' in df.columns:
        lines.append(f"**ΔRSSI Range:** {df['delta_rssi'].min():.1f} to {df['delta_rssi'].max():.1f} dB")
    
    if 'capture_rate' in df.columns:
        lines.append(f"**Average Capture Rate:** {df['capture_rate'].mean():.2f}")
    
    if 'same_sf' in df.columns:
        same_sf_count = df['same_sf'].sum()
        diff_sf_count = (~df['same_sf']).sum()
        lines.append(f"**Same SF Cases:** {same_sf_count}")
        lines.append(f"**Different SF Cases:** {diff_sf_count}")
    
    lines.append("")
    
    # Dominance distribution
    if 'dominant' in df.columns:
        lines.append("### Dominance Distribution")
        lines.append("")
        lines.append("| Dominant | Count | Percentage |")
        lines.append("|----------|-------|------------|")
        
        total = len(df)
        for dom in df['dominant'].unique():
            count = (df['dominant'] == dom).sum()
            pct = count / total * 100
            lines.append(f"| {dom} | {count} | {pct:.1f}% |")
        
        lines.append("")
    
    return lines


def export_markdown_table(
    df: pd.DataFrame,
    index: str,
    columns: str,
    values: str,
    aggfunc: str = 'mean',
    fmt: str = '.2f',
) -> str:
    """
    Create a Markdown pivot table.
    
    Parameters
    ----------
    df : DataFrame
        Source data
    index : str
        Row index column
    columns : str
        Column header column
    values : str
        Values column
    aggfunc : str
        Aggregation function: 'mean', 'sum', 'count'
    fmt : str
        Format string for values
    
    Returns
    -------
    str
        Markdown table string
    """
    if df.empty or not all(c in df.columns for c in [index, columns, values]):
        return "*No data*"
    
    # Create pivot
    pivot = df.pivot_table(
        values=values,
        index=index,
        columns=columns,
        aggfunc=aggfunc,
        fill_value=0,
    )
    
    # Sort
    pivot = pivot.sort_index()
    pivot = pivot.reindex(sorted(pivot.columns), axis=1)
    
    # Build Markdown table
    lines = []
    
    # Header
    col_headers = [f'SF{int(c)}' if columns == 'sf' else str(c) for c in pivot.columns]
    header = f"| {index.title()} | " + " | ".join(col_headers) + " |"
    lines.append(header)
    
    # Separator
    sep = "|" + "|".join(["-" * max(len(h) + 2, 5) for h in [index.title()] + col_headers]) + "|"
    lines.append(sep)
    
    # Data rows
    for idx_val in pivot.index:
        row_data = [f"{idx_val}"]
        
        for col in pivot.columns:
            val = pivot.loc[idx_val, col]
            if pd.isna(val):
                row_data.append("-")
            elif isinstance(val, (int, float)):
                row_data.append(f"{val:{fmt}}")
            else:
                row_data.append(str(val))
        
        lines.append("| " + " | ".join(row_data) + " |")
    
    return '\n'.join(lines)


def format_summary_markdown(df: pd.DataFrame) -> str:
    """
    Format DataFrame summary statistics as Markdown.
    
    Parameters
    ----------
    df : DataFrame
        Data to summarize
    
    Returns
    -------
    str
        Markdown formatted summary
    """
    if df.empty:
        return "*No data*"
    
    lines = []
    
    # Numeric columns summary
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    
    # Key metrics to highlight
    highlight_cols = ['der', 'plr', 'received', 'sent', 'rssi_dbm', 'snr_db', 
                      'collision_rate', 'capture_rate', 'delta_rssi']
    
    cols_to_show = [c for c in highlight_cols if c in numeric_cols][:6]  # Max 6
    
    if not cols_to_show:
        cols_to_show = numeric_cols[:6]
    
    if not cols_to_show:
        return "*No numeric data*"
    
    lines.append("| Metric | Mean | Std | Min | Max |")
    lines.append("|--------|------|-----|-----|-----|")
    
    for col in cols_to_show:
        mean = df[col].mean()
        std = df[col].std()
        min_val = df[col].min()
        max_val = df[col].max()
        
        # Choose format based on value magnitude
        if abs(mean) > 100:
            fmt = '.0f'
        elif abs(mean) > 1:
            fmt = '.2f'
        else:
            fmt = '.3f'
        
        lines.append(f"| {col} | {mean:{fmt}} | {std:{fmt}} | {min_val:{fmt}} | {max_val:{fmt}} |")
    
    return '\n'.join(lines)


def generate_comparison_markdown(
    results_dict: Dict[str, pd.DataFrame],
    output_path: Path,
    title: str = "Model Comparison",
) -> Path:
    """
    Generate a comparison report across multiple models/scenarios.
    
    Parameters
    ----------
    results_dict : dict
        {name: DataFrame} mapping for comparison
    output_path : Path
        Output file path
    title : str
        Report title
    
    Returns
    -------
    Path
        Path to the created Markdown file
    """
    lines = []
    
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    
    for name, df in results_dict.items():
        lines.append(f"## {name}")
        lines.append("")
        
        if df.empty:
            lines.append("*No data*")
            lines.append("")
            continue
        
        lines.append(f"**Records:** {len(df)}")
        
        # Key metrics
        metrics_summary = []
        if 'der' in df.columns:
            metrics_summary.append(f"DER: {df['der'].mean():.3f}")
        if 'received' in df.columns:
            metrics_summary.append(f"Packets: {df['received'].sum():,.0f}")
        if 'rssi_dbm' in df.columns:
            metrics_summary.append(f"RSSI: {df['rssi_dbm'].mean():.1f} dBm")
        
        if metrics_summary:
            lines.append(f"**Summary:** {' | '.join(metrics_summary)}")
        
        lines.append("")
        lines.append(format_summary_markdown(df))
        lines.append("")
    
    content = '\n'.join(lines)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding='utf-8')
    
    return output_path
