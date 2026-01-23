"""
FLoRa Analysis - Comparison Plots
=================================
Cross-scenario, SF comparison, and model comparison plots.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Import color scheme from config
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    get_color_for_sf,
    get_marker_for_sf,
    COLORS_SF,
    MARKERS_SF,
)


def plot_scenario_comparison(
    data_dict: Dict[str, pd.DataFrame],
    output_path: Path,
    metric: str = 'der',
    title: Optional[str] = None,
) -> None:
    """
    Compare a metric across multiple scenarios (BASE, COLLISION, CAPTURE).
    
    Parameters
    ----------
    data_dict : dict
        {scenario_name: DataFrame} mapping, each with 'distance', 'sf', metric columns
    output_path : Path
        Output file path for the figure
    metric : str
        Metric column to compare: 'der', 'plr', 'received', etc.
    title : str, optional
        Custom title
    """
    if not data_dict:
        return
    
    n_scenarios = len(data_dict)
    fig, axes = plt.subplots(1, n_scenarios, figsize=(6 * n_scenarios, 5), sharey=True)
    
    if n_scenarios == 1:
        axes = [axes]
    
    for ax, (scenario_name, df) in zip(axes, data_dict.items()):
        if df.empty or metric not in df.columns:
            ax.text(0.5, 0.5, f'No {metric} data', ha='center', va='center', transform=ax.transAxes)
            ax.set_title(scenario_name)
            continue
        
        # Group by SF
        for sf in sorted(df['sf'].dropna().unique()):
            sf_int = int(sf)
            subset = df[df['sf'] == sf].sort_values('distance')
            
            if subset.empty or 'distance' not in subset.columns:
                continue
            
            ax.plot(
                subset['distance'],
                subset[metric],
                marker=get_marker_for_sf(sf_int),
                color=get_color_for_sf(sf_int),
                linewidth=1.5,
                markersize=6,
                label=f'SF{sf_int}',
            )
        
        ax.set_xlabel('Distance (m)', fontsize=10)
        ax.set_title(scenario_name, fontsize=11, fontweight='bold')
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.legend(fontsize=8, loc='best')
    
    axes[0].set_ylabel(metric.upper(), fontsize=10)
    
    if title:
        fig.suptitle(title, fontsize=12, fontweight='bold', y=1.02)
    else:
        fig.suptitle(f'{metric.upper()} Comparison Across Scenarios', fontsize=12, fontweight='bold', y=1.02)
    
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)


def plot_sf_comparison(
    df: pd.DataFrame,
    output_path: Path,
    metric: str = 'der',
    aggregate: str = 'mean',
    title: Optional[str] = None,
) -> None:
    """
    Bar chart comparing a metric across spreading factors.
    
    Parameters
    ----------
    df : DataFrame
        Data with 'sf' and metric columns
    output_path : Path
        Output file path
    metric : str
        Metric to aggregate and compare
    aggregate : str
        Aggregation function: 'mean', 'max', 'sum'
    title : str, optional
        Custom title
    """
    if df.empty or 'sf' not in df.columns or metric not in df.columns:
        return
    
    # Aggregate by SF
    if aggregate == 'mean':
        agg_df = df.groupby('sf')[metric].mean().reset_index()
    elif aggregate == 'max':
        agg_df = df.groupby('sf')[metric].max().reset_index()
    elif aggregate == 'sum':
        agg_df = df.groupby('sf')[metric].sum().reset_index()
    else:
        agg_df = df.groupby('sf')[metric].mean().reset_index()
    
    agg_df = agg_df.sort_values('sf')
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    sfs = agg_df['sf'].astype(int).tolist()
    values = agg_df[metric].tolist()
    colors = [get_color_for_sf(sf) for sf in sfs]
    
    bars = ax.bar(
        [f'SF{sf}' for sf in sfs],
        values,
        color=colors,
        edgecolor='black',
        linewidth=0.5,
    )
    
    # Add value labels on bars
    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax.annotate(
            f'{val:.2f}' if val < 100 else f'{val:.0f}',
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=9,
        )
    
    ax.set_xlabel('Spreading Factor', fontsize=11, fontweight='bold')
    ax.set_ylabel(f'{aggregate.title()} {metric.upper()}', fontsize=11, fontweight='bold')
    
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold', pad=15)
    else:
        ax.set_title(f'{metric.upper()} by Spreading Factor ({aggregate.title()})', 
                     fontsize=12, fontweight='bold', pad=15)
    
    ax.grid(True, axis='y', alpha=0.3, linestyle='--')
    
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)


def plot_model_comparison(
    data_dict: Dict[str, pd.DataFrame],
    output_path: Path,
    metric: str = 'der',
    sf_filter: Optional[int] = None,
    title: Optional[str] = None,
) -> None:
    """
    Compare a metric across different path loss models.
    
    Parameters
    ----------
    data_dict : dict
        {model_name: DataFrame} mapping
    output_path : Path
        Output file path
    metric : str
        Metric column to compare
    sf_filter : int, optional
        If provided, only plot this SF
    title : str, optional
        Custom title
    """
    if not data_dict:
        return
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    linestyles = ['-', '--', '-.', ':', '-', '--']
    model_colors = plt.cm.Set1(np.linspace(0, 1, len(data_dict)))
    
    for (model_name, df), color, ls in zip(data_dict.items(), model_colors, linestyles):
        if df.empty or metric not in df.columns:
            continue
        
        # Filter by SF if specified
        if sf_filter is not None:
            df = df[df['sf'] == sf_filter]
        
        if df.empty:
            continue
        
        # If multiple SFs, average them at each distance
        if 'distance' in df.columns:
            agg = df.groupby('distance')[metric].mean().reset_index()
            agg = agg.sort_values('distance')
            
            ax.plot(
                agg['distance'],
                agg[metric],
                linestyle=ls,
                color=color,
                linewidth=2,
                marker='o',
                markersize=5,
                label=model_name,
            )
    
    ax.set_xlabel('Distance (m)', fontsize=11, fontweight='bold')
    ax.set_ylabel(metric.upper(), fontsize=11, fontweight='bold')
    
    sf_str = f' (SF{sf_filter})' if sf_filter else ''
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold', pad=15)
    else:
        ax.set_title(f'{metric.upper()} vs Distance by Path Loss Model{sf_str}', 
                     fontsize=12, fontweight='bold', pad=15)
    
    ax.legend(fontsize=10, loc='best')
    ax.grid(True, alpha=0.3, linestyle='--')
    
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)


def plot_max_range_comparison(
    df: pd.DataFrame,
    output_path: Path,
    der_threshold: float = 0.9,
    title: Optional[str] = None,
) -> None:
    """
    Bar chart showing maximum communication range at a given DER threshold.
    
    Parameters
    ----------
    df : DataFrame
        Data with 'distance', 'sf', 'der' columns
    output_path : Path
        Output file path
    der_threshold : float
        Minimum DER to consider a distance "reachable"
    title : str, optional
        Custom title
    """
    if df.empty or 'distance' not in df.columns or 'sf' not in df.columns or 'der' not in df.columns:
        return
    
    # Find max distance where DER >= threshold for each SF
    max_ranges = []
    for sf in sorted(df['sf'].dropna().unique()):
        sf_int = int(sf)
        subset = df[(df['sf'] == sf) & (df['der'] >= der_threshold)]
        
        if subset.empty:
            max_dist = 0
        else:
            max_dist = subset['distance'].max()
        
        max_ranges.append({'sf': sf_int, 'max_distance': max_dist})
    
    range_df = pd.DataFrame(max_ranges)
    
    if range_df.empty:
        return
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    sfs = range_df['sf'].tolist()
    distances = range_df['max_distance'].tolist()
    colors = [get_color_for_sf(sf) for sf in sfs]
    
    bars = ax.bar(
        [f'SF{sf}' for sf in sfs],
        distances,
        color=colors,
        edgecolor='black',
        linewidth=0.5,
    )
    
    # Add value labels
    for bar, dist in zip(bars, distances):
        height = bar.get_height()
        ax.annotate(
            f'{dist:.0f}m',
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3),
            textcoords='offset points',
            ha='center',
            va='bottom',
            fontsize=9,
        )
    
    ax.set_xlabel('Spreading Factor', fontsize=11, fontweight='bold')
    ax.set_ylabel('Maximum Distance (m)', fontsize=11, fontweight='bold')
    
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold', pad=15)
    else:
        ax.set_title(f'Maximum Range at DER ≥ {der_threshold*100:.0f}%', 
                     fontsize=12, fontweight='bold', pad=15)
    
    ax.grid(True, axis='y', alpha=0.3, linestyle='--')
    
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)


def plot_tp_sweep(
    df: pd.DataFrame,
    output_path: Path,
    metric: str = 'der',
    sf_filter: Optional[int] = None,
    distance_filter: Optional[float] = None,
    title: Optional[str] = None,
) -> None:
    """
    Plot metric vs transmit power for different SFs or distances.
    
    Parameters
    ----------
    df : DataFrame
        Data with 'tp', 'sf', metric columns, optionally 'distance'
    output_path : Path
        Output file path
    metric : str
        Metric to plot
    sf_filter : int, optional
        If provided, only plot this SF (then group by distance)
    distance_filter : float, optional
        If provided, only plot this distance (then group by SF)
    title : str, optional
        Custom title
    """
    if df.empty or 'tp' not in df.columns or metric not in df.columns:
        return
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if sf_filter is not None:
        # Single SF, multiple distances
        df_filt = df[df['sf'] == sf_filter]
        
        if 'distance' not in df_filt.columns or df_filt.empty:
            return
        
        distances = sorted(df_filt['distance'].dropna().unique())
        cmap = plt.cm.viridis(np.linspace(0, 1, len(distances)))
        
        for dist, color in zip(distances, cmap):
            subset = df_filt[df_filt['distance'] == dist].sort_values('tp')
            ax.plot(
                subset['tp'],
                subset[metric],
                marker='o',
                color=color,
                linewidth=1.5,
                markersize=5,
                label=f'{dist:.0f}m',
            )
        
        ax.set_title(f'SF{sf_filter}: {metric.upper()} vs Transmit Power', fontsize=12, fontweight='bold')
    
    elif distance_filter is not None:
        # Single distance, multiple SFs
        df_filt = df[df['distance'] == distance_filter]
        
        if 'sf' not in df_filt.columns or df_filt.empty:
            return
        
        for sf in sorted(df_filt['sf'].dropna().unique()):
            sf_int = int(sf)
            subset = df_filt[df_filt['sf'] == sf].sort_values('tp')
            ax.plot(
                subset['tp'],
                subset[metric],
                marker=get_marker_for_sf(sf_int),
                color=get_color_for_sf(sf_int),
                linewidth=1.5,
                markersize=6,
                label=f'SF{sf_int}',
            )
        
        ax.set_title(f'd={distance_filter:.0f}m: {metric.upper()} vs Transmit Power', 
                     fontsize=12, fontweight='bold')
    
    else:
        # Average across distances for each SF
        for sf in sorted(df['sf'].dropna().unique()):
            sf_int = int(sf)
            subset = df[df['sf'] == sf].groupby('tp')[metric].mean().reset_index()
            subset = subset.sort_values('tp')
            
            ax.plot(
                subset['tp'],
                subset[metric],
                marker=get_marker_for_sf(sf_int),
                color=get_color_for_sf(sf_int),
                linewidth=1.5,
                markersize=6,
                label=f'SF{sf_int}',
            )
    
    ax.set_xlabel('Transmit Power (dBm)', fontsize=11, fontweight='bold')
    ax.set_ylabel(metric.upper(), fontsize=11, fontweight='bold')
    
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold')
    
    ax.legend(fontsize=9, loc='best')
    ax.grid(True, alpha=0.3, linestyle='--')
    
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)


def plot_sf_distance_matrix(
    df: pd.DataFrame,
    output_path: Path,
    metric: str = 'received',
    tp_filter: Optional[int] = None,
    title: Optional[str] = None,
) -> None:
    """
    Grid of subplots: one per SF, showing metric vs distance.
    
    Parameters
    ----------
    df : DataFrame
        Data with 'distance', 'sf', metric columns
    output_path : Path
        Output file path
    metric : str
        Metric to plot
    tp_filter : int, optional
        Filter to specific transmit power
    title : str, optional
        Custom title
    """
    if df.empty or 'sf' not in df.columns or 'distance' not in df.columns:
        return
    
    if tp_filter is not None and 'tp' in df.columns:
        df = df[df['tp'] == tp_filter]
    
    sfs = sorted(df['sf'].dropna().unique())
    n_sfs = len(sfs)
    
    if n_sfs == 0:
        return
    
    ncols = min(3, n_sfs)
    nrows = (n_sfs + ncols - 1) // ncols
    
    fig, axes = plt.subplots(nrows, ncols, figsize=(5 * ncols, 4 * nrows), squeeze=False)
    axes = axes.flatten()
    
    for i, sf in enumerate(sfs):
        ax = axes[i]
        sf_int = int(sf)
        subset = df[df['sf'] == sf].sort_values('distance')
        
        if subset.empty or metric not in subset.columns:
            ax.text(0.5, 0.5, 'No data', ha='center', va='center', transform=ax.transAxes)
        else:
            ax.plot(
                subset['distance'],
                subset[metric],
                marker=get_marker_for_sf(sf_int),
                color=get_color_for_sf(sf_int),
                linewidth=1.5,
                markersize=5,
            )
        
        ax.set_title(f'SF{sf_int}', fontsize=11, fontweight='bold')
        ax.set_xlabel('Distance (m)', fontsize=9)
        ax.set_ylabel(metric, fontsize=9)
        ax.grid(True, alpha=0.3, linestyle='--')
    
    # Hide unused subplots
    for j in range(i + 1, len(axes)):
        axes[j].set_visible(False)
    
    tp_str = f' (TP={tp_filter}dBm)' if tp_filter else ''
    if title:
        fig.suptitle(title, fontsize=13, fontweight='bold', y=1.02)
    else:
        fig.suptitle(f'{metric.title()} vs Distance by SF{tp_str}', fontsize=13, fontweight='bold', y=1.02)
    
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
