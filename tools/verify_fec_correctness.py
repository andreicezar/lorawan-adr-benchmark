#!/usr/bin/env python3
"""
verify_fec_correctness.py — cross-simulator GF(256) FEC correctness check.

Reads:
  - ns-3:   ns3/ns-3-dev/results/fec_check/summary.csv
  - FLoRa:  omnet/flora/simulations/results/adropt_fec_check_A.sca,
            omnet/flora/simulations/results/adropt_fec_check_B.sca

Asserts, for each sub-test (case A: every:4, case B: every:2):
  1) ns-3.source_sent  == FLoRa.source_sent         (encoder cadence parity)
  2) ns-3.fec_recovered == FLoRa.fec_recovered      (cross-sim codec parity)
  3) ns-3.der_extr     == FLoRa.der_extr            (cross-sim DER parity)
  4) fec_recovered ≥ source_sent - trailing_slack   (full recovery up to a
     small trailing-edge boundary deficit: if the *last* SOURCE seq matches
     the drop pattern, it has no CODED frame after it that the decoder
     receives in time. With cadence S,S,C,S,C,…,S the run ends on a SOURCE,
     so at most one trailing seq can be un-recoverable per sub-test.)

Exit 0 on full pass, 1 on any deviation. Prints a compact table.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from typing import Dict, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
NS3_CSV = REPO_ROOT / "ns3" / "ns-3-dev" / "results" / "fec_check" / "summary.csv"
FLORA_SCA_DIR = REPO_ROOT / "omnet" / "flora" / "simulations" / "results"

CASES = [
    ("A", "every:4"),
    ("B", "every:2"),
]

# Maximum number of trailing un-recovered sources allowed per case. The
# encoder cadence ends on a SOURCE, so at most ONE such seq can be left
# without a covering CODED frame in the run window.
TRAILING_SLACK = 1


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

def parse_ns3_csv(path: Path) -> Dict[str, Dict[str, float]]:
    """Return {dropPattern: {source_sent, fec_recovered, der_extr, der_err}}."""
    if not path.exists():
        sys.exit(f"[ERROR] ns-3 CSV not found: {path}\n"
                 f"        Run scratch/adropt/run_fec_check.sh first.")
    out: Dict[str, Dict[str, float]] = {}
    with path.open(newline="") as f:
        rdr = csv.DictReader(f)
        for row in rdr:
            pat = row.get("fecDropPattern", "")
            try:
                out[pat] = {
                    "source_sent": float(row["source_sent"]),
                    "fec_recovered": float(row["fec_recovered"]),
                    "der_extr": float(row["der_extr"]),
                    "der_err": float(row["der_err"]),
                }
            except (KeyError, ValueError) as e:
                sys.exit(f"[ERROR] malformed ns-3 row (pattern={pat}): {e}")
    return out


_SCA_SCALAR_RE = re.compile(
    r'^scalar\s+\S+\s+"?(?P<name>[^"]+?)"?\s+(?P<value>[\-\d\.eE]+)\s*$'
)


def parse_flora_sca(path: Path) -> Dict[str, float]:
    """Return a flat {scalarName: value} from an OMNeT++ .sca file."""
    if not path.exists():
        sys.exit(f"[ERROR] FLoRa .sca not found: {path}\n"
                 f"        Run examples/adropt_fec_check.ini first.")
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


def flora_metrics(sca: Dict[str, float]) -> Dict[str, float]:
    src = sca.get("FEC_gf256_source_sent")
    rec = sca.get("FEC_gf256_total_recovered")
    der = sca.get("LoRa_NS_DER_after_FEC_gf256")
    missing = [k for k, v in [
        ("FEC_gf256_source_sent", src),
        ("FEC_gf256_total_recovered", rec),
        ("LoRa_NS_DER_after_FEC_gf256", der),
    ] if v is None]
    if missing:
        sys.exit(f"[ERROR] FLoRa .sca missing required scalars: {missing}")
    return {
        "source_sent": src,
        "fec_recovered": rec,
        "der_extr": der,
        "der_err": 1.0 - der,
    }


# ---------------------------------------------------------------------------
# Asserts
# ---------------------------------------------------------------------------

def check(label: str, value: float, expected: float, tol: float = 1e-6) -> Optional[str]:
    if abs(value - expected) > tol:
        return f"{label} expected {expected}, got {value}"
    return None


def main() -> int:
    ns3 = parse_ns3_csv(NS3_CSV)
    flora = {
        case: flora_metrics(parse_flora_sca(FLORA_SCA_DIR / f"adropt_fec_check_{case}.sca"))
        for case, _ in CASES
    }

    rows = []
    failures: list[str] = []
    for case, pat in CASES:
        n = ns3.get(pat)
        if n is None:
            failures.append(f"case {case}: ns-3 CSV has no row for fecDropPattern={pat!r}")
            rows.append((case, pat, "—", "—", "—", "—", "—", "—"))
            continue
        f = flora[case]

        # (1-3) cross-simulator equality — the primary correctness claim.
        for metric in ("source_sent", "fec_recovered", "der_extr"):
            err = check(f"case {case}: ns3 vs flora {metric}", n[metric], f[metric])
            if err:
                failures.append(err)

        # (4) full recovery up to the trailing-edge slack: a final SOURCE seq
        #     that matches the drop pattern has no following CODED in the
        #     run window, so at most TRAILING_SLACK sources may stay
        #     un-recovered. Checked on both simulators independently.
        for sim_key, m in (("ns3", n), ("flora", f)):
            deficit = m["source_sent"] - m["fec_recovered"]
            if deficit < 0 or deficit > TRAILING_SLACK:
                failures.append(
                    f"case {case}: {sim_key} source_sent - fec_recovered = "
                    f"{int(deficit)} exceeds trailing slack {TRAILING_SLACK}"
                )
            expected_der = m["fec_recovered"] / m["source_sent"] if m["source_sent"] else 0.0
            err = check(f"case {case}: {sim_key}.der_extr ≡ recovered/sent",
                        m["der_extr"], expected_der, tol=1e-4)
            if err:
                failures.append(err)

        rows.append((
            case, pat,
            int(n["source_sent"]), int(n["fec_recovered"]), f"{n['der_extr']:.4f}",
            int(f["source_sent"]), int(f["fec_recovered"]), f"{f['der_extr']:.4f}",
        ))

    # Pretty print
    print(f"\n{'case':<6}{'pattern':<10}"
          f"{'ns3.src':>10}{'ns3.rec':>10}{'ns3.der':>10}"
          f"{'fl.src':>10}{'fl.rec':>10}{'fl.der':>10}")
    print("-" * 76)
    for r in rows:
        print(f"{r[0]:<6}{r[1]:<10}{r[2]:>10}{r[3]:>10}{r[4]:>10}{r[5]:>10}{r[6]:>10}{r[7]:>10}")
    print()

    if failures:
        print("FAIL:")
        for fail in failures:
            print(f"  - {fail}")
        return 1

    print(f"PASS: {len(CASES)}/{len(CASES)} sub-tests, cross-sim identical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
