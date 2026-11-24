# -*- coding: utf-8 -*-
"""Repetitiile NbTrans chiar se transmit? Pe rulari FLoRa reale.

  python3 -m lora_analysis repetitii <folder cu .sca> [<folder> ...]     (iesire 1 = brate suspecte)

Compara, pe fiecare brat (media repetitiilor), transmisiile fizice (suma LoRaTransmissionCreated:count pe
dispozitive) cu pachetele aplicatiei (suma sentPackets) si cu NbTrans final (lora_analysis.flora.tx_counts).
Inainte de reparatia din 2026-09-28 (LoRaMac.cc, nbTransRetx sub ciclul de functionare), rularile cu ciclul
de functionare activ aveau transmisii = pachete desi NbTrans final era 2-3: un brat cu NbTrans > 1,2 si sub
1,05 transmisii pe pachet e semnalat. Folderele relative sunt fata de folderul curent (de obicei
omnet/flora/simulations).
"""
import argparse
import glob
import os
from collections import defaultdict

from . import flora


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis repetitii",
                                 description="repetitiile NbTrans: transmisii fizice / pachete, pe brat (FLoRa)")
    ap.add_argument("folders", nargs="*", default=[os.path.join(flora.REZ, "flora_2809/verificare")],
                    help="folderele cu .sca (implicit ~/dev/rezultate/flora/flora_2809/verificare)")
    dirs = ap.parse_args(argv).folders
    arms = defaultdict(list)
    for d in dirs:
        for sca in sorted(glob.glob(os.path.join(d, "*.sca"))):
            m = flora.REP.match(os.path.basename(sca))
            if m:
                arms[(d, m.group(1))].append(flora.tx_counts(sca))
    print("%-38s %-34s %4s %12s %12s %10s %12s %10s %9s" % ("folder", "brat", "rep", "transmisii", "pachete",
                                                            "tx/pachet", "la MAC", "tx/la MAC", "NbTrans"))
    bad = 0
    for (d, arm), rows in sorted(arms.items()):
        tx = sum(r[0] for r in rows) / len(rows)
        pk = sum(r[1] for r in rows) / len(rows)
        nb = sum(r[2] for r in rows) / len(rows)
        mac = sum(r[3] for r in rows) / len(rows)        # nan daca vreo rulare n-are statisticile cozii
        ratio = tx / pk if pk else float("nan")
        ratio_mac = tx / mac if mac == mac and mac else ratio
        flag = ""
        if nb > 1.2 and ratio_mac < 1.05:
            flag = "  <-- NbTrans > 1 dar fara repetitii"
            bad += 1
        print("%-38s %-34s %4d %12.0f %12.0f %10.3f %12.0f %10.3f %9.2f%s" % (
            d, arm, len(rows), tx, pk, ratio, mac, ratio_mac, nb, flag))
    print("brate suspecte: %d" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
