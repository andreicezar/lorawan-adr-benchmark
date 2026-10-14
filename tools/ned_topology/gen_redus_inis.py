# -*- coding: utf-8 -*-
"""Celula densa REDUSA pentru FLoRa: copii ale ini-urilor adropt_dense1k*, identice in rest.

    python3 gen_redus_inis.py --n 250 --mod vechi   # cadenta de pana la 2026-09-28 (calibrare)
    python3 gen_redus_inis.py --n 250 --mod nou     # cadenta noua (valorile implicite din cod)

Scrie omnet/flora/simulations/examples/redus_n<N>_<mod>_<ini>.ini. Fata de original difera
numai:
  - numarul de dispozitive: primele N din topologia inghetata (gen_spread_topology.py le face
    esantion aleator; ns-3 ia aceleasi N randuri din dense1k_topology.csv);
  - decalajul pornirilor: 300 s impartite la N (originalul imparte la 1000; ns-3 se adapteaza
    singur, adropt.cc: firstPkt + pktInterval * i / N);
  - iesirile: simulations/redus/n<N>_<mod>/, cu ACELEASI nume de fisier ca originalul, deci
    aceleasi etichete de brat (lora_analysis.flora.label_of); results/ ramane neatins, iar
    analiza celulei (python3 -m lora_analysis celula --sim flora) nu le amesteca cu celula completa;
  - --mod vechi: adrOptDecisionPeriod = 1 si adrTtnCadence = false, adica exact codul care a
    produs arhiva (verificat bit cu bit 2026-09-28/29);
  - --mod ue (2026-10-03): cadenta noua plus limita UE de 1%: ciclul de functionare al
    dispozitivelor pornit (1%, implicit oprit in FLoRa; ns-3 il aplica mereu) si ADRopt cu
    limita in cautare (adrOptDutyCycleBudget = 3 s = 1% x 300 s); din 2026-10-05 si regula de
    putere a articolului (adrOptTxPowerPaperRule, ca ns-3 --adrTxPowerPaperRule), care conteaza
    numai la bratele cu control de putere.
Suprascrierile stau imediat dupa [General]: in OMNeT++ prima linie potrivita castiga, deci ele
acopera si valorile din fisierele incluse (adropt_dense1k_nofec_sweep_base.ini.inc).
Nu se editeaza de mana fisierele generate — se reruleaza generatorul.
"""
import argparse
import os
import re
import sys

EX = "/home/andrei/dev/omnet/flora/simulations/examples"

# Bratele din care vin afirmatiile despre celula densa (ADROPT_HISTORY 5.1-5.2).
INIS = [
    "adropt_dense1k.ini",                    # ADRopt + ADR standard, cu FEC
    "adropt_dense1k_eta2.ini",
    "adropt_dense1k_eta0.5.ini",
    "adropt_dense1k_pow.ini",
    "adropt_dense1k_eta2pow.ini",
    "adropt_dense1k_powguard.ini",           # r = 0,3 / 0,5 / 0,7
    "adropt_dense1k_nbfloor.ini",            # t = 0,05 / 0,10 / 0,20
    "adropt_dense1k_nbeta.ini",
    "adropt_dense1k_nbeta_pow.ini",
    "adropt_dense1k_all.ini",
    "adropt_dense1k_nofec.ini",              # eta+t fara FEC + ADR standard fara FEC
    "adropt_dense1k_nofec_stock.ini",
    "adropt_dense1k_nofec_eta2.ini",
    "adropt_dense1k_nofec_eta2_pm0.25.ini",
    "adropt_dense1k_nofec_nbeta_pm0.25.ini",
]

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--n", type=int, required=True, help="numarul de dispozitive (1..1000)")
ap.add_argument("--mod", choices=["vechi", "nou", "ue"], required=True,
                help="vechi = cadenta de pana la 2026-09-28 (pentru calibrare), nou = cadenta actuala, "
                     "ue = cadenta actuala + limita UE de 1%% (dispozitive si ADRopt)")
ap.add_argument("--inis", default=None,
                help="lista de ini-uri din examples/, separate prin virgula (implicit cele 15 de mai sus)")
ap.add_argument("--dry-run", action="store_true", help="arata ce s-ar scrie")
a = ap.parse_args()
if a.inis:
    INIS = [x.strip() for x in a.inis.split(",") if x.strip()]
    for x in INIS:
        if not os.path.exists(os.path.join(EX, x)):
            sys.exit("lipseste examples/%s" % x)
if not 1 <= a.n <= 1000:
    sys.exit("N trebuie sa fie intre 1 si 1000 (topologia inghetata are 1000 de pozitii)")

tag = "n%d_%s" % (a.n, a.mod)
over = [
    "# --- generat de ~/dev/scripturi/ned_topology/gen_redus_inis.py --n %d --mod %s (nu edita de mana) ---" % (a.n, a.mod),
    "# celula densa redusa: primele %d dispozitive din topologia inghetata; restul identic cu originalul" % a.n,
    "**.numberOfNodes = %d" % a.n,
    "**.loRaNodes[*].app[0].timeToFirstPacket = 10s + 300s * ancestorIndex(1) / %d" % a.n,
]
if a.mod == "vechi":
    over += ["**.networkServer.app[0].adrOptDecisionPeriod = 1",
             "**.networkServer.app[0].adrTtnCadence = false"]
if a.mod == "ue":
    over += ["**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true",
             "**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1.0",
             "**.networkServer.app[0].adrOptDutyCycleBudget = 3s",
             "**.networkServer.app[0].adrOptTxPowerPaperRule = true"]
over.append("# --- sfarsitul suprascrierilor ---")

written = []
for name in INIS:
    src = os.path.join(EX, name)
    text = open(src, encoding="utf-8").read()
    lines = text.split("\n")
    secs = [i for i, l in enumerate(lines) if re.match(r"^\s*\[", l)]
    if len(secs) != 1 or lines[secs[0]].strip() != "[General]":
        sys.exit("%s: astept exact o sectiune [General], gasit %s" % (name, [lines[i] for i in secs]))
    # iesirile: ../results/<nume> -> ../redus/<tag>/<nume>, exact o data fiecare
    for key in ("output-scalar-file", "output-vector-file"):
        idx = [i for i, l in enumerate(lines) if re.match(r"^\s*%s\s*=\s*\.\./results/" % key, l)]
        if len(idx) != 1:
            sys.exit("%s: %s cu ../results/ apare de %d ori, astept 1" % (name, key, len(idx)))
        lines[idx[0]] = lines[idx[0]].replace("../results/", "../redus/%s/" % tag, 1)
    out_lines = lines[:secs[0] + 1] + over + lines[secs[0] + 1:]
    dst = os.path.join(EX, "redus_%s_%s" % (tag, name))
    written.append(dst)
    if not a.dry_run:
        open(dst, "w", encoding="utf-8").write("\n".join(out_lines))

print("%s %d ini-uri, iesiri in simulations/redus/%s/" % ("ar scrie" if a.dry_run else "scrise", len(written), tag))
for w in written:
    print("  " + os.path.basename(w))
# lista ini-urilor generate ACUM: runner-ul ruleaza numai aceste fisiere, nu tot ce a ramas
# in examples/ de la generari anterioare cu acelasi tag
if not a.dry_run:
    with open(os.path.join(EX, "redus_%s.lista" % tag), "w", encoding="utf-8") as f:
        f.write("\n".join(os.path.basename(w) for w in written) + "\n")
