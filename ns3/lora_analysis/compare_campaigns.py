# -*- coding: utf-8 -*-
"""Aceleasi brate, doua campanii: ce se schimba in livrare, energie si putere.

Folosire (din radacina ns-3):
  python3 lora_analysis/compare_campaigns.py \
      --a results/run_dense1k_energie_20260924_205132 \
      --b results/run_dense1k_plasa_<data> [--la "plasa veche" --lb "plasa fidela"]

Pentru fiecare brat prezent in ambele campanii: livrarea (cu sigma), energia de emisie
pe dispozitiv si pe pachet livrat, partea dispozitivelor care termina la 14 dBm si daca
rularile sunt identice bit cu bit. Un brat identic arata ca optiunea comparata nu il
atinge (de exemplu ADR standard, sau bratele cu control de putere).
"""
import argparse
import csv
import glob
import os
import re

from analyze_energy import load, mean, metrics, pct, sigma


def share_at_max_tp(run_dir, arm):
    tot = at14 = 0
    for p in glob.glob(os.path.join(run_dir, "summaries", arm + "_rep*_nodes.csv")):
        if not re.search(r"_rep\d+_nodes\.csv$", p):
            continue
        with open(p) as f:
            for r in csv.DictReader(f):
                tot += 1
                at14 += float(r["finalTP_dBm"]) >= 14
    return 100.0 * at14 / tot if tot else float("nan")


def identical(ra, rb):
    ka = {r["_rep"]: r for r in ra}
    kb = {r["_rep"]: r for r in rb}
    common = set(ka) & set(kb)
    return bool(common) and all(
        ka[k][c] == kb[k][c] for k in common for c in ("der_extr", "mac_sent", "mac_received"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--la", default="A")
    ap.add_argument("--lb", default="B")
    a = ap.parse_args()

    A, B = load(a.a), load(a.b)
    arms = sorted(set(A) & set(B))
    print("A = %s  (%s)\nB = %s  (%s)\n" % (a.la, a.a, a.lb, a.b))
    print("%-28s %8s %8s %16s %8s %8s %8s %9s %11s  %s"
          % ("brat", "livr A", "livr B", "dif pp (s)", "Etx A", "Etx B", "dif %",
             "Etx/pkt", "la 14 dBm", "identic"))
    for arm in arms:
        ma, mb = metrics(A[arm]), metrics(B[arm])
        print("%-28s %8.3f %8.3f %+8.3f (%+5.1f) %8.3f %8.3f %+7.1f%% %+8.1f%% %4.1f->%4.1f%%  %s"
              % (arm, mean(ma["der"]), mean(mb["der"]),
                 mean(mb["der"]) - mean(ma["der"]), sigma(mb["der"], ma["der"]),
                 mean(ma["etx"]), mean(mb["etx"]), pct(mean(mb["etx"]), mean(ma["etx"])),
                 pct(mean(mb["etx_pkt"]), mean(ma["etx_pkt"])),
                 share_at_max_tp(a.a, arm), share_at_max_tp(a.b, arm),
                 "da" if identical(A[arm], B[arm]) else "nu"))
    only = sorted(set(A) ^ set(B))
    if only:
        print("\nnumai intr-una din campanii: %s" % ", ".join(only))


if __name__ == "__main__":
    main()
