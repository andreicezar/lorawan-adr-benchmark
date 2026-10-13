"""
Configuration and constants shared across all modules.

This module provides:
1. Default PHY constants (can be overridden by simulation_config.json)
2. Visual/plotting constants
3. Configuration dataclass for analysis runs
4. Helper functions for calculations

The configuration priority is:
1. simulation_config.json (extracted from source files)
2. CLI arguments
3. Default values in this file
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum, auto
from pathlib import Path


class Scenario(Enum):
    """Supported simulation scenarios."""
    BASE = auto()       # 1 ED -> 1 GW
    COLLISION = auto()  # 2 EDs, same SF/TP
    CAPTURE = auto()    # 2 EDs, different SF/TP
    ADROPT = auto()     # N EDs -> K GWs, ADRopt + optional inter-packet FEC
    ADRTTN = auto()     # N EDs -> K GWs, legacy TTN ADR baseline (no FEC)
    NED = auto()        # multi-ED scaling sweep: DER / extraction vs nED (per SNR)


class Profile(Enum):
    """Output profile - controls how many plots are generated."""
    MINIMAL = auto()    # Only essential plots
    STANDARD = auto()   # Standard set
    FULL = auto()       # All plots
    ADROPT = auto()     # Paper figures only (DER/PLR vs GW, FEC comparisons)


# =============================================================================
# VISUAL CONSTANTS (consistent with FLoRa for comparison)
# =============================================================================

COLORS = {
    'sf': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b'],  # SF7-SF12
    'tp': ['#1f77b4', '#aec7e8', '#ff7f0e', '#ffbb78',
           '#2ca02c', '#98df8a', '#d62728', '#ff9896'],  # TP2-TP14 (aligned with FLoRa)
    'ed': ['#1f77b4', '#ff7f0e', '#2ca02c'],  # ED1, ED2, ED3
    'scenario': {'base': '#1f77b4', 'collision': '#d62728', 'capture': '#2ca02c'},
}

MARKERS = {
    'sf': ['o', 's', '^', 'D', 'v', 'p'],  # SF7-SF12
    'ed': ['o', 's'],  # ED1, ED2
}

CMAP = {
    'default': 'RdYlGn',
    'der': 'RdYlGn',
    'rssi': 'viridis',
    'snr': 'coolwarm',
    'collision': 'Reds',
    'capture': 'RdYlBu_r',
}


# =============================================================================
# DEFAULT PHY CONSTANTS
# These are the fallback values if not found in simulation_config.json
# =============================================================================

DEFAULT_SENSITIVITY = {
    7: -123.0,
    8: -126.0,
    9: -129.0,
    10: -132.0,
    11: -134.5,
    12: -137.0,
}

DEFAULT_SNR_THRESHOLD = {
    7: -7.5,
    8: -10.0,
    9: -12.5,
    10: -15.0,
    11: -17.5,
    12: -20.0,
}

DEFAULT_TOA_MS = {
    7: 41,
    8: 72,
    9: 144,
    10: 289,
    11: 578,
    12: 1318,
}

# Time on Air [ms] for 15-byte payload (no-FEC baseline, EU868 125kHz BW)
DEFAULT_TOA_MS_15B = {
    7: 26,
    8: 46,
    9: 82,
    10: 165,
    11: 329,
    12: 659,
}

# Coutaud et al. WiMob 2020 reference data — single source of truth (T9)
COUTAUD_REFERENCE = {
    "fig3_der_adropt": {1: 0.0520, 2: 0.0125, 4: 0.0042, 8: 0.0018},
    "fig3_der_adrttn": {1: 0.0780, 2: 0.0310, 4: 0.0095, 8: 0.0048},
    "fig4_plr_adropt": {1: 0.0480, 2: 0.0108, 4: 0.0035, 8: 0.0012},
    "fig4_plr_adrttn": {1: 0.0720, 2: 0.0285, 4: 0.0082, 8: 0.0040},
}

DEFAULT_CAPTURE_THRESHOLD_DB = 6.0

DEFAULT_PATH_LOSS = {
    'reference_distance': 100,  # meters
    'reference_loss': 103.139,  # dB at reference distance
    'exponent': 2.08,           # path loss exponent (n)
}


# =============================================================================
# RUNTIME CONFIGURATION (loaded from simulation_config.json)
# =============================================================================

# These will be populated when config is loaded
_runtime_config = {
    'sensitivity': DEFAULT_SENSITIVITY.copy(),
    'snr_threshold': DEFAULT_SNR_THRESHOLD.copy(),
    'toa_ms': DEFAULT_TOA_MS.copy(),
    'capture_threshold_db': DEFAULT_CAPTURE_THRESHOLD_DB,
    'path_loss': DEFAULT_PATH_LOSS.copy(),
    'ed2_config': None,
    'loaded_from': None,
}


def load_runtime_config(config_path: Path) -> Dict[str, Any]:
    """
    Load runtime configuration from simulation_config.json.
    
    Args:
        config_path: Path to simulation_config.json
        
    Returns:
        Dictionary with loaded configuration
    """
    import json
    
    config_path = Path(config_path)
    if not config_path.exists():
        return _runtime_config
    
    try:
        with open(config_path, 'r') as f:
            data = json.load(f)
        
        # Update runtime config with loaded values
        if 'sensitivities' in data:
            # Convert string keys to int
            _runtime_config['sensitivity'] = {
                int(k): v for k, v in data['sensitivities'].items()
            }
        
        if 'toa_ms' in data:
            _runtime_config['toa_ms'] = {
                int(k): v for k, v in data['toa_ms'].items()
            }
        
        if 'capture_threshold_db' in data:
            _runtime_config['capture_threshold_db'] = data['capture_threshold_db']
        
        if 'path_loss' in data:
            _runtime_config['path_loss'].update(data['path_loss'])
        
        if 'ed2' in data:
            _runtime_config['ed2_config'] = data['ed2']
        
        _runtime_config['loaded_from'] = str(config_path)
        
        print(f"[config] Loaded runtime config from {config_path}")
        
    except Exception as e:
        print(f"[config] Error loading runtime config: {e}")
    
    return _runtime_config


def get_runtime_config() -> Dict[str, Any]:
    """Get current runtime configuration."""
    return _runtime_config


# =============================================================================
# ACCESSOR FUNCTIONS (use runtime config with fallback to defaults)
# =============================================================================


# Expose as module-level variables for backward compatibility.
#
# NOTE: these need to behave like dicts *and* reflect updates done by load_runtime_config().
# Using `property(...)` at module scope creates a `property` descriptor (not a dict), which breaks callers.
from collections.abc import Mapping

class RuntimeMapping(Mapping):
    """Dict-like view over a key inside the global _runtime_config."""
    def __init__(self, key: str, default: dict):
        self._key = key
        self._default = default

    def _current(self) -> dict:
        v = _runtime_config.get(self._key, self._default)
        return v if isinstance(v, dict) else self._default

    def __getitem__(self, k):
        return self._current()[k]

    def __iter__(self):
        return iter(self._current())

    def __len__(self):
        return len(self._current())

    def get(self, k, default=None):
        return self._current().get(k, default)

    def copy(self):
        return self._current().copy()

    def __repr__(self):
        return repr(self._current())


SENSITIVITY = RuntimeMapping('sensitivity', DEFAULT_SENSITIVITY)
SNR_THRESHOLD = RuntimeMapping('snr_threshold', DEFAULT_SNR_THRESHOLD)
TOA_MS = RuntimeMapping('toa_ms', DEFAULT_TOA_MS)

# These are currently unused by the analysis modules, but keep them as plain values for compatibility.
CAPTURE_THRESHOLD_DB = _runtime_config.get('capture_threshold_db', DEFAULT_CAPTURE_THRESHOLD_DB)
PATH_LOSS_DEFAULTS = _runtime_config.get('path_loss', DEFAULT_PATH_LOSS)
def get_sensitivity(sf: int) -> float:
    """Get receiver sensitivity for given SF."""
    sens = _runtime_config.get('sensitivity', DEFAULT_SENSITIVITY)
    return sens.get(sf, -130.0)


def get_snr_threshold(sf: int) -> float:
    """Get SNR threshold for given SF."""
    thresh = _runtime_config.get('snr_threshold', DEFAULT_SNR_THRESHOLD)
    return thresh.get(sf, -15.0)


def get_toa_ms(sf: int) -> int:
    """Get Time on Air in milliseconds for given SF."""
    toa = _runtime_config.get('toa_ms', DEFAULT_TOA_MS)
    return toa.get(sf, 1000)


def get_capture_threshold() -> float:
    """Get capture effect threshold in dB."""
    return _runtime_config.get('capture_threshold_db', DEFAULT_CAPTURE_THRESHOLD_DB)


def get_path_loss_params() -> Dict[str, float]:
    """Get path loss model parameters."""
    return _runtime_config.get('path_loss', DEFAULT_PATH_LOSS)


def get_ed2_config() -> Optional[Dict]:
    """Get ED2 configuration if loaded from simulation config."""
    return _runtime_config.get('ed2_config')


# =============================================================================
# CONFIGURATION CLASS
# =============================================================================

@dataclass
class Config:
    """
    Configuration for analysis run.
    
    This class combines:
    - Extracted simulation config (from simulation_config.json)
    - CLI overrides
    - Default values
    """
    
    # Input/Output
    input_path: Path = field(default_factory=lambda: Path("."))
    output_path: Path = field(default_factory=lambda: Path("plots"))
    
    # Scenario
    scenario: Scenario = Scenario.BASE
    profile: Profile = Profile.STANDARD
    
    # Optional overrides
    z_default: Optional[int] = None  # Default z_ed if not in CSV
    
    # ED2 configuration (for collision/capture scenarios)
    # These will be loaded from simulation_config.json if available
    ed2_distance: Optional[float] = None
    ed2_sf: Optional[int] = None
    ed2_tp: Optional[int] = None
    ed2_config: Optional[Dict] = None  # Alternative: pass as dict
    
    # Filtering
    sf_filter: Optional[List[int]] = None   # e.g., [7, 12]
    tp_filter: Optional[List[int]] = None   # e.g., [2, 14]
    dist_filter: Optional[List[int]] = None # e.g., [1000, 3000]
    
    # Output control
    save_csv: bool = True
    save_plots: bool = True
    show_plots: bool = False
    dpi: int = 300
    
    # Comparison mode
    compare_scenarios: bool = False
    comparison_paths: Dict[str, Path] = field(default_factory=dict)
    
    # Runtime config loaded from JSON
    _sim_config_loaded: bool = False
    
    def __post_init__(self):
        """Convert string paths to Path objects and load simulation config."""
        if isinstance(self.input_path, str):
            self.input_path = Path(self.input_path)
        if isinstance(self.output_path, str):
            self.output_path = Path(self.output_path)
        if isinstance(self.scenario, str):
            self.scenario = Scenario[self.scenario.upper()]
        if isinstance(self.profile, str):
            self.profile = Profile[self.profile.upper()]
        
        # Try to load simulation config from input path
        self._load_simulation_config()
        
        # Build ed2_config from individual params if not provided as dict
        if self.ed2_config is None:
            if any(v is not None for v in [self.ed2_distance, self.ed2_sf, self.ed2_tp]):
                self.ed2_config = {
                    'distance': self.ed2_distance,
                    'sf': self.ed2_sf,
                    'tp': self.ed2_tp,
                }
    
    def _load_simulation_config(self):
        """Load configuration from simulation_config.json if available."""
        if self._sim_config_loaded:
            return
        
        # Try to find and load simulation_config.json
        config_path = self.input_path / "simulation_config.json"
        if not config_path.exists():
            # Try parent directory
            config_path = self.input_path.parent / "simulation_config.json"
        
        if config_path.exists():
            runtime = load_runtime_config(config_path)
            
            # Update ED2 config if not already set
            if runtime.get('ed2_config') and self.ed2_config is None:
                ed2 = runtime['ed2_config']
                if self.ed2_distance is None and ed2.get('distance') is not None:
                    self.ed2_distance = ed2['distance']
                if self.ed2_sf is None and ed2.get('sf') is not None:
                    self.ed2_sf = ed2['sf']
                if self.ed2_tp is None and ed2.get('tp') is not None:
                    self.ed2_tp = ed2['tp']
                
                self.ed2_config = {
                    'distance': self.ed2_distance,
                    'sf': self.ed2_sf,
                    'tp': self.ed2_tp,
                }
            
            self._sim_config_loaded = True
    
    def get_ed2_distance(self) -> Optional[float]:
        """Get ED2 distance, with fallback to runtime config."""
        if self.ed2_distance is not None:
            return self.ed2_distance
        ed2 = get_ed2_config()
        return ed2.get('distance') if ed2 else None
    
    def get_ed2_sf(self) -> Optional[int]:
        """Get ED2 spreading factor, with fallback to runtime config."""
        if self.ed2_sf is not None:
            return self.ed2_sf
        ed2 = get_ed2_config()
        return ed2.get('sf') if ed2 else None
    
    def get_ed2_tp(self) -> Optional[int]:
        """Get ED2 transmit power, with fallback to runtime config."""
        if self.ed2_tp is not None:
            return self.ed2_tp
        ed2 = get_ed2_config()
        return ed2.get('tp') if ed2 else None


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_color_for_sf(sf: int) -> str:
    """Get consistent color for a spreading factor."""
    idx = sf - 7
    if 0 <= idx < len(COLORS['sf']):
        return COLORS['sf'][idx]
    return '#333333'


def get_marker_for_sf(sf: int) -> str:
    """Get consistent marker for a spreading factor."""
    idx = sf - 7
    if 0 <= idx < len(MARKERS['sf']):
        return MARKERS['sf'][idx]
    return 'o'


def get_color_for_tp(tp: int) -> str:
    """Get consistent color for a transmit power."""
    idx = tp - 2
    if 0 <= idx < len(COLORS['tp']):
        return COLORS['tp'][idx]
    return '#333333'


def compute_path_loss(distance: float, 
                      ref_dist: float = None,
                      ref_loss: float = None,
                      exponent: float = None) -> float:
    """
    Compute path loss using Log-Distance model.
    
    PL(d) = L0 + 10*n*log10(d/d0)
    
    Parameters are loaded from runtime config if not provided.
    """
    import math
    
    if distance <= 0:
        return float('inf')
    
    params = get_path_loss_params()
    ref_dist = ref_dist or params['reference_distance']
    ref_loss = ref_loss or params['reference_loss']
    exponent = exponent or params['exponent']
    
    return ref_loss + 10 * exponent * math.log10(distance / ref_dist)


def compute_rssi(tx_power: float, distance: float) -> float:
    """Compute expected RSSI at receiver."""
    return tx_power - compute_path_loss(distance)


def compute_delta_rssi(d1: float, d2: float, tp1: float = 14, tp2: float = 14) -> float:
    """
    Compute RSSI difference between two transmitters at the gateway.
    
    ΔRSSI = RSSI1 - RSSI2 = (TP1 - TP2) + PL(d2) - PL(d1)
    
    Positive = ED1 stronger, Negative = ED2 stronger
    """
    rssi1 = compute_rssi(tp1, d1)
    rssi2 = compute_rssi(tp2, d2)
    return rssi1 - rssi2


def compute_max_distance(sf: int, tp: int, margin_db: float = 0) -> float:
    """
    Compute maximum transmission distance.
    
    Find d where RSSI = Sensitivity + margin
    
    Args:
        sf: Spreading factor
        tp: Transmit power in dBm
        margin_db: Required margin above sensitivity
    
    Returns:
        Maximum distance in meters
    """
    import math
    
    sensitivity = get_sensitivity(sf)
    target_rssi = sensitivity + margin_db
    params = get_path_loss_params()
    
    # RSSI = TP - PL(d)
    # target_rssi = tp - (ref_loss + 10*n*log10(d/d0))
    # log10(d/d0) = (tp - target_rssi - ref_loss) / (10*n)
    # d = d0 * 10^((tp - target_rssi - ref_loss) / (10*n))
    
    exponent_val = (tp - target_rssi - params['reference_loss']) / (10 * params['exponent'])
    return params['reference_distance'] * (10 ** exponent_val)
