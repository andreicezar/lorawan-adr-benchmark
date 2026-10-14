# -*- coding: utf-8 -*-
"""P3 (2026-10-01): ini-urile FLoRa pentru topologia de verificare (holdout) cu cadenta noua si
corectiile INGHETATE: eta = 8 (ales in P1 pe celula densa) si t = 0,05. Nu se baleiaza nimic.

    python3 gen_holdout_nou_inis.py              # P3
    python3 gen_holdout_nou_inis.py --set dc     # P5
    python3 gen_holdout_nou_inis.py --set putere # controlul de putere (2026-10-05)

P5 (2026-10-02, --set dc): aceleasi brate ADRopt cu limita ciclului de 1% in cautare
(adrOptDutyCycleBudget = 3s, 1% x 300 s): stock_dc, eta8_dc, eta8_t0.05_dc ->
examples/holdout_nou_<brat>.ini si lista examples/holdout_nou_dc.lista; iesirile in acelasi folder.

--set putere (2026-10-05): controlul de putere cu regula articolului (adrOptTxPowerPaperRule = true),
peste eta 8 + t 0,05 cu limita de 1%: eta8_t0.05_pow_dc (din adropt_holdout_pow.ini, fara garda) si
eta8_t0.05_powguard_dc (din adropt_holdout_all.ini, garda r = 0,3); eta 2 -> 8, t 0,05 ramane.
Lista: examples/holdout_nou_putere.lista; iesirile in acelasi folder.

Scrie examples/holdout_nou_<brat>.ini si lista examples/holdout_nou.lista:
  - adrttn, stock  copii ale adropt_holdout_adrttn.ini / adropt_holdout_stock.ini
  - eta8           din adropt_holdout_nbeta.ini: eta 2 -> 8, t 0,05 -> 1,0 (pragul oprit)
  - eta8_t0.05     din adropt_holdout_nbeta.ini: eta 2 -> 8
In rest copiile sunt identice cu sursa, cu o singura exceptie: iesirile merg in
simulations/redus/holdout_nou/ (nu in results/), cu numele arhivei
(holdout_<brat>-fec<b>-rep<r>), deci etichetele sunt <brat>_fec<b>, ca in ns-3.
Cadenta: implicitele NED (o decizie ADRopt la 20 de cadre, cadenta TTN pentru ADR standard).
Fiecare inlocuire trebuie sa se potriveasca de exact atatea ori cate sunt cerute. Nu se editeaza de mana.
"""
import argparse
import os
import re
import sys

ap = argparse.ArgumentParser(description="ini-urile FLoRa ale topologiei de verificare")
ap.add_argument("--set", choices=["p3", "dc", "putere"], default="p3",
                help="p3 (implicit), dc (P5) sau putere (controlul de putere, 2026-10-05)")
SET = ap.parse_args().set

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
OUTDIR = "../redus/holdout_nou"
ETA = r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptMarginEta\s*=\s*)%s\s*$"
FLOOR = r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptNbTransFloorPer\s*=\s*)%s\s*$"


def out(old, new):  # numele fisierelor de iesire (.sca si .vec): exact 2 potriviri
    return (r"\.\./results/holdout_%s-fec" % re.escape(old), "%s/holdout_%s-fec" % (OUTDIR, new), 2)


JOBS = [  # (brat, sursa, [(tipar, inlocuire, potriviri)])
    ("adrttn", "adropt_holdout_adrttn.ini", [out("adrttn", "adrttn")]),
    ("stock", "adropt_holdout_stock.ini", [out("stock", "stock")]),
    ("eta8", "adropt_holdout_nbeta.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (FLOOR % r"0\.05", r"\g<1>1.0", 1),
      (r"arm: nbeta", "arm: eta8 (P3)", 1), out("nbeta", "eta8")]),
    ("eta8_t0.05", "adropt_holdout_nbeta.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (r"arm: nbeta", "arm: eta8_t0.05 (P3)", 1),
      out("nbeta", "eta8_t0.05")]),
]
# P5: limita ciclului de 1% (1% x 300 s = 3 s), adaugata dupa adrOptTxPowerPerRatio
DC = (r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptTxPowerPerRatio = 1\.0\n)",
      r"\g<1>**.networkServer.app[0].adrOptDutyCycleBudget = 3s\n", 1)
JOBS_DC = [
    ("stock_dc", "adropt_holdout_stock.ini",
     [(r"arm: stock", "arm: stock_dc (P5)", 1), DC, out("stock", "stock_dc")]),
    ("eta8_dc", "adropt_holdout_nbeta.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (FLOOR % r"0\.05", r"\g<1>1.0", 1),
      (r"arm: nbeta", "arm: eta8_dc (P5)", 1), DC, out("nbeta", "eta8_dc")]),
    ("eta8_t0.05_dc", "adropt_holdout_nbeta.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (r"arm: nbeta", "arm: eta8_t0.05_dc (P5)", 1),
      DC, out("nbeta", "eta8_t0.05_dc")]),
]
# 2026-10-05: limita de 1% si regula de putere a articolului, adaugate dupa adrOptTxPowerPerRatio
# (1,0 fara garda, 0,3 cu garda)
PUTERE = (r"(?m)^(\*\*\.networkServer\.app\[0\]\.adrOptTxPowerPerRatio = [0-9.]+\n)",
          r"\g<1>**.networkServer.app[0].adrOptDutyCycleBudget = 3s\n"
          r"**.networkServer.app[0].adrOptTxPowerPaperRule = true\n", 1)
JOBS_PUTERE = [
    ("eta8_t0.05_pow_dc", "adropt_holdout_pow.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (r"arm: pow\b", "arm: eta8_t0.05_pow_dc (2026-10-05)", 1),
      PUTERE, out("pow", "eta8_t0.05_pow_dc")]),
    ("eta8_t0.05_powguard_dc", "adropt_holdout_all.ini",
     [(ETA % r"2\.0", r"\g<1>8", 1), (r"arm: all\b", "arm: eta8_t0.05_powguard_dc (2026-10-05)", 1),
      PUTERE, out("all", "eta8_t0.05_powguard_dc")]),
]
if SET == "dc":
    JOBS = JOBS_DC
if SET == "putere":
    JOBS = JOBS_PUTERE

made = []
for arm, src, subs in JOBS:
    text = open(os.path.join(EX, src), encoding="utf-8").read()
    for pat, repl, want in subs:
        text, n = re.subn(pat, repl, text)
        if n != want:
            sys.exit("%s -> %s: tiparul %r se potriveste de %d ori, astept %d" % (src, arm, pat, n, want))
    dst = "holdout_nou_%s.ini" % arm
    head = "# --- generat de ~/dev/scripturi/ned_topology/gen_holdout_nou_inis.py din %s (nu edita de mana) ---\n" % src
    open(os.path.join(EX, dst), "w", encoding="utf-8").write(head + text)
    made.append(dst)
    print("scris", dst)
lista = "holdout_nou.lista" if SET == "p3" else "holdout_nou_%s.lista" % SET
open(os.path.join(EX, lista), "w", encoding="utf-8").write("\n".join(made) + "\n")
