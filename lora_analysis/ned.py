# -*- coding: utf-8 -*-
"""Baleiajele multi-dispozitiv (run_ned_sweep.sh, run_ned_dist_sweep.sh): livrarea in functie de
numarul de dispozitive.

  python3 -m lora_analysis ned --input <folder run_ned*> [--output <folder>]
  python3 -m lora_analysis ned --sim flora --input <export JSON json_*_ned*> [--output <folder>]

Analiza SNR grupeaza dupa (SNR, porti, algoritm, codare), deci ar amesteca numerele de dispozitive
intr-un singur punct; aici numarul de dispozitive e pe axa x. Curbele sunt conditionate de SNR-ul mediu
(baleiajele cu SNR fix) sau de distanta (baleiajele cu propagare reala), cate o figura pe valoare:
  der_err_vs_ned_<snr|d><v>.png    eroarea dupa codare, axa logaritmica, linia la 0,01
  der_extr_vs_ned_<snr|d><v>.png   livrarea (%), axa taiata sub cea mai joasa curba
  ned_summary.csv                  mediile pe repetitii
Fiecare curba (porti, algoritm, codare) are o culoare proprie; algoritmul da si linia (ADRopt
continua, standard punctata), codarea markerul (^ cu, o fara), la fel in toate figurile.
Tabelul vine din lora_analysis.ns3.table sau lora_analysis.flora.table (aceleasi coloane; SNR-ul ns-3 e
meanSnrDb, al FLoRa snrDb).
"""
from typing import List

import pandas as pd

from . import flora, ns3


def analyze(config, sim="ns3") -> dict:
    print("Loading NED (multi-ED scaling) scenario data...")
    df = (flora if sim == "flora" else ns3).table(config.input_path)
    if df.empty:
        print("[ERROR] No data loaded")
        return {"error": "No data loaded"}
    return report(df, config)


def report(df, config) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    def _plain_ticks(v, _pos):
        # axa logaritmica cu zecimale (0.0001, 0.001, ...), nu 10^-n
        if v <= 0:
            return "0"
        return f"{v:.10f}".rstrip("0").rstrip(".")

    # axa de conditionare: SNR-ul cand exista (baleiaje cu SNR fix), altfel distanta (propagare reala)
    axis_col = axis_name = axis_unit = axis_tag = None
    for c in ("snrDb", "meanSnrDb", "snr"):
        if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any():
            axis_col, axis_name, axis_unit, axis_tag = c, "SNR", "dB", "snr"
            break
    if axis_col is None:
        for c in ("distance_m", "distance", "dist"):
            if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any():
                axis_col, axis_name, axis_unit, axis_tag = c, "distance", "m", "d"
                break
    if axis_col is None:
        df["__cond"] = 0.0
        axis_col, axis_name, axis_unit, axis_tag = "__cond", "condition", "", "c"
    df[axis_col] = pd.to_numeric(df[axis_col], errors="coerce")
    print(f"[ned] conditioning axis: {axis_name} ({axis_col})")

    if "adr_type" not in df.columns:
        df["adr_type"] = "adropt"
    if "fec" not in df.columns:
        df["fec"] = False
    if "nDevices" not in df.columns or df["nDevices"].nunique() < 2:
        print("[WARN] nDevices is missing or single-valued — this does not look "
              "like a multi-ED (nED) sweep; the DER-vs-nED plots will be degenerate.")

    ned_vals = sorted(df["nDevices"].dropna().unique().tolist()) if "nDevices" in df.columns else []
    print(f"Loaded {len(df)} rows; nED values: {ned_vals}")
    config.output_path.mkdir(parents=True, exist_ok=True)
    files: List[str] = []

    def savefig(fig, name: str) -> str:
        path = config.output_path / name
        fig.savefig(path, dpi=getattr(config, "dpi", 150), bbox_inches="tight")
        plt.close(fig)
        return str(path)

    keys = [axis_col, "nGateways", "adr_type", "fec", "nDevices"]
    metric_cols = [c for c in ("der_err", "der_extr") if c in df.columns]
    if not metric_cols:
        print("[ERROR] neither der_err nor der_extr present")
        return {"error": "no DER columns"}
    g = df.groupby(keys, as_index=False)[metric_cols].mean()

    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    combos = sorted(g[["nGateways", "adr_type", "fec"]].drop_duplicates().itertuples(index=False, name=None))
    combo_color = {c: colors[i % len(colors)] for i, c in enumerate(combos)}

    # (metrica, eticheta y, fisier, axa logaritmica?)
    plot_specs = []
    if "der_err" in metric_cols:
        plot_specs.append(("der_err", "after-FEC DER_err", "der_err_vs_ned", True))
    if "der_extr" in metric_cols:
        plot_specs.append(("der_extr", "extraction rate (DER_extr)", "der_extr_vs_ned", False))

    for metric, ylab, fname, logy in plot_specs:
        for val in sorted(g[axis_col].dropna().unique()):
            sub = g[g[axis_col] == val]
            if sub.empty:
                continue
            fig, ax = plt.subplots(figsize=(8, 5))
            for (gw, adr, fec), s in sub.groupby(["nGateways", "adr_type", "fec"]):
                s = s.sort_values("nDevices")
                ls = "-" if str(adr) == "adropt" else "--"
                mk = "^" if fec else "o"
                lbl = f"{int(gw)}GW {adr}{'+FEC' if fec else ''}"
                color = combo_color.get((gw, adr, fec), colors[0])
                y = s[metric].clip(lower=1e-5) if logy else s[metric] * 100
                ax.plot(s["nDevices"], y, marker=mk, linestyle=ls, color=color, label=lbl, markersize=5)
            ax.set_xlabel("number of end devices (nED)")
            if logy:
                ax.axhline(0.01, ls=":", color="gray", alpha=0.6)
                ax.set_yscale("log")
                ax.set_ylim(1e-5, 1.2)
                ax.yaxis.set_major_formatter(FuncFormatter(_plain_ticks))
                ax.set_ylabel(ylab)
            else:
                ax.set_ylabel(ylab + " (%)")
                # 100 % ramane plafonul, iar podeaua urca pana sub cea mai joasa curba, ca deficitele
                # sub un procent sa se vada (o axa fixa 0-100 % le ascunde); axa taiata e intentionata
                lo = float((sub[metric] * 100.0).min())
                margin = max(0.05, (100.0 - lo) * 0.15)
                ax.set_ylim(max(0.0, lo - margin), 100.0 + margin)
            ax.set_title(f"{ylab} vs nED ({axis_name} {val:g} {axis_unit})".rstrip())
            ax.legend(fontsize=8, ncol=2)
            ax.grid(True, alpha=0.3, which="both")
            files.append(savefig(fig, f"{fname}_{axis_tag}{val:g}.png"))

    out = g.rename(columns={"nDevices": "nED", "adr_type": "adr"})
    csv_path = config.output_path / "ned_summary.csv"
    out.to_csv(csv_path, index=False)
    files.append(str(csv_path))
    print(f"[ned] {len(df)} rows -> {len(out)} grouped points; wrote {len(files)} files to {config.output_path}")
    return {"scenario": config.scenario.name, "rows": len(df),
            "models": sorted(df["adr_type"].dropna().unique().tolist()) if "adr_type" in df.columns else [],
            "files": files}
