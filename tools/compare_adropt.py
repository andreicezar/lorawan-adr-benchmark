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
    r'^scalar\s+(?P<module>\S+)\s+"?(?P<name>[^"]+?)"?\s+(?P<value>[\-\d\.eE]+)\s*$'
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
                "ed0_sent": int(row.get("ed0_sent", 0)),
                "ed0_recv": int(row.get("ed0_received", 0)),
                "ed1_sent": int(row.get("ed1_sent", 0)),
                "ed1_recv": int(row.get("ed1_received", 0)),
            }
    return out


def parse_flora_sca(path: Path):
    """Return (flat_scalars, per_module_scalars) from a .sca file.

    flat_scalars       : {name: value}      — for unique scalar names
    per_module_scalars : {module: {name: value}}
    """
    if not path.exists():
        sys.exit(f"[ERROR] FLoRa .sca not found: {path}\n"
                 f"        Run examples/adropt_compare.ini first.")
    flat: Dict[str, float] = {}
    per_mod: Dict[str, Dict[str, float]] = {}
    with path.open() as f:
        for line in f:
            m = _SCA_SCALAR_RE.match(line.strip())
            if m:
                try:
                    v = float(m.group("value"))
                except ValueError:
                    continue
                name = m.group("name")
                mod = m.group("module")
                flat[name] = v
                per_mod.setdefault(mod, {})[name] = v
    return flat, per_mod


def flora_metrics(scapath: Path) -> Dict[str, int]:
    flat, per_mod = parse_flora_sca(scapath)
    sent = flat.get("sentPacketsFromNodes")
    recv = flat.get("uniqueReceivedPackets")
    if sent is None or recv is None:
        sys.exit(f"[ERROR] FLoRa .sca missing required scalars "
                 f"(sentPacketsFromNodes / uniqueReceivedPackets) in {scapath.name}")

    # Per-ED sent: sum sentPackets across loRaNodes[*].app[0] modules.
    # Per-ED recv: numReceivedFromNode N scalars on networkServer.app[0].
    ed_sent = {}
    ed_recv = {}
    for mod, scalars in per_mod.items():
        if "loRaNodes[" in mod and "app[0]" in mod and "sentPackets" in scalars:
            # extract index from "...loRaNodes[N].app[0]"
            i_open = mod.find("loRaNodes[") + len("loRaNodes[")
            i_close = mod.find("]", i_open)
            try:
                idx = int(mod[i_open:i_close])
                ed_sent[idx] = int(scalars["sentPackets"])
            except ValueError:
                pass
        if "networkServer" in mod and "app[0]" in mod:
            for name, val in scalars.items():
                if name.startswith("numReceivedFromNode "):
                    try:
                        idx = int(name.split()[1])
                        ed_recv[idx] = int(val)
                    except (ValueError, IndexError):
                        pass

    return {
        "mac_sent": int(sent),
        "mac_received": int(recv),
        "ed0_sent": ed_sent.get(0, 0),
        "ed0_recv": ed_recv.get(0, 0),
        "ed1_sent": ed_sent.get(1, 0),
        "ed1_recv": ed_recv.get(1, 0),
    }


def _row(label: str, n_sent: int, n_recv: int, f_sent: int, f_recv: int) -> str:
    n_der = n_recv / max(n_sent, 1)
    f_der = f_recv / max(f_sent, 1)
    return (f"  {label:<14}"
            f"{n_sent:>9}{n_recv:>9}{n_der:>9.4f}"
            f"{f_sent:>9}{f_recv:>9}{f_der:>9.4f}"
            f"{f_recv - n_recv:>+8d}{f_der - n_der:>+9.4f}")


def main() -> int:
    ns3 = parse_ns3(NS3_CSV)
    flora = {
        case: flora_metrics(FLORA_SCA_DIR / f"adropt_compare_{case}.sca")
        for case in CASES
    }

    header = (f"  {'breakdown':<14}"
              f"{'ns3.sent':>9}{'ns3.recv':>9}{'ns3.der':>9}"
              f"{'fl.sent':>9}{'fl.recv':>9}{'fl.der':>9}"
              f"{'Δ recv':>8}{'Δ der':>9}")
    print()
    for case in CASES:
        n = ns3.get(case)
        f = flora[case]
        if n is None:
            print(f"[case {case}] ns-3 CSV missing this row")
            continue
        print(f"[case {case}]")
        print(header)
        print("  " + "-" * (len(header) - 2))
        print(_row("aggregate",   n["mac_sent"], n["mac_received"],
                                  f["mac_sent"], f["mac_received"]))
        print(_row("ED0 (strong)", n["ed0_sent"], n["ed0_recv"],
                                   f["ed0_sent"], f["ed0_recv"]))
        print(_row("ED1 (weak)",   n["ed1_sent"], n["ed1_recv"],
                                   f["ed1_sent"], f["ed1_recv"]))
        print()
    print("Interpretation notes:")
    print("  * NbTrans is allowed up to 3 on both sides (FLoRa hangs when")
    print("    adrOptMaxNbTrans=1 in the Coll case — known FLoRa bug to file)")
    print("    so 'recv' counts include MAC-level NbTrans repetitions in both")
    print("    simulators. Each simulator's ADRopt picks its own NbTrans, so")
    print("    per-ED 'recv' values are not directly app-level here — what")
    print("    matters is the *ratio* between EDs within a single simulator.")
    print()
    print("  NoColl  Both EDs deliver ~all frames; cross-sim aggregate Δ recv")
    print("          near zero means the PHY baseline is aligned. The per-ED")
    print("          inflation above 200 is each simulator's NbTrans choice.")
    print()
    print("  Coll    THE PRIMARY FINDING:")
    print("          ns-3   ED0=ED1 (symmetric)  →  6 dB Goursaud diagonal")
    print("                 means a 3 dB power gap is NOT enough to capture;")
    print("                 both collisions are lost and the survival rate")
    print("                 reflects only EU868 channel hopping.")
    print("          FLoRa  ED0 >> ED1 (asymmetric)  →  1 dB Bor diagonal")
    print("                 means the 3 dB-stronger ED captures most")
    print("                 collisions, while the weaker ED is starved. This")
    print("                 is the 1 dB vs 6 dB matrix delta you predicted,")
    print("                 cleanly localised to one of the two devices.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
