# -*- coding: utf-8 -*-
"""Baleiajul SNR RESTRANS pentru FLoRa: copie a examples/adropt_snr_sweep.ini, numai in zona
pragului DER < 0,01 (rezultatul principal al replicarii), cu cadenta curenta a codului.

    python3 gen_snr_prag_ini.py                    # scrie examples/redus_snr_prag.ini (ADRopt)
    python3 gen_snr_prag_ini.py --metoda adrttn    # scrie examples/redus_snr_prag_adrttn.ini (P4)
    python3 gen_snr_prag_ini.py [--metoda adrttn] --ue   # ..._ue.ini: limita UE de 1% (2026-10-03)
    python3 gen_snr_prag_ini.py [--metoda adrttn] --ue --fara-fec   # redus_snr_fara_fec*.ini (2026-10-05)

--fara-fec: fara codare, -30..+10 dB in pasi de 0,5 (ca baleiajul initial), o singura poarta;
pentru randurile fara codare din Tabelul I (standardul atinge sau nu pragul 0,01; eroarea medie la
SNR >= 0 dB); iesirile in simulations/redus/snr_fara_fec[_adrttn][_ue]/.

--ue: ciclul de functionare al dispozitivului pornit (1%; implicit oprit in FLoRa, ns-3 il aplica
mereu) si, pentru ADRopt, limita in cautare (adrOptDutyCycleBudget = 3 s = 1% x 300 s); iesirile
in simulations/redus/snr_prag[_adrttn]_ue/.

Fata de original difera numai:
  - snrDb: -26 ... -12 dB in pasi de 0,5 (pragurile masurate sunt intre -24 si -18 dB);
  - adrMethod: o singura metoda — "adropt" (implicit; figura 2 din articol foloseste doar ADRopt
    + FEC) sau "adrttn" (P4, 2026-10-02: ADR standard cu FEC, pentru Tabelul I cu cadenta noua);
    enableADRopt urmeaza adrMethod in original, deci nu se schimba;
  - fec: numai true;
  - iesirile: simulations/redus/snr_prag/ (ADRopt) sau simulations/redus/snr_prag_adrttn/, cu
    aceleasi nume de fisier; results/ ramane neatins.
Restul (1 dispozitiv, 5 000 de cadre, 5 repetitii, Rayleigh, 1/2/4/8 porti) e neschimbat.
Nu se editeaza de mana fisierul generat — se reruleaza generatorul.
"""
import argparse
import os
import re
import sys

ap = argparse.ArgumentParser(description="baleiajul SNR restrans pentru FLoRa")
ap.add_argument("--metoda", choices=["adropt", "adrttn"], default="adropt",
                help="adropt (implicit, figura 2) sau adrttn (P4: ADR standard cu FEC)")
ap.add_argument("--ue", action="store_true", help="limita UE de 1%% (dispozitiv si, la ADRopt, cautarea)")
ap.add_argument("--fara-fec", action="store_true",
                help="2026-10-05: fara codare, -30..+10 dB, o poarta (Tabelul I, randurile fara codare)")
A = ap.parse_args()
M = A.metoda
SUF = ("" if M == "adropt" else "_" + M) + ("_ue" if A.ue else "")
NAME = {"adropt": "ADRopt", "adrttn": "ADR standard"}[M]
BAZA = "snr_fara_fec" if A.fara_fec else "snr_prag"

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
SRC, DST = os.path.join(EX, "adropt_snr_sweep.ini"), os.path.join(EX, "redus_%s%s.ini" % (BAZA, SUF))
if A.fara_fec:
    snrs = [x / 2.0 for x in range(-60, 21)]       # -30.0 ... +10.0, pas 0,5 (ca baleiajul initial)
else:
    snrs = [x / 2.0 for x in range(-52, -23)]      # -26.0 ... -12.0, pas 0,5
fmt = lambda v: ("%g" % v)                          # aceeasi scriere ca originalul: -26, -25.5, ...

text = open(SRC, encoding="utf-8").read()


def sub_once(pattern, repl, s, what):
    new, n = re.subn(pattern, repl, s)
    if n != 1:
        sys.exit("%s: astept exact o potrivire pentru %s, gasit %d" % (SRC, what, n))
    return new


text = sub_once(r"\$\{snrDb=[^}]*\}", "${snrDb=%s}" % ",".join(fmt(v) for v in snrs), text, "snrDb")
text = sub_once(r'\$\{adrMethod="adropt","adrttn"\}', '${adrMethod="%s"}' % M, text, "adrMethod")
text = sub_once(r"\$\{fec=true,false\}", "${fec=%s}" % ("false" if A.fara_fec else "true"), text, "fec")
if A.fara_fec:
    text = sub_once(r"\$\{ngw=1,2,4,8\}", "${ngw=1}", text, "ngw")
for key in ("output-scalar-file", "output-vector-file"):
    text = sub_once(r"(?m)^(\s*%s\s*=\s*)\.\./results/" % key, r"\g<1>../redus/%s%s/" % (BAZA, SUF), text, key)
if A.ue:
    ue = ["**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true",
          "**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1.0"]
    if M == "adropt":
        ue.append("**.networkServer.app[0].adrOptDutyCycleBudget = 3s")
    # imediat dupa [General]: in OMNeT++ prima linie potrivita castiga
    text = sub_once(r"(?m)^\[General\][ \t]*$", "[General]\n" + "\n".join(ue), text, "[General]")
if A.fara_fec:
    descr = "baleiaj SNR fara codare: -30..+10 dB, o poarta, numai %s" % NAME
else:
    descr = "baleiaj SNR restrans: -26..-12 dB, numai %s cu FEC" % NAME
head = ("# --- generat de ~/dev/scripturi/ned_topology/gen_snr_prag_ini.py din adropt_snr_sweep.ini (nu edita de mana) ---\n"
        "# %s; iesiri in simulations/redus/%s%s/\n" % (descr, BAZA, SUF))
open(DST, "w", encoding="utf-8").write(head + text)
ngw = 1 if A.fara_fec else 4
print("scris %s: %d valori SNR x %d porti x %s x %s x 5 repetitii = %d rulari"
      % (os.path.basename(DST), len(snrs), ngw, NAME, "fara FEC" if A.fara_fec else "FEC",
         len(snrs) * ngw * 5))
