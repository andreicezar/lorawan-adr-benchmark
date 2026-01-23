"""
flora_analysis/plots/lineplots.py

Line plot visualizations for FLoRa analysis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..config import (
    COLORS_SF, MARKERS_SF, SF_RANGE,
    SENSITIVITY, SNR_THRESHOLD, CAPTURE_THRESHOLD_DB,
    get_color_for_sf, get_marker_for_sf,
)


def plot_der_vs_distance(df: pd.DataFrame, output_path: Path,
                         tp_filter: Optional[int] = None,
                         group_by: str = 'sf',
                         title: Optional[str] = None) -> Optional[Path]:
    """
    Plot DER vs Distance with lines for each SF (or other grouping).
    
    Args:
        df: DataFrame with distance, der, and grouping columns
        output_path: Output file path
        tp_filter: Optional TP value filter
        group_by: Column to group lines by (default: 'sf')
        title: Optional custom title
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'distance' not in df.columns:
        return None
    
    value_col = 'der' if 'der' in df.columns else 'received'
    if value_col not in df.columns:
        return None
    
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if data.empty:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if group_by in data.columns:
        for group_val in sorted(data[group_by].unique()):
            subset = data[data[group_by] == group_val]
            
            # Aggregate by distance to avoid sawtooth from multiple TP values
            # Use mean DER at each distance for this SF
            agg = subset.groupby('distance')[value_col].mean().reset_index()
            agg = agg.sort_values('distance')
            
            if group_by == 'sf':
                color = get_color_for_sf(int(group_val))
                marker = get_marker_for_sf(int(group_val))
                label = f'SF{int(group_val)}'
            else:
                idx = list(sorted(data[group_by].unique())).index(group_val)
                color = COLORS_SF[idx % len(COLORS_SF)]
                marker = MARKERS_SF[idx % len(MARKERS_SF)]
                label = f'{group_by}={group_val}'
            
            ax.plot(
                agg['distance'],
                agg[value_col],
                marker=marker,
                linewidth=2,
                markersize=8,
                label=label,
                color=color
            )
    else:
        data_sorted = data.sort_values('distance')
        ax.plot(
            data_sorted['distance'],
            data_sorted[value_col],
            marker='o',
            linewidth=2,
            markersize=8
        )
    
    ax.set_xlabel('Distance (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('DER' if value_col == 'der' else 'Packets Received',
                  fontsize=12, fontweight='bold')
    
    if title:
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    else:
        title_str = 'DER vs Distance by Spreading Factor'
        if tp_filter is not None:
            title_str += f' (TP={tp_filter} dBm)'
        ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_ylim(bottom=0)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_rssi_vs_distance(df: pd.DataFrame, output_path: Path,
                          show_sensitivity: bool = True,
                          tp_filter: Optional[int] = None) -> Optional[Path]:
    """
    Plot RSSI vs Distance with sensitivity thresholds.
    
    Args:
        df: DataFrame with distance, rssi_dbm columns
        output_path: Output file path
        show_sensitivity: Whether to show sensitivity lines
        tp_filter: Optional TP value filter
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'rssi_dbm' not in df.columns:
        return None
    
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if data.empty or data['rssi_dbm'].isna().all():
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if 'sf' in data.columns:
        for sf in sorted(data['sf'].unique()):
            subset = data[data['sf'] == sf]
            if subset['rssi_dbm'].isna().all():
                continue
            
            # Aggregate by distance to get mean RSSI at each distance for this SF
            agg = subset.groupby('distance')['rssi_dbm'].mean().reset_index()
            agg = agg.sort_values('distance')
            
            color = get_color_for_sf(int(sf))
            marker = get_marker_for_sf(int(sf))
            
            ax.plot(
                agg['distance'],
                agg['rssi_dbm'],
                marker=marker,
                linewidth=2,
                markersize=8,
                label=f'SF{int(sf)}',
                color=color
            )
    else:
        data_sorted = data.sort_values('distance')
        ax.plot(
            data_sorted['distance'],
            data_sorted['rssi_dbm'],
            marker='o',
            linewidth=2,
            markersize=8
        )
    
    # Add sensitivity lines
    if show_sensitivity:
        x_range = [data['distance'].min(), data['distance'].max()]
        for sf in SF_RANGE:
            sens = SENSITIVITY[sf]
            ax.axhline(y=sens, linestyle='--', alpha=0.5,
                       color=get_color_for_sf(sf),
                       label=f'Sens SF{sf}: {sens}dBm' if sf in [7, 12] else None)
    
    ax.set_xlabel('Distance (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('RSSI (dBm)', fontsize=12, fontweight='bold')
    
    title_str = 'RSSI vs Distance'
    if tp_filter is not None:
        title_str += f' (TP={tp_filter} dBm)'
    ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_snr_vs_distance(df: pd.DataFrame, output_path: Path,
                         show_threshold: bool = True,
                         tp_filter: Optional[int] = None) -> Optional[Path]:
    """
    Plot SNR vs Distance with demodulation thresholds.
    
    Args:
        df: DataFrame with distance, snr_db columns
        output_path: Output file path
        show_threshold: Whether to show demodulation thresholds
        tp_filter: Optional TP value filter
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'snr_db' not in df.columns:
        return None
    
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if data.empty or data['snr_db'].isna().all():
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if 'sf' in data.columns:
        for sf in sorted(data['sf'].unique()):
            subset = data[data['sf'] == sf]
            if subset['snr_db'].isna().all():
                continue
            
            # Aggregate by distance to get mean SNR at each distance for this SF
            agg = subset.groupby('distance')['snr_db'].mean().reset_index()
            agg = agg.sort_values('distance')
            
            color = get_color_for_sf(int(sf))
            marker = get_marker_for_sf(int(sf))
            
            ax.plot(
                agg['distance'],
                agg['snr_db'],
                marker=marker,
                linewidth=2,
                markersize=8,
                label=f'SF{int(sf)}',
                color=color
            )
            
            # Add threshold for this SF
            if show_threshold:
                thresh = SNR_THRESHOLD[int(sf)]
                ax.axhline(y=thresh, linestyle=':', alpha=0.4, color=color)
    else:
        data_sorted = data.sort_values('distance')
        ax.plot(
            data_sorted['distance'],
            data_sorted['snr_db'],
            marker='o',
            linewidth=2,
            markersize=8
        )
    
    ax.set_xlabel('Distance (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('SNR (dB)', fontsize=12, fontweight='bold')
    
    title_str = 'SNR vs Distance'
    if tp_filter is not None:
        title_str += f' (TP={tp_filter} dBm)'
    ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_collision_vs_distance(df: pd.DataFrame, output_path: Path,
                               ed2_distance: float = 3000.0,
                               value_col: str = 'collision_rate') -> Optional[Path]:
    """
    Plot collision metric vs ED1 distance.
    
    Args:
        df: DataFrame with d1 and collision metric columns
        output_path: Output file path
        ed2_distance: ED2 fixed distance (for annotation)
        value_col: Column to plot
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'd1' not in df.columns:
        return None
    
    if value_col not in df.columns:
        value_col = 'der'  # fallback
    
    if value_col not in df.columns:
        return None
    
    data = df.copy()
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if 'sf' in data.columns:
        for sf in sorted(data['sf'].unique()):
            subset = data[data['sf'] == sf].sort_values('d1')
            
            color = get_color_for_sf(int(sf))
            marker = get_marker_for_sf(int(sf))
            
            ax.plot(
                subset['d1'],
                subset[value_col],
                marker=marker,
                linewidth=2,
                markersize=8,
                label=f'SF{int(sf)}',
                color=color
            )
    else:
        data_sorted = data.sort_values('d1')
        ax.plot(
            data_sorted['d1'],
            data_sorted[value_col],
            marker='o',
            linewidth=2,
            markersize=8
        )
    
    # Mark ED2 distance
    ax.axvline(x=ed2_distance, linestyle='--', color='red', alpha=0.7,
               label=f'ED2 @ {ed2_distance}m')
    
    ax.set_xlabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel(value_col.replace('_', ' ').title(), fontsize=12, fontweight='bold')
    ax.set_title(f'{value_col.replace("_", " ").title()} vs ED1 Distance',
                 fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_capture_vs_delta_rssi(df: pd.DataFrame, output_path: Path,
                               threshold_db: float = CAPTURE_THRESHOLD_DB) -> Optional[Path]:
    """
    Plot capture success vs ΔRSSI.
    
    Args:
        df: DataFrame with delta_rssi and der columns
        output_path: Output file path
        threshold_db: Capture threshold for annotation
    
    Returns:
        Path to created file or None on failure
    """
    rssi_col = 'delta_rssi' if 'delta_rssi' in df.columns else 'delta_rssi_predicted'
    
    if df.empty or rssi_col not in df.columns or 'der' not in df.columns:
        return None
    
    data = df.copy()
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Separate by SF relationship if available
    if 'same_sf' in data.columns:
        same_sf = data[data['same_sf'] == True]
        diff_sf = data[data['same_sf'] == False]
        
        if not same_sf.empty:
            ax.scatter(same_sf[rssi_col], same_sf['der'],
                       marker='o', s=80, alpha=0.7, label='Same SF',
                       color='#d62728')
        
        if not diff_sf.empty:
            ax.scatter(diff_sf[rssi_col], diff_sf['der'],
                       marker='^', s=80, alpha=0.7, label='Different SF',
                       color='#2ca02c')
    else:
        ax.scatter(data[rssi_col], data['der'],
                   marker='o', s=80, alpha=0.7)
    
    # Add threshold lines
    ax.axvline(x=threshold_db, linestyle='--', color='gray', alpha=0.7,
               label=f'+{threshold_db}dB threshold')
    ax.axvline(x=-threshold_db, linestyle='--', color='gray', alpha=0.7,
               label=f'-{threshold_db}dB threshold')
    
    # Shade capture zones
    xlim = ax.get_xlim()
    ax.axvspan(threshold_db, xlim[1], alpha=0.1, color='blue', label='ED1 capture zone')
    ax.axvspan(xlim[0], -threshold_db, alpha=0.1, color='orange', label='ED2 capture zone')
    ax.axvspan(-threshold_db, threshold_db, alpha=0.1, color='red', label='Collision zone')
    ax.set_xlim(xlim)
    
    ax.set_xlabel('ΔRSSI (dB) [RSSI_ED1 - RSSI_ED2]', fontsize=12, fontweight='bold')
    ax.set_ylabel('DER', fontsize=12, fontweight='bold')
    ax.set_title('Capture Effect: DER vs RSSI Difference',
                 fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_ylim(0, 1.05)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_throughput_vs_distance(df: pd.DataFrame, output_path: Path,
                                tp_filter: Optional[int] = None) -> Optional[Path]:
    """
    Plot throughput vs distance.
    
    Args:
        df: DataFrame with distance and throughput_bps columns
        output_path: Output file path
        tp_filter: Optional TP value filter
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'throughput_bps' not in df.columns:
        return None
    
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if data.empty:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if 'sf' in data.columns:
        for sf in sorted(data['sf'].unique()):
            subset = data[data['sf'] == sf].sort_values('distance')
            
            color = get_color_for_sf(int(sf))
            marker = get_marker_for_sf(int(sf))
            
            ax.plot(
                subset['distance'],
                subset['throughput_bps'],
                marker=marker,
                linewidth=2,
                markersize=8,
                label=f'SF{int(sf)}',
                color=color
            )
    else:
        data_sorted = data.sort_values('distance')
        ax.plot(
            data_sorted['distance'],
            data_sorted['throughput_bps'],
            marker='o',
            linewidth=2,
            markersize=8
        )
    
    ax.set_xlabel('Distance (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Throughput (bps)', fontsize=12, fontweight='bold')
    
    title_str = 'Effective Throughput vs Distance'
    if tp_filter is not None:
        title_str += f' (TP={tp_filter} dBm)'
    ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_ylim(bottom=0)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path
