"""
Comparison plots for cross-scenario analysis.
"""

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Dict, List

from ...config import COLORS, get_color_for_sf


def _setup_plot(figsize=(12, 7)):
    """Common plot setup."""
    plt.figure(figsize=figsize)
    plt.style.use('seaborn-v0_8-whitegrid')


def _save_plot(path: Path, dpi: int = 300):
    """Save and close plot."""
    plt.tight_layout()
    plt.savefig(path, dpi=dpi, bbox_inches='tight')
    plt.close()


def plot_scenario_comparison(data_dict: Dict[str, pd.DataFrame], 
                             output_path: Path,
                             metric: str = 'der',
                             title: Optional[str] = None) -> Path:
    """
    Compare a metric across scenarios.
    
    Args:
        data_dict: Dict mapping scenario name to DataFrame
        output_path: Where to save
        metric: Which metric to compare (default 'der')
        title: Optional title
    """
    _setup_plot()
    
    colors = COLORS['scenario']
    
    for scenario_name, df in data_dict.items():
        if metric not in df.columns:
            continue
        
        # Aggregate by distance
        if 'distance' in df.columns:
            agg = df.groupby('distance')[metric].mean().reset_index()
            x_col = 'distance'
        elif 'd1' in df.columns:
            agg = df.groupby('d1')[metric].mean().reset_index()
            x_col = 'd1'
        else:
            continue
        
        color = colors.get(scenario_name.lower(), '#333333')
        multiplier = 100 if metric in ['der', 'plr'] else 1
        
        plt.plot(
            agg[x_col],
            agg[metric] * multiplier,
            marker='o',
            color=color,
            linewidth=2,
            markersize=6,
            label=scenario_name.title()
        )
    
    plt.xlabel('Distance (m)', fontsize=12, fontweight='bold')
    ylabel = f'{metric.upper()} (%)' if metric in ['der', 'plr'] else metric.upper()
    plt.ylabel(ylabel, fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title(f'{metric.upper()} Comparison Across Scenarios', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    _save_plot(output_path)
    return output_path


def plot_sf_comparison(df: pd.DataFrame, output_path: Path,
                       metric: str = 'der',
                       title: Optional[str] = None) -> Path:
    """
    Compare SF performance with bar chart.
    """
    _setup_plot()
    
    # Aggregate by SF
    if metric not in df.columns:
        return None
    
    agg = df.groupby('sf')[metric].agg(['mean', 'std']).reset_index()
    
    x = np.arange(len(agg))
    multiplier = 100 if metric in ['der', 'plr'] else 1
    
    colors = [get_color_for_sf(sf) for sf in agg['sf']]
    
    plt.bar(x, agg['mean'] * multiplier, color=colors, 
            yerr=agg['std'] * multiplier if 'std' in agg.columns else None,
            capsize=5, alpha=0.8)
    
    plt.xticks(x, [f'SF{sf}' for sf in agg['sf']])
    plt.xlabel('Spreading Factor', fontsize=12, fontweight='bold')
    ylabel = f'{metric.upper()} (%)' if metric in ['der', 'plr'] else metric.upper()
    plt.ylabel(ylabel, fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title(f'{metric.upper()} by Spreading Factor', fontsize=13, fontweight='bold')
    
    plt.grid(True, alpha=0.3, axis='y')
    
    _save_plot(output_path)
    return output_path


def plot_model_comparison(data_dict: Dict[str, pd.DataFrame],
                          output_path: Path,
                          metric: str = 'der',
                          title: Optional[str] = None) -> Path:
    """
    Compare propagation models.
    
    Args:
        data_dict: Dict mapping model name to DataFrame
        output_path: Where to save
        metric: Which metric to compare
    """
    _setup_plot()
    
    for i, (model_name, df) in enumerate(data_dict.items()):
        if metric not in df.columns or 'distance' not in df.columns:
            continue
        
        agg = df.groupby('distance')[metric].mean().reset_index()
        multiplier = 100 if metric in ['der', 'plr'] else 1
        
        plt.plot(
            agg['distance'],
            agg[metric] * multiplier,
            marker='o',
            linewidth=2,
            markersize=6,
            label=model_name
        )
    
    plt.xlabel('Distance (m)', fontsize=12, fontweight='bold')
    ylabel = f'{metric.upper()} (%)' if metric in ['der', 'plr'] else metric.upper()
    plt.ylabel(ylabel, fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title(f'{metric.upper()} by Propagation Model', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    _save_plot(output_path)
    return output_path


def plot_max_range_comparison(df: pd.DataFrame, output_path: Path,
                              der_threshold: float = 0.9,
                              title: Optional[str] = None) -> Path:
    """
    Plot maximum range for each (SF, TP) combination.
    """
    _setup_plot(figsize=(14, 8))
    
    results = []
    for sf in sorted(df['sf'].unique()):
        for tp in sorted(df['tp'].unique()):
            subset = df[(df['sf'] == sf) & (df['tp'] == tp)]
            good = subset[subset['der'] >= der_threshold]
            max_dist = good['distance'].max() if len(good) > 0 else 0
            results.append({'sf': sf, 'tp': tp, 'max_range': max_dist})
    
    result_df = pd.DataFrame(results)
    pivot = result_df.pivot(index='tp', columns='sf', values='max_range')
    
    # Line plot for each SF
    for sf in sorted(df['sf'].unique()):
        if sf in pivot.columns:
            color = get_color_for_sf(sf)
            plt.plot(
                pivot.index,
                pivot[sf],
                marker='o',
                color=color,
                linewidth=2,
                markersize=8,
                label=f'SF{sf}'
            )
    
    plt.xlabel('Transmit Power (dBm)', fontsize=12, fontweight='bold')
    plt.ylabel('Maximum Range (m)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title(f'Maximum Range (DER_extr ≥ {der_threshold*100:.0f}%)', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    _save_plot(output_path)
    return output_path
