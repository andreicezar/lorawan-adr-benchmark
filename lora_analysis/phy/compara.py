"""
Cross-simulator numerical comparator for the PHY-only base / collision / capture
scenarios of article 1 (formerly tools/compare_phy_scenarios.py).

    python3 -m lora_analysis phy_compara [--ns3-base-dir ...] [--flora-base-dir ...] [--csv out.csv]

Reads the per-run aggregated CSVs that each side's analysis produces:
  ns-3:  ~/dev/ns3/ns-3-dev/results/{run_base_*,run_2ed_collision_*,run_capture_full_*}/{base,collision,capture}_summary.csv
  FLoRa: ~/dev/omnet/flora/simulations/analysis_results/json_*_omnetpp-scenario-{base,collision,capture}_*/LogDistance/detailed.csv
         (python3 -m lora_analysis phy --sim flora)

Per scenario: merge on the shared sweep keys, compute |Δ| summary stats
(median, p90, count where |Δ|>threshold) for the comparable metrics, and
print one compact block per scenario. No PASS/FAIL — exploratory only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import pandas as pd


# ---------------------------------------------------------------------------
# Discovery — latest run dir per scenario
# ---------------------------------------------------------------------------

NS3_RESULTS = Path("~/dev/ns3/ns-3-dev/results").expanduser()
FLORA_ANALYSIS = Path("~/dev/omnet/flora/simulations/analysis_results").expanduser()

NS3_GLOBS = {
    "base": "run_base_*",
    "collision": "run_2ed_collision_*",
    "capture": "run_capture_full_*",
}
FLORA_GLOBS = {
    "base": "json_*_omnetpp-scenario-base_*",
    "collision": "json_*_omnetpp-scenario-collision_*",
    "capture": "json_*_omnetpp-scenario-capture_*",
}


def latest(parent: Path, pattern: str) -> Optional[Path]:
    candidates = sorted(parent.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0] if candidates else None


# ---------------------------------------------------------------------------
# Loaders — one per (scenario, sim), each returns a normalised DataFrame
# ---------------------------------------------------------------------------

# Normalised columns (lowercase):
#   base:       distance, sf, tp, sent, received, plr, der
#   collision:  d1, sf, tp, sent, received, plr, der
#   capture:    d1, sf1, tp1, sent, received, plr, der

_BASE_METRICS = ["sent", "received", "plr", "der"]
_BASE_KEYS = ["distance", "sf", "tp"]
_COLL_KEYS = ["d1", "sf", "tp"]
_CAP_KEYS = ["d1", "sf1", "tp1"]


def _normalise_plr(s: pd.Series) -> pd.Series:
    """If PLR looks fractional (max ≤ 1.5), scale to percent for parity."""
    s = pd.to_numeric(s, errors="coerce")
    if s.dropna().abs().max() <= 1.5:
        s = s * 100.0
    return s


def _normalise_der(s: pd.Series) -> pd.Series:
    """If DER looks like a percent (max > 1.5), scale back to [0, 1]."""
    s = pd.to_numeric(s, errors="coerce")
    if s.dropna().abs().max() > 1.5:
        s = s / 100.0
    return s


def load_ns3_base(run_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(run_dir / "base_summary.csv")
    df = df.rename(columns={
        "distance_m": "distance",
        "mac_ed_ul_tx_req_total": "sent",
        "mac_gw_ul_rx_ok_total": "received",
    })
    df["plr"] = _normalise_plr(df["plr"])
    df["der"] = _normalise_der(df["der"])
    return df[_BASE_KEYS + _BASE_METRICS].copy()


def load_flora_base(analysis_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(analysis_dir / "LogDistance" / "detailed.csv")
    df["plr"] = _normalise_plr(df["plr"])
    df["der"] = _normalise_der(df["der"])
    return df[_BASE_KEYS + _BASE_METRICS].copy()


def load_ns3_collision(run_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(run_dir / "collision_summary.csv")
    df = df.rename(columns={
        "distance_m": "d1",
        "mac_ed_ul_tx_req_total": "sent",
        "mac_gw_ul_rx_ok_total": "received",
        "drv_mac_plr_percent": "plr",
        "drv_mac_der": "der",
    })
    df["plr"] = _normalise_plr(df["plr"])
    df["der"] = _normalise_der(df["der"])
    return df[_COLL_KEYS + _BASE_METRICS].copy()


def load_flora_collision(analysis_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(analysis_dir / "LogDistance" / "detailed.csv")
    df["plr"] = _normalise_plr(df["plr"])
    df["der"] = _normalise_der(df["der"])
    return df[_COLL_KEYS + _BASE_METRICS].copy()


def load_ns3_capture(run_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(run_dir / "capture_summary.csv")
    # The ns-3 capture exporter writes both a duplicate `distance` (==
    # distance_m) and a raw `sent` (per-d1 totals) column. Drop them
    # before renaming so the rename doesn't produce duplicate column names.
    df = df.drop(columns=[c for c in ("distance", "sent") if c in df.columns])
    df = df.rename(columns={
        "distance_m": "d1",
        "sf": "sf1",
        "tp": "tp1",
        "mac_sent_total": "sent",
        "mac_received_total": "received",
        "drv_mac_plr_percent": "plr",
        "drv_mac_der": "der",
    })
    df["plr"] = _normalise_plr(df["plr"])
    df["der"] = _normalise_der(df["der"])
    return df[_CAP_KEYS + _BASE_METRICS].copy()


def load_flora_capture(analysis_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(analysis_dir / "LogDistance" / "detailed.csv")
    df["plr"] = _normalise_plr(df["plr"])
    df["der"] = _normalise_der(df["der"])
    return df[_CAP_KEYS + _BASE_METRICS].copy()


SCENARIOS: Dict[str, Tuple[List[str], List[str], callable, callable]] = {
    "base": (_BASE_KEYS, _BASE_METRICS, load_ns3_base, load_flora_base),
    "collision": (_COLL_KEYS, _BASE_METRICS, load_ns3_collision, load_flora_collision),
    "capture": (_CAP_KEYS, _BASE_METRICS, load_ns3_capture, load_flora_capture),
}


# ---------------------------------------------------------------------------
# Merge + reporting
# ---------------------------------------------------------------------------

def compare(
    scenario: str,
    ns3_dir: Path,
    flora_dir: Path,
    threshold: float,
    rows_above: bool,
    csv_out: Optional[Path],
) -> Optional[pd.DataFrame]:
    keys, metrics, load_ns3, load_flora = SCENARIOS[scenario]

    try:
        ns3 = load_ns3(ns3_dir)
    except FileNotFoundError as e:
        print(f"[{scenario}] ns-3 CSV missing: {e}")
        return None
    try:
        flora = load_flora(flora_dir)
    except FileNotFoundError as e:
        print(f"[{scenario}] FLoRa CSV missing: {e}")
        return None

    # Cast key columns to numeric so the merge succeeds even if one side
    # serialises distance as float and the other as int.
    for k in keys:
        ns3[k] = pd.to_numeric(ns3[k], errors="coerce")
        flora[k] = pd.to_numeric(flora[k], errors="coerce")

    # Drop duplicate rows on the join keys so pandas doesn't blow up the
    # row count (FLoRa exports occasionally repeat a (key) row).
    ns3 = ns3.drop_duplicates(subset=keys, keep="first")
    flora = flora.drop_duplicates(subset=keys, keep="first")
    merged = ns3.merge(flora, on=keys, how="inner",
                       suffixes=("_ns3", "_fl")).reset_index(drop=True)
    only_ns3 = len(ns3) - len(merged)
    only_fl = len(flora) - len(merged)

    print(f"[{scenario}]")
    print(f"  rows  ns3={len(ns3)}  flora={len(flora)}  matched={len(merged)}"
          f"  ns3-only={only_ns3}  flora-only={only_fl}")

    if merged.empty:
        print(f"  (no matching rows — check keys: {keys})")
        return merged

    for m in metrics:
        ns3_v = pd.to_numeric(merged[f"{m}_ns3"], errors="coerce").to_numpy()
        fl_v = pd.to_numeric(merged[f"{m}_fl"], errors="coerce").to_numpy()
        d = pd.Series(fl_v - ns3_v).abs()
        median = d.median()
        p90 = d.quantile(0.9)
        above = int((d > threshold).sum())
        print(f"  Δ {m:<9} median={median:>8.4f}  p90={p90:>8.4f}"
              f"  |Δ|>{threshold}: {above}/{len(d)} rows")

    if rows_above:
        # Show offenders where |Δ der| actually exceeds the threshold —
        # otherwise nlargest would pad with rows that have Δ = 0 and be
        # misleading.
        merged["_abs_d_der"] = (merged["der_fl"] - merged["der_ns3"]).abs()
        worst = (merged[merged["_abs_d_der"] > threshold]
                 .nlargest(20, "_abs_d_der")
                 .drop(columns=["_abs_d_der"]))
        if not worst.empty:
            print(f"  worst {len(worst)} rows by |Δ der| (|Δ|>{threshold}):")
            with pd.option_context("display.max_columns", None, "display.width", 200,
                                   "display.float_format", "{:.4f}".format):
                print(worst.to_string(index=False))
        else:
            print(f"  no rows with |Δ der| > {threshold}")

    if csv_out is not None:
        merged.assign(scenario=scenario).to_csv(csv_out, mode="a",
                                                header=not csv_out.exists(),
                                                index=False)
    print()
    return merged


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis phy_compara", description=__doc__.splitlines()[1])
    ap.add_argument("--ns3-base-dir", type=Path)
    ap.add_argument("--ns3-collision-dir", type=Path)
    ap.add_argument("--ns3-capture-dir", type=Path)
    ap.add_argument("--flora-base-dir", type=Path)
    ap.add_argument("--flora-collision-dir", type=Path)
    ap.add_argument("--flora-capture-dir", type=Path)
    ap.add_argument("--threshold", type=float, default=0.05,
                    help="|Δ| threshold for the per-metric 'above' count (default: 0.05)")
    ap.add_argument("--rows-above-threshold", action="store_true",
                    help="print the worst 20 rows per scenario by |Δ der|")
    ap.add_argument("--csv", type=Path,
                    help="also write the merged (scenario, sweep_keys, ns3.X, fl.X) table here")
    args = ap.parse_args(argv)

    if args.csv and args.csv.exists():
        args.csv.unlink()  # fresh write

    overrides_ns3 = {
        "base": args.ns3_base_dir,
        "collision": args.ns3_collision_dir,
        "capture": args.ns3_capture_dir,
    }
    overrides_fl = {
        "base": args.flora_base_dir,
        "collision": args.flora_collision_dir,
        "capture": args.flora_capture_dir,
    }

    rc = 0
    for scenario in ("base", "collision", "capture"):
        ns3_dir = overrides_ns3[scenario] or latest(NS3_RESULTS, NS3_GLOBS[scenario])
        fl_dir = overrides_fl[scenario] or latest(FLORA_ANALYSIS, FLORA_GLOBS[scenario])
        if ns3_dir is None:
            print(f"[{scenario}] WARN no ns-3 dir found under {NS3_RESULTS} "
                  f"matching {NS3_GLOBS[scenario]}")
            rc = 1
            continue
        if fl_dir is None:
            print(f"[{scenario}] WARN no FLoRa dir found under {FLORA_ANALYSIS} "
                  f"matching {FLORA_GLOBS[scenario]}")
            rc = 1
            continue
        # For ns-3 the per-scenario summary lives at the run-dir root; for
        # FLoRa it lives under LogDistance/. Loaders know their layout.
        compare(scenario, ns3_dir, fl_dir, args.threshold,
                args.rows_above_threshold, args.csv)
    return rc


if __name__ == "__main__":
    sys.exit(main())
