#!/usr/bin/env python3
"""Cross-sim comparison on the FROZEN SPREAD topology (heterogeneous links).

ns-3 vs FLoRa, channels none / both (Rayleigh+sigma3.57): ADRopt extraction %
pivot (nED x GW), plus the adrttn baseline at 1 GW for reference.
"""
import pandas as pd

P = {
    ("ns3", "none"):   "/home/andrei/dev/ns3/ns-3-dev/plots/run_nedspread_spreadnone_20260705_133513/ned_summary.csv",
    ("ns3", "both"):   "/home/andrei/dev/ns3/ns-3-dev/plots/run_nedspread_spreadboth_20260705_133712/ned_summary.csv",
    ("flora", "none"): "/home/andrei/dev/omnet/flora/simulations/analysis_results/json_20260705_134158_adropt_ned_spread_none_0257/ned_summary.csv",
    ("flora", "both"): "/home/andrei/dev/omnet/flora/simulations/analysis_results/json_20260705_134158_adropt_ned_spread_both_5736/ned_summary.csv",
}

d = {k: pd.read_csv(v) for k, v in P.items()}

for ch in ("none", "both"):
    print(f"================ channel = {ch} : ADRopt extraction % (rows=nED) ================")
    piv = {}
    for sim in ("flora", "ns3"):
        a = d[(sim, ch)]
        a = a[a.adr == "adropt"]
        piv[sim] = a.pivot_table(index="nED", columns="nGateways", values="der_extr") * 100
    merged = pd.concat({s: piv[s].round(2) for s in ("flora", "ns3")}, axis=1)
    merged.columns = [f"{int(gw)}GW/{s}" for s, gw in merged.columns]
    merged = merged[sorted(merged.columns, key=lambda c: (int(c.split("GW")[0]), c))]
    print(merged.to_string())
    print()

print("=== adrttn reference, 1 GW, extraction % (FLoRa vs ns-3) ===")
for ch in ("none", "both"):
    row = []
    for sim in ("flora", "ns3"):
        a = d[(sim, ch)]
        a = a[(a.adr == "adrttn") & (a.nGateways == 1)]
        row.append(f"{sim}={a.der_extr.mean()*100:.2f}")
    print(f"  {ch:>5}: " + "  ".join(row))
