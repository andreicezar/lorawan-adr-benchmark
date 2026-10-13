#!/usr/bin/env python3
"""
paper_plots.py — Generate all paper figures from ns-3 ADRopt campaign results.

Reads: results/run_paper_TIMESTAMP/paper_sweep.csv
Produces: plots in an output directory

Usage:
    python3 lora_analysis/paper_plots.py results/run_paper_20260507_113349
    python3 lora_analysis/paper_plots.py results/run_paper_20260507_113349 -o my_plots
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _safe_yerr(std_series):
    """Return None when all std values are NaN (single-run data) to suppress misleading error bars (T8)."""
    if std_series.isna().all():
        return None
    return std_series.fillna(0)


# =============================================================================
# STYLE
# =============================================================================
plt.rcParams.update({
    "figure.figsize": (8, 5),
    "font.size": 11,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "legend.framealpha": 0.9,
    "savefig.dpi": 150,
})

COLORS_ADR = {"adropt": "C0", "adrttn": "C1"}
MARKERS_ADR = {"adropt": "o", "adrttn": "s"}
LABEL_ADR = {"adropt": "ADRopt", "adrttn": "ADR-TTN"}

COLORS_FEC = {"no_fec": "C0", "fec": "C1"}
MARKERS_FEC = {"no_fec": "o", "fec": "s"}


# Import Coutaud reference data from shared config (T9)
try:
    from .config import COUTAUD_REFERENCE
except ImportError:
    from lora_analysis.config import COUTAUD_REFERENCE


# =============================================================================
# HELPERS
# =============================================================================
def _add_coutaud_overlay(ax, ref_keys):
    """DISABLED (2026-06-12): COUTAUD_REFERENCE values are NOT from the paper —
    they appear nowhere in the text and are contradicted by the paper's Fig 3
    (ADRopt DER plunges to ~0, not ~0.05, at high SNR). The paper reports no
    per-gateway DER/PLR plateau table; its only quantitative QoS benchmark is
    the SNR where ADRopt+FEC reaches DER<0.01 (1 GW -21.5 dB, 8 GW -25 dB),
    rendered by paper_figures.fig3_der_vs_snr_panels. No-op to avoid plotting
    fabricated reference points."""
    return


def _adr_label(adr_type: str) -> str:
    """Convert ADR type string to short label."""
    low = adr_type.lower()
    if "adropt" in low or "opt" in low:
        return "adropt"
    return "adrttn"


def _ensure_adr_type(df):
    """Ensure canonical 'adr_type' column exists (T4 backward compat)."""
    if "adr_type" not in df.columns:
        if "adrType" in df.columns:
            df["adr_type"] = df["adrType"].apply(_adr_label)
        else:
            return False
    return True


# =============================================================================
# PLOT: Fig 3 — DER_err ADRopt vs ADR-TTN (with Coutaud reference)
# =============================================================================
def plot_fig3_der_comparison(df, output_dir: Path):
    """Paper Figure 3: DER vs gateways, ADRopt vs ADR-TTN."""
    if not _ensure_adr_type(df):
        return

    # Use 24h, perMax=0.3, no FEC (matching paper config)
    sub = df[(df["simTime_s"] == 86400) & (df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        sub = df[(df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        # SNR-sweep datasets: no-FEC rows carry perMax=0.01 (only FEC rows use
        # 0.3), so the filters above match nothing. Use the high-SNR plateau
        # (>= 0 dB, no FEC) — the asymptotic regime the paper's Fig. 3/4
        # reference values describe.
        snr_col = "meanSnrDb" if "meanSnrDb" in df.columns else ("snrDb" if "snrDb" in df.columns else None)
        if snr_col is not None and df[snr_col].nunique() > 1:
            sub = df[(df["fec"] == False) & (df[snr_col] >= 0)]
    if sub.empty:
        return

    fig, ax = plt.subplots()

    for adr_val in sorted(sub["adr_type"].unique()):
        key = adr_val
        adr_data = sub[sub["adr_type"] == adr_val]
        gw_agg = adr_data.groupby("nGateways")["der_err"].agg(["mean", "std"]).reset_index()
        ax.errorbar(gw_agg["nGateways"], gw_agg["mean"],
                    yerr=_safe_yerr(gw_agg["std"]),
                    marker=MARKERS_ADR[key], color=COLORS_ADR[key],
                    label=LABEL_ADR[key], capsize=3, linewidth=2, markersize=7)

    # Coutaud reference overlay
    _add_coutaud_overlay(ax, [
        ("fig3_der_adropt", "ADRopt (Coutaud ref.)"),
        ("fig3_der_adrttn", "ADR-TTN (Coutaud ref.)"),
    ])

    ax.axhline(0.01, color='red', linestyle=':', alpha=0.5, label="Target $DER_{err}$=0.01")
    ax.set_xlabel("Number of Gateways")
    ax.set_ylabel(r"$DER_{err}$")
    ax.set_title("Fig. 3: $DER_{err}$ — ADRopt vs ADR-TTN")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "fig3_der_adropt_vs_adrttn.png")
    plt.close()


# =============================================================================
# PLOT: Fig 4 — PLR ADRopt vs ADR-TTN (with Coutaud reference)
# =============================================================================
def plot_fig4_plr_comparison(df, output_dir: Path):
    """Paper Figure 4: PLR vs gateways, ADRopt vs ADR-TTN."""
    if not _ensure_adr_type(df):
        return

    sub = df[(df["simTime_s"] == 86400) & (df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        sub = df[(df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        # SNR-sweep datasets: see plot_fig3_der_comparison — use the high-SNR
        # plateau (>= 0 dB, no FEC).
        snr_col = "meanSnrDb" if "meanSnrDb" in df.columns else ("snrDb" if "snrDb" in df.columns else None)
        if snr_col is not None and df[snr_col].nunique() > 1:
            sub = df[(df["fec"] == False) & (df[snr_col] >= 0)]
    if sub.empty:
        return

    fig, ax = plt.subplots()

    for adr_val in sorted(sub["adr_type"].unique()):
        key = adr_val
        adr_data = sub[sub["adr_type"] == adr_val]
        gw_agg = adr_data.groupby("nGateways")["plr"].agg(["mean", "std"]).reset_index()
        ax.errorbar(gw_agg["nGateways"], gw_agg["mean"],
                    yerr=_safe_yerr(gw_agg["std"]),
                    marker=MARKERS_ADR[key], color=COLORS_ADR[key],
                    label=LABEL_ADR[key], capsize=3, linewidth=2, markersize=7)

    # Coutaud reference overlay
    _add_coutaud_overlay(ax, [
        ("fig4_plr_adropt", "ADRopt (Coutaud ref.)"),
        ("fig4_plr_adrttn", "ADR-TTN (Coutaud ref.)"),
    ])

    ax.set_xlabel("Number of Gateways")
    ax.set_ylabel("PLR")
    ax.set_title("Fig. 4: PLR — ADRopt vs ADR-TTN")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "fig4_plr_adropt_vs_adrttn.png")
    plt.close()


# =============================================================================
# PLOT: DER_err FEC Comparison
# =============================================================================
def plot_der_err_vs_gateways_fec(df, output_dir: Path):
    """DER_err vs gateways comparing FEC on/off."""
    # Don't filter on perMax: FEC-on and FEC-off sweeps may use different
    # perMax values (e.g. 0.3 vs 0.01), and we want both in the comparison.
    sub = df[df["simTime_s"] == 86400] if "simTime_s" in df.columns else df
    if sub.empty:
        sub = df

    fig, ax = plt.subplots()
    for fec_val, label, marker, color in [
        (False, "Without FEC", 'o', 'C0'),
        (True, "With FEC", 's', 'C1'),
    ]:
        fec_data = sub[sub["fec"] == fec_val]
        if fec_data.empty:
            continue
        gw_agg = fec_data.groupby("nGateways")["der_err"].agg(["mean", "std"]).reset_index()
        ax.errorbar(gw_agg["nGateways"], gw_agg["mean"],
                    yerr=_safe_yerr(gw_agg["std"]), marker=marker, color=color,
                    label=label, capsize=3, linewidth=2)

    ax.set_xlabel("Number of Gateways")
    ax.set_ylabel(r"$DER_{err}$")
    ax.set_title(r"$DER_{err}$ vs Gateways (FEC Comparison)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "der_err_vs_gateways_fec_comparison.png")
    plt.close()


# =============================================================================
# PLOT: PLR FEC Comparison
# =============================================================================
def plot_plr_vs_gateways_fec(df, output_dir: Path):
    """PLR vs gateways comparing FEC on/off."""
    # Don't filter on perMax: FEC-on and FEC-off sweeps may use different
    # perMax values (e.g. 0.3 vs 0.01), and we want both in the comparison.
    sub = df[df["simTime_s"] == 86400] if "simTime_s" in df.columns else df
    if sub.empty:
        sub = df

    fig, ax = plt.subplots()
    for fec_val, label, marker, color in [
        (False, "Without FEC", 'o', 'C0'),
        (True, "With FEC", 's', 'C1'),
    ]:
        fec_data = sub[sub["fec"] == fec_val]
        if fec_data.empty:
            continue
        gw_agg = fec_data.groupby("nGateways")["plr"].agg(["mean", "std"]).reset_index()
        ax.errorbar(gw_agg["nGateways"], gw_agg["mean"],
                    yerr=_safe_yerr(gw_agg["std"]), marker=marker, color=color,
                    label=label, capsize=3, linewidth=2)

    ax.set_xlabel("Number of Gateways")
    ax.set_ylabel("PLR")
    ax.set_title("PLR vs Gateways (FEC Comparison)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "plr_vs_gateways_fec_comparison.png")
    plt.close()


# =============================================================================
# PLOT: DER_err vs SNR (Paper Fig 3 — SNR sweep variant)
# =============================================================================
def plot_der_err_vs_snr(df, output_dir: Path):
    """DER_err vs mean SNR, one curve per nGateways, FEC split.

    One plot per ADR algorithm — averaging adropt and adrttn rows together
    would blend two different algorithms into one curve.
    """
    if not _ensure_adr_type(df):
        return
    snr_col = "meanSnrDb" if "meanSnrDb" in df.columns else ("snrDb" if "snrDb" in df.columns else None)
    if snr_col is None or df[snr_col].isna().all() or df[snr_col].nunique() < 2:
        return

    has_fec = "fec" in df.columns
    gateways = sorted(df["nGateways"].unique())
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    if df["adr_type"].nunique() > 1:
        adr_groups = [(a, df[df["adr_type"] == a]) for a in sorted(df["adr_type"].dropna().unique())]
    else:
        adr_groups = [(None, df)]

    for adr_val, df_adr in adr_groups:
        n_snr = df_adr[snr_col].nunique()
        me = max(1, n_snr // 20)
        fig, ax = plt.subplots(figsize=(14, 6))
        fec_variants = [(False, "--", "o", "no FEC"), (True, "-", "^", "with FEC")] if has_fec else [(None, "-", "o", "")]
        for fec_val, ls, mk, fec_label in fec_variants:
            sub = df_adr[df_adr["fec"] == fec_val] if fec_val is not None else df_adr
            for i, ngw in enumerate(gateways):
                grp = (
                    sub[sub["nGateways"] == ngw]
                    .groupby(snr_col)["der_err"]
                    .mean()
                    .reset_index()
                    .sort_values(snr_col)
                )
                if grp.empty:
                    continue
                lbl = f"{int(ngw)} GW" + (f" ({fec_label})" if fec_label else "")
                ax.plot(grp[snr_col], grp["der_err"], marker=mk,
                        linestyle=ls, color=colors[i % len(colors)], label=lbl,
                        markevery=me, markersize=5, linewidth=1.5)

        ax.axhline(0.01, color="gray", linestyle=":", alpha=0.5, label="1% threshold")
        ax.set_xlabel("Mean SNR (dB)")
        ax.set_ylabel(r"$DER_{err}$")
        title_suffix = f" — {LABEL_ADR.get(adr_val, adr_val)}" if adr_val else ""
        ax.set_title(r"$DER_{err}$ vs SNR (Paper Fig. 3)" + title_suffix)
        ax.legend(fontsize=8, ncol=2)
        plt.tight_layout()
        fname = f"der_err_vs_snr_{adr_val}.png" if adr_val else "der_err_vs_snr.png"
        plt.savefig(output_dir / fname)
        plt.close()


# =============================================================================
# PLOT: PLR vs SNR (Paper Fig 4 — SNR sweep variant)
# =============================================================================
def plot_plr_vs_snr(df, output_dir: Path):
    """PLR vs mean SNR, one curve per nGateways, FEC split.

    One plot per ADR algorithm — averaging adropt and adrttn rows together
    would blend two different algorithms into one curve.
    """
    if not _ensure_adr_type(df):
        return
    snr_col = "meanSnrDb" if "meanSnrDb" in df.columns else ("snrDb" if "snrDb" in df.columns else None)
    if snr_col is None or df[snr_col].isna().all() or df[snr_col].nunique() < 2:
        return

    has_fec = "fec" in df.columns
    gateways = sorted(df["nGateways"].unique())
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    if df["adr_type"].nunique() > 1:
        adr_groups = [(a, df[df["adr_type"] == a]) for a in sorted(df["adr_type"].dropna().unique())]
    else:
        adr_groups = [(None, df)]

    for adr_val, df_adr in adr_groups:
        n_snr = df_adr[snr_col].nunique()
        me = max(1, n_snr // 20)
        fig, ax = plt.subplots(figsize=(14, 6))
        fec_variants = [(False, "--", "o", "no FEC"), (True, "-", "s", "with FEC")] if has_fec else [(None, "-", "o", "")]
        for fec_val, ls, mk, fec_label in fec_variants:
            sub = df_adr[df_adr["fec"] == fec_val] if fec_val is not None else df_adr
            for i, ngw in enumerate(gateways):
                grp = (
                    sub[sub["nGateways"] == ngw]
                    .groupby(snr_col)["plr"]
                    .mean()
                    .reset_index()
                    .sort_values(snr_col)
                )
                if grp.empty:
                    continue
                lbl = f"{int(ngw)} GW" + (f" ({fec_label})" if fec_label else "")
                ax.plot(grp[snr_col], grp["plr"], marker=mk,
                        linestyle=ls, color=colors[i % len(colors)], label=lbl,
                        markevery=me, markersize=5, linewidth=1.5)

        ax.set_xlabel("Mean SNR (dB)")
        ax.set_ylabel("PLR")
        title_suffix = f" — {LABEL_ADR.get(adr_val, adr_val)}" if adr_val else ""
        ax.set_title("PLR vs SNR (Paper Fig. 4)" + title_suffix)
        ax.legend(fontsize=8, ncol=2)
        plt.tight_layout()
        fname = f"plr_vs_snr_{adr_val}.png" if adr_val else "plr_vs_snr.png"
        plt.savefig(output_dir / fname)
        plt.close()


# =============================================================================
# DATA LOADING
# =============================================================================
def load_ns3_results(results_dir: Path) -> pd.DataFrame:
    """Load paper_sweep.csv from ns-3 results directory."""
    csv_path = results_dir / "paper_sweep.csv"
    if not csv_path.exists():
        # Try to find any CSV
        csvs = list(results_dir.glob("*.csv"))
        if not csvs:
            print(f"ERROR: No CSV found in {results_dir}")
            sys.exit(1)
        csv_path = csvs[0]
        print(f"Using: {csv_path.name}")

    df = pd.read_csv(csv_path)

    # Normalize boolean fec column
    if "fec" in df.columns:
        df["fec"] = df["fec"].map({"true": True, "false": False, True: True, False: False})

    print(f"Loaded {len(df)} rows from {csv_path.name}")
    print(f"  Gateways: {sorted(df['nGateways'].unique())}")
    print(f"  perMax: {sorted(df['perMax'].unique())}")
    if "adr_type" in df.columns:
        print(f"  ADR types: {df['adr_type'].unique().tolist()}")
    elif "adrType" in df.columns:
        print(f"  ADR types (legacy): {df['adrType'].unique().tolist()}")
    print(f"  FEC: {df['fec'].unique().tolist()}")

    return df


# =============================================================================
# MAIN
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Generate paper plots from ns-3 ADRopt results")
    parser.add_argument("results_dir", type=Path, help="Path to results directory")
    parser.add_argument("-o", "--output", type=Path, default=None,
                        help="Output directory for plots (default: plots/<results_dir_name>)")
    args = parser.parse_args()

    results_dir = args.results_dir.expanduser().resolve()
    if not results_dir.exists():
        print(f"ERROR: {results_dir} does not exist")
        sys.exit(1)

    output_dir = args.output or (Path("plots") / results_dir.name)
    output_dir.mkdir(parents=True, exist_ok=True)

    df = load_ns3_results(results_dir)

    print(f"\nGenerating plots in: {output_dir}")

    # Generate paper plots
    plot_fig3_der_comparison(df, output_dir)
    plot_fig4_plr_comparison(df, output_dir)
    plot_der_err_vs_gateways_fec(df, output_dir)
    plot_plr_vs_gateways_fec(df, output_dir)
    plot_der_err_vs_snr(df, output_dir)
    plot_plr_vs_snr(df, output_dir)

    # Count generated plots
    plots = list(output_dir.glob("*.png"))
    print(f"\nDone: {len(plots)} plots generated.")
    for p in sorted(plots):
        print(f"  {p.name}")


if __name__ == "__main__":
    main()
