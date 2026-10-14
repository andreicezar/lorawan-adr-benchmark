# -*- coding: utf-8 -*-
"""Scenariul de 4 km (figura cu inversiunea de ordine, gen_fig3.py) pentru FLoRa, in conditiile
campaniei finale (P6, 2026-10-05).

    python3 gen_ned4km_ue_ini.py      # scrie examples/redus_ned4km_ue.ini

Copie a examples/adropt_ned_chan_both.ini (Rayleigh + umbrire 3,57 dB), cu baza comuna
adropt_ned_channel_base.ini.inc copiata in text. Fata de original difera numai:
  - dist: numai 4000 m; ngw: numai 1 (ce arata figura); nED ramane 1 / 10 / 50 / 100 / 200;
  - limita UE de 1%: ciclul de functionare al dispozitivelor pornit (implicit oprit in FLoRa;
    ns-3 il aplica mereu) si ADRopt cu limita in cautare (adrOptDutyCycleBudget = 3 s);
  - iesirile: simulations/redus/ned4km_ue/, cu aceleasi nume de fisier; results/ ramane neatins.
Cadenta este cea implicita din cod (o decizie ADRopt la 20 de cadre, cadenta TTN la standard);
propagarea era deja cea FLoRa (2,08 cu 103,139 dB la 100 m). 5 x 2 metode x 3 repetitii = 30.
Nu se editeaza de mana fisierul generat — se reruleaza generatorul.
"""
import os
import re
import sys

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
SRC = os.path.join(EX, "adropt_ned_chan_both.ini")
BASE = os.path.join(EX, "adropt_ned_channel_base.ini.inc")
DST = os.path.join(EX, "redus_ned4km_ue.ini")


def sub_once(pattern, repl, s, what, want=1):
    new, n = re.subn(pattern, repl, s)
    if n != want:
        sys.exit("%s: astept %d potriviri pentru %s, gasit %d" % (os.path.basename(SRC), want, what, n))
    return new


text = open(SRC, encoding="utf-8").read()
base = open(BASE, encoding="utf-8").read()
if re.search(r"(?m)^\s*(include|\[)", base):
    sys.exit("%s: baza are include sau sectiuni; copierea in text nu mai e echivalenta" % BASE)
text = sub_once(r"(?m)^include adropt_ned_channel_base\.ini\.inc[ \t]*$", lambda m: base, text, "include")
text = sub_once(r"\$\{dist=1000,2500,4000\}", "${dist=4000}", text, "dist")
text = sub_once(r"\$\{ngw=1,2,4,8\}", "${ngw=1}", text, "ngw")
for key in ("output-scalar-file", "output-vector-file"):
    text = sub_once(r"(?m)^(\s*%s\s*=\s*)\.\./results/" % key, r"\g<1>../redus/ned4km_ue/", text, key)
ue = ["**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true",
      "**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1.0",
      "**.networkServer.app[0].adrOptDutyCycleBudget = 3s"]
# imediat dupa [General]: in OMNeT++ prima linie potrivita castiga
text = sub_once(r"(?m)^\[General\][ \t]*$", lambda m: "[General]\n" + "\n".join(ue), text, "[General]")
head = ("# --- generat de ~/dev/scripturi/ned_topology/gen_ned4km_ue_ini.py din adropt_ned_chan_both.ini si "
        "adropt_ned_channel_base.ini.inc (nu edita de mana) ---\n"
        "# 4 km, o poarta, nED 1..200, ADRopt si standard cu FEC, limita UE de 1%; iesiri in "
        "simulations/redus/ned4km_ue/\n")
open(DST, "w", encoding="utf-8").write(head + text)
print("scris %s: 5 nED x 2 metode x 3 repetitii = 30 de rulari" % os.path.basename(DST))
