"""
Distribution and boxplot functions.
"""

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional

from ...config import COLORS, get_color_for_sf, SNR_THRESHOLD


# Figures are drawn for screen review by default.  Dropping the same PNG into a
# two-column paper column (8.89 cm) scales it by 3.5/12, which turns the 9 pt bar
# labels into 2.6 pt.  `paper_style()` redraws the same data at column size with
# proportionate type instead.
FIGSIZE = (12, 7)
FONT_SCALE = 1.0
SHOW_GLOSSARY = True

# The outcome-distribution figures (COLLISION / CAPTURE) are read by eye when
# comparing the two simulators, so they carry their own, much larger type.
# Everything still passes through _fs(), so paper_style() scales it back down
# for a journal column.
OUTCOME_FS = {
    "title": 19,
    "axis": 17,
    "ticks": 16,
    "bar": 16,        # the percentages and counts -- the point of the figure
    "glossary": 11,
}


def _fs(pt: float) -> float:
    """Font size in points, scaled for the active output target."""
    return pt * FONT_SCALE


def _setup_plot(figsize=None):
    """Common plot setup."""
    plt.figure(figsize=figsize or FIGSIZE)
    plt.style.use('seaborn-v0_8-whitegrid')


def _save_plot(path: Path, dpi: int = 300):
    """Save and close plot."""
    plt.tight_layout()
    plt.savefig(path, dpi=dpi, bbox_inches='tight')
    plt.close()


def plot_rssi_distribution(df: pd.DataFrame, output_path: Path,
                           title: Optional[str] = None) -> Path:
    """
    Plot RSSI distribution by SF using boxplots.
    """
    if 'rssi_dbm' not in df.columns or df['rssi_dbm'].isna().all():
        return None
    
    _setup_plot()
    
    # Prepare data for boxplot
    data_by_sf = []
    labels = []
    for sf in range(7, 13):
        sf_data = df[df['sf'] == sf]['rssi_dbm'].dropna()
        if len(sf_data) > 0:
            data_by_sf.append(sf_data.values)
            labels.append(f'SF{sf}')
        else:
            data_by_sf.append([])
            labels.append(f'SF{sf}')
    
    bp = plt.boxplot(data_by_sf, labels=labels, patch_artist=True, showmeans=True)
    
    # Color boxes
    for i, (patch, sf) in enumerate(zip(bp['boxes'], range(7, 13))):
        patch.set_facecolor(get_color_for_sf(sf))
        patch.set_alpha(0.7)
    
    plt.xlabel('Spreading Factor', fontsize=_fs(12), fontweight='bold')
    plt.ylabel('RSSI (dBm)', fontsize=_fs(12), fontweight='bold')
    
    if title:
        plt.title(title, fontsize=_fs(13), fontweight='bold')
    else:
        plt.title('RSSI Distribution by Spreading Factor', fontsize=_fs(13), fontweight='bold')
    
    plt.grid(True, alpha=0.3, axis='y')
    
    _save_plot(output_path)
    return output_path


def plot_snr_distribution(df: pd.DataFrame, output_path: Path,
                          show_threshold: bool = True,
                          title: Optional[str] = None) -> Path:
    """
    Plot SNR distribution by SF using boxplots.
    """
    if 'snr_db' not in df.columns or df['snr_db'].isna().all():
        return None
    
    _setup_plot()
    
    data_by_sf = []
    labels = []
    for sf in range(7, 13):
        sf_data = df[df['sf'] == sf]['snr_db'].dropna()
        if len(sf_data) > 0:
            data_by_sf.append(sf_data.values)
        else:
            data_by_sf.append([])
        labels.append(f'SF{sf}')
    
    bp = plt.boxplot(data_by_sf, labels=labels, patch_artist=True, showmeans=True)
    
    for i, (patch, sf) in enumerate(zip(bp['boxes'], range(7, 13))):
        color = get_color_for_sf(sf)
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
        
        # Show threshold
        if show_threshold:
            thresh = SNR_THRESHOLD.get(sf, -15)
            plt.axhline(y=thresh, linestyle=':', color=color, alpha=0.5)
    
    plt.xlabel('Spreading Factor', fontsize=_fs(12), fontweight='bold')
    plt.ylabel('SNR (dB)', fontsize=_fs(12), fontweight='bold')
    
    if title:
        plt.title(title, fontsize=_fs(13), fontweight='bold')
    else:
        plt.title('SNR Distribution by SF (dotted = thresholds)', fontsize=_fs(13), fontweight='bold')
    
    plt.grid(True, alpha=0.3, axis='y')
    plt.axhline(y=0, linestyle='-', color='black', alpha=0.2)
    
    _save_plot(output_path)
    return output_path


def plot_der_distribution(df: pd.DataFrame, output_path: Path,
                          title: Optional[str] = None) -> Path:
    """
    Plot DER distribution by SF.
    """
    _setup_plot()
    
    data_by_sf = []
    labels = []
    for sf in range(7, 13):
        sf_data = df[df['sf'] == sf]['der'].dropna()
        if len(sf_data) > 0:
            data_by_sf.append(sf_data.values * 100)  # Convert to %
        else:
            data_by_sf.append([])
        labels.append(f'SF{sf}')
    
    bp = plt.boxplot(data_by_sf, labels=labels, patch_artist=True, showmeans=True)
    
    for i, (patch, sf) in enumerate(zip(bp['boxes'], range(7, 13))):
        patch.set_facecolor(get_color_for_sf(sf))
        patch.set_alpha(0.7)
    
    plt.xlabel('Spreading Factor', fontsize=_fs(12), fontweight='bold')
    plt.ylabel('Delivery Rate (%)', fontsize=_fs(12), fontweight='bold')
    
    if title:
        plt.title(title, fontsize=_fs(13), fontweight='bold')
    else:
        plt.title('Delivery Rate Distribution by Spreading Factor', fontsize=_fs(13), fontweight='bold')
    
    plt.grid(True, alpha=0.3, axis='y')
    plt.axhline(y=90, linestyle='--', color='gray', alpha=0.5, label='90% threshold')
    
    _save_plot(output_path)
    return output_path


def plot_outcome_distribution(df: pd.DataFrame, output_path: Path,
                              title: Optional[str] = None) -> Path:
    """
    Plot distribution of collision outcomes (for collision/capture scenarios).
    """
    if 'outcome' not in df.columns:
        return None
    
    _setup_plot()
    
    outcome_counts = df['outcome'].value_counts()
    
    # Define colors for each outcome
    outcome_colors = {
        'BOTH_LOST': '#d62728',
        'ED1_WIN': '#2ca02c',
        'ED2_WIN': '#1f77b4',
        'BOTH_OK': '#9467bd',
        'COLLISION': '#ff7f0e',
        'PARTIAL': '#ff7f0e',
        'AMBIGUOUS': '#7f7f7f',
    }
    
    colors = [outcome_colors.get(o, '#333333') for o in outcome_counts.index]
    
    # Convert to percentages for consistent Y-axis
    total = outcome_counts.sum()
    percentages = outcome_counts.values / total * 100
    
    plt.bar(range(len(outcome_counts)), percentages, color=colors, alpha=0.8)
    # Horizontal: at this size a 45-degree rotation costs height and
    # readability, and the class names are short enough to sit flat.
    plt.xticks(range(len(outcome_counts)), outcome_counts.index, rotation=0,
               fontsize=_fs(OUTCOME_FS['ticks']), fontweight='bold')
    plt.yticks(fontsize=_fs(OUTCOME_FS['ticks']))
    
    plt.xlabel('Outcome', fontsize=_fs(OUTCOME_FS['axis']), fontweight='bold')
    plt.ylabel('Percentage (%)', fontsize=_fs(OUTCOME_FS['axis']), fontweight='bold')
    plt.ylim(0, 112)  # headroom for the two-line labels above each bar
    
    if title:
        plt.title(title, fontsize=_fs(OUTCOME_FS['title']), fontweight='bold')
    else:
        plt.title('Collision Outcome Distribution',
                  fontsize=_fs(OUTCOME_FS['title']), fontweight='bold')
    
    plt.grid(True, alpha=0.3, axis='y')

    # Add percentage labels on bars
    for i, (pct, count) in enumerate(zip(percentages, outcome_counts.values)):
        plt.text(i, pct + 2.0, f'{pct:.1f}%\n(n={count})', ha='center',
                 fontsize=_fs(OUTCOME_FS['bar']), fontweight='bold',
                 linespacing=1.25)

    # Glossary explaining each outcome label (capture/collision scenarios).
    # Definitions mirror loaders/capture_loader.py:_classify_outcome
    # ("delivered" = the ED received >= 90% of the frames it sent).
    glossary = (
        "Outcome key (per config; 'delivered' = ED received ≥ 90% of its sent frames):\n"
        "BOTH_OK = both EDs delivered      ED1_WIN / ED2_WIN = one ED captured the channel, the other lost (~0 delivered)\n"
        "BOTH_LOST = neither delivered      COLLISION = same-SF mutual loss, power gap (ΔRSSI) below the capture threshold\n"
        "PARTIAL = mixed/inconclusive — some frames got through but no clean winner (typically near the capture threshold)"
    )
    if not SHOW_GLOSSARY:
        _save_plot(output_path)
        return output_path

    plt.figtext(0.5, -0.04, glossary, ha='center', va='top',
                fontsize=_fs(OUTCOME_FS['glossary']),
                family='monospace',
                bbox=dict(boxstyle='round', facecolor='#f7f7f7',
                          edgecolor='#bbbbbb', alpha=0.95))

    _save_plot(output_path)
    return output_path


def plot_delta_rssi_histogram(df: pd.DataFrame, output_path: Path,
                              threshold_db: float = 6.0,
                              title: Optional[str] = None) -> Path:
    """
    Plot histogram of ΔRSSI values.
    """
    # Try both column names (predicted from distance ratio, or actual from measurements)
    col = None
    if 'delta_rssi_predicted' in df.columns:
        col = 'delta_rssi_predicted'
    elif 'delta_rssi' in df.columns:
        col = 'delta_rssi'
    
    if col is None:
        return None
    
    _setup_plot()
    
    data = df[col].dropna()
    
    plt.hist(data, bins=30, color='#1f77b4', alpha=0.7, edgecolor='black')
    
    # Threshold lines
    plt.axvline(x=threshold_db, linestyle='--', color='green', linewidth=2,
                label=f'+{threshold_db}dB (ED1 capture)')
    plt.axvline(x=-threshold_db, linestyle='--', color='red', linewidth=2,
                label=f'-{threshold_db}dB (ED2 capture)')
    plt.axvline(x=0, linestyle='-', color='gray', alpha=0.5)
    
    # Shade collision zone
    plt.axvspan(-threshold_db, threshold_db, alpha=0.1, color='yellow',
                label='Collision Zone')
    
    plt.xlabel('ΔRSSI (dB)', fontsize=_fs(12), fontweight='bold')
    plt.ylabel('Count', fontsize=_fs(12), fontweight='bold')
    
    if title:
        plt.title(title, fontsize=_fs(13), fontweight='bold')
    else:
        plt.title('Distribution of RSSI Differences', fontsize=_fs(13), fontweight='bold')
    
    plt.legend(loc='best', fontsize=_fs(10))
    plt.grid(True, alpha=0.3, axis='y')
    
    _save_plot(output_path)
    return output_path
