# -*- coding: utf-8 -*-
"""Baleiajul SNR (ADRopt sau ADR standard, cu si fara codare), un dispozitiv, 1 / 2 / 4 / 8 porti.

  python3 -m lora_analysis snr --input <folder run_snr_*> [--output <folder>] [--profile ...]

Scrie, dupa profil (standard implicit):
  der_err_vs_snr_<alg>.png, plr_vs_snr_<alg>.png   eroarea si pierderea pe SNR, pe porti, cu / fara codare,
                                                   cate una pe algoritm (adropt, adrttn)
  fig3_der_vs_snr_panels.png                       figura 3 a lucrarii: ADR standard fara codare si ADRopt
                                                   cu codare, un panou pe numar de porti, IC 99 %, pragul
                                                   lucrarii (linia punctata)
  fig3_der_vs_snr_all.png                          aceeasi, cu toate cele patru combinatii algoritm x codare
  plr_vs_gateways.png, der_*_vs_gateways_fec_comparison.png, fec_recovery_vs_plr.png
  fer_vs_sf.png, burst_length_distribution.png     din jurnalele pe cadre (frame_logs/), profil standard / full
  adropt_analysis.csv                              tabelul rularilor
Figura 4 a lucrarii (timpul de emisie) cere SF-ul final pe rulare; rezumatele SNR ns-3 nu il au, deci
lipseste aici (costul in timp de emisie se calculeaza din _nodes.csv in articol_2/date_ue.snr_cost).

report() primeste tabelul gata citit, deci aceleasi figuri se pot face si din rezultatele FLoRa.
"""
from pathlib import Path
from typing import List

import pandas as pd

from . import lora, ns3, stats
from .config import Profile, Scenario

GATEWAYS = [1, 2, 4, 8]
DER_FLOOR = 1e-4  # podeaua axei logaritmice pentru punctele fara erori
ALG_TITLE = {"adropt": "ADRopt", "adrttn": "ADR-TTN"}
# Pragul SNR la care ADRopt (cu codare) ajunge la DER < 0,01 in lucrare: 1 si 8 porti din text (§VI),
# 2 si 4 porti citite de pe figura 3
PAPER_ADROPT_DER001_THRESHOLD = {1: -21.5, 2: -22.5, 4: -24.0, 8: -25.0}
# cele doua serii ale lucrarii (fig. 3 si 4): ADR-TTN fara codare (+ negru), ADRopt cu codare (cerc rosu)
_PAPER_SERIES = [
    ("adrttn", False, "black", "+", "none", r"ADR$_{TTN}$"),
    ("adropt", True, "red", "o", "red", r"ADR$_{opt}$"),
]
# toate cele patru combinatii algoritm x codare, pentru analiza noastra
_ALL_STYLE = {
    ("adropt", False): ("C0", "-", "o", "ADRopt no FEC"),
    ("adropt", True): ("C1", "-", "^", "ADRopt + FEC"),
    ("adrttn", False): ("C2", "--", "s", "ADR-TTN no FEC"),
    ("adrttn", True): ("C3", "--", "D", "ADR-TTN + FEC"),
}


def analyze(config) -> dict:
    """Citeste baleiajul ns-3 din config.input_path si scrie figurile si tabelul."""
    print("Loading ADROPT scenario data...")
    df = ns3.table(config.input_path)
    if df.empty:
        print("[ERROR] No data loaded")
        return {"error": "No data loaded"}
    return report(df, config, frames=ns3.frame_log(config.input_path)
                  if config.profile != Profile.ADROPT else pd.DataFrame())


def report(df, config, frames=None, simname="ns-3") -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    print(f"Loaded {len(df)} rows")
    config.output_path.mkdir(parents=True, exist_ok=True)

    # simulari de cel mult o ora: ADR are nevoie de ~1 h ca sa convearga
    if "simTime_s" in df.columns:
        short_runs = df[df["simTime_s"] <= 3600]
        if not short_runs.empty:
            print("[WARN] Dataset includes simTime_s <= 3600 (≤1h). "
                  "ADR convergence typically needs ~1h warm-up; these results may be unreliable.")

    files: List[str] = []

    def savefig(fig, name: str) -> str:
        path = config.output_path / name
        fig.savefig(path, dpi=config.dpi, bbox_inches="tight")
        plt.close(fig)
        return str(path)

    def pivot_mean(df_sub, index, columns, values):
        return df_sub.pivot_table(index=index, columns=columns, values=values, aggfunc="mean")

    has_fec_col = "fec" in df.columns
    has_fec_recovered = "fec_recovered" in df.columns
    has_der_extr = "der_extr" in df.columns
    has_der_err = "der_err" in df.columns
    scenario_label = "ADR-TTN" if config.scenario == Scenario.ADRTTN else "ADRopt"

    devices = sorted(df["nDevices"].dropna().unique()) if "nDevices" in df.columns else []
    gateways = sorted(df["nGateways"].dropna().unique()) if "nGateways" in df.columns else []
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    # ------------------------------------------------------------ PLR pe porti (fara codare)
    df_nofec = df[~df["fec"]] if has_fec_col else df
    if not df_nofec.empty and "plr" in df_nofec.columns:
        fig, ax = plt.subplots(figsize=(8, 5))
        if len(devices) > 1:
            for i, ndev in enumerate(devices):
                grp = (df_nofec[df_nofec["nDevices"] == ndev].groupby("nGateways")["plr"]
                       .mean().reset_index().sort_values("nGateways"))
                if grp.empty:
                    continue
                ax.plot(grp["nGateways"], grp["plr"] * 100, marker="o",
                        color=colors[i % len(colors)], label=f"{ndev} devices")
        else:
            grp = df_nofec.groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
            ax.plot(grp["nGateways"], grp["plr"] * 100, marker="o", color=colors[0])
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Packet Loss Rate (%)")
        fec_suffix = ", no FEC" if has_fec_col else ""
        ax.set_title(f"PLR vs Gateways ({scenario_label}{fec_suffix})")
        if len(devices) > 1:
            ax.legend(title="End Devices")
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        files.append(savefig(fig, "plr_vs_gateways.png"))

    # ------------------------------------------------------------ DER_extr / DER_err pe porti, cu / fara codare
    for metric, has, name, ylab, mk_fec, title in (
            ("der_extr", has_der_extr, "der_extr_vs_gateways_fec_comparison.png",
             "Data Delivery Rate (%)", "s", "DER_extr"),
            ("der_err", has_der_err, "der_err_vs_gateways_fec_comparison.png",
             "Data Error Rate (%)", "^", "DER_err")):
        if not has:
            continue
        fig, ax = plt.subplots(figsize=(10, 6))
        if has_fec_col:
            for fec_val, ls, mk, label_suffix in [(False, "--", "o", "no FEC"), (True, "-", mk_fec, "with FEC")]:
                grp = (df[df["fec"] == fec_val].groupby("nGateways")[metric]
                       .mean().reset_index().sort_values("nGateways"))
                if grp.empty:
                    continue
                ax.plot(grp["nGateways"], grp[metric] * 100, marker=mk,
                        linestyle=ls, label=label_suffix, markersize=6)
        else:
            grp = df.groupby("nGateways")[metric].mean().reset_index().sort_values("nGateways")
            if not grp.empty:
                ax.plot(grp["nGateways"], grp[metric] * 100, marker=mk_fec)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel(ylab)
        ax.set_title(f"{title} vs Gateways — {scenario_label}")
        if has_fec_col:
            ax.legend()
        ax.grid(True, alpha=0.3)
        files.append(savefig(fig, name))

    # ------------------------------------------------------------ harti dispozitive x porti (profilele non-adropt)
    df_fec = df[df["fec"]] if has_fec_col else pd.DataFrame()
    grid = config.profile != Profile.ADROPT and len(devices) > 1 and len(gateways) > 1

    def heatmap(piv, cmap, vmin, vmax, title, label, fmt, name):
        fig, ax = plt.subplots(figsize=(7, 5))
        im = ax.imshow(piv.values, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_xticks(range(len(piv.columns)))
        ax.set_xticklabels([int(c) for c in piv.columns])
        ax.set_yticks(range(len(piv.index)))
        ax.set_yticklabels([int(r) for r in piv.index])
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Number of Devices")
        ax.set_title(title)
        for r in range(len(piv.index)):
            for c in range(len(piv.columns)):
                val = piv.values[r, c]
                if not np.isnan(val):
                    ax.text(c, r, fmt % val, ha="center", va="center", fontsize=8)
        fig.colorbar(im, ax=ax, label=label)
        files.append(savefig(fig, name))

    if grid and not df_nofec.empty and "plr" in df_nofec.columns:
        try:
            piv = pivot_mean(df_nofec, "nDevices", "nGateways", "plr")
            heatmap(piv, "RdYlGn_r", 0, max(piv.values.max(), 0.01), f"PLR (%) — {scenario_label}, no FEC",
                    "PLR", "%.4f", "heatmap_plr.png")
        except Exception as e:
            print(f"[adropt] PLR heatmap skipped: {e}")
    if grid and not df_fec.empty and has_der_extr:
        try:
            piv = pivot_mean(df_fec, "nDevices", "nGateways", "der_extr")
            heatmap(piv, "RdYlGn", 0, 1, f"DER_extr (%) — {scenario_label} + FEC", "DER_extr", "%.4f",
                    "heatmap_der_extr_fec.png")
        except Exception as e:
            print(f"[adropt] DER_extr heatmap skipped: {e}")
    if grid and has_fec_col and has_der_extr:
        try:
            piv_delta = pivot_mean(df[df["fec"]], "nDevices", "nGateways", "der_extr").subtract(
                pivot_mean(df[~df["fec"]], "nDevices", "nGateways", "der_extr"), fill_value=np.nan)
            finite_vals = piv_delta.values[np.isfinite(piv_delta.values)]
            vmax = max(np.max(np.abs(finite_vals)) if finite_vals.size else 0.01, 0.01)
            heatmap(piv_delta, "RdYlGn", -vmax, vmax, "Delta DER_extr — FEC minus no FEC", "Delta DER_extr",
                    "%+.4f", "heatmap_delta_der_extr_fec_vs_nofec.png")
        except Exception as e:
            print(f"[adropt] Delta DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------ pachete refacute de decodor fata de PLR
    if (config.profile in [Profile.STANDARD, Profile.FULL]
            and has_fec_col and has_fec_recovered and not df_fec.empty):
        fig, ax = plt.subplots(figsize=(7, 5))
        sc = ax.scatter(df_fec["plr"], df_fec["fec_recovered"], c=df_fec["nGateways"].astype(float),
                        cmap="viridis", alpha=0.7, edgecolors="k", linewidths=0.4)
        fig.colorbar(sc, ax=ax, label="nGateways")
        ax.set_xlabel("Pre-FEC PLR")
        ax.set_ylabel("FEC Recovered Packets")
        ax.set_title("FEC Recovery vs Pre-FEC PLR")
        ax.grid(True, alpha=0.3)
        files.append(savefig(fig, "fec_recovery_vs_plr.png"))

    # ------------------------------------------------------------ convergenta pe durata simularii (fig. 4 a lucrarii)
    has_simtime = "simTime_s" in df.columns and df["simTime_s"].nunique() > 1
    for metric, has, mk, ylab, title, name in (
            ("der_extr", has_der_extr, "o", "Data Delivery Rate (%)", "DER_extr", "der_extr_vs_simtime.png"),
            ("plr", "plr" in df.columns, "s", "Packet Loss Rate (%)", "PLR", "plr_vs_simtime.png")):
        if config.profile == Profile.ADROPT or not has_simtime or not has:
            continue
        fig, ax = plt.subplots(figsize=(8, 5))
        fec_variants = [(False, "--", "no FEC"), (True, "-", "FEC")] if has_fec_col else [(None, "-", "")]
        for fec_val, ls, fec_label in fec_variants:
            df_sub = df[df["fec"] == fec_val] if fec_val is not None else df
            for i, ngw in enumerate(gateways):
                grp = (df_sub[df_sub["nGateways"] == ngw].groupby("simTime_s")[metric]
                       .mean().reset_index().sort_values("simTime_s"))
                if grp.empty:
                    continue
                lbl = f"{int(ngw)} GW" + (f" ({fec_label})" if fec_label else "")
                ax.plot(grp["simTime_s"] / 3600.0, grp[metric] * 100, marker=mk,
                        linestyle=ls, color=colors[i % len(colors)], label=lbl)
        ax.set_xlabel("Simulation Time (hours)")
        ax.set_ylabel(ylab)
        ax.set_title(f"{title} vs Simulation Time ({scenario_label} convergence)")
        ax.legend(title="Gateways / FEC", fontsize=8)
        ax.grid(True, alpha=0.3)
        files.append(savefig(fig, name))

    # ------------------------------------------------------------ sensibilitatea la PERmax
    has_permax = "perMax" in df.columns and df["perMax"].nunique() > 1
    for metric, has, mk, ylab, title, name in (
            ("der_extr", has_der_extr, "D", "Data Delivery Rate (%)", "DER_extr", "der_extr_vs_permax.png"),
            ("plr", "plr" in df.columns, "^", "Packet Loss Rate (%)", "PLR", "plr_vs_permax.png")):
        if config.profile == Profile.ADROPT or not has_permax or not has:
            continue
        fig, ax = plt.subplots(figsize=(8, 5))
        if has_fec_col:
            for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
                grp = (df[df["fec"] == fec_val].groupby("perMax")[metric]
                       .mean().reset_index().sort_values("perMax"))
                if grp.empty:
                    continue
                ax.plot(grp["perMax"], grp[metric] * 100, marker=mk, linestyle=ls, label=label_suffix)
        else:
            grp = df.groupby("perMax")[metric].mean().reset_index().sort_values("perMax")
            ax.plot(grp["perMax"], grp[metric] * 100, marker=mk)
        ax.set_xlabel("PERmax Threshold")
        ax.set_ylabel(ylab)
        ax.set_title(f"{title} vs PERmax ({scenario_label} threshold sensitivity)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        files.append(savefig(fig, name))

    # ------------------------------------------------------------ DER_err si PLR pe SNR (fig. 3 si 4), pe algoritm
    snr_col = "meanSnrDb" if "meanSnrDb" in df.columns else ("snrDb" if "snrDb" in df.columns else None)
    has_snr = snr_col is not None and df[snr_col].notna().any() and df[snr_col].nunique() > 1
    # un grafic pe algoritm, cu numele lui in fisier si in titlu (<metrica>_vs_snr_<adropt|adrttn>.png):
    # un baleiaj cu ambele algoritme le-ar amesteca intr-o singura curba
    if "adr_type" in df.columns and df["adr_type"].notna().any():
        adr_groups = [(a, df[df["adr_type"] == a]) for a in sorted(df["adr_type"].dropna().unique())]
    else:
        adr_groups = [(None, df)]
    for metric, has, mk_fec, ylab, title, stem in (
            ("der_err", has_der_err, "^", r"$DER_{err}$ (%)", "DER_err vs SNR — {} (Paper Fig. 3)", "der_err_vs_snr"),
            ("plr", "plr" in df.columns, "s", "Packet Loss Rate (%)", "PLR vs SNR — {} (Paper Fig. 4)", "plr_vs_snr")):
        if not has_snr or not has:
            continue
        for adr_val, df_adr in adr_groups:
            adr_label = ALG_TITLE.get(adr_val, adr_val) if adr_val else scenario_label
            me = max(1, df_adr[snr_col].nunique() // 20)
            fig, ax = plt.subplots(figsize=(14, 6))
            variants = ([(False, "--", "o", "no FEC"), (True, "-", mk_fec, "with FEC")] if has_fec_col
                        else [(None, None, "o", None)])
            for fec_val, ls, mk, label_suffix in variants:
                sub_fec = df_adr[df_adr["fec"] == fec_val] if fec_val is not None else df_adr
                for i, ngw in enumerate(gateways):
                    grp = (sub_fec[sub_fec["nGateways"] == ngw].groupby(snr_col)[metric]
                           .mean().reset_index().sort_values(snr_col))
                    if grp.empty:
                        continue
                    kw = {"linestyle": ls} if ls else {}
                    lbl = f"{int(ngw)} GW ({label_suffix})" if label_suffix else f"{int(ngw)} GW"
                    ax.plot(grp[snr_col], grp[metric] * 100, marker=mk, color=colors[i % len(colors)],
                            label=lbl, markevery=me, markersize=5, linewidth=1.5, **kw)
            if metric == "der_err":
                ax.axhline(y=1, color="gray", linestyle=":", alpha=0.5, label="1% threshold")
            ax.set_xlabel("Mean SNR (dB)")
            ax.set_ylabel(ylab)
            ax.set_title(title.format(adr_label))
            ax.legend(fontsize=8, ncol=2)
            ax.grid(True, alpha=0.3)
            files.append(savefig(fig, f"{stem}_{adr_val}.png" if adr_val else f"{stem}.png"))

    # ------------------------------------------------------------ jurnalele pe cadre (fig. 2: FER pe SF, rafale)
    fl_df = frames if frames is not None else pd.DataFrame()
    if not fl_df.empty and "sf" in fl_df.columns and "received" in fl_df.columns:
        n_dev = int(fl_df["deviceId"].nunique()) if "deviceId" in fl_df.columns else 0
        print(f"Frame log: {len(fl_df)} frames from {n_dev} devices")
        fer_data = fl_df.groupby(["sf", "txPower_dBm"]).agg(
            total=("received", "count"), lost=("received", lambda x: (x == 0).sum())).reset_index()
        fer_data["fer"] = fer_data["lost"] / fer_data["total"] * 100
        if not fer_data.empty:
            fig, ax = plt.subplots(figsize=(8, 5))
            for i, tp in enumerate(sorted(fer_data["txPower_dBm"].dropna().unique())):
                sub = fer_data[fer_data["txPower_dBm"] == tp].sort_values("sf")
                ax.plot(sub["sf"], sub["fer"], marker="o", color=colors[i % len(colors)],
                        label=f"PTx={int(tp)} dBm")
            ax.set_xlabel("Spreading Factor")
            ax.set_ylabel("Frame Error Rate (%)")
            ax.set_title("FER vs SF (per TX power)")
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.set_xticks(sorted(fer_data["sf"].dropna().unique()))
            files.append(savefig(fig, "fer_vs_sf.png"))
        # lungimea rafalelor: cadre pierdute consecutiv, pe dispozitiv
        burst_lengths = []
        for _, grp in fl_df.sort_values("time_s").groupby("deviceId"):
            lost_streak = 0
            for received in grp["received"].values:
                if received == 0:
                    lost_streak += 1
                else:
                    if lost_streak > 0:
                        burst_lengths.append(lost_streak)
                    lost_streak = 0
            if lost_streak > 0:
                burst_lengths.append(lost_streak)
        if burst_lengths:
            fig, ax = plt.subplots(figsize=(8, 5))
            ax.hist(burst_lengths, bins=range(1, min(max(burst_lengths), 30) + 2), edgecolor="black",
                    alpha=0.7, density=True)
            ax.set_xlabel("Burst Length (consecutive lost frames)")
            ax.set_ylabel("Probability")
            ax.set_title("Error Burst Length Distribution")
            ax.grid(True, alpha=0.3)
            files.append(savefig(fig, "burst_length_distribution.png"))

    # ------------------------------------------------------------ figurile lucrarii (IC 99 %)
    if has_snr:
        try:
            files += paper_figures(df, config.output_path, simname=simname)
        except Exception as e:
            print(f"[adropt] paper_figures skipped: {e}")

    csv_path = config.output_path / "adropt_analysis.csv"
    df.to_csv(csv_path, index=False)
    files.append(str(csv_path))

    print(f"\n{'='*60}")
    print(f"ADRopt analysis complete! Generated {len(files)} files")
    print(f"Output directory: {config.output_path}")
    print(f"{'='*60}")
    return {"scenario": "adropt", "rows": len(df),
            "models": list(df["adrType"].unique()) if "adrType" in df.columns else ["ADRopt"],
            "files": files}


# ======================================================================== figurile lucrarii
def _agg(df, alg, gw, fec, metric, snr_col):
    sub = df[(df["adr_type"] == alg) & (df["nGateways"] == gw) & (df["fec"] == fec)]
    rows = [(snr, *stats.ci99(g[metric])) for snr, g in sub.groupby(snr_col)]
    return pd.DataFrame(rows, columns=["snr", "mean", "ci"]).sort_values("snr")


def _snr_col(df):
    for c in ("snrDb", "meanSnrDb", "snr"):
        if c in df.columns and df[c].notna().any() and df[c].nunique() > 1:
            return c
    return None


def _gateways(df):
    return [g for g in GATEWAYS if g in set(df["nGateways"].dropna())]


def _toa_ratio(d):
    """Costul in timp de emisie pe pachet al aplicatiei, fata de SF7 fara codare: cadre / pachet x
    NbTrans final x ToA(SF final) / ToA(SF7). None daca rularile nu au SF-ul final (ns-3)."""
    needed = {"finalSF", "finalNbTrans", "mac_sent", "source_sent", "fec", "adr_type"}
    if not needed.issubset(d.columns):
        return None
    import numpy as np
    d = d.copy()
    d["finalSF"] = pd.to_numeric(d["finalSF"], errors="coerce")
    d["finalNbTrans"] = pd.to_numeric(d["finalNbTrans"], errors="coerce")
    if d["finalSF"].notna().sum() == 0:
        return None
    frames_per_src = (pd.to_numeric(d["mac_sent"], errors="coerce")
                      / pd.to_numeric(d["source_sent"], errors="coerce")).clip(lower=1.0)
    d["toa_ratio"] = (frames_per_src * d["finalNbTrans"]
                      * d["finalSF"].map(lambda s: lora.toa(s) if pd.notna(s) else np.nan) / lora.toa(7))
    return d


def _panels(n, w, h):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, n, figsize=(w * n, h), sharey=True, squeeze=False)
    return fig, axes[0]


def _save(fig, output_path, name):
    import matplotlib.pyplot as plt
    out = Path(output_path) / name
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return [str(out)]


def plot_der_vs_snr_panels(df, output_path, simname="", snr_col=None):
    """Figura 3 a lucrarii: y liniar 0..1, un panou pe porti, ADR-TTN fara codare si ADRopt cu codare,
    IC 99 %, linia aurie la 0,01, pragul ADRopt al lucrarii punctat."""
    snr_col = snr_col or _snr_col(df)
    if snr_col is None or not {"der_err", "adr_type", "fec"}.issubset(df.columns):
        return []
    gws = _gateways(df)
    if not gws:
        return []
    fig, axes = _panels(len(gws), 4.2, 4.2)
    for ax, gw in zip(axes, gws):
        for alg, fec, c, mk, fill, lbl in _PAPER_SERIES:
            d = _agg(df, alg, gw, fec, "der_err", snr_col)
            if d.empty:
                continue
            ax.errorbar(d["snr"], d["mean"], yerr=d["ci"], fmt=mk, color=c, markersize=3.5,
                        markerfacecolor=fill, elinewidth=0.6, capsize=1.5, linestyle="none", label=lbl)
        ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, zorder=1)
        thr = PAPER_ADROPT_DER001_THRESHOLD.get(gw)
        if thr is not None:
            ax.axvline(thr, color="grey", linestyle=":", linewidth=1, zorder=0)
        ax.set_ylim(-0.02, 1.03)
        ax.set_xlim(-31, 11)
        ax.set_xlabel(r"$\overline{SNR}$ (dB)")
        ax.set_title(f"{gw} GW")
        ax.grid(True, alpha=0.3)
    axes[0].set_ylabel("Data Error Rate")
    axes[-1].legend(fontsize=9, loc="upper right")
    tag = f" — {simname}" if simname else ""
    fig.suptitle(f"Fig. 3 — DER_err vs SNR, simulated Rayleigh{tag} (99% CI)   "
                 "grey dotted = paper ADRopt 0.01 threshold", y=1.03, fontsize=10)
    fig.tight_layout()
    return _save(fig, output_path, "fig3_der_vs_snr_panels.png")


def plot_toa_overhead_vs_snr(df, output_path, simname="", snr_col=None):
    """Figura 4 a lucrarii: costul in timp de emisie pe SNR, aceleasi doua serii, IC 99 %."""
    snr_col = snr_col or _snr_col(df)
    d = _toa_ratio(df) if snr_col is not None else None
    if d is None:
        return []
    gws = _gateways(d)
    if not gws:
        return []
    fig, axes = _panels(len(gws), 4.2, 4.2)
    for ax, gw in zip(axes, gws):
        for alg, fec, c, mk, fill, lbl in _PAPER_SERIES:
            a = _agg(d, alg, gw, fec, "toa_ratio", snr_col)
            if a.empty:
                continue
            ax.errorbar(a["snr"], a["mean"], yerr=a["ci"], fmt=mk, color=c, markersize=3.5,
                        markerfacecolor=fill, elinewidth=0.6, capsize=1.5, linestyle="none", label=lbl)
        ax.set_xlim(-31, 11)
        ax.set_ylim(bottom=0)
        ax.set_xlabel(r"$\overline{SNR}$ (dB)")
        ax.set_title(f"{gw} GW")
        ax.grid(True, alpha=0.3)
    axes[0].set_ylabel("Time On Air Overhead Ratio\n(norm. to no FEC, SF7, NbTrans=1)")
    axes[-1].legend(fontsize=9, loc="upper right")
    tag = f" — {simname}" if simname else ""
    fig.suptitle(f"Fig. 4 — ToA overhead vs SNR, simulated Rayleigh{tag} (99% CI)", y=1.03, fontsize=10)
    fig.tight_layout()
    return _save(fig, output_path, "fig4_toa_overhead_vs_snr.png")


def plot_der_vs_snr_all(df, output_path, simname="", snr_col=None):
    """Ca figura 3, cu toate cele patru combinatii algoritm x codare, y logaritmic."""
    snr_col = snr_col or _snr_col(df)
    if snr_col is None or not {"der_err", "adr_type", "fec"}.issubset(df.columns):
        return []
    gws = _gateways(df)
    if not gws:
        return []
    algs = [a for a in ("adropt", "adrttn") if a in set(df["adr_type"].dropna())]
    fig, axes = _panels(len(gws), 5, 4.5)
    for ax, gw in zip(axes, gws):
        for alg in algs:
            for fec in (False, True):
                c, ls, mk, lbl = _ALL_STYLE[(alg, fec)]
                d = _agg(df, alg, gw, fec, "der_err", snr_col)
                if d.empty:
                    continue
                me = max(1, len(d) // 18)
                lo = (d["mean"] - d["ci"]).clip(lower=DER_FLOOR)
                hi = (d["mean"] + d["ci"]).clip(lower=DER_FLOOR)
                ax.fill_between(d["snr"], lo, hi, color=c, alpha=0.12)
                ax.plot(d["snr"], d["mean"].clip(lower=DER_FLOOR), ls, color=c, marker=mk, markevery=me,
                        markersize=4, linewidth=1.3, label=lbl)
        ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5)
        ax.set_yscale("log")
        ax.set_ylim(DER_FLOOR, 1.1)
        ax.set_xlim(-31, 11)
        ax.set_xlabel(r"$\overline{SNR}$ (dB)")
        ax.set_title(f"{gw} GW")
        ax.grid(True, which="both", alpha=0.3)
    axes[0].set_ylabel("Data Error Rate (log)")
    axes[-1].legend(fontsize=7, loc="lower left")
    tag = f" — {simname}" if simname else ""
    fig.suptitle(f"DER_err vs SNR — all series (ADRopt/ADR-TTN × FEC){tag}, 99% CI", y=1.03, fontsize=10)
    fig.tight_layout()
    return _save(fig, output_path, "fig3_der_vs_snr_all.png")


def plot_toa_overhead_vs_snr_all(df, output_path, simname="", snr_col=None):
    """Ca figura 4, cu toate cele patru combinatii algoritm x codare."""
    snr_col = snr_col or _snr_col(df)
    d = _toa_ratio(df) if snr_col is not None else None
    if d is None:
        return []
    gws = _gateways(d)
    algs = [a for a in ("adropt", "adrttn") if a in set(d["adr_type"].dropna())]
    if not gws:
        return []
    fig, axes = _panels(len(gws), 5, 4.5)
    for ax, gw in zip(axes, gws):
        for alg in algs:
            for fec in (False, True):
                c, ls, mk, lbl = _ALL_STYLE[(alg, fec)]
                a = _agg(d, alg, gw, fec, "toa_ratio", snr_col)
                if a.empty:
                    continue
                me = max(1, len(a) // 18)
                ax.fill_between(a["snr"], a["mean"] - a["ci"], a["mean"] + a["ci"], color=c, alpha=0.12)
                ax.plot(a["snr"], a["mean"], ls, color=c, marker=mk, markevery=me, markersize=4,
                        linewidth=1.3, label=lbl)
        ax.set_xlim(-31, 11)
        ax.set_ylim(bottom=0)
        ax.set_xlabel(r"$\overline{SNR}$ (dB)")
        ax.set_title(f"{gw} GW")
        ax.grid(True, alpha=0.3)
    axes[0].set_ylabel("Time On Air Overhead Ratio")
    axes[-1].legend(fontsize=7, loc="upper right")
    tag = f" — {simname}" if simname else ""
    fig.suptitle(f"ToA overhead vs SNR — all series (ADRopt/ADR-TTN × FEC){tag}, 99% CI",
                 y=1.03, fontsize=10)
    fig.tight_layout()
    return _save(fig, output_path, "fig4_toa_overhead_vs_snr_all.png")


def paper_figures(df, output_path, simname=""):
    """Toate figurile lucrarii pe care datele le permit: cele doua serii ale lucrarii si varianta cu
    toate cele patru combinatii algoritm x codare."""
    files = []
    files += plot_der_vs_snr_panels(df, output_path, simname=simname)
    files += plot_toa_overhead_vs_snr(df, output_path, simname=simname)
    files += plot_der_vs_snr_all(df, output_path, simname=simname)
    files += plot_toa_overhead_vs_snr_all(df, output_path, simname=simname)
    return files
