# Rezumatul configuratiei FLoRa extrase de audit_flora.py:
#   A. cheile cu aceeasi valoare in toate seturile (configuratia comuna);
#   B. cheile care difera intre seturi (matrice set -> valori);
#   C. pe set, cheile care difera intre brate;
#   D. anomalii: chei care difera intre repetitiile aceluiasi brat; chei cu valori diferite de la un nod la altul.
import collections
import json
import re
import sys

rez = json.load(open(sys.argv[1]))
IGNOR = re.compile(r"visualizer|ipv4|interfaceTable|\.udp|\.lo\[|networkLayer|routingTable|displayString|"
                   r"\.energyStorage|IdealEpEnergyStorage|configurator|\.tcp|\.sctp|ethg|\.eth\[|"
                   r"physicalEnvironment|nodeStatus|\.bridging|\.llc|\.ppp|\.wlan|ipv6|\.ip\b|"
                   r"cloudDelays|ipv4Delayer|internetCloud|router|\.mobility\.(subject|constraint|update)|"
                   r"recordTransmissionLog|recordReceptionLog|display|statistic|recording|\.antenna\.|"
                   r"mediumLimitCache|communicationCache|neighborCache|\.propagation\.")
nume = {f: f.split("/redus/")[-1] for f in rez}


def scurt(v, n=60):
    v = str(v)
    return v if len(v) <= n else v[:n] + "…"


# valori pe set (reuniunea peste brate) si pe brat
perset = collections.defaultdict(dict)       # cheie -> set -> multime de valori
for f, d in rez.items():
    s = nume[f]
    for b, keys in d["brate"].items():
        for k, cnt in keys.items():
            if IGNOR.search(k):
                continue
            perset[k].setdefault(s, set()).update(cnt.keys())

seturi = list(nume.values())
print("A. Configuratia comuna (aceeasi valoare in toate cele %d seturi)" % len(seturi))
for k in sorted(perset):
    d = perset[k]
    if len(d) == len(seturi):
        vs = set().union(*d.values())
        if len(vs) == 1:
            print("   %-95s %s" % (scurt(k, 95), scurt(next(iter(vs)))))
print()
print("B. Chei care difera intre seturi (sau lipsesc din unele)")
for k in sorted(perset):
    d = perset[k]
    vs = set().union(*d.values())
    if len(d) == len(seturi) and len(vs) == 1:
        continue
    grup = collections.defaultdict(list)
    for s in seturi:
        grup[" | ".join(scurt(x, 40) for x in sorted(d.get(s, {"(lipsa)"})))].append(s)
    if len(grup) == 1:
        continue
    print("   " + k)
    for v, ss in grup.items():
        print("        %-50s <- %s" % (scurt(v, 50), ", ".join(ss)))
print()
print("C. Pe set: cheile care difera intre brate")
for f, d in rez.items():
    s = nume[f]
    chei = collections.defaultdict(dict)
    for b, keys in d["brate"].items():
        for k, cnt in keys.items():
            if not IGNOR.search(k):
                chei[k][b] = " | ".join(sorted(cnt.keys()))
    var = {k: v for k, v in chei.items() if len(set(v.values())) > 1}
    print("  %s (%d fisiere, %d brate)" % (s, d["fisiere"], len(d["brate"])))
    for k in sorted(var):
        grup = collections.defaultdict(list)
        for b, v in var[k].items():
            grup[v].append(b)
        if len(grup) > 6 and s.startswith("snr"):
            print("     %-80s %d valori diferite intre brate (baleiaj)" % (scurt(k, 80), len(grup)))
            continue
        print("     " + k)
        for v, bs in grup.items():
            bs = sorted(bs)
            print("          %-40s <- %s" % (scurt(v, 40), ", ".join(bs[:6]) + (" … (+%d)" % (len(bs) - 6) if len(bs) > 6 else "")))
print()
print("D. Anomalii")
for f, d in rez.items():
    s = nume[f]
    for b, keys in d["brate"].items():
        for k, cnt in keys.items():
            if IGNOR.search(k):
                continue
            if len(cnt) > 1:
                print("   %s / %s: %s are valori diferite intre repetitii: %s" % (s, b, k, scurt(list(cnt.keys()), 120)))
    for k, ns in d["pernod"].items():
        if not IGNOR.search(k):
            print("   %s: %s variaza de la un nod la altul (%s valori)" % (s, k, ns))
    for b, mv in d["meta"].items():
        for k, cnt in mv.items():
            if k.startswith("config") and len(cnt) > 1:
                print("   %s / %s: %s difera intre repetitii: %s" % (s, b, k, dict(cnt)))
print()
print("E. Meta (config sim-time-limit, repeat, seed-set; inifile) pe set")
for f, d in rez.items():
    s = nume[f]
    agg = collections.defaultdict(collections.Counter)
    for b, mv in d["meta"].items():
        for k, cnt in mv.items():
            if k in ("iterationvars", "repetition"):
                continue
            for v, c in cnt.items():
                agg[k][v] += c
    print("  " + s)
    for k, cnt in agg.items():
        vs = sorted(cnt)
        txt = ", ".join(scurt(v, 50) for v in vs[:4]) + (" … (%d valori)" % len(vs) if len(vs) > 4 else "")
        print("     %-34s %s" % (k, txt))
