#!/usr/bin/env python3
"""Diagnose the ns-3 ADRopt undershoot at d=4000 under fading+shadowing.

ADRopt's contract: pick the cheapest config whose predicted PER <= PERmax=0.3
(with FEC), letting FEC recover the rest. Its FER model assumes RAYLEIGH-ONLY
fading. If raw PLR stays <=~0.3 under `ray` but blows through 0.3 under `both`
(same mean SNR), the model demonstrably under-predicts loss when shadowing adds
variance -> picks too-aggressive configs -> FEC cliff -> extraction collapse.
"""
import pandas as pd

NS = "/home/andrei/dev/ns3/ns-3-dev/results"
RUNS = {
    "none":   f"{NS}/run_neddist_20260629_090252/ned_sweep.csv",
    "ray":    f"{NS}/run_neddist_ray_20260705_080303/ned_sweep.csv",
    "shadow": f"{NS}/run_neddist_shadow_20260705_081749/ned_sweep.csv",
    "both":   f"{NS}/run_neddist_both_20260705_083056/ned_sweep.csv",
}

frames = []
for ch, p in RUNS.items():
    d = pd.read_csv(p)
    d = d[d.adrType == "ns3::AdrOptComponent"].copy()
    d["channel"] = ch
    frames.append(d)
df = pd.concat(frames)
df["tx_per_ED"] = df.mac_sent / df.nDevices

print("=== ns-3 ADRopt @ d=4000 (per channel; mean over reps, nED, GW) ===")
print(f"{'channel':>7} {'raw plr':>8} {'der_extr':>9} {'tx/ED':>7}   PER target = 0.30")
d4 = df[df.distance_m == 4000]
for ch in ("none", "ray", "shadow", "both"):
    s = d4[d4.channel == ch]
    if s.empty:
        continue
    viol = (s.plr > 0.35).mean() * 100
    print(f"{ch:>7} {s.plr.mean():>8.3f} {s.der_extr.mean():>9.4f} {s.tx_per_ED.mean():>7.0f}"
          f"   rows with plr>0.35: {viol:.0f}%")

print("\n=== raw PLR by distance under `both` (does it exceed 0.3 only where SNR is low?) ===")
b = df[df.channel == "both"].groupby("distance_m")[["plr", "der_extr"]].mean()
print(b.round(3).to_string())

print("\n=== d=4000 `both`: by nED (is it contention or pure link?) 1 GW slice ===")
s = d4[(d4.channel == "both") & (d4.nGateways == 1)].groupby("nDevices")[["plr", "der_extr", "tx_per_ED"]].mean()
print(s.round(3).to_string())

print("\n=== d=4000 `both`: by GW (does macrodiversity fix it?) nED<=10 slice ===")
s = d4[(d4.channel == "both") & (d4.nDevices <= 10)].groupby("nGateways")[["plr", "der_extr"]].mean()
print(s.round(3).to_string())
