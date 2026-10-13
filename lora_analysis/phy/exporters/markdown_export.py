"""
Markdown report export functions.
"""

import pandas as pd
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime


def export_markdown_report(df: pd.DataFrame, output_path: Path,
                           scenario: str = "base",
                           metadata: Optional[Dict] = None) -> Path:
    """
    Export analysis results as Markdown report.
    
    Args:
        df: DataFrame with analysis data
        output_path: Where to save .md file
        scenario: Scenario name (base, collision, capture)
        metadata: Optional dict with additional info
    
    Returns:
        Path to saved file
    """
    lines = []
    
    # Header
    lines.append(f"# LoRaWAN Analysis Report")
    lines.append(f"")
    lines.append(f"**Scenario:** {scenario.title()}")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"")
    
    if metadata:
        lines.append("## Configuration")
        lines.append("")
        for key, value in metadata.items():
            lines.append(f"- **{key}:** {value}")
        lines.append("")
    
    # Summary statistics
    lines.append("## Summary Statistics")
    lines.append("")
    
    if not df.empty:
        lines.append(f"- **Total configurations:** {len(df)}")
        lines.append(f"- **SF range:** {df['sf'].min()} - {df['sf'].max()}")
        if 'tp' in df.columns:
            lines.append(f"- **TP range:** {df['tp'].min()} - {df['tp'].max()} dBm")
        if 'distance' in df.columns:
            lines.append(f"- **Distance range:** {df['distance'].min()} - {df['distance'].max()} m")
        if 'sent' in df.columns:
            lines.append(f"- **Total packets sent:** {df['sent'].sum():,}")
        if 'received' in df.columns:
            lines.append(f"- **Total packets received:** {df['received'].sum():,}")
        if 'der' in df.columns:
            lines.append(f"- **Average DER:** {df['der'].mean():.2%}")
    lines.append("")
    
    # Per-SF table
    if 'sf' in df.columns:
        lines.append("## Performance by Spreading Factor")
        lines.append("")
        lines.append("| SF | Avg DER | Avg PLR | Total Sent | Total Received |")
        lines.append("|:--:|:------:|:------:|:----------:|:--------------:|")
        
        for sf in sorted(df['sf'].unique()):
            sf_data = df[df['sf'] == sf]
            avg_der = sf_data['der'].mean() if 'der' in sf_data.columns else 0
            avg_plr = sf_data['plr'].mean() if 'plr' in sf_data.columns else 0
            total_sent = sf_data['sent'].sum() if 'sent' in sf_data.columns else 0
            total_recv = sf_data['received'].sum() if 'received' in sf_data.columns else 0
            
            lines.append(f"| SF{sf} | {avg_der:.2%} | {avg_plr:.1f}% | {total_sent:,} | {total_recv:,} |")
        lines.append("")
    
    # Collision-specific section
    if scenario == "collision" and 'outcome' in df.columns:
        lines.append("## Collision Analysis")
        lines.append("")
        
        outcome_counts = df['outcome'].value_counts()
        total = outcome_counts.sum()
        
        lines.append("| Outcome | Count | Percentage |")
        lines.append("|:--------|------:|-----------:|")
        for outcome, count in outcome_counts.items():
            lines.append(f"| {outcome} | {count:,} | {count/total:.1%} |")
        lines.append("")
        
        if 'collision_rate' in df.columns:
            lines.append(f"**Average collision rate:** {df['collision_rate'].mean():.1f}%")
        if 'capture_rate' in df.columns:
            lines.append(f"**Average capture rate:** {df['capture_rate'].mean():.1f}%")
        lines.append("")
    
    # Capture-specific section
    if scenario == "capture" and 'delta_rssi' in df.columns:
        lines.append("## Capture Effect Analysis")
        lines.append("")
        lines.append(f"**ΔRSSI range:** {df['delta_rssi'].min():.1f} to {df['delta_rssi'].max():.1f} dB")
        
        if 'dominant' in df.columns:
            dom_counts = df['dominant'].value_counts()
            lines.append("")
            lines.append("**Dominance breakdown:**")
            for dom, count in dom_counts.items():
                lines.append(f"- {dom}: {count} ({count/len(df):.1%})")
        lines.append("")
    
    # Max range table
    if 'distance' in df.columns and 'der' in df.columns:
        lines.append("## Maximum Range (DER ≥ 90%)")
        lines.append("")
        lines.append("| SF | Max Range (m) |")
        lines.append("|:--:|-------------:|")
        
        for sf in sorted(df['sf'].unique()):
            sf_data = df[(df['sf'] == sf) & (df['der'] >= 0.9)]
            max_range = sf_data['distance'].max() if len(sf_data) > 0 else 0
            lines.append(f"| SF{sf} | {max_range:,} |")
        lines.append("")
    
    # Write file
    content = "\n".join(lines)
    output_path.write_text(content, encoding='utf-8')
    
    return output_path
