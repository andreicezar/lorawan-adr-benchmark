"""
lora_analysis/phy/flora/loaders/capture_loader.py

Capture scenario loader (2 EDs -> 1 GW).

Design intent (ns-3 parity):
- ED2 is fixed ("anchor" node): (d2, sf2, tp2)
- ED1 is swept: (d1, sf1, tp1) encoded in the filename metadata.
- Metrics MUST be aggregated consistently:
    sent_total = sent1 + sent2
    received_total = recv1 + recv2  (NetworkServer per-node counters)
    der = received_total / sent_total
- Dominance is defined by the SIGN of ΔRSSI (ED1 vs ED2), not by a threshold.
  The capture threshold is used only to define "capture zone" vs "tie zone".

This loader is robust to folder naming differences:
- It accepts runs whose scalar filename or parent directory contains "capture".
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import (DEFAULT_SENT_PACKETS, PATH_LOSS_EXPONENT, CAPTURE_THRESHOLD_DB,
                      REFERENCE_DISTANCE_M, REFERENCE_PATH_LOSS_DB)
from .common import (
    discover_files,
    group_by_run,
    load_and_normalize,
    find_scalar_value,
    ns_received_by_rssi,
    FileMeta,
    RunFiles,
    normalize_model_name,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_RE_NS_NODE = re.compile(r"(?:numberOfReceivedPacketsFromNode|numReceivedFromNode\s*)(\d+)$")


def _extract_app_sent_per_node(entries: List[Dict[str, Any]], node_idx: int) -> Optional[int]:
    """Return end-device app sentPackets for a specific node index (best-effort)."""
    pat = rf"\.loRaNodes\[{int(node_idx)}\]\.app\[\d+\]"
    v = find_scalar_value(entries, scalar_name="sentPackets", module_regex=pat)
    if v is None:
        # fallback: any module with loRaNodes[node]
        pat2 = rf"\.loRaNodes\[{int(node_idx)}\]\."
        v = find_scalar_value(entries, scalar_name="sentPackets", module_regex=pat2)
    return int(v) if v is not None else None


def _extract_ns_received_per_node(entries: List[Dict[str, Any]], node_idx: int) -> Optional[int]:
    """Return NetworkServer numReceivedFromNode X for node index (best-effort)."""
    # Most accurate: NS app[0] in module
    pat = r"\.networkServer\.app\[0\]"
    # FLoRa uses "numReceivedFromNode 0" (with space), not "numberOfReceivedPacketsFromNode0"
    name = f"numReceivedFromNode {int(node_idx)}"
    v = find_scalar_value(entries, scalar_name=name, module_regex=pat)
    if v is None:
        # fallback: anywhere
        v = find_scalar_value(entries, scalar_name=name)
    if v is None:
        # Also try the ns-3 naming convention (without space)
        name_alt = f"numberOfReceivedPacketsFromNode{int(node_idx)}"
        v = find_scalar_value(entries, scalar_name=name_alt, module_regex=pat)
        if v is None:
            v = find_scalar_value(entries, scalar_name=name_alt)
    return int(v) if v is not None else None


def _delta_rssi_predicted(d1: float, d2: float, gamma: float, tp1: float = 0.0, tp2: float = 0.0) -> float:
    """Predicted ΔRSSI = RSSI1 - RSSI2 for log-distance model (in dB)."""
    if d1 <= 0 or d2 <= 0:
        return float("nan")
    return (tp1 - tp2) + 10.0 * gamma * math.log10(d2 / d1)


def _classify_outcome(
    same_sf: bool,
    delta_rssi: float,
    sent1: int,
    sent2: int,
    recv1: int,
    recv2: int,
    threshold_db: float = CAPTURE_THRESHOLD_DB,
) -> str:
    """
    Unified outcome labels (ns-3 compatible).

    Labels:
      - BOTH_OK: both EDs received all packets
      - BOTH_LOST: neither ED received anything (outside tie zone)
      - COLLISION: neither received, same-SF tie zone (|ΔRSSI| < threshold)
      - ED1_WIN: ED1 received, ED2 didn't
      - ED2_WIN: ED2 received, ED1 didn't
      - PARTIAL: mixed / ambiguous
    """
    # Normalize "success" as >=90% received per node (robust for long runs)
    ok1 = (sent1 > 0 and recv1 >= 0.9 * sent1)
    ok2 = (sent2 > 0 and recv2 >= 0.9 * sent2)

    if same_sf:
        if recv1 == 0 and recv2 == 0:
            return "COLLISION" if abs(delta_rssi) < threshold_db else "BOTH_LOST"
        if ok1 and not ok2:
            return "ED1_WIN"
        if ok2 and not ok1:
            return "ED2_WIN"
        if ok1 and ok2:
            return "BOTH_OK"
        # weaker but not zero reception
        if (recv1 > 0 and recv2 == 0):
            return "ED1_WIN" if abs(delta_rssi) >= threshold_db else "PARTIAL"
        if (recv2 > 0 and recv1 == 0):
            return "ED2_WIN" if abs(delta_rssi) >= threshold_db else "PARTIAL"
        return "PARTIAL"

    # Different SF (quasi-orthogonal)
    if ok1 and ok2:
        return "BOTH_OK"
    if ok1 and recv2 == 0:
        return "ED1_WIN"
    if ok2 and recv1 == 0:
        return "ED2_WIN"
    if recv1 == 0 and recv2 == 0:
        return "BOTH_LOST"
    return "PARTIAL"


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

class CaptureLoader:
    """Loader for capture scenario data from a FLoRa JSON export folder."""

    def __init__(self, input_path: Path, recursive: bool = True, sent_packets: int = DEFAULT_SENT_PACKETS):
        self.input_path = Path(input_path).expanduser().resolve()
        self.recursive = bool(recursive)
        self.sent_packets_default = int(sent_packets)
        self._df: Optional[pd.DataFrame] = None
        self._summary: Dict[str, Any] = {}
        self._models: List[str] = []

    def load(
        self,
        ed2_config: Optional[Dict] = None,
        model_filter: Optional[str] = None,
        sf_filter: Optional[List[int]] = None,
        tp_filter: Optional[List[int]] = None,
        pathloss_kwargs: Optional[Dict[str, float]] = None,
    ) -> pd.DataFrame:
        ed2_config = ed2_config or {"distance": 3000.0, "sf": 12, "tp": 14}
        d2 = float(ed2_config.get("distance", 3000.0))
        sf2 = int(ed2_config.get("sf", 12))
        tp2 = int(ed2_config.get("tp", 14))
        gamma = float((pathloss_kwargs or {}).get("gamma", PATH_LOSS_EXPONENT))

        files = discover_files(self.input_path, recursive=self.recursive)
        runs = group_by_run(files)

        # Filter runs to capture
        filtered: Dict[str, RunFiles] = {}
        for k, rf in runs.items():
            if rf.scalars is None or rf.meta is None:
                continue
            name_l = rf.scalars.name.lower()
            parent_l = rf.scalars.parent.name.lower()
            if ("capture" not in name_l) and ("capture" not in parent_l):
                continue

            m = rf.meta
            model_norm = normalize_model_name(m.model)
            if model_filter and normalize_model_name(model_filter) != model_norm:
                continue
            if sf_filter and m.sf not in sf_filter:
                continue
            if tp_filter and m.tp not in tp_filter:
                continue
            filtered[k] = rf

        if not filtered:
            self._df = pd.DataFrame()
            self._models = []
            self._summary = {"runs": 0}
            return self._df

        self._models = sorted({normalize_model_name(rf.meta.model) for rf in filtered.values() if rf.meta})

        # Determine all NS node indices present (stable columns)
        all_nodes = set([0, 1])
        for rf in filtered.values():
            try:
                scalars = load_and_normalize(rf.scalars)
            except Exception:
                continue
            for e in scalars:
                mod = str(e.get("module", ""))
                name = str(e.get("name", "")).strip()
                if ".networkServer.app[0]" in mod:
                    mm = _RE_NS_NODE.match(name)
                    if mm:
                        all_nodes.add(int(mm.group(1)))
        all_nodes = sorted(all_nodes)

        rows: List[Dict[str, Any]] = []

        for rf in filtered.values():
            meta = rf.meta
            d1 = float(meta.distance_m)
            sf1 = int(meta.sf)
            tp1 = int(meta.tp)

            # scalars normalized
            scalars = load_and_normalize(rf.scalars)

            # per-node sent/received. Without any 'numReceivedFromNode' scalar (FLoRa 0.8 / AFLoRa
            # never record it; FLoRa 1.x omits it when nothing arrived) the server's per-device
            # sequence-number vectors give the count, each assigned to the device whose predicted
            # RSSI matches (both devices transmit at the same moments).
            has_ns_scalars = any(_RE_NS_NODE.match(str(e.get("name", "")).strip()) for e in scalars)
            vec_recv = {}
            if not has_ns_scalars:
                pl0 = float((pathloss_kwargs or {}).get("pl_d0_db", REFERENCE_PATH_LOSS_DB))
                d0 = float((pathloss_kwargs or {}).get("d0_m", REFERENCE_DISTANCE_M))
                rx = lambda tp, d: tp - (pl0 + 10.0 * gamma * math.log10(d / d0))
                vec_recv = ns_received_by_rssi(rf.app, {0: rx(tp1, d1), 1: rx(tp2, d2)})
            sent_by_node: Dict[int, int] = {}
            recv_by_node: Dict[int, int] = {}
            for n in all_nodes:
                s = _extract_app_sent_per_node(scalars, n)
                r = _extract_ns_received_per_node(scalars, n)
                if s is None:
                    s = self.sent_packets_default
                if r is None:
                    r = vec_recv.get(n, 0)
                sent_by_node[n] = int(s)
                recv_by_node[n] = int(r)

            # ED1/ED2 mapping: node0 = ED1, node1 = ED2
            sent1 = sent_by_node.get(0, self.sent_packets_default)
            sent2 = sent_by_node.get(1, self.sent_packets_default)
            recv1 = recv_by_node.get(0, 0)
            recv2 = recv_by_node.get(1, 0)

            sent_total = int(sent1 + sent2)
            recv_total = int(recv1 + recv2)

            # Clamp: with NbTrans/FEC, numReceivedFromNode can exceed sentPackets.
            recv_for_metrics = min(recv_total, sent_total)
            der = (recv_for_metrics / sent_total) if sent_total > 0 else 0.0
            plr = 100.0 * (sent_total - recv_for_metrics) / sent_total if sent_total > 0 else 0.0

            delta_rssi = _delta_rssi_predicted(d1=d1, d2=d2, gamma=gamma, tp1=float(tp1), tp2=float(tp2))
            same_sf = (sf1 == sf2)

            row: Dict[str, Any] = {
                "model": normalize_model_name(meta.model),
                "d1": d1,
                "d2": d2,
                "sf": sf1,   # keep base plotting compatibility (ED1 sweep)
                "tp": tp1,   # keep base plotting compatibility (ED1 sweep)
                "sf1": sf1,
                "sf2": sf2,
                "tp1": tp1,
                "tp2": tp2,
                "sent": sent_total,
                "received": recv_total,
                "der": der,
                "plr": plr,
                "delta_rssi": delta_rssi,
                "same_sf": same_sf,
            }

            # Add per-node columns (useful for audits)
            for n in all_nodes:
                row[f"app_sent_node_{n}"] = sent_by_node.get(n, self.sent_packets_default)
                row[f"ns_num_received_from_node_{n}"] = recv_by_node.get(n, 0)

            row["outcome"] = _classify_outcome(
                same_sf=same_sf,
                delta_rssi=delta_rssi,
                sent1=sent1, sent2=sent2,
                recv1=recv1, recv2=recv2,
                threshold_db=CAPTURE_THRESHOLD_DB,
            )

            rows.append(row)

        df = pd.DataFrame(rows)
        df = df.sort_values(["model", "sf1", "tp1", "d1"]).reset_index(drop=True)

        self._df = df
        self._summary = {
            "runs": len(df),
            "models": self._models,
            "ed2_distance": d2,
            "ed2_sf": sf2,
            "ed2_tp": tp2,
            "gamma": gamma,
        }
        return df

    @property
    def models(self) -> List[str]:
        return self._models

    @property
    def dataframe(self) -> Optional[pd.DataFrame]:
        return self._df

    def summary(self) -> Dict[str, Any]:
        """Return a summary dict (callable, consistent with other loaders)."""
        return self._summary
