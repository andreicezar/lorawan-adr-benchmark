#!/usr/bin/env python3
"""
compare_adropt.py — cross-simulator ADRopt no-FEC diagnostic.

Reads:
  - ns-3:   ns3/ns-3-dev/results/adropt_compare/summary.csv
  - FLoRa:  omnet/flora/simulations/results/adropt_compare_NoColl.sca
            omnet/flora/simulations/results/adropt_compare_Coll.sca

Prints a per-case table of mac_sent / mac_received in each simulator plus
the delta. This is a *diagnostic* tool — no pass/fail. Use the numbers to
locate where the cross-simulator gap in total received frames is coming
from (e.g. NoColl reveals PHY-baseline differences; Coll reveals the
1 dB / 6 dB same-SF capture-matrix gap).

Exit code is always 0 unless the expected output files are missing.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from typing import Dict, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
NS3_CSV = REPO_ROOT / "ns3" / "ns-3-dev" / "results" / "adropt_compare" / "summary.csv"
FLORA_SCA_DIR = REPO_ROOT / "omnet" / "flora" / "simulations" / "results"

CASES = ["NoColl", "Coll"]


_SCA_SCALAR_RE = re.compile(
    r'^scalar\s+\S+\s+"?(?P<name>[^"]+?)"?\s+(?P<value>[\-\d\.eE]+)\s*$'
)


def parse_ns3(path: Path) -> Dict[str, Dict[str, int]]:
    if not path.exists():
        sys.exit(f"[ERROR] ns-3 CSV not found: {path}\n"
                 f"        Run scratch/adropt_compare/run_adropt_compare.sh first.")
    out: Dict[str, Dict[str, int]] = {}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            out[row["case"]] = {
                "mac_sent": int(row["mac_sent"]),
                "mac_received": int(row["mac_received"]),
            }
    return out


def parse_flora_sca(path: Path) -> Dict[str, float]:
    if not path.exists():
        sys.exit(f"[ERROR] FLoRa .sca not found: {path}\n"
                 f"        Run examples/adropt_compare.ini first.")
    out: Dict[str, float] = {}
    with path.open() as f:
        for line in f:
            m = _SCA_SCALAR_RE.match(line.strip())
            if m:
                try:
                    out[m.group("name")] = float(m.group("value"))
                except ValueError:
                    pass
    return out


def flora_metrics(sca: Dict[str, float]) -> Dict[str, int]:
    sent = sca.get("sentPacketsFromNodes")
    recv = sca.get("uniqueReceivedPackets")
    if sent is None or recv is None:
        sys.exit(f"[ERROR] FLoRa .sca missing required scalars "
                 f"(sentPacketsFromNodes / uniqueReceivedPackets)")
    return {"mac_sent": int(sent), "mac_received": int(recv)}


def main() -> int:
    ns3 = parse_ns3(NS3_CSV)
    flora = {
        case: flora_metrics(parse_flora_sca(FLORA_SCA_DIR / f"adropt_compare_{case}.sca"))
        for case in CASES
    }

    print(f"\n{'case':<8}"
          f"{'ns3.sent':>10}{'ns3.recv':>10}{'ns3.der':>10}"
          f"{'fl.sent':>10}{'fl.recv':>10}{'fl.der':>10}"
          f"{'Δ recv':>10}{'Δ der':>10}")
    print("-" * 88)
    for case in CASES:
        n = ns3.get(case)
        f = flora[case]
        if n is None:
            print(f"{case:<8}{'—':>10}{'—':>10}{'—':>10}"
                  f"{f['mac_sent']:>10}{f['mac_received']:>10}"
                  f"{f['mac_received']/max(f['mac_sent'],1):>10.4f}"
                  f"{'—':>10}{'—':>10}")
            continue
        n_der = n["mac_received"] / max(n["mac_sent"], 1)
        f_der = f["mac_received"] / max(f["mac_sent"], 1)
        d_recv = f["mac_received"] - n["mac_received"]
        d_der = f_der - n_der
        print(f"{case:<8}"
              f"{n['mac_sent']:>10}{n['mac_received']:>10}{n_der:>10.4f}"
              f"{f['mac_sent']:>10}{f['mac_received']:>10}{f_der:>10.4f}"
              f"{d_recv:>+10d}{d_der:>+10.4f}")
    print()
    print("Interpretation notes:")
    print("  * sent counts differ because the two simulators use different")
    print("    semantics: ns-3 mac_sent = MAC-layer frames (includes NbTrans")
    print("    repetitions); FLoRa sentPacketsFromNodes = app-level packets")
    print("    (one per LoRa_AppPacketSent signal). Compare RECEIVED counts")
    print("    for like-for-like — they share the same MAC-frame semantic.")
    print("  NoColl → cross-sim Δ recv near zero means the PHY baseline is")
    print("    aligned (path-loss + sensitivity tables produce the same")
    print("    no-collision behaviour).")
    print("  Coll → both simulators show partial delivery. The cross-sim")
    print("    Δ recv here mixes (a) the 1 dB vs 6 dB same-SF capture-matrix")
    print("    gap (FLoRa Bor vs ns-3 Goursaud) and (b) any difference in")
    print("    EU868 channel count (ns-3 helper defaults to 3 mandatory")
    print("    channels → ~1/3 same-channel collisions; FLoRa INI here sets")
    print("    1 channel → 100% same-channel collisions). Equalise channel")
    print("    count between sims to isolate the matrix effect.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
