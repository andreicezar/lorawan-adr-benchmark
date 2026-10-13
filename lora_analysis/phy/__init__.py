"""Scenariile PHY ale articolului 1 (BASE / COLLISION / CAPTURE): cititoarele lor (loaders/), metricile
(metrics/), figurile (plots/), tabelele si rapoartele (exporters/), descompunerea pierderilor
(packet_loss_breakdown.py) si analiza fiecarui scenariu (core.py)."""

from .core import analyze_base, analyze_collision, analyze_capture

__all__ = ["analyze_base", "analyze_collision", "analyze_capture"]
