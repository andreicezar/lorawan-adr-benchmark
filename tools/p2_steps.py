# -*- coding: utf-8 -*-
"""P2/P3 (cadenta noua, 2026-10-01): lantul de corectii al ADRopt, pas cu pas, in ambele
simulatoare, cu si fara FEC — standard -> ADRopt -> + marja eta 8 -> + pragul t 0,05.

    cd ~/dev && python3 tools/p2_steps.py \
        --ns3 ns3/ns-3-dev/results_redus/run_dense1k_n1000_nou_plflora_final_* \
        --flora omnet/flora/simulations/redus/n1000_nou

P3, topologia de verificare (etichetele <brat>_fec<b> se recunosc singure):

    cd ~/dev && python3 tools/p2_steps.py \
        --ns3 ns3/ns-3-dev/results_redus/run_holdout_nou_plflora_* \
        --flora omnet/flora/simulations/redus/holdout_nou

P5 (2026-10-02), limita ciclului de 1% in cautarea ADRopt, pe topologia de verificare, fata de
bratele P3 (aceleasi setari):

    cd ~/dev && python3 tools/p2_steps.py --set p5 \
        --ns3 ns3/ns-3-dev/results_redus/run_holdout_nou_plflora_* \
              ns3/ns-3-dev/results_redus/run_holdout_dc_plflora_* \
        --flora omnet/flora/simulations/redus/holdout_nou

2026-10-05: --set verificare_putere (controlul de putere pe topologia de verificare, fata de P3/P5)
si --set permax (pragul la PERmax 0,25 fata de 0,01, fara FEC, celula densa); comenzile complete
sunt in tools/ruleaza_putere_permax.sh.

σ ca in build_history: diferenta mediilor / (s_pooled · √(2/n)); semnificativ = |σ| ≥ 3.
Verdict: se reproduce = semnificativ in ambele, acelasi semn (regula din ADROPT_HISTORY).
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

STEPS = [  # (eticheta, brat A, brat B) — sufixul _nofec se adauga fara FEC
    ("ADRopt față de standard", "adropt", "adrttn"),
    ("+ marja η = 8", "adropt_eta8", "adropt"),
    ("+ pragul t = 0,05 (după marjă)", "adropt_eta8_t0.05", "adropt_eta8"),
    ("corecțiile față de ADRopt", "adropt_eta8_t0.05", "adropt"),
    ("corectat față de standard", "adropt_eta8_t0.05", "adrttn"),
]
ARMS = ["adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05"]
# topologia de verificare: numele bratelor din run_holdout.sh / gen_holdout_nou_inis.py
HO = {"adrttn": "adrttn", "adropt": "stock", "adropt_eta8": "eta8", "adropt_eta8_t0.05": "eta8_t0.05"}
HOLDOUT = False
# P5: bratele cu limita ciclului de 1% (_dc) fata de bratele P3, numai topologia de verificare
STEPS_P5 = [
    ("limita 1% pe ADRopt", "stock_dc", "stock"),
    ("limita 1% pe ADRopt + η 8", "eta8_dc", "eta8"),
    ("limita 1% pe setul complet (η 8 + t 0,05)", "eta8_t0.05_dc", "eta8_t0.05"),
    ("+ η 8, cu limita", "eta8_dc", "stock_dc"),
    ("ADRopt cu limita față de standard", "stock_dc", "adrttn"),
    ("set complet cu limita față de standard", "eta8_t0.05_dc", "adrttn"),
]
ARMS_P5 = ["adrttn", "stock", "stock_dc", "eta8", "eta8_dc", "eta8_t0.05", "eta8_t0.05_dc"]
P5 = False
# P6 (2026-10-05): bratele cu control de putere (regula de putere a articolului), numai cu FEC,
# fata de bratele P2 fara putere din aceleasi conditii (celula densa, 1000 de dispozitive)
STEPS_PUTERE = [
    ("+ putere (față de ADRopt)", "adropt_pow", "adropt"),
    ("+ putere cu gardă (față de ADRopt)", "adropt_powguard_r0.3", "adropt"),
    ("garda (față de putere fără gardă)", "adropt_powguard_r0.3", "adropt_pow"),
    ("+ putere cu gardă, după marjă + prag", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05"),
    ("marjă + prag + putere cu gardă față de standard", "adropt_eta8_t0.05_powguard", "adrttn"),
]
ARMS_PUTERE = ["adrttn", "adropt", "adropt_pow", "adropt_powguard_r0.3", "adropt_eta8_t0.05",
               "adropt_eta8_t0.05_powguard"]
PUTERE = False
# 2026-10-05: controlul de putere pe topologia de verificare (regula articolului), peste eta 8 +
# t 0,05 cu limita (P5), cu si fara FEC; standardul vine din P3. Nume ca la P5: <brat>_fec<b>
STEPS_VP = [
    ("+ putere, după marjă + prag", "eta8_t0.05_pow_dc", "eta8_t0.05_dc"),
    ("garda (față de putere fără gardă)", "eta8_t0.05_powguard_dc", "eta8_t0.05_pow_dc"),
    ("+ putere cu gardă, după marjă + prag", "eta8_t0.05_powguard_dc", "eta8_t0.05_dc"),
    ("marjă + prag + putere cu gardă față de standard", "eta8_t0.05_powguard_dc", "adrttn"),
]
ARMS_VP = ["adrttn", "eta8_t0.05_dc", "eta8_t0.05_pow_dc", "eta8_t0.05_powguard_dc"]
# 2026-10-05: pragul t = 0,05 dupa tinta de eroare, fara FEC, cu eta = 8 (celula densa; la 0,01 din P2)
STEPS_PERMAX = [
    ("pragul t = 0,05 la PERmax 0,01", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec"),
    ("pragul t = 0,05 la PERmax 0,25", "adropt_eta8_t0.05_nofec_pm0.25", "adropt_eta8_nofec_pm0.25"),
]
ARMS_PERMAX = ["adropt_eta8_nofec", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec_pm0.25",
               "adropt_eta8_t0.05_nofec_pm0.25"]
PERMAX = False


def nf(a, fec):
    if P5:
        return a + ("_fectrue" if fec else "_fecfalse")
    if PERMAX:
        return a  # numele contin deja _nofec
    if HOLDOUT:
        return HO[a] + ("_fectrue" if fec else "_fecfalse")
    return a if fec else a + "_nofec"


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
    if not a or not b or len(a) < 2 or len(b) < 2:
        return None
    xa, xb = [r["der"] for r in a], [r["der"] for r in b]
    d = st.mean(xa) - st.mean(xb)
    sp = ((st.stdev(xa) ** 2 + st.stdev(xb) ** 2) / 2.0) ** 0.5
    se = sp * (2.0 / min(len(xa), len(xb))) ** 0.5
    s = d / se if se else (0.0 if d == 0 else float("inf"))
    ta = [r["tx"] for r in a if r.get("tx")]
    tb = [r["tx"] for r in b if r.get("tx")]
    tx = 100.0 * (st.mean(ta) - st.mean(tb)) / st.mean(tb) if ta and tb else None
    # energia pe dispozitiv: ns-3 recalculata cu curentii FLoRa (e_fl), FLoRa direct (e_ed)
    ea = [r.get("e_fl") or r.get("e_ed") for r in a]
    eb = [r.get("e_fl") or r.get("e_ed") for r in b]
    ea, eb = [x for x in ea if x], [x for x in eb if x]
    e = 100.0 * (st.mean(ea) - st.mean(eb)) / st.mean(eb) if ea and eb else None
    return d, s, tx, e


def fmt(r):
    if r is None:
        return "—"
    d, s, tx, e = r
    return "%+.2f pp (%+.1f σ%s; cadre %s; energie %s)" % (
        d, s, "" if abs(s) >= 3 else ", ns", "—" if tx is None else "%+.0f%%" % tx,
        "—" if e is None else "%+.0f%%" % e)


def verdict(a, b):
    if a is None or b is None:
        return "incomplet"
    sa, sb = abs(a[1]) >= 3, abs(b[1]) >= 3
    if sa and sb:
        return "**se reproduce**" if (a[0] > 0) == (b[0] > 0) else "**semne opuse**"
    if not sa and not sb:
        return "nesemnificativ în ambele"
    return "semnificativ doar în " + ("ns-3" if sa else "FLoRa")


ap = argparse.ArgumentParser(description="lantul de corectii, ambele simulatoare")
ap.add_argument("--ns3", nargs="+", default=[], help="folderele run_dense1k_* ale rularii")
ap.add_argument("--flora", default=None, help="folderul cu .sca (redus/n<N>_nou)")
ap.add_argument("--set", choices=["p2p3", "p5", "putere", "verificare_putere", "permax"], default="p2p3",
                help="p2p3 (implicit), p5 (limita ciclului de 1%% fata de bratele P3), putere "
                     "(P6: bratele cu control de putere fata de P2, cu FEC), verificare_putere "
                     "(controlul de putere pe topologia de verificare) sau permax (pragul la PERmax 0,25)")
a = ap.parse_args()
if a.set == "p5":
    P5, ARMS, STEPS = True, ARMS_P5, STEPS_P5
if a.set == "putere":
    PUTERE, ARMS, STEPS = True, ARMS_PUTERE, STEPS_PUTERE
if a.set == "verificare_putere":
    P5, ARMS, STEPS = True, ARMS_VP, STEPS_VP
if a.set == "permax":
    PERMAX, ARMS, STEPS = True, ARMS_PERMAX, STEPS_PERMAX
N3 = load_ns3(a.ns3) if a.ns3 else {}
FL = load_flora(a.flora) if a.flora else {}
HOLDOUT = any(k.endswith(("_fectrue", "_fecfalse")) for s in (N3, FL) for k in s)
ndev = sorted({r["nDev"] for s in (N3, FL) for rows in s.values() for r in rows})
print("Topologie: %s; dispozitive: %s" % ("verificare (holdout)" if HOLDOUT else "celula densă", ndev))
if PUTERE:
    print("Energia ns-3 a brațelor cu putere folosește puterea finală (aproximare; jurnalul edcfg/ "
          "al rulării permite calculul exact).")
for fec in ((True,) if PUTERE else (False,) if PERMAX else (True, False)):
    print("\n%s — livrare %% pe brațe (medie ± abatere, %s)" % ("CU FEC" if fec else "FĂRĂ FEC",
                                                             "3 repetiții"))
    print("| Braț | ns-3 | FLoRa |")
    print("|---|---|---|")
    for arm in ARMS:
        f = lambda rows: "—" if not rows else "%.2f ± %.2f" % (
            st.mean(r["der"] for r in rows), st.stdev(r["der"] for r in rows) if len(rows) > 1 else 0)
        print("| %s | %s | %s |" % (nf(arm, fec), f(N3.get(nf(arm, fec))), f(FL.get(nf(arm, fec)))))
    print("\n| Pas | ns-3 | FLoRa | Verdict |")
    print("|---|---|---|---|")
    for lbl, x, y in STEPS:
        s3 = step(N3.get(nf(x, fec)), N3.get(nf(y, fec)))
        sf = step(FL.get(nf(x, fec)), FL.get(nf(y, fec)))
        print("| %s | %s | %s | %s |" % (lbl, fmt(s3), fmt(sf), verdict(s3, sf)))
