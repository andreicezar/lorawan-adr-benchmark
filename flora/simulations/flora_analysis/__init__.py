"""
FLoRa Analysis Framework
========================

Modular Python framework for analyzing OMNeT++/FLoRa LoRaWAN simulation results.

Basic Usage
-----------
>>> from flora_analysis import analyze
>>> results = analyze("json_exports/", scenario="base", output="plots/")

Advanced Usage
--------------
>>> from flora_analysis import Config, Scenario, Profile, run_analysis
>>> config = Config(
...     input_path="json_exports/",
...     output_path="plots/",
...     scenario=Scenario.COLLISION,
...     profile=Profile.FULL,
...     ed2_distance=3000.0,
... )
>>> results = run_analysis(config)

Components
----------
- loaders: Data loading from FLoRa JSON exports
- metrics: Metric computation (DER, PLR, RSSI, SNR, collision, capture)
- plots: Visualization (heatmaps, lineplots, distributions)
- exporters: Output generation (CSV, Markdown)
"""

__version__ = "0.1.0"
__author__ = "FLoRa Analysis Team"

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
    # Version info
    '__version__',
    
    # Configuration
    'Config',
    'Scenario',
    'Profile',
    
    # Entry points
    'analyze',
    'run_analysis',
    
    # Loaders
    'BaseLoader',
    'CollisionLoader',
    'CaptureLoader',
    
    # Utilities
    'get_color_for_sf',
    'get_marker_for_sf',
    'compute_path_loss',
    'compute_rssi',
    'compute_delta_rssi',
    'compute_max_distance',
]
