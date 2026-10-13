#!/usr/bin/env python3
"""Verify both sims' ned plots use identical legends/colors/symbols.

Re-derives the (nGateways, adr, fec) -> (color, linestyle, marker, label)
mapping exactly as _analyze_ned does (combos sorted from the data, matplotlib
default cycle), for one ns-3 and one FLoRa ned_summary.csv of the same grid,
and diffs them. Usage: check_legend_parity.py <ns3_summary.csv> <flora_summary.csv>
"""
import sys
import pandas as pd
import matplotlib

COLORS = matplotlib.rcParams["axes.prop_cycle"].by_key()["color"]


def legend_map(csv):
    d = pd.read_csv(csv)
    combos = sorted(
        d[["nGateways", "adr", "fec"]].drop_duplicates()
        .itertuples(index=False, name=None)
    )
    out = {}
    for i, (gw, adr, fec) in enumerate(combos):
        ls = "-" if str(adr) == "adropt" else "--"
        mk = "^" if fec else "o"
        lbl = "%dGW %s%s" % (int(gw), adr, "+FEC" if fec else "")
        out[lbl] = (COLORS[i % len(COLORS)], ls, mk)
    return out


ns = legend_map(sys.argv[1])
fl = legend_map(sys.argv[2])
ok = True
print("%-18s %-26s %-26s %s" % ("legend entry", "ns-3 (color,ls,marker)", "FLoRa", "match"))
for k in sorted(set(ns) | set(fl)):
    a, b = ns.get(k), fl.get(k)
    m = a == b
    ok &= m
    print("%-18s %-26s %-26s %s" % (k, a, b, "OK" if m else "MISMATCH"))
print("\nALL LEGENDS/COLORS/SYMBOLS IDENTICAL" if ok else "\nDIFFERENCES FOUND")
sys.exit(0 if ok else 1)
