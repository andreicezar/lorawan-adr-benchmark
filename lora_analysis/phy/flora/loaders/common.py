"""
lora_analysis/phy/flora/loaders/common.py

Common utilities for loading FLoRa JSON exports.
Handles file discovery, filename parsing, and JSON structure normalization.
"""

from __future__ import annotations

import itertools
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..config import JSON_SUFFIXES


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass(frozen=True)
class FileMeta:
    """Metadata extracted from FLoRa JSON filename."""
    model: str
    nodes: int
    gateways: int
    distance_m: float
    sf: int
    tp: int
    file_type: str  # scalars, app, histograms, parameters
    
    @property
    def key(self) -> Tuple:
        """Unique key for grouping files from same simulation run."""
        return (self.model, self.nodes, self.gateways, self.distance_m, self.sf, self.tp)


@dataclass
class RunFiles:
    """Collection of JSON files for a single simulation run."""
    prefix: str
    meta: Optional[FileMeta]
    scalars: Optional[Path] = None
    app: Optional[Path] = None
    histograms: Optional[Path] = None
    parameters: Optional[Path] = None
    
    @property
    def has_scalars(self) -> bool:
        return self.scalars is not None
    
    @property
    def has_app(self) -> bool:
        return self.app is not None
    
    @property
    def is_complete(self) -> bool:
        """Check if all expected files are present."""
        return self.scalars is not None


# =============================================================================
# FILENAME PARSING
# =============================================================================

# Primary pattern: {model}-n{nodes}-gw{gateways}-d{distance}m-sf{sf}-tp{tp}_{type}.json
FILENAME_PATTERN = re.compile(
    r'^(?P<model>.+?)-n(?P<nodes>\d+)-gw(?P<gw>\d+)-d(?P<dist>\d+)m-sf(?P<sf>\d+)-tp(?P<tp>\d+)_(?P<type>\w+)\.json$',
    re.IGNORECASE
)

# Alternative pattern: scenario_sim_pathloss_sf{sf}_tp{tp}_dist{dist}_{type}.json
ALT_PATTERN = re.compile(
    r'sf(?P<sf>\d+).*tp(?P<tp>\d+).*dist(?P<dist>\d+)',
    re.IGNORECASE
)

# Flexible parameter extraction patterns
RE_SF = re.compile(r'(?:^|[_\-])sf(?P<sf>\d+)(?:[_\-]|$|m)', re.IGNORECASE)
RE_TP = re.compile(r'(?:^|[_\-])tp(?P<tp>\d+)(?:[_\-]|$)', re.IGNORECASE)
RE_DIST = re.compile(r'(?:^|[_\-])d(?:ist)?(?P<dist>\d+)(?:m)?(?:[_\-]|$)', re.IGNORECASE)
RE_MODEL = re.compile(r'^(?P<model>[A-Za-z][A-Za-z0-9]*(?:Shadowing|FreeSpace|LogNormal|PathLoss)?)', re.IGNORECASE)


def parse_filename(path: Path) -> Optional[FileMeta]:
    """
    Parse FLoRa JSON filename to extract simulation parameters.
    
    Supports multiple naming conventions:
    1. {model}-n{nodes}-gw{gateways}-d{distance}m-sf{sf}-tp{tp}_{type}.json
    2. Flexible patterns with sf/tp/dist anywhere in filename
    
    Args:
        path: Path to JSON file
    
    Returns:
        FileMeta if parsing successful, None otherwise
    """
    filename = path.name
    
    # Try primary pattern first
    match = FILENAME_PATTERN.match(filename)
    if match:
        return FileMeta(
            model=normalize_model_name(match.group('model')),
            nodes=int(match.group('nodes')),
            gateways=int(match.group('gw')),
            distance_m=float(match.group('dist')),
            sf=int(match.group('sf')),
            tp=int(match.group('tp')),
            file_type=match.group('type').lower(),
        )
    
    # Try flexible extraction
    sf_match = RE_SF.search(filename)
    tp_match = RE_TP.search(filename)
    dist_match = RE_DIST.search(filename)
    
    if sf_match and tp_match and dist_match:
        # Determine file type from suffix
        file_type = 'unknown'
        for suffix, ftype in JSON_SUFFIXES.items():
            if filename.lower().endswith(suffix.lower()):
                file_type = ftype
                break
        
        # Try to extract model from beginning
        model_match = RE_MODEL.match(filename)
        model = model_match.group('model') if model_match else 'unknown'
        
        return FileMeta(
            model=model,
            nodes=1,  # default
            gateways=1,  # default
            distance_m=float(dist_match.group('dist')),
            sf=int(sf_match.group('sf')),
            tp=int(tp_match.group('tp')),
            file_type=file_type,
        )
    
    return None


def get_run_prefix(path: Path) -> str:
    """
    Extract run prefix from filename (removes type suffix).
    
    Example: "Model-n1-gw1-d1000m-sf7-tp14_scalars.json" -> "Model-n1-gw1-d1000m-sf7-tp14"
    """
    filename = path.name
    for suffix in JSON_SUFFIXES.keys():
        if filename.lower().endswith(suffix.lower()):
            return filename[:-len(suffix)]
    
    # Fallback: remove .json
    if filename.lower().endswith('.json'):
        return filename[:-5]
    
    return filename


# =============================================================================
# FILE DISCOVERY
# =============================================================================

def discover_files(input_path: Path, pattern: str = "*.json", 
                   recursive: bool = True) -> List[Path]:
    """
    Discover JSON files in input directory.
    
    Args:
        input_path: Directory to search
        pattern: Glob pattern for file matching
        recursive: Search subdirectories
    
    Returns:
        List of matching file paths
    """
    if not input_path.exists():
        return []
    
    if recursive:
        return sorted(input_path.rglob(pattern))
    else:
        return sorted(input_path.glob(pattern))


def filter_by_suffix(files: List[Path], suffix: str) -> List[Path]:
    """Filter files by suffix (case-insensitive)."""
    suffix_lower = suffix.lower()
    return [f for f in files if f.name.lower().endswith(suffix_lower)]


def filter_scalars(files: List[Path]) -> List[Path]:
    """Filter for scalar JSON files."""
    return filter_by_suffix(files, '_scalars.json')


def filter_app(files: List[Path]) -> List[Path]:
    """Filter for app/vector JSON files."""
    result = filter_by_suffix(files, '_app.json')
    result.extend(filter_by_suffix(files, '_app_vectors.json'))
    return result


def filter_histograms(files: List[Path]) -> List[Path]:
    """Filter for histogram JSON files."""
    return filter_by_suffix(files, '_histograms.json')


def filter_parameters(files: List[Path]) -> List[Path]:
    """Filter for parameter JSON files."""
    return filter_by_suffix(files, '_parameters.json')


def group_by_run(files: List[Path]) -> Dict[str, RunFiles]:
    """
    Group JSON files by simulation run.
    
    Args:
        files: List of JSON file paths
    
    Returns:
        Dict mapping run prefix to RunFiles
    """
    groups: Dict[str, RunFiles] = {}
    
    for path in files:
        prefix = get_run_prefix(path)
        
        if prefix not in groups:
            meta = parse_filename(path)
            groups[prefix] = RunFiles(prefix=prefix, meta=meta)
        
        # Determine file type and assign
        filename_lower = path.name.lower()
        if filename_lower.endswith('_scalars.json'):
            groups[prefix].scalars = path
        elif filename_lower.endswith('_app.json') or filename_lower.endswith('_app_vectors.json'):
            groups[prefix].app = path
        elif filename_lower.endswith('_histograms.json'):
            groups[prefix].histograms = path
        elif filename_lower.endswith('_parameters.json'):
            groups[prefix].parameters = path
    
    return groups


def group_by_model(files: List[Path]) -> Dict[str, List[Path]]:
    """
    Group files by path loss model.
    
    Args:
        files: List of JSON file paths
    
    Returns:
        Dict mapping model name to file list
    """
    groups: Dict[str, List[Path]] = {}
    
    for path in files:
        meta = parse_filename(path)
        model = meta.model if meta else 'unknown'
        groups.setdefault(model, []).append(path)
    
    return groups


# =============================================================================
# JSON LOADING
# =============================================================================

def load_json(path: Path) -> Any:
    """
    Load JSON file with error handling.
    
    Args:
        path: Path to JSON file
    
    Returns:
        Parsed JSON content
    
    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If JSON is invalid
    """
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)


def normalize_json_list(obj: Any) -> List[Dict[str, Any]]:
    """
    Normalize JSON content to a list of dicts.
    
    Handles various OMNeT++ export formats:
    - Direct list: [...]
    - Wrapped: {"items": [...]} or {"data": [...]}
    - Single dict: {...}
    
    Args:
        obj: Parsed JSON content
    
    Returns:
        List of dict entries
    """
    if obj is None:
        return []
    
    if isinstance(obj, list):
        return [x for x in obj if isinstance(x, dict)]
    
    if isinstance(obj, dict):
        # Try common wrapper keys
        for key in ('items', 'data', 'vectors', 'scalars', 'histograms', 'parameters'):
            value = obj.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
        
        # Check for run-keyed format: {"run_0": {"scalars": [...]}}
        for key, value in obj.items():
            if isinstance(value, dict):
                for subkey in ('scalars', 'vectors', 'histograms', 'parameters'):
                    subvalue = value.get(subkey)
                    if isinstance(subvalue, list):
                        return [x for x in subvalue if isinstance(x, dict)]
        
        # Single dict entry
        return [obj]
    
    return []


def load_and_normalize(path: Path) -> List[Dict[str, Any]]:
    """
    Load JSON file and normalize to list of dicts.
    
    Args:
        path: Path to JSON file
    
    Returns:
        Normalized list of dict entries
    """
    if not path.exists():
        return []
    
    try:
        data = load_json(path)
        return normalize_json_list(data)
    except Exception as e:
        print(f"Warning: Error loading {path}: {e}")
        return []


# =============================================================================
# ENTRY EXTRACTION
# =============================================================================

def find_entry_by_name(entries: List[Dict], names: List[str], 
                       module_pattern: Optional[str] = None) -> Optional[Dict]:
    """
    Find first entry matching any of the given names.
    
    Args:
        entries: List of JSON entries
        names: List of acceptable entry names
        module_pattern: Optional regex pattern for module filtering
    
    Returns:
        First matching entry or None
    """
    name_set = set(names)
    module_re = re.compile(module_pattern) if module_pattern else None
    
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        
        entry_name = entry.get('name')
        if entry_name not in name_set:
            continue
        
        if module_re:
            module = entry.get('module', '')
            if not module_re.search(module):
                continue
        
        return entry
    
    return None


def find_scalar_value(
    entries: List[Dict],
    names: Optional[List[str]] = None,
    module_pattern: Optional[str] = None,
    *,
    # Backwards/forwards-compatible aliases used across loader versions
    scalar_name: Optional[str] = None,
    module_regex: Optional[str] = None,
) -> Optional[float]:
    """Find a scalar value by name.

    This project has historically used two calling conventions:
      1) find_scalar_value(entries, names=[...], module_pattern=...)
      2) find_scalar_value(entries, scalar_name="...", module_regex=...)

    The collision loader (ns-3 parity patch) uses (2). To avoid fragile coupling,
    this helper accepts both conventions.

    Args:
        entries: List of scalar entries (dicts).
        names: Acceptable scalar names.
        module_pattern: Optional regex pattern for module filtering.
        scalar_name: Single scalar name alias (alternative to names).
        module_regex: Alias for module_pattern.

    Returns:
        Scalar value or None.
    """

    # Normalize aliases
    if module_pattern is None and module_regex is not None:
        module_pattern = module_regex

    if names is None:
        names = []
    if scalar_name:
        # Merge (avoid duplicates)
        if scalar_name not in names:
            names = list(names) + [scalar_name]

    if not names:
        return None

    entry = find_entry_by_name(entries, names, module_pattern)
    if entry and 'value' in entry:
        try:
            return float(entry['value'])
        except (TypeError, ValueError):
            return None
    return None


# =============================================================================
# SCALAR SELECTION (LAYERED / MULTI-MATCH)
# =============================================================================


@dataclass(frozen=True)
class ScalarPick:
    """Represents a scalar selection result with provenance."""

    value: Optional[float]
    name: Optional[str] = None
    module: Optional[str] = None
    module_pattern: Optional[str] = None
    n_matches: int = 0
    policy: str = "first"  # first|sum

    @property
    def source(self) -> str:
        """Compact human-readable source string for debugging / reporting."""
        if self.value is None:
            return "none"
        mp = self.module_pattern or "<any>"
        nm = self.name or "<unknown>"
        return f"{self.policy}:{nm} @ {mp} (matches={self.n_matches})"


def _iter_scalar_matches(entries: List[Dict], names: List[str],
                         module_pattern: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return all scalar entries matching names (+ optional module regex)."""
    name_set = set(names)
    module_re = re.compile(module_pattern) if module_pattern else None
    out: List[Dict[str, Any]] = []

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get('name') not in name_set:
            continue
        if module_re:
            module = entry.get('module', '')
            if not module_re.search(module):
                continue
        if 'value' not in entry:
            continue
        out.append(entry)
    return out


def sum_scalar_values(entries: List[Dict], names: List[str],
                      module_pattern: Optional[str] = None) -> ScalarPick:
    """Sum all scalar values matching the given names (+ optional module regex)."""
    matches = _iter_scalar_matches(entries, names, module_pattern)
    if not matches:
        return ScalarPick(value=None, module_pattern=module_pattern, n_matches=0, policy="sum")

    total = 0.0
    n_ok = 0
    for m in matches:
        try:
            total += float(m.get('value'))
            n_ok += 1
        except (TypeError, ValueError):
            continue

    if n_ok == 0:
        return ScalarPick(value=None, module_pattern=module_pattern, n_matches=0, policy="sum")

    # Name/module of the first match for provenance (sum policy implies many)
    return ScalarPick(
        value=float(total),
        name=str(matches[0].get('name')),
        module=str(matches[0].get('module', '')),
        module_pattern=module_pattern,
        n_matches=n_ok,
        policy="sum",
    )


def pick_scalar_first(entries: List[Dict], names: List[str],
                      module_pattern: Optional[str] = None) -> ScalarPick:
    """Pick the first scalar value matching the given names (+ optional module regex)."""
    entry = find_entry_by_name(entries, names, module_pattern)
    if not entry or 'value' not in entry:
        return ScalarPick(value=None, module_pattern=module_pattern, n_matches=0, policy="first")
    try:
        v = float(entry['value'])
    except (TypeError, ValueError):
        return ScalarPick(value=None, module_pattern=module_pattern, n_matches=0, policy="first")
    return ScalarPick(
        value=v,
        name=str(entry.get('name')),
        module=str(entry.get('module', '')),
        module_pattern=module_pattern,
        n_matches=1,
        policy="first",
    )


def pick_scalar_layered_sum(entries: List[Dict], names: List[str],
                            module_patterns: List[Optional[str]]) -> ScalarPick:
    """
    Layered selection with SUM policy.

    Tries each module pattern in order and returns the first non-empty sum.
    """
    for mp in module_patterns:
        pick = sum_scalar_values(entries, names, mp)
        if pick.value is not None:
            return pick
    return ScalarPick(value=None, module_pattern=None, n_matches=0, policy="sum")



def extract_vector_samples(entries: List[Dict], names: List[str],
                           module_pattern: Optional[str] = None) -> List[float]:
    """
    Extract all samples from vector entries matching given names.
    
    Args:
        entries: List of vector entries
        names: List of acceptable vector names
        module_pattern: Optional regex pattern for module filtering
    
    Returns:
        List of sample values
    """
    name_set = set(names)
    module_re = re.compile(module_pattern) if module_pattern else None
    samples: List[float] = []
    
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        
        entry_name = entry.get('name')
        if entry_name not in name_set:
            continue
        
        if module_re:
            module = entry.get('module', '')
            if not module_re.search(module):
                continue
        
        # Extract values
        values = entry.get('value', [])
        if isinstance(values, list):
            for v in values:
                try:
                    samples.append(float(v))
                except (TypeError, ValueError):
                    continue
        elif values is not None:
            try:
                samples.append(float(values))
            except (TypeError, ValueError):
                pass
    
    return samples


def extract_histogram_stats(entries: List[Dict], names: List[str],
                            module_pattern: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Extract statistics from histogram entry.
    
    Args:
        entries: List of histogram entries
        names: List of acceptable histogram names
        module_pattern: Optional regex pattern for module filtering
    
    Returns:
        Dict with count, mean, stddev, min, max or None
    """
    entry = find_entry_by_name(entries, names, module_pattern)
    if not entry:
        return None
    
    # Check for required stats
    if 'count' not in entry and 'mean' not in entry:
        return None
    
    return {
        'count': entry.get('count'),
        'mean': entry.get('mean'),
        'stddev': entry.get('stddev'),
        'min': entry.get('min'),
        'max': entry.get('max'),
    }


# =============================================================================
# PER-NODE RADIO METRIC EXTRACTION
# =============================================================================

@dataclass
class NodeRadioSamples:
    """
    Per-node radio metrics reconstructed from FLoRa JSON vector exports.

    Notes
    -----
    - tx_times/sf/tp come from loRaNodes[i].app[0] vectors ("SF Vector", "TP Vector")
    - rssi_dbm/snir_db come from networkServer vectors, mapped back to node i using
      the per-node "Received Sequence number" vectors when available.
    """
    node_id: int
    tx_times: List[float] = field(default_factory=list)
    sf: List[int] = field(default_factory=list)
    tp: List[int] = field(default_factory=list)

    seq: List[int] = field(default_factory=list)
    rssi_dbm: List[float] = field(default_factory=list)
    snir_db: List[float] = field(default_factory=list)

    # Optional debug artifacts
    raw: Dict[str, Any] = field(default_factory=dict)


def _safe_float_list(values: Any) -> List[float]:
    if values is None:
        return []
    if isinstance(values, list):
        out: List[float] = []
        for v in values:
            try:
                out.append(float(v))
            except (TypeError, ValueError):
                continue
        return out
    try:
        return [float(values)]
    except (TypeError, ValueError):
        return []


def _safe_int_list(values: Any) -> List[int]:
    if values is None:
        return []
    if isinstance(values, list):
        out: List[int] = []
        for v in values:
            try:
                out.append(int(v))
            except (TypeError, ValueError):
                continue
        return out
    try:
        return [int(values)]
    except (TypeError, ValueError):
        return []


def _offset_spread(offsets: List[float]) -> float:
    if not offsets:
        return float('inf')
    return max(offsets) - min(offsets)


def _rssi_per_packet(raw_values: List[float], n_packets: int, db_only: bool = False) -> List[float]:
    """
    FLoRa quirk: 'Vector of RSSI per node' is often exported as:
      [rssi_pkt0, rssi_pkt0 (duplicate), rssi_pkt1, rssi_pkt2, ...]
    FLoRa 1.3 ('Vector of RSSI <address>', db_only): [first arrival, pkt0, pkt1, ...].
    """
    if n_packets <= 0 or not raw_values:
        return []

    if db_only:
        return raw_values[1:1 + n_packets] if len(raw_values) == n_packets + 1 else raw_values[:n_packets]

    if len(raw_values) == n_packets:
        return raw_values[:n_packets]

    if len(raw_values) == n_packets + 1:
        # drop the duplicate at index 1
        out = [raw_values[0]]
        if n_packets > 1:
            out.extend(raw_values[2:2 + (n_packets - 1)])
        return out

    # Fallback: best-effort trim/pad
    if len(raw_values) > n_packets:
        return raw_values[:n_packets]
    return raw_values


def _snir_db_per_packet(raw_values: List[float], n_packets: int, db_only: bool = False) -> List[float]:
    """
    FLoRa quirk: 'Vector of SNIR per node' is often exported as:
      [snir_pkt0_dB, snir_pkt0_linear (duplicate), snir_pkt1_linear, ...]
    We output dB per packet.
    FLoRa 1.3 ('Vector of SNIR <address>', db_only) converts the SNIR to dB before storing it:
      [first arrival, pkt0, pkt1, ...], all in dB.
    """
    if n_packets <= 0 or not raw_values:
        return []

    if db_only:
        return raw_values[1:1 + n_packets] if len(raw_values) == n_packets + 1 else raw_values[:n_packets]

    # If it already looks like dB per packet
    if len(raw_values) == n_packets:
        # Heuristic: if values are mostly within a plausible dB range, keep them.
        # Otherwise treat as linear and convert.
        if all((v <= 100.0) for v in raw_values):
            return raw_values[:n_packets]
        out: List[float] = []
        for v in raw_values[:n_packets]:
            out.append(10.0 * math.log10(v) if v > 0 else float('nan'))
        return out

    if len(raw_values) == n_packets + 1:
        out = [raw_values[0]]  # already dB for pkt0
        if n_packets > 1:
            for v in raw_values[2:2 + (n_packets - 1)]:
                out.append(10.0 * math.log10(v) if v > 0 else float('nan'))
        return out

    if len(raw_values) == 1 and n_packets == 1:
        return [raw_values[0]]

    # Fallback: attempt to interpret as dB and trim
    return raw_values[:n_packets]


_NS_VECTORS = {'Received Sequence number': 'seq', 'Vector of SNIR per node': 'snir',
               'Vector of RSSI per node': 'rssi'}
# FLoRa 1.3.0 and later: one vector per device, named with its MAC address
_NS_VECTOR_PREFIXES = {'Received SeqNo ': 'seq', 'Vector of SNIR ': 'snir', 'Vector of RSSI ': 'rssi'}


def _ns_vector_kind(name: str) -> Tuple[Optional[str], Optional[str]]:
    """('seq' | 'snir' | 'rssi', device address or None) of a network-server per-device vector,
    (None, None) for any other vector."""
    if name in _NS_VECTORS:
        return _NS_VECTORS[name], None
    for prefix, kind in _NS_VECTOR_PREFIXES.items():
        if name.startswith(prefix) and len(name) > len(prefix):
            return kind, name[len(prefix):]
    return None, None


def ns_received_by_rssi(app_path: Optional[Path], predicted_rssi: Dict[int, float]) -> Dict[int, int]:
    """Packets the network server counted per device (loRaNodes index), for exports without the
    'numReceivedFromNode <i>' scalars (FLoRa 0.8 and AFLoRa). Their per-device server vectors carry
    no device identity, and devices that start together have the same transmit times, so the
    time alignment of extract_per_node_radio_samples cannot tell them apart. In the deterministic
    PHY scenarios (no fading, sigma = 0) the RSSI identifies the device instead: each
    'Received Sequence number' vector, paired with its RSSI vector (same time stamps), goes with
    its count to a different device, choosing the assignment whose predicted RSSIs are closest to
    the mean received RSSIs. A device the server never heard from is absent."""
    if app_path is None or not predicted_rssi:
        return {}
    seqs, rssi_by_times = [], {}
    for e in load_and_normalize(app_path):
        if not isinstance(e, dict):
            continue
        kind, _ = _ns_vector_kind(e.get('name') or '')
        if kind == 'seq':
            seqs.append(e)
        elif kind == 'rssi':
            t = tuple(_safe_float_list(e.get('time')))
            rssi_by_times[t[1:] if len(t) >= 2 else t] = e   # time[1:] matches the seq times
    groups = []   # (mean received RSSI, packets) per server vector
    for s in seqs:
        r = rssi_by_times.get(tuple(_safe_float_list(s.get('time'))))
        vals = _safe_float_list(r.get('value')) if r is not None else []
        if vals:
            groups.append((sum(vals) / len(vals), len(_safe_int_list(s.get('value')))))
    out: Dict[int, int] = {}
    nodes = list(predicted_rssi)
    if len(groups) <= len(nodes):
        # one vector per device, the assignment with the smallest total RSSI error; with equal
        # predicted RSSIs (identical devices) each device still gets one of the vectors
        best = min(itertools.permutations(nodes, len(groups)),
                   key=lambda perm: sum(abs(predicted_rssi[n] - g[0]) for n, g in zip(perm, groups)))
        for n, g in zip(best, groups):
            out[n] = out.get(n, 0) + g[1]
    else:
        for mean, count in groups:
            n = min(nodes, key=lambda i: abs(predicted_rssi[i] - mean))
            out[n] = out.get(n, 0) + count
    return out


def extract_per_node_radio_samples(entries: List[Dict], strict: bool = False) -> Dict[int, NodeRadioSamples]:
    """
    Reconstruct per-node RSSI/SNIR (and optionally Sequence Number) from a FLoRa
    *_app_vectors.json export.

    This is designed to fix a common issue where the networkServer vectors
    ('Vector of RSSI per node', 'Vector of SNIR per node') do not include the node
    index in the 'module' field. In many runs, the export also includes a per-node
    'Received Sequence number' vector whose timestamps align (with an almost-constant
    offset) with the per-node TX timestamps from 'SF Vector' / 'TP Vector'. We use
    this timestamp alignment to map networkServer vectors back to loRaNodes[i].

    Parameters
    ----------
    entries : list[dict]
        Normalized vector entries (i.e., the list under run['vectors']).
    strict : bool
        If True, require high-confidence mapping via "Received Sequence number".
        If False, fall back to best-effort heuristics when sequence vectors are absent.

    Returns
    -------
    dict[int, NodeRadioSamples]
        Mapping from node index (loRaNodes[i]) to reconstructed samples. Nodes are
        present only if TX vectors were found.
    """
    node_re = re.compile(r'loRaNodes\[(\d+)\]')

    # 1) TX vectors (explicit node indices)
    nodes: Dict[int, NodeRadioSamples] = {}
    for e in entries:
        if not isinstance(e, dict):
            continue
        name = e.get('name')
        module = e.get('module', '')
        m = node_re.search(module)
        if not m:
            continue
        node_id = int(m.group(1))
        if node_id not in nodes:
            nodes[node_id] = NodeRadioSamples(node_id=node_id)

        if name == 'SF Vector':
            nodes[node_id].tx_times = _safe_float_list(e.get('time'))
            nodes[node_id].sf = [int(v) for v in _safe_float_list(e.get('value'))]
            nodes[node_id].raw['sf_entry'] = e
        elif name == 'TP Vector':
            nodes[node_id].tp = [int(v) for v in _safe_float_list(e.get('value'))]
            nodes[node_id].raw['tp_entry'] = e
        elif name == 'SF node count':      # AFLoRa: SF of every frame, recorded by the MAC
            nodes[node_id].raw['sf_mac_entry'] = e
        elif name == 'TP tx frame':        # AFLoRa: TX power of every frame, recorded by the MAC
            nodes[node_id].raw['tp_mac_entry'] = e

    # AFLoRa original keeps no SF/TP vectors in the app: the MAC's give the TX times
    for ns in nodes.values():
        if not ns.tx_times and 'sf_mac_entry' in ns.raw:
            ns.tx_times = _safe_float_list(ns.raw['sf_mac_entry'].get('time'))
            ns.sf = [int(v) for v in _safe_float_list(ns.raw['sf_mac_entry'].get('value'))]
            if 'tp_mac_entry' in ns.raw:
                ns.tp = [int(v) for v in _safe_float_list(ns.raw['tp_mac_entry'].get('value'))]

    if not nodes:
        return {}

    # 2) networkServer vectors (node id is not encoded in module). FLoRa 1.3 puts the device's
    #    MAC address in the name instead ('Received SeqNo <addr>', ...); its SNIR is already in dB.
    seq_entries: List[Dict[str, Any]] = []
    snir_entries: List[Dict[str, Any]] = []
    rssi_entries: List[Dict[str, Any]] = []
    snir_by_addr: Dict[str, Dict[str, Any]] = {}
    rssi_by_addr: Dict[str, Dict[str, Any]] = {}

    for e in entries:
        if not isinstance(e, dict):
            continue
        kind, addr = _ns_vector_kind(e.get('name') or '')
        if kind == 'seq':
            seq_entries.append(e)
        elif kind == 'snir':
            snir_entries.append(e)
            if addr is not None:
                snir_by_addr[addr] = e
        elif kind == 'rssi':
            rssi_entries.append(e)
            if addr is not None:
                rssi_by_addr[addr] = e

    # Helper: index SNIR/RSSI entries by their seq-time tuples (time[1:] matches seq times)
    snir_by_seq_times: Dict[Tuple[float, ...], Dict[str, Any]] = {}
    for e in snir_entries:
        t = tuple(_safe_float_list(e.get('time')))
        if len(t) >= 2:
            snir_by_seq_times[tuple(t[1:])] = e
        else:
            snir_by_seq_times[t] = e

    rssi_by_seq_times: Dict[Tuple[float, ...], Dict[str, Any]] = {}
    for e in rssi_entries:
        t = tuple(_safe_float_list(e.get('time')))
        if len(t) >= 2:
            rssi_by_seq_times[tuple(t[1:])] = e
        else:
            rssi_by_seq_times[t] = e

    # 3) High-confidence mapping via "Received Sequence number"
    assigned_nodes: set[int] = set()
    assigned_seq_keys: Dict[int, Tuple[float, ...]] = {}

    # Greedy assignment (stable ordering by first timestamp)
    seq_entries_sorted = sorted(seq_entries, key=lambda x: (_safe_float_list(x.get('time')) or [float('inf')])[0])

    for seq_e in seq_entries_sorted:
        seq_times = _safe_float_list(seq_e.get('time'))
        seq_vals = _safe_int_list(seq_e.get('value'))
        if not seq_times:
            continue

        best_node: Optional[int] = None
        best_spread = float('inf')
        best_offsets: List[float] = []

        for node_id, ns in nodes.items():
            if node_id in assigned_nodes:
                continue
            if not ns.tx_times:
                continue
            if len(ns.tx_times) == len(seq_times):
                offsets = [seq_times[i] - ns.tx_times[i] for i in range(len(seq_times))]
            elif (len(seq_vals) == len(seq_times) and seq_vals
                  and 0 <= min(seq_vals) and max(seq_vals) < len(ns.tx_times)):
                # some packets lost: sequence number k is the device's k-th transmission
                offsets = [t - ns.tx_times[k] for t, k in zip(seq_times, seq_vals)]
            else:
                continue
            spread = _offset_spread(offsets)
            if spread < best_spread:
                best_spread = spread
                best_node = node_id
                best_offsets = offsets

        # Accept mapping if confident
        if best_node is not None and best_spread <= 1e-2:
            assigned_nodes.add(best_node)
            assigned_seq_keys[best_node] = tuple(seq_times)
            nodes[best_node].seq = seq_vals
            nodes[best_node].raw['seq_entry'] = seq_e
            nodes[best_node].raw['seq_offset_mean'] = sum(best_offsets) / max(len(best_offsets), 1)
            nodes[best_node].raw['seq_offset_spread'] = best_spread

    # 4) Attach RSSI/SNIR to the mapped nodes
    for node_id, ns in nodes.items():
        seq_key = assigned_seq_keys.get(node_id)
        if not seq_key:
            continue

        addr = _ns_vector_kind(ns.raw['seq_entry'].get('name') or '')[1]
        if addr is not None:
            snir_e = snir_by_addr.get(addr)
            rssi_e = rssi_by_addr.get(addr)
        else:
            snir_e = snir_by_seq_times.get(seq_key)
            rssi_e = rssi_by_seq_times.get(seq_key)

        if snir_e is not None:
            raw_snir = _safe_float_list(snir_e.get('value'))
            ns.snir_db = _snir_db_per_packet(raw_snir, n_packets=len(seq_key), db_only=addr is not None)
            ns.raw['snir_entry'] = snir_e
        if rssi_e is not None:
            raw_rssi = _safe_float_list(rssi_e.get('value'))
            ns.rssi_dbm = _rssi_per_packet(raw_rssi, n_packets=len(seq_key), db_only=addr is not None)
            ns.raw['rssi_entry'] = rssi_e

    # 5) Best-effort fallback when sequence vectors are absent
    if strict or seq_entries:
        return nodes

    # If there are single-sample SNIR/RSSI vectors, try to associate them to the node
    # whose TX time is closest (and earlier) to the reception timestamp.
    def _closest_node(rx_time: float) -> Optional[int]:
        best: Optional[int] = None
        best_dt = float('inf')
        for node_id, ns in nodes.items():
            for tx in ns.tx_times:
                dt = rx_time - tx
                if 0.0 <= dt < best_dt:
                    best_dt = dt
                    best = node_id
        return best

    for snir_e in snir_entries:
        t = _safe_float_list(snir_e.get('time'))
        v = _safe_float_list(snir_e.get('value'))
        if len(v) != 1 or not t:
            continue
        nid = _closest_node(t[0])
        if nid is None:
            continue
        # Only attach if empty to avoid overwriting higher-confidence data
        if not nodes[nid].snir_db:
            nodes[nid].snir_db = v
            nodes[nid].raw['snir_entry_fallback'] = snir_e

    for rssi_e in rssi_entries:
        t = _safe_float_list(rssi_e.get('time'))
        v = _safe_float_list(rssi_e.get('value'))
        if len(v) != 1 or not t:
            continue
        nid = _closest_node(t[0])
        if nid is None:
            continue
        if not nodes[nid].rssi_dbm:
            nodes[nid].rssi_dbm = v
            nodes[nid].raw['rssi_entry_fallback'] = rssi_e

    return nodes


def detect_scenario(input_path: Path) -> Optional[str]:
    """
    Best-effort scenario detection for a FLoRa JSON export folder.

    Priority:
      1) folder name (often includes 'scenario-collision' etc.)
      2) file names
    """
    try:
        name = input_path.name.lower()
        if 'collision' in name:
            return 'collision'
        if 'capture' in name:
            return 'capture'
        if 'adrttn' in name:
            return 'adrttn'
        if 'adropt' in name:
            return 'adropt'
        if 'base' in name:
            return 'base'
    except Exception:
        pass

    try:
        files = discover_files(input_path, recursive=True)
    except Exception:
        return None

    for p in files:
        n = p.name.lower()
        if 'collision' in n:
            return 'collision'
        if 'capture' in n:
            return 'capture'
        if 'adrttn' in n:
            return 'adrttn'
        if 'adropt' in n:
            return 'adropt'
        if 'base' in n:
            return 'base'

    return None
def normalize_model_name(raw: str) -> str:
    """Normalize model tokens from filenames so ns-3 and FLoRa group consistently.

    Examples:
      - LoRaLogNormalShadowing -> LogDistance (when sigma=0 in INI this is equivalent)
      - LoRaLogDistance       -> LogDistance
      - OkumuraHata*          -> OkumuraHata
    """
    if not raw:
        return "unknown"
    s = str(raw).strip()
    # FLoRa path-loss module names
    if "LogNormalShadowing" in s or "LogDistance" in s:
        return "LogDistance"
    if "Okumura" in s or "Hata" in s:
        return "OkumuraHata"
    return s


