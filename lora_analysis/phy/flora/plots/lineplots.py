"""
Line plot functions.
"""

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, List

from ..config import (
    COLORS,
    MARKERS,
    get_color_for_sf,
    get_marker_for_sf,
    SENSITIVITY,
    SNR_THRESHOLD,
    CAPTURE_THRESHOLD_DB,
    PATH_LOSS_EXPONENT,
)


def _setup_plot(figsize=(12, 7)):
    """Common plot setup."""
    plt.figure(figsize=figsize)
    plt.style.use('seaborn-v0_8-whitegrid')


def _save_plot(path: Path, dpi: int = 300):
    """Save and close plot."""
    plt.tight_layout()
    plt.savefig(path, dpi=dpi, bbox_inches='tight')
    plt.close()


def plot_der_vs_distance(df: pd.DataFrame, output_path: Path,
                         title: Optional[str] = None,
                         tp_filter: Optional[int] = None,
                         group_by: str = 'sf') -> Path:
    """
    Plot DER vs distance, grouped by SF or TP.
    
    Args:
        df: DataFrame with distance, sf, tp, der columns
        output_path: Where to save
        title: Optional title
        tp_filter: Filter for specific TP
        group_by: 'sf' or 'tp'
    
    Returns:
        Path to saved plot
    """
    data = df.copy()
    # Capture scenario uses 'd1' instead of 'distance'
    if 'distance' not in data.columns and 'd1' in data.columns:
        data = data.rename(columns={'d1': 'distance'})
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]

    if data.empty:
        return None

    # Without a TP filter each (SF, distance) cell still holds one row per TP
    # setting, and DER is binary in the deterministic scenarios.  Plotting them
    # unaggregated made the line jump 100 -> 0 -> 100 at every distance.
    # Average over the remaining axis so one curve is one series.
    _agg_axis = 'sf' if group_by == 'sf' else 'tp'
    data = (data.groupby([_agg_axis, 'distance'], as_index=False)['der']
                .mean())

    _setup_plot()

    if group_by == 'sf':
        for sf in sorted(data['sf'].unique()):
            sf_data = data[data['sf'] == sf].sort_values('distance')
            if not sf_data.empty:
                color = get_color_for_sf(sf)
                marker = get_marker_for_sf(sf)
                plt.plot(
                    sf_data['distance'],
                    sf_data['der'] * 100,  # Convert to percentage
                    marker=marker,
                    color=color,
                    linewidth=2,
                    markersize=6,
                    label=f'SF{sf}'
                )
    else:
        for tp in sorted(data['tp'].unique()):
            tp_data = data[data['tp'] == tp].sort_values('distance')
            if not tp_data.empty:
                idx = tp - 2
                color = COLORS['tp'][idx % len(COLORS['tp'])]
                plt.plot(
                    tp_data['distance'],
                    tp_data['der'] * 100,
                    marker='o',
                    color=color,
                    linewidth=2,
                    markersize=6,
                    label=f'TP={tp}dBm'
                )
    
    plt.xlabel('Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('Delivery Rate (%)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        tp_str = f" (TP={tp_filter}dBm)" if tp_filter else ""
        plt.title(f'Delivery Rate vs Distance{tp_str}', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.ylim(0, 105)
    
    # Add 90% reference line
    plt.axhline(y=90, linestyle='--', color='gray', alpha=0.5, label='90% threshold')
    
    _save_plot(output_path)
    return output_path


def plot_rssi_vs_distance(df: pd.DataFrame, output_path: Path,
                          title: Optional[str] = None,
                          show_sensitivity: bool = True) -> Path:
    """
    Plot RSSI vs distance for all SFs.
    """
    if 'rssi_dbm' not in df.columns or df['rssi_dbm'].isna().all():
        return None
    
    _setup_plot()
    
    for sf in sorted(df['sf'].unique()):
        sf_data = df[df['sf'] == sf].sort_values('distance')
        if not sf_data.empty and not sf_data['rssi_dbm'].isna().all():
            color = get_color_for_sf(sf)
            marker = get_marker_for_sf(sf)
            plt.plot(
                sf_data['distance'],
                sf_data['rssi_dbm'],
                marker=marker,
                color=color,
                linewidth=2,
                markersize=6,
                label=f'SF{sf}'
            )
            
            # Show sensitivity threshold
            if show_sensitivity:
                sens = SENSITIVITY.get(sf, -130)
                plt.axhline(y=sens, linestyle=':', color=color, alpha=0.3)
    
    plt.xlabel('Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('RSSI (dBm)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title('RSSI vs Distance by SF', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    _save_plot(output_path)
    return output_path


def plot_snr_vs_distance(df: pd.DataFrame, output_path: Path,
                         title: Optional[str] = None,
                         show_threshold: bool = True) -> Path:
    """
    Plot SNR vs distance for all SFs.
    """
    if 'snr_db' not in df.columns or df['snr_db'].isna().all():
        return None
    
    _setup_plot()
    
    for sf in sorted(df['sf'].unique()):
        sf_data = df[df['sf'] == sf].sort_values('distance')
        if not sf_data.empty and not sf_data['snr_db'].isna().all():
            color = get_color_for_sf(sf)
            marker = get_marker_for_sf(sf)
            plt.plot(
                sf_data['distance'],
                sf_data['snr_db'],
                marker=marker,
                color=color,
                linewidth=2,
                markersize=6,
                label=f'SF{sf}'
            )
            
            # Show SNR threshold
            if show_threshold:
                thresh = SNR_THRESHOLD.get(sf, -15)
                plt.axhline(y=thresh, linestyle=':', color=color, alpha=0.3)
    
    plt.xlabel('Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('SNR (dB)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title('SNR vs Distance by SF (dashed = thresholds)', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.axhline(y=0, linestyle='-', color='black', alpha=0.2)
    
    _save_plot(output_path)
    return output_path


def plot_metrics_vs_distance(df: pd.DataFrame, output_path: Path,
                             metrics: List[str] = ['der', 'plr'],
                             title: Optional[str] = None) -> Path:
    """
    Plot multiple metrics vs distance on same plot.
    """
    _setup_plot()
    
    colors = ['#2ca02c', '#d62728', '#1f77b4', '#ff7f0e']
    
    for i, metric in enumerate(metrics):
        if metric not in df.columns:
            continue
        
        # Aggregate by distance
        agg = df.groupby('distance')[metric].mean().reset_index()
        
        color = colors[i % len(colors)]
        plt.plot(
            agg['distance'],
            agg[metric] * (100 if metric in ['der', 'plr'] else 1),
            marker='o',
            color=color,
            linewidth=2,
            markersize=6,
            label=metric.upper()
        )
    
    plt.xlabel('Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('Value (%)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title('Metrics vs Distance', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    
    _save_plot(output_path)
    return output_path


def plot_collision_vs_distance(df: pd.DataFrame, output_path: Path,
                               ed2_distance: float = 3000,
                               capture_threshold: float = 6.0,
                               title: Optional[str] = None) -> Path:
    """
    Plot collision metrics vs ED1 distance (ED2 fixed).
    
    Shows collision rate, capture rate, survival rate, and theoretical capture zones.
    """
    if 'd1' not in df.columns:
        return None
    
    _setup_plot(figsize=(14, 8))
    
    data = df.sort_values('d1')
    
    # Get ed2_distance from data if available
    if 'd2' in data.columns and not data['d2'].isna().all():
        ed2_distance = data['d2'].iloc[0]
    
    # Aggregate over multiple configs (SF/TP) at the same distance.
    # This avoids confusing vertical "spikes" produced by connecting many
    # points sharing the same x-coordinate.
    agg_spec = {}
    if 'collision_rate' in data.columns:
        agg_spec['collision_rate'] = 'mean'
    if 'survival_rate' in data.columns:
        agg_spec['survival_rate'] = 'mean'
    elif 'der' in data.columns:
        # der is in [0,1]
        data = data.copy()
        data['survival_rate'] = data['der'] * 100
        agg_spec['survival_rate'] = 'mean'

    if agg_spec:
        agg = data.groupby('d1', as_index=False).agg(agg_spec).sort_values('d1')
    else:
        agg = data.groupby('d1', as_index=False).size().sort_values('d1')

    # Optional: show raw points faintly to indicate dispersion across configs.
    if 'collision_rate' in data.columns:
        plt.scatter(data['d1'], data['collision_rate'], alpha=0.20, s=20, color='#d62728')

    if 'survival_rate' in data.columns:
        plt.scatter(data['d1'], data['survival_rate'], alpha=0.20, s=20, color='#2ca02c')

    # Collision rate (mean)
    if 'collision_rate' in agg.columns:
        plt.plot(
            agg['d1'],
            agg['collision_rate'],
            marker='o',
            color='#d62728',
            linewidth=2,
            markersize=8,
            label='Collision Rate (%)'
        )

    # Survival rate (mean)
    if 'survival_rate' in agg.columns:
        plt.plot(
            agg['d1'],
            agg['survival_rate'],
            marker='s',
            color='#2ca02c',
            linewidth=2,
            markersize=8,
            label='Survival Rate (%)'
        )
    
    # Mark ED2 distance
    plt.axvline(x=ed2_distance, linestyle='--', color='#1f77b4', alpha=0.7, linewidth=2,
                label=f'ED2 @ {ed2_distance:.0f}m')
    
    # Calculate and show theoretical capture zones
    # ΔRSSI = 20.8 * log10(d2/d1) for same TP
    # ED1 wins when ΔRSSI >= threshold: d2/d1 >= 10^(threshold/20.8) -> d1 <= d2/ratio
    # ED2 wins when ΔRSSI <= -threshold: d2/d1 <= 10^(-threshold/20.8) -> d1 >= d2*ratio
    # ΔRSSI = 10*gamma*log10(d2/d1), where gamma is the path-loss exponent.
    gamma = PATH_LOSS_EXPONENT
    if 'gamma' in data.columns:
        try:
            gamma = float(data['gamma'].dropna().iloc[0])
        except Exception:
            gamma = PATH_LOSS_EXPONENT
    ratio = 10 ** (capture_threshold / (10.0 * gamma))
    d1_ed1_wins_max = ed2_distance / ratio
    d1_ed2_wins_min = ed2_distance * ratio
    
    # Shade capture zones
    x_min, x_max = data['d1'].min(), data['d1'].max()
    
    # ED1 capture zone (d1 < d1_ed1_wins_max)
    if d1_ed1_wins_max > x_min:
        plt.axvspan(x_min, min(d1_ed1_wins_max, x_max), alpha=0.1, color='green',
                    label=f'ED1 Capture Zone (d1 < {d1_ed1_wins_max:.0f}m)')
    
    # Collision zone (d1_ed1_wins_max < d1 < d1_ed2_wins_min)
    zone_left = max(d1_ed1_wins_max, x_min)
    zone_right = min(d1_ed2_wins_min, x_max)
    if zone_left < zone_right:
        plt.axvspan(zone_left, zone_right, alpha=0.1, color='red',
                    label=f'Collision Zone ({d1_ed1_wins_max:.0f}m - {d1_ed2_wins_min:.0f}m)')
    
    # ED2 capture zone (d1 > d1_ed2_wins_min)
    if d1_ed2_wins_min < x_max:
        plt.axvspan(max(d1_ed2_wins_min, x_min), x_max, alpha=0.1, color='blue',
                    label=f'ED2 Capture Zone (d1 > {d1_ed2_wins_min:.0f}m)')
    
    plt.xlabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('Rate (%)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title(f'Collision Analysis (ED2 fixed at {ed2_distance:.0f}m, threshold={capture_threshold}dB)', 
                  fontsize=13, fontweight='bold')
    
    plt.legend(loc='center left', bbox_to_anchor=(1.02, 0.5), fontsize=9)
    plt.grid(True, alpha=0.3)
    plt.ylim(-5, 105)
    
    # Add annotations for key transitions
    if 'outcome' in data.columns:
        # Find transition points
        for i in range(1, len(data)):
            if data.iloc[i]['outcome'] != data.iloc[i-1]['outcome']:
                d1_val = data.iloc[i]['d1']
                plt.axvline(x=d1_val, linestyle=':', color='gray', alpha=0.5)
    
    _save_plot(output_path)
    return output_path


def plot_capture_vs_delta_rssi(df: pd.DataFrame, output_path: Path,
                               threshold_db: float = 6.0,
                               title: Optional[str] = None) -> Path:
    """
    Plot capture success vs ΔRSSI.
    
    Shows where capture threshold is.
    """
    # Use actual delta_rssi if available, otherwise use predicted
    rssi_col = None
    if 'delta_rssi' in df.columns and not df['delta_rssi'].isna().all():
        rssi_col = 'delta_rssi'
    elif 'delta_rssi_predicted' in df.columns and not df['delta_rssi_predicted'].isna().all():
        rssi_col = 'delta_rssi_predicted'
    
    if rssi_col is None:
        return None
    
    _setup_plot()
    
    data = df.sort_values(rssi_col)
    
    # DER vs ΔRSSI
    plt.scatter(
        data[rssi_col],
        data['der'] * 100,
        c=data['der'],
        cmap='RdYlGn',
        s=50,
        alpha=0.7
    )
    
    # Threshold lines
    plt.axvline(x=threshold_db, linestyle='--', color='green', alpha=0.7,
                label=f'+{threshold_db}dB (ED1 capture)')
    plt.axvline(x=-threshold_db, linestyle='--', color='blue', alpha=0.7,
                label=f'-{threshold_db}dB (ED2 capture)')
    plt.axvline(x=0, linestyle='-', color='gray', alpha=0.3)
    
    # Collision zone shading
    plt.axvspan(-threshold_db, threshold_db, alpha=0.1, color='red', 
                label='Collision Zone')
    
    plt.xlabel('ΔRSSI (dB)', fontsize=12, fontweight='bold')
    plt.ylabel('Delivery Rate (%)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        col_label = 'Predicted' if rssi_col == 'delta_rssi_predicted' else 'Actual'
        plt.title(f'Capture Effect vs {col_label} RSSI Difference', fontsize=13, fontweight='bold')
    
    plt.legend(loc='best', fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.ylim(0, 105)
    
    plt.colorbar(label='DER_extr')
    
    _save_plot(output_path)
    return output_path


def plot_theoretical_vs_actual(df: pd.DataFrame, output_path: Path,
                               ed2_distance: float = 3000,
                               capture_threshold: float = 6.0,
                               title: Optional[str] = None) -> Path:
    """
    Plot theoretical predictions vs actual simulation results.
    
    Shows predicted capture zones overlaid with actual outcomes.
    """
    if 'd1' not in df.columns:
        return None
    
    _setup_plot(figsize=(14, 8))
    
    data = df.sort_values('d1').copy()
    
    # Get ed2_distance from data if available
    if 'd2' in data.columns and not data['d2'].isna().all():
        ed2_distance = float(data['d2'].iloc[0])
    
    # Calculate theoretical predictions (same-TP, same-SF, perfectly overlapping packets).
    # ΔRSSI ≈ 10*gamma*log10(d2/d1). Capture occurs when |ΔRSSI| >= threshold.
    gamma = PATH_LOSS_EXPONENT
    if 'gamma' in data.columns:
        try:
            gamma = float(data['gamma'].dropna().iloc[0])
        except Exception:
            gamma = PATH_LOSS_EXPONENT

    ratio = 10 ** (capture_threshold / (10.0 * gamma))
    d1_ed1_capture = ed2_distance / ratio
    d1_ed2_capture = ed2_distance * ratio
    
    # Plot theoretical predicted outcome
    x_range = np.linspace(data['d1'].min(), data['d1'].max(), 200)
    
    def predict_der(d1: float) -> float:
        """Predict DER based on capture threshold."""
        if d1 <= 0:
            return 0
        delta_rssi = 10.0 * gamma * np.log10(ed2_distance / d1)
        if delta_rssi >= capture_threshold:  # ED1 should capture
            return 0.5  # ED1 packets survive (50% of total since ED2 loses)
        elif delta_rssi <= -capture_threshold:  # ED2 should capture
            return 0.5  # ED2 packets survive
        else:  # Collision zone
            return 0.0  # Both lose
    
    predicted_der = [predict_der(d) * 100 for d in x_range]
    
    plt.plot(x_range, predicted_der, 'k--', linewidth=2, alpha=0.7, label='Theoretical DER_extr')
    
    # Plot actual measured DER
    # The raw data often contains multiple configs (SF/TP) per distance.
    # Plot the mean with min/max "error bars" to make the figure readable.
    if 'der' in data.columns:
        plt.scatter(data['d1'], data['der'] * 100, alpha=0.15, s=20, color='#2ca02c')
        agg = (
            data.groupby('d1', as_index=False)
            .agg(der_mean=('der', 'mean'), der_min=('der', 'min'), der_max=('der', 'max'))
            .sort_values('d1')
        )
        y = agg['der_mean'] * 100
        yerr_low = (agg['der_mean'] - agg['der_min']) * 100
        yerr_high = (agg['der_max'] - agg['der_mean']) * 100
        plt.errorbar(
            agg['d1'],
            y,
            yerr=[yerr_low, yerr_high],
            fmt='o-',
            color='#2ca02c',
            linewidth=2,
            markersize=8,
            capsize=3,
            label='Actual DER_extr (mean ± min/max)'
        )
    
    # Mark zone boundaries
    plt.axvline(x=d1_ed1_capture, linestyle=':', color='green', linewidth=2, alpha=0.7,
                label=f'ED1 Capture Boundary ({d1_ed1_capture:.0f}m)')
    plt.axvline(x=d1_ed2_capture, linestyle=':', color='blue', linewidth=2, alpha=0.7,
                label=f'ED2 Capture Boundary ({d1_ed2_capture:.0f}m)')
    plt.axvline(x=ed2_distance, linestyle='--', color='gray', linewidth=2, alpha=0.5,
                label=f'ED2 Position ({ed2_distance:.0f}m)')
    
    plt.xlabel('ED1 Distance (m)', fontsize=12, fontweight='bold')
    plt.ylabel('Delivery Rate (%)', fontsize=12, fontweight='bold')
    
    if title:
        plt.title(title, fontsize=13, fontweight='bold')
    else:
        plt.title(f'Theoretical vs Actual Results (ED2={ed2_distance:.0f}m, threshold={capture_threshold}dB)',
                  fontsize=13, fontweight='bold')
    
    plt.legend(loc='center left', bbox_to_anchor=(1.02, 0.5), fontsize=9)
    plt.grid(True, alpha=0.3)
    plt.ylim(-5, 105)
    
    _save_plot(output_path)
    return output_path
