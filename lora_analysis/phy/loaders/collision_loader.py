"""
Loader for Collision Scenario (2 EDs -> 1 GW, same SF/TP).

ED2 configuration is automatically extracted from simulation source files.

Expected CSV columns (layered naming):
  distance_m, sf, tp, mac_sent_total, mac_gw_ul_rx_ok_total,
  phy_gw_loss_interfered_total, phy_gw_loss_no_more_receivers_total,
  drv_mac_plr_percent, drv_mac_der

Or simplified:
  distance, sf, tp, sent, received, collisions_interfered, collisions_no_rx, plr, der
"""

from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd
import numpy as np

from .common import (
    discover_files, filter_summary_files, filter_rssi_snr_files,
    group_by_model, load_and_merge_rssi_snr, parse_filename,
    safe_int, safe_float
)
from ...config_extractor import get_or_create_config, SimulationConfig


def _dedupe_paths(paths: List[Path]) -> List[Path]:
    """Stable de-duplication for a list of Path objects."""
    out: List[Path] = []
    seen = set()
    for p in paths:
        rp = str(p.resolve())
        if rp in seen:
            continue
        seen.add(rp)
        out.append(p)
    return out


class CollisionLoader:
    """
    Loader for Collision scenario: 2 EDs with identical SF/TP transmitting simultaneously.
    
    This scenario measures collision rate and capture effect threshold.
    Key question: "When both transmit at the same time, who survives?"
    
    Parameters varied: d1, d2 (distances), with SF and TP fixed and identical
    
    ED2 configuration is automatically extracted from:
    - simulation_config.json (if exists)
    - FLoRa/OMNeT++ INI files
    - NS-3 log files
    - CSV metadata
    """
    
    # Support both layered (mac_*, phy_*, drv_*) and simple naming
    LAYERED_COLUMNS = ['distance_m', 'sf', 'tp', 'mac_sent_total', 'mac_gw_ul_rx_ok_total']
    SIMPLE_COLUMNS = ['distance', 'sf', 'tp', 'sent', 'received']
    
    def __init__(self, input_path: Path):
        self.input_path = Path(input_path)
        self.rssi_snr_data: Dict[tuple, Dict] = {}
        self._df: Optional[pd.DataFrame] = None
        self._models: List[str] = []
        self._sim_config: Optional[SimulationConfig] = None
        self._ed2_position: Optional[tuple] = None  # (x, y, z) of fixed ED2
    
    @property
    def sim_config(self) -> SimulationConfig:
        """Get or create simulation configuration."""
        if self._sim_config is None:
            self._sim_config = get_or_create_config(self.input_path)
        return self._sim_config
    
    def load(self, ed2_distance: Optional[float] = None, verbose: bool = True) -> pd.DataFrame:
        """
        Load all collision scenario data.
        
        Args:
            ed2_distance: Override ED2 distance. If None, read from simulation config.
            verbose: Print detailed loading information
        
        Returns:
            DataFrame with columns: d1, d2, sf, tp, sent, received,
                                   collisions_interfered, collisions_no_rx,
                                   plr, der, collision_rate, capture_rate, model
        """
        # Get ED2 distance from config or parameter
        if ed2_distance is None:
            ed2_distance = self.sim_config.ed2.distance
            if ed2_distance is None:
                print("[WARNING] ED2 distance not found in simulation config, using default 3000m")
                ed2_distance = 3000.0
            elif verbose:
                print(f"[config] ED2 distance from simulation config: {ed2_distance}m")
        
        self._ed2_position = (0, ed2_distance, 0)
        
        # Discover files
        all_files = discover_files(self.input_path, "*.csv")
        summary_files = filter_summary_files(all_files)
        rssi_snr_files = filter_rssi_snr_files(all_files)
        
        # Also look in summaries subfolder
        summaries_dir = self.input_path / "summaries"
        if summaries_dir.exists():
            summary_files.extend(discover_files(summaries_dir, "*.csv"))

        # De-duplicate (discover_files is recursive, so summaries/ may already be included)
        summary_files = _dedupe_paths(summary_files)

        # If we have per-configuration summaries (summary_<Model>_sf<SF>_tp<TP>_ed1_<D>m.csv)
        # prefer those and ignore aggregate summaries (e.g., collision_summary.csv) to avoid double counting.
        preferred = []
        for f in summary_files:
            meta = parse_filename(f)
            if meta and meta.get('type') in ('summary', 'legacy'):
                preferred.append(f)
        if preferred:
            summary_files = preferred
        
        if verbose:
            print(f"Found {len(summary_files)} summary files")
            print(f"Found {len(rssi_snr_files)} RSSI/SNR files")
        
        # Load RSSI/SNR data
        if rssi_snr_files:
            self.rssi_snr_data = load_and_merge_rssi_snr(rssi_snr_files, verbose=verbose)
            if verbose:
                print(f"Loaded RSSI/SNR data for {len(self.rssi_snr_data)} configurations")
        
        # Group by model and load
        grouped = group_by_model(summary_files)
        self._models = list(grouped.keys())
        
        if not grouped:
            print("[ERROR] No summary files found matching expected pattern")
            print("        Expected: summary_<Model>_sf<SF>_tp<TP>_ed<N>_<DIST>m.csv")
            print(f"        Search path: {self.input_path}")
            return pd.DataFrame()
        
        if verbose:
            print(f"Models found: {self._models}")
        
        frames = []
        load_errors = []
        for model, files in grouped.items():
            for f in files:
                try:
                    df = self._load_single_file(f, model, ed2_distance)
                    if df is not None and not df.empty:
                        frames.append(df)
                    elif verbose:
                        print(f"[skip] {f.name}: Empty after normalization")
                except Exception as e:
                    load_errors.append((f.name, str(e)))
                    if verbose:
                        print(f"[skip] {f.name}: {e}")
        
        if not frames:
            print("[ERROR] No data could be loaded from summary files")
            if load_errors:
                print("        Errors encountered:")
                for name, err in load_errors[:5]:
                    print(f"          {name}: {err}")
            return pd.DataFrame()
        
        self._df = pd.concat(frames, ignore_index=True)
        
        # Sort by distance for cleaner output
        if 'd1' in self._df.columns:
            self._df = self._df.sort_values('d1').reset_index(drop=True)
        
        # Compute collision-specific metrics
        self._compute_collision_metrics()
        
        if verbose:
            print(f"Loaded {len(self._df)} rows total")
            
            # Show data quality summary
            total_sent = self._df['sent'].sum()
            total_received = self._df['received'].sum()
            print(f"  Total packets sent: {total_sent}")
            print(f"  Total packets received: {total_received}")
            print(f"  Overall DER: {total_received/total_sent*100:.1f}%" if total_sent > 0 else "  No packets sent")
            
            if 'outcome' in self._df.columns:
                outcomes = self._df['outcome'].value_counts()
                print(f"  Outcomes: {dict(outcomes)}")
        
        return self._df
    
    def _load_single_file(self, path: Path, model: str, ed2_distance: float) -> Optional[pd.DataFrame]:
        """Load a single CSV file."""
        df = pd.read_csv(path)
        cols = set(df.columns)
        
        # Detect schema (layered ns-3 capture/collision CSVs)
        is_layered = (
            'mac_ed_ul_tx_req_total' in cols or
            'mac_sent_total' in cols or
            'phy_gw_rx_begin_total' in cols or
            'ns_ul_rx_ok_total' in cols or
            'drv_collision_loss_total' in cols
        )
        
        if is_layered:
            df = self._normalize_layered(df)
        else:
            df = self._normalize_simple(df)
        
        if df is None:
            return None
        
        # Add ED2 distance (fixed)
        df['d2'] = ed2_distance
        
        # Rename distance to d1 (ED1 distance, which varies)
        if 'distance' in df.columns and 'd1' not in df.columns:
            df['d1'] = df['distance']
            df = df.drop('distance', axis=1)
        
        # Add model
        df['model'] = model
        
        # Add source file
        df['__source__'] = path.name
        
        return df
    
    def _normalize_layered(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Normalize layered ns-3 column names to standard names."""
        cols = set(df.columns)
        result = pd.DataFrame()
        
        # Distance
        if 'distance_m' in cols:
            result['distance'] = df['distance_m'].apply(safe_int)
        elif 'distance' in cols:
            result['distance'] = df['distance'].apply(safe_int)
        else:
            return None
        
        # SF and TP
        if 'sf' not in cols or 'tp' not in cols:
            return None
        result['sf'] = df['sf'].apply(safe_int)
        result['tp'] = df['tp'].apply(safe_int)
        
        # Sent packets
        if 'mac_ed_ul_tx_req_total' in cols:
            result['sent'] = df['mac_ed_ul_tx_req_total'].apply(safe_int)
        elif 'mac_sent_total' in cols:
            result['sent'] = df['mac_sent_total'].apply(safe_int)
        else:
            return None
        
        # Received packets
        if 'ns_ul_rx_ok_total' in cols:
            result['received'] = df['ns_ul_rx_ok_total'].apply(safe_int)
        elif 'mac_gw_ul_rx_ok_total' in cols:
            result['received'] = df['mac_gw_ul_rx_ok_total'].apply(safe_int)
        else:
            return None
        
        # Collision counts
        if 'phy_gw_loss_interfered_total' in df.columns:
            result['collisions_interfered'] = df['phy_gw_loss_interfered_total'].apply(safe_int)
        elif 'drv_collision_loss_total' in df.columns:
            # Fall back to collision-only if phy_gw not available
            result['collisions_interfered'] = df['drv_collision_loss_total'].apply(safe_int)
        else:
            result['collisions_interfered'] = 0
        
        # Track capture losses separately (useful for analysis)
        if 'drv_capture_loss_total' in df.columns:
            result['capture_losses'] = df['drv_capture_loss_total'].apply(safe_int)
        else:
            result['capture_losses'] = 0
        
        # Track true collision losses (both lost)
        if 'drv_collision_loss_total' in df.columns:
            result['true_collision_losses'] = df['drv_collision_loss_total'].apply(safe_int)
        else:
            result['true_collision_losses'] = 0

        result['collisions_no_rx'] = df['phy_gw_loss_no_more_receivers_total'].apply(safe_int) if 'phy_gw_loss_no_more_receivers_total' in df.columns else 0
        
        # Preserve raw physical reception count for audit
        result['received_physical'] = result['received'].copy()

        # With NbTrans>1, received (physical) can exceed sent (unique logical).
        # Cap for DER/PLR computation; keep raw value in received_physical.
        nbtrans_rows = result['received'] > result['sent']
        if nbtrans_rows.any():
            import warnings
            warnings.warn(
                f"received > sent in {nbtrans_rows.sum()}/{len(result)} rows "
                f"(NbTrans duplicates). Capping received=sent for DER/PLR."
            )
            result.loc[nbtrans_rows, 'received'] = result.loc[nbtrans_rows, 'sent']

        # Rates — always recompute from capped sent/received counters.
        # Do NOT use drv_mac_der or drv_mac_plr_percent: those are MAC-level
        # ratios where GW counts NbTrans duplicates, giving DER > 1.0.
        sent_safe = result['sent'].replace(0, 1)
        result['plr'] = ((result['sent'] - result['received']) / sent_safe * 100).clip(lower=0, upper=100).fillna(0)
        result['der'] = (result['received'] / sent_safe).clip(lower=0, upper=1).fillna(0)
        
        return result
    
    def _normalize_simple(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Normalize simple column names."""
        required = ['distance', 'sf', 'tp', 'sent', 'received']
        missing = [c for c in required if c not in df.columns]
        if missing:
            return None
        
        result = pd.DataFrame()
        result['distance'] = df['distance'].apply(safe_int)
        result['sf'] = df['sf'].apply(safe_int)
        result['tp'] = df['tp'].apply(safe_int)
        result['sent'] = df['sent'].apply(safe_int)
        result['received'] = df['received'].apply(safe_int)
        
        # Collision columns (may or may not exist)
        result['collisions_interfered'] = df['collisions_interfered'].apply(safe_int) if 'collisions_interfered' in df.columns else 0
        result['collisions_no_rx'] = df['collisions_no_rx'].apply(safe_int) if 'collisions_no_rx' in df.columns else 0
        
        # Rates
        if 'plr' in df.columns:
            result['plr'] = df['plr'].apply(safe_float)
        else:
            result['plr'] = ((result['sent'] - result['received']) / result['sent'] * 100).fillna(0)
        
        if 'der' in df.columns:
            result['der'] = df['der'].apply(safe_float)
        else:
            result['der'] = (result['received'] / result['sent']).fillna(0)
        
        return result
    
    def _compute_collision_metrics(self):
        """Compute collision-specific derived metrics."""
        if self._df is None or self._df.empty:
            return
        
        df = self._df
        
        # Get capture threshold from config
        capture_threshold = self.sim_config.capture_threshold_db
        
        # Ensure capture_losses and true_collision_losses columns exist
        if 'capture_losses' not in df.columns:
            df['capture_losses'] = 0
        if 'true_collision_losses' not in df.columns:
            df['true_collision_losses'] = 0
        
        # Total collisions (all interference: true collisions + captures)
        df['total_collisions'] = df['collisions_interfered'] + df['collisions_no_rx']
        
        # Collision rate: % of sent packets that experienced interference
        df['collision_rate'] = (df['total_collisions'] / df['sent'] * 100).replace([np.inf, -np.inf], 0).fillna(0)
        
        # True collision rate: % of sent packets where BOTH were lost
        df['true_collision_rate'] = (df['true_collision_losses'] / df['sent'] * 100).replace([np.inf, -np.inf], 0).fillna(0)
        
        # capture_rate: share of interference events that were CAPTURES, i.e.
        # where one frame survived and the weaker one was dropped. It is measured
        # via the capture-LOSER count (drv_capture_loss_total): each capture
        # event produces exactly one such loser, so capture_losses /
        # total_collisions is the fraction of interference events that resolved
        # as a capture (the rest being mutual collisions). It is NOT the count of
        # surviving frames. Undefined (NaN) when there was no interference.
        df['capture_rate'] = np.where(
            df['total_collisions'] > 0,
            (df['capture_losses'] / df['total_collisions'] * 100),
            np.nan  # No interference = capture_rate undefined
        )
        
        # Distance ratio (key metric for collision analysis)
        df['distance_ratio'] = df['d2'] / df['d1']
        
        # Delta RSSI prediction (theoretical)
        # Use path loss parameters from config
        params = self.sim_config.path_loss
        exponent = params.exponent
        # ΔRSSI = 10*n * log10(d2/d1) for same TP
        df['delta_rssi_predicted'] = 10 * exponent * np.log10(df['distance_ratio'])
        
        # Also store as delta_rssi for backward compatibility
        df['delta_rssi'] = df['delta_rssi_predicted']
        
        # Outcome classification based on actual loss categories
        def classify_outcome(row):
            # If capture losses > 0 but true collision = 0, it's a capture scenario
            if row.get('true_collision_losses', 0) > 0 and row.get('capture_losses', 0) == 0:
                return 'BOTH_LOST'  # True collision - both lost
            elif row.get('capture_losses', 0) > 0:
                # Capture scenario - determine who won
                if row['distance_ratio'] > 1:
                    return 'ED1_WIN'  # ED1 closer, ED1 likely won
                else:
                    return 'ED2_WIN'  # ED2 closer, ED2 likely won
            elif row['received'] == row['sent']:
                return 'BOTH_OK'  # No interference
            elif row['received'] == 0:
                return 'BOTH_LOST'
            else:
                return 'PARTIAL'  # Mixed results
        
        df['outcome'] = df.apply(classify_outcome, axis=1)
    
    @property
    def models(self) -> List[str]:
        return self._models
    
    @property
    def dataframe(self) -> Optional[pd.DataFrame]:
        return self._df
    
    @property
    def ed2_position(self) -> Optional[tuple]:
        return self._ed2_position
    
    def get_ed2_config(self) -> Dict:
        """Get ED2 configuration from simulation config."""
        return {
            'distance': self.sim_config.ed2.distance,
            'sf': self.sim_config.ed2.sf,
            'tp': self.sim_config.ed2.tp,
        }
    
    def get_collision_zone(self, threshold_db: Optional[float] = None) -> Dict:
        """
        Get the collision zone boundaries.
        
        Args:
            threshold_db: Override capture threshold. If None, read from config.
        
        Returns dict with:
            - d1_min: minimum d1 where ED1 wins (capture)
            - d1_max: maximum d1 where ED1 wins
            - collision_range: (d1_min_collision, d1_max_collision) where both lose
        """
        if self._df is None or 'd2' not in self._df.columns:
            return {}
        
        d2 = self._df['d2'].iloc[0]  # Fixed ED2 distance
        
        # Get threshold from config if not provided
        if threshold_db is None:
            threshold_db = self.sim_config.capture_threshold_db
        
        # Get path loss exponent from config
        exponent = self.sim_config.path_loss.exponent
        
        # For capture to occur: |ΔRSSI| >= threshold
        # ΔRSSI = 10*n * log10(d2/d1)
        # ED1 wins when ΔRSSI >= threshold: d2/d1 >= 10^(threshold/(10*n))
        # ED2 wins when ΔRSSI <= -threshold: d2/d1 <= 10^(-threshold/(10*n))
        
        ratio_ed1_wins = 10 ** (threshold_db / (10 * exponent))
        ratio_ed2_wins = 10 ** (-threshold_db / (10 * exponent))
        
        d1_ed1_wins_max = d2 / ratio_ed1_wins  # ED1 must be closer than this
        d1_ed2_wins_min = d2 / ratio_ed2_wins  # ED1 must be farther than this
        
        return {
            'model': self.sim_config.path_loss.model,
            'ed2_distance': d2,
            'threshold_db': threshold_db,
            'path_loss_exponent': exponent,
            'ed1_wins_when_d1_less_than': d1_ed1_wins_max,
            'ed2_wins_when_d1_greater_than': d1_ed2_wins_min,
            'collision_zone': (d1_ed1_wins_max, d1_ed2_wins_min),
            'ratio_for_ed1_capture': ratio_ed1_wins,
            'ratio_for_ed2_capture': ratio_ed2_wins,
        }
    
    def summary(self) -> Dict:
        """Get summary statistics."""
        if self._df is None or self._df.empty:
            return {}
        
        df = self._df
        
        summary = {
            'total_rows': len(df),
            'models': self._models,
            'ed2_distance': df['d2'].iloc[0] if 'd2' in df.columns else None,
            'd1_range': (df['d1'].min(), df['d1'].max()) if 'd1' in df.columns else None,
            'sf_values': sorted(df['sf'].unique().tolist()),
            'tp_values': sorted(df['tp'].unique().tolist()),
            'total_sent': df['sent'].sum(),
            'total_received': df['received'].sum(),
            'total_interference': df['total_collisions'].sum() if 'total_collisions' in df.columns else 0,
            'total_capture_losses': df['capture_losses'].sum() if 'capture_losses' in df.columns else 0,
            'total_true_collisions': df['true_collision_losses'].sum() if 'true_collision_losses' in df.columns else 0,
            'avg_collision_rate': df['collision_rate'].mean() if 'collision_rate' in df.columns else 0,
            'avg_capture_rate': df['capture_rate'].mean() if 'capture_rate' in df.columns else 0,
            'outcomes': df['outcome'].value_counts().to_dict() if 'outcome' in df.columns else {},
        }
        
        # Add ED2 config from simulation config
        summary['ed2_config'] = self.get_ed2_config()
        summary['capture_threshold_db'] = self.sim_config.capture_threshold_db
        summary['path_loss_model'] = self.sim_config.path_loss.model
        
        return summary
