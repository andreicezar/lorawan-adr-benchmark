# -*- coding: utf-8 -*-
"""Topologia de verificare, ns-3 cu codare: bratele ADRopt fara control de putere din rularea cu plasa fidela
(documente/VERIFICARE_CONFIGURARE.md 2.1, ADROPT_HISTORY S18).

In campania finala, runnerele ns-3 au dat FALLBACK_KEEP_TP=1 (plasa fidela: puterea curenta, ca in FLoRa si in
lucrare) numai bratelor fara codare; cele cu codare au pastrat plasa veche, care urca puterea la 14 dBm si o
lasa acolo. Pe verificare raman astfel 12 % dintre ED-urile ns-3 la 14 dBm (FLoRa 0 %).
run_holdout_plasacod_20261012_222550 are aceleasi sase brate cu codare (stock, stock_dc, eta8, eta8_dc,
eta8_t0.05, eta8_t0.05_dc) cu plasa fidela, 3 repetitii; restul configuratiei e acelasi: ADRopt + limita iese
identic (64,47 %). aplica() ia aceste brate de acolo, intregi; standardul, bratele cu putere si FLoRa nu se
schimba. Celula densa (P1, P2) nu are o rulare cu plasa fidela pentru bratele cu codare: P2 nu e atinsa
(<= 0,1 % ED la 14 dBm), P1 numai la eta 16 (0,9 %) si eta 32 (9,3 %); se declara.

    import date_ue as U, date_plasa; date_plasa.aplica(); U.stat("HO", "ns3", "eta8_t0.05_dc_fectrue")
"""
import date_ue as U

INLOCUIRI = {"HO": (U.NS + "run_holdout_plasacod_20261012_222550",)}
BRATE = ("stock_fectrue", "stock_dc_fectrue", "eta8_fectrue", "eta8_dc_fectrue",
         "eta8_t0.05_fectrue", "eta8_t0.05_dc_fectrue")


def aplica():
    U.NS3_INLOCUIRI.update(INLOCUIRI)
    gasite = sorted(U._inlocuiri(INLOCUIRI["HO"]))
    if gasite != sorted(BRATE) or any(len(U._inlocuiri(INLOCUIRI["HO"])[a]) != 3 for a in BRATE):
        raise SystemExit("date_plasa: rularea cu plasa fidela nu are bratele asteptate: %s" % gasite)


def restaureaza():
    U.NS3_INLOCUIRI.clear()
