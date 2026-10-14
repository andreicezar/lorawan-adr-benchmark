# -*- coding: utf-8 -*-
"""Paired ns-3 / FLoRa outcome figures of article 1 (formerly tools/compare_outcome_figs.py).

The analyzers already draw one outcome_distribution.png per simulator.  What
the paper argues is the *comparison* between them, so this script reads the
same data through the analyzers' own loaders — the classification is therefore
identical to their figures by construction — and draws one figure per scenario
with both simulators side by side (ns-3: lora_analysis.phy.loaders; FLoRa: the
detailed.csv of python3 -m lora_analysis phy --sim flora).

Labels are spelled out rather than left as the code identifiers: BOTH_OK and
BOTH_LOST differ by one word and are trivially misread when set at an angle in
a narrow column.

Usage:
    python3 -m lora_analysis phy_rezultate
    python3 -m lora_analysis phy_rezultate --lang en --out ~/dev/articol_1/figuri
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEV = Path.home() / "dev"
NS3 = DEV / "rezultate/ns3"   # rularile ns-3
FL = DEV / "rezultate/analize/flora"

DEFAULTS = {
    "ns3_collision": NS3 / "results/run_2ed_collision_20260720_225606",
    "ns3_capture": NS3 / "results/run_capture_full_20260720_225615",
    "flora_collision": FL / "json_20260720_225704_omnetpp-scenario-collision_6900/LogDistance/detailed.csv",
    "flora_capture": FL / "json_20260720_225704_omnetpp-scenario-capture_1042/LogDistance/detailed.csv",
}

W = 3.5                      # column width of the two-column layout, inches
NS3_C, FL_C = "#1f4e79", "#c0504d"

LABELS = {
    "ro": {
        "BOTH_OK": "ambele livrate",
        "BOTH_LOST": "niciunul livrat",
        "ED1_WIN": "doar ED1",
        "ED2_WIN": "doar ED2",
        "COLLISION": "coliziune\n(zonă de egalitate)",
        "PARTIAL": "parțial",
        "xlabel": "Pondere din cele {n} configurații (%)",
        "collision": "COLLISION — suprapunere forțată pe SF12 (N = {n})",
        "capture": "CAPTURE — interferență cross-SF și same-SF (N = {n})",
    },
    "en": {
        "BOTH_OK": "both delivered",
        "BOTH_LOST": "neither delivered",
        "ED1_WIN": "ED1 only",
        "ED2_WIN": "ED2 only",
        "COLLISION": "collision\n(tie zone)",
        "PARTIAL": "partial",
        "xlabel": "Share of the {n} configurations (%)",
        "collision": "COLLISION — forced overlap at SF12 (N = {n})",
        "capture": "CAPTURE — cross-SF and same-SF interference (N = {n})",
    },
}


def _rc(fs: float = 1.0):
    plt.rcParams.update({
        "font.size": 8 * fs, "axes.titlesize": 8.5 * fs, "axes.labelsize": 8 * fs,
        "xtick.labelsize": 7.5 * fs, "ytick.labelsize": 8 * fs,
        "legend.fontsize": 7.5 * fs,
        "figure.dpi": 600, "savefig.dpi": 600,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    })


def load_collision(ns3_dir: Path, flora_csv: Path):
    from .loaders.collision_loader import CollisionLoader
    a = CollisionLoader(ns3_dir).load().outcome.value_counts().to_dict()
    b = pd.read_csv(flora_csv).outcome.value_counts().to_dict()
    return a, b, 14


def load_capture(ns3_dir: Path, flora_csv: Path):
    from .loaders.capture_loader import CaptureLoader
    a = (CaptureLoader(ns3_dir).load({"distance": 3000, "sf": 12, "tp": 14})
         .outcome.value_counts().to_dict())
    b = pd.read_csv(flora_csv).outcome.value_counts().to_dict()
    return a, b, 294


def paired_figure(ns3_counts, fl_counts, n, order, title, out_path, lang,
                  width: float = W, fs: float = 1.0):
    """Horizontal grouped bars: at column width a vertical bar is narrower than
    its own value label, which forces the annotations to overlap."""
    L = LABELS[lang]
    order = [k for k in order if ns3_counts.get(k) or fl_counts.get(k)]
    _rc(fs)
    # Rows grow with the type so the bars keep their proportions instead of
    # being squeezed by taller labels.
    fig, ax = plt.subplots(figsize=(width, (0.62 * len(order) + 1.25) * fs))
    y = np.arange(len(order))[::-1]
    w = 0.38
    a = [ns3_counts.get(k, 0) for k in order]
    b = [fl_counts.get(k, 0) for k in order]
    ra, rb = [100 * v / n for v in a], [100 * v / n for v in b]

    ax.barh(y + w / 2, ra, w, color=NS3_C, label="ns-3")
    ax.barh(y - w / 2, rb, w, color=FL_C, label="FLoRa")
    for ys, vals, cnts, col in ((y + w / 2, ra, a, NS3_C),
                                (y - w / 2, rb, b, FL_C)):
        for yy, v, c in zip(ys, vals, cnts):
            ax.text(v + 2.0, yy, f"{c}  ({v:.1f} %)", ha="left", va="center",
                    fontsize=7.5 * fs, color=col, fontweight="bold")

    ax.set_yticks(y, [L[k] for k in order], fontsize=7.5 * fs)
    ax.tick_params(axis="x", labelsize=7.5 * fs)
    # the value labels sit outside the bars, so the axis needs headroom
    ax.set_xlim(0, 118)
    ax.set_xlabel(L["xlabel"].format(n=n), fontsize=8 * fs)
    ax.set_title(title, fontsize=8.5 * fs, fontweight="bold")
    ax.grid(axis="x", alpha=0.25, lw=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", framealpha=0.95)
    fig.savefig(out_path)
    plt.close(fig)
    print("wrote", out_path)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis phy_rezultate", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    for k, v in DEFAULTS.items():
        ap.add_argument(f"--{k.replace('_', '-')}", type=Path, default=v)
    ap.add_argument("--lang", choices=("ro", "en"), default="ro")
    ap.add_argument("--width", type=float, default=W,
                    help="figure width in inches (default %(default)s = article column)")
    ap.add_argument("--font-scale", type=float, default=1.0,
                    help="multiply every font size (default %(default)s)")
    ap.add_argument("--suffix", default="",
                    help="appended to the output file stem")
    ap.add_argument("--out", type=Path, default=DEV / "articol_1/figuri")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    L = LABELS[a.lang]

    ns3, fl, n = load_collision(a.ns3_collision, a.flora_collision)
    paired_figure(ns3, fl, n, ["BOTH_LOST", "ED1_WIN", "ED2_WIN", "PARTIAL"],
                  L["collision"].format(n=n),
                  a.out / f"ro_fig_collision_outcomes{a.suffix}.png", a.lang,
                  width=a.width, fs=a.font_scale)

    ns3, fl, n = load_capture(a.ns3_capture, a.flora_capture)
    paired_figure(ns3, fl, n,
                  ["BOTH_OK", "ED2_WIN", "ED1_WIN", "COLLISION", "BOTH_LOST", "PARTIAL"],
                  L["capture"].format(n=n),
                  a.out / f"ro_fig_capture_outcomes{a.suffix}.png", a.lang,
                  width=a.width, fs=a.font_scale)
    return 0


if __name__ == "__main__":
    main()
