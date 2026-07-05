#!/usr/bin/env python3
"""
DER-vs-nED analyzer for the multi-ED scaling study (ns-3 + FLoRa).

The existing adropt analyzers group by (snr, nGW, adr, fec) only, so they BLEND
different ED counts. This one adds nED as the x-axis: for each (snr, nGW, adr,
fec) it plots after-FEC DER_err vs number of EDs, means over reps, and writes a
tidy summary CSV.

  python3 analyze_ned.py --ns3   <ns3_run_dir>            -o ned_plots
  python3 analyze_ned.py --flora <flora_export_dir>       -o ned_plots
  python3 analyze_ned.py --ns3 <dir> --flora <dir>        -o ned_plots   # + overlay
"""
import sys, glob, os, argparse
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

def _norm(df):
    df = df.rename(columns={"meanSnrDb": "snr", "snrDb": "snr",
                            "nDevices": "nED", "adrType": "adr", "adr_type": "adr"})
    df["adr"] = (df["adr"].astype(str).str.replace("ns3::", "", regex=False)
                 .str.strip().str.strip('"').str.lower()
                 .replace({"adroptcomponent": "adropt", "adrcomponent": "adrttn", "max": "adrttn"}))
    df["fec"] = df["fec"].astype(str).str.strip().str.strip('"').str.lower().isin(["true", "1", "1.0"])
    for c in ["snr", "nED", "nGateways", "der_extr", "der_err"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    if "der_err" not in df.columns or df["der_err"].isna().all():
        df["der_err"] = 1.0 - df["der_extr"]
    return df

def load_ns3(path):
    if os.path.isdir(path):
        agg = os.path.join(path, "ned_sweep.csv")
        if os.path.isfile(agg):
            df = pd.read_csv(agg)
        else:
            files = glob.glob(os.path.join(path, "summaries", "*.csv"))
            if not files:
                raise SystemExit(f"[ns3] no ned_sweep.csv and no summaries/*.csv under {path}")
            df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    else:
        df = pd.read_csv(path)
    d = _norm(df); d["sim"] = "ns-3"; return d

def load_flora(export_dir):
    sys.path.insert(0, "/home/andrei/dev/omnet/flora/simulations")
    from flora_analysis.loaders.adropt_loader import AdroptLoader
    df = AdroptLoader(export_dir).load()
    if df is None or df.empty:
        raise SystemExit(f"[flora] adropt_loader returned no rows for {export_dir}")
    d = _norm(df); d["sim"] = "FLoRa"; return d

def grouped(df):
    return df.groupby(["snr", "nGateways", "adr", "fec", "nED"], as_index=False)["der_err"].mean()

def analyze_one(df, outdir, label):
    os.makedirs(outdir, exist_ok=True)
    g = grouped(df); rows = []
    for snr in sorted(g.snr.dropna().unique()):
        sub = g[g.snr == snr]
        plt.figure(figsize=(8, 5))
        for (gw, adr), s in sub.groupby(["nGateways", "adr"]):
            s = s.sort_values("nED")
            plt.plot(s.nED, s.der_err.clip(lower=1e-5), marker="o", label=f"{int(gw)} GW {adr}")
            for _, r in s.iterrows():
                rows.append(dict(sim=label, snr=snr, nGateways=int(gw), adr=adr,
                                 nED=int(r.nED), der_err=float(r.der_err)))
        plt.axhline(0.01, ls="--", color="gray", alpha=0.6)
        plt.yscale("log"); plt.ylim(1e-5, 1.2)
        plt.xlabel("number of EDs (nED)"); plt.ylabel("after-FEC DER_err")
        plt.title(f"{label}: DER_err vs nED  (mean SNR {snr:g} dB)")
        plt.legend(fontsize=8, ncol=2); plt.grid(alpha=0.3, which="both")
        plt.tight_layout(); plt.savefig(f"{outdir}/der_vs_ned_snr{snr:g}.png", dpi=150); plt.close()
    pd.DataFrame(rows).to_csv(f"{outdir}/ned_summary.csv", index=False)
    print(f"[{label}] {len(df)} rows -> {len(rows)} points; plots + ned_summary.csv in {outdir}")
    return pd.DataFrame(rows)

def overlay(ns3_sum, flo_sum, outdir):
    os.makedirs(outdir, exist_ok=True)
    both = pd.concat([ns3_sum, flo_sum], ignore_index=True)
    for snr in sorted(both.snr.dropna().unique()):
        plt.figure(figsize=(8, 5))
        for (sim, gw, adr), s in both[both.snr == snr].groupby(["sim", "nGateways", "adr"]):
            s = s.sort_values("nED")
            ls = "-" if sim == "FLoRa" else "--"
            plt.plot(s.nED, s.der_err.clip(lower=1e-5), marker="o", ls=ls, label=f"{sim} {gw}GW {adr}")
        plt.axhline(0.01, ls=":", color="gray"); plt.yscale("log"); plt.ylim(1e-5, 1.2)
        plt.xlabel("nED"); plt.ylabel("after-FEC DER_err")
        plt.title(f"ns-3 vs FLoRa: DER_err vs nED (SNR {snr:g} dB)")
        plt.legend(fontsize=7, ncol=2); plt.grid(alpha=0.3, which="both")
        plt.tight_layout(); plt.savefig(f"{outdir}/overlay_der_vs_ned_snr{snr:g}.png", dpi=150); plt.close()
    print(f"[overlay] wrote ns-3-vs-FLoRa plots to {outdir}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ns3"); ap.add_argument("--flora")
    ap.add_argument("-o", "--out", default="ned_plots")
    a = ap.parse_args()
    ns3_sum = flo_sum = None
    if a.ns3:   ns3_sum = analyze_one(load_ns3(a.ns3),   os.path.join(a.out, "ns3"),   "ns-3")
    if a.flora: flo_sum = analyze_one(load_flora(a.flora), os.path.join(a.out, "flora"), "FLoRa")
    if ns3_sum is not None and flo_sum is not None:
        overlay(ns3_sum, flo_sum, os.path.join(a.out, "overlay"))
    if ns3_sum is None and flo_sum is None:
        ap.error("give --ns3 and/or --flora")
