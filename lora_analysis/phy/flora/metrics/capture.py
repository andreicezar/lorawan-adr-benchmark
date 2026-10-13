"""
lora_analysis/phy/flora/metrics/capture.py

Capture effect metrics for FLoRa analysis.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import CAPTURE_THRESHOLD_DB, PATH_LOSS_EXPONENT


def compute_capture_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add capture-specific metrics to DataFrame.
    
    Args:
        df: DataFrame with capture scenario data
    
    Returns:
        DataFrame with added columns:
        - capture_margin: |ΔRSSI| - threshold
        - same_sf: Boolean if SF1 == SF2
        - orthogonal: Boolean if SF1 != SF2
    """
    df = df.copy()
    
    # Capture margin
    if 'delta_rssi' in df.columns:
        df['capture_margin'] = abs(df['delta_rssi']) - CAPTURE_THRESHOLD_DB
    
    # SF relationship
    if 'sf1' in df.columns and 'sf2' in df.columns:
        df['same_sf'] = df['sf1'] == df['sf2']
        df['orthogonal'] = df['sf1'] != df['sf2']
    
    # TP relationship
    if 'tp1' in df.columns and 'tp2' in df.columns:
        df['delta_tp'] = df['tp1'] - df['tp2']
    
    return df


def compute_dominance(df: pd.DataFrame,
                      threshold_db: float = CAPTURE_THRESHOLD_DB) -> Dict:
    """Compute dominance breakdown.

    Parity rule:
      - Dominance is defined by the sign of ΔRSSI (ED1 stronger vs ED2 stronger).
      - The capture *zone* is still useful (|ΔRSSI| >= threshold), but it should not be used to
        redefine dominance as "TIE".

    Returns keys compatible with older reports, plus extra breakdowns.
    """
    if df.empty or 'delta_rssi' not in df.columns:
        return {}

    total = len(df)
    delta = df['delta_rssi']

    ed1_dom = df[delta > 0]
    ed2_dom = df[delta < 0]
    tie = df[delta == 0]

    capture_zone = df[abs(delta) >= threshold_db]
    tie_zone = df[abs(delta) < threshold_db]

    return {
        'ed1_dominant_count': len(ed1_dom),
        'ed2_dominant_count': len(ed2_dom),
        'tie_zone_count': len(tie_zone),  # kept for backward compatibility (means |ΔRSSI| < threshold)
        'ed1_dominant_pct': 100.0 * len(ed1_dom) / total if total > 0 else 0.0,
        'ed2_dominant_pct': 100.0 * len(ed2_dom) / total if total > 0 else 0.0,
        'tie_zone_pct': 100.0 * len(tie_zone) / total if total > 0 else 0.0,
        'ed1_avg_der': float(ed1_dom['der'].mean()) if len(ed1_dom) > 0 else None,
        'ed2_avg_der': float(ed2_dom['der'].mean()) if len(ed2_dom) > 0 else None,
        'tie_zone_avg_der': float(tie_zone['der'].mean()) if len(tie_zone) > 0 else None,
        # Extra
        'exact_tie_count': len(tie),
        'capture_zone_count': len(capture_zone),
        'capture_zone_pct': 100.0 * len(capture_zone) / total if total > 0 else 0.0,
    }


def compute_orthogonality_gain(df: pd.DataFrame) -> Dict:
    """
    Compare DER when SFs are same vs different (orthogonal).
    
    Orthogonal SFs should have reduced collision impact due to
    spreading code orthogonality.
    
    Args:
        df: DataFrame with same_sf column and der
    
    Returns:
        Dict with orthogonality gain metrics
    """
    if df.empty:
        return {}
    
    # Check for same_sf column
    if 'same_sf' not in df.columns:
        if 'sf1' in df.columns and 'sf2' in df.columns:
            df = df.copy()
            df['same_sf'] = df['sf1'] == df['sf2']
        else:
            return {}
    
    same_sf = df[df['same_sf'] == True]
    diff_sf = df[df['same_sf'] == False]
    
    same_der = float(same_sf['der'].mean()) if len(same_sf) > 0 else None
    diff_der = float(diff_sf['der'].mean()) if len(diff_sf) > 0 else None
    
    gain = None
    if same_der is not None and diff_der is not None:
        gain = diff_der - same_der
    
    return {
        'same_sf_count': len(same_sf),
        'diff_sf_count': len(diff_sf),
        'same_sf_avg_der': same_der,
        'diff_sf_avg_der': diff_der,
        'orthogonality_gain': gain,
        'same_sf_std_der': float(same_sf['der'].std()) if len(same_sf) > 1 else None,
        'diff_sf_std_der': float(diff_sf['der'].std()) if len(diff_sf) > 1 else None,
    }


def find_optimal_tp_difference(df: pd.DataFrame, 
                                target_der: float = 0.9) -> Dict:
    """
    Find minimum TP difference needed to achieve target DER.
    
    Args:
        df: DataFrame with delta_tp and der columns
        target_der: Target DER threshold
    
    Returns:
        Dict with optimal TP difference
    """
    if df.empty or 'delta_tp' not in df.columns or 'der' not in df.columns:
        return {}
    
    # Group by delta_tp and compute avg DER
    grouped = df.groupby('delta_tp').agg({
        'der': 'mean',
        'delta_rssi': 'mean',
    }).reset_index()
    
    grouped = grouped.sort_values('delta_tp')
    
    # Find minimum delta_tp where DER >= target
    optimal_row = grouped[grouped['der'] >= target_der]
    
    if len(optimal_row) > 0:
        min_delta_tp = optimal_row['delta_tp'].iloc[0]
        achieved_der = optimal_row['der'].iloc[0]
    else:
        # Not achievable, find best
        best_idx = grouped['der'].idxmax()
        min_delta_tp = grouped.loc[best_idx, 'delta_tp']
        achieved_der = grouped.loc[best_idx, 'der']
    
    return {
        'target_der': target_der,
        'optimal_delta_tp': int(min_delta_tp),
        'achieved_der': float(achieved_der),
        'all_delta_tp_results': grouped.to_dict('records'),
    }


def compute_capture_threshold_empirical(df: pd.DataFrame) -> Dict:
    """
    Estimate capture threshold from actual simulation results.
    
    Finds the ΔRSSI value at which DER transitions from low to high,
    which indicates the empirical capture threshold.
    
    Args:
        df: DataFrame with delta_rssi and der columns
    
    Returns:
        Dict with empirical threshold estimate
    """
    if df.empty or 'delta_rssi' not in df.columns or 'der' not in df.columns:
        return {
            'estimated_threshold_db': CAPTURE_THRESHOLD_DB,
            'method': 'default',
            'confidence': 'none',
        }
    
    # Focus on same-SF scenarios for pure capture effect
    if 'same_sf' in df.columns:
        df_analysis = df[df['same_sf'] == True].copy()
    else:
        df_analysis = df.copy()
    
    if len(df_analysis) < 5:
        return {
            'estimated_threshold_db': CAPTURE_THRESHOLD_DB,
            'method': 'default',
            'confidence': 'low',
            'data_points': len(df_analysis),
        }
    
    # Sort by absolute delta_rssi
    df_analysis['abs_delta_rssi'] = abs(df_analysis['delta_rssi'])
    df_analysis = df_analysis.sort_values('abs_delta_rssi')
    
    # Find transition point (where DER goes from <0.5 to >0.5)
    prev_der = 0.0
    estimated_threshold = CAPTURE_THRESHOLD_DB
    
    for _, row in df_analysis.iterrows():
        if prev_der < 0.5 <= row['der']:
            estimated_threshold = row['abs_delta_rssi']
            break
        prev_der = row['der']
    
    # Alternative method: fit sigmoid and find inflection point
    # (simplified: use mean of ΔRSSI where DER ~0.5)
    mid_der = df_analysis[(df_analysis['der'] >= 0.4) & (df_analysis['der'] <= 0.6)]
    if len(mid_der) > 0:
        alt_threshold = float(mid_der['abs_delta_rssi'].mean())
    else:
        alt_threshold = estimated_threshold
    
    # Average both estimates
    final_threshold = (estimated_threshold + alt_threshold) / 2
    
    return {
        'estimated_threshold_db': final_threshold,
        'theoretical_threshold_db': CAPTURE_THRESHOLD_DB,
        'threshold_difference': final_threshold - CAPTURE_THRESHOLD_DB,
        'method': 'transition_point',
        'confidence': 'medium' if len(df_analysis) > 20 else 'low',
        'data_points': len(df_analysis),
    }


def compute_capture_zones(d2: float, sf2: int, tp2: int,
                          threshold_db: float = CAPTURE_THRESHOLD_DB,
                          exponent: float = PATH_LOSS_EXPONENT) -> Dict:
    """
    Compute spatial capture zones for ED1 at various configurations.
    
    Args:
        d2: ED2 distance [m]
        sf2: ED2 spreading factor
        tp2: ED2 transmit power [dBm]
        threshold_db: Capture threshold [dB]
        exponent: Path loss exponent
    
    Returns:
        Dict with zone boundaries for different ED1 TP values
    """
    zones = {}
    
    # For same TP
    factor = 10.0 ** (threshold_db / (10.0 * exponent))
    ed1_boundary_same_tp = d2 / factor
    ed2_boundary_same_tp = d2 * factor
    
    zones['same_tp'] = {
        'tp1': tp2,
        'ed1_capture_max_d1': ed1_boundary_same_tp,
        'collision_zone': (ed1_boundary_same_tp, ed2_boundary_same_tp),
        'ed2_capture_min_d1': ed2_boundary_same_tp,
    }
    
    # For different TP values
    for delta_tp in [-6, -3, 0, 3, 6]:
        tp1 = tp2 + delta_tp
        if tp1 < 0 or tp1 > 20:  # Reasonable TP range
            continue
        
        # ΔRSSI includes TP difference
        # ED1 wins when: TP1 - PL1 > TP2 - PL2 + threshold
        # => PL1 - PL2 < (TP1 - TP2) - threshold
        # => 10*n*log10(d1/d2) < delta_tp - threshold
        
        if delta_tp > threshold_db:
            # ED1 dominates everywhere up to some large distance
            ed1_boundary = d2 * (10.0 ** ((delta_tp - threshold_db) / (10.0 * exponent)))
        else:
            ed1_boundary = d2 / (10.0 ** ((threshold_db - delta_tp) / (10.0 * exponent)))
        
        if delta_tp < -threshold_db:
            ed2_boundary = d2 / (10.0 ** ((-delta_tp - threshold_db) / (10.0 * exponent)))
        else:
            ed2_boundary = d2 * (10.0 ** ((threshold_db + delta_tp) / (10.0 * exponent)))
        
        zones[f'tp1_{tp1}'] = {
            'tp1': tp1,
            'delta_tp': delta_tp,
            'ed1_capture_max_d1': ed1_boundary,
            'ed2_capture_min_d1': ed2_boundary,
        }
    
    return {
        'd2': d2,
        'sf2': sf2,
        'tp2': tp2,
        'threshold_db': threshold_db,
        'zones': zones,
    }


def compute_sf_orthogonality_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create matrix showing DER for each SF1 x SF2 combination.
    
    Args:
        df: DataFrame with sf1, sf2, and der columns
    
    Returns:
        Pivot table with SF1 as rows, SF2 as columns, DER as values
    """
    if df.empty or 'sf1' not in df.columns or 'sf2' not in df.columns:
        return pd.DataFrame()
    
    pivot = pd.pivot_table(
        df,
        values='der',
        index='sf1',
        columns='sf2',
        aggfunc='mean',
        fill_value=np.nan
    )
    
    return pivot
