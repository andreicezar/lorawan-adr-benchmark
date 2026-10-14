# -*- coding: utf-8 -*-
"""Blocarea downlink-ului (Fig. 12 din articol) pentru FLoRa, in conditiile campaniei finale
(2026-10-05).

    python3 gen_dlstarv_ue_ini.py      # scrie examples/redus_dlstarv_ue.ini

Copie a examples/adropt_downlink_starvation.ini (d = 500 m, o poarta, fara estompare,
nED 1 / 50 / 200 x SF initial 7..12, ADRopt cu FEC). Fata de original difera numai:
  - limita UE de 1%: ciclul de functionare al dispozitivelor pornit (implicit oprit in FLoRa;
    ns-3 il aplica mereu) si ADRopt cu limita in cautare (adrOptDutyCycleBudget = 3 s);
  - iesirile: simulations/redus/dlstarv_ue/, cu aceleasi nume de fisier; results/ ramane neatins.
Cadenta e cea implicita din cod (o decizie ADRopt la 20 de cadre). 18 rulari.
Nu se editeaza de mana fisierul generat — se reruleaza generatorul.
"""
import os
import re
import sys

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
SRC = os.path.join(EX, "adropt_downlink_starvation.ini")
DST = os.path.join(EX, "redus_dlstarv_ue.ini")


def sub_once(pattern, repl, s, what):
    new, n = re.subn(pattern, repl, s)
    if n != 1:
        sys.exit("%s: astept exact o potrivire pentru %s, gasit %d" % (os.path.basename(SRC), what, n))
    return new


text = open(SRC, encoding="utf-8").read()
for key in ("output-scalar-file", "output-vector-file"):
    text = sub_once(r"(?m)^(\s*%s\s*=\s*)\.\./results/" % key, r"\g<1>../redus/dlstarv_ue/", text, key)
ue = ["**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true",
      "**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1.0",
      "**.networkServer.app[0].adrOptDutyCycleBudget = 3s"]
# imediat dupa [General]: in OMNeT++ prima linie potrivita castiga
text = sub_once(r"(?m)^\[General\][ \t]*$", lambda m: "[General]\n" + "\n".join(ue), text, "[General]")
head = ("# --- generat de ~/dev/scripturi/ned_topology/gen_dlstarv_ue_ini.py din adropt_downlink_starvation.ini "
        "(nu edita de mana) ---\n# limita UE de 1%; iesiri in simulations/redus/dlstarv_ue/\n")
open(DST, "w", encoding="utf-8").write(head + text)
print("scris %s: nED 1 / 50 / 200 x SF initial 7..12 = 18 rulari" % os.path.basename(DST))
