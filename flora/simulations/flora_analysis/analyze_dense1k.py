#!/usr/bin/env python3
"""Dense1k analysis: per-ED distributions and adropt-vs-adrttn comparison.

Reads .sca files directly (the JSON export doesn't carry per-node scalars).
Produces:
  - DER_err / DER_extr bar chart (adropt vs adrttn, mean ± std across reps)
  - finalSF histogram per method
  - finalNbTrans histogram per method
  - finalSF vs distance scatter per method
  - receivedADRCommands histogram per method
  - GW downlink stats table (forwardedDown, droppedDC, collisions)
  - Summary CSV
"""
import argparse
import glob
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RESULTS_DIR = "/home/andrei/dev/omnet/flora/simulations/results"
OUT_DIR = "/home/andrei/dev/ned_topology/dense1k_plots"

# Per-scenario output dirs — mirror the ns-3 layout (identical plot filenames,
# the simulator is distinguished by the directory, not the filename).
#   ns-3:  dense1k_plots_ns3 / holdout_plots_ns3 / dense1k_plots_ns3_rw
#   FLoRa: dense1k_plots_flora / holdout_plots_flora / dense1k_plots_flora_rw
SCENARIO_OUT = {
    "dense1k": "/home/andrei/dev/ned_topology/dense1k_plots_flora",
    "holdout": "/home/andrei/dev/ned_topology/holdout_plots_flora",
    "rw":      "/home/andrei/dev/ned_topology/dense1k_plots_flora_rw",
    "all":     OUT_DIR,  # legacy blended output (every arm in one dir)
}


def filter_by_scenario(runs, scenario):
    """Keep only the arms belonging to one scenario.

    Method-name prefixes set the scenario: 'ho_*' = held-out, 'rw_*' =
    real-world (SF12 join), everything else = the dense1k FEC/no-FEC sweep.
    'all' returns every arm (the historical blended behaviour).
    """
    if scenario == "all":
        return runs
    out = defaultdict(list)
    for method, infos in runs.items():
        is_ho = method.startswith("ho_")
        is_rw = method.startswith("rw_")
        if scenario == "holdout" and is_ho:
            out[method] = infos
        elif scenario == "rw" and is_rw:
            out[method] = infos
        elif scenario == "dense1k" and not (is_ho or is_rw):
            out[method] = infos
    return out


def parse_sca(path):
    """Parse .sca → {module: {scalar: value}}."""
    data = defaultdict(dict)
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("scalar "):
                parts = line.split(None, 3)
                if len(parts) >= 4:
                    mod, name = parts[1], parts[2]
                    try:
                        data[mod][name] = float(parts[3])
                    except ValueError:
                        data[mod][name] = parts[3]
    return data


def extract_run(sca_path):
    """Extract per-node and aggregate stats from one .sca file."""
    data = parse_sca(sca_path)

    # Network-server aggregate
    ns = {}
    for mod, scalars in data.items():
        if "networkServer" in mod and "app" in mod:
            ns = scalars
            break

    # Per-node stats
    nodes = []
    for mod, scalars in data.items():
        if "loRaNodes[" in mod and "app[0]" in mod:
            m = re.search(r"loRaNodes\[(\d+)\]", mod)
            idx = int(m.group(1)) if m else -1
            x = scalars.get("positionX", 0.0)
            y = scalars.get("positionY", 0.0)
            dist = math.hypot(x, y)
            nodes.append({
                "idx": idx,
                "x": x, "y": y, "dist": dist,
                "finalSF": int(scalars.get("finalSF", 0)),
                "finalTP": scalars.get("finalTP", 0.0),
                "finalNbTrans": int(scalars.get("finalNbTrans", 0)),
                "finalCR": int(scalars.get("finalCR", 0)),
                "receivedADRCommands": int(scalars.get("receivedADRCommands", 0)),
                "sentPackets": int(scalars.get("sentPackets", 0)),
            })

    # GW stats
    gw = {}
    for mod, scalars in data.items():
        if "loRaGW[0]" in mod:
            if "GW_droppedDC" in scalars:
                gw["droppedDC"] = int(scalars["GW_droppedDC"])
            if "GW_forwardedDown" in scalars:
                gw["forwardedDown"] = int(scalars["GW_forwardedDown"])
            if "numCollisions" in scalars:
                gw["collisions"] = int(scalars["numCollisions"])
            if "rcvBelowSensitivity" in scalars:
                gw["belowSensitivity"] = int(scalars["rcvBelowSensitivity"])
            if "LoRaGWRadioReceptionStarted:count" in scalars:
                gw["rxStarted"] = int(scalars["LoRaGWRadioReceptionStarted:count"])
            if "LoRaGWRadioReceptionFinishedCorrect:count" in scalars:
                gw["rxCorrect"] = int(scalars["LoRaGWRadioReceptionFinishedCorrect:count"])

    der_raw = ns.get("LoRa_NS_DER", 0.0)
    der_fec = ns.get("LoRa_NS_DER_after_FEC_gf256", 0.0)
    # No-FEC runs have no after-FEC scalar (or 0) — delivery is the raw DER.
    if der_fec <= 0.0:
        der_fec = der_raw

    return {
        "der_raw": der_raw,
        "der_fec": der_fec,
        "der_err": 1.0 - der_fec,
        "der_extr": der_fec,
        "nodes": nodes,
        "gw": gw,
        "mac_sent": ns.get("sentPacketsFromNodes", 0),
        "unique_received": ns.get("uniqueReceivedPackets", 0),
        "fec_recovered": ns.get("FEC_gf256_total_recovered", 0),
    }


def load_all(results_dir):
    """Load all dense1k .sca files, grouped by adr method."""
    runs = defaultdict(list)
    tag_patterns = [
        ('dense1k_eta2pow-rep*.sca', r'dense1k_eta2pow-rep(\d+)\.sca', 'adropt_eta2pow'),
        ('dense1k_eta2-rep*.sca',    r'dense1k_eta2-rep(\d+)\.sca',    'adropt_eta2'),
        ('dense1k_pow-rep*.sca',     r'dense1k_pow-rep(\d+)\.sca',     'adropt_pow'),
        ('dense1k_nbeta-rep*.sca',   r'dense1k_nbeta-rep(\d+)\.sca',   'adropt_nbeta'),
        ('dense1k_all-rep*.sca',     r'dense1k_all-rep(\d+)\.sca',     'adropt_all'),
    ]
    for glob_pat, regex, method in tag_patterns:
        for sca in sorted(glob.glob(os.path.join(results_dir, glob_pat))):
            m = re.match(regex, os.path.basename(sca))
            if not m:
                continue
            info = extract_run(sca)
            info["method"] = method
            info["rep"] = int(m.group(1))
            runs[method].append(info)
    # Guarded power arm: dense1k_powguard-r<ratio>-rep<N>.sca — one method per ratio
    for sca in sorted(glob.glob(os.path.join(results_dir, 'dense1k_powguard-r*-rep*.sca'))):
        m = re.match(r'dense1k_powguard-r([0-9.]+)-rep(\d+)\.sca', os.path.basename(sca))
        if not m:
            continue
        ratio = m.group(1).rstrip('.')
        method = f"adropt_powguard_r{ratio}"
        info = extract_run(sca)
        info["method"] = method
        info["rep"] = int(m.group(2))
        runs[method].append(info)
    # NbTrans-floor arm (fix B): dense1k_nbfloor-t<thr>-rep<N>.sca — one method per threshold
    for sca in sorted(glob.glob(os.path.join(results_dir, 'dense1k_nbfloor-t*-rep*.sca'))):
        m = re.match(r'dense1k_nbfloor-t([0-9.]+)-rep(\d+)\.sca', os.path.basename(sca))
        if not m:
            continue
        thr = m.group(1).rstrip('.')
        method = f"adropt_nbfloor_t{thr}"
        info = extract_run(sca)
        info["method"] = method
        info["rep"] = int(m.group(2))
        runs[method].append(info)
    # Held-out validation: holdout_<arm>-fec<true|false>-rep<N>.sca
    # Frozen fix params on an untuned topology (500 EDs, 2 km disc, seed 20260721).
    for sca in sorted(glob.glob(os.path.join(results_dir, 'holdout_*-fec*-rep*.sca'))):
        m = re.match(r'holdout_([a-z]+)-fec(true|false)-rep(\d+)\.sca',
                     os.path.basename(sca))
        if not m:
            continue
        fectag = "fec" if m.group(2) == "true" else "nofec"
        method = f"ho_{m.group(1)}_{fectag}"
        info = extract_run(sca)
        info["method"] = method
        info["rep"] = int(m.group(3))
        runs[method].append(info)
    # Real-world arms: dense1k_rw_<arm>-gw<G>-rep<N>.sca — one method per (arm, gw)
    for sca in sorted(glob.glob(os.path.join(results_dir, 'dense1k_rw_*-gw*-rep*.sca'))):
        m = re.match(r'dense1k_rw_([a-z]+)-gw(\d+)-rep(\d+)\.sca', os.path.basename(sca))
        if not m:
            continue
        method = f"rw_{m.group(1)}_gw{m.group(2)}"
        info = extract_run(sca)
        info["method"] = method
        info["rep"] = int(m.group(3))
        runs[method].append(info)
    # No-FEC arm: dense1k_nofec-"<method>"-rep<N>.sca (adropt arm = nbeta config)
    for sca in sorted(glob.glob(os.path.join(results_dir, 'dense1k_nofec-*-rep*.sca'))):
        m = re.match(r'dense1k_nofec-"?([^"]+)"?-rep(\d+)\.sca', os.path.basename(sca))
        if not m:
            continue
        method = "nofec_nbeta" if m.group(1) == "adropt" else f"nofec_{m.group(1)}"
        info = extract_run(sca)
        info["method"] = method
        info["rep"] = int(m.group(2))
        runs[method].append(info)
    # Base dense1k-"<method>"-rep pattern (adropt / adrttn)
    for sca in sorted(glob.glob(os.path.join(results_dir, 'dense1k-*-rep*.sca'))):
        bn = os.path.basename(sca)
        m = re.match(r'dense1k-"?([^"]+)"?-rep(\d+)\.sca', bn)
        if not m:
            continue
        info = extract_run(sca)
        info["method"] = m.group(1)
        info["rep"] = int(m.group(2))
        runs[m.group(1)].append(info)
    return runs


def load_common(results_dir, keep=None):
    """2026-10-06: every .sca in the folder, labelled with the ns-3 arm names
    (energy_from_sca.label_of, the project-wide mapping), so the final-campaign arms
    (eta8, eta8_t0.05, *_dc, *_pow*, *_pm0.25, rw_eta8_t0.05, ...) are found too. The
    verification topology keeps the 'ho_' prefix the scenario filter expects. With keep,
    only those arms are parsed (the dense .sca files are ~28 MB each)."""
    from flora_analysis.energy_from_sca import label_of
    runs = defaultdict(list)
    for sca in sorted(glob.glob(os.path.join(results_dir, "*.sca"))):
        m = re.match(r"(.+)-rep(\d+)\.sca$", os.path.basename(sca))
        lbl = label_of(m.group(1)) if m else None
        if not lbl:
            continue
        method = "ho_" + lbl if m.group(1).startswith("holdout_") else lbl
        if keep and method not in keep:
            continue
        info = extract_run(sca)
        info["method"] = method
        info["rep"] = int(m.group(2))
        runs[method].append(info)
    return runs


def plot_bar_comparison(runs, out_dir):
    """DER_extr and DER_err bar chart, adropt vs adrttn."""
    methods = sorted(runs.keys())
    if not methods:
        return

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    for ax, metric, title, ylab in [
        (axes[0], "der_extr", "Data Delivery Rate", "DER_extr (%)"),
        (axes[1], "der_err", "Data Error Rate", "DER_err (%)"),
    ]:
        means, stds = [], []
        for m in methods:
            vals = [r[metric] * 100 for r in runs[m]]
            means.append(np.mean(vals))
            stds.append(np.std(vals))

        _cmap = {"adropt": "#1f77b4", "adrttn": "#ff7f0e", "adropt_eta2": "#2ca02c", "adropt_pow": "#9467bd", "adropt_eta2pow": "#d62728", "adropt_powguard_r0.3": "#8c564b", "adropt_powguard_r0.5": "#e377c2", "adropt_powguard_r0.7": "#7f7f7f", "adropt_nbfloor_t0.05": "#17becf", "adropt_nbfloor_t0.10": "#bcbd22", "adropt_nbfloor_t0.1": "#bcbd22", "adropt_nbfloor_t0.20": "#aec7e8", "adropt_nbfloor_t0.2": "#aec7e8", "adropt_nbeta": "#ffbb78", "adropt_all": "#98df8a", "nofec_nbeta": "#c49c94", "nofec_adrttn": "#f7b6d2"}
        _lmap = {"adropt": "ADRopt", "adrttn": "ADR-TTN", "adropt_eta2": "ADRopt η=2", "adropt_pow": "ADRopt +Pow", "adropt_eta2pow": "ADRopt η=2 +Pow", "adropt_powguard_r0.3": "ADRopt +Pow guard r=0.3", "adropt_powguard_r0.5": "ADRopt +Pow guard r=0.5", "adropt_powguard_r0.7": "ADRopt +Pow guard r=0.7", "adropt_nbfloor_t0.05": "ADRopt NbFloor t=0.05", "adropt_nbfloor_t0.10": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.1": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20", "adropt_nbfloor_t0.2": "ADRopt NbFloor t=0.20"}
        colors = [_cmap.get(m, "#999999") for m in methods]
        labels = [_lmap.get(m, m) for m in methods]
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=stds, capsize=8, color=colors,
                      edgecolor="black", linewidth=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylabel(ylab)
        ax.set_title(f"{title} — Dense 1k (1 GW, 1 km)")
        ax.grid(axis="y", alpha=0.3)
        for bar, mean in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                    f"{mean:.1f}%", ha="center", va="bottom", fontsize=11, fontweight="bold")

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "dense1k_der_comparison.png"), dpi=150)
    plt.close(fig)
    print(f"  -> dense1k_der_comparison.png")


def plot_sf_histogram(runs, out_dir):
    """finalSF distribution per method."""
    methods = sorted(runs.keys())
    n_methods = len(methods)
    fig, axes = plt.subplots(1, max(n_methods, 1), figsize=(6 * max(n_methods, 1), 5),
                             squeeze=False)

    for i, m in enumerate(methods):
        ax = axes[0][i]
        all_sf = []
        for r in runs[m]:
            all_sf.extend([n["finalSF"] for n in r["nodes"]])
        sfs = range(7, 13)
        counts = [all_sf.count(sf) for sf in sfs]
        total = len(all_sf)
        pcts = [c / total * 100 if total else 0 for c in counts]
        _lmap = {"adropt": "ADRopt", "adrttn": "ADR-TTN", "adropt_eta2": "ADRopt η=2", "adropt_pow": "ADRopt +Pow", "adropt_eta2pow": "ADRopt η=2 +Pow", "adropt_powguard_r0.3": "ADRopt +Pow guard r=0.3", "adropt_powguard_r0.5": "ADRopt +Pow guard r=0.5", "adropt_powguard_r0.7": "ADRopt +Pow guard r=0.7", "adropt_nbfloor_t0.05": "ADRopt NbFloor t=0.05", "adropt_nbfloor_t0.10": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.1": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20", "adropt_nbfloor_t0.2": "ADRopt NbFloor t=0.20"}
        _cmap = {"adropt": "#1f77b4", "adrttn": "#ff7f0e", "adropt_eta2": "#2ca02c", "adropt_pow": "#9467bd", "adropt_eta2pow": "#d62728", "adropt_powguard_r0.3": "#8c564b", "adropt_powguard_r0.5": "#e377c2", "adropt_powguard_r0.7": "#7f7f7f", "adropt_nbfloor_t0.05": "#17becf", "adropt_nbfloor_t0.10": "#bcbd22", "adropt_nbfloor_t0.1": "#bcbd22", "adropt_nbfloor_t0.20": "#aec7e8", "adropt_nbfloor_t0.2": "#aec7e8", "adropt_nbeta": "#ffbb78", "adropt_all": "#98df8a", "nofec_nbeta": "#c49c94", "nofec_adrttn": "#f7b6d2"}
        label = _lmap.get(m, m)
        color = _cmap.get(m, "#999999")
        bars = ax.bar(sfs, pcts, color=color, edgecolor="black", linewidth=0.5)
        ax.set_xlabel("Final SF")
        ax.set_ylabel("% of EDs")
        ax.set_title(f"SF Distribution — {label}")
        ax.set_xticks(list(sfs))
        ax.set_ylim(0, 100)
        ax.grid(axis="y", alpha=0.3)
        for bar, pct in zip(bars, pcts):
            if pct > 1:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                        f"{pct:.0f}%", ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "dense1k_sf_distribution.png"), dpi=150)
    plt.close(fig)
    print(f"  -> dense1k_sf_distribution.png")


def plot_nbtrans_histogram(runs, out_dir):
    """finalNbTrans distribution per method."""
    methods = sorted(runs.keys())
    n_methods = len(methods)
    fig, axes = plt.subplots(1, max(n_methods, 1), figsize=(6 * max(n_methods, 1), 5),
                             squeeze=False)

    for i, m in enumerate(methods):
        ax = axes[0][i]
        all_nb = []
        for r in runs[m]:
            all_nb.extend([n["finalNbTrans"] for n in r["nodes"]])
        nbs = [1, 2, 3]
        counts = [all_nb.count(nb) for nb in nbs]
        total = len(all_nb)
        pcts = [c / total * 100 if total else 0 for c in counts]
        _lmap = {"adropt": "ADRopt", "adrttn": "ADR-TTN", "adropt_eta2": "ADRopt η=2", "adropt_pow": "ADRopt +Pow", "adropt_eta2pow": "ADRopt η=2 +Pow", "adropt_powguard_r0.3": "ADRopt +Pow guard r=0.3", "adropt_powguard_r0.5": "ADRopt +Pow guard r=0.5", "adropt_powguard_r0.7": "ADRopt +Pow guard r=0.7", "adropt_nbfloor_t0.05": "ADRopt NbFloor t=0.05", "adropt_nbfloor_t0.10": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.1": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20", "adropt_nbfloor_t0.2": "ADRopt NbFloor t=0.20"}
        _cmap = {"adropt": "#1f77b4", "adrttn": "#ff7f0e", "adropt_eta2": "#2ca02c", "adropt_pow": "#9467bd", "adropt_eta2pow": "#d62728", "adropt_powguard_r0.3": "#8c564b", "adropt_powguard_r0.5": "#e377c2", "adropt_powguard_r0.7": "#7f7f7f", "adropt_nbfloor_t0.05": "#17becf", "adropt_nbfloor_t0.10": "#bcbd22", "adropt_nbfloor_t0.1": "#bcbd22", "adropt_nbfloor_t0.20": "#aec7e8", "adropt_nbfloor_t0.2": "#aec7e8", "adropt_nbeta": "#ffbb78", "adropt_all": "#98df8a", "nofec_nbeta": "#c49c94", "nofec_adrttn": "#f7b6d2"}
        label = _lmap.get(m, m)
        color = _cmap.get(m, "#999999")
        bars = ax.bar(nbs, pcts, color=color, edgecolor="black", linewidth=0.5)
        ax.set_xlabel("Final NbTrans")
        ax.set_ylabel("% of EDs")
        ax.set_title(f"NbTrans Distribution — {label}")
        ax.set_xticks(nbs)
        ax.set_ylim(0, 100)
        ax.grid(axis="y", alpha=0.3)
        for bar, pct in zip(bars, pcts):
            if pct > 1:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                        f"{pct:.0f}%", ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "dense1k_nbtrans_distribution.png"), dpi=150)
    plt.close(fig)
    print(f"  -> dense1k_nbtrans_distribution.png")


def plot_sf_vs_distance(runs, out_dir):
    """finalSF vs distance from GW, one panel per method."""
    methods = sorted(runs.keys())
    n_methods = len(methods)
    fig, axes = plt.subplots(1, max(n_methods, 1), figsize=(7 * max(n_methods, 1), 5),
                             squeeze=False)

    for i, m in enumerate(methods):
        ax = axes[0][i]
        for r in runs[m]:
            dists = [n["dist"] for n in r["nodes"]]
            sfs = [n["finalSF"] for n in r["nodes"]]
            _cmap_sc = {"adropt": "#1f77b4", "adrttn": "#ff7f0e", "adropt_eta2": "#2ca02c", "adropt_pow": "#9467bd", "adropt_eta2pow": "#d62728", "adropt_powguard_r0.3": "#8c564b", "adropt_powguard_r0.5": "#e377c2", "adropt_powguard_r0.7": "#7f7f7f", "adropt_nbfloor_t0.05": "#17becf", "adropt_nbfloor_t0.10": "#bcbd22", "adropt_nbfloor_t0.1": "#bcbd22", "adropt_nbfloor_t0.20": "#aec7e8", "adropt_nbfloor_t0.2": "#aec7e8", "adropt_nbeta": "#ffbb78", "adropt_all": "#98df8a", "nofec_nbeta": "#c49c94", "nofec_adrttn": "#f7b6d2"}
            ax.scatter(dists, sfs, s=3, alpha=0.3, color=_cmap_sc.get(m, "#999999"))
        _lmap_sc = {"adropt": "ADRopt", "adrttn": "ADR-TTN", "adropt_eta2": "ADRopt η=2", "adropt_pow": "ADRopt +Pow", "adropt_eta2pow": "ADRopt η=2 +Pow", "adropt_powguard_r0.3": "ADRopt +Pow guard r=0.3", "adropt_powguard_r0.5": "ADRopt +Pow guard r=0.5", "adropt_powguard_r0.7": "ADRopt +Pow guard r=0.7", "adropt_nbfloor_t0.05": "ADRopt NbFloor t=0.05", "adropt_nbfloor_t0.10": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.1": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20", "adropt_nbfloor_t0.2": "ADRopt NbFloor t=0.20"}
        label = _lmap_sc.get(m, m)
        ax.set_xlabel("Distance from GW (m)")
        ax.set_ylabel("Final SF")
        ax.set_title(f"SF vs Distance — {label}")
        ax.set_yticks(range(7, 13))
        ax.set_ylim(6.5, 12.5)
        ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "dense1k_sf_vs_distance.png"), dpi=150)
    plt.close(fig)
    print(f"  -> dense1k_sf_vs_distance.png")


def plot_adr_commands_histogram(runs, out_dir):
    """receivedADRCommands distribution per method."""
    methods = sorted(runs.keys())
    n_methods = len(methods)
    fig, axes = plt.subplots(1, max(n_methods, 1), figsize=(7 * max(n_methods, 1), 5),
                             squeeze=False)

    for i, m in enumerate(methods):
        ax = axes[0][i]
        all_cmds = []
        for r in runs[m]:
            all_cmds.extend([n["receivedADRCommands"] for n in r["nodes"]])
        _lmap = {"adropt": "ADRopt", "adrttn": "ADR-TTN", "adropt_eta2": "ADRopt η=2", "adropt_pow": "ADRopt +Pow", "adropt_eta2pow": "ADRopt η=2 +Pow", "adropt_powguard_r0.3": "ADRopt +Pow guard r=0.3", "adropt_powguard_r0.5": "ADRopt +Pow guard r=0.5", "adropt_powguard_r0.7": "ADRopt +Pow guard r=0.7", "adropt_nbfloor_t0.05": "ADRopt NbFloor t=0.05", "adropt_nbfloor_t0.10": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.1": "ADRopt NbFloor t=0.10", "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20", "adropt_nbfloor_t0.2": "ADRopt NbFloor t=0.20"}
        _cmap = {"adropt": "#1f77b4", "adrttn": "#ff7f0e", "adropt_eta2": "#2ca02c", "adropt_pow": "#9467bd", "adropt_eta2pow": "#d62728", "adropt_powguard_r0.3": "#8c564b", "adropt_powguard_r0.5": "#e377c2", "adropt_powguard_r0.7": "#7f7f7f", "adropt_nbfloor_t0.05": "#17becf", "adropt_nbfloor_t0.10": "#bcbd22", "adropt_nbfloor_t0.1": "#bcbd22", "adropt_nbfloor_t0.20": "#aec7e8", "adropt_nbfloor_t0.2": "#aec7e8", "adropt_nbeta": "#ffbb78", "adropt_all": "#98df8a", "nofec_nbeta": "#c49c94", "nofec_adrttn": "#f7b6d2"}
        label = _lmap.get(m, m)
        color = _cmap.get(m, "#999999")
        ax.hist(all_cmds, bins=range(0, max(all_cmds or [1]) + 2), color=color,
                edgecolor="black", linewidth=0.3, alpha=0.8)
        mean_cmds = np.mean(all_cmds) if all_cmds else 0
        ax.axvline(mean_cmds, color="red", linestyle="--", linewidth=1.5,
                   label=f"mean={mean_cmds:.1f}")
        ax.set_xlabel("ADR Commands Received")
        ax.set_ylabel("Count (EDs × reps)")
        ax.set_title(f"ADR Commands — {label}")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "dense1k_adr_commands.png"), dpi=150)
    plt.close(fig)
    print(f"  -> dense1k_adr_commands.png")


def print_summary(runs, out_dir):
    """Print and save summary table."""
    lines = []
    header = (f"{'Method':<10} {'Rep':>3} {'DER_raw%':>9} {'DER_FEC%':>9} "
              f"{'meanSF':>7} {'meanNb':>7} {'ADRcmds':>8} "
              f"{'GW_fwd':>7} {'GW_drop':>8} {'Collis':>7}")
    lines.append(header)
    lines.append("-" * len(header))

    for m in sorted(runs.keys()):
        for r in runs[m]:
            sfs = [n["finalSF"] for n in r["nodes"]]
            nbs = [n["finalNbTrans"] for n in r["nodes"]]
            cmds = [n["receivedADRCommands"] for n in r["nodes"]]
            gw = r["gw"]
            lines.append(
                f"{m:<10} {r['rep']:>3} {r['der_raw']*100:>8.2f}% {r['der_fec']*100:>8.2f}% "
                f"{np.mean(sfs):>7.2f} {np.mean(nbs):>7.2f} {np.mean(cmds):>8.1f} "
                f"{gw.get('forwardedDown', 0):>7} {gw.get('droppedDC', 0):>8} "
                f"{gw.get('collisions', 0):>7}"
            )

    txt = "\n".join(lines)
    print(f"\n{txt}\n")
    with open(os.path.join(out_dir, "dense1k_summary.txt"), "w") as f:
        f.write(txt + "\n")
    print(f"  -> dense1k_summary.txt")


def main():
    ap = argparse.ArgumentParser(description="Dense1k scenario analysis")
    ap.add_argument("--results", default=RESULTS_DIR, help="results directory")
    ap.add_argument("--scenario", choices=["dense1k", "holdout", "rw", "all"],
                    default="dense1k",
                    help="which scenario's arms to plot (default: dense1k). "
                         "'all' = legacy blended output (every arm in one dir).")
    ap.add_argument("--output", "-o", default=None,
                    help="output directory for plots (default: derived from --scenario)")
    ap.add_argument("--etichete-ns3", action="store_true",
                    help="2026-10-06: label every .sca with the ns-3 arm names (load_common), "
                         "for the final-campaign folders")
    ap.add_argument("--brate", default=None,
                    help="comma-separated arm labels to keep (after labelling)")
    args = ap.parse_args()

    out_dir = args.output or SCENARIO_OUT[args.scenario]
    os.makedirs(out_dir, exist_ok=True)
    keep = [b.strip() for b in args.brate.split(",") if b.strip()] if args.brate else None
    loaded = load_common(args.results, keep) if args.etichete_ns3 else load_all(args.results)
    runs = filter_by_scenario(loaded, args.scenario)
    if keep:
        runs = {m: runs[m] for m in keep if m in runs}

    if not runs:
        print(f"No '{args.scenario}' arms found in {args.results}")
        sys.exit(1)

    print(f"Scenario: {args.scenario}")
    print(f"Loaded methods: {', '.join(sorted(runs.keys()))}")
    for m in sorted(runs.keys()):
        print(f"  {m}: {len(runs[m])} reps")

    plot_bar_comparison(runs, out_dir)
    plot_sf_histogram(runs, out_dir)
    plot_nbtrans_histogram(runs, out_dir)
    plot_sf_vs_distance(runs, out_dir)
    plot_adr_commands_histogram(runs, out_dir)
    print_summary(runs, out_dir)

    print(f"\nAll outputs in: {out_dir}")


if __name__ == "__main__":
    main()
