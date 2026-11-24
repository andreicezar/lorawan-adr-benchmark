# Tipareste configuratia ns-3 extrasa de audit_ns3.py: pe folder, fiecare coloana cu valorile ei; coloanele
# care difera intre grupuri apar pe grup.
import collections
import json
import sys

rez = json.load(open(sys.argv[1]))
for folder, d in rez.items():
    print("=" * 100)
    print(folder.split("results_redus/")[-1], "|", sum(d["rulari"].values()), "rulari |", len(d["rulari"]), "grupuri")
    if d["alte_csv"]:
        print("  alte csv (fara antetul nDevices):", d["alte_csv"])
    grupuri = d["grupuri"]
    cols = collections.OrderedDict()
    for g, cd in grupuri.items():
        for c, vals in cd.items():
            cols.setdefault(c, {})[g] = vals
    for c, pg in cols.items():
        toate = collections.Counter()
        for vals in pg.values():
            toate.update(vals)
        seturi = {tuple(sorted(v)) for v in pg.values()}
        if len(seturi) == 1:
            vs = sorted(toate)
            txt = ", ".join(vs) if len(vs) <= 8 else "%d valori: %s ... %s" % (len(vs), vs[0], vs[-1])
            print("  %-24s %s" % (c, txt))
        else:
            print("  %-24s difera pe grupuri:" % c)
            per = collections.defaultdict(list)
            for g, vals in pg.items():
                vs = sorted(vals)
                key = ", ".join(vs) if len(vs) <= 6 else "%d valori: %s ... %s" % (len(vs), vs[0], vs[-1])
                per[key].append(g)
            for key, gs in per.items():
                gs = sorted(gs)
                print("      %-30s <- %s" % (key, ", ".join(gs[:8]) + (" ... (+%d)" % (len(gs) - 8) if len(gs) > 8 else "")))
