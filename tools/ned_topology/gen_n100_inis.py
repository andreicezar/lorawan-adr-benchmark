# -*- coding: utf-8 -*-
"""Campania finala cu 100 de dispozitive in FLoRa (2026-10-12): aceleasi scenarii ca in campania finala,
numai N = 100 (in loc de 1000; 500 la marja P1 si la verificare).

    python3 gen_n100_inis.py            # scrie ini-urile si examples/n100.lista

  - celula: gen_redus_inis.py --n 100 --mod ue pe reuniunea ini-urilor P1 + P2 + putere + garda +
    PERmax + pornirea flotei -> examples/redus_n100_ue_<ini>.ini, iesiri redus/n100_ue/;
  - verificarea: copii ale holdout_nou_*.ini cu 100 de noduri (decalajul pornirilor 300 s / 100) ->
    examples/holdout_n100_<brat>.ini, iesiri redus/holdout_n100/. ns-3 ia aceleasi primele 100 de
    pozitii din holdout_topology.csv (--nDevices=100).
Ini-urile existente nu se modifica. Rularile: omnet/flora_fec128/ruleaza.sh (PARTI=n100), care adauga
sufixul _fec128 la folderele de iesire (biblioteca cu fereastra FEC corectata).
Nu se editeaza de mana fisierele generate — se reruleaza generatorul.
"""
import os
import re
import subprocess
import sys

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
N = 100
INIS = ["adropt_dense1k.ini", "adropt_dense1k_eta2.ini", "adropt_dense1k_eta8.ini",
        "adropt_dense1k_eta16.ini", "adropt_dense1k_eta32.ini", "adropt_dense1k_eta8_t0.05.ini",
        "adropt_dense1k_nofec_adrttn.ini", "adropt_dense1k_nofec_stock.ini", "adropt_dense1k_nofec_eta2.ini",
        "adropt_dense1k_nofec_eta8.ini", "adropt_dense1k_nofec_eta16.ini", "adropt_dense1k_nofec_eta32.ini",
        "adropt_dense1k_nofec_eta8_t0.05.ini",
        "adropt_dense1k_pow.ini", "adropt_dense1k_powguard_r0.3.ini", "adropt_dense1k_eta8_t0.05_powguard.ini",
        "adropt_dense1k_eta8_t0.05_pow.ini",
        "adropt_dense1k_nofec_eta8_pm0.25.ini", "adropt_dense1k_nofec_eta8_t0.05_pm0.25.ini",
        "adropt_dense1k_rw_adrttn.ini", "adropt_dense1k_rw_stock.ini", "adropt_dense1k_rw_eta8_t0.05.ini"]
HOLDOUT = ["holdout_nou_adrttn.ini", "holdout_nou_stock.ini", "holdout_nou_eta8.ini", "holdout_nou_eta8_t0.05.ini",
           "holdout_nou_stock_dc.ini", "holdout_nou_eta8_dc.ini", "holdout_nou_eta8_t0.05_dc.ini",
           "holdout_nou_eta8_t0.05_pow_dc.ini", "holdout_nou_eta8_t0.05_powguard_dc.ini"]
R_NOD = re.compile(r"^(\*\*\.numberOfNodes\s*=\s*)500\s*$", re.M)
R_T0 = re.compile(r"^(\*\*\.loRaNodes\[\*\]\.app\[0\]\.timeToFirstPacket = .*)/ 500\s*$", re.M)


def main():
    lipsa = [i for i in INIS + HOLDOUT if not os.path.exists(os.path.join(EX, i))]
    if lipsa:
        sys.exit("lipsesc ini-urile de baza (rulati intai gen_eta_inis.py / gen_holdout_nou_inis.py): %s" % lipsa)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_redus_inis.py"),
                    "--n", str(N), "--mod", "ue", "--inis", ",".join(INIS)], check=True)
    out = ["redus_n%d_ue_%s" % (N, i) for i in INIS]
    for i in HOLDOUT:
        txt = open(os.path.join(EX, i)).read()
        if len(R_NOD.findall(txt)) != 1 or len(R_T0.findall(txt)) != 1:
            sys.exit("%s: format neasteptat (numberOfNodes / timeToFirstPacket)" % i)
        txt = R_NOD.sub(r"\g<1>%d" % N, txt)
        txt = R_T0.sub(r"\g<1>/ %d" % N, txt)
        txt = txt.replace("../redus/holdout_nou/", "../redus/holdout_n%d/" % N)
        nume = i.replace("holdout_nou_", "holdout_n%d_" % N)
        with open(os.path.join(EX, nume), "w") as f:
            f.write("# generat de ned_topology/gen_n100_inis.py din %s (%d noduri); nu se editeaza.\n" % (i, N) + txt)
        out.append(nume)
    with open(os.path.join(EX, "n%d.lista" % N), "w") as f:
        f.write("\n".join(out) + "\n")
    print("scrise %d ini-uri (%d celula, %d verificare), lista: examples/n%d.lista" % (len(out), len(INIS), len(HOLDOUT), N))


if __name__ == "__main__":
    main()
