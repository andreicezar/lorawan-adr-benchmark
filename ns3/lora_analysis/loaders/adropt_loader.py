"""
Loader for ADRopt scenario.

Expected CSV columns (written by scratch/adropt/adropt.cc):
  nDevices, nGateways, distance_m, initialSF, initialTP, simTime_s,
  fadingModel, rayleighDopplerHz, rayleighOscillators, adrType,
  fec, fecRedundancy, fecWindow, perMax, historyRange,
  mac_sent, mac_received, plr, der_extr, der_err, fec_recovered
"""

import re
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

        # 1. Per-run CSVs under summaries/ (preferred source: the repeat index
        #    is encoded in the filename suffix "_rN", e.g. adr_snr0p0_gw1_fec_r3.csv;
        #    no suffix means repeat 0). The CSV rows themselves carry no repeat
        #    column, so loading any other source alongside these would make
        #    independent repeats indistinguishable from double-loaded rows.
        summaries_dir = self.input_path / "summaries"
        if summaries_dir.is_dir():
            for f in sorted(summaries_dir.glob("*.csv")):
                try:
                    df = pd.read_csv(f)
                except Exception as e:
                    print(f"[adropt_loader] Could not read {f.name}: {e}")
                    continue
                if df.empty:
                    continue
                m = re.search(r"_r(\d+)$", f.stem)
                df["rep"] = int(m.group(1)) if m else 0
                frames.append(df)

        if frames:
            combined = pd.concat(frames, ignore_index=True)
            # Pre-fix sweep runs (e.g. run_snr_20260608_163622) had an rngRun
            # off-by-one that made repeat 1 re-run repeat 0's RNG stream, so a
            # rep-1 row identical to its config's rep-0 row is a re-run, not an
            # independent sample. Drop only those; never collapse repeats that
            # merely coincide (saturated SNR zones produce legitimately
            # identical rows across independent repeats).
            data_cols = [c for c in combined.columns if c != "rep"]
            keys = combined[data_cols].astype(str).agg("|".join, axis=1)
            rep0_keys = set(keys[combined["rep"] == 0])
            rng_bug_mask = combined["rep"].eq(1) & keys.isin(rep0_keys)
            if rng_bug_mask.any():
                print(
                    f"[adropt_loader] Dropped {int(rng_bug_mask.sum())} rep-1 rows "
                    "identical to their rep-0 row (known rngRun off-by-one in "
                    "pre-fix sweep runs; such repeats are re-runs, not samples)"
                )
                combined = combined[~rng_bug_mask].reset_index(drop=True)
        else:
            # 2. Fallback: merged aggregate files (no repeat info available).
            for agg_name in ("adropt_summary.csv", "snr_sweep.csv", "ttn_sweep.csv"):
                agg = self.input_path / agg_name
                if agg.exists():
                    try:
                        df = pd.read_csv(agg)
                        if not df.empty:
                            frames.append(df)
                    except Exception as e:
                        print(f"[adropt_loader] Could not read {agg.name}: {e}")

            if not frames:
                print("[adropt_loader] No data files found.")
                return pd.DataFrame()

            combined = pd.concat(frames, ignore_index=True)
            # Multiple aggregate files may contain overlapping rows; without a
            # repeat column exact-duplicate rows are indistinguishable from
            # double-loads, so dedupe (this can also collapse identical
            # independent repeats — per-run summaries/ avoid that).
            n_before = len(combined)
            combined = combined.drop_duplicates()
            if len(combined) < n_before:
                print(
                    f"[adropt_loader] WARNING: dropped {n_before - len(combined)} "
                    "duplicate rows from aggregate files (no repeat column; may "
                    "include identical independent repeats)"
                )

        # Backward compatibility: older ADRopt runs used a single ambiguous "der" column.
        if "der_extr" not in combined.columns and "der" in combined.columns:
            combined = combined.rename(columns={"der": "der_extr"})
        if "der_err" not in combined.columns and "der_extr" in combined.columns:
            combined["der_err"] = 1.0 - pd.to_numeric(combined["der_extr"], errors="coerce")

        # der_extr / der_err / source_sent are computed in the simulator
        # (scratch/adropt/adropt.cc) with the correct definition:
        #   FEC rows:  der_extr = fec_recovered / source_sent
        #              where fec_recovered = unique source payloads resolved
        #              by the decoder (direct receptions + FEC-decoded), and
        #              source_sent = source payloads generated by the encoder
        #              (excluding coded overhead).
        #   non-FEC:   der_extr = mac_received / mac_sent
        # The loader must NOT recompute these. The previous implementation
        # overwrote the correct C++ der_extr with
        #   (mac_received + fec_recovered) / source_sent
        # which double-counts every directly-received source (already in
        # mac_received AND in fec_recovered) and replaced the real
        # source_sent with a mac_sent*fw/(fw+fr) estimate that does not
        # reflect the encoder's actual SOURCE/CODED cadence. Pass the
        # simulator values through unchanged.
        #
        # Only synthesise source_sent for legacy CSVs that predate the
        # source_sent column; never touch der_extr/der_err.
        if "source_sent" not in combined.columns and {
            "fecWindow", "fecRedundancy", "mac_sent", "fec"
        }.issubset(combined.columns):
            fw = pd.to_numeric(combined["fecWindow"], errors="coerce")
            fr = pd.to_numeric(combined["fecRedundancy"], errors="coerce")
            ms = pd.to_numeric(combined["mac_sent"], errors="coerce")
            fec_mask = combined["fec"].astype(str).str.lower().isin(("true", "1"))
            combined["source_sent"] = ms  # default: same as mac_sent
            valid = fec_mask & (fw > 0) & (fr > 0)
            # Legacy estimate only: 1 CODED per (fecRedundancy-1) SOURCE, so
            # the SOURCE fraction is (fr-1)/fr, independent of the window.
            combined.loc[valid, "source_sent"] = (
                ms[valid] * (fr[valid] - 1).clip(lower=0) / fr[valid]
            ).round().astype("Int64")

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
