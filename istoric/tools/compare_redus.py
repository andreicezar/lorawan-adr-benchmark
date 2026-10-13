# -*- coding: utf-8 -*-
"""Celula densa REDUSA fata de cea completa: aceleasi afirmatii, aceleasi perechi de brate ca
ADROPT_HISTORY 5.1-5.2 (celula densa), in ambele simulatoare.

    cd ~/dev && python3 tools/compare_redus.py \
        --ns3 ns3/ns-3-dev/results_redus/run_dense1k_n250_vechi_plasa_<data> \
              ns3/ns-3-dev/results_redus/run_dense1k_n250_vechi_<data> \
        --flora omnet/flora/simulations/redus/n250_vechi

Pentru fiecare afirmatie: Δ livrare (pp) si σ in celula completa (arhiva, aceleasi campanii ca
documentul) si in cea redusa; verdictul (|σ| >= 3, acelasi semn in ambele simulatoare), aceeasi
regula ca build_history.verdict; z = (Δ redus − Δ complet) / eroarea lor combinata.
Un efect e "compatibil" daca |z| < 3. Calibrarea are sens numai cu rularile --mod vechi (codul
care a produs arhiva); cu --mod nou tabelul arata ce s-a schimbat, fara sa fie o calibrare.

Cu --ref-ns3 / --ref-flora referinta nu mai e arhiva, ci alta rulare. Pentru efectul cadentei
la acelasi N (singura diferenta dintre rulari este cadenta):
    python3 tools/compare_redus.py \
        --ref-ns3 ns3/ns-3-dev/results_redus/run_dense1k_n500_vechi_* \
        --ref-flora omnet/flora/simulations/redus/n500_vechi \
        --ns3 ns3/ns-3-dev/results_redus/run_dense1k_n500_nou_* \
        --flora omnet/flora/simulations/redus/n500_nou
"""
import argparse
import glob
import math
import os
import re
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import history_data as hd  # noqa: E402
import build_history as B  # noqa: E402  (incarca arhiva celulei complete)

E, BZ, PL, EF = "ENERGIE_0924", "BAZA_0718", "PLASA_0925", "ETAFEC_0915"
# (eticheta, (campania A, bratul A), (campania B, bratul B)) — la fel ca history_text.py;
# in FLoRa bratele au aceleasi nume (energy_from_sca.label_of).
CLAIMS = [
    ("1 ADRopt fata de standard, fara FEC", (PL, "adropt_nofec"), (PL, "adrttn_nofec")),
    ("2 ADRopt fata de standard, cu FEC", (E, "adropt"), (E, "adrttn")),
    ("3 marja η=2, cu FEC", (E, "adropt_eta2"), (E, "adropt")),
    ("4 marja η=0,5, cu FEC", (EF, "adropt_eta0.5"), (E, "adropt")),
    ("5 pragul t=0,05 dupa marja, cu FEC", (E, "adropt_nbeta"), (E, "adropt_eta2")),
    ("6 pragul singur, cu FEC", (BZ, "adropt_nbfloor_t0.05"), (BZ, "adropt")),
    ("7 setul complet fata de ADRopt, cu FEC", (E, "adropt_all"), (E, "adropt")),
    ("8 puterea fara garda, cu FEC", (BZ, "adropt_pow"), (BZ, "adropt")),
    ("9 garda r=0,3 dupa putere, cu FEC", (BZ, "adropt_powguard_r0.3"), (BZ, "adropt_pow")),
    ("10 puterea cu η=2, cu FEC", (BZ, "adropt_eta2pow"), (BZ, "adropt_eta2")),
    ("11 pragul la PERmax 0,01, fara FEC", (PL, "adropt_nbeta_nofec"), (PL, "adropt_eta2_nofec")),
    ("12 pragul la PERmax 0,25, fara FEC", (PL, "adropt_nbeta_nofec_pm0.25"), (PL, "adropt_eta2_nofec_pm0.25")),
    ("13 PERmax 0,25 fata de ADRopt, fara FEC", (PL, "adropt_nbeta_nofec_pm0.25"), (PL, "adropt_nofec")),
    ("S1 marja η=2, fara FEC", (PL, "adropt_eta2_nofec"), (PL, "adropt_nofec")),
    ("S2 marja + prag fata de ADRopt, fara FEC", (PL, "adropt_nbeta_nofec"), (PL, "adropt_nofec")),
    ("S3 setul complet fata de standard, cu FEC", (E, "adropt_all"), (E, "adrttn")),
    ("S4 puterea peste η+t, cu FEC", (E, "adropt_nbeta_pow"), (E, "adropt_nbeta")),
]


def load_ns3(dirs):
    arms = {}
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "summaries", "*_rep*.csv"))):
            m = re.match(r"(.+)_rep(\d+)\.csv$", os.path.basename(p))
            if not m:
                continue
            arms.setdefault(m.group(1), []).append(dict(hd.ns3_rep(p), _src=d))
    for a, rows in arms.items():
        if len({r["_src"] for r in rows}) > 1:
            sys.exit("bratul %s apare in mai multe foldere ns-3: %s" % (a, sorted({r['_src'] for r in rows})))
    return arms


def load_flora(folder):
    arms = {}
    for sca in sorted(glob.glob(os.path.join(folder, "*.sca"))):
        r = hd.flora_rep(sca)
        if r:
            arms.setdefault(r["label"], []).append(r)
    return arms


def se(a, b):
    """eroarea standard a diferentei mediilor, cu aceeasi formula ca build_history.sigma"""
    xa, xb = [r["der"] for r in a], [r["der"] for r in b]
    sp = ((st.stdev(xa) ** 2 + st.stdev(xb) ** 2) / 2.0) ** 0.5
    return sp * (2.0 / min(len(xa), len(xb))) ** 0.5


def cell(s):
    return "—" if s is None else "%s (%s σ)" % (B.ro(s["d"], 2, True), B.ro(s["s"], 1, True))


def zval(full, red, fa, fb, ra, rb):
    if full is None or red is None:
        return None
    den = math.hypot(se(fa, fb), se(ra, rb))
    return None if den == 0 else (red["d"] - full["d"]) / den


ap = argparse.ArgumentParser(description="celula densa redusa fata de cea completa (sau fata de alta rulare redusa)")
ap.add_argument("--ns3", nargs="+", default=[], help="folderele run_dense1k_* ale celulei reduse")
ap.add_argument("--flora", default=None, help="folderul cu .sca al celulei reduse (redus/n<N>_<mod>)")
ap.add_argument("--ref-ns3", nargs="+", default=[],
                help="referinta ns-3 in locul arhivei, de ex. rularea redusa cu cadenta veche la acelasi N")
ap.add_argument("--ref-flora", default=None, help="referinta FLoRa in locul arhivei (folder cu .sca)")
a = ap.parse_args()

RN = load_ns3(a.ns3) if a.ns3 else {}
RF = load_flora(a.flora) if a.flora else {}
# Referinta: implicit arhiva celulei complete (aceleasi campanii ca documentul); cu --ref-* o
# alta rulare, de ex. N=500 cadenta veche fata de N=500 cadenta noua (singura diferenta = cadenta).
USE_REF = bool(a.ref_ns3 or a.ref_flora)
if USE_REF:
    REFN = load_ns3(a.ref_ns3) if a.ref_ns3 else {}
    REFF = load_flora(a.ref_flora) if a.ref_flora else {}
    ref_ns3 = lambda camp, arm: REFN.get(arm)
    ref_flo = lambda arm: REFF.get(arm)
    LA, LB = "ref", "test"
else:
    ref_ns3, ref_flo = B.ns3, B.flo
    LA, LB = "complet", "redus"


def ndev_of(*sets):
    return sorted({r["nDev"] for s in sets for rows in s.values() for r in rows})


if USE_REF:
    print("Referinta: %s dispozitive (%s); test: %s dispozitive (%s)\n" % (
        ndev_of(REFN, REFF), " ".join(a.ref_ns3 + [a.ref_flora or ""]).strip(),
        ndev_of(RN, RF), " ".join(a.ns3 + [a.flora or ""]).strip()))
else:
    print("Celula redusa: %s dispozitive; ns-3 %d brate, FLoRa %d brate\n" % (ndev_of(RN, RF), len(RN), len(RF)))

print("| Afirmatie | ns-3 %s | ns-3 %s | z | FLoRa %s | FLoRa %s | z | verdict %s | verdict %s |"
      % (LA, LB, LA, LB, LA, LB))
print("|---|---|---|---|---|---|---|---|---|")
same = changed = 0
notes = []
for lbl, (ca, xa), (cb, xb) in CLAIMS:
    fna, fnb = ref_ns3(ca, xa), ref_ns3(cb, xb)
    ffa, ffb = ref_flo(xa), ref_flo(xb)
    rna, rnb = RN.get(xa), RN.get(xb)
    rfa, rfb = RF.get(xa), RF.get(xb)
    s_fn = B.step(fna, fnb, "ns3") if fna and fnb else None
    s_ff = B.step(ffa, ffb, "flo") if ffa and ffb else None
    s_rn = B.step(rna, rnb, "ns3") if rna and rnb else None
    s_rf = B.step(rfa, rfb, "flo") if rfa and rfb else None
    zn = zval(s_fn, s_rn, fna, fnb, rna, rnb)
    zf = zval(s_ff, s_rf, ffa, ffb, rfa, rfb)
    v_full = B.verdict(s_fn, s_ff)
    # comparam verdictele numai cand celula redusa are aceleasi simulatoare ca cea completa
    complete = (s_rn is None) == (s_fn is None) and (s_rf is None) == (s_ff is None) and (s_rn or s_rf)
    if not (s_rn or s_rf):
        v_red = "nerulat"
    elif not complete:
        v_red = "incomplet (%s)" % B.verdict(s_rn, s_rf)
    else:
        v_red = B.verdict(s_rn, s_rf)
        if v_full == v_red:
            same += 1
        else:
            changed += 1
            notes.append("%s: %s -> %s" % (lbl, v_full, v_red))
    zs = lambda z: "—" if z is None else ("%s%s" % (B.ro(z, 1, True), " ⚠" if abs(z) >= 3 else ""))
    print("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        lbl, cell(s_fn), cell(s_rn), zs(zn), cell(s_ff), cell(s_rf), zs(zf), v_full, v_red))

print("\nAfirmatii cu date complete in ambele: %d; acelasi verdict: %d; verdict schimbat: %d"
      % (same + changed, same, changed))
for n in notes:
    print("  - " + n)
print("z = (Δ %s − Δ %s) / eroarea combinata; ⚠ = |z| >= 3, efectul %s difera de cel %s."
      % (LB, LA, LB, LA))

# livrarea pe brate, ca sa se vada cat s-a mutat regimul (coliziuni, downlink, cadenta)
print("\n| Brat | ns-3 %s %% | ns-3 %s %% | FLoRa %s %% | FLoRa %s %% |" % (LA, LB, LA, LB))
print("|---|---|---|---|---|")
ref = {}
for _, (ca, xa), (cb, xb) in CLAIMS:
    ref.setdefault(xa, ca)
    ref.setdefault(xb, cb)
for arm, camp in ref.items():
    f = lambda rows: "—" if not rows else "%s ± %s" % (B.ro(B.m(rows, "der"), 2), B.ro(B.sd(rows, "der"), 2))
    print("| %s | %s | %s | %s | %s |" % (arm, f(ref_ns3(camp, arm)), f(RN.get(arm)), f(ref_flo(arm)), f(RF.get(arm))))
