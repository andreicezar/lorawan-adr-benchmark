# -*- coding: utf-8 -*-
"""Ini-urile FLoRa noi pentru planul cu cadenta noua (2026-10-01), celula densa completa.

    python3 gen_eta_inis.py

P1 — baleiajul eta (cu o decizie la 20 de cadre marja se integreaza de ~20 de ori mai rar, deci
eta = 2 aproape nu mai actioneaza). Existau: cu FEC eta 0,5 / 1 / 2 / 4 / 8 / 16, fara FEC eta 2.
  - adropt_dense1k_eta32.ini              (din adropt_dense1k_eta16.ini)
  - adropt_dense1k_nofec_eta{8,16,32}.ini (din adropt_dense1k_nofec_eta2.ini)
P2 — bratele finale cu eta = 8 (ales din P1: singurul pozitiv si semnificativ in ambele
simulatoare, cu si fara FEC):
  - adropt_dense1k_eta8_t0.05.ini         (din adropt_dense1k_nbeta.ini: eta 2 -> 8, t = 0,05)
  - adropt_dense1k_nofec_eta8_t0.05.ini   (din adropt_dense1k_nofec_eta8.ini: t 1,0 -> 0,05)
  - adropt_dense1k_nofec_adrttn.ini       (din adropt_dense1k_nofec.ini: numai ADR standard)
P6 (2026-10-05) — figurile ramase pe campaniile initiale, in conditiile finale:
  - adropt_dense1k_powguard_r0.3.ini      (din adropt_dense1k_powguard.ini: numai r = 0,3)
  - adropt_dense1k_eta8_t0.05_powguard.ini (din adropt_dense1k_all.ini: eta 2 -> 8)
  - adropt_dense1k_eta8_t0.05_pow.ini     (din adropt_dense1k_all.ini: eta 2 -> 8, r 0,3 -> 1)
  - adropt_dense1k_rw_eta8_t0.05.ini      (din adropt_dense1k_rw_nbeta.ini: eta 2 -> 8)
2026-10-05 — pragul la PERmax 0,25 fara FEC, cu eta = 8 (Fig. 10 dreapta, Tabelul III):
  - adropt_dense1k_nofec_eta8_pm0.25.ini       (din adropt_dense1k_nofec_eta2_pm0.25.ini: eta 2 -> 8)
  - adropt_dense1k_nofec_eta8_t0.05_pm0.25.ini (din adropt_dense1k_nofec_nbeta_pm0.25.ini: eta 2 -> 8)
Fiecare copie difera de sursa numai prin valorile si numele de iesire de mai jos; fiecare
inlocuire trebuie sa se potriveasca de exact atatea ori cate sunt cerute. Nu se editeaza de mana.
"""
import os
import re
import sys

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
ETA = r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptMarginEta\s*=\s*)%s\s*$"
FLOOR = r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptNbTransFloorPer\s*=\s*)%s\s*$"
RATIO = r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptTxPowerPerRatio\s*=\s*)%s\s*$"


def out(old, new):  # numele fisierelor de iesire (.sca si .vec): exact 2 potriviri
    return (r"\.\./results/%s-rep" % re.escape(old), "../results/%s-rep" % new, 2)


JOBS = [  # (sursa, destinatie, [(tipar, inlocuire, potriviri)])
    ("adropt_dense1k_eta16.ini", "adropt_dense1k_eta32.ini",
     [(ETA % "16", r"\g<1>32", 1), out("dense1k_eta16", "dense1k_eta32")]),
    ("adropt_dense1k_nofec_eta2.ini", "adropt_dense1k_nofec_eta8.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), out("dense1k_nofec_eta2", "dense1k_nofec_eta8")]),
    ("adropt_dense1k_nofec_eta2.ini", "adropt_dense1k_nofec_eta16.ini",
     [(ETA % r"2\.0", r"\g<1>16", 1), out("dense1k_nofec_eta2", "dense1k_nofec_eta16")]),
    ("adropt_dense1k_nofec_eta2.ini", "adropt_dense1k_nofec_eta32.ini",
     [(ETA % r"2\.0", r"\g<1>32", 1), out("dense1k_nofec_eta2", "dense1k_nofec_eta32")]),
    ("adropt_dense1k_nbeta.ini", "adropt_dense1k_eta8_t0.05.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (FLOOR % r"0\.05", r"\g<1>0.05", 1),
      out("dense1k_nbeta", "dense1k_eta8_t0.05")]),
    ("adropt_dense1k_nofec_eta8.ini", "adropt_dense1k_nofec_eta8_t0.05.ini",
     [(ETA % "8", r"\g<1>8", 1), (FLOOR % r"1\.0", r"\g<1>0.05", 1),
      out("dense1k_nofec_eta8", "dense1k_nofec_eta8_t0.05")]),
    ("adropt_dense1k_nofec.ini", "adropt_dense1k_nofec_adrttn.ini",
     [(r'\$\{adrMethod="adropt","adrttn"\}', '${adrMethod="adrttn"}', 1)]),
    # P6 (2026-10-05), figurile ramase pe campaniile initiale. Puterea: numai garda r = 0,3, si
    # ADRopt + marja + prag + putere cu garda (din adropt_dense1k_all.ini: eta 2 -> 8)
    ("adropt_dense1k_powguard.ini", "adropt_dense1k_powguard_r0.3.ini",
     [(r"\$\{ratio=0\.3, 0\.5, 0\.7\}", "0.3", 1), (r"powguard-r\$\{ratio\}", "powguard-r0.3", 2)]),
    ("adropt_dense1k_all.ini", "adropt_dense1k_eta8_t0.05_powguard.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), out("dense1k_all", "dense1k_eta8_t0.05_powguard")]),
    # acelasi fara garda (r 0,3 -> 1): cu pragul activ garda e inerta, deci identic bit cu bit
    ("adropt_dense1k_all.ini", "adropt_dense1k_eta8_t0.05_pow.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (RATIO % r"0\.3", r"\g<1>1.0", 1),
      out("dense1k_all", "dense1k_eta8_t0.05_pow")]),
    # pornirea flotei: ADRopt + marja + prag cu eta 8 (din adropt_dense1k_rw_nbeta.ini: eta 2 -> 8)
    ("adropt_dense1k_rw_nbeta.ini", "adropt_dense1k_rw_eta8_t0.05.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (FLOOR % r"0\.05", r"\g<1>0.05", 1),
      (r"\.\./results/dense1k_rw_nbeta-gw", "../results/dense1k_rw_eta8_t0.05-gw", 2)]),
    # 2026-10-05: pragul la PERmax 0,25 fara FEC, cu eta 8; perechea la 0,01 e nofec_eta8 / nofec_eta8_t0.05
    ("adropt_dense1k_nofec_eta2_pm0.25.ini", "adropt_dense1k_nofec_eta8_pm0.25.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (FLOOR % r"1\.0", r"\g<1>1.0", 1),
      out("dense1k_nofec_eta2_pm0.25", "dense1k_nofec_eta8_pm0.25")]),
    ("adropt_dense1k_nofec_nbeta_pm0.25.ini", "adropt_dense1k_nofec_eta8_t0.05_pm0.25.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (FLOOR % r"0\.05", r"\g<1>0.05", 1),
      out("dense1k_nofec_nbeta_pm0.25", "dense1k_nofec_eta8_t0.05_pm0.25")]),
]

for src, dst, subs in JOBS:
    text = open(os.path.join(EX, src), encoding="utf-8").read()
    for pat, repl, want in subs:
        text, n = re.subn(pat, repl, text)
        if n != want:
            sys.exit("%s -> %s: tiparul %r se potriveste de %d ori, astept %d" % (src, dst, pat, n, want))
    head = "# --- generat de ~/dev/scripturi/ned_topology/gen_eta_inis.py din %s (nu edita de mana) ---\n" % src
    # sursa poate fi ea insasi generata: nu adunam antete
    text = re.sub(r"\A(# --- generat de [^\n]*\n)+", "", text)
    open(os.path.join(EX, dst), "w", encoding="utf-8").write(head + text)
    print("scris", dst)
