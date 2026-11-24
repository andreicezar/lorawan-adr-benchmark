# Configuratia efectiva a seturilor ns-3 ale campaniei finale, citita din coloanele de configurare ale
# fisierelor de rezumat: valorile intalnite pe fiecare grup de rulari (bratul, fara repetitie si fara
# punctul de SNR / numarul de dispozitive). Folosire: python3 audit_ns3.py <iesire> <folder>...
import collections
import csv
import glob
import json
import os
import re
import sys

CFG = ["nDevices", "nGateways", "distance_m", "initialSF", "initialTP", "simTime_s", "fadingModel",
       "rayleighDopplerHz", "rayleighOscillators", "adrType", "fec", "fecRedundancy", "fecWindow",
       "fecDropPattern", "perMax", "historyRange", "meanSnrDb", "shadowingSigmaDb", "adrDecisionPeriod",
       "adrAlwaysSendDecision", "adrTtnCadence", "pathLossExponent", "refDistance_m", "refLoss_dB",
       "adrDutyCycleBudget_s", "adrTxPowerPaperRule"]


def grup(nume):
    b = re.sub(r"_rep\d+\.csv$|_r\d+\.csv$|\.csv$", "", nume)
    b = re.sub(r"_snr-?[0-9.]+", "_snr*", b)
    b = re.sub(r"_ned\d+", "_ned*", b)
    b = re.sub(r"_sf\d+", "_sf*", b)
    return b


rez = {}
for folder in sys.argv[2:]:
    files = [p for p in glob.glob(os.path.join(folder, "**", "*.csv"), recursive=True)
             if not re.search(r"_(nodes|der|frames)\.csv$", p) and "/frame_logs/" not in p]
    g = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    n = collections.Counter()
    alte = collections.Counter()
    for p in files:
        with open(p, newline="") as f:
            r = csv.reader(f)
            try:
                h = next(r)
            except StopIteration:
                continue
            if not h or h[0] != "nDevices":
                alte[os.path.basename(os.path.dirname(p))] += 1
                continue
            k = grup(os.path.basename(p))
            for row in r:
                d = dict(zip(h, row))
                n[k] += 1
                for c in CFG:
                    g[k][c][d.get(c, "(lipsa)")] += 1
    rez[folder] = {"rulari": dict(n), "grupuri": {k: {c: dict(v) for c, v in d.items()} for k, d in g.items()},
                   "alte_csv": dict(alte)}
    print("%-75s %5d rulari, %d grupuri" % (folder, sum(n.values()), len(n)), flush=True)
json.dump(rez, open(sys.argv[1], "w"), indent=0)
print("scris", sys.argv[1])
