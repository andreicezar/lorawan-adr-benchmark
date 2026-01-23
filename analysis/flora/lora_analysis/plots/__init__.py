"""
FLoRa Analysis - Plotting Module
================================
Visualization functions for FLoRa simulation results.
"""

from .heatmaps import (
    plot_der_heatmap,
    plot_rssi_heatmap,
    plot_snr_heatmap,
    plot_collision_heatmap,
    plot_dominance_heatmap,
)

from .lineplots import (
    plot_der_vs_distance,
    plot_rssi_vs_distance,
    plot_snr_vs_distance,
    plot_collision_vs_distance,
    plot_capture_vs_delta_rssi,
    plot_throughput_vs_distance,
)

from .distributions import (
    plot_rssi_distribution,
    plot_snr_distribution,
    plot_der_distribution,
    plot_outcome_distribution,
    plot_delta_rssi_histogram,
    plot_packets_histogram,
)

__all__ = [
    # Heatmaps
    'plot_der_heatmap',
    'plot_rssi_heatmap',
    'plot_snr_heatmap',
    'plot_collision_heatmap',
    'plot_dominance_heatmap',
    # Line plots
    'plot_der_vs_distance',
    'plot_rssi_vs_distance',
    'plot_snr_vs_distance',
    'plot_collision_vs_distance',
    'plot_capture_vs_delta_rssi',
    'plot_throughput_vs_distance',
    # Distributions
    'plot_rssi_distribution',
    'plot_snr_distribution',
    'plot_der_distribution',
    'plot_outcome_distribution',
    'plot_delta_rssi_histogram',
    'plot_packets_histogram',
]
