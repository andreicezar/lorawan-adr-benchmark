"""
lora_analysis/phy/flora/loaders/collision_loader.py

Loader for COLLISION scenario: 2 End Devices → 1 Gateway.

Goals:
- Enforce layered metrics:
  * phy_* from GW radio receiver counters (collisions, below sensitivity)
  * mac_* from GW/packet forwarder (passed up, drops) when available
  * ns_* from Network Server (numReceivedFromNode i)
  * app_* from end-device apps (sentPackets)
- Produce a DataFrame compatible with the ns-3 analysis plot set and naming.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
import math
import re

import numpy as np
import pandas as pd

from ..config import (
    DEFAULT_SENT_PACKETS,
    CAPTURE_THRESHOLD_DB,
    PATH_LOSS_EXPONENT,
    REFERENCE_DISTANCE_M,
    REFERENCE_PATH_LOSS_DB,
)
from .common import (
    discover_files,
    group_by_run,
    load_and_normalize,
    find_scalar_value,
    ns_received_by_rssi,
    FileMeta,
    RunFiles,
)

# ---------------------------------------------------------------------------
# Regex helpers for scalar extraction
# ---------------------------------------------------------------------------

_RE_NS_NODE = re.compile(r"^numReceivedFromNode\s+(\d+)$", re.IGNORECASE)

# PHY counters (GW radio receiver)
_PHY_MODULE_HINTS = [
    r"\.loRaGW\[0\].*radio\.receiver",
    r"\.loRaGW\[0\].*radioReceiver",
]
_MAC_MODULE_HINTS = [
    r"\.loRaGW\[0\].*packetForwarder",
    r"\.loRaGW\[0\].*mac",
]

PHY_COLLISION_NAMES = [
    "numCollisions",
    "LoRaReceptionCollision:count",
    "LoRaReceptionCollision",
]

PHY_BELOW_SENS_NAMES = [
    "rcvBelowSensitivity",
    "LoRaReceptionBelowSensitivity:count",
    "LoRaReceptionBelowSensitivity",
]

MAC_PASSED_UP_NAMES = [
    "passedUpPk:count",
    "passedUpPk",
    "passedUpPkCount",
]

# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _pick_first_present(entries: List[Dict[str, Any]],
                        names: List[str],
                        module_hints: List[str]) -> float:
    """Try to find a scalar value matching any (name, module_hint) combination."""
    for mh in module_hints:
        for n in names:
            v = find_scalar_value(entries, scalar_name=n, module_regex=mh)
            if v is not None:
                return float(v)
    # If module matching fails, fall back to any module
    for n in names:
        v = find_scalar_value(entries, scalar_name=n)
        if v is not None:
            return float(v)
    return float("nan")


def _extract_app_sent_per_node(entries: List[Dict[str, Any]], node_idx: int) -> Optional[int]:
    # Prefer exact module match: loRaNodes[i].app[0]
    pat = rf"\.loRaNodes\[{node_idx}\]\.app\[0\]"
    v = find_scalar_value(entries, scalar_name="sentPackets", module_regex=pat)
    if v is None:
        # Common fallback counters
        v = find_scalar_value(entries, scalar_name="LoRa_AppPacketSent:count", module_regex=pat)
    if v is None:
        # FLoRa 0.8 / AFLoRa: the app is loRaNodes[i].SimpleLoRaApp
        v = find_scalar_value(entries, scalar_name="sentPackets", module_regex=rf"\.loRaNodes\[{node_idx}\]\.")
    if v is None:
        return None
    try:
        return int(float(v))
    except Exception:
        return None


def _extract_ns_received_per_node(entries: List[Dict[str, Any]], node_idx: int) -> Optional[int]:
    # Look for 'numReceivedFromNode X' under networkServer.app[0]
    pat = r"\.networkServer\.app\[0\]"
    for e in entries:
        name = str(e.get("name", "")).strip()
        mod = str(e.get("module", ""))
        if not re.search(pat, mod):
            continue
        m = _RE_NS_NODE.match(name)
        if m and int(m.group(1)) == int(node_idx):
            try:
                return int(float(e.get("value", 0)))
            except Exception:
                return None
    return None


def _classify_outcome(sent1: int, sent2: int, recv1: int, recv2: int) -> str:
    """
    Outcome labels aligned with ns-3 plots.
    Use ED1_WIN/ED2_WIN so the outcome heatmap mapping works.
    """
    if sent1 <= 0 or sent2 <= 0:
        return "UNKNOWN"
    if recv1 >= sent1 and recv2 >= sent2:
        return "BOTH_OK"
    if recv1 == 0 and recv2 == 0:
        return "BOTH_LOST"
    if recv1 > 0 and recv2 == 0:
        return "ED1_WIN"
    if recv2 > 0 and recv1 == 0:
        return "ED2_WIN"
    return "PARTIAL"


def _delta_rssi_predicted(d1: float, d2: float, gamma: float, tp1: float = 0.0, tp2: float = 0.0) -> float:
    """Predicted ΔRSSI = RSSI1 - RSSI2 for log-distance model (in dB)."""
    if d1 <= 0 or d2 <= 0:
        return float("nan")
    return (tp1 - tp2) + 10.0 * gamma * math.log10(d2 / d1)


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

class CollisionLoader:
    """Loader for collision scenario data from a FLoRa JSON export folder."""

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
        ed2_config = ed2_config or {"distance": 3000.0, "sf": None, "tp": None}
        d2 = float(ed2_config.get("distance", 3000.0))
        gamma = float((pathloss_kwargs or {}).get("gamma", PATH_LOSS_EXPONENT))

        files = discover_files(self.input_path, recursive=self.recursive)
        runs = group_by_run(files)

        # Filter runs
        filtered: Dict[str, RunFiles] = {}
        for k, rf in runs.items():
            if rf.scalars is None:
                continue
            if rf.meta is None:
                continue
            m = rf.meta
            if model_filter and m.model != model_filter:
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

        self._models = sorted({rf.meta.model for rf in filtered.values() if rf.meta})

        rows: List[Dict[str, Any]] = []

        # Determine all NS node indices present (for stable columns)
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
                    m = _RE_NS_NODE.match(name)
                    if m:
                        all_nodes.add(int(m.group(1)))

        all_nodes = sorted(all_nodes)

        for rf in filtered.values():
            meta = rf.meta
            d1 = float(meta.distance_m)
            sf = int(meta.sf)
            tp1 = float(meta.tp)
            tp2 = float(ed2_config.get("tp", tp1) if ed2_config.get("tp", None) is not None else tp1)

            scalars = load_and_normalize(rf.scalars)

            # Per-node sent/received (NS + app). Without any 'numReceivedFromNode' scalar (FLoRa
            # 0.8 / AFLoRa never record it; FLoRa 1.x omits it when nothing arrived) the
            # server's per-device sequence-number vectors give the count, each assigned to the
            # device whose predicted RSSI matches (both devices transmit at the same moments).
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

            # Default ED1/ED2 mapping (as confirmed by user)
            sent1 = sent_by_node.get(0, self.sent_packets_default)
            sent2 = sent_by_node.get(1, self.sent_packets_default)
            recv1 = recv_by_node.get(0, 0)
            recv2 = recv_by_node.get(1, 0)

            sent_total = int(sent1 + sent2)
            recv_total = int(recv1 + recv2)

            # With NbTrans/FEC, numReceivedFromNode counts physical receptions
            # (including retransmissions and coded frames) → can exceed sent.
            # Clamp DER to [0,1] for consistency with ns3 analysis.
            recv_for_der = min(recv_total, sent_total)
            der = (recv_for_der / sent_total) if sent_total > 0 else 0.0

            # Layered PHY/MAC counters (best effort)
            phy_num_collisions = _pick_first_present(scalars, PHY_COLLISION_NAMES, _PHY_MODULE_HINTS)
            phy_below_sens = _pick_first_present(scalars, PHY_BELOW_SENS_NAMES, _PHY_MODULE_HINTS)
            mac_passed_up = _pick_first_present(scalars, MAC_PASSED_UP_NAMES, _MAC_MODULE_HINTS)

            # Build row
            row: Dict[str, Any] = {
                "model": meta.model,
                "d1": d1,
                "d2": d2,
                "sf": sf,
                "tp": int(tp1),
                # layered (explicit)
                "phy_num_collisions": phy_num_collisions,
                "phy_rcv_below_sensitivity": phy_below_sens,
                "mac_passed_up": mac_passed_up,
                # ns3-compat aggregate columns
                "sent": sent_total,
                "received": recv_total,
                "der": der,
                # collision decomposition (best-effort mapping)
                "collisions_interfered": (0.0 if np.isnan(phy_num_collisions) else float(phy_num_collisions)),
                "collisions_no_rx": (0.0 if np.isnan(phy_below_sens) else float(phy_below_sens)),
            }

            # Add all per-node columns (auto-protection for more nodes)
            for n in all_nodes:
                row[f"app_sent_node_{n}"] = sent_by_node.get(n, self.sent_packets_default)
                row[f"ns_num_received_from_node_{n}"] = recv_by_node.get(n, 0)

            # Theoretical ΔRSSI based on distances (+ optional TP difference)
            row["distance_ratio"] = (d2 / d1) if d1 > 0 else float("nan")
            row["delta_rssi_predicted"] = _delta_rssi_predicted(d1=d1, d2=d2, gamma=gamma, tp1=tp1, tp2=tp2)
            row["delta_rssi"] = row["delta_rssi_predicted"]  # keep ns3 naming
            row["outcome"] = _classify_outcome(sent1, sent2, recv1, recv2)

            rows.append(row)

        df = pd.DataFrame(rows)
        df = df.sort_values(["model", "sf", "tp", "d1"]).reset_index(drop=True)

        self._df = df
        self._summary = {
            "runs": len(df),
            "models": self._models,
            "ed2_distance": d2,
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
        """Return a summary dict.

        Other loaders expose `summary()` as a method (not a property). Keeping
        the same interface avoids TypeError: 'dict' object is not callable when
        callers do `loader.summary()`.
        """
        return self._summary
