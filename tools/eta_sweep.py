# -*- coding: utf-8 -*-
"""Baleiajul eta cu cadenta noua (P1, 2026-10-01): castigul de livrare al marjei fata de eta = 0
si costul in cadre, cu si fara FEC, in ambele simulatoare.

    cd ~/dev && python3 tools/eta_sweep.py \
        --ns3 ns3/ns-3-dev/results_redus/run_dense1k_n500_nou_plflora_eta_* \
        --flora omnet/flora/simulations/redus/n500_nou

σ ca in build_history: diferenta mediilor / (s_pooled · √(2/n)); semnificativ = |σ| ≥ 3.
cadre = transmisii fizice (ns-3 Σ sentPackets din _nodes.csv, FLoRa Σ numSent).
"""
import argparse
import glob
import os
import re
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import history_data as hd  # noqa: E402

ETAS = ["0", "2", "8", "16", "32"]


def arm(eta, fec):
    if fec:
        return "adropt" if eta == "0" else "adropt_eta%s" % eta
    return "adropt_nofec" if eta == "0" else "adropt_eta%s_nofec" % eta


def load_ns3(dirs):
    arms = {}
    for d in dirs:
        for p in glob.glob(os.path.join(d, "summaries", "*_rep*.csv")):
            m = re.match(r"(.+)_rep(\d+)\.csv$", os.path.basename(p))
            if m:
                arms.setdefault(m.group(1), []).append(hd.ns3_rep(p))
    return arms


def load_flora(folder):
    arms = {}
    for sca in glob.glob(os.path.join(folder, "*.sca")):
        r = hd.flora_rep(sca)
        if r:
            arms.setdefault(r["label"], []).append(r)
    return arms


def step(a, b):
    """Δ livrare (pp), σ, Δ cadre (%) intre bratele a si b."""
    if not a or not b:
        return None
    xa, xb = [r["der"] for r in a], [r["der"] for r in b]
    d = st.mean(xa) - st.mean(xb)
    sp = ((st.stdev(xa) ** 2 + st.stdev(xb) ** 2) / 2.0) ** 0.5 if len(xa) > 1 and len(xb) > 1 else 0
    se = sp * (2.0 / min(len(xa), len(xb))) ** 0.5
    s = d / se if se else float("inf")
    ta = [r["tx"] for r in a if r.get("tx")]
    tb = [r["tx"] for r in b if r.get("tx")]
    tx = 100.0 * (st.mean(ta) - st.mean(tb)) / st.mean(tb) if ta and tb else None
    return d, s, tx


def cell(rows, base):
    if not rows:
        return "—"
    m = "%.2f" % st.mean(r["der"] for r in rows)
    if base is None or rows is base:
        return m
    r = step(rows, base)
    if r is None:
        return m
    d, s, tx = r
    mark = "" if abs(s) >= 3 else " ns"
    return "%s (%+.2f pp, %+.1f σ%s, cadre %s)" % (m, d, s, mark, "—" if tx is None else "%+.0f%%" % tx)


ap = argparse.ArgumentParser(description="baleiajul eta: castig fata de eta = 0, ambele simulatoare")
ap.add_argument("--ns3", nargs="+", default=[], help="folderele run_dense1k_* ale baleiajului")
ap.add_argument("--flora", default=None, help="folderul cu .sca (redus/n<N>_nou)")
a = ap.parse_args()
N3 = load_ns3(a.ns3) if a.ns3 else {}
FL = load_flora(a.flora) if a.flora else {}
for fec in (True, False):
    print("\n%s — livrare %% (Δ față de η = 0, σ, cadre)" % ("CU FEC" if fec else "FĂRĂ FEC"))
    print("| η | ns-3 | FLoRa |")
    print("|---|---|---|")
    b3, bf = N3.get(arm("0", fec)), FL.get(arm("0", fec))
    for eta in ETAS:
        print("| %s | %s | %s |" % (eta, cell(N3.get(arm(eta, fec)), b3), cell(FL.get(arm(eta, fec)), bf)))
print("\nns = nesemnificativ (|σ| < 3). Bratele lipsa apar ca —.")
