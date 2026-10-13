#!/usr/bin/env python3
"""Skeptical verification of the channel-effects grid results (FLoRa + ns-3).

Checks, per channel (ray / shadow / both):
  1. raw row count = 360 (120 configs x 3 reps)
  2. stochasticity fingerprint: reps of the same config DIFFER (fading/shadowing
     actually drawn) - counts configs where mac_received varies across reps
  3. channel actually degrades the RAW link: mean raw plr > 0 (vs none ~0)
  4. ADRopt hedging fingerprint: finalSF at d=1000/nED=1/gw=1 vs baseline SF7
  5. extraction (der_extr) by distance and the nED=200 corner, vs ns-3
"""
import sys, glob
import pandas as pd

sys.path.insert(0, "/home/andrei/dev/omnet/flora/simulations")
from flora_analysis.loaders.adropt_loader import AdroptLoader

FL_EXP = "/home/andrei/dev/omnet/flora/simulations/json_exports"
NS_RES = "/home/andrei/dev/ns3/ns-3-dev/results"

CHANNELS = {
    "ray":    (f"{FL_EXP}/json_20260705_091125_adropt_ned_chan_ray_2329",    f"{NS_RES}/run_neddist_ray_20260705_080303/ned_sweep.csv"),
    "shadow": (f"{FL_EXP}/json_20260705_091125_adropt_ned_chan_shadow_8745", f"{NS_RES}/run_neddist_shadow_20260705_081749/ned_sweep.csv"),
    "both":   (f"{FL_EXP}/json_20260705_091125_adropt_ned_chan_both_9356",   f"{NS_RES}/run_neddist_both_20260705_083056/ned_sweep.csv"),
}
BASELINE = f"{FL_EXP}/json_20260629_095839_adropt_ned_dist_4928"  # none (fading off)


def load_flora(path):
    df = AdroptLoader(path).load()
    df["distance_m"] = pd.to_numeric(df["distance_m"], errors="coerce")
    return df


base = load_flora(BASELINE)
b = base[(base.adr_type == "adropt") & (base.distance_m == 1000) &
         (base.nDevices == 1) & (base.nGateways == 1)]
print(f"baseline (none) d1000/nED1/gw1: finalSF={b.finalSF.iloc[0]}, raw plr={b.plr.iloc[0]:.3f}, der={b.der_extr.iloc[0]:.4f}\n")

for ch, (fl_path, ns_path) in CHANNELS.items():
    fl = load_flora(fl_path)
    ns = pd.read_csv(ns_path)
    ns["adr_type"] = ns.adrType.map({"ns3::AdrOptComponent": "adropt", "ns3::AdrComponent": "adrttn"})
    a = fl[fl.adr_type == "adropt"]

    print(f"########## channel = {ch} ##########")
    # 1. counts
    print(f"  rows: FLoRa={len(fl)} (expect 360), ns-3={len(ns)} (expect 360)")

    # 2. stochasticity: reps differ?
    key = ["distance_m", "nDevices", "nGateways", "adr_type"]
    var = fl.groupby(key)["mac_received"].nunique()
    print(f"  configs with rep-to-rep variation in mac_received: {(var > 1).sum()}/{len(var)}")

    # 3. raw link degradation (channel applied?)
    print(f"  FLoRa mean raw plr (adropt rows): {a.plr.mean():.3f}  (none baseline ~0.00x)")

    # 4. hedging fingerprint at the easiest cell
    h = a[(a.distance_m == 1000) & (a.nDevices == 1) & (a.nGateways == 1)]
    print(f"  finalSF @ d1000/nED1/gw1 across reps: {sorted(h.finalSF.tolist())} (baseline: 7)")

    # 5. extraction by distance (mean over nED<=100, gw, reps) + nED=200 corner
    lo = a[a.nDevices <= 100]
    ex = lo.groupby("distance_m").der_extr.mean()
    nsl = ns[(ns.adr_type == "adropt") & (ns.nDevices <= 100)].groupby("distance_m").der_extr.mean()
    print("  extraction (nED<=100): " + "  ".join(
        f"d{int(d)}: FL={ex[d]:.4f}/ns3={nsl.get(d, float('nan')):.4f}" for d in sorted(ex.index)))
    c200 = a[a.nDevices == 200].groupby("distance_m").der_extr.mean()
    n200 = ns[(ns.adr_type == "adropt") & (ns.nDevices == 200)].groupby("distance_m").der_extr.mean()
    print("  extraction (nED=200) : " + "  ".join(
        f"d{int(d)}: FL={c200[d]:.4f}/ns3={n200.get(d, float('nan')):.4f}" for d in sorted(c200.index)))
    sf200 = a[(a.nDevices == 200)].groupby("distance_m").finalSF.agg(lambda s: s.mode().iat[0])
    print("  dominant finalSF (nED=200): " + "  ".join(f"d{int(d)}: SF{int(v)}" for d, v in sf200.items()))
    print()
