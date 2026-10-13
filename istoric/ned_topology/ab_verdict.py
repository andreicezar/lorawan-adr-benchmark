#!/usr/bin/env python3
"""A/B verdict: adaptive-margin ADRopt (eta=2) vs stock ADRopt vs ADR-TTN,
frozen spread topology, Rayleigh+shadowing (both), 3 reps.

Success criterion (handoff sec.9): extraction >= 0.99 at 1 GW while cheaper in
airtime than ADR-TTN. Airtime proxy: mean transmissions per ED per source
frame (mac_sent / nED / 300)."""
import sys
import pandas as pd

sys.path.insert(0, "/home/andrei/dev/omnet/flora/simulations")
from flora_analysis.loaders.adropt_loader import AdroptLoader

NS = "/home/andrei/dev/ns3/ns-3-dev/results"
FL = "/home/andrei/dev/omnet/flora/simulations/json_exports"


def load_ns3(run, arm):
    d = pd.read_csv(f"{NS}/{run}/ned_sweep.csv")
    d["adr"] = d.adrType.map({"ns3::AdrOptComponent": "adropt", "ns3::AdrComponent": "adrttn"})
    d["arm"] = arm
    d["sim"] = "ns3"
    return d[["sim", "arm", "adr", "nDevices", "nGateways", "mac_sent", "der_extr"]]


def load_fl(exp, arm):
    d = AdroptLoader(f"{FL}/{exp}").load()
    d = d.rename(columns={"adr_type": "adr"})
    d["arm"] = arm
    d["sim"] = "flora"
    return d[["sim", "arm", "adr", "nDevices", "nGateways", "mac_sent", "der_extr"]]


df = pd.concat([
    load_ns3("run_nedspread_spreadboth_20260705_133712", "stock"),
    load_ns3("run_nedspread_spreadbothvar_20260705_192504", "eta2"),
    load_fl("json_20260705_134158_adropt_ned_spread_both_5736", "stock"),
    load_fl("json_20260705_192857_adropt_ned_spread_bothvar_2296", "eta2"),
])
df["tx_per_frame"] = df.mac_sent / df.nDevices / 300.0

for sim in ("ns3", "flora"):
    s = df[df.sim == sim]
    print(f"================== {sim} — extraction % (both channel, rows=nED) ==================")
    cols = {}
    for arm, adr in (("stock", "adropt"), ("eta2", "adropt"), ("stock", "adrttn")):
        a = s[(s.arm == arm) & (s.adr == adr)]
        if a.empty:
            continue
        piv = a.pivot_table(index="nDevices", columns="nGateways", values="der_extr") * 100
        tag = "TTN" if adr == "adrttn" else arm
        for gw in piv.columns:
            cols[f"{int(gw)}GW/{tag}"] = piv[gw].round(2)
    out = pd.DataFrame(cols)
    out = out[sorted(out.columns, key=lambda c: (int(c.split("GW")[0]),
                                                 {"stock": 0, "eta2": 1, "TTN": 2}[c.split("/")[1]]))]
    print(out.to_string())
    print("--- airtime proxy: mean tx per source frame (1 GW) ---")
    for arm, adr in (("stock", "adropt"), ("eta2", "adropt"), ("stock", "adrttn")):
        a = s[(s.arm == arm) & (s.adr == adr) & (s.nGateways == 1)]
        if a.empty:
            continue
        tag = "ADR-TTN" if adr == "adrttn" else f"adropt/{arm}"
        print(f"    {tag:>14}: {a.tx_per_frame.mean():.3f} tx/frame")
    print()

print("VERDICT inputs: success = eta2 1GW extraction >= 99 AND eta2 tx/frame < ADR-TTN tx/frame.")
