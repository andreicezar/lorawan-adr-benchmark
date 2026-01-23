"""
flora_analysis/plots/distributions.py

Distribution visualizations for FLoRa analysis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from ..config import (
    COLORS_SF, SF_RANGE, CAPTURE_THRESHOLD_DB,
    get_color_for_sf,
)


def plot_rssi_distribution(df: pd.DataFrame, output_path: Path) -> Optional[Path]:
    """
    Create RSSI distribution boxplot by SF.
    
    Args:
        df: DataFrame with sf and rssi_dbm columns
        output_path: Output file path
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'rssi_dbm' not in df.columns or 'sf' not in df.columns:
        return None
    
    data = df[df['rssi_dbm'].notna()].copy()
    if data.empty:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Create boxplot with custom colors
    bp = ax.boxplot(
        [data[data['sf'] == sf]['rssi_dbm'].dropna() for sf in SF_RANGE if sf in data['sf'].values],
        labels=[f'SF{sf}' for sf in SF_RANGE if sf in data['sf'].values],
        patch_artist=True
    )
    
    # Color boxes
    sf_values = [sf for sf in SF_RANGE if sf in data['sf'].values]
    for i, (box, sf) in enumerate(zip(bp['boxes'], sf_values)):
        box.set_facecolor(get_color_for_sf(sf))
        box.set_alpha(0.7)
    
    ax.set_xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    ax.set_ylabel('RSSI (dBm)', fontsize=12, fontweight='bold')
    ax.set_title('RSSI Distribution by Spreading Factor',
                 fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, linestyle='--', axis='y')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_snr_distribution(df: pd.DataFrame, output_path: Path) -> Optional[Path]:
    """
    Create SNR distribution boxplot by SF.
    
    Args:
        df: DataFrame with sf and snr_db columns
        output_path: Output file path
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'snr_db' not in df.columns or 'sf' not in df.columns:
        return None
    
    data = df[df['snr_db'].notna()].copy()
    if data.empty:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    sf_values = [sf for sf in SF_RANGE if sf in data['sf'].values]
    bp = ax.boxplot(
        [data[data['sf'] == sf]['snr_db'].dropna() for sf in sf_values],
        labels=[f'SF{sf}' for sf in sf_values],
        patch_artist=True
    )
    
    for i, (box, sf) in enumerate(zip(bp['boxes'], sf_values)):
        box.set_facecolor(get_color_for_sf(sf))
        box.set_alpha(0.7)
    
    ax.set_xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    ax.set_ylabel('SNR (dB)', fontsize=12, fontweight='bold')
    ax.set_title('SNR Distribution by Spreading Factor',
                 fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, linestyle='--', axis='y')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_der_distribution(df: pd.DataFrame, output_path: Path) -> Optional[Path]:
    """
    Create DER distribution boxplot by SF.
    
    Args:
        df: DataFrame with sf and der columns
        output_path: Output file path
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'der' not in df.columns or 'sf' not in df.columns:
        return None
    
    data = df.copy()
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    sf_values = [sf for sf in SF_RANGE if sf in data['sf'].values]
    bp = ax.boxplot(
        [data[data['sf'] == sf]['der'] for sf in sf_values],
        labels=[f'SF{sf}' for sf in sf_values],
        patch_artist=True
    )
    
    for i, (box, sf) in enumerate(zip(bp['boxes'], sf_values)):
        box.set_facecolor(get_color_for_sf(sf))
        box.set_alpha(0.7)
    
    ax.set_xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    ax.set_ylabel('DER', fontsize=12, fontweight='bold')
    ax.set_title('Data Extraction Rate Distribution by Spreading Factor',
                 fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, linestyle='--', axis='y')
    ax.set_ylim(0, 1.05)
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_outcome_distribution(df: pd.DataFrame, output_path: Path, outcome_column: str = 'outcome') -> Optional[Path]:
    """
    Create outcome distribution bar chart.
    
    Args:
        df: DataFrame with outcome column
        output_path: Output file path
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or outcome_column not in df.columns:
        return None
    
    # Count outcomes
    outcome_counts = df[outcome_column].value_counts()
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Define colors for outcomes
    outcome_colors = {
        'ED1_WIN': '#1f77b4',
        'ED1_CAPTURE': '#1f77b4',
        'ED2_WIN': '#ff7f0e',
        'ED2_CAPTURE': '#ff7f0e',
        'BOTH_OK': '#2ca02c',
        'BOTH_LOST': '#d62728',
        'AMBIGUOUS': '#9467bd',
        'COLLISION_ZONE': '#8c564b',
        'TIE': '#7f7f7f',
    }
    
    colors = [outcome_colors.get(o, '#333333') for o in outcome_counts.index]
    
    bars = ax.bar(outcome_counts.index, outcome_counts.values, color=colors)
    
    # Add count labels on bars
    for bar, count in zip(bars, outcome_counts.values):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(count)}',
                ha='center', va='bottom', fontsize=10)
    
    ax.set_xlabel('Outcome', fontsize=12, fontweight='bold')
    ax.set_ylabel('Count', fontsize=12, fontweight='bold')
    ax.set_title('Collision/Capture Outcome Distribution',
                 fontsize=14, fontweight='bold', pad=20)
    
    plt.xticks(rotation=45, ha='right')
    ax.grid(True, alpha=0.3, linestyle='--', axis='y')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_delta_rssi_histogram(df: pd.DataFrame, output_path: Path,
                              threshold_db: float = CAPTURE_THRESHOLD_DB) -> Optional[Path]:
    """
    Create ΔRSSI histogram with capture threshold lines.
    
    Args:
        df: DataFrame with delta_rssi column
        output_path: Output file path
        threshold_db: Capture threshold for annotation
    
    Returns:
        Path to created file or None on failure
    """
    rssi_col = 'delta_rssi' if 'delta_rssi' in df.columns else 'delta_rssi_predicted'
    
    if df.empty or rssi_col not in df.columns:
        return None
    
    data = df[rssi_col].dropna()
    if data.empty:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Create histogram
    n, bins, patches = ax.hist(data, bins=30, edgecolor='black', alpha=0.7)
    
    # Color bins based on capture zones
    for i, (patch, left_edge) in enumerate(zip(patches, bins[:-1])):
        right_edge = bins[i + 1]
        center = (left_edge + right_edge) / 2
        
        if center > threshold_db:
            patch.set_facecolor('#1f77b4')  # ED1 capture zone
        elif center < -threshold_db:
            patch.set_facecolor('#ff7f0e')  # ED2 capture zone
        else:
            patch.set_facecolor('#d62728')  # Collision zone
    
    # Add threshold lines
    ax.axvline(x=threshold_db, linestyle='--', color='black', linewidth=2,
               label=f'+{threshold_db}dB threshold')
    ax.axvline(x=-threshold_db, linestyle='--', color='black', linewidth=2,
               label=f'-{threshold_db}dB threshold')
    
    ax.set_xlabel('ΔRSSI (dB)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Count', fontsize=12, fontweight='bold')
    ax.set_title('RSSI Difference Distribution with Capture Thresholds',
                 fontsize=14, fontweight='bold', pad=20)
    
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--', axis='y')
    
    # Add zone labels
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    ax.text(threshold_db + (xlim[1] - threshold_db) / 2, ylim[1] * 0.95,
            'ED1 Capture', ha='center', fontsize=10, color='#1f77b4', fontweight='bold')
    ax.text(-threshold_db + (xlim[0] + threshold_db) / 2, ylim[1] * 0.95,
            'ED2 Capture', ha='center', fontsize=10, color='#ff7f0e', fontweight='bold')
    ax.text(0, ylim[1] * 0.95,
            'Collision', ha='center', fontsize=10, color='#d62728', fontweight='bold')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path


def plot_packets_histogram(df: pd.DataFrame, output_path: Path,
                           group_by: str = 'sf') -> Optional[Path]:
    """
    Create histogram of received packets grouped by SF or other column.
    
    Args:
        df: DataFrame with received column
        output_path: Output file path
        group_by: Column to group by
    
    Returns:
        Path to created file or None on failure
    """
    if df.empty or 'received' not in df.columns:
        return None
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    if group_by in df.columns:
        groups = sorted(df[group_by].unique())
        for i, group_val in enumerate(groups):
            subset = df[df[group_by] == group_val]['received']
            
            if group_by == 'sf':
                color = get_color_for_sf(int(group_val))
                label = f'SF{int(group_val)}'
            else:
                color = COLORS_SF[i % len(COLORS_SF)]
                label = f'{group_by}={group_val}'
            
            ax.hist(subset, bins=20, alpha=0.5, label=label, color=color)
    else:
        ax.hist(df['received'], bins=30, edgecolor='black', alpha=0.7)
    
    ax.set_xlabel('Packets Received', fontsize=12, fontweight='bold')
    ax.set_ylabel('Count', fontsize=12, fontweight='bold')
    ax.set_title('Distribution of Received Packets',
                 fontsize=14, fontweight='bold', pad=20)
    
    if group_by in df.columns:
        ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--', axis='y')
    
    plt.tight_layout()
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    
    return output_path
