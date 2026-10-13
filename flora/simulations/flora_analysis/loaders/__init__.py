"""
flora_analysis/loaders/__init__.py

Loaders for FLoRa simulation results.
"""

from .common import (
    FileMeta,
    RunFiles,
    parse_filename,
    discover_files,
    group_by_run,
    group_by_model,
    load_json,
    load_and_normalize,
    find_scalar_value,
    extract_vector_samples,
    extract_histogram_stats,
    NodeRadioSamples,
    extract_per_node_radio_samples,
)

from .base_loader import BaseLoader
from .collision_loader import CollisionLoader
from .capture_loader import CaptureLoader
from .adropt_loader import AdroptLoader


__all__ = [
    # Data structures
    'FileMeta',
    'RunFiles',
    
    # Common utilities
    'parse_filename',
    'discover_files',
    'group_by_run',
    'group_by_model',
    'load_json',
    'load_and_normalize',
    'find_scalar_value',
    'extract_vector_samples',
    'extract_histogram_stats',
    'NodeRadioSamples',
    'extract_per_node_radio_samples',
    
    # Loaders
    'BaseLoader',
    'CollisionLoader',
    'CaptureLoader',
    'AdroptLoader',
]
