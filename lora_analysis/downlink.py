# -*- coding: utf-8 -*-
"""Blocarea downlink-ului (downlink_starvation/reproduce.sh, reproduce_ue.sh): grila comparatiei pe
(numarul de dispozitive, SF initial).

  python3 -m lora_analysis downlink [--flora <folder cu dlstarv-*.sca>] [--ns3 <folder cu ns3_n*_sf*.csv>]

FLoRa (lora_analysis.flora.dlstarv): SF-ul final dominant pe dispozitive, livrarea dupa decodare si
comenzile pierdute la poarta (GW_droppedDC); ns-3 (lora_analysis.ns3.dlstarv_der): der_extr. Raspunde: de la
ce SF initial se blocheaza FLoRa si se blocheaza vreodata ns-3? Implicit, folderele reproducerii initiale.
"""
import argparse
import os

from . import flora, ns3

SFS = [7, 8, 9, 10, 11, 12]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis downlink",
                                 description="blocarea downlink-ului: FLoRa fata de ns-3, pe SF initial")
    ap.add_argument("--flora", default=os.path.expanduser("~/dev/omnet/flora/simulations/results"))
    ap.add_argument("--ns3", default="/tmp/dlstarv_ns3")
    a = ap.parse_args(argv)
    fl = flora.dlstarv(a.flora)
    for n in sorted({n for (n, _sf) in fl}):
        print(f"\n=== FLoRa  nED={n}  (d=500 m; ADRopt target = SF7) ===")
        print(f"{'initSF':>6} {'finalSF':>7} {'der_extr':>9} {'GW_drop':>7}  verdict")
        for sf in SFS:
            v = fl.get((n, sf))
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
            d = ns3.dlstarv_der(a.ns3, n, sf)
            cells.append("n/a   " if d is None else f"{d:<6.3f}")
        print(f"{n:<4} " + " ".join(cells))

    print("\nREAD: the lowest initSF at which FLoRa 'STARVED' (nED=200) is the onset;"
          " ns-3 stays ~1.0 at every SF (dedicated RX2 downlink).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
