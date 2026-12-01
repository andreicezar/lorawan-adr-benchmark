# -*- coding: utf-8 -*-
"""Campania finala cu FLoRa cu fereastra FEC corectata (omnet/flora_fec128, ADROPT_HISTORY.md S15).

Seturile corectate:
  2026-10-12: baleiajele SNR „ue” (snr_prag_ue, snr_prag_adrttn_ue), 4 km (ned4km_ue), blocarea downlink-ului
              (dlstarv_ue): seturi complete in <set>_fec128;
  2026-10-18 ... 19 (ruleaza.sh PARTI=dense1000, 69 de rulari): celula de 1000 (n1000_ue, 24), cea de 500
              (n500_ue, 18) si topologia de verificare (holdout_nou, 27). Aici <set>_fec128 are NUMAI rularile cu
              FEC; cele fara FEC (si pornirea flotei) raman in setul vechi, neatinse de eroare;
  2026-10-19 (PARTI=snr_ref, 2 x 580): baleiajele SNR „ref” (snr_prag, snr_prag_adrttn: fara limita, fara ciclu
              in FLoRa), seturi complete.
aplica() face ca date_ue sa citeasca FLoRa asa: P1 / P2 / HO din setul vechi, cu fiecare fisier inlocuit de cel
cu acelasi nume din <set>_fec128 cand exista; orice baleiaj SNR, 4 km si downlink-ul din <set>_fec128 (daca
setul corectat exista). ns-3 nu se schimba.

    import date_ue as U, date_fec128; date_fec128.aplica(); U.stat("P2", "flora", "adropt")
    python3 date_fec128.py      # toate cifrele lui date_ue.py, cu seturile corectate
"""
import collections
import functools
import glob
import os
import textwrap

import date_ue as U

SUPRAPUSE = ("P1", "P2", "HO")   # seturi in care <set>_fec128 are numai rularile cu FEC
INLOCUITE = {}                   # scen -> (fisiere luate din <set>_fec128, fisiere in total)
_load_vechi = U._load.__wrapped__


def fisiere(folder, pats):
    """Fisierele .sca ale setului vechi care se potrivesc tiparelor, fiecare inlocuit de fisierul cu acelasi nume
    din <set>_fec128 daca exista; ordinea lui lora_analysis.flora.arms (pe tipar, apoi pe nume)."""
    nou = folder.rstrip("/") + "_fec128"
    out = []
    for pat in pats:
        for p in sorted(glob.glob(os.path.join(folder, pat))):
            q = os.path.join(nou, os.path.basename(p))
            out.append(q if os.path.exists(q) else p)
    return out


@functools.lru_cache(maxsize=None)
def _load(scen, sim):
    if sim == "ns3" or scen not in SUPRAPUSE:
        return _load_vechi(scen, sim)
    fl_dir = U.DIRS[scen][1]
    pats = U.DIRS[scen][2] if len(U.DIRS[scen]) > 2 else ["*.sca"]
    arms = collections.defaultdict(list)
    lista = fisiere(fl_dir, pats)
    INLOCUITE[scen] = (sum(p.startswith(fl_dir.rstrip("/") + "_fec128") for p in lista), len(lista))
    for p in lista:
        r = U.F.run(p)
        if r:
            arms[r["label"]].append(r)
    return dict(arms)


_SALV = {}


def _goleste():
    _load.cache_clear()
    for f in (U._load, U.snr_curve, U.snr_cost, U.ned4km, U.dlstarv):
        f.cache_clear()


def aplica():
    if _SALV:                      # aplicat deja
        return
    _SALV.update(load=U._load, snr=dict(U.SNR), ned=U.NED4KM, dl=U.DLSTARV)
    U._load = _load
    for k, (ns, fl) in list(U.SNR.items()):          # orice baleiaj SNR cu un set corectat complet
        nou = fl.rstrip("/") + "_fec128"
        if glob.glob(os.path.join(nou, "*.sca")):
            U.SNR[k] = (ns, nou)
    U.NED4KM = (U.NED4KM[0], U.NED4KM[1].rstrip("/") + "_fec128")
    U.DLSTARV = (U.DLSTARV[0], U.DLSTARV[1].rstrip("/") + "_fec128")
    _goleste()


def restaureaza():
    """Pune la loc seturile vechi (pentru history_s15.s17, care calculeaza ambele variante)."""
    if not _SALV:
        return
    U._load = _SALV["load"]
    U.SNR.clear()
    U.SNR.update(_SALV["snr"])
    U.NED4KM, U.DLSTARV = _SALV["ned"], _SALV["dl"]
    _SALV.clear()
    _goleste()


if __name__ == "__main__":
    aplica()
    sursa = open(U.__file__, encoding="utf-8").read()
    corp = sursa.split('if __name__ == "__main__":', 1)[1]
    exec(textwrap.dedent(corp), U.__dict__)
    print("\n== fisiere FLoRa luate din <set>_fec128: " + ", ".join(
        "%s %d din %d" % (s, a, b) for s, (a, b) in sorted(INLOCUITE.items())))
