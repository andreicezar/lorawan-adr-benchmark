"""
Configuration and constants shared across all modules.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum, auto
from pathlib import Path


class Scenario(Enum):
    """Supported simulation scenarios."""
    BASE = auto()       # 1 ED -> 1 GW
    COLLISION = auto()  # 2 EDs, same SF/TP
    CAPTURE = auto()    # 2 EDs, different SF/TP


class Profile(Enum):
    """Output profile - controls how many plots are generated."""
    MINIMAL = auto()    # Only essential plots
    STANDARD = auto()   # Standard set
    FULL = auto()       # All plots


# =============================================================================
# VISUAL CONSTANTS (consistent with FLoRa for comparison)
# =============================================================================

COLORS = {
    'sf': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b'],  # SF7-SF12
    'tp': ['#e41a1c', '#377eb8', '#4daf4a', '#984ea3', '#ff7f00', '#ffff33',
           '#a65628', '#f781bf', '#999999', '#66c2a5', '#fc8d62', '#8da0cb', '#e78ac3'],  # TP2-TP14
    'ed': ['#1f77b4', '#ff7f0e'],  # ED1, ED2
    'scenario': {'base': '#2ca02c', 'collision': '#d62728', 'capture': '#9467bd'},
}

MARKERS = {
    'sf': ['o', 's', '^', 'D', 'v', 'p'],  # SF7-SF12
    'ed': ['o', 's'],  # ED1, ED2
}

CMAP = {
    'default': 'RdYlGn',
    'rssi': 'RdYlGn_r',  # Reversed - higher RSSI is better
    'snr': 'RdYlGn',
    'collision': 'YlOrRd',
    'capture': 'RdYlBu',
}

# =============================================================================
# PHY CONSTANTS
# =============================================================================

# Sensitivities per SF (dBm) - from LoRa specification
SENSITIVITY = {
    7: -123,
    8: -126,
    9: -129,
    10: -132,
    11: -134.5,
    12: -137,
}

# SNR thresholds per SF (dB) - minimum SNR for demodulation
SNR_THRESHOLD = {
    7: -7.5,
    8: -10,
    9: -12.5,
    10: -15,
    11: -17.5,
    12: -20,
}

# Time on Air approximations (ms) for 50-byte payload at 125kHz BW
TOA_MS = {
    7: 41,
    8: 72,
    9: 144,
    10: 289,
    11: 578,
    12: 1318,
}

# Capture threshold (dB) - theoretical, to be calibrated from simulations
CAPTURE_THRESHOLD_DB = 6.0

# Path loss model defaults (Log-Distance)
PATH_LOSS_DEFAULTS = {
    'reference_distance': 100,  # meters
    'reference_loss': 103.139,  # dB at reference distance
    'exponent': 2.08,           # path loss exponent
}


# =============================================================================
# CONFIGURATION CLASS
# =============================================================================

@dataclass
class Config:
    """Configuration for analysis run."""
    
    # Input/Output
    input_path: Path = field(default_factory=lambda: Path("."))
    output_path: Path = field(default_factory=lambda: Path("plots"))
    
    # Scenario
    scenario: Scenario = Scenario.BASE
    profile: Profile = Profile.STANDARD
    
    # Optional overrides
    z_default: Optional[int] = None  # Default z_ed if not in CSV
    
    # ED2 configuration (for collision/capture scenarios)
    ed2_distance: float = 3000.0
    ed2_sf: int = 12
    ed2_tp: int = 14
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
    
    def __post_init__(self):
        """Convert string paths to Path objects."""
        if isinstance(self.input_path, str):
            self.input_path = Path(self.input_path)
        if isinstance(self.output_path, str):
            self.output_path = Path(self.output_path)
        if isinstance(self.scenario, str):
            self.scenario = Scenario[self.scenario.upper()]
        if isinstance(self.profile, str):
            self.profile = Profile[self.profile.upper()]
        
        # Build ed2_config from individual params if not provided as dict
        if self.ed2_config is None:
            self.ed2_config = {
                'distance': self.ed2_distance,
                'sf': self.ed2_sf,
                'tp': self.ed2_tp,
            }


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


def get_sensitivity(sf: int) -> float:
    """Get receiver sensitivity for given SF."""
    return SENSITIVITY.get(sf, -130)


def get_snr_threshold(sf: int) -> float:
    """Get SNR threshold for given SF."""
    return SNR_THRESHOLD.get(sf, -15)


def compute_path_loss(distance: float, 
                      ref_dist: float = PATH_LOSS_DEFAULTS['reference_distance'],
                      ref_loss: float = PATH_LOSS_DEFAULTS['reference_loss'],
                      exponent: float = PATH_LOSS_DEFAULTS['exponent']) -> float:
    """
    Compute path loss using Log-Distance model.
    
    PL(d) = L0 + 10*n*log10(d/d0)
    """
    import math
    if distance <= 0:
        return float('inf')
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
