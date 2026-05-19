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

        # source_sent = SOURCE frames sent (application payloads), excluding
        # CODED redundancy. Prefer the exact FEC_gf256_source_sent scalar
        # written by NetworkServerApp::finish(); fall back to a legacy
        # estimate only for old result files that lack it. The encoder sends
        # 1 CODED per (fecRedundancy-1) SOURCE, so the SOURCE fraction is
        # (R-1)/R, independent of the sliding-window size. (The previous
        # mac_sent*fw/(fw+fr) formula was wrong: with R=2 it gave ~0.94
        # instead of the correct 0.5.)
        def _compute_source_sent(r):
            ss = r.get("fec_gf256_source_sent")
            if r["fec"] and ss is not None and ss > 0:
                return int(ss)
            fr = r.get("fecRedundancy")
            if r["fec"] and fr and fr > 0:
                return int(round(r["mac_sent"] * max(fr - 1, 0) / fr))
            return r["mac_sent"]

        df["source_sent"] = df.apply(_compute_source_sent, axis=1)

        # der_extr: unique source payloads delivered (directly received OR
        # FEC-reconstructed) / source payloads sent. This is computed in the
        # simulator (NetworkServerApp::finish, the LoRa_NS_DER_after_FEC*
        # scalars) with the same definition ns-3's adropt.cc uses
        #   der_extr = fec_recovered / source_sent
        # so the loader trusts the C++ scalar instead of recomputing. The
        # previous (mac_received + fec_recovered)/denom formula double-counted
        # every directly-received source (counted in mac_received AND in
        # fec_recovered) and credited received CODED frames.
        def _compute_der_extr(r):
            if r["mac_sent"] <= 0:
                return 0.0
            if not r["fec"]:
                return r["mac_received"] / r["mac_sent"]
            # FEC active: use the simulator's corrected DER scalar. Prefer
            # the GF(256) decoder result; fall back to the logicalGeneration
            # model; last resort, recompute with the correct (non
            # double-counting) definition.
            for key in ("der_after_fec_gf256", "der_after_fec"):
                v = r.get(key)
                if v is not None and not pd.isna(v):
                    return min(1.0, float(v))
            denom = r.get("source_sent") or r["mac_sent"]
            if denom <= 0:
                denom = r["mac_sent"]
            return min(1.0, r.get("fec_recovered", 0) / denom)

        df["der_extr"] = df.apply(_compute_der_extr, axis=1).clip(0, 1)

        df["der_err"] = 1.0 - df["der_extr"]

        # Normalise types
        for col in ("nDevices", "nGateways", "mac_sent", "mac_received", "fec_recovered",
                    "source_sent", "fec_gf256_source_sent", "fecWindow", "fecRedundancy"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

        for col in ("simHours", "perMax", "plr", "der_extr", "der_err", "der_after_fec", "der_after_fec_gf256"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        if "fec" in df.columns:
            df["fec"] = df["fec"].astype(bool)

        # Canonical adr_type column: short lowercase label (T4)
        _adr_map = {"adropt": "adropt", "adrttn": "adrttn", "adr_ttn": "adrttn", "max": "adrttn"}
        if "adrMethod" in df.columns:
            mapped = (
                df["adrMethod"]
                .astype(str)
                .str.replace('"', '', regex=False)
                .str.strip()
                .str.lower()
                .map(_adr_map)
            )
            unmapped = df.loc[mapped.isna() & df["adrMethod"].notna(), "adrMethod"].unique()
            if len(unmapped):
                print(f"[adropt_loader] WARNING: unmapped adr_type values defaulting to 'adropt': {unmapped.tolist()}")
            df["adr_type"] = mapped.fillna("adropt")
        else:
            df["adr_type"] = "adropt"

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
            snr_db = _safe_float(itervars.get("snrDb"))
            fec_str = itervars.get("fec", "false").lower()
            fec = fec_str in ("true", "1")
            adr_method = str(itervars.get("adrMethod", "ADRopt")).strip()

            # Extract FEC parameters from config entries (A6)
            config_entries = run_data.get("config", {})
            fec_window = None
            fec_redundancy = None
            if isinstance(config_entries, dict):
                for ck, cv in config_entries.items():
                    if ck.endswith(".fecWindowSize"):
                        fec_window = _safe_int(str(cv).strip().rstrip("Bb"))
                    elif ck.endswith(".fecRedundancy") and "Ratio" not in ck:
                        fec_redundancy = _safe_int(str(cv).strip())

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

            # GF(256) FEC scalars — prefer over logicalGeneration when available
            fec_gf256_recovered = _find_scalar(ns_scalars, "FEC_gf256_total_recovered")
            if fec_gf256_recovered is not None and fec_gf256_recovered > 0:
                fec_recovered = fec_gf256_recovered

            # GF(256) DER scalar (T12) and the real source-sent denominator
            # (SOURCE frames only, excluding CODED redundancy) written by
            # NetworkServerApp::finish(). Both are the corrected definitions
            # matching ns-3's adropt.cc.
            der_after_fec_gf256 = _find_scalar(ns_scalars, "LoRa_NS_DER_after_FEC_gf256")
            fec_gf256_source_sent = _find_scalar(ns_scalars, "FEC_gf256_source_sent")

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
                "snrDb": snr_db,
                "fec": fec,
                "adrMethod": adr_method,
                "mac_sent": mac_sent,
                "mac_received": mac_received,
                "fec_recovered": int(fec_recovered) if fec_recovered is not None else 0,
                "fecWindow": fec_window,
                "fecRedundancy": fec_redundancy,
                "der_after_fec": der_after_fec,
                "der_after_fec_gf256": der_after_fec_gf256,
                "fec_gf256_source_sent": fec_gf256_source_sent,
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
