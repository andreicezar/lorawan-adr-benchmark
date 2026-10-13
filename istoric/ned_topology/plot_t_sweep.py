#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plot_t_sweep.py — the NbTrans-floor threshold on its own axis.

The dense1k analyzers treat every arm as a category, so the three `nbfloor_t*`
runs appear as three unrelated bars.  They are not unrelated: they are one
parameter at three values.  Put that parameter on the x-axis and the shape of
the sweep becomes readable — including the fact that ns-3's top two points are
a plateau, not a slope.

t is an INPUT: each run has one fixed value, set in the scenario .ini
(`adrOptNbTransFloorPer = ${thr=...}`).  Nothing here is measured from a run
except the y values.

Reads the two `dense1k_summary.txt` files; writes one PNG.

Usage:
    python3 ~/dev/ned_topology/plot_t_sweep.py
"""
from __future__ import annotations

import re
import statistics as st
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path.home() / "dev" / "ned_topology"
NS3 = ROOT / "dense1k_plots_ns3" / "dense1k_summary.txt"
FLORA = ROOT / "dense1k_plots_flora" / "dense1k_summary.txt"
OUT = ROOT / "t_sweep_nbfloor.png"

T_VALUES = [0.05, 0.10, 0.20]


def load(path: Path, cols: dict[str, int]) -> dict[str, dict[str, float]]:
    """arm -> {metric: mean over reps}.  Columns are given by index."""
    raw: dict[str, dict[str, list[float]]] = {}
    for line in path.read_text().splitlines():
        p = line.split()
        if len(p) < 3 or not p[1].isdigit():
            continue
        d = raw.setdefault(p[0], {})
        for name, i in cols.items():
            d.setdefault(name, []).append(float(p[i].rstrip("%")))
    return {arm: {k: st.mean(v) for k, v in m.items()} for arm, m in raw.items()}


def spread(path: Path, col: int) -> dict[str, float]:
    raw: dict[str, list[float]] = {}
    for line in path.read_text().splitlines():
        p = line.split()
        if len(p) < 3 or not p[1].isdigit():
            continue
        raw.setdefault(p[0], []).append(float(p[col].rstrip("%")))
    return {a: (st.stdev(v) if len(v) > 1 else 0.0) for a, v in raw.items()}


def main() -> None:
    ns = load(NS3, {"der": 2, "frames": 5})
    ns_sd = spread(NS3, 2)
    fl = load(FLORA, {"der": 3, "nb": 5})
    fl_sd = spread(FLORA, 3)

    ns_der = [ns["adropt_nbfloor_t%.2f" % t]["der"] for t in T_VALUES]
    ns_err = [ns_sd["adropt_nbfloor_t%.2f" % t] for t in T_VALUES]
    ns_fr = [ns["adropt_nbfloor_t%.2f" % t]["frames"] / 1000.0 for t in T_VALUES]
    fl_der = [fl["adropt_nbfloor_t%.2f" % t]["der"] for t in T_VALUES]
    fl_err = [fl_sd["adropt_nbfloor_t%.2f" % t] for t in T_VALUES]

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))

    # --- ns-3 delivery: the plateau ---------------------------------------
    a = ax[0]
    a.errorbar(T_VALUES, ns_der, yerr=ns_err, marker="o", ms=8, lw=2,
               capsize=5, color="#1f77b4", label="ADRopt + prag")
    a.axhline(ns["adrttn"]["der"], ls="--", lw=1.6, color="k",
              label="ADR-TTN (referință)")
    a.axhline(ns["adropt"]["der"], ls=":", lw=1.6, color="#888888",
              label="ADRopt fără prag")
    a.annotate("platou:\nt=0,05 și t=0,10 identice\n(diferență 0,006 pp, sub dispersie)",
               xy=(0.075, 99.37), xytext=(0.105, 98.75),
               fontsize=9, ha="left",
               arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.4),
               color="#c0392b")
    a.set_title("ns-3 — fără saturare downlink", fontsize=11, fontweight="bold")
    a.set_ylabel("Livrare DER_extr [%]")
    a.legend(fontsize=8, loc="lower left")

    # --- FLoRa delivery: the slope -----------------------------------------
    a = ax[1]
    a.errorbar(T_VALUES, fl_der, yerr=fl_err, marker="s", ms=8, lw=2,
               capsize=5, color="#ff7f0e", label="ADRopt + prag")
    a.axhline(fl["adrttn"]["der"], ls="--", lw=1.6, color="k",
              label="ADR-TTN (referință)")
    a.axhline(fl["adropt"]["der"], ls=":", lw=1.6, color="#888888",
              label="ADRopt fără prag")
    a.annotate("pantă monotonă,\ndar plafonată de\nsaturarea downlink-ului",
               xy=(0.15, 85.6), xytext=(0.088, 83.9),
               fontsize=9, ha="left",
               arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.4),
               color="#c0392b")
    a.set_title("FLoRa — cu saturare downlink", fontsize=11, fontweight="bold")
    a.set_ylabel("Livrare DER_FEC [%]")
    a.legend(fontsize=8, loc="lower left")

    # --- the cost side ------------------------------------------------------
    a = ax[2]
    a.plot(T_VALUES, ns_fr, marker="D", ms=8, lw=2, color="#2ca02c")
    a.axhline(ns["adrttn"]["frames"] / 1000.0, ls="--", lw=1.6, color="k",
              label="ADR-TTN (referință)")
    for t, f in zip(T_VALUES, ns_fr):
        a.annotate("%.0f mii" % f, xy=(t, f), xytext=(0, 9),
                   textcoords="offset points", ha="center", fontsize=9)
    a.annotate("t=0,05 costă +5,7% cadre\nfață de t=0,10,\npentru aceeași livrare",
               xy=(0.05, ns_fr[0]), xytext=(0.083, 300),
               fontsize=9, ha="left",
               arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.4),
               color="#c0392b")
    a.set_title("Costul în airtime (ns-3)", fontsize=11, fontweight="bold")
    a.set_ylabel("Cadre transmise [mii]")
    a.legend(fontsize=8, loc="lower right")

    for a in ax:
        a.set_xlabel("t — pragul PER care armează podeaua NbTrans\n"
                     "(intrare de configurare, constantă pe rulare)")
        a.set_xticks(T_VALUES)
        a.set_xticklabels(["0,05", "0,10", "0,20"])
        a.grid(alpha=0.3)
        a.invert_xaxis()  # aggressive (low t) on the left

    fig.suptitle("Baleierea pragului t — trei rulări, o singură valoare fixă în fiecare "
                 "(dense1k, 1000 disp., 1 GW, 3 repetiții)",
                 fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(OUT, dpi=150)
    print("written:", OUT)
    for t, d, e, f in zip(T_VALUES, ns_der, ns_err, ns_fr):
        print("  t=%.2f  ns-3 DER %.3f +- %.3f   frames %.1f mii" % (t, d, e, f))


if __name__ == "__main__":
    main()
