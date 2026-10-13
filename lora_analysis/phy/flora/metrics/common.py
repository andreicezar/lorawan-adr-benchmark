"""
lora_analysis/phy/flora/metrics/common.py

Common metrics computations for FLoRa analysis.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Union

import numpy as np
import pandas as pd

from ..config import (
    SENSITIVITY, SNR_THRESHOLD, TOA_MS,
    DEFAULT_PAYLOAD_BYTES, compute_path_loss, compute_max_distance,
)


# =============================================================================
# BASIC METRICS
# =============================================================================

def compute_der(sent: int, received: int) -> float:
    """
    Compute Data Extraction Rate.
    
    Args:
        sent: Number of packets sent
        received: Number of packets received
    
    Returns:
        DER in range [0, 1]
    """
    if sent <= 0:
        return 0.0
    return min(1.0, max(0.0, received / sent))


def compute_plr(sent: int, received: int) -> float:
    """
    Compute Packet Loss Rate.
    
    Args:
        sent: Number of packets sent
        received: Number of packets received
    
    Returns:
        PLR in range [0, 100] (percentage)
    """
    if sent <= 0:
        return 0.0
    lost = sent - received
    return min(100.0, max(0.0, 100.0 * lost / sent))


def compute_throughput(der: float, payload_bytes: int, sf: int) -> float:
    """
    Compute effective throughput in bits per second.
    
    Args:
        der: Data Extraction Rate [0-1]
        payload_bytes: Payload size in bytes
        sf: Spreading factor (7-12)
    
    Returns:
        Throughput in bits/second
    """
    if sf not in TOA_MS:
        return 0.0
    
    toa_ms = TOA_MS[sf]
    toa_s = toa_ms / 1000.0
    
    # Bits successfully transmitted per packet
    bits_per_packet = payload_bytes * 8 * der
    
    # Throughput = bits / time
    return bits_per_packet / toa_s if toa_s > 0 else 0.0


def compute_energy_per_packet(sf: int, tp_dbm: int, 
                               supply_voltage: float = 3.3,
                               tx_current_ma: float = 120.0) -> float:
    """
    Compute energy consumption per packet transmission.
    
    Args:
        sf: Spreading factor (7-12)
        tp_dbm: Transmit power in dBm
        supply_voltage: Supply voltage in V
        tx_current_ma: TX current in mA (varies with TP, simplified)
    
    Returns:
        Energy in millijoules (mJ)
    """
    if sf not in TOA_MS:
        return 0.0
    
    toa_ms = TOA_MS[sf]
    toa_s = toa_ms / 1000.0
    
    # Simple model: P = V * I, E = P * t
    power_mw = supply_voltage * tx_current_ma
    energy_mj = power_mw * toa_s
    
    return energy_mj


def compute_energy_efficiency(der: float, payload_bytes: int, 
                               energy_mj: float) -> float:
    """
    Compute energy efficiency in bits per millijoule.
    
    Args:
        der: Data Extraction Rate [0-1]
        payload_bytes: Payload size in bytes
        energy_mj: Energy per packet in mJ
    
    Returns:
        Efficiency in bits/mJ
    """
    if energy_mj <= 0:
        return 0.0
    
    bits_delivered = payload_bytes * 8 * der
    return bits_delivered / energy_mj


def compute_link_budget(tp_dbm: int, distance_m: float, sf: int) -> float:
    """
    Compute link budget margin above sensitivity.
    
    Args:
        tp_dbm: Transmit power in dBm
        distance_m: Distance in meters
        sf: Spreading factor (7-12)
    
    Returns:
        Link budget margin in dB
    """
    if sf not in SENSITIVITY:
        return 0.0
    
    path_loss = compute_path_loss(distance_m)
    rssi = tp_dbm - path_loss
    sensitivity = SENSITIVITY[sf]
    
    return rssi - sensitivity


def compute_snr_margin(snr_db: float, sf: int) -> float:
    """
    Compute SNR margin above demodulation threshold.
    
    Args:
        snr_db: Measured SNR in dB
        sf: Spreading factor (7-12)
    
    Returns:
        SNR margin in dB
    """
    if sf not in SNR_THRESHOLD:
        return 0.0
    
    threshold = SNR_THRESHOLD[sf]
    return snr_db - threshold


# =============================================================================
# DATAFRAME OPERATIONS
# =============================================================================

def add_common_metrics(df: pd.DataFrame, 
                       payload_bytes: int = DEFAULT_PAYLOAD_BYTES) -> pd.DataFrame:
    """
    Add common derived metrics to DataFrame.
    
    Args:
        df: DataFrame with columns: sf, tp, distance, sent, received
        payload_bytes: Payload size in bytes
    
    Returns:
        DataFrame with added columns:
        - throughput_bps: Effective throughput
        - energy_mj: Energy per packet
        - efficiency_bits_per_mj: Energy efficiency
        - link_budget_db: Link budget margin
    """
    df = df.copy()
    
    # Ensure required columns exist
    if 'der' not in df.columns and 'sent' in df.columns and 'received' in df.columns:
        df['der'] = df.apply(lambda r: compute_der(r['sent'], r['received']), axis=1)
    
    if 'plr' not in df.columns and 'sent' in df.columns and 'received' in df.columns:
        df['plr'] = df.apply(lambda r: compute_plr(r['sent'], r['received']), axis=1)
    
    # Throughput
    if 'sf' in df.columns and 'der' in df.columns:
        df['throughput_bps'] = df.apply(
            lambda r: compute_throughput(r['der'], payload_bytes, r['sf']),
            axis=1
        )
    
    # Energy
    if 'sf' in df.columns and 'tp' in df.columns:
        df['energy_mj'] = df.apply(
            lambda r: compute_energy_per_packet(r['sf'], r['tp']),
            axis=1
        )
    
    # Efficiency
    if 'der' in df.columns and 'energy_mj' in df.columns:
        df['efficiency_bits_per_mj'] = df.apply(
            lambda r: compute_energy_efficiency(r['der'], payload_bytes, r['energy_mj']),
            axis=1
        )
    
    # Link budget
    if 'tp' in df.columns and 'distance' in df.columns and 'sf' in df.columns:
        df['link_budget_db'] = df.apply(
            lambda r: compute_link_budget(r['tp'], r['distance'], r['sf']),
            axis=1
        )
    
    # SNR margin
    if 'snr_db' in df.columns and 'sf' in df.columns:
        df['snr_margin_db'] = df.apply(
            lambda r: compute_snr_margin(r['snr_db'], r['sf']) if pd.notna(r['snr_db']) else None,
            axis=1
        )
    
    return df


def create_summary_table(df: pd.DataFrame, 
                         group_by: Union[str, List[str]] = 'sf') -> pd.DataFrame:
    """
    Create summary statistics table.
    
    Args:
        df: DataFrame with metrics
        group_by: Column(s) to group by
    
    Returns:
        Summary DataFrame with statistics per group
    """
    if isinstance(group_by, str):
        group_by = [group_by]
    
    # Check required columns
    if not all(col in df.columns for col in group_by):
        return pd.DataFrame()
    
    agg_dict = {}
    
    # Numeric columns to aggregate
    numeric_cols = ['received', 'sent', 'der', 'plr', 'rssi_dbm', 'snr_db',
                   'throughput_bps', 'energy_mj', 'efficiency_bits_per_mj',
                   'link_budget_db', 'snr_margin_db']
    
    for col in numeric_cols:
        if col in df.columns:
            agg_dict[col] = ['mean', 'std', 'min', 'max']
    
    if 'distance' in df.columns:
        agg_dict['distance'] = ['min', 'max']
    
    if not agg_dict:
        return pd.DataFrame()
    
    summary = df.groupby(group_by).agg(agg_dict)
    
    # Flatten column names
    summary.columns = ['_'.join(col).strip() for col in summary.columns.values]
    
    return summary.reset_index()


def compute_max_range_table(df: pd.DataFrame, 
                            der_threshold: float = 0.9) -> pd.DataFrame:
    """
    Compute maximum communication range per SF and TP.
    
    Args:
        df: DataFrame with columns: sf, tp, distance, der
        der_threshold: Minimum DER to consider successful
    
    Returns:
        DataFrame with max_distance per SF/TP combination
    """
    if df.empty or 'distance' not in df.columns or 'der' not in df.columns:
        return pd.DataFrame()
    
    # Filter for successful transmissions
    successful = df[df['der'] >= der_threshold]
    
    if successful.empty:
        return pd.DataFrame()
    
    # Group by SF and TP, find max distance
    group_cols = []
    if 'sf' in df.columns:
        group_cols.append('sf')
    if 'tp' in df.columns:
        group_cols.append('tp')
    
    if not group_cols:
        return pd.DataFrame()
    
    result = successful.groupby(group_cols).agg({
        'distance': 'max',
        'der': 'mean',
        'received': 'sum',
    }).reset_index()
    
    result.columns = group_cols + ['max_distance', 'avg_der', 'total_received']
    
    return result


def compute_sf_comparison(df: pd.DataFrame, 
                          metric: str = 'der',
                          tp_filter: Optional[int] = None) -> pd.DataFrame:
    """
    Compare metrics across spreading factors.
    
    Args:
        df: DataFrame with sf column and metric
        metric: Metric to compare
        tp_filter: Optional TP filter
    
    Returns:
        DataFrame with metric statistics per SF
    """
    if df.empty or 'sf' not in df.columns or metric not in df.columns:
        return pd.DataFrame()
    
    data = df.copy()
    if tp_filter is not None:
        data = data[data['tp'] == tp_filter]
    
    if data.empty:
        return pd.DataFrame()
    
    result = data.groupby('sf').agg({
        metric: ['mean', 'std', 'min', 'max', 'count']
    }).reset_index()
    
    result.columns = ['sf', f'{metric}_mean', f'{metric}_std', 
                      f'{metric}_min', f'{metric}_max', 'count']
    
    return result
