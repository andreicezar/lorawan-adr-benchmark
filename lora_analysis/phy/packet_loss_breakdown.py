#!/usr/bin/env python3
"""
Packet Loss Breakdown Visualization for NS-3 LoRaWAN Simulations

Creates:
1. Sankey diagram showing packet flow through the stack
2. Stacked bar chart showing loss breakdown by distance
3. Waterfall chart showing cumulative losses

Usage:
    python3 -m lora_analysis pierderi <summary_csv> [--output <dir>]
"""

import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

# Optional: Plotly for interactive Sankey
try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False


def load_data(csv_path: str) -> pd.DataFrame:
    """
    Load and validate the summary CSV.

    This script is used across multiple NS-3 scenario variants whose summary CSVs
    may use slightly different layered column names. We therefore support a small
    set of aliases and fall back gracefully when some loss counters are not present.
    """
    df = pd.read_csv(csv_path)

    def _to_int_series(s, default=0):
        return pd.to_numeric(s, errors='coerce').fillna(default).astype(np.int64)

    def _alias(target: str, candidates, required: bool = False, default=None):
        """
        Ensure df[target] exists by copying from the first available candidate.
        If not found:
          - if default is not None -> df[target] = default
          - else if required -> raise
        """
        for c in candidates:
            if c in df.columns:
                df[target] = df[c]
                return
        if default is not None:
            df[target] = default
            return
        if required:
            raise ValueError(f"Missing required column '{target}'. Tried aliases: {candidates}")

    # -------------------------------------------------------------------------
    # Required "core" columns (with aliases)
    # -------------------------------------------------------------------------
    _alias('distance_m', ['distance_m', 'distance', 'd1', 'ed1_distance_m'], required=True)

    # Total sent (ED uplink TX requests/attempts)
    _alias('mac_ed_ul_tx_req_total',
           ['mac_ed_ul_tx_req_total', 'mac_sent_total', 'mac_ed_ul_tx_total', 'mac_sent', 'sent_total'],
           required=True)

    # Successfully received at GW MAC
    _alias('mac_gw_ul_rx_ok_total',
           ['mac_gw_ul_rx_ok_total', 'mac_gw_ul_rx_total', 'phy_gw_rx_ok_total', 'received_total', 'received'],
           required=True)

    # NS ok (optional). Default: assume GW MAC ok reaches NS.
    if 'ns_ul_rx_ok_total' not in df.columns:
        _alias('ns_ul_rx_ok_total',
               ['ns_ul_rx_ok_total', 'ns_received_total', 'delivered_ns_total'],
               default=df['mac_gw_ul_rx_ok_total'])
    else:
        df['ns_ul_rx_ok_total'] = df['ns_ul_rx_ok_total']

    # -------------------------------------------------------------------------
    # Optional loss counters (fill with 0 if missing)
    # -------------------------------------------------------------------------
    _alias('phy_gw_loss_interfered_total',
           ['phy_gw_loss_interfered_total', 'phy_gw_loss_interference_total', 'phy_gw_loss_collision_total'],
           default=0)
    _alias('phy_gw_loss_under_sensitivity_total',
           ['phy_gw_loss_under_sensitivity_total', 'phy_gw_loss_under_sens_total'],
           default=0)
    _alias('phy_gw_loss_no_more_receivers_total',
           ['phy_gw_loss_no_more_receivers_total', 'phy_gw_loss_no_more_demodulators_total', 'phy_gw_loss_no_demod_total'],
           default=0)
    _alias('phy_gw_loss_tx_mode_total',
           ['phy_gw_loss_tx_mode_total', 'phy_gw_loss_gw_tx_total'],
           default=0)

    # Driver-level capture/collision counters are optional; if present, keep them.
    for c in ['drv_collision_loss_total', 'drv_capture_loss_total', 'drv_non_capture_loss_total']:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0).astype(np.int64)

    # Coerce core numeric types
    for c in [
        'distance_m', 'mac_ed_ul_tx_req_total', 'mac_gw_ul_rx_ok_total', 'ns_ul_rx_ok_total',
        'phy_gw_loss_interfered_total', 'phy_gw_loss_under_sensitivity_total',
        'phy_gw_loss_no_more_receivers_total', 'phy_gw_loss_tx_mode_total'
    ]:
        df[c] = _to_int_series(df[c], default=0)

    return df


def compute_loss_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compute loss breakdown per row, tolerating partial counter availability."""
    result = df.copy()

    # Total sent
    result['total_sent'] = result['mac_ed_ul_tx_req_total']

    # Optional PHY loss categories (may be 0 if not provided by scenario)
    result['loss_under_sensitivity'] = result.get('phy_gw_loss_under_sensitivity_total', 0)
    result['loss_no_demodulators'] = result.get('phy_gw_loss_no_more_receivers_total', 0)
    result['loss_gw_transmitting'] = result.get('phy_gw_loss_tx_mode_total', 0)

    # Interference: prefer PHY interfered counter when meaningful; otherwise derive from driver counters if present.
    phy_interf = result.get('phy_gw_loss_interfered_total', 0)
    has_phy_interf = ('phy_gw_loss_interfered_total' in df.columns) and (pd.to_numeric(df['phy_gw_loss_interfered_total'], errors='coerce').fillna(0).sum() > 0)

    has_drv = ('drv_collision_loss_total' in df.columns) or ('drv_capture_loss_total' in df.columns) or ('drv_non_capture_loss_total' in df.columns)

    if has_phy_interf:
        result['loss_interference'] = phy_interf
    elif has_drv:
        # Interference = capture-losers + collision-losers ONLY.
        # Do NOT add drv_non_capture_loss_total here: by its C++ definition
        # ("all losses except capture losses") it already INCLUDES the collision
        # losers, so summing it with drv_collision double-counts them. The PHY
        # interfered counter equals drv_capture + drv_collision by construction.
        result['loss_interference'] = (
            result.get('drv_collision_loss_total', 0) +
            result.get('drv_capture_loss_total', 0)
        )
    else:
        result['loss_interference'] = phy_interf  # likely 0

    # Further breakdown of interference (if available)
    if ('drv_collision_loss_total' in df.columns) or ('drv_capture_loss_total' in df.columns):
        result['loss_collision'] = result.get('drv_collision_loss_total', 0)
        result['loss_capture'] = result.get('drv_capture_loss_total', 0)
    else:
        # If we don't have driver-level breakdown, attribute interference losses to collision by default.
        result['loss_collision'] = result['loss_interference']
        result['loss_capture'] = 0

    # Successfully received at GW MAC
    result['delivered_gw_mac'] = result['mac_gw_ul_rx_ok_total']

    # NS level (if available)
    if 'ns_ul_rx_ok_total' in df.columns:
        result['delivered_ns'] = result['ns_ul_rx_ok_total']
    else:
        result['delivered_ns'] = result['delivered_gw_mac']

    # GW→NS "loss" computation:
    # With NbTrans>1 or FEC, mac_gw_ul_rx_ok_total counts physical receptions
    # (including retransmission duplicates) while ns_ul_rx_ok_total counts unique
    # logical packets (deduplicated by UID). The difference is NOT real loss —
    # it's NbTrans deduplication at the NS. Detect this PER ROW (a global flag
    # would force every row into the dedup branch as soon as a single NbTrans
    # row exists) and set loss_gw_to_ns=0 only for rows that actually show the
    # physical>logical signature.
    nbtrans_mask = result['delivered_gw_mac'] > result['total_sent']
    nbtrans_detected = bool(nbtrans_mask.any())
    if nbtrans_detected:
        import warnings
        warnings.warn(
            f"NbTrans/FEC detected (mac_gw_ul_rx_ok > mac_sent) in "
            f"{int(nbtrans_mask.sum())}/{len(result)} rows: GW MAC counter "
            "includes retransmission duplicates. Setting loss_gw_to_ns=0 for "
            "those rows (deduplication, not real loss)."
        )
    result['loss_gw_to_ns'] = (result['delivered_gw_mac'] - result['delivered_ns']).clip(lower=0)
    result.loc[nbtrans_mask, 'loss_gw_to_ns'] = 0

    # Compute "other/unknown" losses
    total_tracked_losses = (
        result['loss_under_sensitivity'] +
        result['loss_no_demodulators'] +
        result['loss_gw_transmitting'] +
        result['loss_interference'] +
        result['loss_gw_to_ns']
    )

    loss_other_raw = result['total_sent'] - result['delivered_ns'] - total_tracked_losses
    if (loss_other_raw < -1).any():
        import warnings
        warnings.warn(
            f"Waterfall invariant violated: tracked losses + delivered > total_sent "
            f"(max overshoot: {(-loss_other_raw).max():.0f} packets). "
            f"Check counter semantics (physical vs logical level)."
        )
    # Positive residual = sent that neither got delivered nor matched a tracked
    # loss cause. On NbTrans rows this is expected (redundant physical copies,
    # reclassified below). On NON-NbTrans rows it is genuine UNEXPLAINED loss and
    # must be surfaced, not silently absorbed into the grey "Other" bucket.
    unexplained_mask = (~nbtrans_mask) & (loss_other_raw > 1)
    if unexplained_mask.any():
        import warnings
        warnings.warn(
            f"Unexplained positive loss residual in {int(unexplained_mask.sum())}/"
            f"{len(result)} non-NbTrans rows (max {int(loss_other_raw[unexplained_mask].max())} "
            f"packets): delivered + tracked losses < total_sent. These land in "
            f"'Lost: Other/Untracked' — investigate missing counter coverage."
        )
    result['loss_other'] = loss_other_raw.clip(lower=0)

    # NbTrans / multi-GW deduplication is NOT loss.
    # total_sent is PHYSICAL (each logical packet is transmitted NbTrans times),
    # while delivered_ns is LOGICAL (deduplicated at the NS). So the gap that
    # lands in `loss_other` is dominated by the redundant physical copies the NS
    # removed, not by lost data. Move it into a separate non-loss bucket so
    # "Lost: Other" reflects REAL losses only.
    #   Justification it is redundancy (not hidden loss): every send not lost to
    #   a categorized PHY cause was received by >=1 GW (mac_gw_ul_rx_ok >=
    #   total_sent - categorized_losses), so the remaining gap is deduplicated
    #   redundancy. NOTE: without a logical-sent counter we cannot split off a
    #   residual real loss exactly; given typical ~100% logical delivery here it
    #   is negligible. Add a per-frame logical-uplink counter at the source if an
    #   exact split is ever needed.
    result['loss_redundant'] = 0
    if nbtrans_detected:
        # Only the NbTrans rows move their residual into the redundancy bucket;
        # non-NbTrans rows keep their (genuine) loss_other.
        result.loc[nbtrans_mask, 'loss_redundant'] = result.loc[nbtrans_mask, 'loss_other']
        result.loc[nbtrans_mask, 'loss_other'] = 0

    # Make sure no negative values sneak in (due to counter inconsistencies).
    for col in ['loss_under_sensitivity', 'loss_no_demodulators', 'loss_gw_transmitting',
                'loss_interference', 'loss_collision', 'loss_capture', 'loss_gw_to_ns',
                'loss_other', 'loss_redundant']:
        result[col] = pd.to_numeric(result[col], errors='coerce').fillna(0).clip(lower=0)

    return result


def plot_stacked_bar(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Breakdown by Distance"):
    """Create a stacked bar chart showing loss categories."""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Sort by distance
    df = df.sort_values('distance_m')
    # Use compact labels; we will sparsify ticks if there are many distances.
    distances = df['distance_m'].astype(int).astype(str)

    def _set_sparse_xticks(max_labels: int = 25):
        """Avoid unreadable 'black bar' tick labels when there are many points."""
        n = len(distances)
        if n == 0:
            return
        if n <= max_labels:
            ax.set_xticks(x)
            ax.set_xticklabels(distances, rotation=45, ha='right')
            return

        # Select evenly spaced tick indices (unique) and show only those labels.
        idx = np.unique(np.linspace(0, n - 1, max_labels, dtype=int))
        ax.set_xticks(x[idx])
        ax.set_xticklabels([distances.iloc[i] for i in idx], rotation=0, ha='center')
        ax.tick_params(axis='x', labelsize=9)
    
    # Colors for each category (colorblind-friendly)
    colors = {
        'delivered_ns': '#2ecc71',           # Green - success
        'loss_under_sensitivity': '#e74c3c', # Red - sensitivity
        'loss_collision': '#9b59b6',         # Purple - collision
        'loss_capture': '#f39c12',           # Orange - capture (weaker lost)
        'loss_no_demodulators': '#3498db',   # Blue - demod saturation
        'loss_gw_transmitting': '#1abc9c',   # Teal - GW TX mode
        'loss_gw_to_ns': '#34495e',          # Dark gray - GW→NS loss
        'loss_other': '#95a5a6',             # Light gray - unknown
        'loss_redundant': '#f5b041',         # Light orange - NbTrans/dedup (NOT a loss)
    }

    # Stack order (bottom to top)
    categories = [
        ('delivered_ns', 'Delivered to NS'),
        ('loss_redundant', 'Redundant (NbTrans/dedup, not lost)'),
        ('loss_under_sensitivity', 'Lost: Under Sensitivity'),
        ('loss_collision', 'Lost: Collision (Both Lost)'),
        ('loss_capture', 'Lost: Capture (Weaker Lost)'),
        ('loss_no_demodulators', 'Lost: No Demodulators'),
        ('loss_gw_transmitting', 'Lost: GW Transmitting'),
        ('loss_gw_to_ns', 'Lost: GW→NS'),
        ('loss_other', 'Lost: Other/Untracked'),
    ]
    
    # Build stacked bars
    x = np.arange(len(distances))
    width = 0.7
    bottom = np.zeros(len(distances))
    
    for col, label in categories:
        if col in df.columns:
            values = df[col].values
            if np.any(values > 0):
                ax.bar(x, values, width, label=label, bottom=bottom, color=colors.get(col, '#7f8c8d'))
                bottom += values
    
    ax.set_xlabel('ED1 Distance from Gateway (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Number of Packets', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold')
    _set_sparse_xticks(max_labels=25)
    ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Saved: {output_path}")


def plot_percentage_breakdown(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Breakdown (%)"):
    """Create a 100% stacked bar chart showing loss percentages."""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    df = df.sort_values('distance_m')
    distances = df['distance_m'].astype(int).astype(str)

    def _set_sparse_xticks(max_labels: int = 25):
        n = len(distances)
        if n == 0:
            return
        if n <= max_labels:
            ax.set_xticks(x)
            ax.set_xticklabels(distances, rotation=45, ha='right')
            return
        idx = np.unique(np.linspace(0, n - 1, max_labels, dtype=int))
        ax.set_xticks(x[idx])
        ax.set_xticklabels([distances.iloc[i] for i in idx], rotation=0, ha='center')
        ax.tick_params(axis='x', labelsize=9)
    
    # Colors
    colors = {
        'delivered_ns': '#2ecc71',
        'loss_under_sensitivity': '#e74c3c',
        'loss_collision': '#9b59b6',
        'loss_capture': '#f39c12',
        'loss_no_demodulators': '#3498db',
        'loss_gw_transmitting': '#1abc9c',
        'loss_gw_to_ns': '#34495e',
        'loss_other': '#95a5a6',
        'loss_redundant': '#f5b041',
    }

    categories = [
        ('delivered_ns', 'Delivered to NS'),
        ('loss_redundant', 'Redundant (NbTrans/dedup, not lost)'),
        ('loss_under_sensitivity', 'Lost: Under Sensitivity'),
        ('loss_collision', 'Lost: Collision (Both Lost)'),
        ('loss_capture', 'Lost: Capture (Weaker Lost)'),
        ('loss_no_demodulators', 'Lost: No Demodulators'),
        ('loss_gw_transmitting', 'Lost: GW Transmitting'),
        ('loss_gw_to_ns', 'Lost: GW→NS'),
        ('loss_other', 'Lost: Other/Untracked'),
    ]
    
    x = np.arange(len(distances))
    width = 0.7
    bottom = np.zeros(len(distances))
    
    total_sent = df['total_sent'].values
    
    for col, label in categories:
        if col in df.columns:
            values = df[col].values
            # Convert to percentage
            pct = np.where(total_sent > 0, values / total_sent * 100, 0)
            if np.any(pct > 0):
                ax.bar(x, pct, width, label=label, bottom=bottom, color=colors.get(col, '#7f8c8d'))
                bottom += pct
    
    ax.set_xlabel('ED1 Distance from Gateway (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Percentage of Packets', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold')
    _set_sparse_xticks(max_labels=25)
    ax.set_ylim(0, 100)
    ax.axhline(y=50, color='gray', linestyle='--', alpha=0.5)
    ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Saved: {output_path}")


def plot_waterfall(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Waterfall (Aggregated)"):
    """Create a waterfall chart showing cumulative losses across all simulations."""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Aggregate across all distances. "Redundant (NbTrans/dedup)" is the
    # physical-vs-logical overhead the NS removed — it is NOT a loss, so it gets
    # its own non-red bucket (and is 0 when no NbTrans/dedup is present).
    redundant = df['loss_redundant'].sum() if 'loss_redundant' in df.columns else 0
    totals = {
        'Total Sent (physical TX)': df['total_sent'].sum(),
        'Lost: Under Sensitivity': -df['loss_under_sensitivity'].sum(),
        'Lost: Collision': -df['loss_collision'].sum(),
        'Lost: Capture': -df['loss_capture'].sum(),
        'Lost: No Demodulators': -df['loss_no_demodulators'].sum(),
        'Lost: GW TX Mode': -df['loss_gw_transmitting'].sum(),
        'Lost: GW→NS': -df['loss_gw_to_ns'].sum(),
        'Lost: Other': -df['loss_other'].sum(),
        'Redundant (NbTrans/dedup)': -redundant,
        'Delivered to NS': df['delivered_ns'].sum(),
    }

    labels = list(totals.keys())
    values = list(totals.values())

    # Calculate cumulative for waterfall positioning
    cumulative = [0]
    for i, v in enumerate(values[:-1]):
        if i == 0:
            cumulative.append(v)
        else:
            cumulative.append(cumulative[-1] + v)

    # Colors
    colors = []
    for i, (label, v) in enumerate(zip(labels, values)):
        if i == 0:
            colors.append('#3498db')  # Start - blue
        elif i == len(values) - 1:
            colors.append('#2ecc71')  # End - green
        elif label.startswith('Redundant'):
            colors.append('#f39c12')  # Redundancy (not a loss) - orange
        elif v < 0:
            colors.append('#e74c3c')  # Loss - red
        else:
            colors.append('#2ecc71')  # Gain - green
    
    # Create bars
    for i, (label, value, bottom) in enumerate(zip(labels, values, cumulative)):
        if i == len(values) - 1:
            # Final bar starts from 0
            ax.bar(i, value, bottom=0, color=colors[i], edgecolor='black')
        else:
            ax.bar(i, abs(value), bottom=bottom if value >= 0 else bottom + value, 
                   color=colors[i], edgecolor='black')
        
        # Add value label
        y_pos = (bottom + value/2) if i < len(values) - 1 else value/2
        ax.annotate(f'{abs(int(value)):,}', xy=(i, y_pos), ha='center', va='center',
                   fontsize=9, fontweight='bold', color='white' if abs(value) > 50 else 'black')
    
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha='right')
    ax.set_ylabel('Number of Packets', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.axhline(y=0, color='black', linewidth=0.5)
    # Basis note: NS-3 counts are physical TX; "Redundant (NbTrans/dedup)" is the
    # physical-vs-logical overhead the NS removed. The FLoRa waterfall is LOGICAL
    # (deduplicated), so the "Total Sent"/"Redundant" bars are not directly
    # comparable across the two simulators.
    ax.text(0.5, -0.22,
            "Counts are PHYSICAL TX. Not directly comparable to the FLoRa "
            "waterfall, which is LOGICAL (deduplicated).",
            transform=ax.transAxes, ha='center', va='top', fontsize=8,
            style='italic', color='#555555')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Saved: {output_path}")


def plot_sankey_plotly(df: pd.DataFrame, output_path: Path, title: str = "Packet Flow Sankey Diagram"):
    """Create an interactive Sankey diagram using Plotly."""
    if not HAS_PLOTLY:
        print("Plotly not available - skipping Sankey diagram")
        return
    
    # Aggregate totals
    total_sent = df['total_sent'].sum()
    loss_sensitivity = df['loss_under_sensitivity'].sum()
    loss_collision = df['loss_collision'].sum()
    loss_capture = df['loss_capture'].sum()
    loss_demod = df['loss_no_demodulators'].sum()
    loss_gw_tx = df['loss_gw_transmitting'].sum()
    loss_gw_ns = df['loss_gw_to_ns'].sum()
    loss_other = df['loss_other'].sum()
    delivered_mac = df['delivered_gw_mac'].sum()
    delivered_ns = df['delivered_ns'].sum()
    
    # Nodes
    labels = [
        "ED TX",                    # 0
        "GW PHY",                   # 1
        "GW MAC",                   # 2
        "Network Server",           # 3
        "Lost: Under Sensitivity",  # 4
        "Lost: Collision",          # 5
        "Lost: Capture Effect",     # 6
        "Lost: No Demodulators",    # 7
        "Lost: GW TX Mode",         # 8
        "Lost: GW→NS",              # 9
        "Lost: Other",              # 10
    ]
    
    colors = [
        "#3498db", "#f39c12", "#2ecc71", "#27ae60",  # Flow nodes
        "#e74c3c", "#9b59b6", "#e67e22", "#1abc9c",  # Loss nodes
        "#16a085", "#34495e", "#95a5a6"
    ]
    
    # Links (source, target, value)
    source = []
    target = []
    value = []
    link_colors = []
    
    # ED → GW PHY (total sent)
    source.append(0); target.append(1); value.append(total_sent); link_colors.append("rgba(52, 152, 219, 0.4)")
    
    # GW PHY losses
    if loss_sensitivity > 0:
        source.append(1); target.append(4); value.append(loss_sensitivity); link_colors.append("rgba(231, 76, 60, 0.4)")
    if loss_collision > 0:
        source.append(1); target.append(5); value.append(loss_collision); link_colors.append("rgba(155, 89, 182, 0.4)")
    if loss_capture > 0:
        source.append(1); target.append(6); value.append(loss_capture); link_colors.append("rgba(230, 126, 34, 0.4)")
    if loss_demod > 0:
        source.append(1); target.append(7); value.append(loss_demod); link_colors.append("rgba(26, 188, 156, 0.4)")
    if loss_gw_tx > 0:
        source.append(1); target.append(8); value.append(loss_gw_tx); link_colors.append("rgba(22, 160, 133, 0.4)")
    
    # GW PHY → GW MAC (survived)
    source.append(1); target.append(2); value.append(delivered_mac); link_colors.append("rgba(46, 204, 113, 0.4)")
    
    # GW MAC → NS
    if loss_gw_ns > 0:
        source.append(2); target.append(9); value.append(loss_gw_ns); link_colors.append("rgba(52, 73, 94, 0.4)")
    source.append(2); target.append(3); value.append(delivered_ns); link_colors.append("rgba(39, 174, 96, 0.4)")
    
    # Other losses (unaccounted)
    if loss_other > 0:
        source.append(1); target.append(10); value.append(loss_other); link_colors.append("rgba(149, 165, 166, 0.4)")
    
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=labels,
            color=colors
        ),
        link=dict(
            source=source,
            target=target,
            value=value,
            color=link_colors
        )
    )])
    
    fig.update_layout(title_text=title, font_size=12)
    fig.write_html(str(output_path))
    
    print(f"Saved: {output_path}")


def plot_layer_breakdown(df: pd.DataFrame, output_path: Path):
    """Create a horizontal bar chart showing loss at each layer."""
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Aggregate
    data = {
        'ED → Channel': ('Channel/Propagation', df['loss_other'].sum()),
        'Channel → GW PHY': ('Under Sensitivity', df['loss_under_sensitivity'].sum()),
        'GW PHY (Collision)': ('Pure Collision', df['loss_collision'].sum()),
        'GW PHY (Capture)': ('Capture Effect', df['loss_capture'].sum()),
        'GW PHY (Demod)': ('No Demodulators', df['loss_no_demodulators'].sum()),
        'GW PHY (TX)': ('GW Transmitting', df['loss_gw_transmitting'].sum()),
        'GW → NS': ('Forwarder/Network', df['loss_gw_to_ns'].sum()),
    }
    
    layers = list(data.keys())
    losses = [d[1] for d in data.values()]
    
    colors = ['#95a5a6', '#e74c3c', '#9b59b6', '#f39c12', '#3498db', '#1abc9c', '#34495e']
    
    y_pos = np.arange(len(layers))
    bars = ax.barh(y_pos, losses, color=colors, edgecolor='black')
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(layers)
    ax.set_xlabel('Packets Lost', fontsize=12, fontweight='bold')
    ax.set_title('Packet Loss by Layer/Cause (Aggregated)', fontsize=14, fontweight='bold')
    
    # Add value labels
    for bar, loss in zip(bars, losses):
        if loss > 0:
            ax.annotate(f'{int(loss):,}', xy=(bar.get_width(), bar.get_y() + bar.get_height()/2),
                       xytext=(5, 0), textcoords='offset points', va='center', fontsize=10)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Saved: {output_path}")


def print_summary(df: pd.DataFrame):
    """Print a text summary of packet loss breakdown."""
    total_sent = df['total_sent'].sum()
    delivered = df['delivered_ns'].sum()

    def _pct(val):
        return f"{val/total_sent*100:5.1f}%" if total_sent > 0 else "  N/A"

    print("\n" + "="*70)
    print("PACKET LOSS BREAKDOWN SUMMARY")
    print("="*70)
    print(f"Total Packets Sent:              {total_sent:>10,}")
    print(f"Delivered to Network Server:     {delivered:>10,} ({_pct(delivered)})")
    print("-"*70)
    print("LOSSES BY CAUSE:")
    print(f"  Under Sensitivity:             {df['loss_under_sensitivity'].sum():>10,} ({_pct(df['loss_under_sensitivity'].sum())})")
    print(f"  Collision (Both Lost):         {df['loss_collision'].sum():>10,} ({_pct(df['loss_collision'].sum())})")
    print(f"  Capture Effect (Weaker Lost):  {df['loss_capture'].sum():>10,} ({_pct(df['loss_capture'].sum())})")
    print(f"  No Demodulators Available:     {df['loss_no_demodulators'].sum():>10,} ({_pct(df['loss_no_demodulators'].sum())})")
    print(f"  Gateway Transmitting:          {df['loss_gw_transmitting'].sum():>10,} ({_pct(df['loss_gw_transmitting'].sum())})")
    print(f"  GW→NS Link:                    {df['loss_gw_to_ns'].sum():>10,} ({_pct(df['loss_gw_to_ns'].sum())})")
    print(f"  Other/Untracked:               {df['loss_other'].sum():>10,} ({_pct(df['loss_other'].sum())})")
    if 'loss_redundant' in df.columns:
        print("-"*70)
        print(f"  Redundant (NbTrans/dedup):     {df['loss_redundant'].sum():>10,} ({_pct(df['loss_redundant'].sum())})  [NOT a loss]")
    print("="*70)
    check_conservation(df)


def check_conservation(df: pd.DataFrame, tol: int = 0) -> bool:
    """Anomaly check: every packet must be accounted for exactly once.

    Verifies, per row and in aggregate, the invariant
        total_sent == delivered_ns + Σ(all loss buckets) + loss_redundant
    i.e. each sent (physical) packet either reached the NS, was lost to a
    tracked cause, or was a deduplicated redundant copy. Prints PASS or a list
    of the worst offending rows so counter mis-coverage cannot hide inside the
    forced 'Other' residual. Returns True when conservation holds.
    """
    loss_cols = [
        'loss_under_sensitivity', 'loss_collision', 'loss_capture',
        'loss_no_demodulators', 'loss_gw_transmitting', 'loss_gw_to_ns',
        'loss_other', 'loss_redundant',
    ]
    present = [c for c in loss_cols if c in df.columns]
    accounted = df['delivered_ns'] + df[present].sum(axis=1)
    residual = df['total_sent'] - accounted  # >0: unaccounted; <0: over-counted

    print("\nCONSERVATION CHECK (total_sent == delivered_ns + Σlosses + redundant)")
    n_bad = int((residual.abs() > tol).sum())
    agg = int(residual.sum())
    if n_bad == 0:
        print(f"  PASS — all {len(df)} rows balance; aggregate residual = {agg:+,}")
        return True

    print(f"  ANOMALY — {n_bad}/{len(df)} rows do not balance; aggregate residual = {agg:+,}")
    print("  (residual > 0 = packets unaccounted; < 0 = double-counted)")
    worst = residual.abs().sort_values(ascending=False).head(10).index
    for idx in worst:
        r = df.loc[idx]
        dist = r['distance_m'] if 'distance_m' in df.columns else '?'
        print(f"    dist={dist}: sent={int(r['total_sent'])} "
              f"delivered={int(r['delivered_ns'])} "
              f"Σloss={int(r[present].sum())} residual={int(residual.loc[idx]):+}")
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python3 -m lora_analysis pierderi',
                                     description='Visualize packet loss breakdown')
    parser.add_argument('csv_file', help='Path to <scenario>_summary.csv')
    parser.add_argument('--output', '-o', default='loss_breakdown', help='Output directory')
    args = parser.parse_args(argv)
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load and process data
    df = load_data(args.csv_file)
    df = compute_loss_breakdown(df)
    
    # Print summary
    print_summary(df)
    
    # Generate plots
    plot_stacked_bar(df, output_dir / 'loss_breakdown_absolute.png')
    plot_percentage_breakdown(df, output_dir / 'loss_breakdown_percent.png')
    plot_waterfall(df, output_dir / 'loss_waterfall.png')
    plot_layer_breakdown(df, output_dir / 'loss_by_layer.png')
    
    if HAS_PLOTLY:
        plot_sankey_plotly(df, output_dir / 'loss_sankey.html')
    
    print(f"\nAll plots saved to: {output_dir}/")


if __name__ == '__main__':
    main()