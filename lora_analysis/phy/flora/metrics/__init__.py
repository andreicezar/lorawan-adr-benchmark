"""
lora_analysis/phy/flora/metrics/__init__.py

Metrics computations for FLoRa analysis.
"""

from .common import (
    compute_der,
    compute_plr,
    compute_throughput,
    compute_energy_per_packet,
    compute_energy_efficiency,
    compute_link_budget,
    compute_snr_margin,
    add_common_metrics,
    create_summary_table,
    compute_max_range_table,
    compute_sf_comparison,
)

from .collision import (
    compute_collision_metrics,
    compute_capture_efficiency,
    find_collision_boundaries,
    classify_by_outcome,
    compute_fairness_index,
    compute_collision_probability,
    compute_outcome_statistics,
)

from .capture import (
    compute_capture_metrics,
    compute_dominance,
    compute_orthogonality_gain,
    find_optimal_tp_difference,
    compute_capture_threshold_empirical,
    compute_capture_zones,
    compute_sf_orthogonality_matrix,
)


__all__ = [
    # Common metrics
    'compute_der',
    'compute_plr',
    'compute_throughput',
    'compute_energy_per_packet',
    'compute_energy_efficiency',
    'compute_link_budget',
    'compute_snr_margin',
    'add_common_metrics',
    'create_summary_table',
    'compute_max_range_table',
    'compute_sf_comparison',
    
    # Collision metrics
    'compute_collision_metrics',
    'compute_capture_efficiency',
    'find_collision_boundaries',
    'classify_by_outcome',
    'compute_fairness_index',
    'compute_collision_probability',
    'compute_outcome_statistics',
    
    # Capture metrics
    'compute_capture_metrics',
    'compute_dominance',
    'compute_orthogonality_gain',
    'find_optimal_tp_difference',
    'compute_capture_threshold_empirical',
    'compute_capture_zones',
    'compute_sf_orthogonality_matrix',
]
