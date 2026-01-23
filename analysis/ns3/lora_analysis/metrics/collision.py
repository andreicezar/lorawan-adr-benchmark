"""
Collision-specific metrics for Scenario 2.
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional


def compute_collision_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute collision-specific metrics.
    
    Adds:
        - collision_rate: % of packets lost to collision
        - survival_rate: % of packets that survived collision
        - delta_rssi: predicted RSSI difference
        - outcome: classification (BOTH_LOST, ED1_WIN, ED2_WIN)
    """
    df = df.copy()
    
    # Total collisions (if not already computed)
    if 'total_collisions' not in df.columns:
        col_int = df.get('collisions_interfered', 0)
        col_norx = df.get('collisions_no_rx', 0)
        df['total_collisions'] = col_int + col_norx
    
    # Collision rate
    df['collision_rate'] = np.where(
        df['sent'] > 0,
        df['total_collisions'] / df['sent'] * 100,
        0
    )
    
    # Survival rate (packets that made it despite potential collision)
    df['survival_rate'] = np.where(
        df['sent'] > 0,
        df['received'] / df['sent'] * 100,
        0
    )
    
    # Delta RSSI (if d1 and d2 available)
    if 'd1' in df.columns and 'd2' in df.columns:
        # For same TP: ΔRSSI = 20.8 * log10(d2/d1)
        df['delta_rssi'] = np.where(
            df['d1'] > 0,
            20.8 * np.log10(df['d2'] / df['d1']),
            0
        )
        
        # Distance ratio
        df['distance_ratio'] = np.where(
            df['d1'] > 0,
            df['d2'] / df['d1'],
            1
        )
    
    return df


def compute_capture_efficiency(df: pd.DataFrame, threshold_db: float = 6.0) -> Dict:
    """
    Compute capture effect efficiency metrics.
    
    Args:
        df: DataFrame with collision data
        threshold_db: RSSI threshold for capture
    
    Returns:
        Dict with capture efficiency statistics
    """
    if df.empty:
        return {}
    
    total_sent = df['sent'].sum()
    total_received = df['received'].sum()
    total_collisions = df['total_collisions'].sum() if 'total_collisions' in df.columns else 0
    
    # Cases where capture should have worked (|ΔRSSI| >= threshold)
    if 'delta_rssi' in df.columns:
        capture_expected = df[df['delta_rssi'].abs() >= threshold_db]
        capture_failed = capture_expected[capture_expected['received'] == 0]
        
        # Cases in collision zone (|ΔRSSI| < threshold)
        collision_zone = df[df['delta_rssi'].abs() < threshold_db]
        
        return {
            'total_sent': total_sent,
            'total_received': total_received,
            'total_collisions': total_collisions,
            'overall_der': total_received / total_sent if total_sent > 0 else 0,
            'capture_expected_cases': len(capture_expected),
            'capture_worked_cases': len(capture_expected) - len(capture_failed),
            'capture_efficiency': (len(capture_expected) - len(capture_failed)) / len(capture_expected) * 100 if len(capture_expected) > 0 else 0,
            'collision_zone_cases': len(collision_zone),
            'collision_zone_lost': len(collision_zone[collision_zone['received'] == 0]),
        }
    
    return {
        'total_sent': total_sent,
        'total_received': total_received,
        'total_collisions': total_collisions,
        'overall_der': total_received / total_sent if total_sent > 0 else 0,
    }


def find_collision_boundaries(d2: float, threshold_db: float = 6.0) -> Dict:
    """
    Find the collision zone boundaries for a fixed ED2 distance.
    
    Args:
        d2: Fixed distance of ED2
        threshold_db: Capture threshold in dB
    
    Returns:
        Dict with zone boundaries
    """
    # ΔRSSI = 20.8 * log10(d2/d1)
    # For ED1 to win: ΔRSSI >= threshold -> d2/d1 >= 10^(threshold/20.8)
    # For ED2 to win: ΔRSSI <= -threshold -> d2/d1 <= 10^(-threshold/20.8)
    
    ratio_ed1_wins = 10 ** (threshold_db / 20.8)
    ratio_ed2_wins = 10 ** (-threshold_db / 20.8)
    
    d1_ed1_capture_max = d2 / ratio_ed1_wins  # ED1 wins when closer than this
    d1_ed2_capture_min = d2 / ratio_ed2_wins  # ED2 wins when ED1 farther than this
    
    return {
        'd2': d2,
        'threshold_db': threshold_db,
        'ed1_wins_zone': (0, d1_ed1_capture_max),
        'collision_zone': (d1_ed1_capture_max, d1_ed2_capture_min),
        'ed2_wins_zone': (d1_ed2_capture_min, float('inf')),
        'collision_zone_width_m': d1_ed2_capture_min - d1_ed1_capture_max,
    }


def classify_by_outcome(df: pd.DataFrame, threshold_db: float = 6.0) -> pd.DataFrame:
    """
    Classify each row by collision outcome.
    
    Adds 'outcome' column with values:
        - BOTH_LOST: Both packets lost (destructive collision)
        - ED1_WIN: ED1 captured (ED1 was stronger)
        - ED2_WIN: ED2 captured (ED2 was stronger)
        - AMBIGUOUS: Can't determine (partial reception)
    """
    df = df.copy()
    
    if 'delta_rssi' not in df.columns:
        df['outcome'] = 'UNKNOWN'
        return df
    
    def classify(row):
        delta = row['delta_rssi']
        received = row['received']
        sent = row['sent']
        
        if received == 0:
            return 'BOTH_LOST'
        elif received == sent:
            return 'BOTH_OK'  # Shouldn't happen with sync TX
        elif delta >= threshold_db:
            return 'ED1_WIN'
        elif delta <= -threshold_db:
            return 'ED2_WIN'
        else:
            return 'AMBIGUOUS'
    
    df['outcome'] = df.apply(classify, axis=1)
    
    return df


def compute_fairness_index(df: pd.DataFrame) -> float:
    """
    Compute Jain's fairness index for packet delivery.
    
    Fairness = (sum(x_i))^2 / (n * sum(x_i^2))
    
    Where x_i is the DER for each ED.
    
    Range: [0, 1] where 1 = perfectly fair
    """
    if 'der' not in df.columns or df.empty:
        return 0.0
    
    # Group by ED if possible
    ders = df.groupby('d1')['der'].mean() if 'd1' in df.columns else df['der']
    
    n = len(ders)
    if n == 0:
        return 0.0
    
    sum_x = ders.sum()
    sum_x2 = (ders ** 2).sum()
    
    if sum_x2 == 0:
        return 1.0
    
    return (sum_x ** 2) / (n * sum_x2)
