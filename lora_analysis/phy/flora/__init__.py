"""
FLoRa PHY analysis (article 1): the base, collision and capture scenarios
from the OMNeT++/FLoRa JSON exports (opp_scavetool).

Moved unchanged from omnet/flora/simulations/flora_analysis (2026-10-14); the
ADRopt sweeps of FLoRa go through lora_analysis.snr / lora_analysis.ned, the same
code as ns-3 (python3 -m lora_analysis snr|ned --sim flora).

    python3 -m lora_analysis phy --sim flora --input <json_dir> --scenario base|collision|capture
    python3 -m lora_analysis pierderi --sim flora <json_dir> --out <dir>

>>> from lora_analysis.phy.flora import analyze
>>> results = analyze("json_exports/<export>/", scenario="base", output="plots/")

Components
----------
- loaders: Data loading from FLoRa JSON exports
- metrics: Metric computation (DER, PLR, RSSI, SNR, collision, capture)
- plots: Visualization (heatmaps, lineplots, distributions)
- exporters: Output generation (CSV, Markdown)
- packet_loss_breakdown: PHY / MAC loss breakdown from the trace vectors
"""

# Core API
from .config import Config, Scenario, Profile

# Main entry points
from .core import analyze, run_analysis

# Loaders (for advanced usage)
from .loaders import BaseLoader, CollisionLoader, CaptureLoader

# Utility functions
from .config import (
    get_color_for_sf,
    get_marker_for_sf,
    compute_path_loss,
    compute_rssi,
    compute_delta_rssi,
    compute_max_distance,
)

__all__ = [
    'Config',
    'Scenario',
    'Profile',
    'analyze',
    'run_analysis',
    'BaseLoader',
    'CollisionLoader',
    'CaptureLoader',
    'get_color_for_sf',
    'get_marker_for_sf',
    'compute_path_loss',
    'compute_rssi',
    'compute_delta_rssi',
    'compute_max_distance',
]
