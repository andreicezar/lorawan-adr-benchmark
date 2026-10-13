#!/usr/bin/env python3
"""Celula densa, topologia de verificare si pornirea flotei: bratele unei rulari, comparate.

  python3 -m lora_analysis celula --run <folder run_dense1k_* | run_holdout_*> [-o <folder>]

Fara --run ia cea mai noua rulare run_dense1k_* din --results (fara pornirea flotei, run_dense1k_rw_*,
care e alt scenariu). Scrie:
  dense1k_der_comparison.png      livrarea (DER_extr) si eroarea (DER_err) pe brat, media +/- abaterea
  dense1k_sf_distribution.png     SF-ul final, % din dispozitive, pe brat
  dense1k_nbtrans_distribution.png  NbTrans final
  dense1k_sf_vs_distance.png      SF-ul final fata de distanta pana la poarta
  dense1k_adr_commands.png        comenzile ADR primite, pe dispozitiv
  dense1k_summary.txt             livrare, eroare, PLR si mac_sent pe repetitie
Figurile pe dispozitive cer _nodes.csv (rularile din iulie incoace). Pe topologia de verificare
(<brat>_fec<true|false>) bratele apar ca ho_<brat>_<fec|nofec>. Aceleasi figuri ca analizorul FLoRa
(flora_analysis.analyze_dense1k).
"""
import argparse
import glob
import os
import re
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import ns3  # noqa: E402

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
    """Cea mai noua rulare run_dense1k_*, fara pornirea flotei (run_dense1k_rw_*: alt scenariu, SF12 la
    pornire, axa portilor), care altfel ar fi luata drept ultima rulare."""
    runs = [d for d in sorted(glob.glob(os.path.join(results_dir, "run_dense1k_*")))
            if "run_dense1k_rw_" not in os.path.basename(d)]
    if not runs:
        return None
    return runs[-1]


def load_all(run_dir):
    """{brat: [{"der_extr", "der_err", "plr", "mac_sent", "mac_received", "rep", "nodes"}]}."""
    runs = defaultdict(list)
    for arm, rep, path in ns3.summary_paths(run_dir):
        mh = re.match(r"(.+)_fec(true|false)$", arm)   # topologia de verificare: <brat>_fec<b>
        if mh:
            arm = "ho_%s_%s" % (mh.group(1), "fec" if mh.group(2) == "true" else "nofec")
        r = ns3.summary(path)
        if r is None:
            continue
        info = {
            "der_extr": float(r["der_extr"]),
            "der_err": float(r["der_err"]),
            "plr": float(r["plr"]),
            "mac_sent": int(r["mac_sent"]),
            "mac_received": int(r["mac_received"]),
            "rep": rep,
            "nodes": [{
                "idx": int(q["nodeId"]),
                "x": float(q["x_m"]),
                "y": float(q["y_m"]),
                "dist": float(q["dist_m"]),
                "finalSF": int(q["finalSF"]),
                "finalTP": float(q["finalTP_dBm"]),
                "finalNbTrans": int(q["finalNbTrans"]),
                "finalCR": int(q["finalCR"]),
                "receivedADRCommands": int(q["receivedADRCommands"]),
                "sentPackets": int(q["sentPackets"]),
            } for q in ns3.nodes(path)],
        }
        runs[arm].append(info)
    return runs


def _per_arm(runs, width, draw):
    """O figura cu un panou pe brat, in ordinea alfabetica a bratelor."""
    methods = sorted(runs.keys())
    n = max(len(methods), 1)
    fig, axes = plt.subplots(1, n, figsize=(width * n, 4.5), squeeze=False)
    for i, m in enumerate(methods):
        draw(axes[0][i], m)
    fig.tight_layout()
    return fig


def _save(fig, out_dir, name):
    out = os.path.join(out_dir, name)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def plot_sf_histogram(runs, out_dir):
    def draw(ax, m):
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
    _save(_per_arm(runs, 4.5, draw), out_dir, "dense1k_sf_distribution.png")


def plot_nbtrans_histogram(runs, out_dir):
    def draw(ax, m):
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
    _save(_per_arm(runs, 4.5, draw), out_dir, "dense1k_nbtrans_distribution.png")


def plot_sf_vs_distance(runs, out_dir):
    def draw(ax, m):
        for r in runs[m]:
            ax.scatter([nd["dist"] for nd in r["nodes"]], [nd["finalSF"] for nd in r["nodes"]],
                       s=3, alpha=0.3, color=CMAP.get(m, "#999"))
        ax.set_xlabel("Distance from GW (m)")
        ax.set_ylabel("Final SF")
        ax.set_title(f"SF vs Dist — {LMAP.get(m, m)}", fontsize=9)
        ax.set_yticks(range(7, 13))
        ax.set_ylim(6.5, 12.5)
        ax.grid(True, alpha=0.3)
    _save(_per_arm(runs, 5, draw), out_dir, "dense1k_sf_vs_distance.png")


def plot_adr_commands_histogram(runs, out_dir):
    def draw(ax, m):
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
    _save(_per_arm(runs, 5, draw), out_dir, "dense1k_adr_commands.png")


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
        bars = ax.bar(x, means, yerr=stds, capsize=8, color=colors, edgecolor="black", linewidth=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
        ax.set_ylabel(ylab)
        ax.set_title(f"{title} — Dense 1k (1 GW, 1 km)")
        ax.grid(axis="y", alpha=0.3)
        for bar, mean in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                    f"{mean:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.tight_layout()
    _save(fig, out_dir, "dense1k_der_comparison.png")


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
    print("  -> dense1k_summary.txt")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis celula",
                                 description="bratele unei rulari ns-3: livrare, SF, NbTrans, comenzi ADR")
    ap.add_argument("--run", "--run-dir", dest="run", default=None,
                    help="folderul rularii (implicit: cea mai noua run_dense1k_* din --results)")
    ap.add_argument("--results", default=DEFAULT_RESULTS, help="folderul cu rezultatele ns-3")
    ap.add_argument("--output", "-o", default=DEFAULT_OUT, help="folderul de iesire")
    args = ap.parse_args(argv)

    run_dir = args.run or latest_run_dir(args.results)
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
    # figurile pe dispozitive numai daca exista _nodes.csv (rularile vechi nu le au)
    if any(r["nodes"] for arm in runs.values() for r in arm):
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
