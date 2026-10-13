#!/usr/bin/env python3
"""Dense1k ns-3 analysis: 8-way arm comparison with per-ED distributions.

Parallel to analyze_dense1k.py (FLoRa version). Reads two CSV kinds emitted
by scratch/adropt/adropt.cc:
  - <arm>_rep<N>.csv        aggregate row (DER, PLR, mac_sent, …)
  - <arm>_rep<N>_nodes.csv  per-ED rows (position, finalSF, finalTP,
                             finalNbTrans, receivedADRCommands, sentPackets)

Produces the same 5 plots as the FLoRa analyzer:
  - DER_extr / DER_err bar chart per arm
  - finalSF distribution per arm
  - finalNbTrans distribution per arm
  - finalSF vs distance scatter per arm
  - receivedADRCommands histogram per arm
"""
import argparse
import csv
import glob
import os
import re
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DEFAULT_RESULTS = "/home/andrei/dev/ns3/ns-3-dev/results"
DEFAULT_OUT = "/home/andrei/dev/ned_topology/dense1k_plots_ns3"

CMAP = {
    "adropt": "#1f77b4",
    "adrttn": "#ff7f0e",
    "adropt_eta2": "#2ca02c",
    "adropt_pow": "#9467bd",
    "adropt_eta2pow": "#d62728",
    "adropt_powguard_r0.3": "#8c564b",
    "adropt_powguard_r0.5": "#e377c2",
    "adropt_powguard_r0.7": "#7f7f7f",
    "adropt_nbfloor_t0.05": "#17becf",
    "adropt_nbfloor_t0.10": "#bcbd22",
    "adropt_nbfloor_t0.20": "#aec7e8",
    "adropt_nbeta": "#ffbb78",
    "adropt_all": "#98df8a",
    "adropt_nbeta_nofec": "#c49c94",
    "adrttn_nofec": "#f7b6d2",
}
LMAP = {
    "adropt": "ADRopt",
    "adrttn": "ADR-TTN",
    "adropt_eta2": "ADRopt η=2",
    "adropt_pow": "ADRopt +Pow",
    "adropt_eta2pow": "ADRopt η=2 +Pow",
    "adropt_powguard_r0.3": "ADRopt +Pow guard r=0.3",
    "adropt_powguard_r0.5": "ADRopt +Pow guard r=0.5",
    "adropt_powguard_r0.7": "ADRopt +Pow guard r=0.7",
    "adropt_nbfloor_t0.05": "ADRopt NbFloor t=0.05",
    "adropt_nbfloor_t0.10": "ADRopt NbFloor t=0.10",
    "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20",
    "adropt_nbeta": "ADRopt η=2+NbFloor",
    "adropt_all": "ADRopt ALL fixes",
    "adropt_nbeta_nofec": "ADRopt nbeta NO-FEC",
    "adrttn_nofec": "ADR-TTN NO-FEC",
}


def latest_run_dir(results_dir):
    # Match the main dense1k sweep dirs only. Exclude the real-world join-default
    # runs (run_dense1k_rw_*) — those are a different scenario (SF12 start, GW
    # axis) and would otherwise be picked as "latest", silently analysing the
    # wrong dataset. Use --run-dir to target an rw run explicitly.
    runs = [d for d in sorted(glob.glob(os.path.join(results_dir, "run_dense1k_*")))
            if "run_dense1k_rw_" not in os.path.basename(d)]
    if not runs:
        return None
    return runs[-1]


def load_arm_csv(csv_path):
    with open(csv_path) as f:
        rows = list(csv.DictReader(f))
        if not rows:
            return None
        r = rows[0]
        return {
            "der_extr": float(r["der_extr"]),
            "der_err": float(r["der_err"]),
            "plr": float(r["plr"]),
            "mac_sent": int(r["mac_sent"]),
            "mac_received": int(r["mac_received"]),
        }


def load_nodes_csv(nodes_path):
    """Read a *_nodes.csv into a list[dict], one per ED. Empty if missing."""
    if not os.path.isfile(nodes_path):
        return []
    with open(nodes_path) as f:
        return [{
            "idx": int(r["nodeId"]),
            "x": float(r["x_m"]),
            "y": float(r["y_m"]),
            "dist": float(r["dist_m"]),
            "finalSF": int(r["finalSF"]),
            "finalTP": float(r["finalTP_dBm"]),
            "finalNbTrans": int(r["finalNbTrans"]),
            "finalCR": int(r["finalCR"]),
            "receivedADRCommands": int(r["receivedADRCommands"]),
            "sentPackets": int(r["sentPackets"]),
        } for r in csv.DictReader(f)]


def load_all(run_dir):
    runs = defaultdict(list)
    for csv_path in sorted(glob.glob(os.path.join(run_dir, "summaries", "*_rep*.csv"))):
        name = os.path.basename(csv_path).replace(".csv", "")
        # Skip the per-node companion files; they're loaded via load_nodes_csv.
        if name.endswith("_nodes"):
            continue
        # Held-out runs are named <arm>_fec<true|false>_rep<N>; fold the FEC
        # flag into the arm label so they group like every other arm.
        mh = re.match(r"(.+)_fec(true|false)_rep(\d+)$", name)
        if mh:
            fectag = "fec" if mh.group(2) == "true" else "nofec"
            arm, rep = f"ho_{mh.group(1)}_{fectag}", int(mh.group(3))
        else:
            m = re.match(r"(.+)_rep(\d+)$", name)
            if not m:
                continue
            arm, rep = m.group(1), int(m.group(2))
        info = load_arm_csv(csv_path)
        if info is None:
            continue
        info["rep"] = rep
        info["nodes"] = load_nodes_csv(csv_path.replace(".csv", "_nodes.csv"))
        runs[arm].append(info)
    return runs


def plot_sf_histogram(runs, out_dir):
    methods = sorted(runs.keys())
    n = max(len(methods), 1)
    fig, axes = plt.subplots(1, n, figsize=(4.5 * n, 4.5), squeeze=False)
    for i, m in enumerate(methods):
        ax = axes[0][i]
        all_sf = [nd["finalSF"] for r in runs[m] for nd in r["nodes"]]
        sfs = range(7, 13)
        total = len(all_sf) or 1
        pcts = [100.0 * all_sf.count(sf) / total for sf in sfs]
        ax.bar(sfs, pcts, color=CMAP.get(m, "#999"), edgecolor="black", linewidth=0.5)
        for x, p in zip(sfs, pcts):
            if p > 1:
                ax.text(x, p + 0.5, f"{p:.0f}%", ha="center", fontsize=8)
        ax.set_xlabel("Final SF")
        ax.set_ylabel("% of EDs")
        ax.set_title(f"SF — {LMAP.get(m, m)}", fontsize=9)
        ax.set_xticks(list(sfs))
        ax.set_ylim(0, 100)
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out = os.path.join(out_dir, "dense1k_sf_distribution.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def plot_nbtrans_histogram(runs, out_dir):
    methods = sorted(runs.keys())
    n = max(len(methods), 1)
    fig, axes = plt.subplots(1, n, figsize=(4.5 * n, 4.5), squeeze=False)
    for i, m in enumerate(methods):
        ax = axes[0][i]
        all_nb = [nd["finalNbTrans"] for r in runs[m] for nd in r["nodes"]]
        nbs = [1, 2, 3]
        total = len(all_nb) or 1
        pcts = [100.0 * all_nb.count(nb) / total for nb in nbs]
        ax.bar(nbs, pcts, color=CMAP.get(m, "#999"), edgecolor="black", linewidth=0.5)
        for x, p in zip(nbs, pcts):
            if p > 1:
                ax.text(x, p + 0.5, f"{p:.0f}%", ha="center", fontsize=8)
        ax.set_xlabel("Final NbTrans")
        ax.set_ylabel("% of EDs")
        ax.set_title(f"NbTrans — {LMAP.get(m, m)}", fontsize=9)
        ax.set_xticks(nbs)
        ax.set_ylim(0, 100)
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out = os.path.join(out_dir, "dense1k_nbtrans_distribution.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def plot_sf_vs_distance(runs, out_dir):
    methods = sorted(runs.keys())
    n = max(len(methods), 1)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4.5), squeeze=False)
    for i, m in enumerate(methods):
        ax = axes[0][i]
        for r in runs[m]:
            xs = [nd["dist"] for nd in r["nodes"]]
            ys = [nd["finalSF"] for nd in r["nodes"]]
            ax.scatter(xs, ys, s=3, alpha=0.3, color=CMAP.get(m, "#999"))
        ax.set_xlabel("Distance from GW (m)")
        ax.set_ylabel("Final SF")
        ax.set_title(f"SF vs Dist — {LMAP.get(m, m)}", fontsize=9)
        ax.set_yticks(range(7, 13))
        ax.set_ylim(6.5, 12.5)
        ax.grid(True, alpha=0.3)
    fig.tight_layout()
    out = os.path.join(out_dir, "dense1k_sf_vs_distance.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def plot_adr_commands_histogram(runs, out_dir):
    methods = sorted(runs.keys())
    n = max(len(methods), 1)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4.5), squeeze=False)
    for i, m in enumerate(methods):
        ax = axes[0][i]
        cmds = [nd["receivedADRCommands"] for r in runs[m] for nd in r["nodes"]]
        upper = max(cmds or [1]) + 2
        ax.hist(cmds, bins=range(0, upper), color=CMAP.get(m, "#999"),
                edgecolor="black", linewidth=0.3, alpha=0.85)
        mn = np.mean(cmds) if cmds else 0
        ax.axvline(mn, color="red", linestyle="--", linewidth=1.5, label=f"mean={mn:.1f}")
        ax.set_xlabel("ADR Commands Received")
        ax.set_ylabel("Count (EDs × reps)")
        ax.set_title(f"ADR Cmds — {LMAP.get(m, m)}", fontsize=9)
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out = os.path.join(out_dir, "dense1k_adr_commands.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def plot_bar_comparison(runs, out_dir):
    methods = sorted(runs.keys())
    if not methods:
        return
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for ax, metric, title, ylab in [
        (axes[0], "der_extr", "Data Delivery Rate (ns-3)", "DER_extr (%)"),
        (axes[1], "der_err", "Data Error Rate (ns-3)", "DER_err (%)"),
    ]:
        means, stds = [], []
        for m in methods:
            vals = [r[metric] * 100 for r in runs[m]]
            means.append(np.mean(vals))
            stds.append(np.std(vals))
        colors = [CMAP.get(m, "#999999") for m in methods]
        labels = [LMAP.get(m, m) for m in methods]
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=stds, capsize=8, color=colors,
                      edgecolor="black", linewidth=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
        ax.set_ylabel(ylab)
        ax.set_title(f"{title} — Dense 1k (1 GW, 1 km)")
        ax.grid(axis="y", alpha=0.3)
        for bar, mean in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                    f"{mean:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.tight_layout()
    out = os.path.join(out_dir, "dense1k_der_comparison.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def print_summary(runs, out_dir):
    lines = []
    hdr = f"{'Arm':<26} {'Rep':>3} {'DER_extr%':>10} {'DER_err%':>10} {'PLR%':>7} {'mac_sent':>10}"
    lines.append(hdr)
    lines.append("-" * len(hdr))
    for arm in sorted(runs.keys()):
        for r in runs[arm]:
            lines.append(f"{arm:<26} {r['rep']:>3} {r['der_extr']*100:>9.2f}% "
                         f"{r['der_err']*100:>9.2f}% {r['plr']*100:>6.2f}% "
                         f"{r['mac_sent']:>10}")
    txt = "\n".join(lines)
    print("\n" + txt + "\n")
    with open(os.path.join(out_dir, "dense1k_summary.txt"), "w") as f:
        f.write(txt + "\n")
    print(f"  -> dense1k_summary.txt")


def main():
    ap = argparse.ArgumentParser(description="ns-3 dense1k arm-comparison analysis")
    ap.add_argument("--results", default=DEFAULT_RESULTS, help="ns-3 results directory")
    ap.add_argument("--run-dir", default=None, help="specific run_dense1k_* dir (defaults to latest)")
    ap.add_argument("--output", "-o", default=DEFAULT_OUT, help="output directory")
    args = ap.parse_args()

    run_dir = args.run_dir or latest_run_dir(args.results)
    if run_dir is None or not os.path.isdir(run_dir):
        print(f"No run_dense1k_* directory found under {args.results}")
        sys.exit(1)
    print(f"Analyzing: {run_dir}")

    os.makedirs(args.output, exist_ok=True)
    runs = load_all(run_dir)
    if not runs:
        print(f"No CSV files found in {run_dir}/summaries")
        sys.exit(1)

    print(f"Loaded arms: {', '.join(sorted(runs.keys()))}")
    for m in sorted(runs.keys()):
        print(f"  {m}: {len(runs[m])} reps")

    plot_bar_comparison(runs, args.output)
    # Per-ED plots only if the _nodes.csv files exist (older runs won't have them).
    have_nodes = any(r["nodes"] for arm in runs.values() for r in arm)
    if have_nodes:
        plot_sf_histogram(runs, args.output)
        plot_nbtrans_histogram(runs, args.output)
        plot_sf_vs_distance(runs, args.output)
        plot_adr_commands_histogram(runs, args.output)
    else:
        print("  (no _nodes.csv files found — skipping per-ED plots; "
              "rerun the sweep with the updated adropt.cc to enable them)")
    print_summary(runs, args.output)
    print(f"\nAll outputs in: {args.output}")


if __name__ == "__main__":
    main()
