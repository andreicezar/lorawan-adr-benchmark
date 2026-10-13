"""
CSV export functions.
"""

import pandas as pd
from pathlib import Path
from typing import Optional


def export_summary_csv(df: pd.DataFrame, output_path: Path,
                       group_by: str = 'sf') -> Path:
    """
    Export summary statistics to CSV.
    
    Args:
        df: DataFrame with analysis data
        output_path: Where to save CSV
        group_by: Column to group by ('sf', 'tp', 'distance')
    
    Returns:
        Path to saved file
    """
    if df.empty:
        return None
    
    # Standard aggregation columns
    agg_dict = {}
    
    if 'fec_recovered' in df.columns:
        agg_dict['fec_recovered'] = 'sum'
    
    if 'sent' in df.columns:
        agg_dict['sent'] = 'sum'
    if 'received' in df.columns:
        agg_dict['received'] = 'sum'
    if 'der' in df.columns:
        agg_dict['der'] = 'mean'
    if 'plr' in df.columns:
        agg_dict['plr'] = 'mean'
    if 'rssi_dbm' in df.columns:
        agg_dict['rssi_dbm'] = 'mean'
    if 'snr_db' in df.columns:
        agg_dict['snr_db'] = 'mean'
    
    # Collision/capture specific
    if 'collision_rate' in df.columns:
        agg_dict['collision_rate'] = 'mean'
    if 'capture_rate' in df.columns:
        agg_dict['capture_rate'] = 'mean'
    if 'delta_rssi' in df.columns:
        agg_dict['delta_rssi'] = 'mean'
    
    if not agg_dict:
        return None
    
    summary = df.groupby(group_by).agg(agg_dict).reset_index()
    
    # Round numeric columns
    for col in summary.select_dtypes(include=['float64']).columns:
        summary[col] = summary[col].round(3)
    
    summary.to_csv(output_path, index=False)
    return output_path


def export_detailed_csv(df: pd.DataFrame, output_path: Path) -> Path:
    """
    Export full detailed data to CSV.
    """
    if df.empty:
        return None
    
    # Remove internal columns
    export_df = df.drop(columns=[c for c in df.columns if c.startswith('__')], errors='ignore')
    
    # Round numeric columns
    for col in export_df.select_dtypes(include=['float64']).columns:
        export_df[col] = export_df[col].round(4)
    
    export_df.to_csv(output_path, index=False)
    return output_path


def export_sf_distance_table(df: pd.DataFrame, output_path: Path,
                             metric: str = 'received') -> Path:
    """
    Export SF x Distance pivot table.
    
    Creates table with distances as rows, SFs as columns.
    """
    if df.empty or 'distance' not in df.columns or 'sf' not in df.columns:
        return None
    
    if metric not in df.columns:
        metric = 'received' if 'received' in df.columns else 'der'
    
    pivot = df.pivot_table(
        values=metric,
        index='distance',
        columns='sf',
        aggfunc='sum' if metric in ['sent', 'received'] else 'mean',
        fill_value=0
    )
    
    # Ensure all SFs present
    for sf in range(7, 13):
        if sf not in pivot.columns:
            pivot[sf] = 0
    
    pivot = pivot[[sf for sf in range(7, 13)]].sort_index()
    
    # Rename columns
    pivot.columns = [f'SF{sf}' for sf in pivot.columns]
    
    # Add best SF column
    def find_best(row):
        vals = [row[f'SF{sf}'] for sf in range(7, 13)]
        max_val = max(vals)
        if max_val <= 0:
            return 'None'
        best_sf = 7 + vals.index(max_val)
        return f'SF{best_sf}'
    
    pivot['Best'] = pivot.apply(find_best, axis=1)
    
    pivot.to_csv(output_path)
    return output_path


def export_max_range_table(df: pd.DataFrame, output_path: Path,
                           der_threshold: float = 0.9) -> Path:
    """
    Export maximum range for each (SF, TP) combination.
    """
    if df.empty:
        return None
    
    results = []
    for sf in sorted(df['sf'].unique()):
        for tp in sorted(df['tp'].unique()):
            subset = df[(df['sf'] == sf) & (df['tp'] == tp)]
            good = subset[subset['der'] >= der_threshold]
            max_dist = int(good['distance'].max()) if len(good) > 0 else 0
            results.append({
                'SF': sf,
                'TP_dBm': tp,
                'Max_Range_m': max_dist,
                'Samples': len(subset),
            })
    
    result_df = pd.DataFrame(results)
    result_df.to_csv(output_path, index=False)
    return output_path


def export_collision_summary(df: pd.DataFrame, output_path: Path) -> Path:
    """
    Export collision-specific summary.
    """
    if df.empty or 'outcome' not in df.columns:
        return None
    
    # Outcome counts
    outcome_summary = df['outcome'].value_counts().reset_index()
    outcome_summary.columns = ['Outcome', 'Count']
    outcome_summary['Percentage'] = (outcome_summary['Count'] / outcome_summary['Count'].sum() * 100).round(2)
    
    # By distance if available
    if 'd1' in df.columns:
        dist_summary = df.groupby('d1').agg({
            'sent': 'sum',
            'received': 'sum',
            'collision_rate': 'mean' if 'collision_rate' in df.columns else 'first',
        }).reset_index()
        dist_summary['der'] = (dist_summary['received'] / dist_summary['sent']).round(4)
        
        # Combine
        with pd.ExcelWriter(output_path.with_suffix('.xlsx')) as writer:
            outcome_summary.to_excel(writer, sheet_name='Outcomes', index=False)
            dist_summary.to_excel(writer, sheet_name='By_Distance', index=False)
        
        return output_path.with_suffix('.xlsx')
    
    outcome_summary.to_csv(output_path, index=False)
    return output_path
