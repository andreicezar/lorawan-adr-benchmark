"""
lora_analysis/phy/flora/loaders/base_loader.py

Loader for BASE scenario: 1 End Device → 1 Gateway.
Handles loading and normalization of FLoRa JSON exports for baseline coverage analysis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import (
    VECTOR_RSSI_NAMES, VECTOR_SNIR_NAMES,
    HIST_RSSI_NAMES, HIST_SNIR_NAMES,
    SCALAR_RECEIVED_NAMES, SCALAR_SENT_NAMES,
    DEFAULT_SENT_PACKETS,
)
from .common import (
    discover_files, group_by_run, load_and_normalize,
    find_scalar_value, extract_vector_samples, extract_histogram_stats,
    extract_per_node_radio_samples,
    FileMeta, RunFiles,
)


class BaseLoader:
    """
    Loader for BASE scenario (1 ED → 1 GW).
    
    Loads FLoRa JSON exports and produces a normalized DataFrame with:
    - Simulation parameters: model, distance, sf, tp
    - Packet statistics: sent, received, plr, der
    - Radio metrics: rssi_dbm, snr_db (mean values)
    
    Attributes:
        input_path: Directory containing JSON exports
        recursive: Search subdirectories
        sent_packets: Number of packets sent per simulation
    """
    
    REQUIRED_COLUMNS = ['distance', 'sf', 'tp', 'sent', 'received']
    
    def __init__(self, input_path: Path, 
                 recursive: bool = True,
                 sent_packets: int = DEFAULT_SENT_PACKETS):
        """
        Initialize BaseLoader.
        
        Args:
            input_path: Directory containing FLoRa JSON exports
            recursive: Search subdirectories for JSON files
            sent_packets: Number of packets sent per simulation
        """
        self.input_path = Path(input_path)
        self.recursive = recursive
        self.sent_packets = sent_packets
        
        self._run_groups: Dict[str, RunFiles] = {}
        self._df: Optional[pd.DataFrame] = None
        self._models: List[str] = []
    
    def load(self, model_filter: Optional[str] = None,
             sf_filter: Optional[List[int]] = None,
             tp_filter: Optional[List[int]] = None) -> pd.DataFrame:
        """
        Load and process all FLoRa JSON exports.
        
        Args:
            model_filter: Optional path loss model name filter
            sf_filter: Optional list of SF values to include
            tp_filter: Optional list of TP values to include
        
        Returns:
            DataFrame with columns:
            - model: Path loss model name
            - distance: Distance in meters
            - sf: Spreading factor (7-12)
            - tp: Transmit power in dBm
            - sent: Packets sent
            - received: Packets received
            - plr: Packet Loss Rate (%)
            - der: Data Extraction Rate [0-1]
            - rssi_dbm: Mean RSSI in dBm
            - rssi_std: RSSI standard deviation
            - snr_db: Mean SNR in dB
            - snr_std: SNR standard deviation
        """
        # Discover files
        json_files = discover_files(self.input_path, "*.json", self.recursive)
        if not json_files:
            print(f"Warning: No JSON files found in {self.input_path}")
            return pd.DataFrame()
        
        # Group by run
        self._run_groups = group_by_run(json_files)
        
        # Process each run
        rows: List[Dict[str, Any]] = []
        
        for prefix, run_files in sorted(self._run_groups.items()):
            if not run_files.has_scalars:
                continue
            
            meta = run_files.meta
            if meta is None:
                print(f"Warning: Could not parse metadata from {prefix}")
                continue
            
            # Apply filters
            if model_filter and model_filter.lower() not in meta.model.lower():
                continue
            if sf_filter and meta.sf not in sf_filter:
                continue
            if tp_filter and meta.tp not in tp_filter:
                continue
            
            # Load data
            row = self._process_run(run_files, meta)
            if row:
                rows.append(row)
        
        if not rows:
            print("Warning: No valid simulation runs found")
            return pd.DataFrame()
        
        # Create DataFrame
        self._df = pd.DataFrame(rows)
        
        # Track models
        self._models = sorted(self._df['model'].unique().tolist())
        
        # Sort by model, sf, tp, distance
        self._df = self._df.sort_values(['model', 'sf', 'tp', 'distance'])
        self._df = self._df.reset_index(drop=True)
        
        return self._df
    
    def _process_run(self, run_files: RunFiles, meta: FileMeta) -> Optional[Dict[str, Any]]:
        """
        Process a single simulation run.
        
        Args:
            run_files: Collection of JSON files for this run
            meta: Parsed metadata from filename
        
        Returns:
            Dict with extracted data or None on failure
        """
        # Load scalar entries
        scalars = load_and_normalize(run_files.scalars) if run_files.scalars else []
        
        # Get SENT packets (from end device app)
        # Try with ED app module filter first
        sent = find_scalar_value(scalars, SCALAR_SENT_NAMES, r'\.loRaNodes\[.*\]\.app\[')
        if sent is None:
            # FLoRa 0.8 / AFLoRa: the app is loRaNodes[i].SimpleLoRaApp
            sent = find_scalar_value(scalars, SCALAR_SENT_NAMES, r'\.loRaNodes\[.*\]\.SimpleLoRaApp$')
        if sent is None:
            # Try without module filter
            sent = find_scalar_value(scalars, SCALAR_SENT_NAMES)
        if sent is None:
            # Fall back to default
            sent = self.sent_packets
        else:
            sent = int(sent)
        
        # Get RECEIVED packets (at gateway)
        # Try with packetForwarder module first (most accurate)
        received = find_scalar_value(scalars, SCALAR_RECEIVED_NAMES, r'\.packetForwarder')
        if received is None:
            # Try gateway radio
            received = find_scalar_value(scalars, SCALAR_RECEIVED_NAMES, r'\.loRaGW\[')
        if received is None:
            # Try network server
            received = find_scalar_value(scalars, SCALAR_RECEIVED_NAMES, r'\.networkServer\.')
        if received is None:
            # Try without module filter
            received = find_scalar_value(scalars, SCALAR_RECEIVED_NAMES)
        
        if received is None:
            print(f"Warning: No received packet count found for {run_files.prefix}")
            return None
        
        received = int(received)
        
        # Compute basic metrics (clamp: with NbTrans/FEC, received can exceed sent)
        recv_clamped = min(received, sent)
        plr = 100.0 * (sent - recv_clamped) / sent if sent > 0 else 0.0
        der = recv_clamped / sent if sent > 0 else 0.0
        
        # Load app/vector entries for RSSI and SNR
        app_entries = load_and_normalize(run_files.app) if run_files.app else []
        hist_entries = load_and_normalize(run_files.histograms) if run_files.histograms else []
        
                # Extract RSSI/SNIR with per-node reconstruction (preferred)
        per_node = extract_per_node_radio_samples(app_entries, strict=False) if app_entries else {}

        rssi_samples: List[float] = []
        snr_samples: List[float] = []

        if per_node:
            for ns in per_node.values():
                if ns.rssi_dbm:
                    rssi_samples.extend(ns.rssi_dbm)
                if ns.snir_db:
                    snr_samples.extend(ns.snir_db)

        # Fallback: raw vectors (may include duplicates / mixed units in some FLoRa exports)
        if not rssi_samples:
            rssi_samples = extract_vector_samples(app_entries, VECTOR_RSSI_NAMES)
        if not snr_samples:
            snr_samples = extract_vector_samples(app_entries, VECTOR_SNIR_NAMES)

        rssi_mean, rssi_std = self._compute_stats(rssi_samples)
        snr_mean, snr_std = self._compute_stats(snr_samples)

        # Fallback to histogram if still missing
        if rssi_mean is None and hist_entries:
            rssi_hist = extract_histogram_stats(hist_entries, HIST_RSSI_NAMES)
            if rssi_hist:
                rssi_mean = rssi_hist.get('mean')
                rssi_std = rssi_hist.get('stddev')

        if snr_mean is None and hist_entries:
            snr_hist = extract_histogram_stats(hist_entries, HIST_SNIR_NAMES)
            if snr_hist:
                snr_mean = snr_hist.get('mean')
                snr_std = snr_hist.get('stddev')

        return {
            'model': meta.model,
            'nodes': meta.nodes,
            'gateways': meta.gateways,
            'distance': meta.distance_m,
            'sf': meta.sf,
            'tp': meta.tp,
            'sent': sent,
            'received': received,
            'plr': plr,
            'der': der,
            'rssi_dbm': rssi_mean,
            'rssi_std': rssi_std,
            'snr_db': snr_mean,
            'snr_std': snr_std,
            'rssi_count': len(rssi_samples) if rssi_samples else 0,
            'snr_count': len(snr_samples) if snr_samples else 0,
        }
    
    def _compute_stats(self, samples: List[float]) -> tuple:
        """Compute mean and std from samples."""
        if not samples:
            return None, None
        
        arr = np.array(samples)
        return float(np.mean(arr)), float(np.std(arr))
    
    @property
    def models(self) -> List[str]:
        """List of unique path loss models in loaded data."""
        return self._models
    
    @property
    def df(self) -> Optional[pd.DataFrame]:
        """Access loaded DataFrame."""
        return self._df
    
    def summary(self) -> Dict[str, Any]:
        """
        Get summary of loaded data.
        
        Returns:
            Dict with:
            - total_rows: Number of simulation runs
            - models: List of path loss models
            - sf_range: (min, max) SF values
            - tp_range: (min, max) TP values
            - distance_range: (min, max) distances
            - has_rssi: Whether RSSI data is available
            - has_snr: Whether SNR data is available
        """
        if self._df is None or self._df.empty:
            return {
                'total_rows': 0,
                'models': [],
                'sf_range': (None, None),
                'tp_range': (None, None),
                'distance_range': (None, None),
                'has_rssi': False,
                'has_snr': False,
            }
        
        df = self._df
        
        return {
            'total_rows': len(df),
            'models': self._models,
            'sf_range': (int(df['sf'].min()), int(df['sf'].max())),
            'tp_range': (int(df['tp'].min()), int(df['tp'].max())),
            'distance_range': (float(df['distance'].min()), float(df['distance'].max())),
            'has_rssi': df['rssi_dbm'].notna().any(),
            'has_snr': df['snr_db'].notna().any(),
        }
    
    def get_by_model(self, model: str) -> pd.DataFrame:
        """
        Get subset of data for a specific model.
        
        Args:
            model: Path loss model name
        
        Returns:
            Filtered DataFrame
        """
        if self._df is None:
            return pd.DataFrame()
        
        mask = self._df['model'].str.lower() == model.lower()
        return self._df[mask].copy()
    
    def get_pivot_table(self, values: str = 'received',
                        index: str = 'distance',
                        columns: str = 'sf',
                        aggfunc: str = 'sum',
                        tp_filter: Optional[int] = None,
                        model_filter: Optional[str] = None) -> pd.DataFrame:
        """
        Create pivot table from loaded data.
        
        Args:
            values: Column to aggregate
            index: Row dimension
            columns: Column dimension
            aggfunc: Aggregation function
            tp_filter: Optional TP value filter
            model_filter: Optional model name filter
        
        Returns:
            Pivot table DataFrame
        """
        if self._df is None or self._df.empty:
            return pd.DataFrame()
        
        df = self._df.copy()
        
        if tp_filter is not None:
            df = df[df['tp'] == tp_filter]
        
        if model_filter is not None:
            df = df[df['model'].str.lower() == model_filter.lower()]
        
        if df.empty:
            return pd.DataFrame()
        
        pivot = pd.pivot_table(
            df,
            values=values,
            index=index,
            columns=columns,
            aggfunc=aggfunc,
            fill_value=0
        )
        
        return pivot
