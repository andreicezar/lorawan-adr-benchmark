"""
Loader for Base Scenario (1 ED -> 1 GW).

Expected CSV columns:
  distance, sf, tp, sent, received, plr, der [, z_ed]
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


class BaseLoader:
    """
    Loader for Base scenario: single ED to single GW.
    
    This scenario measures coverage and link quality without interference.
    
    Parameters varied: distance (d), spreading factor (SF), transmit power (TP)
    """
    
    REQUIRED_COLUMNS = ['distance', 'sf', 'tp', 'mac_ed_ul_tx_req_total', 'mac_gw_ul_rx_ok_total']
    OPTIONAL_COLUMNS = ['plr', 'der', 'z_ed']
    
    def __init__(self, input_path: Path):
        self.input_path = Path(input_path)
        self.rssi_snr_data: Dict[tuple, Dict] = {}
        self._df: Optional[pd.DataFrame] = None
        self._models: List[str] = []
    
    def load(self) -> pd.DataFrame:
        """
        Load all base scenario data from input path.
        
        Returns:
            DataFrame with columns: distance, sf, tp, sent, received, plr, der,
                                   model, rssi_dbm (if available), snr_db (if available)
        """
        # Discover files
        all_files = discover_files(self.input_path, "*.csv")
        summary_files = filter_summary_files(all_files)
        rssi_snr_files = filter_rssi_snr_files(all_files)

        # Prefer per-configuration summary files (with embedded sf/tp/dist) over aggregate summaries
        # like base_summary.csv. Aggregate summaries are grouped as model='unknown' by design and
        # would create a misleading 'unknown' model bucket when per-config files exist.
        parsed = [(f, parse_filename(f)) for f in summary_files]
        per_config = [f for (f, meta) in parsed if meta and meta.get('type') == 'summary']
        if per_config:
            summary_files = per_config
        else:
            # If only aggregate summaries exist, keep them.
            summary_files = [f for (f, meta) in parsed if meta is not None]

        
        print(f"Found {len(summary_files)} summary files")
        print(f"Found {len(rssi_snr_files)} RSSI/SNR files")
        
        # Load RSSI/SNR data first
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
                    df = self._load_single_file(f, model)
                    if df is not None and not df.empty:
                        frames.append(df)
                except Exception as e:
                    print(f"[skip] {f.name}: {e}")
        
        if not frames:
            return pd.DataFrame()
        
        self._df = pd.concat(frames, ignore_index=True)
        print(f"Loaded {len(self._df)} rows total")
        
        return self._df
    
    def _load_single_file(self, path: Path, model: str) -> Optional[pd.DataFrame]:
        """Load a single CSV file."""
        df = pd.read_csv(path)
        
        # Check required columns
        missing = [c for c in self.REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            # Try alternate column names
            if 'distance_m' in df.columns and 'distance' in missing:
                df['distance'] = df['distance_m']
                missing.remove('distance')
            if missing:
                raise ValueError(f"Missing columns: {missing}")
        
        # Convert types
        df['distance'] = df['distance'].apply(safe_int)
        df['sf'] = df['sf'].apply(safe_int)
        df['tp'] = df['tp'].apply(safe_int)
        df['mac_ed_ul_tx_req_total'] = df['mac_ed_ul_tx_req_total'].apply(safe_int)
        df['mac_gw_ul_rx_ok_total'] = df['mac_gw_ul_rx_ok_total'].apply(safe_int)

        # Prefer NS-level received count (deduplicated) when available;
        # fall back to GW MAC level.
        if 'ns_ul_rx_ok_total' in df.columns:
            received = df['ns_ul_rx_ok_total'].apply(safe_int)
        else:
            received = df['mac_gw_ul_rx_ok_total']

        sent = df['mac_ed_ul_tx_req_total']

        # With NbTrans > 1, received (physical) can exceed sent.
        # Cap for metric computation.
        received_capped = received.clip(upper=sent)

        # Always recompute DER/PLR from consistent counters — do NOT use
        # pre-computed plr/der columns from CSV (those may use MAC-level
        # ratios where GW counts NbTrans duplicates).
        sent_safe = sent.replace(0, 1)
        df['plr'] = ((sent - received_capped) / sent_safe * 100).clip(0, 100).fillna(0)
        df['der'] = (received_capped / sent_safe).clip(0, 1).fillna(0)

        # Add standard aliases used by report generation and markdown export
        df['sent'] = sent
        df['received'] = received_capped

        # Add model
        df['model'] = model
        
        # Add RSSI/SNR if available
        if self.rssi_snr_data:
            df = self._attach_rssi_snr(df, model)
        
        # Add source file
        df['__source__'] = path.name
        
        return df
    
    def _attach_rssi_snr(self, df: pd.DataFrame, model: str) -> pd.DataFrame:
        """Attach RSSI/SNR data to dataframe."""
        rssi_values = []
        snr_values = []
        
        for _, row in df.iterrows():
            key = (model, int(row['sf']), int(row['tp']), int(row['distance']))
            if key in self.rssi_snr_data:
                rssi_values.append(self.rssi_snr_data[key].get('avg_rssi', np.nan))
                snr_values.append(self.rssi_snr_data[key].get('avg_snr', np.nan))
            else:
                rssi_values.append(np.nan)
                snr_values.append(np.nan)
        
        df['rssi_dbm'] = rssi_values
        df['snr_db'] = snr_values
        
        return df
    
    @property
    def models(self) -> List[str]:
        """Get list of propagation models found."""
        return self._models
    
    @property
    def dataframe(self) -> Optional[pd.DataFrame]:
        """Get loaded dataframe."""
        return self._df
    
    def get_model_data(self, model: str) -> pd.DataFrame:
        """Get data for a specific model."""
        if self._df is None:
            return pd.DataFrame()
        return self._df[self._df['model'] == model].copy()
    
    def summary(self) -> Dict:
        """Get summary statistics."""
        if self._df is None or self._df.empty:
            return {}
        
        return {
            'total_rows': len(self._df),
            'models': self._models,
            'sf_range': (self._df['sf'].min(), self._df['sf'].max()),
            'tp_range': (self._df['tp'].min(), self._df['tp'].max()),
            'distance_range': (self._df['distance'].min(), self._df['distance'].max()),
            'has_rssi': 'rssi_dbm' in self._df.columns and self._df['rssi_dbm'].notna().any(),
            'has_snr': 'snr_db' in self._df.columns and self._df['snr_db'].notna().any(),
        }
