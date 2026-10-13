"""
Capture effect metrics for Scenario 3.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional


def compute_capture_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute capture effect metrics.
    
    Adds:
        - delta_rssi: RSSI difference (ED1 - ED2)
        - dominant: which ED has stronger signal
        - capture_margin: how much above threshold
        - orthogonal: whether SFs are different
    """
    df = df.copy()

    # RSSI / ΔRSSI are computed by the loader using the *configured* path-loss
    # model (config.compute_path_loss), and that ΔRSSI already drives the
    # `outcome` classification. Do NOT recompute it here with a hardcoded
    # formula — that previously OVERWROTE the loader's values, so the ΔRSSI
    # histogram and the outcome labels were derived from two different path-loss
    # models. Only fill these columns when the loader did not provide them, and
    # then use the same configured model for consistency. (Mirrors FLoRa's
    # metrics/capture.py, which never overwrites delta_rssi.)
    from ...config import compute_path_loss

    def rssi(tp, d):
        if d <= 0:
            return -np.inf
        return tp - compute_path_loss(d)

    if 'delta_rssi' not in df.columns and all(c in df.columns for c in ['tp1', 'd1', 'tp2', 'd2']):
        df['rssi1'] = df.apply(lambda r: rssi(r['tp1'], r['d1']), axis=1)
        df['rssi2'] = df.apply(lambda r: rssi(r['tp2'], r['d2']), axis=1)
        df['delta_rssi'] = df['rssi1'] - df['rssi2']
    
    # SF comparison
    if 'sf1' in df.columns and 'sf2' in df.columns:
        df['same_sf'] = df['sf1'] == df['sf2']
        df['orthogonal'] = ~df['same_sf']
    
    # Dominant ED
    if 'delta_rssi' in df.columns:
        df['dominant'] = np.where(
            df['delta_rssi'] > 0, 'ED1',
            np.where(df['delta_rssi'] < 0, 'ED2', 'TIE')
        )
        
        # Capture margin (how far above 6dB threshold)
        df['capture_margin'] = df['delta_rssi'].abs() - 6.0
    
    return df


def compute_dominance(df: pd.DataFrame, threshold_db: float = 6.0) -> Dict:
    """
    Compute dominance statistics.
    
    Returns:
        Dict with dominance breakdown and effectiveness
    """
    if df.empty or 'delta_rssi' not in df.columns:
        return {}
    
    # Count by dominance
    ed1_dominant = df[df['delta_rssi'] >= threshold_db]
    ed2_dominant = df[df['delta_rssi'] <= -threshold_db]
    tie_zone = df[(df['delta_rssi'] > -threshold_db) & (df['delta_rssi'] < threshold_db)]
    
    # Check if dominant ED actually won (received packets)
    ed1_dominant_won = ed1_dominant[ed1_dominant['received'] > 0]
    ed2_dominant_won = ed2_dominant[ed2_dominant['received'] > 0]
    
    return {
        'threshold_db': threshold_db,
        'ed1_dominant_cases': len(ed1_dominant),
        'ed1_dominant_won': len(ed1_dominant_won),
        'ed1_capture_rate': len(ed1_dominant_won) / len(ed1_dominant) * 100 if len(ed1_dominant) > 0 else 0,
        'ed2_dominant_cases': len(ed2_dominant),
        'ed2_dominant_won': len(ed2_dominant_won),
        'ed2_capture_rate': len(ed2_dominant_won) / len(ed2_dominant) * 100 if len(ed2_dominant) > 0 else 0,
        'tie_zone_cases': len(tie_zone),
        'tie_zone_lost': len(tie_zone[tie_zone['received'] == 0]),
    }


def compute_orthogonality_gain(df: pd.DataFrame) -> Dict:
    """
    Compute the benefit of using different SFs.
    
    Compares DER when SFs are same vs different.
    """
    if 'same_sf' not in df.columns:
        return {}
    
    same_sf = df[df['same_sf']]
    diff_sf = df[~df['same_sf']]
    
    same_sf_der = same_sf['der'].mean() if len(same_sf) > 0 else 0
    diff_sf_der = diff_sf['der'].mean() if len(diff_sf) > 0 else 0
    
    return {
        'same_sf_cases': len(same_sf),
        'same_sf_avg_der': same_sf_der,
        'diff_sf_cases': len(diff_sf),
        'diff_sf_avg_der': diff_sf_der,
        'orthogonality_gain': diff_sf_der - same_sf_der,
        'relative_improvement': (diff_sf_der - same_sf_der) / same_sf_der * 100 if same_sf_der > 0 else 0,
    }


def find_optimal_tp_difference(df: pd.DataFrame, target_der: float = 0.9) -> Dict:
    """
    Find optimal TP difference for desired DER.
    
    Args:
        df: DataFrame with capture data
        target_der: Target delivery rate (default 0.9)
    
    Returns:
        Dict with optimal configurations
    """
    if df.empty or 'tp1' not in df.columns:
        return {}
    
    # Group by TP difference
    if 'tp2' in df.columns:
        df = df.copy()
        df['tp_diff'] = df['tp1'] - df['tp2']
        
        results = []
        for tp_diff in sorted(df['tp_diff'].unique()):
            subset = df[df['tp_diff'] == tp_diff]
            avg_der = subset['der'].mean()
            results.append({
                'tp_diff': tp_diff,
                'avg_der': avg_der,
                'meets_target': avg_der >= target_der,
                'samples': len(subset),
            })
        
        # Find minimum TP difference that meets target
        meeting_target = [r for r in results if r['meets_target']]
        
        return {
            'target_der': target_der,
            'results_by_tp_diff': results,
            'optimal_tp_diff': min(meeting_target, key=lambda x: abs(x['tp_diff']))['tp_diff'] if meeting_target else None,
        }
    
    return {}


def compute_capture_threshold_empirical(df: pd.DataFrame) -> Dict:
    """
    Estimate capture threshold from empirical data.
    
    Looks for the minimum |ΔRSSI| where capture occurred.
    """
    if df.empty or 'delta_rssi' not in df.columns:
        return {'threshold': 6.0, 'source': 'default'}
    
    # Only consider same-SF cases (capture only matters when SF same)
    if 'same_sf' in df.columns:
        same_sf_data = df[df['same_sf']]
    else:
        same_sf_data = df
    
    if same_sf_data.empty:
        return {'threshold': 6.0, 'source': 'no_same_sf_data'}
    
    # Find cases where capture succeeded (some packets received despite collision)
    captured = same_sf_data[same_sf_data['received'] > 0]
    lost = same_sf_data[same_sf_data['received'] == 0]
    
    if captured.empty:
        return {'threshold': 6.0, 'source': 'no_captures'}
    
    # Minimum |ΔRSSI| where capture worked
    min_delta_captured = captured['delta_rssi'].abs().min()
    
    # Maximum |ΔRSSI| where collision still occurred (no capture)
    max_delta_lost = lost['delta_rssi'].abs().max() if not lost.empty else 0
    
    # Estimated threshold is somewhere between these
    estimated = (min_delta_captured + max_delta_lost) / 2 if max_delta_lost > 0 else min_delta_captured
    
    return {
        'threshold': estimated,
        'source': 'empirical',
        'min_delta_captured': min_delta_captured,
        'max_delta_lost': max_delta_lost,
        'confidence': 'high' if max_delta_lost > 0 else 'medium',
        'samples_captured': len(captured),
        'samples_lost': len(lost),
    }


def create_dominance_map_data(df: pd.DataFrame, threshold_db: float = 6.0) -> pd.DataFrame:
    """
    Create data for dominance zone visualization.
    
    Returns DataFrame with (d1, d2, dominant, outcome) for plotting.
    """
    if df.empty:
        return pd.DataFrame()
    
    result = df[['d1', 'd2', 'delta_rssi', 'received', 'sent']].copy()
    
    # Classify dominance
    result['zone'] = np.where(
        result['delta_rssi'] >= threshold_db, 'ED1_ZONE',
        np.where(result['delta_rssi'] <= -threshold_db, 'ED2_ZONE', 'COLLISION_ZONE')
    )
    
    # Actual outcome
    result['outcome'] = np.where(
        result['received'] == 0, 'LOST',
        np.where(result['received'] == result['sent'], 'ALL_OK', 'PARTIAL')
    )
    
    return result
