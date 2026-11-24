# Tot ce citeste articolul 2 din bratele ns-3 cu codare ale verificarii: plasa veche (campania finala) fata de
# plasa fidela (run_holdout_plasacod_20261012_222550, ca FLoRa). Numai analiza, fara simulari.
import statistics as st
import sys

sys.path.insert(0, "/home/andrei/dev/articol_2")
import date_ue as U  # noqa: E402
import date_fec128  # noqa: E402
from lora_analysis import ns3 as N3, stats  # noqa: E402

date_fec128.aplica()
PC = N3.arms(["/home/andrei/dev/rezultate/ns3/results_redus/run_holdout_plasacod_20261012_222550"])
F = "_fectrue"


def rows_ns3(arm, fidela):
    return PC[arm] if fidela and arm in PC else U.reps("HO", "ns3", arm)


def der_e(rr):
    es = [r.get("e_fl") for r in rr if r.get("e_fl")]
    return st.mean(r["der"] for r in rr), (st.mean(es) if es else None), len(rr)


print("bratele din plasacod:", sorted(PC))
print("\n== Livrare (%) si energie (J/ED), cu codare; Fig. 7 sus")
for a in ("adrttn", "stock", "stock_dc", "eta8", "eta8_dc", "eta8_t0.05", "eta8_t0.05_dc",
          "eta8_t0.05_pow_dc", "eta8_t0.05_powguard_dc"):
    v, f = der_e(rows_ns3(a + F, False)), der_e(rows_ns3(a + F, True))
    fl = U.stat("HO", "flora", a + F)
    src = "plasacod" if a + F in PC else "campania"
    print("  %-24s ns-3 veche %6.2f (E %s, n %d) | fidela %6.2f (E %s, n %d, %s) | FLoRa %6.2f" % (
        a, v[0], "%.3f" % v[1] if v[1] else "-", v[2], f[0], "%.3f" % f[1] if f[1] else "-", f[2], src,
        fl["der"]))

PASI = (("ADRopt + limita fata de standard", "stock_dc", "adrttn"),
        ("+ marja (limita)", "eta8_dc", "stock_dc"),
        ("+ prag (limita)", "eta8_t0.05_dc", "eta8_dc"),
        ("marja + prag fata de ADRopt + limita", "eta8_t0.05_dc", "stock_dc"),
        ("ADRopt + limita + marja + prag fata de standard", "eta8_t0.05_dc", "adrttn"),
        ("limita pe ADRopt", "stock_dc", "stock"),
        ("limita pe eta 8", "eta8_dc", "eta8"),
        ("limita pe marja + prag", "eta8_t0.05_dc", "eta8_t0.05"),
        ("+ putere dupa marja + prag", "eta8_t0.05_pow_dc", "eta8_t0.05_dc"),
        ("garda (fata de putere fara garda)", "eta8_t0.05_powguard_dc", "eta8_t0.05_pow_dc"),
        ("marja + prag + putere cu garda fata de standard", "eta8_t0.05_powguard_dc", "adrttn"))
print("\n== Pasi cu codare (pp, sigma, energie %); verdict fata de FLoRa")
for lbl, a, b in PASI:
    sf = U.step("HO", "flora", a + F, b + F)
    out = []
    for fid in (False, True):
        s = stats.step(rows_ns3(a + F, fid), rows_ns3(b + F, fid))
        s3 = (s["d"], s["s"], s["tx"], s["e"])
        out.append("%+6.2f (%+5.1f σ, E %s) %s" % (s["d"], s["s"], "%+.0f%%" % s["e"] if s["e"] is not None else "-",
                                                   U.verdict(s3, sf)))
    mark = "  <-- SCHIMBAT" if out[0].split(") ")[-1] != out[1].split(") ")[-1] else ""
    print("  %-48s FLoRa %+6.2f (%+4.1f σ) | veche %s | fidela %s%s" % (lbl, sf[0], sf[1], out[0], out[1], mark))
