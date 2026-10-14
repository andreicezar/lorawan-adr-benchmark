#!/usr/bin/env python3
"""
Three-way ADRopt replication comparison: ns-3 vs FLoRa vs Coutaud et al. (WiMob 2020).

Reads the per-run analysis CSVs produced by the two analyzers:
  - ns-3 : lora_analysis  -> plots/<run>/adropt_analysis.csv   (snr col: meanSnrDb)
  - FLoRa: flora_analysis -> analysis_results/<run>/adropt_analysis.csv (snr col: snrDb)

Outputs (one file per algorithm, conventions match both analyzers:
colors index GW count, FLoRa solid / ns-3 dashed / paper dotted):
  der_err_vs_snr_<alg>_nofec.png / _fec.png
  plr_vs_snr_<alg>_nofec.png / _fec.png
  plateau_der_vs_gw_<alg>.png
  plateau_plr_vs_gw_<alg>.png
  comparison_summary.csv
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

NS3_CSV_DEFAULT = "/home/andrei/dev/ns3/ns-3-dev/plots/run_snr_20260614_202017/adropt_analysis.csv"
# Canonical FLoRa sweep: 2026-06-14, with the ADRopt shared-window SNR fix.
FLORA_CSV_DEFAULT = ("/home/andrei/dev/omnet/flora/simulations/analysis_results/"
                     "json_20260615_023012_adropt_snr_sweep_0900/adropt_analysis.csv")

# Paper benchmark (Coutaud et al. WiMob 2020): the ONLY quantitative QoS value
# the paper reports is the SNR at which ADRopt (=ADRopt+FEC) reaches DER < 0.01
# and stays below. 1 GW & 8 GW from §VI text; 2 GW & 4 GW read off Fig 3.
# (The old COUTAUD_REFERENCE per-gateway "plateau" dict was fabricated — those
#  numbers appear nowhere in the paper and contradict its Fig 3 — so it's gone.)
PAPER_ADROPT_DER001_THRESHOLD = {1: -21.5, 2: -22.5, 4: -24.0, 8: -25.0}

ALG_LABEL = {"adropt": "ADRopt", "adrttn": "ADR-TTN"}
GATEWAYS = [1, 2, 4, 8]
GW_COLOR = {1: "C0", 2: "C1", 4: "C2", 8: "C3"}
LOG_FLOOR = 1e-5  # log-scale floor for zero-loss points


def der001_threshold(df, alg, gw, fec=True, mode="first"):
    """SNR (dB) where mean der_err meets the 0.01 target.
    mode='first': first SNR reaching <0.01 — matches how the paper reports it
        ("ADRopt provides DER<0.01 over SNR >= X"). Robust to small wiggles.
    mode='stays': first SNR below 0.01 that stays below for ALL higher SNR —
        a stricter metric, sensitive to any later sub-2% transition-zone bump.
    """
    m = (df[(df["adr_type"] == alg) & (df["fec"] == fec) & (df["nGateways"] == gw)]
         .groupby("snr")["der_err"].mean().sort_index())
    for s in m.index:
        if mode == "stays":
            if (m[m.index >= s] < 0.01).all():
                return float(s)
        else:
            if m[s] < 0.01:
                return float(s)
    return None


def load(csv_path: Path, snr_col: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    for col in ("fec",):
        if df[col].dtype == object:
            df[col] = df[col].astype(str).str.lower().map({"true": True, "false": False})
    df = df.rename(columns={snr_col: "snr"})
    need = {"snr", "nGateways", "adr_type", "fec", "der_err", "plr"}
    missing = need - set(df.columns)
    if missing:
        raise SystemExit(f"{csv_path}: missing columns {missing}")
    return df


def curve(df, alg, gw, fec, metric):
    sub = df[(df["adr_type"] == alg) & (df["nGateways"] == gw) & (df["fec"] == fec)]
    return sub.groupby("snr")[metric].mean().sort_index()


def snr_overlay(ns3, flora, alg, fec, metric, ylab, out):
    fig, ax = plt.subplots(figsize=(14, 6))
    # For the ADRopt+FEC DER plot, mark the paper's per-GW 0.01 threshold SNR
    # (the paper's only quantitative benchmark) as a vertical line per colour.
    show_paper_thr = (metric == "der_err" and alg == "adropt" and fec)
    for gw in GATEWAYS:
        c = GW_COLOR[gw]
        fl = curve(flora, alg, gw, fec, metric)
        n3 = curve(ns3, alg, gw, fec, metric)
        if not fl.empty:
            ax.plot(fl.index, fl.clip(lower=LOG_FLOOR), "-", color=c,
                    label=f"{gw} GW FLoRa", linewidth=1.5)
        if not n3.empty:
            ax.plot(n3.index, n3.clip(lower=LOG_FLOOR), "--", color=c,
                    label=f"{gw} GW ns-3", linewidth=1.5)
        if show_paper_thr:
            thr = PAPER_ADROPT_DER001_THRESHOLD.get(gw)
            if thr is not None:
                ax.axvline(thr, color=c, linestyle=":", linewidth=1.5, alpha=0.7,
                           label=f"{gw} GW paper thr ({thr:g} dB)")
    ax.axhline(0.01, color="gray", linestyle=":", alpha=0.5, label="0.01 target")
    ax.set_yscale("log")
    ax.set_ylim(bottom=LOG_FLOOR)
    ax.set_xlabel("Mean SNR (dB)")
    ax.set_ylabel(ylab + f"  (log; values < {LOG_FLOOR:g} clipped)")
    fec_lab = "with FEC" if fec else "no FEC"
    paper_lab = " vs paper 0.01-threshold (dotted vlines)" if show_paper_thr else ""
    ax.set_title(f"{ylab} vs SNR — {ALG_LABEL[alg]}, {fec_lab} — FLoRa (solid) vs ns-3 (dashed){paper_lab}")
    ax.legend(fontsize=8, ncol=3)
    ax.grid(True, alpha=0.3)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  {out.name}")


def plateau_vs_gw(ns3, flora, alg, metric, ylab, out):
    """High-SNR plateau (snr >= 0, no FEC) per GW count, FLoRa vs ns-3 (no paper
    overlay — the paper reports no per-gateway plateau values)."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, df, fmt in (("FLoRa", flora, "o-"), ("ns-3", ns3, "s--")):
        sub = df[(df["adr_type"] == alg) & (~df["fec"]) & (df["snr"] >= 0)]
        agg = sub.groupby("nGateways")[metric].agg(["mean", "std"]).reindex(GATEWAYS)
        ax.errorbar(agg.index, agg["mean"].clip(lower=LOG_FLOOR), yerr=agg["std"].fillna(0),
                    fmt=fmt, capsize=3, label=name, linewidth=2, markersize=7)
    ax.set_yscale("log")
    ax.set_ylim(bottom=LOG_FLOOR)
    ax.set_xlabel("Number of Gateways")
    ax.set_ylabel(ylab + " (high-SNR plateau, no FEC)")
    ax.set_xticks(GATEWAYS)
    ax.set_title(f"{ylab} plateau vs gateways — {ALG_LABEL[alg]} (FLoRa vs ns-3)")
    ax.legend()
    ax.grid(True, alpha=0.3, which="both")
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  {out.name}")


def summary_csv(ns3, flora, out):
    """Paper benchmark table: SNR where ADRopt+FEC reaches DER<0.01, FLoRa vs
    ns-3 vs paper — plus the FLoRa-vs-ns-3 no-FEC plateau (sim-vs-sim only)."""
    rows = []
    for gw in GATEWAYS:
        rows.append({
            "metric": "ADRopt+FEC DER<0.01 first-crossing SNR (dB)",
            "nGateways": gw,
            "flora": der001_threshold(flora, "adropt", gw, fec=True, mode="first"),
            "ns3": der001_threshold(ns3, "adropt", gw, fec=True, mode="first"),
            "paper": PAPER_ADROPT_DER001_THRESHOLD.get(gw),
        })
    for gw in GATEWAYS:
        rows.append({
            "metric": "ADRopt+FEC DER<0.01 stays-below SNR (dB, stricter)",
            "nGateways": gw,
            "flora": der001_threshold(flora, "adropt", gw, fec=True, mode="stays"),
            "ns3": der001_threshold(ns3, "adropt", gw, fec=True, mode="stays"),
            "paper": PAPER_ADROPT_DER001_THRESHOLD.get(gw),
        })
    for alg in ("adropt", "adrttn"):
        for gw in GATEWAYS:
            fl = flora[(flora.adr_type == alg) & (~flora.fec) & (flora.snr >= 0) & (flora.nGateways == gw)]["der_err"].mean()
            n3 = ns3[(ns3.adr_type == alg) & (~ns3.fec) & (ns3.snr >= 0) & (ns3.nGateways == gw)]["der_err"].mean()
            rows.append({
                "metric": f"{ALG_LABEL[alg]} no-FEC DER plateau (snr>=0)",
                "nGateways": gw,
                "flora": round(fl, 5), "ns3": round(n3, 5), "paper": None,
            })
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"  {out.name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ns3", type=Path, default=Path(NS3_CSV_DEFAULT))
    ap.add_argument("--flora", type=Path, default=Path(FLORA_CSV_DEFAULT))
    ap.add_argument("-o", "--output", type=Path, default=Path(__file__).parent / "plots")
    args = ap.parse_args()

    ns3 = load(args.ns3, "meanSnrDb")
    flora = load(args.flora, "snrDb")
    print(f"ns-3 : {len(ns3)} rows   FLoRa: {len(flora)} rows")
    args.output.mkdir(parents=True, exist_ok=True)
    print(f"Writing to {args.output}/")

    for alg in ("adropt", "adrttn"):
        for fec in (False, True):
            tag = "fec" if fec else "nofec"
            snr_overlay(ns3, flora, alg, fec, "der_err", r"$DER_{err}$",
                        args.output / f"der_err_vs_snr_{alg}_{tag}.png")
            snr_overlay(ns3, flora, alg, fec, "plr", "PLR",
                        args.output / f"plr_vs_snr_{alg}_{tag}.png")
        plateau_vs_gw(ns3, flora, alg, "der_err", r"$DER_{err}$",
                      args.output / f"plateau_der_vs_gw_{alg}.png")
        plateau_vs_gw(ns3, flora, alg, "plr", "PLR",
                      args.output / f"plateau_plr_vs_gw_{alg}.png")

    summary_csv(ns3, flora, args.output / "comparison_summary.csv")
    print("Done.")


if __name__ == "__main__":
    main()
