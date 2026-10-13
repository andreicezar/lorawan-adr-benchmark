# -*- coding: utf-8 -*-
"""Cum ajung dispozitivele la 14 dBm cand controlul de putere al ADRopt e oprit.

Folosire (din radacina ns-3):
  python3 lora_analysis/analyze_tp_ratchet.py results/run_holdout_edcfg_<data> \
      [--ref results/run_holdout_20260924_225801]

Citeste <run>/edcfg/*.csv (scrise cu ED_CONFIG_LOG=1) si *_nodes.csv. Pentru fiecare brat:
  - cate dispozitive termina la 14 dBm si ce parte din energia de emisie consuma;
  - pe ce cale au ajuns prima data la 14 dBm: comanda de la server (in bratele fara
    control de putere, doar plasa de siguranta a ADRopt urca puterea: SF12, NbTrans
    maxim, putere maxima) sau mecanismul ADR de siguranta din dispozitiv (dupa 64 + 32
    de emisii fara niciun downlink primit);
  - daca puterea a mai coborat vreodata (fara control de putere, ADRopt refoloseste
    puterea curenta, deci nu ar trebui).
Regresie: livrarea si cadrele trebuie sa fie identice cu campania de referinta; altfel
jurnalul a schimbat simularea si concluziile nu se transfera.
"""
import argparse
import csv
import glob
import os
import re
import statistics as st
from collections import Counter, defaultdict


def summaries(run_dir):
    out = {}
    for p in glob.glob(os.path.join(run_dir, "summaries", "*_rep*.csv")):
        m = re.match(r"(.+)_rep(\d+)\.csv$", os.path.basename(p))
        if m:
            with open(p) as f:
                rows = list(csv.DictReader(f))
            if rows:
                out[(m.group(1), int(m.group(2)))] = rows[0]
    return out


def regression(run_dir, ref_dir):
    new, ref = summaries(run_dir), summaries(ref_dir)
    same = diff = 0
    for k, r in sorted(new.items()):
        o = ref.get(k)
        if o is None:
            continue
        if all(o[c] == r[c] for c in ("der_extr", "mac_sent", "mac_received")):
            same += 1
        else:
            diff += 1
            print("   DIFERIT %s rep%d: der %s -> %s" % (k[0], k[1], o["der_extr"], r["der_extr"]))
    print("Regresie fata de %s: identice %d, diferite %d" % (os.path.basename(ref_dir), same, diff))
    return diff == 0


def analyse_arm(run_dir, arm):
    nodes = {}
    for p in sorted(glob.glob(os.path.join(run_dir, "summaries", arm + "_rep*_nodes.csv"))):
        rep = int(re.search(r"_rep(\d+)_nodes", p).group(1))
        with open(p) as f:
            for r in csv.DictReader(f):
                nodes[(rep, int(r["nodeId"]))] = r
    events = defaultdict(list)
    for p in sorted(glob.glob(os.path.join(run_dir, "edcfg", arm + "_rep*.csv"))):
        rep = int(re.search(r"_rep(\d+)\.csv$", p).group(1))
        with open(p) as f:
            for e in csv.DictReader(f):
                events[(rep, int(e["nodeId"]))].append(e)
    if not nodes:
        return None

    first_path = Counter()        # cum au ajuns prima data la 14 dBm
    cmd_kind = Counter()          # ce comenzi au urcat puterea
    t_first = []
    tp_down = Counter()           # scaderi de putere, pe sursa
    backoff_dr = 0
    cmds = []
    for key, evs in events.items():
        evs.sort(key=lambda e: float(e["time_s"]))
        cmd_at = {e["time_s"]: e for e in evs if e["what"] == "cmd"}
        cmds.append(len(cmd_at))
        reached = False
        for e in evs:
            if e["what"] == "tp":
                a, b = float(e["from"]), float(e["to"])
                if b < a:
                    tp_down[e["source"]] += 1
                if not reached and b >= 14 > a:
                    reached = True
                    first_path[e["source"]] += 1
                    t_first.append(float(e["time_s"]) / 3600.0)
                    if e["source"] == "cmd":
                        c = cmd_at.get(e["time_s"])
                        if c is None:
                            cmd_kind["comanda negasita"] += 1
                        elif int(float(c["from"])) == 0 and int(float(c["extra"])) == 3:
                            cmd_kind["plasa ADRopt (SF12, NbTrans 3)"] += 1
                        else:
                            cmd_kind["alta comanda (DR %d, NbTrans %d)"
                                     % (int(float(c["from"])), int(float(c["extra"])))] += 1
            elif e["what"] == "dr" and e["source"] == "device":
                backoff_dr += 1

    n = len(nodes)
    at14 = [k for k, r in nodes.items() if float(r["finalTP_dBm"]) >= 14]
    etx = {k: float(r["energyTxJ"]) for k, r in nodes.items()}
    tot = sum(etx.values())
    return {
        "n": n,
        "final14": len(at14),
        "energy14": sum(etx[k] for k in at14) / tot if tot else float("nan"),
        "first_path": first_path,
        "cmd_kind": cmd_kind,
        "t_first_med": st.median(t_first) if t_first else float("nan"),
        "tp_down": tp_down,
        "backoff_dr": backoff_dr,
        "cmds_med": st.median(cmds) if cmds else 0,
        "no_cmd": sum(1 for c in cmds if c == 0) + (n - len(events)),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", help="campania cu jurnal (results/run_holdout_edcfg_...)")
    ap.add_argument("--ref", default="results/run_holdout_20260924_225801",
                    help="campania de referinta pentru regresie")
    a = ap.parse_args()

    if os.path.isdir(a.ref):
        regression(a.run, a.ref)
    arms = sorted({re.sub(r"_rep\d+\.csv$", "", os.path.basename(p))
                   for p in glob.glob(os.path.join(a.run, "edcfg", "*.csv"))})
    for arm in arms:
        r = analyse_arm(a.run, arm)
        if r is None:
            continue
        n = r["n"]
        reached = sum(r["first_path"].values())
        print("\n=== %s  (%d dispozitive x repetitii) ===" % (arm, n))
        print("   termina la 14 dBm:        %5.1f%%   (%.0f%% din energia de emisie a bratului)"
              % (100.0 * r["final14"] / n, 100.0 * r["energy14"]))
        print("   au ajuns vreodata la 14:  %5.1f%%   mediana primei urcari: %.1f h"
              % (100.0 * reached / n, r["t_first_med"]))
        for src, lbl in (("cmd", "prin comanda de la server"),
                         ("device", "prin mecanismul din dispozitiv")):
            c = r["first_path"][src]
            print("      %-32s %5d  (%5.1f%% din cele care au ajuns)"
                  % (lbl, c, 100.0 * c / reached if reached else 0.0))
        for k, c in r["cmd_kind"].most_common():
            print("         comanda: %-34s %5d" % (k, c))
        print("   scaderi de putere:        comanda %d, dispozitiv %d"
              % (r["tp_down"]["cmd"], r["tp_down"]["device"]))
        print("   coborari de rata din dispozitiv (a doua treapta a mecanismului): %d"
              % r["backoff_dr"])
        print("   comenzi primite per dispozitiv (mediana): %s   fara nicio comanda: %d"
              % (r["cmds_med"], r["no_cmd"]))


if __name__ == "__main__":
    main()
