"""
LoRa Analysis Framework
=======================

Modular analysis framework for LoRaWAN simulation results.
Supports three scenarios:
  - Base: Single ED to GW (coverage analysis)
  - Collision: 2 EDs with identical config (interference analysis)
  - Capture: 2 EDs with different config (capture effect analysis)

Usage:
    from lora_analysis import analyze
    analyze("results/run_xxx", scenario="base", output="plots/")
    
CLI:
    python -m lora_analysis --input results/run_xxx --scenario base --output plots/
"""

__version__ = "1.0.0"
__author__ = "LoRaWAN Research"

from .core import analyze, Scenario
from .config import Config, COLORS, MARKERS

__all__ = ["analyze", "Scenario", "Config", "COLORS", "MARKERS"]
