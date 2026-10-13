"""
lora_analysis/phy/flora/ini_reader.py

Lightweight OMNeT++ .ini parser focused on extracting propagation model parameters
needed for deterministic path-loss computations.

Supported patterns:
  - keys like "**.LoRaMedium.pathLossType = \"LogDistance\""
  - keys like "**.gamma = 2.08"
  - keys like "**.d0 = 100m"
  - keys like "**.sigma = 0dB"
  - keys like "**.PL_d0_db = 103.139dB"
  - values optionally wrapped in ${var=default} form
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import re


@dataclass(frozen=True)
class PathLossParams:
    path_loss_type: Optional[str]
    gamma: Optional[float]
    d0_m: Optional[float]
    sigma_db: Optional[float]
    pl_d0_db: Optional[float]


_RE_COMMENT = re.compile(r"^\s*[#;]")
_RE_KV = re.compile(r"^\s*(?P<k>[^=]+?)\s*=\s*(?P<v>.+?)\s*$")
_RE_VAR_DEFAULT = re.compile(r"\$\{\s*[^=]+\s*=\s*([^}]+)\s*\}")


def _strip_inline_comment(s: str) -> str:
    s = s.split("#", 1)[0]
    s = s.split(";", 1)[0]
    return s.strip()


def _resolve_var_default(v: str) -> str:
    """Resolve ${var=DEFAULT} to DEFAULT; otherwise return v."""
    m = _RE_VAR_DEFAULT.search(v)
    if m:
        return m.group(1).strip().strip('"')
    return v.strip().strip('"')


def _parse_quantity(v: str) -> float:
    """
    Parse OMNeT++-style quantities like:
      '100m', '1km', '103.139dB', '0', '2.08'
    Returns the value in base units (meters for m/km, dB for dB).
    """
    s = _strip_inline_comment(v).strip().strip('"')
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*(m|km|dB|dBm)?", s)
    if not m:
        raise ValueError(f"Unsupported quantity format: {v!r}")
    num = float(m.group(1))
    unit = m.group(2)

    if unit is None:
        return num
    if unit == "m":
        return num
    if unit == "km":
        return num * 1000.0
    if unit in ("dB", "dBm"):
        return num
    raise ValueError(f"Unsupported unit: {unit}")


def read_pathloss_params(ini_path: Path) -> PathLossParams:
    """
    Read propagation-related parameters from an OMNeT++ ini file.

    Notes:
      - If multiple assignments exist, the last one wins (OMNeT++ behavior).
      - We match by key suffix, e.g. any key that ends with '.gamma' is accepted.
    """
    ini_path = Path(ini_path).expanduser().resolve()
    lines = ini_path.read_text(encoding="utf-8", errors="ignore").splitlines()

    path_loss_type: Optional[str] = None
    gamma: Optional[float] = None
    d0_m: Optional[float] = None
    sigma_db: Optional[float] = None
    pl_d0_db: Optional[float] = None

    for raw in lines:
        if not raw.strip() or _RE_COMMENT.match(raw):
            continue
        m = _RE_KV.match(raw)
        if not m:
            continue

        k = m.group("k").strip()
        v_raw = m.group("v").strip()
        v = _resolve_var_default(v_raw)

        # Path loss model type
        if k.endswith("LoRaMedium.pathLossType") or k.endswith("pathLossType"):
            path_loss_type = _strip_inline_comment(v).strip().strip('"')
            continue

        # Core parameters (suffix match, because keys can be prefixed with **. or module paths)
        try:
            if k.endswith(".gamma") or k.endswith("gamma"):
                gamma = float(_parse_quantity(v))
            elif k.endswith(".d0") or k.endswith("d0"):
                d0_m = float(_parse_quantity(v))
            elif k.endswith(".sigma") or k.endswith("sigma"):
                sigma_db = float(_parse_quantity(v))
            elif k.endswith("PL_d0_db") or k.endswith("pl_d0_db") or k.endswith(".PL_d0_db"):
                pl_d0_db = float(_parse_quantity(v))
        except Exception:
            # Ignore malformed values, keep best-effort behavior
            continue

    return PathLossParams(
        path_loss_type=path_loss_type,
        gamma=gamma,
        d0_m=d0_m,
        sigma_db=sigma_db,
        pl_d0_db=pl_d0_db,
    )
