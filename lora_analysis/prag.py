# -*- coding: utf-8 -*-
"""Pragul de livrare 0,99 (DER < 0,01, figura 2 din articol) cu cadenta veche fata de cea noua, cu FEC,
1/2/4/8 porti, ambele simulatoare.

  python3 -m lora_analysis prag --ns3-nou <folderele run_snr_*> --flora-nou <folder cu .sca>
                                [--metoda adropt|adrttn] [--ref-ns3 <folderele run_snr_*>] [--ref-flora <folder>]

Cadenta veche = exact sursele figurii 2 (articol_2/build_figures_ro.py: _curve_fl, _curve_ns): tabelul
exportului FLoRa din august (FL_OLD) si baleiajele ns-3 din results/run_snr_*. Pragul = primul SNR,
crescator, la care livrarea medie pe repetitii ajunge la 0,99 (lora_analysis.stats.cross). Cadenta noua =
baleiajul restrans (-26..-12 dB, o singura metoda, numai cu FEC). Cu --ref-ns3 / --ref-flora (2026-10-03),
coloanele „vechi” devin „ref” (de ex. baleiajul fara limita UE de 1% fata de cel cu limita), iar „nou”
devin „test”. --metoda adrttn (P4, 2026-10-02): ADR standard cu FEC (Tabelul I), aceleasi surse vechi
filtrate pe adrttn.
"""
import argparse
import csv
import glob
import statistics as st
from collections import defaultdict

from . import flora, ns3, stats

FL_OLD = ("/home/andrei/dev/omnet/flora/simulations/analysis_results/"
          "json_20260806_002142_adropt_snr_sweep_4596/adropt_analysis.csv")
NS_OLD = "/home/andrei/dev/ns3/ns-3-dev/results/run_snr_*"
PAPER = {1: -21.5, 2: -22.5, 4: -24.0, 8: -25.0}
GWS = [1, 2, 4, 8]


def fl_old(method, g):
    """{SNR: [livrarea]} din tabelul exportului FLoRa din august, cu FEC, g porti."""
    a = defaultdict(list)
    with open(FL_OLD) as f:
        for r in csv.DictReader(f):
            if (method in r["adrMethod"] and str(r["fec"]).lower().startswith("t")
                    and int(float(r["nGateways"])) == g):
                a[float(r["snrDb"])].append(float(r["der_extr"]))
    return a


def ns_points(dirs, method, g):
    return ns3.snr_points(ns3.snr_runs(dirs, method, gw=g))


def fl_points(folder, method, g):
    return flora.snr_points(flora.snr_runs(folder, method, gw=g, fec=True))


def cross(a, target=0.99):
    return stats.cross(stats.curve(a), target)


def f1(x):
    return "—" if x is None else ("%+.1f" % x).replace(".", ",").replace("-", "−")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis prag",
                                 description="pragul SNR al figurii 2: cadenta veche fata de cea noua")
    ap.add_argument("--ns3-nou", nargs="+", default=[], help="folderele run_snr_* ale baleiajului restrans")
    ap.add_argument("--flora-nou", default=None, help="folderul cu .sca al baleiajului restrans")
    ap.add_argument("--metoda", choices=["adropt", "adrttn"], default="adropt",
                    help="adropt (implicit, figura 2) sau adrttn (P4: ADR standard cu FEC)")
    ap.add_argument("--ref-ns3", nargs="+", default=None, help="folderele run_snr_* ale referintei")
    ap.add_argument("--ref-flora", default=None, help="folderul cu .sca al referintei")
    a = ap.parse_args(argv)
    M = a.metoda
    name = {"adropt": "ADRopt", "adrttn": "ADR standard"}[M]
    ref = a.ref_ns3 is not None or a.ref_flora is not None
    V, N = ("ref", "test") if ref else ("vechi", "nou")
    ns_old = sorted(glob.glob(NS_OLD)) if not ref else (a.ref_ns3 or [])
    C = {g: {"fo": (fl_points(a.ref_flora, M, g) if a.ref_flora else {}) if ref else fl_old(M, g),
             "no": ns_points(ns_old, M, g),
             "fn": fl_points(a.flora_nou, M, g) if a.flora_nou else {},
             "nn": ns_points(a.ns3_nou, M, g)} for g in GWS}

    print("Pragul: primul SNR la care livrarea medie a %s cu FEC ajunge la 0,99 (dB)\n" % name)
    print("| Porti | FLoRa %s | FLoRa %s | ns-3 %s | ns-3 %s | Lucrarea originala |" % (V, N, V, N))
    print("|---|---|---|---|---|---|")
    for g in GWS:
        c = C[g]
        print("| %d | %s | %s | %s | %s | %s |" % (g, f1(cross(c["fo"])), f1(cross(c["fn"])),
                                                 f1(cross(c["no"])), f1(cross(c["nn"])),
                                                 f1(PAPER[g] if M == "adropt" else None)))

    print("\nLivrarea medie (%%) pe SNR, %s -> %s, numai in zona baleiajului restrans" % (V, N))
    for g in GWS:
        c = C[g]
        snrs = sorted(set(c["fn"]) | set(c["nn"]))
        if not snrs:
            continue
        print("\n%d porti: | SNR | FLoRa %s | FLoRa %s | ns-3 %s | ns-3 %s |" % (g, V, N, V, N))
        for s in snrs:
            cell = lambda d: "—" if not d.get(s) else "%.2f ± %.2f (n=%d)" % (  # noqa: E731
                100 * st.mean(d[s]), 100 * (st.stdev(d[s]) if len(d[s]) > 1 else 0), len(d[s]))
            print("  %6.1f | %s | %s | %s | %s" % (s, cell(c["fo"]), cell(c["fn"]), cell(c["no"]), cell(c["nn"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
