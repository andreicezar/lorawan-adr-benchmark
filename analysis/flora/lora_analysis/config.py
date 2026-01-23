"""
flora_analysis/config.py

Configuration constants, dataclasses, and helper functions for FLoRa analysis.
Mirrors the NS-3 LoRa analysis framework structure for consistency.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Dict, List, Optional
import math


# =============================================================================
# ENUMS
# =============================================================================

class Scenario(Enum):
    """Analysis scenario types."""
    BASE = auto()       # 1 ED → 1 GW (baseline coverage)
    COLLISION = auto()  # 2 EDs, same SF/TP (interference analysis)
    CAPTURE = auto()    # 2 EDs, different SF/TP (capture effect exploitation)


class Profile(Enum):
    """Output profile controlling number of generated files."""
    MINIMAL = auto()    # Few essential plots (2-3 files)
    STANDARD = auto()   # Default set (~10 files)
    FULL = auto()       # All plots + per-TP breakdowns (20+ files)


# =============================================================================
# PHYSICAL CONSTANTS (LoRaWAN)
# =============================================================================

# Receiver sensitivity per SF [dBm] - SX1276 typical values
SENSITIVITY: Dict[int, float] = {
    7: -123.0,
    8: -126.0,
    9: -129.0,
    10: -132.0,
    11: -134.5,
    12: -137.0,
}

# SNR demodulation threshold per SF [dB]
SNR_THRESHOLD: Dict[int, float] = {
    7: -7.5,
    8: -10.0,
    9: -12.5,
    10: -15.0,
    11: -17.5,
    12: -20.0,
}

# Time on Air [ms] for 50-byte payload (EU868 125kHz BW)
TOA_MS: Dict[int, int] = {
    7: 41,
    8: 72,
    9: 144,
    10: 289,
    11: 578,
    12: 1318,
}

# Capture effect threshold [dB] - minimum RSSI difference for capture
CAPTURE_THRESHOLD_DB: float = 6.0

# TX power range [dBm] - EU868 typical
TX_POWER_MIN: int = 2
TX_POWER_MAX: int = 14

# Default path loss exponent for log-distance model
PATH_LOSS_EXPONENT: float = 2.08  # Free space ≈ 2.0, urban ≈ 2.7-3.5

# Reference distance and path loss for log-distance model
REFERENCE_DISTANCE_M: float = 1.0
REFERENCE_PATH_LOSS_DB: float = 127.41  # At 868 MHz

# Spreading factor range
SF_MIN: int = 7
SF_MAX: int = 12
SF_RANGE: List[int] = list(range(SF_MIN, SF_MAX + 1))

# Default simulation parameters
DEFAULT_SENT_PACKETS: int = 500
DEFAULT_PAYLOAD_BYTES: int = 50


# =============================================================================
# COLOR PALETTE (consistent with NS-3 for comparison)
# =============================================================================

# Colors for SF7-SF12 (6 colors)
COLORS_SF: List[str] = [
    '#1f77b4',  # SF7 - blue
    '#ff7f0e',  # SF8 - orange
    '#2ca02c',  # SF9 - green
    '#d62728',  # SF10 - red
    '#9467bd',  # SF11 - purple
    '#8c564b',  # SF12 - brown
]

# Colors for TP values
COLORS_TP: List[str] = [
    '#1f77b4', '#aec7e8', '#ff7f0e', '#ffbb78',
    '#2ca02c', '#98df8a', '#d62728', '#ff9896',
]

# Colors for end devices (collision/capture scenarios)
COLORS_ED: List[str] = ['#1f77b4', '#ff7f0e', '#2ca02c']

# Markers for SF7-SF12
MARKERS_SF: List[str] = ['o', 's', '^', 'D', 'v', 'p']

# Colormap for heatmaps
CMAP_HEATMAP: str = 'RdYlGn'
CMAP_DIVERGING: str = 'RdBu_r'


# =============================================================================
# CONFIGURATION DATACLASS
# =============================================================================

@dataclass
class Config:
    """
    Configuration for FLoRa analysis.
    
    Attributes:
        input_path: Directory containing FLoRa JSON exports
        output_path: Directory for analysis outputs
        scenario: Analysis scenario type (BASE, COLLISION, CAPTURE)
        profile: Output profile (MINIMAL, STANDARD, FULL)
        ed2_distance: ED2 distance for collision/capture scenarios [m]
        ed2_sf: ED2 spreading factor for capture scenario
        ed2_tp: ED2 transmit power for capture scenario [dBm]
        model_filter: Optional path loss model name filter
        sf_filter: Optional SF filter (single value or list)
        tp_filter: Optional TP filter (single value or list)
        recursive: Search JSON files recursively
        sent_packets: Number of packets sent per simulation
        payload_bytes: Payload size in bytes
    """
    input_path: Path
    output_path: Path
    scenario: Scenario = Scenario.BASE
    profile: Profile = Profile.STANDARD
    
    # ED2 configuration (collision/capture scenarios)
    ed2_distance: float = 3000.0
    ed2_sf: int = 12
    ed2_tp: int = 14
    
    # Filtering options
    model_filter: Optional[str] = None
    sf_filter: Optional[List[int]] = None
    tp_filter: Optional[List[int]] = None
    
    # File discovery
    recursive: bool = True
    
    # Simulation parameters
    sent_packets: int = DEFAULT_SENT_PACKETS
    payload_bytes: int = DEFAULT_PAYLOAD_BYTES
    
    # Derived ED2 config (built in __post_init__)
    ed2_config: Optional[Dict] = field(default=None, init=False)
    
    def __post_init__(self):
        """Convert paths and build ED2 config."""
        self.input_path = Path(self.input_path).expanduser().resolve()
        self.output_path = Path(self.output_path).expanduser().resolve()
        
        # Build ED2 config dict for capture scenario
        self.ed2_config = {
            'distance': self.ed2_distance,
            'sf': self.ed2_sf,
            'tp': self.ed2_tp,
        }
        
        # Ensure output directory exists
        self.output_path.mkdir(parents=True, exist_ok=True)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_color_for_sf(sf: int) -> str:
    """Get color for a spreading factor."""
    idx = sf - SF_MIN
    if 0 <= idx < len(COLORS_SF):
        return COLORS_SF[idx]
    return '#333333'  # fallback gray


def get_marker_for_sf(sf: int) -> str:
    """Get marker style for a spreading factor."""
    idx = sf - SF_MIN
    if 0 <= idx < len(MARKERS_SF):
        return MARKERS_SF[idx]
    return 'o'  # fallback circle


def get_color_for_tp(tp: int, tp_range: Optional[List[int]] = None) -> str:
    """Get color for a transmit power value."""
    if tp_range is None:
        tp_range = list(range(TX_POWER_MIN, TX_POWER_MAX + 1, 2))
    try:
        idx = tp_range.index(tp) % len(COLORS_TP)
        return COLORS_TP[idx]
    except ValueError:
        return '#333333'


def compute_path_loss(distance_m: float, 
                      exponent: float = PATH_LOSS_EXPONENT,
                      ref_loss_db: float = REFERENCE_PATH_LOSS_DB,
                      ref_distance_m: float = REFERENCE_DISTANCE_M) -> float:
    """
    Compute path loss using log-distance model.
    
    PL(d) = PL(d0) + 10 * n * log10(d / d0)
    
    Args:
        distance_m: Distance in meters
        exponent: Path loss exponent (n)
        ref_loss_db: Reference path loss at d0 [dB]
        ref_distance_m: Reference distance d0 [m]
    
    Returns:
        Path loss in dB
    """
    if distance_m <= 0:
        return 0.0
    if distance_m <= ref_distance_m:
        return ref_loss_db
    
    return ref_loss_db + 10.0 * exponent * math.log10(distance_m / ref_distance_m)


def compute_rssi(tp_dbm: int, distance_m: float, **kwargs) -> float:
    """
    Compute expected RSSI at receiver.
    
    RSSI = TX_Power - PathLoss
    
    Args:
        tp_dbm: Transmit power in dBm
        distance_m: Distance in meters
        **kwargs: Additional arguments for path loss calculation
    
    Returns:
        RSSI in dBm
    """
    path_loss = compute_path_loss(distance_m, **kwargs)
    return tp_dbm - path_loss


def compute_delta_rssi(d1: float, d2: float, 
                       tp1: int = 14, tp2: int = 14,
                       exponent: float = PATH_LOSS_EXPONENT) -> float:
    """
    Compute RSSI difference between two end devices at gateway.
    
    Positive value means ED1 is stronger.
    
    Args:
        d1: Distance of ED1 to gateway [m]
        d2: Distance of ED2 to gateway [m]
        tp1: TX power of ED1 [dBm]
        tp2: TX power of ED2 [dBm]
        exponent: Path loss exponent
    
    Returns:
        ΔRSSI in dB (RSSI_ED1 - RSSI_ED2)
    """
    if d1 <= 0 or d2 <= 0:
        return 0.0
    
    # ΔRSSI = (TP1 - PL1) - (TP2 - PL2)
    #       = (TP1 - TP2) - 10*n*log10(d1/d2)
    delta_tp = tp1 - tp2
    delta_pl = 10.0 * exponent * math.log10(d1 / d2)
    
    return delta_tp - delta_pl


def compute_max_distance(sf: int, tp_dbm: int, margin_db: float = 0.0,
                         exponent: float = PATH_LOSS_EXPONENT) -> float:
    """
    Compute maximum communication distance for given SF and TX power.
    
    Args:
        sf: Spreading factor (7-12)
        tp_dbm: Transmit power in dBm
        margin_db: Additional margin above sensitivity [dB]
        exponent: Path loss exponent
    
    Returns:
        Maximum distance in meters
    """
    if sf not in SENSITIVITY:
        raise ValueError(f"Invalid SF: {sf}")
    
    sensitivity = SENSITIVITY[sf]
    max_path_loss = tp_dbm - sensitivity - margin_db
    
    # Invert path loss formula: d = d0 * 10^((PL - PL0) / (10*n))
    if max_path_loss <= REFERENCE_PATH_LOSS_DB:
        return REFERENCE_DISTANCE_M
    
    delta_pl = max_path_loss - REFERENCE_PATH_LOSS_DB
    distance = REFERENCE_DISTANCE_M * (10.0 ** (delta_pl / (10.0 * exponent)))
    
    return distance


def sf_to_index(sf: int) -> int:
    """Convert SF to 0-based index."""
    return sf - SF_MIN


def index_to_sf(idx: int) -> int:
    """Convert 0-based index to SF."""
    return idx + SF_MIN


# =============================================================================
# FLoRa JSON FILE PATTERNS
# =============================================================================

# JSON export file suffixes
JSON_SUFFIXES = {
    '_scalars.json': 'scalars',
    '_app.json': 'app',
    '_app_vectors.json': 'app',  # alternative name
    '_histograms.json': 'histograms',
    '_parameters.json': 'parameters',
}

# Vector names for RSSI extraction
VECTOR_RSSI_NAMES = [
    'Vector of RSSI per node',
    'RSSI',
    'receivedRSSI:vector',
    'receivedRSSI',
]

# Vector names for SNIR/SNR extraction
VECTOR_SNIR_NAMES = [
    'Vector of SNIR per node',
    'SNIR',
    'Snir',
    'receivedSNIR:vector',
    'minSnir:vector',
]

# Histogram names for RSSI fallback
HIST_RSSI_NAMES = [
    'receivedRSSI',
    'receivedRSSI:histogram',
]

# Histogram names for SNIR fallback
HIST_SNIR_NAMES = [
    'minSnir:histogram',
    'minSnir',
    'receivedSNIR',
    'receivedSnir',
    'snir:histogram',
]

# Scalar names for received packet counts (at gateway)
SCALAR_RECEIVED_NAMES = [
    'LoRa_GWPacketReceived:count',       # FLoRa: gateway packet forwarder
    'LoRaGWRadioReceptionFinishedCorrect:count',  # FLoRa: gateway radio
    'totalReceivedPackets',               # Network server total
    'receivedPackets',
    'totalPacketsReceived',
]

# Scalar names for sent packet counts (at end device)
SCALAR_SENT_NAMES = [
    'sentPackets',                        # FLoRa: app layer
    'LoRa_AppPacketSent:count',          # FLoRa: app layer (alternative)
    'LoRaTransmissionCreated:count',     # FLoRa: radio transmitter
    'numSent',                            # MAC layer
]

# Legacy alias for backward compatibility
SCALAR_PACKET_NAMES = SCALAR_RECEIVED_NAMES

# Network server module pattern
NS_MODULE_PATTERN = r'\.networkServer\.'
GW_MODULE_PATTERN = r'\.loRaGW\[.*\]'
ED_MODULE_PATTERN = r'\.loRaNodes\[.*\]'
APP_MODULE_PATTERN = r'\.app\['
PACKETFORWARDER_MODULE_PATTERN = r'\.packetForwarder'
