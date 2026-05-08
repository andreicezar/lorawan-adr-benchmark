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
import pandas as pd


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


# =============================================================================
# REFERENCE DATA — Coutaud et al., WiMob 2020 (digitized from paper figures)
# =============================================================================
COUTAUD_REFERENCE = {
    "fig3_der_adropt": {1: 0.0520, 2: 0.0125, 4: 0.0042, 8: 0.0018},
    "fig3_der_adrttn": {1: 0.0780, 2: 0.0310, 4: 0.0095, 8: 0.0048},
    "fig4_plr_adropt": {1: 0.0480, 2: 0.0108, 4: 0.0035, 8: 0.0012},
    "fig4_plr_adrttn": {1: 0.0720, 2: 0.0285, 4: 0.0082, 8: 0.0040},
}


# =============================================================================
# HELPERS
# =============================================================================
def _add_coutaud_overlay(ax, ref_keys):
    """Add Coutaud reference lines to an axis."""
    markers = ['^', 'v', 'D', 'P']
    for i, (ref_key, ref_label) in enumerate(ref_keys):
        ref = COUTAUD_REFERENCE.get(ref_key, {})
        ref_gw = [k for k, v in sorted(ref.items()) if v is not None]
        ref_vals = [ref[k] for k in ref_gw]
        if ref_vals:
            ax.plot(ref_gw, ref_vals, marker=markers[i % len(markers)],
                    linestyle='--', alpha=0.7, label=ref_label, markersize=7)


def _adr_label(adr_type: str) -> str:
    """Convert ns-3 ADR type string to short label."""
    if "AdrOpt" in adr_type:
        return "adropt"
    return "adrttn"


# =============================================================================
# PLOT: Fig 3 — DER_err ADRopt vs ADR-TTN (with Coutaud reference)
# =============================================================================
def plot_fig3_der_comparison(df, output_dir: Path):
    """Paper Figure 3: DER vs gateways, ADRopt vs ADR-TTN."""
    if "adrType" not in df.columns:
        return

    # Use 24h, perMax=0.3, no FEC (matching paper config)
    sub = df[(df["simTime_s"] == 86400) & (df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        sub = df[(df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        return

    fig, ax = plt.subplots()

    for adr_type in sorted(sub["adrType"].unique()):
        key = _adr_label(adr_type)
        adr_data = sub[sub["adrType"] == adr_type]
        gw_agg = adr_data.groupby("nGateways")["der_err"].agg(["mean", "std"]).reset_index()
        ax.errorbar(gw_agg["nGateways"], gw_agg["mean"],
                    yerr=gw_agg["std"],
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
    if "adrType" not in df.columns:
        return

    sub = df[(df["simTime_s"] == 86400) & (df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        sub = df[(df["perMax"] == 0.3) & (df["fec"] == False)]
    if sub.empty:
        return

    fig, ax = plt.subplots()

    for adr_type in sorted(sub["adrType"].unique()):
        key = _adr_label(adr_type)
        adr_data = sub[sub["adrType"] == adr_type]
        gw_agg = adr_data.groupby("nGateways")["plr"].agg(["mean", "std"]).reset_index()
        ax.errorbar(gw_agg["nGateways"], gw_agg["mean"],
                    yerr=gw_agg["std"],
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
    sub = df[(df["simTime_s"] == 86400) & (df["perMax"] == 0.3)]
    if sub.empty:
        sub = df[df["perMax"] == 0.3]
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
                    yerr=gw_agg["std"], marker=marker, color=color,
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
    sub = df[(df["simTime_s"] == 86400) & (df["perMax"] == 0.3)]
    if sub.empty:
        sub = df[df["perMax"] == 0.3]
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
                    yerr=gw_agg["std"], marker=marker, color=color,
                    label=label, capsize=3, linewidth=2)

    ax.set_xlabel("Number of Gateways")
    ax.set_ylabel("PLR")
    ax.set_title("PLR vs Gateways (FEC Comparison)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "plr_vs_gateways_fec_comparison.png")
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
    if "adrType" in df.columns:
        print(f"  ADR types: {df['adrType'].unique().tolist()}")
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
    plot_fig4_plr_comparison(df, output_dir)

    # Count generated plots
    plots = list(output_dir.glob("*.png"))
    print(f"\nDone: {len(plots)} plots generated.")
    for p in sorted(plots):
        print(f"  {p.name}")


if __name__ == "__main__":
    main()
