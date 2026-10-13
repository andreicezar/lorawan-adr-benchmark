"""
flora_analysis/config.py

Configuration constants, dataclasses, and helper functions for FLoRa analysis.
Mirrors the NS-3 LoRa analysis framework structure for consistency.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional
import math

from .ini_reader import read_pathloss_params


# =============================================================================
# ENUMS
# =============================================================================

class Scenario(Enum):
    """Analysis scenario types."""
    BASE = auto()       # 1 ED → 1 GW (baseline coverage)
    COLLISION = auto()  # 2 EDs, same SF/TP (interference analysis)
    CAPTURE = auto()    # 2 EDs, different SF/TP (capture effect exploitation)
    ADROPT = auto()     # N EDs → K GWs, ADRopt + optional inter-packet FEC
    ADRTTN = auto()     # N EDs → K GWs, legacy TTN ADR baseline (no FEC)
    NED = auto()        # multi-ED scaling sweep: DER / extraction vs nED (per SNR)


class Profile(Enum):
    """Output profile controlling number of generated files."""
    MINIMAL = auto()    # Few essential plots (2-3 files)
    STANDARD = auto()   # Default set (~10 files)
    FULL = auto()       # All plots + per-TP breakdowns (20+ files)
    ADROPT = auto()     # Paper figures only (DER/PLR vs GW, FEC comparisons)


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

# Time on Air [ms] for 15-byte payload (no-FEC baseline, EU868 125kHz BW)
TOA_MS_15B: Dict[int, int] = {
    7: 26,
    8: 46,
    9: 82,
    10: 165,
    11: 329,
    12: 659,
}

# Coutaud et al. WiMob 2020 reference data — single source of truth (T9)
COUTAUD_REFERENCE: Dict[str, Dict[int, float]] = {
    "fig3_der_adropt": {1: 0.0520, 2: 0.0125, 4: 0.0042, 8: 0.0018},
    "fig3_der_adrttn": {1: 0.0780, 2: 0.0310, 4: 0.0095, 8: 0.0048},
    "fig4_plr_adropt": {1: 0.0480, 2: 0.0108, 4: 0.0035, 8: 0.0012},
    "fig4_plr_adrttn": {1: 0.0720, 2: 0.0285, 4: 0.0082, 8: 0.0040},
}

# Capture effect threshold [dB] - minimum RSSI difference for capture
CAPTURE_THRESHOLD_DB: float = 6.0

# TX power range [dBm] - EU868 typical
TX_POWER_MIN: int = 2
TX_POWER_MAX: int = 14

# Default path loss exponent for log-distance model
PATH_LOSS_EXPONENT: float = 2.08  # Free space ≈ 2.0, urban ≈ 2.7-3.5

# Reference distance and path loss for log-distance model
# NOTE: In FLoRa's LoRaLogNormalShadowing model, PL(d0) can be configured (PL_d0_db).
# These constants are SAFE defaults used only when no ini/parameters are available.
DEFAULT_REFERENCE_DISTANCE_M: float = 100.0
DEFAULT_REFERENCE_PATH_LOSS_DB: float = 103.139  # PL(d0) at d0=100m (calibrated)
REFERENCE_DISTANCE_M: float = DEFAULT_REFERENCE_DISTANCE_M
REFERENCE_PATH_LOSS_DB: float = DEFAULT_REFERENCE_PATH_LOSS_DB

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

# Composite color dictionaries (ns-3 analysis compatibility)
# NOTE: defined without forward references to keep module import-safe.
COLORS = {
    'sf': {7: COLORS_SF[0], 8: COLORS_SF[1], 9: COLORS_SF[2], 10: COLORS_SF[3], 11: COLORS_SF[4], 12: COLORS_SF[5]},
    'tp': {2: COLORS_TP[0], 4: COLORS_TP[2], 6: COLORS_TP[4], 8: COLORS_TP[6], 10: COLORS_TP[1], 12: COLORS_TP[3], 14: COLORS_TP[5]},
    'ed': {0: COLORS_ED[0], 1: COLORS_ED[1], 2: COLORS_ED[2], 3: COLORS_ED[0]},
    'scenario': {'base': '#1f77b4', 'collision': '#d62728', 'capture': '#2ca02c'},
}

MARKERS = {
    'sf': {7: 'o', 8: 's', 9: '^', 10: 'D', 11: 'v', 12: 'p'},
    'tp': {2: 'o', 4: 's', 6: '^', 8: 'D', 10: 'v', 12: 'p', 14: '*'},
    'ed': {0: 'o', 1: 's', 2: '^', 3: 'D'},
    'outcome': {
        'BOTH_LOST': 'x',
        'ED1_WIN': 'o',
        'ED2_WIN': 's',
        'BOTH_OK': '^',
        'COLLISION': 'v',
        'PARTIAL': 'D',
        'AMBIGUOUS': 'D',
        'UNKNOWN': 'D',
    },
}

CMAP = {'der': 'RdYlGn',
        'rssi': 'viridis',
        'snr': 'coolwarm',
        'collision': 'Reds',
        'capture': 'RdYlBu_r',
        'default': 'RdYlGn'}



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
    ini_path: Optional[Path] = None  # Optional OMNeT++ ini for propagation params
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
    
    # Output toggles (used by batch runner)
    generate_plots: bool = True
    generate_csv: bool = True
    generate_markdown: bool = True

    # Logging control
    verbose: int = 0
    quiet: bool = False

    # Derived ED2 config (built in __post_init__)
    ed2_config: Optional[Dict] = field(default=None, init=False)
    pathloss_params: Optional[Dict] = field(default=None, init=False)
    
    def __post_init__(self):
        """Convert paths, load propagation params (if available), and build ED2 config."""
        self.input_path = Path(self.input_path).expanduser().resolve()
        self.output_path = Path(self.output_path).expanduser().resolve()

        # Discover/read ini for propagation parameters (d0, gamma, sigma, PL_d0_db)
        ini_path: Optional[Path] = None
        if self.ini_path:
            ini_path = Path(self.ini_path).expanduser().resolve()
        else:
            ini_path = _detect_ini_file(self.input_path, self.scenario)

        if ini_path and ini_path.exists():
            self.ini_path = ini_path
            pl = read_pathloss_params(ini_path)
        else:
            pl = None

        # Store the propagation parameters actually used by the simulator (or safe defaults).
        self.pathloss_params = {
            'path_loss_type': (pl.path_loss_type if pl else None),
            'gamma': (pl.gamma if (pl and pl.gamma is not None) else PATH_LOSS_EXPONENT),
            'd0_m': (pl.d0_m if (pl and pl.d0_m is not None) else REFERENCE_DISTANCE_M),
            'sigma_db': (pl.sigma_db if (pl and pl.sigma_db is not None) else 0.0),
            # If ini doesn't provide PL(d0), default to calibrated value (103.139 dB at d0=100m).
            'pl_d0_db': (pl.pl_d0_db if (pl and pl.pl_d0_db is not None) else REFERENCE_PATH_LOSS_DB),
        }

        # Build ED2 config dict for capture scenario
        self.ed2_config = {
            'distance': self.ed2_distance,
            'sf': self.ed2_sf,
            'tp': self.ed2_tp,
        }

        # Ensure output directory exists
        self.output_path.mkdir(parents=True, exist_ok=True)


    def get_pathloss_kwargs(self) -> Dict[str, float]:
        """Return kwargs for compute_path_loss()/compute_rssi() consistent with the simulator."""
        if not self.pathloss_params:
            return {
                'exponent': PATH_LOSS_EXPONENT,
                'ref_loss_db': REFERENCE_PATH_LOSS_DB,
                'ref_distance_m': REFERENCE_DISTANCE_M,
            }
        return {
            'exponent': float(self.pathloss_params.get('gamma', PATH_LOSS_EXPONENT)),
            'ref_loss_db': float(self.pathloss_params.get('pl_d0_db', REFERENCE_PATH_LOSS_DB)),
            'ref_distance_m': float(self.pathloss_params.get('d0_m', REFERENCE_DISTANCE_M)),
        }

def _detect_ini_file(search_root: Path, scenario: Scenario) -> Optional[Path]:
    """
    Best-effort discovery of an OMNeT++ ini file near the result exports.

    Priority order:
      1) omnetpp.ini
      2) filenames containing the scenario name (collision/capture/base)
      3) filenames containing 'scenario'
      4) any .ini (if exactly one candidate)

    Returns:
        Path to ini file or None.
    """
    scenario_key = scenario.name.lower()

    candidates: List[Path] = []
    # Search in the input directory and its parent (common layouts: results/<run>/json + ini nearby)
    for root in [search_root, search_root.parent]:
        if root.exists():
            candidates.extend(sorted(root.glob("*.ini")))

    # Also search one level deep (avoid huge recursive scans by default)
    for root in [search_root]:
        if root.exists():
            candidates.extend(sorted(root.glob("*/*.ini")))

    # Deduplicate
    seen = set()
    unique: List[Path] = []
    for p in candidates:
        rp = str(p.resolve())
        if rp not in seen:
            seen.add(rp)
            unique.append(p)

    if not unique:
        return None

    def score(p: Path) -> int:
        name = p.name.lower()
        if name == "omnetpp.ini":
            return 100
        if scenario_key in name:
            return 90
        if "scenario" in name:
            return 80
        return 10

    unique.sort(key=lambda p: (-score(p), len(str(p))))
    # If multiple low-confidence ini files exist, we still pick best-scored one.
    return unique[0]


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


def compute_path_loss(
    distance_m: float,
    exponent: float = PATH_LOSS_EXPONENT,
    ref_loss_db: float = REFERENCE_PATH_LOSS_DB,
    ref_distance_m: float = REFERENCE_DISTANCE_M,
    # Compatibility shim: some call sites pass these (from INI), but the
    # analysis path-loss is intentionally deterministic (shadowing ignored).
    path_loss_type: Optional[str] = None,
    sigma: Optional[float] = None,
    **_ignored: Any,
) -> float:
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
