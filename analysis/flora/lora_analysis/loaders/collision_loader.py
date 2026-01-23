"""
flora_analysis/loaders/collision_loader.py

Loader for COLLISION scenario: 2 End Devices with same SF/TP.
Handles loading and normalization for interference analysis.

Note: FLoRa may not export per-ED collision statistics in the same way as NS-3.
This loader attempts to extract available collision metrics from scalars/histograms.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import (
    CAPTURE_THRESHOLD_DB, PATH_LOSS_EXPONENT,
    DEFAULT_SENT_PACKETS,
)
from .common import (
    discover_files, group_by_run, load_and_normalize,
    find_scalar_value,
)


# Scalar names for collision-related metrics in FLoRa
COLLISION_SCALAR_NAMES = [
    'numCollisions',
    'totalCollisions', 
    'collisions',
    'numLostPacketsInterference',
    'lostPacketsInterference',
]

INTERFERENCE_SCALAR_NAMES = [
    'numInterferedPackets',
    'interferedPackets',
    'lostToInterference',
]


class CollisionLoader:
    """
    Loader for COLLISION scenario (2 EDs, same SF/TP).
    
    Loads FLoRa JSON exports for collision/interference analysis.
    
    Note: FLoRa collision data may be limited compared to NS-3.
    This loader extracts what's available and computes derived metrics.
    
    Attributes:
        input_path: Directory containing JSON exports
        recursive: Search subdirectories
        sent_packets: Number of packets sent per ED per simulation
    """
    
    def __init__(self, input_path: Path,
                 recursive: bool = True,
                 sent_packets: int = DEFAULT_SENT_PACKETS):
        """
        Initialize CollisionLoader.
        
        Args:
            input_path: Directory containing FLoRa JSON exports
            recursive: Search subdirectories for JSON files
            sent_packets: Number of packets sent per ED
        """
        self.input_path = Path(input_path)
        self.recursive = recursive
        self.sent_packets = sent_packets
        
        self._df: Optional[pd.DataFrame] = None
    
    def load(self, ed2_distance: float = 3000.0,
             model_filter: Optional[str] = None,
             sf_filter: Optional[List[int]] = None,
             tp_filter: Optional[List[int]] = None) -> pd.DataFrame:
        """
        Load collision scenario data.
        
        For FLoRa, this attempts to extract collision metrics from available data.
        If explicit collision counts aren't available, derives them from packet loss.
        
        Args:
            ed2_distance: Fixed distance of ED2 from gateway [m]
            model_filter: Optional path loss model filter
            sf_filter: Optional SF values filter
            tp_filter: Optional TP values filter
        
        Returns:
            DataFrame with columns:
            - d1: ED1 distance [m]
            - d2: ED2 distance [m] (fixed)
            - sf, tp: Configuration
            - sent, received: Packet counts
            - collisions_detected: Collision count (if available)
            - collision_rate: Collision rate [0-1]
            - distance_ratio: d2/d1
            - delta_rssi_predicted: Predicted RSSI difference [dB]
            - outcome: Classification (ED1_WIN, ED2_WIN, BOTH_LOST, etc.)
        """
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
            
            # Apply filters
            if model_filter and model_filter.lower() not in meta.model.lower():
                continue
            if sf_filter and meta.sf not in sf_filter:
                continue
            if tp_filter and meta.tp not in tp_filter:
                continue
            
            # Load scalars
            scalars = load_and_normalize(run_files.scalars) if run_files.scalars else []
            
            # Get received packets
            received = self._find_packet_count(scalars)
            if received is None:
                continue
            
            received = int(received)
            sent = self.sent_packets
            
            # Try to find collision metrics
            collisions = self._find_collision_count(scalars)
            
            # For collision scenario, ED1 distance varies, ED2 is fixed
            d1 = meta.distance_m
            d2 = ed2_distance
            
            # Compute derived metrics
            distance_ratio = d2 / d1 if d1 > 0 else float('inf')
            
            # Predicted ΔRSSI based on distance ratio
            # RSSI1 - RSSI2 = 10 * n * log10(d2/d1)
            if d1 > 0 and d2 > 0:
                delta_rssi = 10.0 * PATH_LOSS_EXPONENT * math.log10(d2 / d1)
            else:
                delta_rssi = 0.0
            
            # Collision rate (if collisions available, else estimate from loss)
            if collisions is not None:
                collision_rate = collisions / sent if sent > 0 else 0.0
            else:
                # Estimate: assume all lost packets could be collisions
                lost = sent - received
                collision_rate = lost / sent if sent > 0 else 0.0
                collisions = lost  # Estimated
            
            # Classify outcome based on ΔRSSI
            outcome = self._classify_outcome(delta_rssi, received, sent)
            
            rows.append({
                'model': meta.model,
                'd1': d1,
                'd2': d2,
                'sf': meta.sf,
                'tp': meta.tp,
                'sent': sent,
                'received': received,
                'collisions_detected': collisions,
                'collision_rate': collision_rate,
                'distance_ratio': distance_ratio,
                'delta_rssi_predicted': delta_rssi,
                'outcome': outcome,
                'der': received / sent if sent > 0 else 0.0,
                'plr': 100.0 * (sent - received) / sent if sent > 0 else 0.0,
            })
        
        if not rows:
            print("Warning: No valid collision runs found")
            return pd.DataFrame()
        
        self._df = pd.DataFrame(rows)
        self._df = self._df.sort_values(['model', 'sf', 'tp', 'd1'])
        self._df = self._df.reset_index(drop=True)
        
        return self._df
    
    def _find_packet_count(self, scalars: List[Dict]) -> Optional[float]:
        """Find total received packets from scalars."""
        names = ['totalReceivedPackets', 'receivedPackets', 'totalPacketsReceived']
        return find_scalar_value(scalars, names)
    
    def _find_collision_count(self, scalars: List[Dict]) -> Optional[float]:
        """Find collision count from scalars."""
        # Try collision-specific names
        value = find_scalar_value(scalars, COLLISION_SCALAR_NAMES)
        if value is not None:
            return value
        
        # Try interference names
        value = find_scalar_value(scalars, INTERFERENCE_SCALAR_NAMES)
        return value
    
    def _classify_outcome(self, delta_rssi: float, received: int, sent: int) -> str:
        """
        Classify collision outcome based on RSSI difference.
        
        Args:
            delta_rssi: RSSI1 - RSSI2 [dB]
            received: Packets received
            sent: Packets sent
        
        Returns:
            Outcome classification string
        """
        der = received / sent if sent > 0 else 0.0
        
        # If very high DER, likely both captured (or no real collision)
        if der > 0.9:
            return 'BOTH_OK'
        
        # If very low DER, likely both lost
        if der < 0.1:
            return 'BOTH_LOST'
        
        # Based on ΔRSSI, determine which ED likely wins captures
        if delta_rssi > CAPTURE_THRESHOLD_DB:
            return 'ED1_WIN'
        elif delta_rssi < -CAPTURE_THRESHOLD_DB:
            return 'ED2_WIN'
        else:
            return 'AMBIGUOUS'
    
    def get_collision_zone(self, ed2_distance: float = 3000.0,
                           threshold_db: float = CAPTURE_THRESHOLD_DB) -> Dict[str, Any]:
        """
        Compute theoretical collision zone boundaries.
        
        The collision zone is where |ΔRSSI| < threshold, meaning neither
        ED has sufficient signal strength advantage for capture effect.
        
        Args:
            ed2_distance: Fixed ED2 distance [m]
            threshold_db: Capture threshold [dB]
        
        Returns:
            Dict with:
            - ed1_wins_when_d1_less_than: ED1 capture zone boundary
            - ed2_wins_when_d1_greater_than: ED2 capture zone boundary
            - collision_zone: (min, max) d1 values where collision is likely
        """
        # ΔRSSI = 10 * n * log10(d2/d1)
        # ED1 wins when ΔRSSI > threshold: d1 < d2 * 10^(-threshold/(10*n))
        # ED2 wins when ΔRSSI < -threshold: d1 > d2 * 10^(threshold/(10*n))
        
        n = PATH_LOSS_EXPONENT
        factor = 10.0 ** (threshold_db / (10.0 * n))
        
        ed1_boundary = ed2_distance / factor  # ED1 wins below this
        ed2_boundary = ed2_distance * factor  # ED2 wins above this
        
        return {
            'ed1_wins_when_d1_less_than': ed1_boundary,
            'ed2_wins_when_d1_greater_than': ed2_boundary,
            'collision_zone': (ed1_boundary, ed2_boundary),
            'ed2_distance': ed2_distance,
            'threshold_db': threshold_db,
        }
    
    @property
    def df(self) -> Optional[pd.DataFrame]:
        """Access loaded DataFrame."""
        return self._df
    
    def summary(self) -> Dict[str, Any]:
        """Get summary of loaded collision data."""
        if self._df is None or self._df.empty:
            return {'total_rows': 0, 'has_collision_data': False}
        
        df = self._df
        has_real_collisions = df['collisions_detected'].notna().any()
        
        return {
            'total_rows': len(df),
            'has_collision_data': has_real_collisions,
            'models': sorted(df['model'].unique().tolist()),
            'd1_range': (float(df['d1'].min()), float(df['d1'].max())),
            'd2_fixed': float(df['d2'].iloc[0]) if len(df) > 0 else None,
            'avg_collision_rate': float(df['collision_rate'].mean()),
            'outcome_distribution': df['outcome'].value_counts().to_dict(),
        }
