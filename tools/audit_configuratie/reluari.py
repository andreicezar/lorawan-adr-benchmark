# Reluarile FLoRa cu decodorul corectat fata de arhiva, pe fisier: identice sau nu (fec128.compara, in afara
# celor doi scalari ai decodarii), data rularii originale si cat s-a miscat livrarea inainte de decodare
# (LoRa_NS_DER, neatinsa de decodor). Folosire: python3 reluari.py <set>... (de ex. holdout_nou n1000_ue)
import glob
import os
import statistics as st
import sys

sys.path.insert(0, "/home/andrei/dev/omnet/flora_fec128")
sys.path.insert(0, "/home/andrei/dev/scripturi")
import fec128  # noqa: E402
from lora_analysis import flora as F  # noqa: E402

R = "/home/andrei/dev/rezultate/flora/redus/"


def data(p):
    with open(p, errors="replace") as f:
        for line in f:
            if line.startswith("attr datetime "):
                return line.split()[2]
    return "?"


toate = []
for s in sys.argv[1:]:
    tot = ident = 0
    print("=== " + s)
    for p in sorted(glob.glob(R + s + "_fec128/*.sca")):
        a = R + s + "/" + os.path.basename(p)
        if not os.path.exists(a):
            continue
        ok, _, _ = fec128.compara(a, p, quiet=True)
        tot += 1
        ident += ok
        if ok:
            continue
        d = 100.0 * (F.ns(F.scalars(p))["LoRa_NS_DER"] - F.ns(F.scalars(a))["LoRa_NS_DER"])
        toate.append(abs(d))
        print("  %-55s original %s  DIFERIT, livrarea inainte de decodare %+.2f pp" % (os.path.basename(p), data(a), d))
    print("  %d din %d identice" % (ident, tot))
if toate:
    print("toate cele diferite: |diferenta| mediana %.2f pp, maxima %.2f pp (%d rulari)" % (
        st.median(toate), max(toate), len(toate)))
