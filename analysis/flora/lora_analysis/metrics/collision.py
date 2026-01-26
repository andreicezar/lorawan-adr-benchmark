"""
flora_analysis/metrics/collision.py

Collision-specific metrics for FLoRa analysis.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import CAPTURE_THRESHOLD_DB, PATH_LOSS_EXPONENT


def compute_collision_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add collision-specific metrics to DataFrame.
    
    Args:
        df: DataFrame with collision scenario data
    
    Returns:
        DataFrame with added columns:
        - total_collisions: Sum of all collision types
        - collision_rate: Collisions / sent
        - survival_rate: 1 - collision_rate
    """
    df = df.copy()
    
    # Total collisions (if component columns exist)
    collision_cols = ['collisions_interfered', 'collisions_no_rx', 'collisions_detected']
    existing_cols = [c for c in collision_cols if c in df.columns]
    
    if existing_cols:
        df['total_collisions'] = df[existing_cols].sum(axis=1)
    elif 'collisions_detected' in df.columns:
        df['total_collisions'] = df['collisions_detected']
    
    # Collision rate (percent, ns-3 plot compatibility)
    if 'total_collisions' in df.columns and 'sent' in df.columns:
        # Preserve existing percent-based columns if already computed by loader
        if 'collision_rate' not in df.columns or float(df['collision_rate'].max() or 0.0) <= 1.0:
            df['collision_rate'] = df.apply(
                lambda r: (100.0 * r['total_collisions'] / r['sent']) if r['sent'] > 0 else 0.0,
                axis=1
            )
        if 'survival_rate' not in df.columns or float(df['survival_rate'].max() or 0.0) <= 1.0:
            df['survival_rate'] = df.apply(
                lambda r: (100.0 * (1.0 - (r['total_collisions'] / r['sent']))) if r['sent'] > 0 else 0.0,
                axis=1
            )
    
    # Distance ratio (d2/d1)
    if 'd1' in df.columns and 'd2' in df.columns:
        df['distance_ratio'] = df.apply(
            lambda r: r['d2'] / r['d1'] if r['d1'] > 0 else float('inf'),
            axis=1
        )
    
    return df


def compute_capture_efficiency(df: pd.DataFrame, 
                               threshold_db: float = CAPTURE_THRESHOLD_DB) -> Dict:
    """
    Compute capture effect efficiency statistics.
    
    Args:
        df: DataFrame with collision data including delta_rssi
        threshold_db: Capture threshold [dB]
    
    Returns:
        Dict with capture efficiency metrics
    """
    if df.empty or 'delta_rssi_predicted' not in df.columns:
        return {
            'capture_enabled_count': 0,
            'capture_success_rate': 0.0,
        }
    
    # Cases where capture should be possible (|ΔRSSI| > threshold)
    capture_possible = df[abs(df['delta_rssi_predicted']) > threshold_db]
    
    # Success rate in capture-possible scenarios
    if len(capture_possible) > 0:
        success_rate = float(capture_possible['der'].mean())
    else:
        success_rate = 0.0
    
    # Compare with collision zone
    collision_zone = df[abs(df['delta_rssi_predicted']) <= threshold_db]
    collision_zone_der = float(collision_zone['der'].mean()) if len(collision_zone) > 0 else 0.0
    
    return {
        'capture_enabled_count': len(capture_possible),
        'capture_success_rate': success_rate,
        'collision_zone_count': len(collision_zone),
        'collision_zone_der': collision_zone_der,
        'capture_gain': success_rate - collision_zone_der,
    }


def find_collision_boundaries(d2: float, 
                              threshold_db: float = CAPTURE_THRESHOLD_DB,
                              exponent: float = PATH_LOSS_EXPONENT) -> Dict:
    """
    Calculate theoretical collision zone boundaries.
    
    For same-SF collision with fixed ED2 distance:
    - ED1 wins when d1 < d2 * 10^(-threshold / (10*n))
    - ED2 wins when d1 > d2 * 10^(threshold / (10*n))
    - Collision zone is between these boundaries
    
    Args:
        d2: ED2 fixed distance [m]
        threshold_db: Capture threshold [dB]
        exponent: Path loss exponent
    
    Returns:
        Dict with boundary distances
    """
    # Factor = 10^(threshold / (10*n))
    factor = 10.0 ** (threshold_db / (10.0 * exponent))
    
    ed1_boundary = d2 / factor  # ED1 dominates below this
    ed2_boundary = d2 * factor  # ED2 dominates above this
    
    return {
        'ed1_capture_max_d1': ed1_boundary,
        'ed2_capture_min_d1': ed2_boundary,
        'collision_zone_width': ed2_boundary - ed1_boundary,
        'ed2_distance': d2,
        'threshold_db': threshold_db,
    }


def classify_by_outcome(df: pd.DataFrame, 
                        threshold_db: float = CAPTURE_THRESHOLD_DB) -> pd.DataFrame:
    """
    Classify each run by collision outcome.
    
    Args:
        df: DataFrame with delta_rssi column
        threshold_db: Capture threshold [dB]
    
    Returns:
        DataFrame with 'outcome' column added
    """
    df = df.copy()
    
    rssi_col = 'delta_rssi_predicted' if 'delta_rssi_predicted' in df.columns else 'delta_rssi'
    
    if rssi_col not in df.columns:
        df['outcome'] = 'UNKNOWN'
        return df
    
    def classify(row):
        delta = row[rssi_col]
        der = row.get('der', 0.5)
        
        if der > 0.9:
            return 'BOTH_OK'
        elif der < 0.1:
            return 'BOTH_LOST'
        elif delta > threshold_db:
            return 'ED1_WIN'
        elif delta < -threshold_db:
            return 'ED2_WIN'
        else:
            return 'AMBIGUOUS'
    
    df['outcome'] = df.apply(classify, axis=1)
    return df


def compute_fairness_index(df: pd.DataFrame) -> float:
    """
    Compute Jain's fairness index for DER distribution.
    
    Fairness = (Σxi)² / (n * Σxi²)
    
    Args:
        df: DataFrame with 'der' column
    
    Returns:
        Fairness index in range [0, 1]
    """
    if df.empty or 'der' not in df.columns:
        return 0.0
    
    x = df['der'].values
    n = len(x)
    
    if n == 0:
        return 0.0
    
    sum_x = np.sum(x)
    sum_x2 = np.sum(x ** 2)
    
    if sum_x2 == 0:
        return 1.0  # All zeros is "fair"
    
    return (sum_x ** 2) / (n * sum_x2)


def compute_collision_probability(d1: float, d2: float,
                                   sf: int,
                                   duty_cycle: float = 0.01,
                                   n_devices: int = 2) -> float:
    """
    Estimate collision probability for given configuration.
    
    Simple ALOHA-based model: P_collision = 1 - e^(-2 * G)
    where G = n * duty_cycle * vulnerability_window / period
    
    Args:
        d1: ED1 distance [m]
        d2: ED2 distance [m]
        sf: Spreading factor
        duty_cycle: Transmission duty cycle
        n_devices: Number of competing devices
    
    Returns:
        Estimated collision probability [0, 1]
    """
    # Simplified model
    from ..config import TOA_MS
    
    if sf not in TOA_MS:
        return 0.0
    
    toa_s = TOA_MS[sf] / 1000.0
    
    # Vulnerability window = 2 * ToA
    vuln_window = 2.0 * toa_s
    
    # Traffic intensity
    g = n_devices * duty_cycle * vuln_window
    
    # Pure ALOHA collision probability
    p_collision = 1.0 - math.exp(-2.0 * g)
    
    return p_collision


def compute_outcome_statistics(df: pd.DataFrame) -> Dict:
    """
    Compute statistics for each outcome category.
    
    Args:
        df: DataFrame with 'outcome' column
    
    Returns:
        Dict with per-outcome statistics
    """
    if df.empty or 'outcome' not in df.columns:
        return {}
    
    result = {
        'total_runs': len(df),
        'outcomes': {},
    }
    
    for outcome, group in df.groupby('outcome'):
        result['outcomes'][outcome] = {
            'count': len(group),
            'percentage': 100.0 * len(group) / len(df),
            'avg_der': float(group['der'].mean()) if 'der' in group.columns else None,
            'avg_delta_rssi': float(group['delta_rssi_predicted'].mean()) 
                if 'delta_rssi_predicted' in group.columns else None,
        }
    
    return result
