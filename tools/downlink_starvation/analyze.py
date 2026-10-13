#!/usr/bin/env python3
"""Parse the downlink-starvation SF-sweep runs and print the comparison grid.

For each (nED, initialSF): FLoRa dominant finalSF across EDs, after-FEC DER, and
GW_droppedDC (from flora/simulations/results/dlstarv-ned<N>-sf<SF>-rep0.sca); ns-3
der_extr (from /tmp/dlstarv_ns3/ns3_n<N>_sf<SF>.csv). Answers: for which initial
SF does the FLoRa lock/collapse reproduce, and does ns-3 ever?
"""
import argparse, glob, re, os, csv, collections

# 2026-10-05: folderele se pot da pe linia de comanda (reproduce_ue.sh, conditiile finale);
# implicit, cele ale reproducerii initiale
ap = argparse.ArgumentParser()
ap.add_argument("--flora", default=os.path.expanduser("~/dev/omnet/flora/simulations/results"))
ap.add_argument("--ns3", default="/tmp/dlstarv_ns3")
_a = ap.parse_args()
FLORA_SCA = _a.flora
NS3_CSV = _a.ns3


def flora_row(sca):
    m = re.search(r"dlstarv-ned(\d+)-sf(\d+)-", os.path.basename(sca))
    nED, initSF = int(m.group(1)), int(m.group(2))
    sfs = collections.Counter()
    der = dropped = None
    for line in open(sca):
        if " finalSF " in line:
            sfs[int(float(line.split()[-1]))] += 1
        elif "LoRa_NS_DER_after_FEC_gf256 " in line:
            der = float(line.split()[-1])
        elif "GW_droppedDC " in line:
            dropped = int(float(line.split()[-1]))
    finalsf = sfs.most_common(1)[0][0] if sfs else None
    return nED, initSF, finalsf, der, dropped


def ns3_der(n, sf):
    p = f"{NS3_CSV}/ns3_n{n}_sf{sf}.csv"
    if not os.path.exists(p):
        return None
    rows = list(csv.DictReader(open(p)))
    return float(rows[-1]["der_extr"]) if rows else None


flora = {(n, sf): (fsf, der, drop)
         for (n, sf, fsf, der, drop) in
         (flora_row(s) for s in glob.glob(f"{FLORA_SCA}/dlstarv-*.sca"))}

SFS = [7, 8, 9, 10, 11, 12]
NEDS = sorted({n for (n, _sf) in flora})

for n in NEDS:
    print(f"\n=== FLoRa  nED={n}  (d=500 m; ADRopt target = SF7) ===")
    print(f"{'initSF':>6} {'finalSF':>7} {'der_extr':>9} {'GW_drop':>7}  verdict")
    for sf in SFS:
        v = flora.get((n, sf))
        if not v:
            continue
        fsf, der, drop = v
        der = der if der is not None else float("nan")
        starved = (fsf is not None and fsf > 7 and der < 0.95)
        verdict = "STARVED (locked SF%d)" % fsf if starved else \
                  ("stuck SF%d but ok" % fsf if (fsf and fsf > 7) else "reached SF7")
        print(f"{sf:>6} {str(fsf):>7} {der:>9.4f} {str(drop):>7}  {verdict}")

print("\n=== ns-3  der_extr grid (rows=nED, cols=initSF; expected ~1.0 everywhere) ===")
print("nED  " + "".join(f"sf{sf:<6}" for sf in SFS))
for n in (1, 50, 200):
    cells = []
    for sf in SFS:
        d = ns3_der(n, sf)
        cells.append("n/a   " if d is None else f"{d:<6.3f}")
    print(f"{n:<4} " + " ".join(cells))

print("\nREAD: the lowest initSF at which FLoRa 'STARVED' (nED=200) is the onset;"
      " ns-3 stays ~1.0 at every SF (dedicated RX2 downlink).")
