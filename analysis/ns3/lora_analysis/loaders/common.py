"""
Common utilities for all loaders.
"""

import re
from pathlib import Path
from typing import List, Optional, Dict, Any
import pandas as pd
import numpy as np


# =============================================================================
# FILENAME PATTERNS
# =============================================================================

# Pattern for summary files (supports optional prefixes before "summary_"):
#   summary_<Model>_sf<SF>_tp<TP>_ed<N>_<DIST>m.csv
#   <anything>_summary_<Model>_sf<SF>_tp<TP>_ed<N>_<DIST>m.csv
SUMMARY_PATTERN = re.compile(
    r"""(?ix)
        (?:.*_)?summary_(?P<model>.+?)_sf(?P<sf>\d+)_tp(?P<tp>\d+)
        (?:_ed(?P<ed>\d+))?_(?P<dist>\d+)m\.csv$
    """
)

# Aggregate summary files without encoded metadata
AGG_SUMMARY_PATTERN = re.compile(r"(?ix)^(?P<tag>collision|capture)_summary\.csv$")

# Pattern for RSSI/SNR files
RSSI_SNR_PATTERN = re.compile(
    r"""(?ix)
        (?:.*_)?(?P<prefix>sim|capture|collision)_
        (?P<model>.+?)_sf(?P<sf>\d+)_tp(?P<tp>\d+)
        (?:_ed(?P<ed>\d+))?_(?P<dist>\d+)m_rssi_snr\.csv$
    """
)

# Legacy pattern: sim_model_<Model>_sf<SF>_tp<TP>_dist<D>.csv
LEGACY_PATTERN = re.compile(
    r"""(?ix)
        sim_model_(?P<model>.+?)_sf(?P<sf>\d+)_tp(?P<tp>\d+)_dist(?P<dist>\d+)\.csv$
    """
)


# =============================================================================
# FILE DISCOVERY
# =============================================================================

def discover_files(input_path: Path, pattern: str = "*.csv") -> List[Path]:
    """
    Discover all CSV files in input path.
    
    Args:
        input_path: Directory to search
        pattern: Glob pattern (default: *.csv)
        
    Returns:
        List of unique file paths
    """
    files = []
    
    if input_path.is_file():
        if input_path.suffix.lower() == '.csv':
            return [input_path]
        return []
    
    if input_path.is_dir():
        files = list(input_path.rglob(pattern))
    
    # Deduplicate
    seen = set()
    unique = []
    for f in files:
        resolved = f.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(f)
    
    return sorted(unique)


def parse_filename(path: Path) -> Optional[Dict[str, Any]]:
    """
    Parse metadata from filename.
    
    Returns dict with: model, sf, tp, dist, ed (optional)
    Returns None if filename doesn't match expected patterns.
    """
    name = path.name

    # Aggregate summary (no embedded sf/tp/dist)
    m = AGG_SUMMARY_PATTERN.search(name)
    if m:
        return {
            'model': 'unknown',
            'sf': None,
            'tp': None,
            'dist': None,
            'ed': None,
            'type': 'aggregate',
            'tag': m.group('tag').lower(),
        }
    
    # Try summary pattern first
    m = SUMMARY_PATTERN.search(name)
    if m:
        return {
            'model': m.group('model').strip(),
            'sf': int(m.group('sf')),
            'tp': int(m.group('tp')),
            'dist': int(m.group('dist')),
            'ed': int(m.group('ed')) if m.group('ed') else None,
            'type': 'summary',
        }

    # Try RSSI/SNR pattern
    m = RSSI_SNR_PATTERN.search(name)
    if m:
        return {
            'model': m.group('model').strip(),
            'sf': int(m.group('sf')),
            'tp': int(m.group('tp')),
            'dist': int(m.group('dist')),
            'ed': int(m.group('ed')) if m.group('ed') else None,
            'type': 'rssi_snr',
            'prefix': m.group('prefix'),
        }
    
    # Try legacy pattern
    m = LEGACY_PATTERN.search(name)
    if m:
        return {
            'model': m.group('model').strip(),
            'sf': int(m.group('sf')),
            'tp': int(m.group('tp')),
            'dist': int(m.group('dist')),
            'ed': None,
            'type': 'legacy',
        }
    
    return None


# =============================================================================
# DATA CONVERSION HELPERS
# =============================================================================

def safe_int(x) -> Optional[int]:
    """Safely convert to int."""
    try:
        return int(x)
    except (ValueError, TypeError):
        try:
            return int(float(x))
        except (ValueError, TypeError):
            return None


def safe_float(x) -> Optional[float]:
    """Safely convert to float."""
    try:
        return float(x)
    except (ValueError, TypeError):
        return None


# =============================================================================
# COMMON CSV OPERATIONS
# =============================================================================

def filter_summary_files(files: List[Path]) -> List[Path]:
    """Filter to only summary CSV files (exclude rssi_snr, etc.)."""
    result = []
    for f in files:
        name = f.name
        # Skip RSSI/SNR files
        if '_rssi_snr.csv' in name:
            continue
        if f.parent.name == 'rssi_snr':
            continue
        # Skip aggregate files that are not scenario summaries
        if name in ('summary.csv', 'combined_summary.csv'):
            continue
        # Accept anything that looks like a per-config summary.
        # We keep this permissive and let parse_filename/schema detection decide later.
        if (name.endswith('.csv') and 'summary' in name) or name.startswith('sim_model_'):
            result.append(f)
    return result


def filter_rssi_snr_files(files: List[Path]) -> List[Path]:
    """Filter to only RSSI/SNR CSV files."""
    result = []
    for f in files:
        name = f.name
        if '_rssi_snr.csv' in name or name.startswith('rssi_snr_'):
            result.append(f)
    return result


def group_by_model(files: List[Path]) -> Dict[str, List[Path]]:
    """Group files by propagation model.

    Parity + robustness rule:
    - Only group files whose filename metadata can be parsed.
    - Do NOT create a synthetic 'unknown' model bucket, because it pollutes the
      analysis output when stray/aggregate files are present.
    """
    groups: Dict[str, List[Path]] = {}
    for f in files:
        info = parse_filename(f)
        if not info or not info.get('model'):
            # Skip unparseable files (avoid 'unknown' model folders)
            continue
        model = info['model']
        groups.setdefault(model, []).append(f)
    return groups


def load_and_merge_rssi_snr(files: List[Path], verbose: bool = True) -> Dict[tuple, Dict[str, float]]:
    """
    Load RSSI/SNR files and compute per-config averages.
    
    Returns dict keyed by (model, sf, tp, dist):
        {'avg_rssi': float, 'avg_snr': float, 'count': int}
    """
    accumulator: Dict[tuple, Dict] = {}
    empty_files = []
    loaded_files = 0
    
    for f in files:
        info = parse_filename(f)
        if not info:
            if verbose:
                print(f"[warn] Could not parse filename: {f.name}")
            continue

        # Guard: RSSI/SNR aggregation needs model/sf/tp/dist present
        if info.get('sf') is None or info.get('tp') is None or info.get('dist') is None:
            if verbose:
                print(f"[warn] Missing sf/tp/dist in filename: {f.name}")
            continue
        
        try:
            df = pd.read_csv(f)
            
            # Check for empty files (header only)
            if df.empty or len(df) == 0:
                empty_files.append(f.name)
                continue
            
            n = len(df)
            avg_rssi = df['rssi_dbm'].mean() if 'rssi_dbm' in df.columns else np.nan
            avg_snr = df['snr_db'].mean() if 'snr_db' in df.columns else np.nan
            
            key = (info['model'], info['sf'], info['tp'], info['dist'])
            
            if key not in accumulator:
                accumulator[key] = {'sum_rssi': 0.0, 'sum_snr': 0.0, 'count': 0}
            
            if not np.isnan(avg_rssi):
                accumulator[key]['sum_rssi'] += avg_rssi * n
            if not np.isnan(avg_snr):
                accumulator[key]['sum_snr'] += avg_snr * n
            accumulator[key]['count'] += n
            loaded_files += 1
            
        except Exception as e:
            print(f"[warn] Failed to load {f.name}: {e}")
    
    # Report empty files (important for debugging simulation issues)

    if empty_files and verbose:
        print(f"[WARN] {len(empty_files)} RSSI/SNR files have NO DATA ROWS (header only).")
        if loaded_files == 0:
            print(f"       No RSSI/SNR samples were collected for any configuration.")
            print(f"       This often means PHY trace callbacks aren't connected in the simulation (e.g., StartReceive not hooked).")
        else:
            print(f"       RSSI/SNR samples were collected for {loaded_files} files, but not for these configurations.")
            print(f"       Most commonly this means no packets were successfully demodulated/decoded at the gateway for those configs (e.g., under sensitivity).")
        for name in empty_files[:5]:
            print(f"         - {name}")
        if len(empty_files) > 5:
            print(f"         ... and {len(empty_files) - 5} more")
        # Compute averages
        result = {}
        for key, acc in accumulator.items():
            c = acc['count']
            if c > 0:
                result[key] = {
                    'avg_rssi': acc['sum_rssi'] / c,
                    'avg_snr': acc['sum_snr'] / c,
                    'count': c,
                }
        
    return result


def detect_scenario(input_path: Path) -> Optional[str]:
    """
    Auto-detect scenario type from directory contents and filenames.
    
    Returns: 'base', 'collision', 'capture', or None if can't determine
    """
    all_files = discover_files(input_path, "*.csv")
    
    # Check for scenario indicators in filenames
    collision_indicators = ['collision', 'collisions_effect', '2ed_collision']
    capture_indicators = ['capture', 'capture_effect', '2ed_capture']
    
    path_str = str(input_path).lower()
    
    # Check path name
    for indicator in collision_indicators:
        if indicator in path_str:
            return 'collision'
    for indicator in capture_indicators:
        if indicator in path_str:
            return 'capture'
    
    # Check file names
    for f in all_files:
        name_lower = f.name.lower()
        for indicator in collision_indicators:
            if indicator in name_lower:
                return 'collision'
        for indicator in capture_indicators:
            if indicator in name_lower:
                return 'capture'
    
    # Check for aggregate summary files
    for f in all_files:
        if f.name == 'collision_summary.csv':
            return 'collision'
        if f.name == 'capture_summary.csv':
            return 'capture'
        if f.name == 'adropt_summary.csv':
            return 'adropt'
        if f.name == 'ttn_sweep.csv':
            return 'adrttn'

    # Check for adrttn indicators (before adropt, since 'adropt' is not a substring of 'adrttn')
    adrttn_indicators = ['adrttn', 'adr_ttn', 'adr-ttn', 'run_ttn']
    for indicator in adrttn_indicators:
        if indicator in path_str:
            return 'adrttn'
    for f in all_files:
        if any(ind in f.name.lower() for ind in adrttn_indicators):
            return 'adrttn'

    # Check for adropt indicators
    adropt_indicators = ['adropt', 'adr_opt', 'adr-opt']
    for indicator in adropt_indicators:
        if indicator in path_str:
            return 'adropt'
    for f in all_files:
        if any(ind in f.name.lower() for ind in adropt_indicators):
            return 'adropt'
    
    # Default to base if we have summary files
    summary_files = filter_summary_files(all_files)
    if summary_files:
        return 'base'
    
    return None
