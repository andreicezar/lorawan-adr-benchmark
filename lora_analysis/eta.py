# -*- coding: utf-8 -*-
"""Baleiajul marjei eta cu cadenta noua (P1, 2026-10-01): castigul de livrare fata de eta = 0 si costul in
cadre, cu si fara FEC, in ambele simulatoare.

  python3 -m lora_analysis eta --ns3 <folderele run_dense1k_*_eta_*> --flora <folder cu .sca>

sigma si pasul: lora_analysis.stats (diferenta mediilor / (s_pooled · √(2/n)); semnificativ = |sigma| >= 3).
Rularile: lora_analysis.ns3.arms si lora_analysis.flora.arms. cadre = transmisii fizice (ns-3 Σ sentPackets
din _nodes.csv, FLoRa Σ numSent).
"""
import argparse
import statistics as st

from . import flora, ns3, stats

ETAS = ["0", "2", "8", "16", "32"]


def arm(eta, fec):
    if fec:
        return "adropt" if eta == "0" else "adropt_eta%s" % eta
    return "adropt_nofec" if eta == "0" else "adropt_eta%s_nofec" % eta


def cell(rows, base):
    if not rows:
        return "—"
    m = "%.2f" % st.mean(r["der"] for r in rows)
    if base is None or rows is base:
        return m
    r = stats.step(rows, base)
    if r is None:
        return m
    mark = "" if abs(r["s"]) >= stats.SIG else " ns"
    return "%s (%+.2f pp, %+.1f σ%s, cadre %s)" % (m, r["d"], r["s"], mark,
                                                    "—" if r["tx"] is None else "%+.0f%%" % r["tx"])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis eta",
                                 description="baleiajul eta: castig fata de eta = 0, ambele simulatoare")
    ap.add_argument("--ns3", nargs="+", default=[], help="folderele run_dense1k_* ale baleiajului")
    ap.add_argument("--flora", default=None, help="folderul cu .sca (redus/n<N>_ue)")
    a = ap.parse_args(argv)
    N3 = ns3.arms(a.ns3)
    FL = flora.arms(a.flora) if a.flora else {}
    for fec in (True, False):
        print("\n%s — livrare %% (Δ față de η = 0, σ, cadre)" % ("CU FEC" if fec else "FĂRĂ FEC"))
        print("| η | ns-3 | FLoRa |")
        print("|---|---|---|")
        b3, bf = N3.get(arm("0", fec)), FL.get(arm("0", fec))
        for eta in ETAS:
            print("| %s | %s | %s |" % (eta, cell(N3.get(arm(eta, fec)), b3), cell(FL.get(arm(eta, fec)), bf)))
    print("\nns = nesemnificativ (|σ| < 3). Bratele lipsa apar ca —.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
