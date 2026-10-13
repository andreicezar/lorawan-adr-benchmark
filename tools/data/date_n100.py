# -*- coding: utf-8 -*-
"""Campania finala cu 100 de dispozitive (2026-10-12): aceleasi scenarii ca date_ue.py (P1, P2,
RW, HO), cu N = 100 in ambele simulatoare si FLoRa cu fereastra FEC corectata
(omnet/flora_fec128/n100.py, tools/ruleaza_n100.sh). aplica() inlocuieste folderele din
date_ue.DIRS; stat, step si verdict raman cele din date_ue.

    import date_ue as U, date_n100; date_n100.aplica(); U.stat("P2", "flora", "adropt")
"""
import glob

import date_ue as U


def _ultimul(pat):
    """cel mai nou folder care are rezultate (run_dense1k_sweep.sh si run_holdout.sh creeaza folderul
    si la DRY_RUN=1, deci un folder gol poate fi mai nou decat rularea reala)."""
    v = [d for d in sorted(glob.glob(U.NS + pat)) if glob.glob(d + "/summaries/*_rep[0-9].csv")]
    return v[-1] if v else None


def dirs():
    fl = U.FL + "n100_ue_fec128"
    ns = lambda pats: [d for d in map(_ultimul, pats) if d]
    return {
        "P1": (ns(["run_dense1k_n100_ue_plflora_eta_2*", "run_dense1k_n100_ue_plflora_eta_plasa_*"]), fl),
        "P2": (ns(["run_dense1k_n100_ue_plflora_final_2*", "run_dense1k_n100_ue_plflora_final_plasa_*",
                   "run_dense1k_n100_ue_plflora_putere_2*", "run_dense1k_n100_ue_plflora_permax_plasa_*"]),
               fl, ["dense1k-*.sca", "dense1k_[!r]*.sca"]),
        "RW": (ns(["run_dense1k_rw_n100_ue_*"]), fl, ["dense1k_rw_*.sca"]),
        "HO": (ns(["run_holdout_n100_nou_plflora_2*", "run_holdout_n100_nou_plflora_plasa_*",
                   "run_holdout_n100_dc_plflora_2*", "run_holdout_n100_dc_plflora_plasa_*",
                   "run_holdout_n100_putere_plflora_2*", "run_holdout_n100_putere_plflora_plasa_*"]),
               U.FL + "holdout_n100_fec128"),
    }


def aplica():
    U.DIRS.update(dirs())
    U.ENERGIE.clear()          # reluarile cu energia exacta sunt ale celulei de 1000
    U._load.cache_clear()
