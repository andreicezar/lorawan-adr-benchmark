# Pasii cu codare pe topologia de verificare, ns-3 cu plasa fidela (run_holdout_plasacod_20261012_222550,
# aceeasi comportare ca FLoRa) fata de plasa veche (campania finala), cu verdictul fata de FLoRa (corectat).
import sys

sys.path.insert(0, "/home/andrei/dev/articol_2")
import date_ue as U  # noqa: E402
import date_fec128  # noqa: E402
from lora_analysis import ns3 as N3, stats  # noqa: E402

date_fec128.aplica()
PC = N3.arms(["/home/andrei/dev/rezultate/ns3/results_redus/run_holdout_plasacod_20261012_222550"])


def reps_ns3(arm, fidela):
    if fidela and arm in PC:
        return PC[arm]
    return U.reps("HO", "ns3", arm)


PASI = (("ADRopt + limita fata de standard", "stock_dc_fectrue", "adrttn_fectrue"),
        ("+ marja (limita)", "eta8_dc_fectrue", "stock_dc_fectrue"),
        ("+ prag (limita)", "eta8_t0.05_dc_fectrue", "eta8_dc_fectrue"),
        ("marja + prag fata de ADRopt + limita", "eta8_t0.05_dc_fectrue", "stock_dc_fectrue"),
        ("ADRopt + limita + marja + prag fata de standard", "eta8_t0.05_dc_fectrue", "adrttn_fectrue"),
        ("limita pe eta 8", "eta8_dc_fectrue", "eta8_fectrue"),
        ("limita pe marja + prag", "eta8_t0.05_dc_fectrue", "eta8_t0.05_fectrue"))
print("bratele ns-3 din plasacod:", sorted(PC))
for lbl, a, b in PASI:
    sf = U.step("HO", "flora", a, b)
    row = []
    for fid in (False, True):
        s = stats.step(reps_ns3(a, fid), reps_ns3(b, fid))
        s3 = (s["d"], s["s"], s["tx"], s["e"])
        row.append("%+.2f (%+.1f σ) -> %s" % (s["d"], s["s"], U.verdict(s3, sf)))
    print("%-48s FLoRa %+.2f (%+.1f σ) | ns-3 plasa veche %s | ns-3 plasa fidela %s" % (lbl, sf[0], sf[1], row[0], row[1]))
