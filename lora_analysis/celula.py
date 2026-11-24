#!/usr/bin/env python3
"""Celula densa, topologia de verificare si pornirea flotei: bratele unei rulari, comparate.

  python3 -m lora_analysis celula --run <folder run_dense1k_* | run_holdout_*> [-o <folder>]
  python3 -m lora_analysis celula --sim flora --run <folder cu .sca> [--scenario dense1k|holdout|rw|all]
                                  [--etichete-ns3] [--brate <brat>,<brat>,...] [-o <folder>]

ns-3: fara --run ia cea mai noua rulare run_dense1k_* din --results (fara pornirea flotei, run_dense1k_rw_*,
care e alt scenariu). FLoRa: folderul cu .sca (implicit --results, simulations/results); bratele mai multor
scenarii stau in acelasi folder, deci --scenario le alege (implicit dense1k): ho_* = topologia de
verificare, rw_* = pornirea flotei, restul = celula densa, all = toate. Cu --etichete-ns3 fiecare .sca
primeste numele bratului din ns-3 (lora_analysis.flora.label_of: campania finala), altfel tiparele vechi
ale numelor (arhiva din august). --brate pastreaza numai bratele date (si in ns-3).
Scrie, cu aceleasi figuri pentru ambele simulatoare:
  dense1k_der_comparison.png      livrarea (DER_extr) si eroarea (DER_err) pe brat, media +/- abaterea
  dense1k_sf_distribution.png     SF-ul final, % din dispozitive, pe brat
  dense1k_nbtrans_distribution.png  NbTrans final
  dense1k_sf_vs_distance.png      SF-ul final fata de distanta pana la poarta
  dense1k_adr_commands.png        comenzile ADR primite, pe dispozitiv
  dense1k_summary.txt             pe repetitie; ns-3: livrare, eroare, PLR, mac_sent; FLoRa: livrarea bruta
                                  si dupa decodare, SF / NbTrans / comenzi medii, comenzile trimise si
                                  pierdute la poarta, coliziunile
Figurile pe dispozitive cer, in ns-3, _nodes.csv (rularile din iulie incoace). Pe topologia de verificare
bratele apar ca ho_<brat>_<fec|nofec> (ns-3, FLoRa fara --etichete-ns3) sau ho_<brat>_fec<true|false>
(FLoRa cu --etichete-ns3).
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

from . import flora, ns3  # noqa: E402

DEFAULT_RESULTS = "/home/andrei/dev/rezultate/ns3/results"
DEFAULT_OUT = "/home/andrei/dev/rezultate/analize/ned_topology/dense1k_plots_ns3"
FLORA_RESULTS = flora.RESULTS
FLORA_OUT = {
    "dense1k": "/home/andrei/dev/rezultate/analize/ned_topology/dense1k_plots_flora",
    "holdout": "/home/andrei/dev/rezultate/analize/ned_topology/holdout_plots_flora",
    "rw": "/home/andrei/dev/rezultate/analize/ned_topology/dense1k_plots_flora_rw",
    "all": "/home/andrei/dev/rezultate/analize/ned_topology/dense1k_plots",   # toate bratele intr-un folder (vechi)
}
SIMNAME = {"ns3": "ns-3", "flora": "FLoRa"}

CMAP = {
    "adropt": "#1f77b4",
    "adrttn": "#ff7f0e",
    "adropt_eta2": "#2ca02c",
    "adropt_pow": "#9467bd",
    "adropt_eta2pow": "#d62728",
    "adropt_powguard_r0.3": "#8c564b",
    "adropt_powguard_r0.5": "#e377c2",
    "adropt_powguard_r0.7": "#637939",
    "adropt_nbfloor_t0.05": "#17becf",
    "adropt_nbfloor_t0.10": "#bcbd22",
    "adropt_nbfloor_t0.1": "#bcbd22",
    "adropt_nbfloor_t0.20": "#aec7e8",
    "adropt_nbfloor_t0.2": "#aec7e8",
    "adropt_nbeta": "#ffbb78",
    "adropt_all": "#98df8a",
    "adropt_nbeta_nofec": "#c49c94",
    "adrttn_nofec": "#f7b6d2",
    "nofec_nbeta": "#c49c94",      # FLoRa, numele vechi (arhiva din august)
    "nofec_adrttn": "#f7b6d2",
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
    "adropt_nbfloor_t0.1": "ADRopt NbFloor t=0.10",
    "adropt_nbfloor_t0.20": "ADRopt NbFloor t=0.20",
    "adropt_nbfloor_t0.2": "ADRopt NbFloor t=0.20",
    "adropt_nbeta": "ADRopt η=2+NbFloor",
    "adropt_all": "ADRopt ALL fixes",
    "adropt_nbeta_nofec": "ADRopt nbeta NO-FEC",
    "adrttn_nofec": "ADR-TTN NO-FEC",
    "nofec_nbeta": "ADRopt nbeta NO-FEC",
    "nofec_adrttn": "ADR-TTN NO-FEC",
}
# culorile bratelor din afara CMAP (verificarea ho_*, pornirea flotei rw_*, bratele campaniei finale);
# fara gri, ca bratele sa nu iasa necolorate
PALETTE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf",
           "#bcbd22", "#393b79", "#ad494a", "#637939", "#8c6d31", "#7b4173", "#3182bd", "#e6550d",
           "#31a354", "#756bb1", "#843c39", "#de9ed6"]


def arm_colors(methods):
    """{brat: culoare}: CMAP pentru bratele cunoscute, PALETTE in ordinea alfabetica pentru celelalte,
    fara culorile deja luate; aceleasi brate primesc aceleasi culori in toate figurile rularii."""
    out = {m: CMAP[m] for m in methods if m in CMAP}
    free = [c for c in PALETTE if c not in out.values()] or PALETTE
    for i, m in enumerate(sorted(m for m in methods if m not in CMAP)):
        out[m] = free[i % len(free)]
    return out

# FLoRa fara --etichete-ns3: tiparele vechi ale numelor .sca (arhiva din august) -> brat
FLORA_LEGACY = [
    ("dense1k_eta2pow-rep*.sca", r"dense1k_eta2pow-rep(\d+)\.sca", "adropt_eta2pow"),
    ("dense1k_eta2-rep*.sca", r"dense1k_eta2-rep(\d+)\.sca", "adropt_eta2"),
    ("dense1k_pow-rep*.sca", r"dense1k_pow-rep(\d+)\.sca", "adropt_pow"),
    ("dense1k_nbeta-rep*.sca", r"dense1k_nbeta-rep(\d+)\.sca", "adropt_nbeta"),
    ("dense1k_all-rep*.sca", r"dense1k_all-rep(\d+)\.sca", "adropt_all"),
]


# ------------------------------------------------------------------ citirea
def latest_run_dir(results_dir):
    """Cea mai noua rulare ns-3 run_dense1k_*, fara pornirea flotei (run_dense1k_rw_*: alt scenariu, SF12
    la pornire, axa portilor), care altfel ar fi luata drept ultima rulare."""
    runs = [d for d in sorted(glob.glob(os.path.join(results_dir, "run_dense1k_*")))
            if "run_dense1k_rw_" not in os.path.basename(d)]
    if not runs:
        return None
    return runs[-1]


def load_ns3(run_dir):
    """{brat: [{"der_extr", "der_err", "plr", "mac_sent", "mac_received", "rep", "nodes"}]} dintr-o rulare
    ns-3; topologia de verificare (<brat>_fec<b>) devine ho_<brat>_<fec|nofec>."""
    runs = defaultdict(list)
    for arm, rep, path in ns3.summary_paths(run_dir):
        mh = re.match(r"(.+)_fec(true|false)$", arm)
        if mh:
            arm = "ho_%s_%s" % (mh.group(1), "fec" if mh.group(2) == "true" else "nofec")
        r = ns3.summary(path)
        if r is None:
            continue
        runs[arm].append({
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
        })
    return runs


def _flora_run(sca, method, rep):
    info = flora.extract(sca)
    info["method"] = method
    info["rep"] = rep
    return info


def load_flora(folder, keep=None, ns3_labels=False):
    """{brat: [flora.extract() cu "method", "rep"]} din .sca-urile folderului. Cu ns3_labels, numele
    bratelor din ns-3 (flora.label_of; topologia de verificare cu prefixul ho_) pentru fiecare .sca, iar
    cu keep numai acele brate se citesc (fisierele dense au ~28 MB); altfel tiparele vechi ale numelor."""
    runs = defaultdict(list)
    if ns3_labels:
        for sca in sorted(glob.glob(os.path.join(folder, "*.sca"))):
            m = flora.REP.match(os.path.basename(sca))
            lbl = flora.label_of(m.group(1)) if m else None
            if not lbl:
                continue
            method = "ho_" + lbl if m.group(1).startswith("holdout_") else lbl
            if keep and method not in keep:
                continue
            runs[method].append(_flora_run(sca, method, int(m.group(2))))
        return runs
    for glob_pat, regex, method in FLORA_LEGACY:
        for sca in sorted(glob.glob(os.path.join(folder, glob_pat))):
            m = re.match(regex, os.path.basename(sca))
            if m:
                runs[method].append(_flora_run(sca, method, int(m.group(1))))
    # garda puterii: dense1k_powguard-r<raport>-rep<k>.sca, un brat pe raport
    for sca in sorted(glob.glob(os.path.join(folder, "dense1k_powguard-r*-rep*.sca"))):
        m = re.match(r"dense1k_powguard-r([0-9.]+)-rep(\d+)\.sca", os.path.basename(sca))
        if m:
            method = "adropt_powguard_r%s" % m.group(1).rstrip(".")
            runs[method].append(_flora_run(sca, method, int(m.group(2))))
    # pragul NbTrans: dense1k_nbfloor-t<prag>-rep<k>.sca, un brat pe prag
    for sca in sorted(glob.glob(os.path.join(folder, "dense1k_nbfloor-t*-rep*.sca"))):
        m = re.match(r"dense1k_nbfloor-t([0-9.]+)-rep(\d+)\.sca", os.path.basename(sca))
        if m:
            method = "adropt_nbfloor_t%s" % m.group(1).rstrip(".")
            runs[method].append(_flora_run(sca, method, int(m.group(2))))
    # topologia de verificare: holdout_<brat>-fec<true|false>-rep<k>.sca
    for sca in sorted(glob.glob(os.path.join(folder, "holdout_*-fec*-rep*.sca"))):
        m = re.match(r"holdout_([a-z]+)-fec(true|false)-rep(\d+)\.sca", os.path.basename(sca))
        if m:
            method = "ho_%s_%s" % (m.group(1), "fec" if m.group(2) == "true" else "nofec")
            runs[method].append(_flora_run(sca, method, int(m.group(3))))
    # pornirea flotei: dense1k_rw_<brat>-gw<g>-rep<k>.sca, un brat pe (brat, porti)
    for sca in sorted(glob.glob(os.path.join(folder, "dense1k_rw_*-gw*-rep*.sca"))):
        m = re.match(r"dense1k_rw_([a-z]+)-gw(\d+)-rep(\d+)\.sca", os.path.basename(sca))
        if m:
            method = "rw_%s_gw%s" % (m.group(1), m.group(2))
            runs[method].append(_flora_run(sca, method, int(m.group(3))))
    # fara codare: dense1k_nofec-"<metoda>"-rep<k>.sca (bratul adropt = configuratia nbeta)
    for sca in sorted(glob.glob(os.path.join(folder, "dense1k_nofec-*-rep*.sca"))):
        m = re.match(r'dense1k_nofec-"?([^"]+)"?-rep(\d+)\.sca', os.path.basename(sca))
        if m:
            method = "nofec_nbeta" if m.group(1) == "adropt" else "nofec_%s" % m.group(1)
            runs[method].append(_flora_run(sca, method, int(m.group(2))))
    # bratele de baza: dense1k-"<metoda>"-rep<k>.sca (adropt / adrttn)
    for sca in sorted(glob.glob(os.path.join(folder, "dense1k-*-rep*.sca"))):
        m = re.match(r'dense1k-"?([^"]+)"?-rep(\d+)\.sca', os.path.basename(sca))
        if m:
            runs[m.group(1)].append(_flora_run(sca, m.group(1), int(m.group(2))))
    return runs


def filter_by_scenario(runs, scenario):
    """Numai bratele unui scenariu, dupa prefixul numelui: ho_* = topologia de verificare, rw_* =
    pornirea flotei, restul = celula densa; all = toate."""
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


# ------------------------------------------------------------------ figurile
def _per_arm(runs, width, draw):
    """O figura cu un panou pe brat, in ordinea alfabetica a bratelor, pe randuri de cel mult 4 panouri
    (3 cand numarul bratelor se imparte la 3 si nu la 4, ex. pornirea flotei: 3 metode x 3 porti)."""
    methods = sorted(runs.keys())
    n = max(len(methods), 1)
    ncols = n if n <= 4 else (3 if n % 3 == 0 and n % 4 else 4)
    nrows = -(-n // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(width * ncols, 4.5 * nrows), squeeze=False)
    flat = axes.ravel()
    for ax, m in zip(flat, methods):
        draw(ax, m)
    for ax in flat[len(methods):]:
        ax.set_visible(False)
    fig.tight_layout()
    return fig


def _save(fig, out_dir, name):
    out = os.path.join(out_dir, name)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  -> {out}")


def plot_sf_histogram(runs, out_dir):
    col = arm_colors(runs)

    def draw(ax, m):
        all_sf = [nd["finalSF"] for r in runs[m] for nd in r["nodes"]]
        sfs = range(7, 13)
        total = len(all_sf) or 1
        pcts = [100.0 * all_sf.count(sf) / total for sf in sfs]
        ax.bar(sfs, pcts, color=col[m], edgecolor="black", linewidth=0.5)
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
    col = arm_colors(runs)

    def draw(ax, m):
        all_nb = [nd["finalNbTrans"] for r in runs[m] for nd in r["nodes"]]
        nbs = [1, 2, 3]
        total = len(all_nb) or 1
        pcts = [100.0 * all_nb.count(nb) / total for nb in nbs]
        ax.bar(nbs, pcts, color=col[m], edgecolor="black", linewidth=0.5)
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
    col = arm_colors(runs)

    def draw(ax, m):
        for r in runs[m]:
            ax.scatter([nd["dist"] for nd in r["nodes"]], [nd["finalSF"] for nd in r["nodes"]],
                       s=6, alpha=0.5, color=col[m])
        ax.set_xlabel("Distance from GW (m)")
        ax.set_ylabel("Final SF")
        ax.set_title(f"SF vs Dist — {LMAP.get(m, m)}", fontsize=9)
        ax.set_yticks(range(7, 13))
        ax.set_ylim(6.5, 12.5)
        ax.grid(True, alpha=0.3)
    _save(_per_arm(runs, 5, draw), out_dir, "dense1k_sf_vs_distance.png")


def plot_adr_commands_histogram(runs, out_dir):
    col = arm_colors(runs)

    def draw(ax, m):
        cmds = [nd["receivedADRCommands"] for r in runs[m] for nd in r["nodes"]]
        upper = max(cmds or [1]) + 2
        ax.hist(cmds, bins=range(0, upper), color=col[m],
                edgecolor="black", linewidth=0.3, alpha=0.85)
        mn = np.mean(cmds) if cmds else 0
        ax.axvline(mn, color="black", linestyle="--", linewidth=1.5, label=f"mean={mn:.1f}")
        ax.set_xlabel("ADR Commands Received")
        ax.set_ylabel("Count (EDs × reps)")
        ax.set_title(f"ADR Cmds — {LMAP.get(m, m)}", fontsize=9)
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
    _save(_per_arm(runs, 5, draw), out_dir, "dense1k_adr_commands.png")


def plot_bar_comparison(runs, out_dir, simname="ns-3", source=""):
    """Livrarea si eroarea pe brat, media +/- abaterea repetitiilor, cu bare orizontale (numele bratelor
    raman lizibile oricate ar fi); titlul numeste simulatorul si setul (source)."""
    methods = sorted(runs.keys())
    if not methods:
        return
    col = arm_colors(methods)
    y = np.arange(len(methods))
    fig, axes = plt.subplots(1, 2, figsize=(14, max(3.5, 0.4 * len(methods) + 1.8)), sharey=True)
    for ax, metric, title, xlab in [
        (axes[0], "der_extr", "Data Delivery Rate", "DER_extr (%)"),
        (axes[1], "der_err", "Data Error Rate", "DER_err (%)"),
    ]:
        means = np.array([np.mean([r[metric] * 100 for r in runs[m]]) for m in methods])
        stds = np.array([np.std([r[metric] * 100 for r in runs[m]]) for m in methods])
        ax.barh(y, means, xerr=stds, capsize=4, color=[col[m] for m in methods],
                edgecolor="black", linewidth=0.5)
        ends = means + stds
        top = float(np.nanmax(ends)) if np.isfinite(ends).any() else 1.0
        for yi, end, mean in zip(y, ends, means):
            if np.isfinite(end):
                ax.text(end + 0.01 * top, yi, f"{mean:.2f}%", va="center", fontsize=8)
        ax.set_xlim(0, top * 1.15 if top > 0 else 1.0)
        ax.set_xlabel(xlab)
        ax.set_title(title)
        ax.grid(axis="x", alpha=0.3)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([LMAP.get(m, m) for m in methods], fontsize=8)
    axes[0].invert_yaxis()
    fig.suptitle(f"{simname} — {source}" if source else simname, fontsize=10)
    fig.tight_layout()
    _save(fig, out_dir, "dense1k_der_comparison.png")


# ------------------------------------------------------------------ tabelul pe repetitii
def _write_summary(lines, out_dir):
    txt = "\n".join(lines)
    print("\n" + txt + "\n")
    with open(os.path.join(out_dir, "dense1k_summary.txt"), "w") as f:
        f.write(txt + "\n")
    print("  -> dense1k_summary.txt")


def summary_ns3(runs, out_dir):
    hdr = f"{'Arm':<26} {'Rep':>3} {'DER_extr%':>10} {'DER_err%':>10} {'PLR%':>7} {'mac_sent':>10}"
    lines = [hdr, "-" * len(hdr)]
    for arm in sorted(runs.keys()):
        for r in runs[arm]:
            lines.append(f"{arm:<26} {r['rep']:>3} {r['der_extr']*100:>9.2f}% "
                         f"{r['der_err']*100:>9.2f}% {r['plr']*100:>6.2f}% "
                         f"{r['mac_sent']:>10}")
    _write_summary(lines, out_dir)


def summary_flora(runs, out_dir):
    hdr = (f"{'Method':<10} {'Rep':>3} {'DER_raw%':>9} {'DER_FEC%':>9} "
           f"{'meanSF':>7} {'meanNb':>7} {'ADRcmds':>8} "
           f"{'GW_fwd':>7} {'GW_drop':>8} {'Collis':>7}")
    lines = [hdr, "-" * len(hdr)]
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
                f"{gw.get('collisions', 0):>7}")
    _write_summary(lines, out_dir)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis celula",
                                 description="bratele unei rulari: livrare, SF, NbTrans, comenzi ADR")
    ap.add_argument("--sim", choices=("ns3", "flora"), default="ns3", help="simulatorul (implicit ns3)")
    ap.add_argument("--run", "--run-dir", dest="run", default=None,
                    help="ns-3: folderul rularii (implicit cea mai noua run_dense1k_* din --results); "
                         "FLoRa: folderul cu .sca (implicit --results)")
    ap.add_argument("--results", default=None,
                    help="ns-3: folderul cu rularile (implicit %s); FLoRa: folderul cu .sca (implicit %s)"
                         % (DEFAULT_RESULTS, FLORA_RESULTS))
    ap.add_argument("--scenario", choices=["dense1k", "holdout", "rw", "all"], default=None,
                    help="numai bratele scenariului, dupa prefixul numelui (ho_ verificare, rw_ pornirea "
                         "flotei, restul celula densa); implicit FLoRa dense1k, ns-3 all")
    ap.add_argument("--etichete-ns3", action="store_true",
                    help="FLoRa: numele bratelor din ns-3 pentru fiecare .sca (campania finala); altfel "
                         "tiparele vechi ale numelor (arhiva din august)")
    ap.add_argument("--brate", default=None, help="bratele pastrate, separate prin virgula (dupa etichetare)")
    ap.add_argument("--output", "-o", default=None,
                    help="folderul de iesire (implicit ns-3 %s; FLoRa dupa --scenario, %s)"
                         % (DEFAULT_OUT, FLORA_OUT["dense1k"]))
    args = ap.parse_args(argv)
    keep = [b.strip() for b in args.brate.split(",") if b.strip()] if args.brate else None

    if args.sim == "ns3":
        run_dir = args.run or latest_run_dir(args.results or DEFAULT_RESULTS)
        if run_dir is None or not os.path.isdir(run_dir):
            print(f"No run_dense1k_* directory found under {args.results or DEFAULT_RESULTS}")
            sys.exit(1)
        print(f"Analyzing: {run_dir}")
        out = args.output or DEFAULT_OUT
        os.makedirs(out, exist_ok=True)
        runs = load_ns3(run_dir)
        if args.scenario:
            runs = filter_by_scenario(runs, args.scenario)
        missing = f"No CSV files found in {run_dir}/summaries"
        source = os.path.basename(os.path.normpath(run_dir))
    else:
        folder = args.run or args.results or FLORA_RESULTS
        scenario = args.scenario or "dense1k"
        out = args.output or FLORA_OUT[scenario]
        os.makedirs(out, exist_ok=True)
        runs = filter_by_scenario(load_flora(folder, keep, args.etichete_ns3), scenario)
        missing = f"No '{scenario}' arms found in {folder}"
        source = f"{os.path.normpath(folder)}, {scenario}"
    if keep:
        runs = {m: runs[m] for m in keep if m in runs}
    if not runs:
        print(missing)
        sys.exit(1)
    if args.sim == "flora":
        print(f"Scenario: {scenario}")
    print(f"Loaded arms: {', '.join(sorted(runs.keys()))}")
    for m in sorted(runs.keys()):
        print(f"  {m}: {len(runs[m])} reps")

    plot_bar_comparison(runs, out, SIMNAME[args.sim], source)
    # figurile pe dispozitive numai daca exista dispozitivele (rularile ns-3 vechi nu au _nodes.csv)
    if any(r["nodes"] for arm in runs.values() for r in arm):
        plot_sf_histogram(runs, out)
        plot_nbtrans_histogram(runs, out)
        plot_sf_vs_distance(runs, out)
        plot_adr_commands_histogram(runs, out)
    else:
        print("  (no per-device results found — skipping per-ED plots; ns-3: rerun the sweep with the "
              "updated adropt.cc to get _nodes.csv)")
    (summary_flora if args.sim == "flora" else summary_ns3)(runs, out)
    print(f"\nAll outputs in: {out}")


if __name__ == "__main__":
    main()
