# -*- coding: utf-8 -*-
"""Pragul de livrare 0,99 (DER < 0,01, figura 2 din articol) cu cadenta veche fata de cea noua,
ADRopt cu FEC, 1/2/4/8 porti, ambele simulatoare.

    cd ~/dev && python3 tools/compare_snr_prag.py \
        --ns3-nou ns3/ns-3-dev/results_redus/run_snr_* \
        --flora-nou omnet/flora/simulations/redus/snr_prag

Cadenta veche = exact sursele figurii 2 (articol_2/build_figures_ro.py: _curve_fl, _curve_ns).
Pragul = primul SNR, crescator, la care livrarea medie pe repetitii ajunge la 0,99 (_cross din
articol). Cadenta noua = baleiajul restrans (-26..-12 dB, o singura metoda, numai cu FEC).

P4 (2026-10-02), ADR standard cu FEC (Tabelul I), aceleasi surse vechi filtrate pe adrttn:

    cd ~/dev && python3 tools/compare_snr_prag.py --metoda adrttn \
        --ns3-nou <folderul run_snr_* al rularii P4> \
        --flora-nou omnet/flora/simulations/redus/snr_prag_adrttn
"""
import argparse
import collections
import csv
import glob
import os
import re
import statistics as st

FL_OLD = ("/home/andrei/dev/omnet/flora/simulations/analysis_results/"
          "json_20260806_002142_adropt_snr_sweep_4596/adropt_analysis.csv")
NS_OLD = "/home/andrei/dev/ns3/ns-3-dev/results/run_snr_*/summaries/*.csv"
PAPER = {1: -21.5, 2: -22.5, 4: -24.0, 8: -25.0}
GWS = [1, 2, 4, 8]


def fl_old(g):
    a = collections.defaultdict(list)
    for r in csv.DictReader(open(FL_OLD)):
        if (M in r["adrMethod"] and str(r["fec"]).lower().startswith("t")
                and int(float(r["nGateways"])) == g):
            a[float(r["snrDb"])].append(float(r["der_extr"]))
    return a


def ns(files, g):
    a = collections.defaultdict(list)
    for f in files:
        b = os.path.basename(f)
        if not b.startswith(NS_PREFIX) or "nofec" in b or "gw%d_" % g not in b or b.endswith("_nodes.csv"):
            continue
        try:
            for r in csv.DictReader(open(f)):
                a[float(r["meanSnrDb"])].append(float(r["der_extr"]))
        except Exception:
            pass
    return a


def fl_new(folder, g):
    a = collections.defaultdict(list)
    for p in glob.glob(os.path.join(folder, "*.sca")):
        m = PAT.search(os.path.basename(p))
        if not m or int(m.group(2)) != g:
            continue
        for line in open(p, errors="replace"):
            if line.startswith("scalar ") and "networkServer" in line and " LoRa_NS_DER_after_FEC_gf256 " in line:
                a[float(m.group(1))].append(float(line.split()[3]))
                break
    return a


def cross(a, target=0.99):
    for s in sorted(a):
        if st.mean(a[s]) >= target:
            return s
    return None


def f1(x):
    return "—" if x is None else ("%+.1f" % x).replace(".", ",").replace("-", "−")


ap = argparse.ArgumentParser(description="pragul SNR al figurii 2: cadenta veche fata de cea noua")
ap.add_argument("--ns3-nou", nargs="+", default=[], help="folderele run_snr_* ale baleiajului restrans")
ap.add_argument("--flora-nou", default=None, help="folderul cu .sca al baleiajului restrans")
ap.add_argument("--metoda", choices=["adropt", "adrttn"], default="adropt",
                help="adropt (implicit, figura 2) sau adrttn (P4: ADR standard cu FEC)")
# 2026-10-03: referinta alta decat cadenta initiala (de ex. baleiajul restrans fara limita UE de 1%,
# fata de cel cu limita); coloanele „vechi” devin „ref”, „nou” devin „test”
ap.add_argument("--ref-ns3", nargs="+", default=None, help="folderele run_snr_* ale referintei")
ap.add_argument("--ref-flora", default=None, help="folderul cu .sca al referintei")
a = ap.parse_args()
M = a.metoda
NAME = {"adropt": "ADRopt", "adrttn": "ADR standard"}[M]
NS_PREFIX = {"adropt": "adropt_", "adrttn": "adr_"}[M]   # run_snr_sweep.sh: ns3::AdrComponent -> adr_
PAT = re.compile(r'a1-snr(-?[0-9.]+)-ngw(\d+)-"%s"-fectrue-rep(\d+)\.sca$' % M)
REF = a.ref_ns3 is not None or a.ref_flora is not None
V, N = ("ref", "test") if REF else ("vechi", "nou")

ns_old_files = (glob.glob(NS_OLD) if not REF else
                [f for d in (a.ref_ns3 or []) for f in glob.glob(os.path.join(d, "summaries", "*.csv"))])
ns_new_files = [f for d in a.ns3_nou for f in glob.glob(os.path.join(d, "summaries", "*.csv"))]
C = {g: {"fo": (fl_new(a.ref_flora, g) if a.ref_flora else {}) if REF else fl_old(g),
         "no": ns(ns_old_files, g),
         "fn": fl_new(a.flora_nou, g) if a.flora_nou else {}, "nn": ns(ns_new_files, g)} for g in GWS}

print("Pragul: primul SNR la care livrarea medie a %s cu FEC ajunge la 0,99 (dB)\n" % NAME)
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
        cell = lambda d: "—" if not d.get(s) else "%.2f ± %.2f (n=%d)" % (
            100 * st.mean(d[s]), 100 * (st.stdev(d[s]) if len(d[s]) > 1 else 0), len(d[s]))
        print("  %6.1f | %s | %s | %s | %s" % (s, cell(c["fo"]), cell(c["fn"]), cell(c["no"]), cell(c["nn"])))
