"""
FLoRa Analysis - CSV Export
===========================
Functions for exporting analysis results to CSV files.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


def export_summary_csv(
    df: pd.DataFrame,
    output_path: Path,
    group_by: str = 'sf',
    metrics: Optional[List[str]] = None,
) -> Path:
    """
    Export summary statistics grouped by specified column.

    Parameters
    ----------
    df : DataFrame
        Data to summarize
    output_path : Path
        Output file path
    group_by : str
        Column to group by: 'sf', 'tp', 'distance', 'model'
    metrics : list, optional
        Metrics to include. Defaults to common metrics.

    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        logger.warning("export_summary_csv: DataFrame is empty, skipping %s", output_path)
        print(f"[WARN] export_summary_csv: DataFrame is empty, skipping {output_path}")
        return output_path
    if group_by not in df.columns:
        logger.warning(
            "export_summary_csv: column '%s' not in df (columns: %s), skipping %s",
            group_by, list(df.columns), output_path,
        )
        print(f"[WARN] export_summary_csv: column '{group_by}' not in df (columns: {list(df.columns)}), skipping {output_path}")
        return output_path
    
    # Default metrics to summarize
    if metrics is None:
        metrics = ['der', 'plr', 'received', 'sent', 'rssi_dbm', 'snr_db', 'fec_recovered']
    
    # Filter to metrics that exist
    available_metrics = [m for m in metrics if m in df.columns]
    
    if not available_metrics:
        # Just save raw groupby counts
        summary = df.groupby(group_by).size().reset_index(name='count')
    else:
        # Compute summary statistics
        agg_funcs = {
            m: ['mean', 'std', 'min', 'max', 'count']
            for m in available_metrics
        }
        summary = df.groupby(group_by).agg(agg_funcs)
        summary.columns = ['_'.join(col).strip() for col in summary.columns.values]
        summary = summary.reset_index()
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_path, index=False)
    
    return output_path


def export_detailed_csv(
    df: pd.DataFrame,
    output_path: Path,
    sort_by: Optional[List[str]] = None,
) -> Path:
    """
    Export full detailed data to CSV.
    
    Parameters
    ----------
    df : DataFrame
        Full data to export
    output_path : Path
        Output file path
    sort_by : list, optional
        Columns to sort by. Defaults to ['model', 'distance', 'sf', 'tp']
    
    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        logger.warning("export_detailed_csv: DataFrame is empty, skipping %s", output_path)
        print(f"[WARN] export_detailed_csv: DataFrame is empty, skipping {output_path}")
        return output_path

    if sort_by is None:
        sort_by = ['model', 'distance', 'sf', 'tp']
    
    # Filter to columns that exist
    sort_cols = [c for c in sort_by if c in df.columns]
    
    if sort_cols:
        df_sorted = df.sort_values(sort_cols)
    else:
        df_sorted = df
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_sorted.to_csv(output_path, index=False)
    
    return output_path


def export_sf_distance_table(
    df: pd.DataFrame,
    output_path: Path,
    metric: str = 'received',
    tp_filter: Optional[int] = None,
    include_best_sf: bool = True,
) -> Path:
    """
    Export SF vs Distance pivot table.
    
    Parameters
    ----------
    df : DataFrame
        Data with 'sf', 'distance', and metric columns
    output_path : Path
        Output file path
    metric : str
        Metric to pivot: 'received', 'der', 'rssi_dbm', etc.
    tp_filter : int, optional
        Filter to specific transmit power
    include_best_sf : bool
        If True, add 'Best SF' column
    
    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        return output_path
    
    required_cols = ['sf', 'distance']
    if not all(c in df.columns for c in required_cols) or metric not in df.columns:
        return output_path
    
    dff = df.copy()
    
    # Apply TP filter if provided
    if tp_filter is not None and 'tp' in dff.columns:
        dff = dff[dff['tp'] == tp_filter]
    
    if dff.empty:
        return output_path
    
    # Create pivot table
    pivot = dff.pivot_table(
        values=metric,
        index='distance',
        columns='sf',
        aggfunc='sum' if metric == 'received' else 'mean',
        fill_value=0,
    )
    
    # Rename columns to SF7, SF8, etc.
    pivot.columns = [f'SF{int(c)}' for c in pivot.columns]
    
    # Add Best SF column
    if include_best_sf:
        sf_cols = [c for c in pivot.columns if c.startswith('SF')]
        
        def get_best_sf(row):
            vals = row[sf_cols]
            if vals.max() == 0:
                return 'None'
            return vals.idxmax()
        
        pivot['Best_SF'] = pivot.apply(get_best_sf, axis=1)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pivot.to_csv(output_path)
    
    return output_path


def export_max_range_table(
    df: pd.DataFrame,
    output_path: Path,
    der_threshold: float = 0.9,
    group_by_tp: bool = True,
) -> Path:
    """
    Export maximum range table at DER threshold.
    
    Parameters
    ----------
    df : DataFrame
        Data with 'sf', 'distance', 'der', and optionally 'tp' columns
    output_path : Path
        Output file path
    der_threshold : float
        Minimum DER to consider distance reachable
    group_by_tp : bool
        If True and 'tp' in columns, create separate rows for each TP
    
    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        return output_path
    
    required_cols = ['sf', 'distance', 'der']
    if not all(c in df.columns for c in required_cols):
        return output_path
    
    results = []
    
    if group_by_tp and 'tp' in df.columns:
        group_keys = df.groupby(['sf', 'tp']).groups.keys()
        
        for sf, tp in group_keys:
            subset = df[(df['sf'] == sf) & (df['tp'] == tp) & (df['der'] >= der_threshold)]
            
            if subset.empty:
                max_dist = 0
            else:
                max_dist = subset['distance'].max()
            
            results.append({
                'SF': int(sf),
                'TP_dBm': int(tp),
                'Max_Distance_m': max_dist,
                'DER_Threshold': der_threshold,
            })
    else:
        for sf in sorted(df['sf'].dropna().unique()):
            subset = df[(df['sf'] == sf) & (df['der'] >= der_threshold)]
            
            if subset.empty:
                max_dist = 0
            else:
                max_dist = subset['distance'].max()
            
            results.append({
                'SF': int(sf),
                'Max_Distance_m': max_dist,
                'DER_Threshold': der_threshold,
            })
    
    result_df = pd.DataFrame(results)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result_df.to_csv(output_path, index=False)
    
    return output_path


def export_collision_summary(
    df: pd.DataFrame,
    output_path: Path,
    ed2_distance: Optional[float] = None,
) -> Path:
    """
    Export collision scenario summary.
    
    Parameters
    ----------
    df : DataFrame
        Collision data with columns like d1, d2, sf, tp, outcome, collision_rate, etc.
    output_path : Path
        Output file path
    ed2_distance : float, optional
        ED2 distance for context in output
    
    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        return output_path
    
    # Compute outcome statistics if 'outcome' column exists
    if 'outcome' not in df.columns:
        df.to_csv(output_path, index=False)
        return output_path
    
    outcome_stats = df['outcome'].value_counts().reset_index()
    outcome_stats.columns = ['outcome', 'count']
    outcome_stats['percentage'] = outcome_stats['count'] / outcome_stats['count'].sum() * 100
    
    # Add collision metrics if available
    summary_rows = []
    
    for sf in sorted(df['sf'].dropna().unique()) if 'sf' in df.columns else [None]:
        for tp in sorted(df['tp'].dropna().unique()) if 'tp' in df.columns else [None]:
            mask = pd.Series(True, index=df.index)
            
            if sf is not None:
                mask &= df['sf'] == sf
            if tp is not None:
                mask &= df['tp'] == tp
            
            subset = df[mask]
            
            if subset.empty:
                continue
            
            row = {
                'SF': int(sf) if sf is not None else 'All',
                'TP_dBm': int(tp) if tp is not None else 'All',
                'Count': len(subset),
            }
            
            if 'collision_rate' in subset.columns:
                row['Avg_Collision_Rate'] = subset['collision_rate'].mean()
            
            if 'der' in subset.columns:
                row['Avg_DER'] = subset['der'].mean()
            
            # Outcome breakdown
            for outcome in subset['outcome'].unique():
                key = f'{outcome}_Count'
                row[key] = (subset['outcome'] == outcome).sum()
            
            summary_rows.append(row)
    
    summary_df = pd.DataFrame(summary_rows)
    
    # Add ED2 distance as metadata column if provided
    if ed2_distance is not None:
        summary_df['ED2_Distance_m'] = ed2_distance
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(output_path, index=False)
    
    return output_path


def export_capture_summary(
    df: pd.DataFrame,
    output_path: Path,
) -> Path:
    """
    Export capture effect scenario summary.
    
    Parameters
    ----------
    df : DataFrame
        Capture data with columns like d1, d2, sf1, sf2, tp1, tp2, delta_rssi, dominant, etc.
    output_path : Path
        Output file path
    
    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        return output_path
    
    summary_rows = []
    
    # Group by SF combination if available
    if 'sf1' in df.columns and 'sf2' in df.columns:
        for (sf1, sf2), group in df.groupby(['sf1', 'sf2']):
            row = {
                'SF1': int(sf1),
                'SF2': int(sf2),
                'Same_SF': sf1 == sf2,
                'Count': len(group),
            }
            
            if 'delta_rssi' in group.columns:
                row['Avg_Delta_RSSI_dB'] = group['delta_rssi'].mean()
                row['Std_Delta_RSSI_dB'] = group['delta_rssi'].std()
            
            if 'capture_rate' in group.columns:
                row['Avg_Capture_Rate'] = group['capture_rate'].mean()
            
            if 'dominant' in group.columns:
                for dom in ['ED1', 'ED2', 'TIE']:
                    row[f'{dom}_Count'] = (group['dominant'] == dom).sum()
            
            if 'der' in group.columns:
                row['Avg_DER'] = group['der'].mean()
            
            summary_rows.append(row)
    
    else:
        # Single summary row
        row = {'Count': len(df)}
        
        if 'delta_rssi' in df.columns:
            row['Avg_Delta_RSSI_dB'] = df['delta_rssi'].mean()
        
        if 'capture_rate' in df.columns:
            row['Avg_Capture_Rate'] = df['capture_rate'].mean()
        
        if 'dominant' in df.columns:
            for dom in df['dominant'].unique():
                row[f'{dom}_Count'] = (df['dominant'] == dom).sum()
        
        summary_rows.append(row)
    
    summary_df = pd.DataFrame(summary_rows)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(output_path, index=False)
    
    return output_path


def export_rssi_snr_table(
    df: pd.DataFrame,
    output_path: Path,
    group_by: List[str] = ['model', 'distance', 'sf', 'tp'],
) -> Path:
    """
    Export RSSI and SNR statistics table.
    
    Parameters
    ----------
    df : DataFrame
        Data with rssi_dbm and/or snr_db columns
    output_path : Path
        Output file path
    group_by : list
        Columns to group by
    
    Returns
    -------
    Path
        Path to the created CSV file
    """
    if df.empty:
        return output_path
    
    group_cols = [c for c in group_by if c in df.columns]
    
    if not group_cols:
        df.to_csv(output_path, index=False)
        return output_path
    
    agg_dict = {}
    
    if 'rssi_dbm' in df.columns:
        agg_dict['rssi_dbm'] = ['mean', 'std', 'min', 'max']
    
    if 'snr_db' in df.columns:
        agg_dict['snr_db'] = ['mean', 'std', 'min', 'max']
    
    if 'received' in df.columns:
        agg_dict['received'] = 'sum'
    
    if 'der' in df.columns:
        agg_dict['der'] = 'mean'
    
    if not agg_dict:
        return output_path
    
    summary = df.groupby(group_cols).agg(agg_dict)
    summary.columns = ['_'.join(col).strip() if isinstance(col, tuple) else col 
                       for col in summary.columns.values]
    summary = summary.reset_index()
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_path, index=False)
    
    return output_path
