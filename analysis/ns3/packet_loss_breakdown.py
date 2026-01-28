#!/usr/bin/env python3
"""
Packet Loss Breakdown Visualization for NS-3 LoRaWAN Simulations

Creates:
1. Sankey diagram showing packet flow through the stack
2. Stacked bar chart showing loss breakdown by distance
3. Waterfall chart showing cumulative losses

Usage:
    python packet_loss_breakdown.py <summary_csv> [--output <dir>]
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
    """Load and validate the summary CSV."""
    df = pd.read_csv(csv_path)
    
    # Required columns
    required = [
        'distance_m', 'mac_ed_ul_tx_req_total', 'mac_gw_ul_rx_ok_total',
        'phy_gw_loss_interfered_total', 'phy_gw_loss_under_sensitivity_total',
        'phy_gw_loss_no_more_receivers_total', 'phy_gw_loss_tx_mode_total'
    ]
    
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    
    return df


def compute_loss_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compute loss breakdown per row."""
    result = df.copy()
    
    # Total sent
    result['total_sent'] = result['mac_ed_ul_tx_req_total']
    
    # Loss categories (PHY level)
    result['loss_under_sensitivity'] = result['phy_gw_loss_under_sensitivity_total']
    result['loss_no_demodulators'] = result['phy_gw_loss_no_more_receivers_total']
    result['loss_gw_transmitting'] = result['phy_gw_loss_tx_mode_total']
    result['loss_interference'] = result['phy_gw_loss_interfered_total']
    
    # Further breakdown of interference (if available)
    if 'drv_collision_loss_total' in df.columns:
        result['loss_collision'] = result['drv_collision_loss_total']
        result['loss_capture'] = result['drv_capture_loss_total']
    else:
        result['loss_collision'] = result['loss_interference']
        result['loss_capture'] = 0
    
    # Successfully received
    result['delivered_gw_mac'] = result['mac_gw_ul_rx_ok_total']
    
    # NS level (if available)
    if 'ns_ul_rx_ok_total' in df.columns:
        result['delivered_ns'] = result['ns_ul_rx_ok_total']
        result['loss_gw_to_ns'] = result['delivered_gw_mac'] - result['delivered_ns']
        result['loss_gw_to_ns'] = result['loss_gw_to_ns'].clip(lower=0)
    else:
        result['delivered_ns'] = result['delivered_gw_mac']
        result['loss_gw_to_ns'] = 0
    
    # Compute "other/unknown" losses
    total_tracked_losses = (
        result['loss_under_sensitivity'] +
        result['loss_no_demodulators'] +
        result['loss_gw_transmitting'] +
        result['loss_interference'] +
        result['loss_gw_to_ns']
    )
    result['loss_other'] = (result['total_sent'] - result['delivered_ns'] - total_tracked_losses).clip(lower=0)
    
    return result


def plot_stacked_bar(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Breakdown by Distance"):
    """Create a stacked bar chart showing loss categories."""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Sort by distance
    df = df.sort_values('distance_m')
    distances = df['distance_m'].astype(str) + 'm'
    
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
    }
    
    # Stack order (bottom to top)
    categories = [
        ('delivered_ns', 'Delivered to NS'),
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
    
    ax.set_xlabel('ED1 Distance from Gateway', fontsize=12, fontweight='bold')
    ax.set_ylabel('Number of Packets', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(distances, rotation=45, ha='right')
    ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Saved: {output_path}")


def plot_percentage_breakdown(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Breakdown (%)"):
    """Create a 100% stacked bar chart showing loss percentages."""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    df = df.sort_values('distance_m')
    distances = df['distance_m'].astype(str) + 'm'
    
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
    }
    
    categories = [
        ('delivered_ns', 'Delivered to NS'),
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
    
    ax.set_xlabel('ED1 Distance from Gateway', fontsize=12, fontweight='bold')
    ax.set_ylabel('Percentage of Packets', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(distances, rotation=45, ha='right')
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
    
    # Aggregate across all distances
    totals = {
        'Total Sent': df['total_sent'].sum(),
        'Lost: Under Sensitivity': -df['loss_under_sensitivity'].sum(),
        'Lost: Collision': -df['loss_collision'].sum(),
        'Lost: Capture': -df['loss_capture'].sum(),
        'Lost: No Demodulators': -df['loss_no_demodulators'].sum(),
        'Lost: GW TX Mode': -df['loss_gw_transmitting'].sum(),
        'Lost: GW→NS': -df['loss_gw_to_ns'].sum(),
        'Lost: Other': -df['loss_other'].sum(),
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
    for i, v in enumerate(values):
        if i == 0:
            colors.append('#3498db')  # Start - blue
        elif i == len(values) - 1:
            colors.append('#2ecc71')  # End - green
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
    
    print("\n" + "="*70)
    print("PACKET LOSS BREAKDOWN SUMMARY")
    print("="*70)
    print(f"Total Packets Sent:              {total_sent:>10,}")
    print(f"Delivered to Network Server:     {delivered:>10,} ({delivered/total_sent*100:5.1f}%)")
    print("-"*70)
    print("LOSSES BY CAUSE:")
    print(f"  Under Sensitivity:             {df['loss_under_sensitivity'].sum():>10,} ({df['loss_under_sensitivity'].sum()/total_sent*100:5.1f}%)")
    print(f"  Collision (Both Lost):         {df['loss_collision'].sum():>10,} ({df['loss_collision'].sum()/total_sent*100:5.1f}%)")
    print(f"  Capture Effect (Weaker Lost):  {df['loss_capture'].sum():>10,} ({df['loss_capture'].sum()/total_sent*100:5.1f}%)")
    print(f"  No Demodulators Available:     {df['loss_no_demodulators'].sum():>10,} ({df['loss_no_demodulators'].sum()/total_sent*100:5.1f}%)")
    print(f"  Gateway Transmitting:          {df['loss_gw_transmitting'].sum():>10,} ({df['loss_gw_transmitting'].sum()/total_sent*100:5.1f}%)")
    print(f"  GW→NS Link:                    {df['loss_gw_to_ns'].sum():>10,} ({df['loss_gw_to_ns'].sum()/total_sent*100:5.1f}%)")
    print(f"  Other/Untracked:               {df['loss_other'].sum():>10,} ({df['loss_other'].sum()/total_sent*100:5.1f}%)")
    print("="*70)


def main():
    parser = argparse.ArgumentParser(description='Visualize packet loss breakdown')
    parser.add_argument('csv_file', help='Path to collision_summary.csv')
    parser.add_argument('--output', '-o', default='loss_breakdown', help='Output directory')
    args = parser.parse_args()
    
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