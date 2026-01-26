"""
flora_analysis/loaders/capture_loader.py

Loader for CAPTURE scenario: 2 End Devices with different SF/TP.
Handles loading and normalization for capture effect exploitation analysis.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import (
    CAPTURE_THRESHOLD_DB, PATH_LOSS_EXPONENT,
    DEFAULT_SENT_PACKETS, compute_rssi, compute_delta_rssi,
    SCALAR_RECEIVED_NAMES, SCALAR_SENT_NAMES,
    PACKETFORWARDER_MODULE_PATTERN, GW_MODULE_PATTERN, NS_MODULE_PATTERN,
    ED_MODULE_PATTERN, APP_MODULE_PATTERN,
)
from .common import (
    discover_files, group_by_run, load_and_normalize,
    find_scalar_value,
    pick_scalar_layered_sum, sum_scalar_values,
)


class CaptureLoader:
    """
    Loader for CAPTURE scenario (2 EDs, potentially different SF/TP).
    
    Analyzes capture effect exploitation with different configurations.
    
    Attributes:
        input_path: Directory containing JSON exports
        recursive: Search subdirectories
        sent_packets: Number of packets sent per ED
    """
    
    def __init__(self, input_path: Path,
                 recursive: bool = True,
                 sent_packets: int = DEFAULT_SENT_PACKETS):
        """
        Initialize CaptureLoader.
        
        Args:
            input_path: Directory containing FLoRa JSON exports
            recursive: Search subdirectories for JSON files
            sent_packets: Number of packets sent per ED
        """
        self.input_path = Path(input_path)
        self.recursive = recursive
        self.sent_packets = sent_packets

        # Keep parity with other loaders (e.g., CollisionLoader) so the core
        # pipeline can rely on a consistent interface.
        self._models: List[str] = []
        self._summary: Dict[str, Any] = {}
        self._df: Optional[pd.DataFrame] = None
    
    def load(self, ed2_config: Optional[Dict] = None,
             model_filter: Optional[str] = None,
             sf_filter: Optional[List[int]] = None,
             tp_filter: Optional[List[int]] = None,
             pathloss_kwargs: Optional[Dict[str, float]] = None) -> pd.DataFrame:
        """
        Load capture scenario data.
        
        Args:
            ed2_config: Dict with ED2 configuration:
                - distance: ED2 distance [m]
                - sf: ED2 spreading factor
                - tp: ED2 transmit power [dBm]
            model_filter: Optional path loss model filter
            sf_filter: Optional SF values filter (for ED1)
            tp_filter: Optional TP values filter (for ED1)
        
        Returns:
            DataFrame with columns:
            - d1, d2: Distances [m]
            - sf1, sf2: Spreading factors
            - tp1, tp2: Transmit powers [dBm]
            - sent, received: Packet counts
            - rssi1, rssi2: Predicted RSSI [dBm]
            - delta_rssi: RSSI difference [dB]
            - same_sf: Whether SFs match
            - dominant: Which ED dominates (ED1, ED2, TIE)
            - capture_rate: Capture success rate
            - outcome: Classification
        """
        # Default ED2 config
        if ed2_config is None:
            ed2_config = {
                'distance': 3000.0,
                'sf': 12,
                'tp': 14,
            }
        
        ed2_distance = ed2_config.get('distance', 3000.0)
        ed2_sf = ed2_config.get('sf', 12)
        ed2_tp = ed2_config.get('tp', 14)
        
        # Discover and group files
        json_files = discover_files(self.input_path, "*.json", self.recursive)
        if not json_files:
            print(f"Warning: No JSON files found in {self.input_path}")
            return pd.DataFrame()
        
        run_groups = group_by_run(json_files)
        
        # Process runs
        rows: List[Dict[str, Any]] = []
        
        for prefix, run_files in sorted(run_groups.items()):
            if not run_files.has_scalars:
                continue
            
            meta = run_files.meta
            if meta is None:
                continue
            
            # Apply filters (to ED1 parameters)
            if model_filter and model_filter.lower() not in meta.model.lower():
                continue
            if sf_filter and meta.sf not in sf_filter:
                continue
            if tp_filter and meta.tp not in tp_filter:
                continue
            
            # Load scalars
            scalars = load_and_normalize(run_files.scalars) if run_files.scalars else []

            # -----------------------------------------------------------------
            # Packet counters (layered, deterministic)
            # -----------------------------------------------------------------
            expected_senders = 2

            # SENT (total across all ED apps)
            app_mp = ED_MODULE_PATTERN + r'.*' + APP_MODULE_PATTERN
            sent_pick = sum_scalar_values(scalars, SCALAR_SENT_NAMES, app_mp)
            if sent_pick.value is None:
                sent_pick = sum_scalar_values(scalars, SCALAR_SENT_NAMES, ED_MODULE_PATTERN)
            if sent_pick.value is None:
                sent_total = expected_senders * int(self.sent_packets)
                sent_source = f"fallback:{expected_senders}*{int(self.sent_packets)}"
            else:
                sent_total = int(round(sent_pick.value))
                sent_source = sent_pick.source

            # RECEIVED (prefer gateway acceptance, then network server)
            recv_pick = pick_scalar_layered_sum(
                scalars,
                SCALAR_RECEIVED_NAMES,
                [PACKETFORWARDER_MODULE_PATTERN, GW_MODULE_PATTERN, NS_MODULE_PATTERN, None],
            )
            if recv_pick.value is None:
                continue

            received_total = int(round(recv_pick.value))
            received_source = recv_pick.source
            
            # ED1 parameters from filename
            d1 = meta.distance_m
            sf1 = meta.sf
            tp1 = meta.tp
            
            # ED2 parameters from config
            d2 = ed2_distance
            sf2 = ed2_sf
            tp2 = ed2_tp
            
            if pathloss_kwargs is None:
                pathloss_kwargs = {}
            
            # Compute RSSI values
            rssi1 = compute_rssi(tp1, d1, **pathloss_kwargs)
            rssi2 = compute_rssi(tp2, d2, **pathloss_kwargs)
            delta_rssi = rssi1 - rssi2
            
            # SF relationship
            same_sf = (sf1 == sf2)
            
            # Determine dominance
            dominant = self._determine_dominant(delta_rssi, CAPTURE_THRESHOLD_DB)
            
            # Capture rate (estimated from DER)
            der = received_total / sent_total if sent_total > 0 else 0.0
            capture_rate = der  # Simplified: assume capture success ≈ DER
            
            # Outcome classification
            outcome = self._classify_outcome(delta_rssi, same_sf, der)
            
            rows.append({
                'model': meta.model,
                'd1': d1,
                'd2': d2,
                'sf1': sf1,
                'sf2': sf2,
                'tp1': tp1,
                'tp2': tp2,
                # Backwards-compatible column names (now TOTALS for 2-ED scenarios)
                'sent': sent_total,
                'received': received_total,
                'sent_source': sent_source,
                'received_source': received_source,
                'expected_senders': expected_senders,
                'rssi1': rssi1,
                'rssi2': rssi2,
                'delta_rssi': delta_rssi,
                'same_sf': same_sf,
                'orthogonal': not same_sf,
                'dominant': dominant,
                'capture_rate': capture_rate,
                'capture_margin': abs(delta_rssi) - CAPTURE_THRESHOLD_DB,
                'outcome': outcome,
                'der': der,
                'plr': 100.0 * (sent_total - received_total) / sent_total if sent_total > 0 else 0.0,
            })
        
        if not rows:
            print("Warning: No valid capture scenario runs found")
            self._df = pd.DataFrame()
            self._models = []
            self._summary = {'total_rows': 0, 'models': []}
            return self._df
        
        self._df = pd.DataFrame(rows)

        # -----------------------------------------------------------------
        # Schema normalization (ns-3 parity + shared plotting utilities)
        # -----------------------------------------------------------------
        # Most plotting/export utilities expect the primary swept ED
        # (ED1) to use generic column names: distance/sf/tp/rssi_dbm.
        # The capture loader historically used d1/sf1/tp1/rssi1.
        # Provide both, to avoid KeyError('sf') / KeyError('distance')
        # when running the CAPTURE scenario with the shared plot functions.
        self._df['distance'] = self._df['d1']
        self._df['sf'] = self._df['sf1']
        self._df['tp'] = self._df['tp1']
        self._df['rssi_dbm'] = self._df['rssi1']

        # Convenience aliases (explicit ED mapping)
        self._df['ed1_distance'] = self._df['d1']
        self._df['ed2_distance'] = self._df['d2']
        self._df['ed1_sf'] = self._df['sf1']
        self._df['ed2_sf'] = self._df['sf2']
        self._df['ed1_tp'] = self._df['tp1']
        self._df['ed2_tp'] = self._df['tp2']

        self._df = self._df.sort_values(['model', 'sf', 'tp', 'distance']).reset_index(drop=True)

        self._models = sorted(self._df['model'].unique().tolist()) if not self._df.empty else []
        self._summary = {
            'total_rows': len(self._df),
            'models': self._models,
            'd1_range': (float(self._df['d1'].min()), float(self._df['d1'].max())),
            'd2_fixed': float(self._df['d2'].iloc[0]) if len(self._df) > 0 else None,
            'sf1_values': sorted(self._df['sf1'].unique().tolist()),
            'sf2_values': sorted(self._df['sf2'].unique().tolist()),
            'tp1_values': sorted(self._df['tp1'].unique().tolist()),
            'tp2_values': sorted(self._df['tp2'].unique().tolist()),
            'same_sf_count': int(self._df['same_sf'].sum()),
            'diff_sf_count': int((~self._df['same_sf']).sum()),
            'avg_der': float(self._df['der'].mean()) if len(self._df) > 0 else None,
            'dominant_distribution': self._df['dominant'].value_counts().to_dict(),
        }

        return self._df
    
    def _find_packet_count(self, scalars: List[Dict]) -> Optional[float]:
        """Find total received packets from scalars."""
        names = ['totalReceivedPackets', 'receivedPackets', 'totalPacketsReceived']
        return find_scalar_value(scalars, names)
    
    def _determine_dominant(self, delta_rssi: float, threshold: float) -> str:
        """
        Determine which ED is dominant based on RSSI difference.
        
        Args:
            delta_rssi: RSSI1 - RSSI2 [dB]
            threshold: Capture threshold [dB]
        
        Returns:
            'ED1', 'ED2', or 'TIE'
        """
        if delta_rssi > threshold:
            return 'ED1'
        elif delta_rssi < -threshold:
            return 'ED2'
        else:
            return 'TIE'
    
    def _classify_outcome(self, delta_rssi: float, same_sf: bool, der: float) -> str:
        """
        Classify capture outcome.
        
        Args:
            delta_rssi: RSSI difference [dB]
            same_sf: Whether SFs are the same
            der: Data Extraction Rate
        
        Returns:
            Outcome classification string
        """
        if der > 0.9:
            if same_sf:
                return 'HIGH_DER_SAME_SF'
            else:
                return 'HIGH_DER_DIFF_SF'
        elif der < 0.1:
            return 'LOW_DER'
        else:
            if abs(delta_rssi) > CAPTURE_THRESHOLD_DB:
                if delta_rssi > 0:
                    return 'ED1_CAPTURE'
                else:
                    return 'ED2_CAPTURE'
            else:
                if same_sf:
                    return 'COLLISION_ZONE'
                else:
                    return 'ORTHOGONAL_PARTIAL'
    
    def get_capture_threshold(self) -> Dict[str, Any]:
        """
        Estimate empirical capture threshold from loaded data.
        
        Returns:
            Dict with threshold estimate and confidence metrics
        """
        if self._df is None or self._df.empty:
            return {'estimated_threshold_db': CAPTURE_THRESHOLD_DB, 'confidence': 'low'}
        
        df = self._df
        
        # Group by ΔRSSI bins and find DER transition
        df_same_sf = df[df['same_sf'] == True].copy()
        
        if df_same_sf.empty:
            return {'estimated_threshold_db': CAPTURE_THRESHOLD_DB, 'confidence': 'low'}
        
        # Simple estimation: find ΔRSSI where DER transitions above 0.5
        df_sorted = df_same_sf.sort_values('delta_rssi')
        
        # Look for crossing point
        prev_der = 0.0
        estimated_threshold = CAPTURE_THRESHOLD_DB
        
        for _, row in df_sorted.iterrows():
            if prev_der < 0.5 <= row['der']:
                estimated_threshold = abs(row['delta_rssi'])
                break
            prev_der = row['der']
        
        return {
            'estimated_threshold_db': estimated_threshold,
            'theoretical_threshold_db': CAPTURE_THRESHOLD_DB,
            'confidence': 'medium' if len(df_same_sf) > 10 else 'low',
            'data_points': len(df_same_sf),
        }
    
    def get_dominance_zones(self, threshold_db: float = CAPTURE_THRESHOLD_DB) -> Dict[str, Any]:
        """
        Compute spatial zones where each ED dominates.
        
        Args:
            threshold_db: Capture threshold [dB]
        
        Returns:
            Dict with dominance zone information
        """
        if self._df is None or self._df.empty:
            return {}
        
        df = self._df
        
        # Get ED2 distance (assumed fixed)
        d2 = df['d2'].iloc[0] if len(df) > 0 else 3000.0
        
        # Calculate boundaries
        n = PATH_LOSS_EXPONENT
        factor = 10.0 ** (threshold_db / (10.0 * n))
        
        ed1_boundary = d2 / factor
        ed2_boundary = d2 * factor
        
        # Count actual outcomes in each zone
        ed1_zone = df[df['d1'] < ed1_boundary]
        tie_zone = df[(df['d1'] >= ed1_boundary) & (df['d1'] <= ed2_boundary)]
        ed2_zone = df[df['d1'] > ed2_boundary]
        
        return {
            'ed1_zone_boundary': ed1_boundary,
            'ed2_zone_boundary': ed2_boundary,
            'tie_zone': (ed1_boundary, ed2_boundary),
            'ed2_fixed_distance': d2,
            'ed1_zone_runs': len(ed1_zone),
            'tie_zone_runs': len(tie_zone),
            'ed2_zone_runs': len(ed2_zone),
            'ed1_zone_avg_der': float(ed1_zone['der'].mean()) if len(ed1_zone) > 0 else None,
            'tie_zone_avg_der': float(tie_zone['der'].mean()) if len(tie_zone) > 0 else None,
            'ed2_zone_avg_der': float(ed2_zone['der'].mean()) if len(ed2_zone) > 0 else None,
        }
    
    def compute_orthogonality_gain(self) -> Dict[str, Any]:
        """
        Compare performance when SFs are same vs different.
        
        Returns:
            Dict with orthogonality gain metrics
        """
        if self._df is None or self._df.empty:
            return {}
        
        df = self._df
        
        same_sf = df[df['same_sf'] == True]
        diff_sf = df[df['same_sf'] == False]
        
        return {
            'same_sf_count': len(same_sf),
            'diff_sf_count': len(diff_sf),
            'same_sf_avg_der': float(same_sf['der'].mean()) if len(same_sf) > 0 else None,
            'diff_sf_avg_der': float(diff_sf['der'].mean()) if len(diff_sf) > 0 else None,
            'orthogonality_gain': (
                float(diff_sf['der'].mean() - same_sf['der'].mean())
                if len(same_sf) > 0 and len(diff_sf) > 0 else None
            ),
        }
    
    @property
    def df(self) -> Optional[pd.DataFrame]:
        """Access loaded DataFrame."""
        return self._df

    @property
    def models(self) -> List[str]:
        """List of detected path-loss models in the loaded dataset."""
        return self._models
    
    def summary(self) -> Dict[str, Any]:
        """Get summary of loaded capture data."""
        return self._summary if self._summary else {'total_rows': 0, 'models': []}
