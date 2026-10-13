"""
Loader for Capture Effect Scenario (2 EDs -> 1 GW, different SF/TP).

This scenario explores intentional power/SF differences to control capture.

Expected CSV columns (layered naming):
  distance_m, sf, tp, mac_sent_total, mac_gw_ul_rx_ok_total,
  drv_capture_loss_total, drv_collision_loss_total,
  phy_gw_loss_interfered_total, ...
"""

from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pandas as pd
import numpy as np

from .common import (
    discover_files, filter_summary_files, filter_rssi_snr_files,
    group_by_model, load_and_merge_rssi_snr, parse_filename,
    safe_int, safe_float
)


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


CAPTURE_THRESHOLD_DB: float = 6.0


def _parse_per_node_rx(nwkaddr_str):
    """Parse 'ns_ul_rx_ok_by_nwkaddr' → dict of {addr: count}.

    Format example: ``"1864:9;1865:9"``  →  ``{'1864': 9, '1865': 9}``
    """
    result = {}
    if pd.isna(nwkaddr_str) or not str(nwkaddr_str).strip():
        return result
    for part in str(nwkaddr_str).split(';'):
        part = part.strip()
        if ':' in part:
            addr, count = part.split(':', 1)
            result[addr.strip()] = int(count.strip())
    return result


def _classify_outcome(same_sf, delta_rssi, sent1, sent2, recv1, recv2,
                      threshold_db=CAPTURE_THRESHOLD_DB):
    """Outcome labels — identical to FLoRa capture_loader._classify_outcome().

    Unified labels: ED1_WIN / ED2_WIN regardless of same-SF or diff-SF.
    """
    ok1 = (sent1 > 0 and recv1 >= 0.9 * sent1)
    ok2 = (sent2 > 0 and recv2 >= 0.9 * sent2)

    if same_sf:
        if recv1 == 0 and recv2 == 0:
            return "COLLISION" if abs(delta_rssi) < threshold_db else "BOTH_LOST"
        if ok1 and not ok2:
            return "ED1_WIN"
        if ok2 and not ok1:
            return "ED2_WIN"
        if ok1 and ok2:
            return "BOTH_OK"
        if recv1 > 0 and recv2 == 0:
            return "ED1_WIN" if abs(delta_rssi) >= threshold_db else "PARTIAL"
        if recv2 > 0 and recv1 == 0:
            return "ED2_WIN" if abs(delta_rssi) >= threshold_db else "PARTIAL"
        return "PARTIAL"

    # Different SF (quasi-orthogonal)
    if ok1 and ok2:
        return "BOTH_OK"
    if ok1 and recv2 == 0:
        return "ED1_WIN"
    if ok2 and recv1 == 0:
        return "ED2_WIN"
    if recv1 == 0 and recv2 == 0:
        return "BOTH_LOST"
    return "PARTIAL"


class CaptureLoader:
    """
    Loader for Capture Effect scenario: 2 EDs with potentially different SF/TP.
    
    This scenario measures how power and SF differences affect capture.
    Key question: "How can I configure EDs so one dominates, or both coexist?"
    
    Parameters varied: d1, d2, SF1, SF2, TP1, TP2
    """
    
    def __init__(self, input_path: Path):
        self.input_path = Path(input_path)
        self.rssi_snr_data: Dict[tuple, Dict] = {}
        self._df: Optional[pd.DataFrame] = None
        self._models: List[str] = []
        self._ed_configs: Dict[int, Dict] = {}  # ED1, ED2 configurations
    
    def load(self, ed2_config: Optional[Dict] = None) -> pd.DataFrame:
        """
        Load all capture effect scenario data.
        
        Args:
            ed2_config: Optional dict with ED2 fixed config:
                        {'distance': 3000, 'sf': 12, 'tp': 14}
        
        Returns:
            DataFrame with columns for both EDs and capture analysis metrics
        """
        if ed2_config is None:
            ed2_config = {'distance': 3000, 'sf': 12, 'tp': 14}
        self._ed_configs[2] = ed2_config
        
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

        # Prefer per-configuration summaries (summary_<Model>_sf<SF>_tp<TP>_ed1_<D>m.csv)
        # when present, to avoid double counting with aggregate summaries.
        preferred = []
        for f in summary_files:
            meta = parse_filename(f)
            if meta and meta.get('type') in ('summary', 'legacy'):
                preferred.append(f)
        if preferred:
            summary_files = preferred
        
        print(f"Found {len(summary_files)} summary files")
        print(f"Found {len(rssi_snr_files)} RSSI/SNR files")
        
        # Load RSSI/SNR data
        if rssi_snr_files:
            self.rssi_snr_data = load_and_merge_rssi_snr(rssi_snr_files)
            print(f"Loaded RSSI/SNR data for {len(self.rssi_snr_data)} configurations")
        
        # Group by model and load
        grouped = group_by_model(summary_files)
        self._models = list(grouped.keys())
        
        if not grouped:
            print("[warn] No summary files found matching expected pattern")
            return pd.DataFrame()
        
        frames = []
        for model, files in grouped.items():
            for f in files:
                try:
                    df = self._load_single_file(f, model, ed2_config)
                    if df is not None and not df.empty:
                        frames.append(df)
                except Exception as e:
                    print(f"[skip] {f.name}: {e}")
        
        if not frames:
            return pd.DataFrame()
        
        self._df = pd.concat(frames, ignore_index=True)

        # Validate: received should never exceed sent
        if 'received' in self._df.columns and 'sent' in self._df.columns:
            bad = self._df['received'] > self._df['sent']
            if bad.any():
                n_bad = bad.sum()
                print(f"[WARN] {n_bad} rows have received > sent (data anomaly)")
                for idx in self._df[bad].index:
                    r = self._df.loc[idx]
                    print(f"  row {idx}: d1={r.get('d1','?')}, sf={r.get('sf','?')}, tp={r.get('tp','?')}, sent={r['sent']}, received={r['received']}")

        # Compute capture-specific metrics
        self._compute_capture_metrics(ed2_config)

        print(f"Loaded {len(self._df)} rows total")

        return self._df
    
    def _load_single_file(self, path: Path, model: str, ed2_config: Dict) -> Optional[pd.DataFrame]:
        """Load a single CSV file."""
        df = pd.read_csv(path)
        cols = set(df.columns)
        
        # Detect schema type (layered ns-3 capture/collision CSVs)
        is_layered = (
            'mac_ed_ul_tx_req_total' in cols or
            'mac_sent_total' in cols or
            'phy_gw_rx_begin_total' in cols or
            'ns_ul_rx_ok_total' in cols or
            'drv_capture_loss_total' in cols or
            'drv_collision_loss_total' in cols
        )
        has_capture_cols = 'drv_capture_loss_total' in cols or 'drv_collision_loss_total' in cols
        
        if is_layered:
            result = self._normalize_layered(df, has_capture_cols)
        else:
            result = self._normalize_simple(df)
        
        if result is None:
            return None
        
        # ED1 config comes from the file (varying)
        result['d1'] = result['distance']
        result['sf1'] = result['sf']
        result['tp1'] = result['tp']
        
        # ED2 config is fixed
        result['d2'] = ed2_config['distance']
        result['sf2'] = ed2_config['sf']
        result['tp2'] = ed2_config['tp']
        
        # Add model
        result['model'] = model
        result['__source__'] = path.name
        
        return result
    
    def _normalize_layered(self, df: pd.DataFrame, has_capture: bool) -> Optional[pd.DataFrame]:
        """Normalize layered column names."""
        result = pd.DataFrame()
        
        # Distance
        if 'distance_m' in df.columns:
            result['distance'] = df['distance_m'].apply(safe_int)
        elif 'distance' in df.columns:
            result['distance'] = df['distance'].apply(safe_int)
        else:
            return None
        
        result['sf'] = df['sf'].apply(safe_int)
        result['tp'] = df['tp'].apply(safe_int)
        
        # Packets
        if 'mac_ed_ul_tx_req_total' in df.columns:
            result['sent'] = df['mac_ed_ul_tx_req_total'].apply(safe_int)
        elif 'mac_sent_total' in df.columns:
            result['sent'] = df['mac_sent_total'].apply(safe_int)
        else:
            result['sent'] = 0

        # "Reached NS" is represented by ns_ul_rx_ok_total when present; otherwise fall back.
        if 'ns_ul_rx_ok_total' in df.columns:
            result['received'] = df['ns_ul_rx_ok_total'].apply(safe_int)
        elif 'mac_gw_ul_rx_ok_total' in df.columns:
            result['received'] = df['mac_gw_ul_rx_ok_total'].apply(safe_int)
        elif 'mac_received_total' in df.columns:
            result['received'] = df['mac_received_total'].apply(safe_int)
        else:
            result['received'] = 0
        
        # Capture-specific columns
        # NOTE: `delivered` = packets that reached the NS (or GW MAC if the NS
        # counter is absent). This is NOT "capture wins" — it counts ALL
        # deliveries, including uncontended ones. It was previously named
        # `capture_wins`, which wrongly implied capture-contest wins.
        if has_capture:
            result['delivered'] = result['received']
            result['capture_losses'] = df['drv_capture_loss_total'].apply(safe_int) if 'drv_capture_loss_total' in df.columns else 0
            result['collision_losses'] = df['drv_collision_loss_total'].apply(safe_int) if 'drv_collision_loss_total' in df.columns else 0
        else:
            result['delivered'] = result['received']
            result['capture_losses'] = 0
            result['collision_losses'] = 0
        
        # Interference losses
        result['interfered'] = df['phy_gw_loss_interfered_total'].apply(safe_int) if 'phy_gw_loss_interfered_total' in df.columns else 0

        # Preserve raw received for audit (before capping)
        result['received_physical'] = result['received'].copy()

        # With NbTrans > 1 or FEC, received (physical) can exceed sent
        # (unique logical). Cap for DER/PLR; keep raw value in received_physical.
        nbtrans_rows = result['received'] > result['sent']
        if nbtrans_rows.any():
            import warnings
            warnings.warn(
                f"[capture] received > sent in {nbtrans_rows.sum()}/{len(result)} rows "
                f"(NbTrans/FEC duplicates). Capping received=sent for DER/PLR."
            )
            result.loc[nbtrans_rows, 'received'] = result.loc[nbtrans_rows, 'sent']

        # Rates — always recompute from consistent sent/received counters.
        # Do NOT use drv_mac_der or drv_mac_plr_percent: those are MAC-level
        # ratios where GW counts NbTrans duplicates, giving DER > 1.0.
        sent_safe = result['sent'].replace(0, 1)
        result['der'] = (result['received'] / sent_safe).clip(0, 1).fillna(0)
        result['plr'] = ((result['sent'] - result['received']) / sent_safe * 100).clip(0, 100).fillna(0)

        # Pass through per-node data for outcome classification
        if 'ns_ul_rx_ok_by_nwkaddr' in df.columns:
            result['ns_ul_rx_ok_by_nwkaddr'] = df['ns_ul_rx_ok_by_nwkaddr']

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
        
        # Capture columns (`delivered` = reached NS/GW; see _normalize_layered note)
        result['delivered'] = df['captured'].apply(safe_int) if 'captured' in df.columns else result['received']
        result['capture_losses'] = df['capture_effect_losses'].apply(safe_int) if 'capture_effect_losses' in df.columns else 0
        result['collision_losses'] = df['collisions'].apply(safe_int) if 'collisions' in df.columns else 0
        result['interfered'] = df['interfered'].apply(safe_int) if 'interfered' in df.columns else 0
        
        # Rates
        result['plr'] = df['plr'].apply(safe_float) if 'plr' in df.columns else 0
        result['der'] = df['der'].apply(safe_float) if 'der' in df.columns else 0
        
        return result
    
    def _compute_capture_metrics(self, ed2_config: Dict):
        """Compute capture-specific derived metrics."""
        if self._df is None or self._df.empty:
            return
        
        df = self._df
        
        # RSSI calculations using parameterized path loss from config
        from ...config import compute_path_loss

        def compute_rssi(tp, d):
            if d <= 0:
                return -np.inf
            return tp - compute_path_loss(d)
        
        df['rssi1'] = df.apply(lambda r: compute_rssi(r['tp1'], r['d1']), axis=1)
        df['rssi2'] = df.apply(lambda r: compute_rssi(r['tp2'], r['d2']), axis=1)
        
        # Delta RSSI (positive = ED1 stronger)
        df['delta_rssi'] = df['rssi1'] - df['rssi2']
        
        # SF comparison
        df['same_sf'] = df['sf1'] == df['sf2']
        df['sf_diff'] = df['sf1'] - df['sf2']
        
        # TP comparison
        df['tp_diff'] = df['tp1'] - df['tp2']
        
        # Distance ratio
        df['distance_ratio'] = df['d2'] / df['d1']
        
        # capture_rate: of the packets involved in this config's reception
        # accounting (delivered + the two interference-loss buckets), the share
        # that was actually delivered. When there is no interference at all it is
        # defined as 100%. This is a delivery-share proxy, NOT the fraction of
        # capture contests won (we lack per-contest data at the loader level).
        df['capture_rate'] = np.where(
            df['interfered'] > 0,
            (df['delivered'] / (df['delivered'] + df['capture_losses'] + df['collision_losses'])) * 100,
            100.0
        ).clip(0, 100)
        
        # --- Per-node received counts for outcome classification ---
        if 'ns_ul_rx_ok_by_nwkaddr' in df.columns:
            # Discover ED1/ED2 addresses (sorted → first=ED1, second=ED2)
            all_addrs = set()
            for v in df['ns_ul_rx_ok_by_nwkaddr'].dropna():
                for part in str(v).split(';'):
                    part = part.strip()
                    if ':' in part:
                        all_addrs.add(part.split(':')[0].strip())
            sorted_addrs = sorted(all_addrs)
            addr_ed1 = sorted_addrs[0] if len(sorted_addrs) >= 1 else None
            addr_ed2 = sorted_addrs[1] if len(sorted_addrs) >= 2 else None

            def _get_recv(nwkaddr_str, addr):
                parsed = _parse_per_node_rx(nwkaddr_str)
                return parsed.get(addr, 0) if addr else 0

            df['recv1'] = df['ns_ul_rx_ok_by_nwkaddr'].apply(
                lambda v: _get_recv(v, addr_ed1))
            df['recv2'] = df['ns_ul_rx_ok_by_nwkaddr'].apply(
                lambda v: _get_recv(v, addr_ed2))
        else:
            # Fallback when per-node data is unavailable
            df['recv1'] = df['received'] // 2
            df['recv2'] = df['received'] - df['recv1']

        # Estimate unique source packets per ED for outcome classification.
        # mac_sent_total (= 'sent') includes NbTrans retransmissions and FEC
        # coded frames, but ns_ul_rx_ok_by_nwkaddr is deduplicated at NS level.
        # Using sent//2 would give ~501 while actual unique sources ≈ 288,
        # making the 90% threshold unreachable.  Instead, use the maximum
        # observed per-node reception as a proxy for unique sent per ED (at
        # close range with 0% loss, recv == unique_sent).
        if 'recv1' in df.columns and 'recv2' in df.columns:
            max_recv = max(df['recv1'].max(), df['recv2'].max(), 1)
            expected_sent_per_ed = int(max_recv)
        else:
            expected_sent_per_ed = max(int(df['sent'].max()) // 2, 1)

        # Outcome classification (aligned with FLoRa capture_loader)
        df['outcome'] = df.apply(
            lambda r: _classify_outcome(
                same_sf=r['same_sf'],
                delta_rssi=r['delta_rssi'],
                sent1=expected_sent_per_ed,
                sent2=expected_sent_per_ed,
                recv1=r['recv1'],
                recv2=r['recv2'],
            ),
            axis=1,
        )
        
        # Dominance zone (who wins)
        df['dominant'] = np.where(
            df['delta_rssi'] > 0, 'ED1',
            np.where(df['delta_rssi'] < 0, 'ED2', 'TIE')
        )
    
    @property
    def models(self) -> List[str]:
        return self._models
    
    @property
    def dataframe(self) -> Optional[pd.DataFrame]:
        return self._df
    
    def get_capture_threshold(self) -> Dict:
        """
        Estimate capture threshold from data.
        
        Returns dict with:
            - estimated_threshold: ΔRSSI where capture starts working
            - confidence: how confident we are in the estimate
        """
        if self._df is None or self._df.empty:
            return {'estimated_threshold': 6.0, 'confidence': 'default'}
        
        df = self._df[self._df['same_sf']].copy()  # Only same-SF cases
        
        if df.empty:
            return {'estimated_threshold': 6.0, 'confidence': 'no_data'}
        
        # Find minimum |ΔRSSI| where a delivery occurred
        captured = df[df['delivered'] > 0]
        if captured.empty:
            return {'estimated_threshold': 6.0, 'confidence': 'no_captures'}
        
        min_delta = captured['delta_rssi'].abs().min()
        
        return {
            'estimated_threshold': min_delta,
            'confidence': 'measured',
            'samples': len(captured),
        }
    
    def get_dominance_zones(self, threshold_db: float = 6.0) -> Dict:
        """
        Get spatial zones where each ED dominates.
        
        Returns boundaries for ED1 dominance, ED2 dominance, and collision zone.
        """
        if self._df is None or 'd2' not in self._df.columns:
            return {}
        
        ed2_config = self._ed_configs.get(2, {})
        d2 = ed2_config.get('distance', 3000)
        tp2 = ed2_config.get('tp', 14)
        
        # For varying TP1, the boundary changes
        # ΔRSSI = (TP1 - TP2) + 10*n*log10(d2/d1)
        # ED1 wins when ΔRSSI >= threshold
        from ...config import get_path_loss_params
        _pl = get_path_loss_params()
        _10n = 10.0 * _pl['exponent']  # 10 * path_loss_exponent

        zones = {}
        for tp1 in sorted(self._df['tp1'].unique()):
            delta_tp = tp1 - tp2
            ratio_ed1_wins = 10 ** ((threshold_db - delta_tp) / _10n)
            ratio_ed2_wins = 10 ** ((-threshold_db - delta_tp) / _10n)
            
            zones[f'tp1={tp1}'] = {
                'ed1_wins_when_d1_less_than': d2 / ratio_ed1_wins,
                'ed2_wins_when_d1_greater_than': d2 / ratio_ed2_wins,
                'collision_zone': (d2 / ratio_ed1_wins, d2 / ratio_ed2_wins),
            }
        
        return {
            'ed2_config': ed2_config,
            'threshold_db': threshold_db,
            'zones_by_tp1': zones,
        }
    
    def summary(self) -> Dict:
        """Get summary statistics."""
        if self._df is None or self._df.empty:
            return {}
        
        df = self._df
        
        return {
            'total_rows': len(df),
            'models': self._models,
            'ed2_config': self._ed_configs.get(2, {}),
            'd1_range': (df['d1'].min(), df['d1'].max()),
            'sf1_values': sorted(df['sf1'].unique().tolist()),
            'tp1_values': sorted(df['tp1'].unique().tolist()),
            'total_sent': df['sent'].sum(),
            'total_received': df['received'].sum(),
            'avg_capture_rate': df['capture_rate'].mean(),
            'outcomes': df['outcome'].value_counts().to_dict() if 'outcome' in df.columns else {},
            'capture_threshold': self.get_capture_threshold(),
        }
