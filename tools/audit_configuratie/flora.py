# Configuratia efectiva a seturilor FLoRa ale campaniei finale, citita din fisierele .sca (liniile par,
# config, attr): pentru fiecare cheie (modulul cu indicii stersi + parametrul), valorile intalnite, pe
# brat. Semnaleaza ce variaza intre repetitiile aceluiasi brat sau de la un dispozitiv la altul.
# Folosire: python3 audit_flora.py <iesire> <folder>...
import collections
import glob
import json
import os
import re
import sys

OUT = sys.argv[1]
SALT = {"address", "initialX", "initialY", "initialZ", "localAddress", "indexNumber", "interfaceTableModule"}
CFG = ("sim-time-limit", "repeat", "seed-set", "**.numberOfNodes", "**.numberOfGateways", "rng-class",
       "simtime-resolution", "warmup-period", "**.vector-recording", "num-rngs")
rx_idx = re.compile(r"\[\d+\]")


def brat(nume):
    b = re.sub(r"-rep\d+\.sca$", "", nume)
    return b.replace('"', "")


def citeste(p):
    vals = collections.defaultdict(set)      # cheie -> valori (in fisier)
    attrs, cfg = {}, {}
    pos = {}
    with open(p, errors="replace") as f:
        for line in f:
            if line.startswith("par "):
                q = line.rstrip("\n").split(" ", 3)
                if len(q) < 4:
                    continue
                mod, name, val = q[1], q[2], q[3]
                if name in SALT:
                    continue
                vals[rx_idx.sub("[*]", mod) + " " + name].add(val)
            elif line.startswith("attr "):
                q = line.rstrip("\n").split(" ", 2)
                if len(q) == 3:
                    attrs[q[1]] = q[2]
            elif line.startswith("config "):
                q = line.rstrip("\n").split(" ", 2)
                if len(q) == 3:
                    m = re.match(r"\*\*\.loRaNodes\[(\d+)\]\.\*\*\.initial([XY])$", q[1])
                    if m:
                        pos.setdefault(int(m.group(1)), {})[m.group(2)] = q[2]
                    elif q[1] in CFG and q[1] not in cfg:
                        cfg[q[1]] = q[2]       # prima aparitie = valoarea care castiga in ini
            elif line.startswith(("scalar ", "statistic ", "field ", "bin ")):
                continue
    return vals, attrs, cfg, pos


rez = {}
for folder in sys.argv[2:]:
    files = sorted(glob.glob(os.path.join(folder, "*.sca")))
    perbrat = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    pernod = collections.defaultdict(set)    # chei cu mai multe valori in acelasi fisier
    meta = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    pozitii = {}
    for p in files:
        b = brat(os.path.basename(p))
        vals, attrs, cfg, pos = citeste(p)
        for k, vs in vals.items():
            if len(vs) > 1:
                pernod[k].add(len(vs))
                perbrat[b][k][" | ".join(sorted(vs))[:200]] += 1
            else:
                perbrat[b][k][next(iter(vs))[:200]] += 1
        for k in ("inifile", "iterationvars", "seedset", "repetition"):
            meta[b][k][attrs.get(k, "")] += 1
        for k, v in cfg.items():
            meta[b]["config " + k][v] += 1
        if pos and b not in pozitii:
            pozitii[b] = {i: (pos[i].get("X"), pos[i].get("Y")) for i in sorted(pos)}
    rez[folder] = {"fisiere": len(files), "brate": {b: {k: dict(c) for k, c in d.items()} for b, d in perbrat.items()},
                   "meta": {b: {k: dict(c) for k, c in d.items()} for b, d in meta.items()},
                   "pernod": {k: sorted(v) for k, v in pernod.items()},
                   "pozitii": {b: {str(i): xy for i, xy in d.items()} for b, d in pozitii.items()}}
    print("%-60s %4d fisiere, %d brate" % (folder, len(files), len(perbrat)), flush=True)
json.dump(rez, open(OUT, "w"), indent=0)
print("scris", OUT)
