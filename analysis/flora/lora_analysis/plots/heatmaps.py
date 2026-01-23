"""
flora_analysis/plots/heatmaps.py

Heatmap visualizations for FLoRa analysis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from ..config import (
    CMAP_HEATMAP, CMAP_DIVERGING,
    SF_RANGE, SENSITIVITY, SNR_THRESHOLD,
)


def plot_der_heatmap(df: pd.DataFrame, output_path: Path,
                     tp_filter: Optional[int] = None,
                     title: Optional[str] = None,
                     model_filter: Optional[str] = None) -> Optional[Path]:
    """
    Create DER heatmap: Distance vs SF.
    
    Args:
        df: DataFrame with distance, sf, der columns
        output_path: Output file path
        tp_filter: Optional TP value filter
        title: Optional custom title
        model_filter: Optional model name filter
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'distance' not in df.columns or 'sf' not in df.columns:
        return None
    
    data = df.copy()
    
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if model_filter is not None:
        data = data[data['model'].str.lower() == model_filter.lower()]
    
    if data.empty:
        return None
    
    # Create pivot table
    value_col = 'der' if 'der' in data.columns else 'received'
    pivot = pd.pivot_table(
        data,
        values=value_col,
        index='distance',
        columns='sf',
        aggfunc='mean',
        fill_value=0
    )
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Plot heatmap
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.2f' if value_col == 'der' else '.0f',
        cmap=CMAP_HEATMAP,
        cbar_kws={'label': 'DER' if value_col == 'der' else 'Packets Received'},
        linewidths=0.5,
        linecolor='gray',
        ax=ax
    )
    
    # Labels
    ax.set_xlabel('Spreading Factor (SF)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Distance (m)', fontsize=12, fontweight='bold')
    
    if title:
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    else:
        title_str = 'DER Heatmap: Distance vs Spreading Factor'
        if tp_filter is not None:
            title_str += f' (TP={tp_filter} dBm)'
        ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_rssi_heatmap(df: pd.DataFrame, output_path: Path,
                      tp_filter: Optional[int] = None,
                      show_sensitivity: bool = True) -> Optional[Path]:
    """
    Create RSSI heatmap: Distance vs SF with sensitivity lines.
    
    Args:
        df: DataFrame with distance, sf, rssi_dbm columns
        output_path: Output file path
        tp_filter: Optional TP value filter
        show_sensitivity: Whether to annotate sensitivity values
    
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
    
    # Create pivot
    pivot = pd.pivot_table(
        data,
        values='rssi_dbm',
        index='distance',
        columns='sf',
        aggfunc='mean'
    )
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Custom colormap for RSSI (higher is better)
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.1f',
        cmap='RdYlGn',
        cbar_kws={'label': 'RSSI (dBm)'},
        linewidths=0.5,
        linecolor='gray',
        ax=ax
    )
    
    ax.set_xlabel('Spreading Factor (SF)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Distance (m)', fontsize=12, fontweight='bold')
    
    title_str = 'RSSI Heatmap: Distance vs Spreading Factor'
    if tp_filter is not None:
        title_str += f' (TP={tp_filter} dBm)'
    ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    # Add sensitivity annotation
    if show_sensitivity:
        sens_text = ' | '.join([f'SF{sf}: {SENSITIVITY[sf]}dBm' for sf in SF_RANGE])
        ax.text(0.5, -0.1, f'Sensitivity: {sens_text}',
                transform=ax.transAxes, ha='center', fontsize=9, style='italic')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_snr_heatmap(df: pd.DataFrame, output_path: Path,
                     tp_filter: Optional[int] = None,
                     show_threshold: bool = True) -> Optional[Path]:
    """
    Create SNR heatmap: Distance vs SF with demodulation thresholds.
    
    Args:
        df: DataFrame with distance, sf, snr_db columns
        output_path: Output file path
        tp_filter: Optional TP value filter
        show_threshold: Whether to annotate SNR thresholds
    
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
    
    # Create pivot
    pivot = pd.pivot_table(
        data,
        values='snr_db',
        index='distance',
        columns='sf',
        aggfunc='mean'
    )
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.1f',
        cmap='RdYlGn',
        cbar_kws={'label': 'SNR (dB)'},
        linewidths=0.5,
        linecolor='gray',
        ax=ax
    )
    
    ax.set_xlabel('Spreading Factor (SF)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Distance (m)', fontsize=12, fontweight='bold')
    
    title_str = 'SNR Heatmap: Distance vs Spreading Factor'
    if tp_filter is not None:
        title_str += f' (TP={tp_filter} dBm)'
    ax.set_title(title_str, fontsize=14, fontweight='bold', pad=20)
    
    # Add threshold annotation
    if show_threshold:
        thresh_text = ' | '.join([f'SF{sf}: {SNR_THRESHOLD[sf]}dB' for sf in SF_RANGE])
        ax.text(0.5, -0.1, f'Demod threshold: {thresh_text}',
                transform=ax.transAxes, ha='center', fontsize=9, style='italic')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_collision_heatmap(df: pd.DataFrame, output_path: Path,
                           value_col: str = 'collision_rate') -> Optional[Path]:
    """
    Create collision heatmap: ED1 distance vs ED2 distance.
    
    Args:
        df: DataFrame with d1, d2, and value columns
        output_path: Output file path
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
    
    # If d2 is constant, use SF or TP as second dimension
    d2_unique = df['d2'].nunique() if 'd2' in df.columns else 1
    
    if d2_unique == 1:
        # Use SF as second dimension
        if 'sf' in df.columns:
            pivot = pd.pivot_table(
                df,
                values=value_col,
                index='d1',
                columns='sf',
                aggfunc='mean'
            )
            xlabel = 'Spreading Factor (SF)'
        else:
            return None
    else:
        pivot = pd.pivot_table(
            df,
            values=value_col,
            index='d1',
            columns='d2',
            aggfunc='mean'
        )
        xlabel = 'ED2 Distance (m)'
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    cmap = CMAP_DIVERGING if value_col == 'collision_rate' else CMAP_HEATMAP
    
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.2f',
        cmap=cmap,
        cbar_kws={'label': value_col.replace('_', ' ').title()},
        linewidths=0.5,
        linecolor='gray',
        ax=ax
    )
    
    ax.set_xlabel(xlabel, fontsize=12, fontweight='bold')
    ax.set_ylabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    ax.set_title(f'Collision Analysis: {value_col.replace("_", " ").title()}',
                 fontsize=14, fontweight='bold', pad=20)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_dominance_heatmap(df: pd.DataFrame, output_path: Path) -> Optional[Path]:
    """
    Create dominance heatmap showing which ED wins at each configuration.
    
    Args:
        df: DataFrame with d1, delta_rssi, and outcome columns
        output_path: Output file path
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'outcome' not in df.columns:
        return None
    
    # Map outcomes to numeric values
    outcome_map = {
        'ED1_WIN': 2,
        'ED1_CAPTURE': 2,
        'AMBIGUOUS': 0,
        'COLLISION_ZONE': 0,
        'TIE': 0,
        'ED2_WIN': -2,
        'ED2_CAPTURE': -2,
        'BOTH_OK': 1,
        'BOTH_LOST': -1,
    }
    
    data = df.copy()
    data['outcome_num'] = data['outcome'].map(outcome_map).fillna(0)
    
    # Create pivot
    if 'sf' in data.columns:
        pivot = pd.pivot_table(
            data,
            values='outcome_num',
            index='d1' if 'd1' in data.columns else 'distance',
            columns='sf',
            aggfunc='mean'
        )
        xlabel = 'Spreading Factor (SF)'
    else:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.1f',
        cmap=CMAP_DIVERGING,
        center=0,
        cbar_kws={'label': 'Outcome (ED1 > 0, ED2 < 0)'},
        linewidths=0.5,
        linecolor='gray',
        ax=ax
    )
    
    ax.set_xlabel(xlabel, fontsize=12, fontweight='bold')
    ax.set_ylabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    ax.set_title('Dominance Heatmap: Who Wins at Each Configuration',
                 fontsize=14, fontweight='bold', pad=20)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path
