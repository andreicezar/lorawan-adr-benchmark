# Pozitiile ED si GW din fisierele FLoRa (liniile config ale primului fisier al fiecarui set) fata de
# topologiile ns-3 (scripturi/ned_topology/*.csv): aceleasi puncte, cu ce abatere maxima.
import csv
import glob
import math
import re
import sys

R = "/home/andrei/dev/rezultate/flora/redus/"
T = "/home/andrei/dev/scripturi/ned_topology/"


def flora_pozitii(p):
    ed, gw, gwexpr = {}, {}, []
    with open(p, errors="replace") as f:
        for line in f:
            if not line.startswith("config "):
                continue
            q = line.rstrip("\n").split(" ", 2)
            m = re.match(r"\*\*\.loRaNodes\[(\d+)\]\.\*\*\.initial([XYZ])$", q[1])
            if m and int(m.group(1)) not in ed or (m and m.group(2) not in ed[int(m.group(1))]):
                ed.setdefault(int(m.group(1)), {})[m.group(2)] = float(q[2].rstrip("m"))
                continue
            m = re.match(r"\*\*\.loRaGW\[(\d+)\]\.\*\*\.initial([XYZ])$", q[1])
            if m:
                gw.setdefault(int(m.group(1)), {}).setdefault(m.group(2), q[2])
            elif q[1].startswith("**.loRaGW[*].**.initial"):
                gwexpr.append((q[1], q[2]))
    return ed, gw, gwexpr


def ns3_topo(path, ngw):
    eds, gws = [], []
    for r in csv.DictReader(open(path)):
        if r["kind"] == "ED":
            eds.append((float(r["x_m"]), float(r["y_m"]), float(r["z_m"])))
        elif r["kind"] == "GW" and r["for_ngw"] and int(r["for_ngw"]) == ngw:
            gws.append((float(r["x_m"]), float(r["y_m"]), float(r["z_m"])))
    return eds, gws


for set_, pat, topo, ngw in (("n1000_ue_fec128", "dense1k-*adropt*-rep0.sca", "dense1k_topology.csv", 1),
                             ("n500_ue_fec128", "dense1k-*adropt*-rep0.sca", "dense1k_topology.csv", 1),
                             ("holdout_nou_fec128", "holdout_stock_dc-fectrue-rep0.sca", "holdout_topology.csv", 1),
                             ("n1000_ue", "dense1k_rw_stock-gw2-rep0.sca", "dense1k_topology.csv", 2),
                             ("n1000_ue", "dense1k_rw_stock-gw4-rep0.sca", "dense1k_topology.csv", 4)):
    p = sorted(glob.glob(R + set_ + "/" + pat))[0]
    ed, gw, gwexpr = flora_pozitii(p)
    eds, gws = ns3_topo(T + topo, ngw)
    n = len(ed)
    dmax = max(math.hypot(ed[i]["X"] - eds[i][0], ed[i]["Y"] - eds[i][1]) for i in range(n))
    zf = sorted({ed[i].get("Z", float("nan")) for i in range(n)})
    zn = sorted({e[2] for e in eds[:n]})
    print("%-20s %-36s FLoRa %4d ED, ns-3 %4d in CSV: abatere maxima %.3f m; z FLoRa %s, z CSV %s" % (
        set_, p.split("/")[-1], n, len(eds), dmax, zf[:3], zn[:3]))
    print("      GW FLoRa: %s %s" % ({k: v for k, v in gw.items()}, gwexpr[:3]))
    print("      GW ns-3 (for_ngw=%d): %s" % (ngw, gws))
