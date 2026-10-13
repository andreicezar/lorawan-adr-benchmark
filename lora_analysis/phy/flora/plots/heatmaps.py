"""
Heatmap plotting functions.
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional

from ..config import CMAP, SENSITIVITY, SNR_THRESHOLD


def _setup_plot(figsize=(12, 8)):
    """Common plot setup."""
    plt.figure(figsize=figsize)
    plt.style.use('seaborn-v0_8-whitegrid')


def _save_plot(path: Path, dpi: int = 300):
    """Save and close plot."""
    plt.tight_layout()
    plt.savefig(path, dpi=dpi, bbox_inches='tight')
    plt.close()


def plot_der_heatmap(df: pd.DataFrame, output_path: Path, 
                     title: Optional[str] = None,
                     tp_filter: Optional[int] = None) -> Path:
    """
    Plot DER heatmap: Distance vs SF.
    
    Args:
        df: DataFrame with distance, sf, der columns
        output_path: Where to save the plot
        title: Optional custom title
        tp_filter: Optional filter for specific TP
    
    Returns:
        Path to saved plot
    """
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if data.empty:
        return None
    
    # Pivot for heatmap
    pivot = data.pivot_table(
        values='der',
        index='distance',
        columns='sf',
        aggfunc='mean'
    )
    
    # Ensure all SFs present
    for sf in range(7, 13):
        if sf not in pivot.columns:
            pivot[sf] = np.nan
    pivot = pivot[[sf for sf in range(7, 13)]].sort_index()
    
    _setup_plot(figsize=(12, 10))
    
    # Plot
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.2f',
        cmap=CMAP['default'],
        cbar_kws={'label': 'Delivery Rate (DER_extr)'},
        linewidths=0.5,
        linecolor='gray',
        vmin=0,
        vmax=1
    )
    
    # Labels
    if title:
        plt.title(title, fontsize=14, fontweight='bold')
    else:
        tp_str = f" (TP={tp_filter}dBm)" if tp_filter else ""
        plt.title(f'Delivery Rate by Distance and SF{tp_str}', fontsize=14, fontweight='bold')
    
    plt.xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    plt.ylabel('Distance (m)', fontsize=12, fontweight='bold')
    
    # Rename columns for display
    plt.gca().set_xticklabels([f'SF{sf}' for sf in range(7, 13)])
    
    _save_plot(output_path)
    return output_path


def plot_rssi_heatmap(df: pd.DataFrame, output_path: Path,
                      title: Optional[str] = None,
                      tp_filter: Optional[int] = None) -> Path:
    """
    Plot RSSI heatmap: Distance vs SF.
    """
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if 'rssi_dbm' not in data.columns or data['rssi_dbm'].isna().all():
        return None
    
    pivot = data.pivot_table(
        values='rssi_dbm',
        index='distance',
        columns='sf',
        aggfunc='mean'
    )
    
    for sf in range(7, 13):
        if sf not in pivot.columns:
            pivot[sf] = np.nan
    pivot = pivot[[sf for sf in range(7, 13)]].sort_index()
    
    _setup_plot(figsize=(12, 10))
    
    # Get sensitivity range for color normalization
    sens_min = min(SENSITIVITY.values())
    sens_max = max(SENSITIVITY.values())
    
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.1f',
        cmap=CMAP['rssi'],
        cbar_kws={'label': 'RSSI (dBm)'},
        linewidths=0.5,
        linecolor='gray'
    )
    
    if title:
        plt.title(title, fontsize=14, fontweight='bold')
    else:
        tp_str = f" (TP={tp_filter}dBm)" if tp_filter else ""
        plt.title(f'RSSI by Distance and SF{tp_str}', fontsize=14, fontweight='bold')
    
    plt.xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    plt.ylabel('Distance (m)', fontsize=12, fontweight='bold')
    plt.gca().set_xticklabels([f'SF{sf}' for sf in range(7, 13)])
    
    _save_plot(output_path)
    return output_path


def plot_snr_heatmap(df: pd.DataFrame, output_path: Path,
                     title: Optional[str] = None,
                     tp_filter: Optional[int] = None) -> Path:
    """
    Plot SNR heatmap: Distance vs SF.
    """
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if 'snr_db' not in data.columns or data['snr_db'].isna().all():
        return None
    
    pivot = data.pivot_table(
        values='snr_db',
        index='distance',
        columns='sf',
        aggfunc='mean'
    )
    
    for sf in range(7, 13):
        if sf not in pivot.columns:
            pivot[sf] = np.nan
    pivot = pivot[[sf for sf in range(7, 13)]].sort_index()
    
    _setup_plot(figsize=(12, 10))
    
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.1f',
        cmap=CMAP['snr'],
        cbar_kws={'label': 'SNR (dB)'},
        linewidths=0.5,
        linecolor='gray',
        center=0
    )
    
    if title:
        plt.title(title, fontsize=14, fontweight='bold')
    else:
        tp_str = f" (TP={tp_filter}dBm)" if tp_filter else ""
        plt.title(f'SNR by Distance and SF{tp_str}', fontsize=14, fontweight='bold')
    
    plt.xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    plt.ylabel('Distance (m)', fontsize=12, fontweight='bold')
    plt.gca().set_xticklabels([f'SF{sf}' for sf in range(7, 13)])
    
    _save_plot(output_path)
    return output_path


def plot_collision_heatmap(df: pd.DataFrame, output_path: Path,
                           title: Optional[str] = None) -> Path:
    """
    Plot collision rate heatmap: d1 vs d2.
    
    For collision scenario with 2 EDs.
    """
    if 'd1' not in df.columns or 'd2' not in df.columns:
        return None
    
    if 'collision_rate' not in df.columns:
        return None
    
    pivot = df.pivot_table(
        values='collision_rate',
        index='d1',
        columns='d2',
        aggfunc='mean'
    )
    
    _setup_plot(figsize=(12, 10))
    
    # Fix the color scale to 0..100 so colors are comparable across runs.
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.1f',
        cmap=CMAP['collision'],
        cbar_kws={'label': 'Collision Rate (%)'},
        linewidths=0.5,
        linecolor='gray',
        vmin=0,
        vmax=100,
    )
    
    if title:
        plt.title(title, fontsize=14, fontweight='bold')
    else:
        plt.title('Collision Rate by ED Distances', fontsize=14, fontweight='bold')
    
    plt.xlabel('ED2 Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    
    _save_plot(output_path)
    return output_path


def plot_dominance_heatmap(df: pd.DataFrame, output_path: Path,
                           title: Optional[str] = None,
                           threshold_db: float = 6.0) -> Path:
    """
    Plot dominance zone heatmap for capture effect scenario.
    
    Shows which ED dominates at each (d1, d2) combination.
    """
    if 'delta_rssi' not in df.columns:
        return None
    
    # Create dominance classification
    data = df.copy()
    data['zone'] = np.where(
        data['delta_rssi'] >= threshold_db, 2,  # ED1 dominant
        np.where(data['delta_rssi'] <= -threshold_db, 0, 1)  # ED2 dominant, collision zone
    )
    
    pivot = data.pivot_table(
        values='zone',
        index='d1',
        columns='d2',
        aggfunc='mean'
    )
    
    _setup_plot(figsize=(12, 10))
    
    # Custom colormap: ED2 (blue) - Collision (yellow) - ED1 (red)
    sns.heatmap(
        pivot,
        cmap=CMAP['capture'],
        cbar_kws={'label': 'Dominant (0=ED2, 1=Collision, 2=ED1)'},
        linewidths=0.5,
        linecolor='gray',
        vmin=0,
        vmax=2
    )
    
    if title:
        plt.title(title, fontsize=14, fontweight='bold')
    else:
        plt.title(f'Dominance Zones (threshold={threshold_db}dB)', fontsize=14, fontweight='bold')
    
    plt.xlabel('ED2 Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    
    _save_plot(output_path)
    return output_path


def plot_outcome_heatmap(df: pd.DataFrame, output_path: Path,
                         title: Optional[str] = None) -> Path:
    """
    Plot actual outcome heatmap (who actually won, not predicted).
    """
    if 'outcome' not in df.columns:
        return None
    
    # Encode outcomes numerically
    outcome_map = {'BOTH_LOST': 0, 'ED2_WIN': 1, 'ED1_WIN': 2, 'BOTH_OK': 3}
    data = df.copy()
    data['outcome_num'] = data['outcome'].map(outcome_map).fillna(0)
    
    if 'd1' not in data.columns:
        return None
    
    # The dataset may contain multiple configs (SF/TP) per distance-pair.
    # Use the *most frequent* (mode) outcome per cell. This avoids "fractional"
    # outcomes (e.g., 1.5) which are just means of mixed outcomes.
    def _mode(series):
        vc = series.value_counts()
        return float(vc.idxmax()) if not vc.empty else float('nan')

    pivot = data.pivot_table(
        values='outcome_num',
        index='d1',
        columns='d2' if 'd2' in data.columns else 'sf',
        aggfunc=_mode
    )
    
    _setup_plot(figsize=(12, 10))
    
    ax = sns.heatmap(
        pivot,
        cmap='RdYlGn',
        cbar_kws={'label': 'Outcome'},
        linewidths=0.5,
        linecolor='gray',
        vmin=0,
        vmax=3
    )

    # Make the colorbar readable as categorical outcomes.
    cbar = ax.collections[0].colorbar
    cbar.set_ticks([0, 1, 2, 3])
    cbar.set_ticklabels(['BOTH_LOST', 'ED2_WIN', 'ED1_WIN', 'BOTH_OK'])
    
    if title:
        plt.title(title, fontsize=14, fontweight='bold')
    else:
        plt.title('Collision Outcomes', fontsize=14, fontweight='bold')
    
    plt.xlabel('ED2 Distance (m)' if 'd2' in data.columns else 'SF', fontsize=12, fontweight='bold')
    plt.ylabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    
    _save_plot(output_path)
    return output_path
