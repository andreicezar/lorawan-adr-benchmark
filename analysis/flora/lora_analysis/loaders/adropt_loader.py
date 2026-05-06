"""
flora_analysis/loaders/adropt_loader.py

Loader for the ADRopt+FEC scenario in FLoRa.

FLoRa's opp_scavetool JSON exports differ from ns-3 CSV summaries:
  - Each .sca export has run metadata (itervars: ngw, simHours, perMax, fec).
  - Scalars are per-module (networkServer, loRaNodes[*], loRaGW[*]).
  - We aggregate per-node sentPackets and use networkServer.app[0] totals.

The loader produces a tidy DataFrame with columns matching the ns-3 adropt loader
output for plotting parity:
  nDevices, nGateways, simHours, perMax, fec,
  mac_sent, mac_received, plr, der_extr, der_err, fec_recovered
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd


class AdroptLoader:
    """
    Loader for FLoRa ADRopt scenario.

    Reads *_scalars.json files from the export directory.  Each scalar JSON
    file corresponds to one (ngw, simHours, perMax, fec) configuration.
    """

    REQUIRED_COLUMNS = {
        "nGateways", "mac_sent", "mac_received", "plr",
    }

    def __init__(self, input_path: Path):
        self.input_path = Path(input_path)
        self._df: Optional[pd.DataFrame] = None

    def load(self) -> pd.DataFrame:
        """Load all adropt scalar JSON exports and return a tidy DataFrame."""
        scalar_files = sorted(self.input_path.glob("*_scalars.json"))
        if not scalar_files:
            # Try recursive
            scalar_files = sorted(self.input_path.rglob("*_scalars.json"))

        if not scalar_files:
            print("[adropt_loader] No *_scalars.json files found.")
            return pd.DataFrame()

        rows: List[Dict] = []
        for sf in scalar_files:
            row = self._parse_scalar_file(sf)
            if row is not None:
                rows.append(row)

        if not rows:
            print("[adropt_loader] No valid data extracted from scalar files.")
            return pd.DataFrame()

        df = pd.DataFrame(rows)

        # Compute derived metrics
        df["plr"] = 1.0 - (df["mac_received"] / df["mac_sent"]).clip(0, 1)
        df["plr"] = df["plr"].fillna(1.0)

        # der_extr: fraction of EXPECTED packets actually delivered (after FEC)
        # In FLoRa, LoRa_NS_DER_after_FEC is already this ratio.
        # For non-FEC runs, der_extr = mac_received / mac_sent.
        if "der_after_fec" in df.columns:
            df["der_extr"] = df.apply(
                lambda r: r["der_after_fec"] if (r["fec"] and pd.notna(r["der_after_fec"]))
                else (r["mac_received"] / r["mac_sent"] if r["mac_sent"] > 0 else 0.0),
                axis=1,
            )
        else:
            df["der_extr"] = (df["mac_received"] / df["mac_sent"]).clip(0, 1).fillna(0)

        df["der_err"] = 1.0 - df["der_extr"]

        # Normalise types
        for col in ("nDevices", "nGateways", "mac_sent", "mac_received", "fec_recovered"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

        for col in ("simHours", "perMax", "plr", "der_extr", "der_err", "der_after_fec"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        if "fec" in df.columns:
            df["fec"] = df["fec"].astype(bool)

        self._df = df
        return df

    def _parse_scalar_file(self, path: Path) -> Optional[Dict]:
        """Parse a single *_scalars.json file and return a summary row."""
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[adropt_loader] Error reading {path.name}: {e}")
            return None

        if not isinstance(data, dict):
            return None

        # opp_scavetool JSON: top-level keys are run IDs
        for run_key, run_data in data.items():
            if not isinstance(run_data, dict):
                continue

            itervars = run_data.get("itervars", {})
            scalars = run_data.get("scalars", [])

            if not scalars:
                continue

            # Extract iteration variables
            ngw = _safe_int(itervars.get("ngw"))
            sim_hours = _safe_float(itervars.get("simHours"))
            per_max = _safe_float(itervars.get("perMax"))
            fec_str = itervars.get("fec", "false").lower()
            fec = fec_str in ("true", "1")

            # Extract scalars from networkServer.app[0]
            ns_scalars = [s for s in scalars
                          if "networkServer" in s.get("module", "")
                          and "app[0]" in s.get("module", "")]

            unique_received = _find_scalar(ns_scalars, "uniqueReceivedPackets")
            sent_from_nodes = _find_scalar(ns_scalars, "sentPacketsFromNodes")
            total_received = _find_scalar(ns_scalars, "totalReceivedPackets")
            fec_sources_raw = _find_scalar(ns_scalars, "FEC_total_sources_received_raw")
            fec_recovered = _find_scalar(ns_scalars, "FEC_total_sources_recovered_with_fec")
            der_after_fec = _find_scalar(ns_scalars, "LoRa_NS_DER_after_FEC")
            ns_der = _find_scalar(ns_scalars, "LoRa_NS_DER")

            # Sum sentPackets across all loRaNodes[*].app[0]
            mac_sent = 0
            n_devices = 0
            for s in scalars:
                mod = s.get("module", "")
                name = s.get("name", "")
                if "loRaNodes[" in mod and "app[0]" in mod and name == "sentPackets":
                    mac_sent += int(s.get("value", 0))
                    n_devices += 1

            # mac_received: unique packets at networkServer (before FEC recovery).
            # Use uniqueReceivedPackets scalar (deduped at NS); fall back to
            # ns_der * mac_sent; last resort: totalReceivedPackets (overcounts
            # in multi-GW).
            if unique_received is not None:
                mac_received = int(unique_received)
            elif ns_der is not None and mac_sent > 0:
                mac_received = int(round(ns_der * mac_sent))
            else:
                mac_received = int(total_received) if total_received is not None else 0

            if mac_sent == 0:
                # No useful data
                return None

            row = {
                "nDevices": n_devices if n_devices > 0 else None,
                "nGateways": ngw,
                "simHours": sim_hours,
                "perMax": per_max,
                "fec": fec,
                "mac_sent": mac_sent,
                "mac_received": mac_received,
                "fec_recovered": int(fec_recovered) if fec_recovered is not None else 0,
                "der_after_fec": der_after_fec,
                "ns_der": ns_der,
                "source_file": path.name,
            }

            return row  # One row per file (one run per scalar JSON)

        return None

    def summary(self) -> dict:
        """Summary stats for the loaded data."""
        if self._df is None or self._df.empty:
            return {}
        df = self._df
        return {
            "rows": len(df),
            "devices": sorted(df["nDevices"].dropna().unique().tolist()) if "nDevices" in df.columns else [],
            "gateways": sorted(df["nGateways"].dropna().unique().tolist()) if "nGateways" in df.columns else [],
            "simHours": sorted(df["simHours"].dropna().unique().tolist()) if "simHours" in df.columns else [],
            "perMax": sorted(df["perMax"].dropna().unique().tolist()) if "perMax" in df.columns else [],
            "fec_modes": df["fec"].unique().tolist() if "fec" in df.columns else [],
        }


# =============================================================================
# Helpers
# =============================================================================

def _safe_int(val) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _safe_float(val) -> Optional[float]:
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _find_scalar(scalars: List[Dict], name: str) -> Optional[float]:
    """Find a scalar value by exact name."""
    for s in scalars:
        if s.get("name") == name:
            try:
                return float(s["value"])
            except (TypeError, ValueError, KeyError):
                pass
    return None
