# -*- coding: utf-8 -*-
"""Verifica pe rulari reale ca repetitiile NbTrans chiar se transmit.

Compara, pe fiecare .sca, transmisiile fizice (suma LoRaTransmissionCreated:count pe dispozitive)
cu pachetele aplicatiei (suma sentPackets) si cu NbTrans final. Inainte de reparatia din
2026-09-28 (LoRaMac.cc, nbTransRetx sub ciclul de functionare), rularile cu ciclul de
functionare activ aveau transmisii = pachete desi NbTrans final era 2-3.

Folosire (din simulations/):
  python3 -m flora_analysis.check_nbtrans_tx flora_2809/verificare [alt_folder ...]
"""
import glob
import os
import re
import sys
from collections import Counter, defaultdict


def run(sca):
    tx = pk = 0.0
    nb = Counter()
    for line in open(sca):
        if not line.startswith("scalar ") or "loRaNodes[" not in line:
            continue
        p = line.split()
        name, v = p[2], p[-1]
        if name == "LoRaTransmissionCreated:count":
            tx += float(v)
        elif name == "sentPackets":
            pk += float(v)
        elif name == "finalNbTrans":
            nb[int(float(v))] += 1
    n = sum(nb.values())
    mean_nb = sum(k * c for k, c in nb.items()) / n if n else float("nan")
    return tx, pk, mean_nb


def main():
    dirs = sys.argv[1:] or ["flora_2809/verificare"]
    arms = defaultdict(list)
    for d in dirs:
        for sca in sorted(glob.glob(os.path.join(d, "*.sca"))):
            m = re.match(r"(.+)-rep(\d+)\.sca$", os.path.basename(sca))
            if m:
                arms[(d, m.group(1))].append(run(sca))
    print("%-38s %-34s %4s %12s %12s %10s %9s" % ("folder", "brat", "rep", "transmisii", "pachete", "tx/pachet", "NbTrans"))
    bad = 0
    for (d, arm), rows in sorted(arms.items()):
        tx = sum(r[0] for r in rows) / len(rows)
        pk = sum(r[1] for r in rows) / len(rows)
        nb = sum(r[2] for r in rows) / len(rows)
        ratio = tx / pk if pk else float("nan")
        flag = ""
        if nb > 1.2 and ratio < 1.05:
            flag = "  <-- NbTrans > 1 dar fara repetitii"
            bad += 1
        print("%-38s %-34s %4d %12.0f %12.0f %10.3f %9.2f%s" % (d, arm, len(rows), tx, pk, ratio, nb, flag))
    print("brate suspecte: %d" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
