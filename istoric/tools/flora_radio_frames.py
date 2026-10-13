#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Numără cadrele transmise efectiv pe radio, în FLoRa, per braț dense1k.

De ce există acest script separat, în loc de o modificare în `flora_analysis`:
`loaders/base_loader.py:158` caută `SCALAR_SENT_NAMES` filtrat pe modulul de
aplicaţie (`\\.loRaNodes\\[.*\\]\\.app\\[`). `LoRaTransmissionCreated:count` este
emis de `loRaNodes[N].LoRaNic.radio.transmitter`, deci nu poate potrivi acel
filtru niciodată — de aici a venit convingerea că „FLoRa numără cadrele la nivel
de aplicaţie". Contorul radio există; doar extragerea îl ocolea.

Mărimea `sent` din acel încărcător alimentează calculul DER peste tot în proiect.
A o redirecta către contorul radio ar schimba livrarea în fiecare figură, deci
extragerea se face aici, separat, şi nu atinge nimic din pipeline.

    LoRa_AppPacketSent:count       o dată per pachet de aplicaţie (fără retransmisii)
    LoRaTransmissionCreated:count  o dată per transmisie fizică (cu retransmisii)

Ieşire: un tabel cu aceleaşi nume de braţe ca `dense1k_summary.txt` din ns-3,
ca figurile să poată împerechea cele două simulatoare direct.
"""
from __future__ import annotations

import argparse
import collections
import glob
import os
import re
import statistics as st
import sys

# Arhiva canonică. Aceleaşi rulări există în patru locuri, în DOUĂ generaţii
# diferite: `full_rerun_archive_clean` şi `sca_backup` au acelaşi conţinut (o
# verificare md5 le dă identice), iar `results/saved_dense1k` şi
# `pre_rerun_backup/saved_dense1k` sunt o generaţie anterioară. O căutare
# recursivă peste `simulations/` amestecă cele două şi produce medii pe 12
# fişiere în loc de 3 — de aceea rădăcina este fixată explicit aici.
SIM = "/home/andrei/dev/omnet/flora/simulations/full_rerun_archive_clean"
OUT_DEFAULT = "/home/andrei/dev/ned_topology/dense1k_plots_flora/dense1k_frames.txt"
EXPECTED_REPS = 3

RX_TX = re.compile(r"^scalar (\S+) LoRaTransmissionCreated:count\s+([0-9.eE+-]+)")
RX_APP = re.compile(r"^scalar \S+ LoRa_AppPacketSent:count\s+([0-9.eE+-]+)")

# nume de rulare FLoRa  ->  nume de braţ folosit în tabelele ns-3
ARMS = {
    'dense1k-"adropt"': "adropt",
    'dense1k-"adrttn"': "adrttn",
    "dense1k_eta2": "adropt_eta2",
    "dense1k_nbeta": "adropt_nbeta",
    "dense1k_all": "adropt_all",
    "dense1k_pow": "adropt_pow",
    "dense1k_eta2pow": "adropt_eta2pow",
    "dense1k_nbfloor-t0.05": "adropt_nbfloor_t0.05",
    "dense1k_nbfloor-t0.10": "adropt_nbfloor_t0.10",
    "dense1k_nbfloor-t0.20": "adropt_nbfloor_t0.20",
    "dense1k_powguard-r0.3": "adropt_powguard_r0.3",
    "dense1k_powguard-r0.5": "adropt_powguard_r0.5",
    "dense1k_powguard-r0.7": "adropt_powguard_r0.7",
    'dense1k_nofec-"adropt"': "adropt_nofec",
    'dense1k_nofec-"adrttn"': "adrttn_nofec",
}


def scan(path):
    """(cadre radio ale nodurilor, cadre radio ale porţilor, pachete de aplicaţie)."""
    ed = gw = app = 0.0
    with open(path, errors="ignore") as fh:
        for line in fh:
            if not line.startswith("scalar "):
                continue
            m = RX_TX.match(line)
            if m:
                v = float(m.group(2))
                if "loRaGW" in m.group(1):
                    gw += v
                else:
                    ed += v
                continue
            m = RX_APP.match(line)
            if m:
                app += float(m.group(1))
    return ed, gw, app


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    files = collections.defaultdict(list)
    for f in glob.glob(SIM + "/**/*.sca", recursive=True):
        run = re.sub(r"-rep\d+\.sca$", "", os.path.basename(f))
        if run in ARMS:
            files[run].append(f)

    missing = [k for k in ARMS if k not in files]
    odd = {k: len(v) for k, v in files.items() if len(v) != EXPECTED_REPS}
    if odd:
        print("EROARE: numar neasteptat de repetitii (asteptat %d):" % EXPECTED_REPS,
              file=sys.stderr)
        for k, n in sorted(odd.items()):
            print("   %-28s %d" % (k, n), file=sys.stderr)
        return 1
    rows = []
    for run, arm in ARMS.items():
        if run not in files:
            continue
        ed, gw, app, n = [], [], [], 0
        for f in sorted(set(files[run])):
            e, g, p = scan(f)
            if e or p:
                ed.append(e)
                gw.append(g)
                app.append(p)
                n += 1
        if not ed:
            continue
        rows.append((arm, n, st.mean(ed), st.mean(gw), st.mean(app)))

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("# Cadre transmise pe radio in FLoRa, per brat dense1k.\n")
        fh.write("# ed_frames = LoRaTransmissionCreated:count pe dispozitive (include retransmisiile)\n")
        fh.write("# gw_frames = acelasi contor pe porti (downlink)\n")
        fh.write("# app_pkts  = LoRa_AppPacketSent:count (fara retransmisii)\n")
        fh.write("%-24s %4s %12s %10s %12s %8s\n"
                 % ("Arm", "Rep", "ed_frames", "gw_frames", "app_pkts", "ratio"))
        fh.write("-" * 78 + "\n")
        for arm, n, e, g, p in rows:
            fh.write("%-24s %4d %12.0f %10.0f %12.0f %8.3f\n"
                     % (arm, n, e, g, p, (e / p if p else float("nan"))))

    if not a.quiet:
        print("scris: %s  (%d brate)" % (a.out, len(rows)))
        for arm, n, e, g, p in rows:
            print("  %-24s n=%d  radio=%9.0f  app=%9.0f  raport=%.3f"
                  % (arm, n, e, p, (e / p if p else float("nan"))))
        if missing:
            print("\nbrate fara fisiere .sca gasite:", ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
