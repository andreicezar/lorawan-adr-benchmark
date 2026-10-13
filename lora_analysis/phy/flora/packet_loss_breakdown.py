#!/usr/bin/env python3
"""Packet loss breakdown for OMNeT++/FLoRa JSON exports (NS-3 compatible plots).

This script consumes the *trace vectors* JSON files produced by your exporter
(typically named "*_trace_vectors.json") and writes **exactly the same 4 plot files**
as the NS-3 `lora_analysis/packet_loss_breakdown.py`:

  - loss_breakdown_absolute.png
  - loss_breakdown_percent.png
  - loss_waterfall.png
  - loss_by_layer.png

Run:
  python3 -m lora_analysis pierderi --sim flora <json_export_folder> --out <output_dir>

Notes
-----
* The plots are designed to be visually comparable with NS-3 outputs.
* FLoRa trace vectors (currently) do not provide a capture-vs-pure-collision
  split like the NS-3 driver counters. Therefore `loss_capture` is set to 0 and
  collision-related losses are accounted in `loss_collision`.
* If you later add dedicated FLoRa traces for capture, you can map them into
  `loss_capture` below without changing the plotting.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# -----------------------------------------------------------------------------
# Vector names (trace layer)
# -----------------------------------------------------------------------------

V_ED_TX = ("trace_ed_tx_addr", "trace_ed_tx_seq")
V_ED_MAC_TX = ("trace_ed_mac_tx_addr", "trace_ed_mac_tx_seq")

V_GW_MAC_PASS_UP = ("trace_gw_mac_pass_up_addr", "trace_gw_mac_pass_up_seq")
V_PF_FORWARD = ("trace_pf_forward_addr", "trace_pf_forward_seq")
V_NS_RX = ("trace_ns_rx_addr", "trace_ns_rx_seq")
V_NS_ACCEPT = ("trace_ns_accept_addr", "trace_ns_accept_seq")

V_GW_PHY_DROP_COLLISION = (
    "trace_gw_phy_drop_collision_addr",
    "trace_gw_phy_drop_collision_seq",
)
V_GW_PHY_DROP_BELOW_SENS = (
    "trace_gw_phy_drop_below_sensitivity_addr",
    "trace_gw_phy_drop_below_sensitivity_seq",
)


# -----------------------------------------------------------------------------
# Data structures
# -----------------------------------------------------------------------------


@dataclass
class ConfigLossSummary:
    config: str

    # Core
    sent: int
    delivered: int
    lost: int
    delivered_ratio: float

    # Stage observations (unique (addr,seq) pairs)
    gw_mac_pass_up: int
    pf_forward: int
    ns_rx: int

    # Loss reasons (counts; sum should equal `lost`)
    lost_phy_collision: int
    lost_phy_below_sens: int
    lost_phy_unknown: int
    lost_gwmac_to_pf: int
    lost_pf_to_ns: int
    lost_ns_not_accept: int

    # Derived distance for plotting (meters)
    distance_m: Optional[int] = None

    def to_row(self) -> Dict[str, object]:
        return asdict(self)


# -----------------------------------------------------------------------------
# JSON parsing helpers
# -----------------------------------------------------------------------------


def _extract_vector_list(obj: object) -> List[Mapping[str, object]]:
    """Return a list of vector dict entries regardless of wrapper format."""
    if isinstance(obj, list):
        return [x for x in obj if isinstance(x, dict)]

    if isinstance(obj, dict):
        if "vectors" in obj and isinstance(obj["vectors"], list):
            return [x for x in obj["vectors"] if isinstance(x, dict)]

        # common export wrapper: {"<run>": {"vectors": [...]}}
        if len(obj) == 1:
            only_val = next(iter(obj.values()))
            if isinstance(only_val, dict) and "vectors" in only_val and isinstance(only_val["vectors"], list):
                return [x for x in only_val["vectors"] if isinstance(x, dict)]

    return []


def _safe_int_list(values: object) -> List[int]:
    if not isinstance(values, list):
        return []
    out: List[int] = []
    for v in values:
        try:
            out.append(int(v))
        except Exception:
            continue
    return out


def load_trace_vectors(path: Path) -> Mapping[Tuple[str, str], List[int]]:
    """Load trace vectors indexed by (module, name) -> list(values)."""
    with path.open("r", encoding="utf-8") as f:
        obj = json.load(f)

    entries = _extract_vector_list(obj)
    out: Dict[Tuple[str, str], List[int]] = {}
    for e in entries:
        name = e.get("name")
        module = e.get("module")
        if not isinstance(name, str) or not isinstance(module, str):
            continue
        vals = _safe_int_list(e.get("value"))
        out[(module, name)] = vals
    return out


def pairs_from(vmap: Mapping[Tuple[str, str], List[int]], addr_name: str, seq_name: str) -> Set[Tuple[int, int]]:
    """Build a set of (addr, seq) pairs across all modules containing the vector names."""
    pairs: Set[Tuple[int, int]] = set()
    for (module, name), addr_vals in vmap.items():
        if name != addr_name:
            continue
        seq_vals = vmap.get((module, seq_name), [])
        if not addr_vals or not seq_vals:
            continue
        pairs.update(zip(addr_vals, seq_vals))
    return pairs


# -----------------------------------------------------------------------------
# Distance extraction (for NS-3 style x-axis)
# -----------------------------------------------------------------------------


_RE_ED1 = re.compile(r"(?:^|[_-])ed1[_-]?(\d+(?:\.\d+)?)m", re.IGNORECASE)
_RE_D = re.compile(r"(?:^|[_-])d(\d+(?:\.\d+)?)m(?:$|[_-])", re.IGNORECASE)
_RE_DIST = re.compile(r"(?:^|[_-])dist(?:ance)?[_-]?(\d+(?:\.\d+)?)m", re.IGNORECASE)
# d1 pattern must NOT match d10000m etc. - require separator after d1 prefix
_RE_D1 = re.compile(r"(?:^|[_-])d1[_-](\d+(?:\.\d+)?)m", re.IGNORECASE)


def extract_distance_m(config: str) -> Optional[int]:
    """Try to extract the plotted distance (meters) from a config name.

    Patterns tried (in order):
      - ed1_<dist>m or ed1-<dist>m  (e.g., "ed1_2000m", "ed1-3500m")
      - d<dist>m followed by separator (e.g., "d10000m-sf10")
      - dist<dist>m or distance_<dist>m
      - d1_<dist>m or d1-<dist>m (e.g., "d1_2000m" for device 1 distance)

    Note: _RE_D is checked BEFORE _RE_D1 to avoid d1 matching the '1' in d10000m.
    """
    # Check _RE_D before _RE_D1 to avoid false matches like d10000m -> d1 + 0000m
    for rx in (_RE_ED1, _RE_D, _RE_DIST, _RE_D1):
        m = rx.search(config)
        if m:
            try:
                return int(round(float(m.group(1))))
            except Exception:
                return None
    return None


# -----------------------------------------------------------------------------
# Loss computation per configuration
# -----------------------------------------------------------------------------


def compute_loss_summary(config: str, vmap: Mapping[Tuple[str, str], List[int]]) -> Optional[ConfigLossSummary]:
    # Prefer ED_TX if present, else fall back to ED MAC TX.
    ed_tx = pairs_from(vmap, *V_ED_TX)
    if not ed_tx:
        ed_tx = pairs_from(vmap, *V_ED_MAC_TX)

    if not ed_tx:
        return None

    gw_mac_pass = pairs_from(vmap, *V_GW_MAC_PASS_UP) & ed_tx
    pf_fwd = pairs_from(vmap, *V_PF_FORWARD) & ed_tx
    ns_rx = pairs_from(vmap, *V_NS_RX) & ed_tx
    ns_accept = pairs_from(vmap, *V_NS_ACCEPT) & ed_tx

    drop_collision = pairs_from(vmap, *V_GW_PHY_DROP_COLLISION) & ed_tx
    drop_below = pairs_from(vmap, *V_GW_PHY_DROP_BELOW_SENS) & ed_tx

    delivered = len(ns_accept)
    sent = len(ed_tx)
    lost_total = sent - delivered
    delivered_ratio = 100.0 * delivered / sent if sent else 0.0

    # Classify losses per packet.
    # Priority: delivered > ns_rx > pf_fwd > gw_mac_pass > PHY drops > unknown
    lost_phy_collision = 0
    lost_phy_below = 0
    lost_phy_unknown = 0
    lost_gwmac_to_pf = 0
    lost_pf_to_ns = 0
    lost_ns_not_accept = 0

    for p in ed_tx:
        if p in ns_accept:
            continue
        if p in ns_rx:
            lost_ns_not_accept += 1
        elif p in pf_fwd:
            lost_pf_to_ns += 1
        elif p in gw_mac_pass:
            lost_gwmac_to_pf += 1
        elif p in drop_collision:
            lost_phy_collision += 1
        elif p in drop_below:
            lost_phy_below += 1
        else:
            lost_phy_unknown += 1

    classified_sum = (
        lost_phy_collision
        + lost_phy_below
        + lost_phy_unknown
        + lost_gwmac_to_pf
        + lost_pf_to_ns
        + lost_ns_not_accept
    )
    if classified_sum != lost_total:
        # Adjust unknown bucket to preserve accounting.
        lost_phy_unknown += (lost_total - classified_sum)

    return ConfigLossSummary(
        config=config,
        sent=sent,
        delivered=delivered,
        lost=lost_total,
        delivered_ratio=delivered_ratio,
        gw_mac_pass_up=len(gw_mac_pass),
        pf_forward=len(pf_fwd),
        ns_rx=len(ns_rx),
        lost_phy_collision=lost_phy_collision,
        lost_phy_below_sens=lost_phy_below,
        lost_phy_unknown=max(0, lost_phy_unknown),
        lost_gwmac_to_pf=lost_gwmac_to_pf,
        lost_pf_to_ns=lost_pf_to_ns,
        lost_ns_not_accept=lost_ns_not_accept,
        distance_m=extract_distance_m(config),
    )


def _to_int_series(s, default=0):
    return pd.to_numeric(s, errors="coerce").fillna(default).astype(np.int64)


def build_ns3_compatible_df(cfgs: Sequence[ConfigLossSummary], *, debug: bool = False) -> pd.DataFrame:
    """Build a DataFrame with the columns expected by the NS-3 plotting functions."""
    rows: List[Dict[str, object]] = []
    missing_dist = 0

    for c in cfgs:
        dist = c.distance_m
        if dist is None:
            missing_dist += 1
            dist = 0

        total_sent = int(c.sent)
        delivered_ns = int(c.delivered)

        loss_under = int(c.lost_phy_below_sens)
        loss_collision = int(c.lost_phy_collision)

        # FLoRa currently provides no capture split (keep at 0).
        loss_capture = 0

        # If you add dedicated traces later, map them here.
        loss_no_demod = 0
        loss_gw_tx = 0

        # Real GW->NS transport loss (frame reached GW MAC / PF but never made
        # it to the NS). EXCLUDES lost_ns_not_accept.
        loss_gw_to_ns = int(c.lost_gwmac_to_pf + c.lost_pf_to_ns)

        # NbTrans/multi-GW deduplication is NOT a loss: lost_ns_not_accept counts
        # frames that DID reach the NS but were rejected as duplicates (the
        # physical copies beyond the first, with NbTrans>1 and/or multi-GW).
        # total_sent is PHYSICAL while delivered_ns is the deduplicated LOGICAL
        # count, so these redundant copies must NOT be charged as loss.
        loss_redundant = int(c.lost_ns_not_accept)

        # Start with phy unknown bucket
        loss_other = int(c.lost_phy_unknown)

        tracked = (loss_under + loss_collision + loss_capture + loss_no_demod +
                   loss_gw_tx + loss_gw_to_ns + loss_redundant + loss_other)
        # Preserve accounting exactly.
        should_be = max(0, total_sent - delivered_ns)
        if tracked != should_be:
            # Push discrepancy into loss_other (can be negative if counters overlap; clamp later).
            loss_other += (should_be - tracked)

        rows.append(
            {
                "config": c.config,
                "distance_m": dist,
                "total_sent": total_sent,
                "delivered_ns": delivered_ns,
                "delivered_gw_mac": int(c.gw_mac_pass_up),
                "loss_under_sensitivity": loss_under,
                "loss_collision": loss_collision,
                "loss_capture": loss_capture,
                "loss_no_demodulators": loss_no_demod,
                "loss_gw_transmitting": loss_gw_tx,
                "loss_gw_to_ns": loss_gw_to_ns,
                "loss_redundant": loss_redundant,
                "loss_other": loss_other,
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # Coerce numeric columns
    for col in [
        "distance_m",
        "total_sent",
        "delivered_ns",
        "delivered_gw_mac",
        "loss_under_sensitivity",
        "loss_collision",
        "loss_capture",
        "loss_no_demodulators",
        "loss_gw_transmitting",
        "loss_gw_to_ns",
        "loss_redundant",
        "loss_other",
    ]:
        df[col] = _to_int_series(df[col], default=0).clip(lower=0)

    if debug and missing_dist > 0:
        print(f"[WARN] {missing_dist} configs had no distance in name; plotted as 0 m.")

    return df


# -----------------------------------------------------------------------------
# Plotting (copied from NS-3 script to ensure identical output types)
# -----------------------------------------------------------------------------


def plot_stacked_bar(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Breakdown by Distance"):
    """Create a stacked bar chart showing loss categories."""
    fig, ax = plt.subplots(figsize=(14, 8))

    df = df.sort_values("distance_m")
    distances = df["distance_m"].astype(int).astype(str)

    def _set_sparse_xticks(max_labels: int = 25):
        n = len(distances)
        if n == 0:
            return
        if n <= max_labels:
            ax.set_xticks(x)
            ax.set_xticklabels(distances, rotation=45, ha="right")
            return

        idx = np.unique(np.linspace(0, n - 1, max_labels, dtype=int))
        ax.set_xticks(x[idx])
        ax.set_xticklabels([distances.iloc[i] for i in idx], rotation=0, ha="center")
        ax.tick_params(axis="x", labelsize=9)

    colors = {
        "delivered_ns": "#2ecc71",
        "loss_under_sensitivity": "#e74c3c",
        "loss_collision": "#9b59b6",
        "loss_capture": "#f39c12",
        "loss_no_demodulators": "#3498db",
        "loss_gw_transmitting": "#1abc9c",
        "loss_gw_to_ns": "#34495e",
        "loss_other": "#95a5a6",
        "loss_redundant": "#f5b041",
    }

    categories = [
        ("delivered_ns", "Delivered to NS"),
        ("loss_redundant", "Redundant (NbTrans/dedup, not lost)"),
        ("loss_under_sensitivity", "Lost: Under Sensitivity"),
        ("loss_collision", "Lost: Collision (Both Lost)"),
        ("loss_capture", "Lost: Capture (Weaker Lost)"),
        ("loss_no_demodulators", "Lost: No Demodulators"),
        ("loss_gw_transmitting", "Lost: GW Transmitting"),
        ("loss_gw_to_ns", "Lost: GW→NS"),
        ("loss_other", "Lost: Other/Untracked"),
    ]

    x = np.arange(len(distances))
    width = 0.7
    bottom = np.zeros(len(distances))

    for col, label in categories:
        if col in df.columns:
            values = df[col].values
            if np.any(values > 0):
                ax.bar(x, values, width, label=label, bottom=bottom, color=colors.get(col, "#7f8c8d"))
                bottom += values

    ax.set_xlabel("ED1 Distance from Gateway (m)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Number of Packets", fontsize=12, fontweight="bold")
    ax.set_title(title, fontsize=14, fontweight="bold")
    _set_sparse_xticks(max_labels=25)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1))

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"Saved: {output_path}")


def plot_percentage_breakdown(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Breakdown (%)"):
    """Create a 100% stacked bar chart showing loss percentages."""
    fig, ax = plt.subplots(figsize=(14, 8))

    df = df.sort_values("distance_m")
    distances = df["distance_m"].astype(int).astype(str)

    def _set_sparse_xticks(max_labels: int = 25):
        n = len(distances)
        if n == 0:
            return
        if n <= max_labels:
            ax.set_xticks(x)
            ax.set_xticklabels(distances, rotation=45, ha="right")
            return
        idx = np.unique(np.linspace(0, n - 1, max_labels, dtype=int))
        ax.set_xticks(x[idx])
        ax.set_xticklabels([distances.iloc[i] for i in idx], rotation=0, ha="center")
        ax.tick_params(axis="x", labelsize=9)

    colors = {
        "delivered_ns": "#2ecc71",
        "loss_under_sensitivity": "#e74c3c",
        "loss_collision": "#9b59b6",
        "loss_capture": "#f39c12",
        "loss_no_demodulators": "#3498db",
        "loss_gw_transmitting": "#1abc9c",
        "loss_gw_to_ns": "#34495e",
        "loss_other": "#95a5a6",
        "loss_redundant": "#f5b041",
    }

    categories = [
        ("delivered_ns", "Delivered to NS"),
        ("loss_redundant", "Redundant (NbTrans/dedup, not lost)"),
        ("loss_under_sensitivity", "Lost: Under Sensitivity"),
        ("loss_collision", "Lost: Collision (Both Lost)"),
        ("loss_capture", "Lost: Capture (Weaker Lost)"),
        ("loss_no_demodulators", "Lost: No Demodulators"),
        ("loss_gw_transmitting", "Lost: GW Transmitting"),
        ("loss_gw_to_ns", "Lost: GW→NS"),
        ("loss_other", "Lost: Other/Untracked"),
    ]

    x = np.arange(len(distances))
    width = 0.7
    bottom = np.zeros(len(distances))

    total_sent = df["total_sent"].values

    for col, label in categories:
        if col in df.columns:
            values = df[col].values
            pct = np.where(total_sent > 0, values / total_sent * 100, 0)
            if np.any(pct > 0):
                ax.bar(x, pct, width, label=label, bottom=bottom, color=colors.get(col, "#7f8c8d"))
                bottom += pct

    ax.set_xlabel("ED1 Distance from Gateway (m)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Percentage of Packets", fontsize=12, fontweight="bold")
    ax.set_title(title, fontsize=14, fontweight="bold")
    _set_sparse_xticks(max_labels=25)
    ax.set_ylim(0, 100)
    ax.axhline(y=50, color="gray", linestyle="--", alpha=0.5)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1))

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"Saved: {output_path}")


def plot_waterfall(df: pd.DataFrame, output_path: Path, title: str = "Packet Loss Waterfall (Aggregated)"):
    """Create a waterfall chart showing cumulative losses across all simulations."""
    fig, ax = plt.subplots(figsize=(12, 8))

    redundant = df["loss_redundant"].sum() if "loss_redundant" in df.columns else 0
    totals = {
        # Logical (unique addr,seq) count — this breakdown is reconstructed from
        # trace-vector sets, so physical NbTrans repetitions collapse into one
        # entry. (The NS-3 waterfall's "Total Sent" is PHYSICAL — not directly
        # comparable; see the note below.)
        "Total Sent (logical)": df["total_sent"].sum(),
        "Lost: Under Sensitivity": -df["loss_under_sensitivity"].sum(),
        "Lost: Collision": -df["loss_collision"].sum(),
        "Lost: Capture": -df["loss_capture"].sum(),
        "Lost: No Demodulators": -df["loss_no_demodulators"].sum(),
        "Lost: GW TX Mode": -df["loss_gw_transmitting"].sum(),
        "Lost: GW→NS": -df["loss_gw_to_ns"].sum(),
        "Lost: Other": -df["loss_other"].sum(),
        "Redundant (NbTrans/dedup)": -redundant,
        "Delivered to NS": df["delivered_ns"].sum(),
    }

    labels = list(totals.keys())
    values = list(totals.values())

    cumulative = [0]
    for i, v in enumerate(values[:-1]):
        if i == 0:
            cumulative.append(v)
        else:
            cumulative.append(cumulative[-1] + v)

    colors = []
    for i, (label, v) in enumerate(zip(labels, values)):
        if i == 0:
            colors.append("#3498db")
        elif i == len(values) - 1:
            colors.append("#2ecc71")
        elif label.startswith("Redundant"):
            colors.append("#f39c12")  # redundancy (not a loss)
        elif v < 0:
            colors.append("#e74c3c")
        else:
            colors.append("#2ecc71")

    for i, (label, value, bottom) in enumerate(zip(labels, values, cumulative)):
        if i == len(values) - 1:
            ax.bar(i, value, bottom=0, color=colors[i], edgecolor="black")
        else:
            ax.bar(
                i,
                abs(value),
                bottom=bottom if value >= 0 else bottom + value,
                color=colors[i],
                edgecolor="black",
            )

        y_pos = (bottom + value / 2) if i < len(values) - 1 else value / 2
        ax.annotate(
            f"{abs(int(value)):,}",
            xy=(i, y_pos),
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="white" if abs(value) > 50 else "black",
        )

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_ylabel("Number of Packets", fontsize=12, fontweight="bold")
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.axhline(y=0, color="black", linewidth=0.5)
    # Basis note: FLoRa counts are logical (deduplicated); the NS-3 waterfall is
    # physical. "Redundant (NbTrans/dedup)" here is NS-rejected duplicates (~0
    # with NbTrans=1), not the physical-vs-logical overhead the NS-3 bar shows.
    ax.text(0.5, -0.22,
            "Counts are LOGICAL (unique addr,seq). Not directly comparable to the "
            "NS-3 waterfall, which is PHYSICAL TX.",
            transform=ax.transAxes, ha="center", va="top", fontsize=8,
            style="italic", color="#555555")

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"Saved: {output_path}")


def plot_layer_breakdown(df: pd.DataFrame, output_path: Path):
    """Create a horizontal bar chart showing loss at each layer."""
    fig, ax = plt.subplots(figsize=(12, 6))

    data = {
        "ED → Channel": ("Channel/Propagation", df["loss_other"].sum()),
        "Channel → GW PHY": ("Under Sensitivity", df["loss_under_sensitivity"].sum()),
        "GW PHY (Collision)": ("Pure Collision", df["loss_collision"].sum()),
        "GW PHY (Capture)": ("Capture Effect", df["loss_capture"].sum()),
        "GW PHY (Demod)": ("No Demodulators", df["loss_no_demodulators"].sum()),
        "GW PHY (TX)": ("GW Transmitting", df["loss_gw_transmitting"].sum()),
        "GW → NS": ("Forwarder/Network", df["loss_gw_to_ns"].sum()),
    }

    layers = list(data.keys())
    losses = [d[1] for d in data.values()]

    colors = ["#95a5a6", "#e74c3c", "#9b59b6", "#f39c12", "#3498db", "#1abc9c", "#34495e"]

    y_pos = np.arange(len(layers))
    bars = ax.barh(y_pos, losses, color=colors, edgecolor="black")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(layers)
    ax.set_xlabel("Packets Lost", fontsize=12, fontweight="bold")
    ax.set_title("Packet Loss by Layer/Cause (Aggregated)", fontsize=14, fontweight="bold")

    for bar, loss in zip(bars, losses):
        if loss > 0:
            ax.annotate(
                f"{int(loss):,}",
                xy=(bar.get_width(), bar.get_y() + bar.get_height() / 2),
                xytext=(5, 0),
                textcoords="offset points",
                va="center",
                fontsize=10,
            )

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"Saved: {output_path}")


def print_summary(df: pd.DataFrame):
    total_sent = int(df["total_sent"].sum())
    delivered = int(df["delivered_ns"].sum())

    print("\n" + "=" * 70)
    print("PACKET LOSS BREAKDOWN SUMMARY (FLoRa)")
    print("=" * 70)
    print(f"Total Packets Sent:              {total_sent:>10,}")
    if total_sent > 0:
        print(
            f"Delivered to Network Server:     {delivered:>10,} ({delivered / total_sent * 100:5.1f}%)"
        )
    else:
        print(f"Delivered to Network Server:     {delivered:>10,} (  0.0%)")
    print("-" * 70)
    print("LOSSES BY CAUSE:")
    def _p(x: int) -> str:
        return f"({(x / total_sent * 100) if total_sent else 0:5.1f}%)"

    for label, col in [
        ("Under Sensitivity", "loss_under_sensitivity"),
        ("Collision (Both Lost)", "loss_collision"),
        ("Capture Effect (Weaker Lost)", "loss_capture"),
        ("No Demodulators Available", "loss_no_demodulators"),
        ("Gateway Transmitting", "loss_gw_transmitting"),
        ("GW→NS (forwarder/PF)", "loss_gw_to_ns"),
        ("Other/Untracked", "loss_other"),
    ]:
        v = int(df[col].sum())
        print(f"  {label:<28} {v:>10,} {_p(v)}")
    if "loss_redundant" in df.columns:
        r = int(df["loss_redundant"].sum())
        print("-" * 70)
        print(f"  {'Redundant (NbTrans/dedup)':<28} {r:>10,} {_p(r)}  [not a loss]")
    print("=" * 70)
    check_conservation(df)


def check_conservation(df: pd.DataFrame, tol: int = 0) -> bool:
    """Anomaly check: every sent packet accounted for exactly once.

    Verifies, per config and in aggregate, the invariant
        total_sent == delivered_ns + Σ(all loss buckets) + loss_redundant
    NOTE: here total_sent is the *logical* (unique addr,seq) count, since this
    breakdown is reconstructed from trace-vector sets — unlike the NS-3 script,
    whose total_sent is the *physical* TX count. The invariant holds on the
    same (logical) basis it is built from. Prints PASS or the worst offending
    configs. Returns True when conservation holds.
    """
    loss_cols = [
        "loss_under_sensitivity", "loss_collision", "loss_capture",
        "loss_no_demodulators", "loss_gw_transmitting", "loss_gw_to_ns",
        "loss_other", "loss_redundant",
    ]
    present = [c for c in loss_cols if c in df.columns]
    accounted = df["delivered_ns"] + df[present].sum(axis=1)
    residual = df["total_sent"] - accounted

    print("\nCONSERVATION CHECK (total_sent == delivered_ns + Σlosses + redundant)")
    n_bad = int((residual.abs() > tol).sum())
    agg = int(residual.sum())
    if n_bad == 0:
        print(f"  PASS — all {len(df)} configs balance; aggregate residual = {agg:+,}")
        return True

    print(f"  ANOMALY — {n_bad}/{len(df)} configs do not balance; aggregate residual = {agg:+,}")
    print("  (residual > 0 = packets unaccounted; < 0 = double-counted)")
    worst = residual.abs().sort_values(ascending=False).head(10).index
    for idx in worst:
        r = df.loc[idx]
        cfg = r["config"] if "config" in df.columns else r.get("distance_m", "?")
        print(f"    {cfg}: sent={int(r['total_sent'])} "
              f"delivered={int(r['delivered_ns'])} "
              f"Σloss={int(r[present].sum())} residual={int(residual.loc[idx]):+}")
    return False


# -----------------------------------------------------------------------------
# IO helpers
# -----------------------------------------------------------------------------


def find_trace_files(folder: Path) -> List[Path]:
    files = sorted(folder.glob("*_trace_vectors.json"))
    if files:
        return files
    return sorted([p for p in folder.glob("*.json") if "trace" in p.name and "vectors" in p.name])


def config_name_from_trace_file(path: Path) -> str:
    name = path.name
    if name.endswith("_trace_vectors.json"):
        return name[: -len("_trace_vectors.json")]
    return path.stem


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------




def generate_loss_breakdown(folder: Path, output_dir: Path, debug: bool = False) -> int:
    """
    Programmatic entry-point (used by lora_analysis.phy.flora.core).

    Args:
        folder: Root folder that contains the exported JSON files (including trace vectors).
        output_dir: Where to write plots. Will be created if missing.
        debug: Verbose logging.

    Returns:
        0 on success, 1 if no trace files were found or no configs could be parsed.
    """
    folder = Path(folder).expanduser().resolve()
    output_dir = Path(output_dir).expanduser().resolve()
    trace_files = find_trace_files(folder)
    if not trace_files:
        if debug:
            print(f"[loss_breakdown] No trace vector files found under: {folder}")
        return 1

    cfgs: List[ConfigLossSummary] = []
    for tf in trace_files:
        try:
            cfg_name = config_name_from_trace_file(tf)
            vmap = load_trace_vectors(tf)
            s = compute_loss_summary(cfg_name, vmap)
            if s is not None:
                cfgs.append(s)
        except Exception as e:
            if debug:
                print(f"[loss_breakdown] skip {tf}: {e}")

    if not cfgs:
        if debug:
            print("[loss_breakdown] No configs parsed from trace files.")
        return 1

    df = build_ns3_compatible_df(cfgs, debug=debug)

    output_dir.mkdir(parents=True, exist_ok=True)
    plot_stacked_bar(df, output_dir / "loss_breakdown_absolute.png")
    plot_percentage_breakdown(df, output_dir / "loss_breakdown_percent.png")
    plot_waterfall(df, output_dir / "loss_waterfall.png")
    plot_layer_breakdown(df, output_dir / "loss_by_layer.png")

    if debug:
        print_summary(df)

    # Also emit a CSV for reproducibility
    try:
        df.to_csv(output_dir / "loss_breakdown.csv", index=False)
    except Exception:
        pass

    return 0

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis pierderi --sim flora",
                                 description="Packet loss breakdown from FLoRa trace vectors JSON (NS-3 compatible plots)")
    ap.add_argument("folder", help="Folder containing exported JSON files")
    ap.add_argument("--out", required=True, help="Output folder")
    ap.add_argument("--debug", action="store_true", help="Verbose logging")
    args = ap.parse_args(argv)

    in_dir = Path(args.folder)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    trace_files = find_trace_files(in_dir)
    if not trace_files:
        print(f"No trace vector JSON files found under: {in_dir}")
        return 1

    summaries: List[ConfigLossSummary] = []
    skipped_no_tx: List[str] = []

    for tf in trace_files:
        cfg = config_name_from_trace_file(tf)
        try:
            vmap = load_trace_vectors(tf)
            s = compute_loss_summary(cfg, vmap)
        except Exception as e:
            print(f"[WARN] {cfg}: failed to parse trace file ({tf.name}): {e}")
            continue

        if s is None:
            skipped_no_tx.append(cfg)
            if args.debug:
                print(
                    f"[WARN] {cfg}: No transmitted packets found (ED_TX). Expected either {V_ED_TX[0]} or {V_ED_MAC_TX[0]} to be non-empty."
                )
            continue

        summaries.append(s)

    if not summaries:
        print("No valid configs found (all configs had no ED_TX).")
        return 2

    # Stable ordering for reproducible plots
    summaries.sort(key=lambda x: (x.distance_m if x.distance_m is not None else 0, x.config))

    df = build_ns3_compatible_df(summaries, debug=args.debug)

    # Print summary (helpful for debugging)
    print_summary(df)

    # Produce ONLY the four NS-3 compatible plot files in --out
    plot_stacked_bar(df, out_dir / "loss_breakdown_absolute.png")
    plot_percentage_breakdown(df, out_dir / "loss_breakdown_percent.png")
    plot_waterfall(df, out_dir / "loss_waterfall.png")
    plot_layer_breakdown(df, out_dir / "loss_by_layer.png")

    if skipped_no_tx and args.debug:
        print(f"[INFO] Skipped {len(skipped_no_tx)} configs with no ED_TX trace.")

    print(f"\nAll plots saved to: {out_dir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
