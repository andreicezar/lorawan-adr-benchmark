#!/usr/bin/env python3
"""
NS-3 LoRaWAN CSV Analyzer — Organized by TP folders with max tracking

Expected CSV header:
  distance,sf,tp,sent,received,plr,der[,z_ed]

Filename pattern (model detection):
  sim_model_<ModelName>_sf<SF>_tp<TP>_dist<D>.csv

Outputs (per model, per TP):
  <OUT>/<Model>/tp{tp}/sf_distance_heatmap.png
  <OUT>/<Model>/tp{tp}/sf_distance_lineplot.png
  <OUT>/<Model>/tp{tp}/sf_distance_table.csv
  <OUT>/<Model>/max_packets_evolution.png
  <OUT>/<Model>/max_distance_evolution.png
"""

from pathlib import Path
import argparse
from typing import List, Dict, Optional, DefaultDict
from collections import defaultdict
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re
import sys

# -------------------------
# Consistent color scheme (shared with FLoRa)
# -------------------------
FLO_PAL = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']  # SF7..SF12
FLO_MARKERS = ['o', 's', '^', 'D', 'v', 'p']  # SF7..SF12
FLO_CMAP = 'RdYlGn'  # heatmaps

# -------------------------
# Filename -> model parsing
# -------------------------
_MODEL_RX = re.compile(
    r"""(?ix)
        \b           # start at a word boundary
        sim_model_   # literal prefix
        (?P<model>.+?)  # capture model name (non-greedy)
        _sf\d+_tp\d+_dist\d+\.csv$   # rest of pattern
    """
)

def parse_model_from_filename(path: Path) -> Optional[str]:
    m = _MODEL_RX.search(path.name)
    return m.group("model") if m else None

# -------------------------
# File discovery & grouping
# -------------------------
def discover_csvs(inputs: List[str]) -> List[Path]:
    files: List[Path] = []
    for p in inputs:
        P = Path(p)
        if P.is_dir():
            files.extend(sorted(P.rglob("*.csv")))
        elif P.is_file() and P.suffix.lower() == ".csv":
            files.append(P)
        else:
            for g in sorted(Path(".").glob(p)):
                if g.is_file() and g.suffix.lower() == ".csv":
                    files.append(g)
    seen = set()
    unique = []
    for f in files:
        rf = f.resolve()
        if rf not in seen:
            unique.append(f)
            seen.add(rf)
    return unique

def group_files_by_model(files: List[Path]) -> Dict[str, List[Path]]:
    groups: DefaultDict[str, List[Path]] = defaultdict(list)
    for f in files:
        model = parse_model_from_filename(f)
        if model is None:
            print(f"[skip] File does not match pattern (no model detected): {f.name}", file=sys.stderr)
            continue
        groups[model].append(f)
    return dict(groups)

# -------------------------
# CSV loading
# -------------------------
def _to_int(x):
    try:
        return int(x)
    except Exception:
        try:
            return int(float(x))
        except Exception:
            return None

def _to_float(x):
    try:
        return float(x)
    except Exception:
        return None

REQUIRED = ["distance", "sf", "tp", "sent", "received", "plr", "der"]

def load_one_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: missing required columns {missing}")

    for col, caster in [
        ("distance", _to_int), ("sf", _to_int), ("tp", _to_int),
        ("sent", _to_int), ("received", _to_int),
        ("plr", _to_float), ("der", _to_float),
    ]:
        df[col] = df[col].map(caster)

    if "z_ed" in df.columns:
        df["z_ed"] = df["z_ed"].map(_to_int)

    df = df.dropna(subset=["distance", "sf", "tp", "received"], how="any")
    df["distance"] = df["distance"].astype(int)
    df["sf"]       = df["sf"].astype(int)
    df["tp"]       = df["tp"].astype(int)
    df["received"] = df["received"].astype(int)
    if "sent" in df.columns and df["sent"].notna().any():
        df["sent"] = df["sent"].astype("Int64")
    if "z_ed" in df.columns and df["z_ed"].notna().any():
        df["z_ed"] = df["z_ed"].astype(int)

    df["__file__"] = path.name
    return df

def load_group(files: List[Path]) -> pd.DataFrame:
    frames = []
    for p in files:
        try:
            frames.append(load_one_csv(p))
        except Exception as e:
            print(f"[skip:{p.name}] {e}", file=sys.stderr)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)

# -------------------------
# Tables & summaries
# -------------------------
def create_sf_distance_table(df: pd.DataFrame) -> pd.DataFrame:
    pivot = df.pivot_table(
        values="received", index="distance", columns="sf",
        aggfunc="sum", fill_value=0
    )
    for sf in range(7, 13):
        if sf not in pivot.columns:
            pivot[sf] = 0
    pivot = pivot[[sf for sf in range(7, 13)]].sort_index()

    def best(row):
        mx = row.max()
        return "None" if mx <= 0 else f"SF{int(row.idxmax())}"

    table = pivot.copy()
    table["Best SF"] = table.apply(best, axis=1)
    table.columns = [f"SF{c}" if isinstance(c, int) else c for c in table.columns]
    return table

def create_summary_statistics(table: pd.DataFrame) -> pd.DataFrame:
    summary = []
    sf_cols = [c for c in table.columns if c.startswith("SF") and c != "Best SF"]
    for sf in sf_cols:
        data = table[sf]
        max_range = 0
        for dist in reversed(table.index):
            if data.loc[dist] > 0:
                max_range = int(dist)
                break
        non_zero = data[data > 0]
        avg_packets = non_zero.mean() if len(non_zero) > 0 else 0
        summary.append({
            "SF": sf,
            "Max Range (m)": max_range,
            "Avg Packets (non-zero)": f"{avg_packets:.1f}",
            "Total Packets": int(data.sum()),
            "Distances Active": int(len(non_zero))
        })
    return pd.DataFrame(summary)

def create_markdown_table(table: pd.DataFrame) -> str:
    lines = []
    lines.append("## Packet Reception by Distance and Spreading Factor")
    lines.append("| Distance | SF7 | SF8 | SF9 | SF10 | SF11 | SF12 | Best SF |")
    lines.append("|----------|-----|-----|-----|------|------|------|---------|")
    for dist in table.index:
        row = table.loc[dist]
        vals = [str(int(row.get(f"SF{i}", 0))) for i in range(7, 13)]
        best = row["Best SF"]
        lines.append(f"| {int(dist)}m | {vals[0]} | {vals[1]} | {vals[2]} | {vals[3]} | {vals[4]} | {vals[5]} | {best} |")
    return "\n".join(lines)

# -------------------------
# Plotting with consistent colors
# -------------------------
def heatmap_packets_flora(df: pd.DataFrame, title: str, out_path: Path):
    heatmap_data = df.pivot_table(values="received", index="distance", columns="sf", aggfunc="sum", fill_value=0)
    for sf in range(7, 13):
        if sf not in heatmap_data.columns:
            heatmap_data[sf] = 0
    heatmap_data = heatmap_data[[sf for sf in range(7, 13)]].sort_index()

    plt.figure(figsize=(12, 8))
    ax = sns.heatmap(
        heatmap_data,
        annot=True,
        fmt='g',
        cmap=FLO_CMAP,
        cbar_kws={'label': 'Packets Received'},
        linewidths=0.5,
        linecolor='gray'
    )
    ax.set_title(title)
    ax.set_xlabel("Spreading Factor")
    ax.set_ylabel("Distance (m)")
    ax.set_xticklabels([f"SF{int(c.get_text())}" for c in ax.get_xticklabels()], rotation=0)
    ax.set_yticklabels([f"{int(float(t.get_text()))}" for t in ax.get_yticklabels()], rotation=0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()

def lineplot_packets_flora(df: pd.DataFrame, title: str, out_path: Path):
    sub = df.pivot_table(values="received", index="distance", columns="sf", aggfunc="sum", fill_value=0)
    for sf in range(7, 13):
        if sf not in sub.columns:
            sub[sf] = 0
    sub = sub[[sf for sf in range(7, 13)]].sort_index()

    plt.figure(figsize=(14, 8))
    for idx, sf in enumerate(range(7, 13)):
        y = sub[sf].values
        x = sub.index.values
        plt.plot(
            x, y,
            marker=FLO_MARKERS[idx],
            linewidth=2,
            markersize=8,
            label=f"SF{sf}",
            color=FLO_PAL[idx]
        )
    plt.title(title)
    plt.xlabel("Distance (m)")
    plt.ylabel("Packets Received")
    plt.legend()
    plt.grid(True, alpha=0.3, linestyle="--")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()

def print_formatted_table(table: pd.DataFrame, z: Optional[int] = None, model: Optional[str] = None):
    print("\n" + "=" * 100)
    hdr = "SPREADING FACTOR vs DISTANCE - RECEIVED PACKETS ANALYSIS"
    if model: hdr += f" | Model: {model}"
    if z is not None: hdr += f" | Node Height: {z}m"
    print(hdr)
    print("=" * 100)
    df_display = table.copy()
    df_display.index.name = "Distance (m)"
    df_display.index = [f"{int(d)}m" for d in df_display.index]
    print(df_display.to_string())
    print("=" * 100)

# -------------------------
# NEW: Max Tracking Functions
# -------------------------
def track_max_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Track maximum packets and maximum distance for each SF and TP combination.
    
    CORRECTED VERSION - Uses .min() to find closest distance achieving max packets
    
    Returns DataFrame with columns: SF, TP, Max_Packets, Distance_at_Max_Packets, Max_Distance_Any_Packets
    """
    if df.empty:
        return pd.DataFrame()
    
    metrics = []
    
    for sf in range(7, 13):
        for tp in sorted(df['tp'].unique()):
            subset = df[(df['sf'] == sf) & (df['tp'] == tp)]
            
            if subset.empty:
                continue
            
            max_packets = subset['received'].max()
            
            # Max distance where ANY packets were received
            received_subset = subset[subset['received'] > 0]
            max_dist_any = received_subset['distance'].max() if not received_subset.empty else 0
            
            # CORRECTED: Find MINIMUM distance where max packets were received
            # (i.e., the closest distance that achieved perfect reception)
            max_packets_subset = subset[subset['received'] == max_packets]
            dist_at_max = max_packets_subset['distance'].min()
            
            metrics.append({
                'SF': sf,
                'TP': tp,
                'Max_Packets': int(max_packets),
                'Distance_at_Max_Packets': int(dist_at_max),
                'Max_Distance_Any_Packets': int(max_dist_any)
            })
    
    return pd.DataFrame(metrics)

def plot_max_packets_evolution(metrics_df: pd.DataFrame, output_file: Path):
    """
    Plot evolution of max packets across TPs for each SF.
    """
    if metrics_df.empty:
        print("No metrics to plot!")
        return
    
    plt.figure(figsize=(14, 8))
    
    for idx, sf in enumerate(range(7, 13)):
        sf_data = metrics_df[metrics_df['SF'] == sf].sort_values('TP')
        
        if sf_data.empty:
            continue
        
        plt.plot(
            sf_data['TP'],
            sf_data['Max_Packets'],
            marker=FLO_MARKERS[idx],
            linewidth=2,
            markersize=10,
            label=f'SF{sf}',
            color=FLO_PAL[idx]
        )
    
    plt.xlabel('Transmit Power (dBm)', fontsize=12, fontweight='bold')
    plt.ylabel('Maximum Packets Received', fontsize=12, fontweight='bold')
    plt.title('Maximum Packet Reception Evolution Across Transmit Powers', 
              fontsize=14, fontweight='bold', pad=20)
    plt.legend(loc='best', fontsize=11)
    plt.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Max packets evolution plot saved to: {output_file}")
    plt.close()

def plot_max_distance_evolution(metrics_df: pd.DataFrame, output_file: Path):
    """
    Plot evolution of max distance (where packets received) across TPs for each SF.
    """
    if metrics_df.empty:
        print("No metrics to plot!")
        return
    
    plt.figure(figsize=(14, 8))
    
    for idx, sf in enumerate(range(7, 13)):
        sf_data = metrics_df[metrics_df['SF'] == sf].sort_values('TP')
        
        if sf_data.empty:
            continue
        
        plt.plot(
            sf_data['TP'],
            sf_data['Max_Distance_Any_Packets'],
            marker=FLO_MARKERS[idx],
            linewidth=2,
            markersize=10,
            label=f'SF{sf}',
            color=FLO_PAL[idx]
        )
    
    plt.xlabel('Transmit Power (dBm)', fontsize=12, fontweight='bold')
    plt.ylabel('Maximum Distance (m)', fontsize=12, fontweight='bold')
    plt.title('Maximum Communication Range Evolution Across Transmit Powers', 
              fontsize=14, fontweight='bold', pad=20)
    plt.legend(loc='best', fontsize=11)
    plt.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Max distance evolution plot saved to: {output_file}")
    plt.close()

# -------------------------
# Per-model analysis with TP folder organization
# -------------------------
def analyze_model_group(df_model: pd.DataFrame, model: str, out_dir: Path, z_default: Optional[int]) -> None:
    # Heights for this model
    if "z_ed" in df_model.columns and df_model["z_ed"].notna().any():
        z_values = sorted(df_model["z_ed"].dropna().astype(int).unique().tolist())
    else:
        z_values = [0 if z_default is None else int(z_default)]
        df_model = df_model.copy()
        df_model["z_ed"] = z_values[0]

    tp_values = sorted(df_model["tp"].unique().tolist())

    print(f"\n{'='*80}")
    print(f"MODEL: {model}")
    print(f"TP values found: {tp_values}")
    print(f"Heights found: {z_values}")
    print('='*80)

    # Track max metrics across all TPs
    print(f"\n{'='*80}")
    print("TRACKING MAXIMUM METRICS")
    print('='*80)
    metrics_df = track_max_metrics(df_model)
    print("\nMax Metrics Summary:")
    print(metrics_df.to_string(index=False))

    # Create individual TP heatmaps and tables in tp{tp} folders
    for tp in tp_values:
        for z in z_values:
            subset = df_model[(df_model["tp"] == tp) & (df_model["z_ed"] == z)]
            if subset.empty:
                continue

            table = create_sf_distance_table(subset)
            summary = create_summary_statistics(table)

            # NEW: Organize in tp{tp} subfolders
            model_dir = out_dir / model / f"tp{tp}"
            model_dir.mkdir(parents=True, exist_ok=True)

            heatmap_file = model_dir / f"sf_distance_heatmap_z{z}m.png"
            lineplot_file = model_dir / f"sf_distance_lineplot_z{z}m.png"
            table_csv    = model_dir / f"sf_distance_table_z{z}m.csv"
            summary_csv  = model_dir / f"summary_statistics_z{z}m.csv"
            md_file      = model_dir / f"results_table_z{z}m.md"

            heatmap_packets_flora(subset, f"SF vs Distance — {model} — TP={tp}dBm, z={z}m", heatmap_file)
            lineplot_packets_flora(subset, f"Packets vs Distance by SF — {model} — TP={tp}dBm, z={z}m", lineplot_file)
            table.to_csv(table_csv)
            summary.to_csv(summary_csv, index=False)
            with open(md_file, "w", encoding="utf-8") as f:
                f.write(create_markdown_table(table))

            print_formatted_table(table, z=z, model=model)

    # Create evolution plots at model level
    model_root_dir = out_dir / model
    model_root_dir.mkdir(parents=True, exist_ok=True)
    
    max_packets_plot = model_root_dir / "max_packets_evolution.png"
    max_distance_plot = model_root_dir / "max_distance_evolution.png"
    metrics_csv = model_root_dir / "max_metrics.csv"
    
    plot_max_packets_evolution(metrics_df, max_packets_plot)
    plot_max_distance_evolution(metrics_df, max_distance_plot)
    metrics_df.to_csv(metrics_csv, index=False)
    print(f"\n  Max metrics CSV exported to: {metrics_csv}")

# -------------------------
# CLI
# -------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="NS-3 LoRaWAN CSV analyzer with TP folder organization and max tracking")
    grp = ap.add_mutually_exclusive_group(required=False)
    grp.add_argument("--input", type=str, help="Directory to scan recursively for CSVs.")
    grp.add_argument("--files", nargs="+", help="Explicit CSV files or glob patterns.")
    ap.add_argument("--out", type=str, default="plots", help="Output directory.")
    ap.add_argument("--z", type=int, default=None, help="Constant z_ed if CSVs lack it (e.g., 0).")
    return ap.parse_args()

def main():
    args = parse_args()
    inputs = [args.input] if args.input else (args.files if args.files else ["." ])
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_files = discover_csvs(inputs)
    grouped = group_files_by_model(all_files)
    if not grouped:
        print("No CSVs matched the expected filename pattern (sim_model_<Model>_sf*_tp*_dist*.csv).", file=sys.stderr)
        sys.exit(1)

    for model, files in sorted(grouped.items()):
        df_model = load_group(files)
        if df_model.empty:
            print(f"[warn] No valid rows for model {model}", file=sys.stderr)
            continue
        analyze_model_group(df_model, model, out_dir, z_default=args.z)

    print(f"\n{'='*80}")
    print(f"Done! Outputs in: {out_dir.resolve()}")
    print(f"Organization: <model>/tp<X>/ folders + max evolution plots at <model>/ level")
    print('='*80)

if __name__ == "__main__":
    main()