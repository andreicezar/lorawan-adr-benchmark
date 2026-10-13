"""
Loader for per-frame log CSVs produced by adropt.cc --frameLogFile.

Expected CSV columns:
  time_s, deviceId, sf, txPower_dBm, received, nGwReceived, nGwTotal, outcome_detail
"""

from pathlib import Path
from typing import Optional
import pandas as pd


class FrameLogLoader:
    """
    Loads and merges all per-frame log CSVs from a run directory.

    Looks for:
      <input>/frame_logs/*_frames.csv
    """

    REQUIRED_COLUMNS = {"time_s", "deviceId", "sf", "txPower_dBm", "received"}

    def __init__(self, input_path: Path):
        self.input_path = Path(input_path)
        self._df: Optional[pd.DataFrame] = None

    def load(self) -> pd.DataFrame:
        frames_dir = self.input_path / "frame_logs"
        frames = []

        if frames_dir.is_dir():
            for f in sorted(frames_dir.glob("*_frames.csv")):
                try:
                    df = pd.read_csv(f)
                    if df.empty:
                        continue
                    # Tag with source filename for parameter extraction
                    df["_source"] = f.stem
                    frames.append(df)
                except Exception as e:
                    print(f"[frame_log_loader] Could not read {f.name}: {e}")

        if not frames:
            print("[frame_log_loader] No frame log files found.")
            return pd.DataFrame()

        combined = pd.concat(frames, ignore_index=True)

        missing = self.REQUIRED_COLUMNS - set(combined.columns)
        if missing:
            print(f"[frame_log_loader] Warning: missing columns: {missing}")

        # Normalise types
        for col in ("deviceId", "sf", "received", "nGwReceived", "nGwTotal"):
            if col in combined.columns:
                combined[col] = pd.to_numeric(combined[col], errors="coerce").astype("Int64")

        for col in ("time_s", "txPower_dBm"):
            if col in combined.columns:
                combined[col] = pd.to_numeric(combined[col], errors="coerce")

        # Extract parameters from filename pattern:
        # adropt_gw{NGW}_h{SIM_H}_per{PMAX}_fec|nofec_tp{TXP}_frames
        if "_source" in combined.columns:
            combined["nGateways"] = combined["_source"].str.extract(r"gw(\d+)").astype("Int64")
            combined["simHours"] = combined["_source"].str.extract(r"_h(\d+)_").astype("Int64")
            combined["fec"] = combined["_source"].str.contains("_fec_")
            tp_match = combined["_source"].str.extract(r"_tp(\d+)")
            if not tp_match.isna().all().all():
                combined["initialTP"] = tp_match.astype("Int64")

        self._df = combined
        return combined

    def summary(self) -> dict:
        if self._df is None or self._df.empty:
            return {}
        df = self._df
        return {
            "total_frames": len(df),
            "devices": int(df["deviceId"].nunique()) if "deviceId" in df.columns else 0,
            "sf_values": sorted(df["sf"].dropna().unique().tolist()) if "sf" in df.columns else [],
            "txPower_values": sorted(df["txPower_dBm"].dropna().unique().tolist()) if "txPower_dBm" in df.columns else [],
        }
