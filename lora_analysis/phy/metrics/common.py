"""
Common metrics used across all scenarios.
"""

import pandas as pd
import numpy as np
from typing import Optional

from ...config import TOA_MS, SENSITIVITY


def compute_der(sent: int, received: int) -> float:
    """
    Compute Delivery Rate (DER).

    DER = received / sent
    Range: [0, 1] (clamped — received > sent can occur with NbTrans duplicates)
    """
    if sent <= 0:
        return 0.0
    return min(1.0, max(0.0, received / sent))


def compute_plr(sent: int, received: int) -> float:
    """
    Compute Packet Loss Rate (PLR) in percent.

    PLR = (sent - received) / sent * 100
    Range: [0, 100] (clamped — received > sent can occur with NbTrans duplicates)
    """
    if sent <= 0:
        return 0.0
    return min(100.0, max(0.0, (sent - received) / sent * 100))


def compute_throughput(der: float, payload_bytes: int, sf: int, 
                       bw_khz: int = 125) -> float:
    """
    Compute effective throughput in bits per second.
    
    Throughput = DER * payload_bits / ToA
    
    Args:
        der: Delivery rate [0, 1]
        payload_bytes: Payload size in bytes
        sf: Spreading factor (7-12)
        bw_khz: Bandwidth in kHz (default 125)
    
    Returns:
        Throughput in bits per second
    """

    # TOA_MS must behave like a dict keyed by SF. Older revisions accidentally exposed it as a `property`;
    # handle both cases to keep analysis resilient.
    toa_table = TOA_MS
    if isinstance(TOA_MS, property) and TOA_MS.fget is not None:
        # our fget ignores the instance, so any dummy object works
        toa_table = TOA_MS.fget(object())
    if hasattr(toa_table, "get"):
        toa_ms = toa_table.get(sf, 1000)
    else:
        toa_ms = 1000
    toa_s = toa_ms / 1000
    
    payload_bits = payload_bytes * 8
    
    if toa_s <= 0:
        return 0.0
    
    return der * payload_bits / toa_s


def compute_energy_per_packet(sf: int, tp: int, voltage: float = 3.3) -> float:
    """
    Compute energy per transmitted packet in millijoules.
    
    E = V * I(TP) * ToA
    
    Uses simplified linear TX current model.
    
    Args:
        sf: Spreading factor
        tp: Transmit power in dBm
        voltage: Supply voltage (default 3.3V)
    
    Returns:
        Energy in millijoules
    """
    # Approximate TX current based on TP (mA)
    # Linear model: I = 20 + 2.5 * TP (rough approximation)
    current_ma = 20 + 2.5 * tp
    
    toa_ms = TOA_MS.get(sf, 1000)
    
    # E = V * I * t (in mJ when I in mA, t in ms, V in V)
    energy_mj = voltage * current_ma * toa_ms / 1000
    
    return energy_mj


def compute_energy_efficiency(der: float, payload_bytes: int, 
                              energy_mj: float) -> float:
    """
    Compute energy efficiency in bits per millijoule.
    
    Efficiency = DER * payload_bits / energy
    
    Args:
        der: Delivery rate [0, 1]
        payload_bytes: Payload size in bytes
        energy_mj: Energy per packet in millijoules
    
    Returns:
        Energy efficiency in bits/mJ
    """
    if energy_mj <= 0:
        return 0.0
    
    payload_bits = payload_bytes * 8
    return der * payload_bits / energy_mj


def compute_link_budget(tp: int, distance: float, sf: int) -> float:
    """
    Compute link budget margin in dB.
    
    Link Budget = RSSI - Sensitivity
    
    Positive = signal above sensitivity (link works)
    Negative = signal below sensitivity (link fails)
    
    Args:
        tp: Transmit power in dBm
        distance: Distance in meters
        sf: Spreading factor
    
    Returns:
        Link budget margin in dB
    """
    # Path loss
    if distance <= 0:
        return float('inf')
    path_loss = 103.139 + 20.8 * np.log10(distance / 100)
    
    # RSSI
    rssi = tp - path_loss
    
    # Sensitivity
    sensitivity = SENSITIVITY.get(sf, -130)
    
    return rssi - sensitivity


def compute_max_distance(sf: int, tp: int, margin_db: float = 0) -> float:
    """
    Compute maximum transmission distance.
    
    Find d where RSSI = Sensitivity + margin
    
    Args:
        sf: Spreading factor
        tp: Transmit power in dBm
        margin_db: Required margin above sensitivity
    
    Returns:
        Maximum distance in meters
    """
    sensitivity = SENSITIVITY.get(sf, -130)
    target_rssi = sensitivity + margin_db
    
    # RSSI = TP - PL(d)
    # target_rssi = tp - (103.139 + 20.8 * log10(d/100))
    # 103.139 + 20.8 * log10(d/100) = tp - target_rssi
    # log10(d/100) = (tp - target_rssi - 103.139) / 20.8
    # d = 100 * 10^((tp - target_rssi - 103.139) / 20.8)
    
    exponent = (tp - target_rssi - 103.139) / 20.8
    return 100 * (10 ** exponent)


def add_common_metrics(df: pd.DataFrame, payload_bytes: int = 50) -> pd.DataFrame:
    """
    Add common computed metrics to a dataframe.
    
    Adds: throughput, energy_mj, efficiency, link_budget
    """
    df = df.copy()
    
    # Throughput
    df['throughput_bps'] = df.apply(
        lambda r: compute_throughput(r['der'], payload_bytes, r['sf']),
        axis=1
    )
    
    # Energy per packet
    df['energy_mj'] = df.apply(
        lambda r: compute_energy_per_packet(r['sf'], r['tp']),
        axis=1
    )
    
    # Energy efficiency
    df['efficiency_bits_per_mj'] = df.apply(
        lambda r: compute_energy_efficiency(r['der'], payload_bytes, r['energy_mj']),
        axis=1
    )
    
    # Link budget (if distance available)
    if 'distance' in df.columns:
        df['link_budget_db'] = df.apply(
            lambda r: compute_link_budget(r['tp'], r['distance'], r['sf']),
            axis=1
        )
    
    return df


def create_summary_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create summary statistics table grouped by SF.
    
    Returns DataFrame with per-SF statistics.
    """
    summary = []

    # Column normalization (support both legacy and layered schemas)
    dist_col = 'distance' if 'distance' in df.columns else ('distance_m' if 'distance_m' in df.columns else None)
    sent_col = 'sent' if 'sent' in df.columns else ('mac_ed_ul_tx_req_total' if 'mac_ed_ul_tx_req_total' in df.columns else None)
    recv_col = 'received' if 'received' in df.columns else ('mac_gw_ul_rx_ok_total' if 'mac_gw_ul_rx_ok_total' in df.columns else None)
    
    for sf in sorted(df['sf'].unique()):
        sf_data = df[df['sf'] == sf]
        
        # Find max range (largest distance with DER > 0.9)
        good_data = sf_data[sf_data['der'] > 0.9]
        max_range = good_data[dist_col].max() if dist_col and len(good_data) > 0 else 0
        
        summary.append({
            'sf': sf,
            'max_range_m': max_range,
            'avg_der': sf_data['der'].mean(),
            'avg_plr': sf_data['plr'].mean(),
            'total_sent': sf_data[sent_col].sum() if sent_col else 0,
            'total_received': sf_data[recv_col].sum() if recv_col else 0,
            'avg_throughput_bps': sf_data['throughput_bps'].mean() if 'throughput_bps' in sf_data.columns else 0,
            'avg_energy_mj': sf_data['energy_mj'].mean() if 'energy_mj' in sf_data.columns else 0,
        })
    
    return pd.DataFrame(summary)
