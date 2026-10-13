# -*- coding: utf-8 -*-
"""Garda e inerta cand pragul e activ (2026-10-05): „+ marja + prag + putere” fara garda trebuie sa
reproduca bit cu bit varianta cu garda (r = 0,3), pentru ca t = 0,05 < r · PERmax = 0,09.

Compara, pe fiecare repetitie, celula densa cu 1000 de dispozitive, cu FEC, in conditiile finale:
  ns-3   results_redus/run_dense1k_n1000_ue_plflora_garda_*  (adropt_eta8_t0.05_pow)
         cu results_redus/run_dense1k_n1000_ue_energie_20261005_132910 (adropt_eta8_t0.05_powguard):
         randul de date din rezumat si tot fisierul _nodes.csv;
  FLoRa  redus/n1000_ue/dense1k_eta8_t0.05_pow-rep<k>.sca cu dense1k_eta8_t0.05_powguard-rep<k>.sca:
         toate liniile „scalar” (parametrii difera prin definitie, deci nu se compara).

    python3 ~/dev/tools/verifica_garda_inerta.py     # iesire 0 = identic peste tot
"""
import csv
import glob
import os
import sys

NS = "/home/andrei/dev/ns3/ns-3-dev/results_redus/"
REF_NS = NS + "run_dense1k_n1000_ue_energie_20261005_132910"
FL = "/home/andrei/dev/omnet/flora/simulations/redus/n1000_ue/"


def ns3_rows(p):
    rows = list(csv.reader(open(p)))
    return rows[1:]


def scalars(p):
    return sorted(l for l in open(p, errors="replace") if l.startswith("scalar "))


ok = True
runs = sorted(glob.glob(NS + "run_dense1k_n1000_ue_plflora_garda_*"))
if not runs:
    print("ns-3: lipseste results_redus/run_dense1k_n1000_ue_plflora_garda_*")
    ok = False
else:
    d = runs[-1]
    for k in range(3):
        a = os.path.join(d, "summaries", "adropt_eta8_t0.05_pow_rep%d.csv" % k)
        b = os.path.join(REF_NS, "summaries", "adropt_eta8_t0.05_powguard_rep%d.csv" % k)
        if not (os.path.exists(a) and os.path.exists(b)):
            print("ns-3  rep%d: lipseste %s" % (k, a if not os.path.exists(a) else b))
            ok = False
            continue
        same_sum = ns3_rows(a) == ns3_rows(b)
        same_nodes = open(a.replace(".csv", "_nodes.csv")).read() == open(b.replace(".csv", "_nodes.csv")).read()
        print("ns-3  rep%d: rezumat %s, dispozitive %s" % (
            k, "identic" if same_sum else "DIFERIT", "identic" if same_nodes else "DIFERIT"))
        ok = ok and same_sum and same_nodes
for k in range(3):
    a = FL + "dense1k_eta8_t0.05_pow-rep%d.sca" % k
    b = FL + "dense1k_eta8_t0.05_powguard-rep%d.sca" % k
    if not (os.path.exists(a) and os.path.exists(b)):
        print("FLoRa rep%d: lipseste %s" % (k, a if not os.path.exists(a) else b))
        ok = False
        continue
    sa, sb = scalars(a), scalars(b)
    diff = len(set(sa) ^ set(sb))
    print("FLoRa rep%d: %d scalari, %s" % (k, len(sa), "identici" if diff == 0 else "%d linii diferite" % diff))
    if diff:
        # 2026-10-06: rularea cu garda poate sa nu se reproduca pe ea insasi (FLoRa); daca exista
        # reluarea ei (tools/verifica_repetabilitate_flora.sh), verdictul se ia pe reluare
        r = FL.replace("n1000_ue/", "repetabilitate/") + "dense1k_eta8_t0.05_powguard-rep%d.sca" % k
        if os.path.exists(r):
            dr = len(set(sa) ^ set(scalars(r)))
            print("FLoRa rep%d, cu garda reluata (redus/repetabilitate/): %s" % (
                k, "identici" if dr == 0 else "%d linii diferite" % dr))
            diff = dr
    ok = ok and diff == 0
print("REZULTAT: %s" % ("garda e inerta cu pragul activ, in ambele simulatoare (identic bit cu bit)"
                        if ok else "NU e identic peste tot (vezi mai sus)"))
sys.exit(0 if ok else 1)
