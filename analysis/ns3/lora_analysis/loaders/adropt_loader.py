"""
Loader for ADRopt scenario.

Expected CSV columns (written by scratch/adropt/adropt.cc):
  nDevices, nGateways, distance_m, initialSF, initialTP, simTime_s,
  fadingModel, rayleighDopplerHz, rayleighOscillators, adrType,
  fec, fecRedundancy, fecWindow, perMax, historyRange,
  mac_sent, mac_received, plr, der_extr, der_err, fec_recovered
"""

from pathlib import Path
from typing import List, Optional
import pandas as pd


class AdroptLoader:
    """
    Loader for the ADRopt scenario.

    Each per-run CSV has one data row.  The loader collects all of them
    (from <input>/summaries/*.csv and the aggregate adropt_summary.csv)
    and returns a single tidy DataFrame.
    """

    REQUIRED_COLUMNS = {
        "nDevices", "nGateways", "mac_sent", "mac_received", "plr", "der_extr", "der_err",
    }

    def __init__(self, input_path: Path):
        self.input_path = Path(input_path)
        self._df: Optional[pd.DataFrame] = None

    # ------------------------------------------------------------------
    def load(self) -> pd.DataFrame:
        frames: List[pd.DataFrame] = []

        # 1. Merged aggregate file (preferred when present)
        for agg_name in ("adropt_summary.csv", "ttn_sweep.csv"):
            agg = self.input_path / agg_name
            if agg.exists():
                try:
                    df = pd.read_csv(agg)
                    if not df.empty:
                        frames.append(df)
                except Exception as e:
                    print(f"[adropt_loader] Could not read {agg.name}: {e}")

        # 2. Individual per-run CSVs under summaries/
        summaries_dir = self.input_path / "summaries"
        if summaries_dir.is_dir():
            for f in sorted(summaries_dir.glob("*.csv")):
                try:
                    df = pd.read_csv(f)
                    if df.empty:
                        continue
                    frames.append(df)
                except Exception as e:
                    print(f"[adropt_loader] Could not read {f.name}: {e}")

        if not frames:
            print("[adropt_loader] No data files found.")
            return pd.DataFrame()

        combined = pd.concat(frames, ignore_index=True)

        # Drop duplicates that may arise when both aggregate + per-run exist
        combined = combined.drop_duplicates()

        # Backward compatibility: older ADRopt runs used a single ambiguous "der" column.
        if "der_extr" not in combined.columns and "der" in combined.columns:
            combined = combined.rename(columns={"der": "der_extr"})
        if "der_err" not in combined.columns and "der_extr" in combined.columns:
            combined["der_err"] = 1.0 - pd.to_numeric(combined["der_extr"], errors="coerce")

        # Compute source_sent: application-layer packets before FEC encoding (A6).
        # source_sent = mac_sent * fecWindow / (fecWindow + fecRedundancy)
        if {"fecWindow", "fecRedundancy", "mac_sent", "fec"}.issubset(combined.columns):
            fw = pd.to_numeric(combined["fecWindow"], errors="coerce")
            fr = pd.to_numeric(combined["fecRedundancy"], errors="coerce")
            ms = pd.to_numeric(combined["mac_sent"], errors="coerce")
            fec_mask = combined["fec"].astype(str).str.lower().isin(("true", "1"))
            combined["source_sent"] = ms  # default: same as mac_sent
            valid = fec_mask & (fw > 0) & (fr > 0)
            combined.loc[valid, "source_sent"] = (
                ms[valid] * fw[valid] / (fw[valid] + fr[valid])
            ).apply(lambda x: int(round(x)))

            # Recompute FEC-adjusted der_extr with correct denominator (A4)
            fec_active = valid & (pd.to_numeric(combined.get("fec_recovered", 0), errors="coerce") > 0)
            if fec_active.any():
                recv = pd.to_numeric(combined["mac_received"], errors="coerce")
                frec = pd.to_numeric(combined["fec_recovered"], errors="coerce").fillna(0)
                ss = pd.to_numeric(combined["source_sent"], errors="coerce")
                combined.loc[fec_active, "der_extr"] = (
                    (recv[fec_active] + frec[fec_active]) / ss[fec_active]
                ).clip(0, 1)
                combined["der_err"] = 1.0 - combined["der_extr"]

        missing = self.REQUIRED_COLUMNS - set(combined.columns)
        if missing:
            print(f"[adropt_loader] Warning: missing expected columns: {missing}")

        # Normalise types
        for col in ("nDevices", "nGateways", "fecRedundancy", "fecWindow",
                    "historyRange", "mac_sent", "mac_received", "fec_recovered",
                    "source_sent"):
            if col in combined.columns:
                combined[col] = pd.to_numeric(combined[col], errors="coerce").astype("Int64")

        for col in ("distance_m", "simTime_s", "perMax", "plr", "der_extr", "der_err"):
            if col in combined.columns:
                combined[col] = pd.to_numeric(combined[col], errors="coerce")

        if "fec" in combined.columns:
            combined["fec"] = combined["fec"].astype(str).str.lower().map(
                {"true": True, "false": False, "1": True, "0": False}
            ).fillna(False)

        # Normalise adrType: default to ADRopt if column missing (legacy data)
        if "adrType" not in combined.columns:
            combined["adrType"] = "ns3::AdrOptComponent"
        else:
            combined["adrType"] = combined["adrType"].astype(str).str.strip()

        # Canonical adr_type column: short lowercase label used across both simulators (T4)
        _adr_map = {
            "ns3::adroptcomponent": "adropt",
            "ns3::adrcomponent": "adrttn",
            "ns3::adrttncomponent": "adrttn",
            "adropt": "adropt",
            "adrttn": "adrttn",
        }
        mapped = (
            combined["adrType"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map(_adr_map)
        )
        unmapped = combined.loc[mapped.isna() & combined["adrType"].notna(), "adrType"].unique()
        if len(unmapped):
            print(f"[adropt_loader] WARNING: unmapped adr_type values defaulting to 'adropt': {unmapped.tolist()}")
        combined["adr_type"] = mapped.fillna("adropt")

        self._df = combined
        return combined

    # ------------------------------------------------------------------
    def summary(self) -> dict:
        if self._df is None or self._df.empty:
            return {}
        df = self._df
        return {
            "rows": len(df),
            "devices": sorted(df["nDevices"].dropna().unique().tolist()) if "nDevices" in df.columns else [],
            "gateways": sorted(df["nGateways"].dropna().unique().tolist()) if "nGateways" in df.columns else [],
            "fec_modes": df["fec"].unique().tolist() if "fec" in df.columns else [],
        }
