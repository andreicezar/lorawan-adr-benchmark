"""Scenariile PHY ale articolului 1 (BASE / COLLISION / CAPTURE). ns-3: cititoarele lor (loaders/),
metricile (metrics/), figurile (plots/), tabelele si rapoartele (exporters/), descompunerea pierderilor
(packet_loss_breakdown.py) si analiza fiecarui scenariu (core.py). FLoRa: analizorul FLoRa, mutat ca atare
(flora/). Comparatiile celor doua simulatoare: compara.py (celula cu celula) si rezultate.py (figurile
pereche ale rezultatelor coliziunii / capturii)."""

from .core import analyze_base, analyze_collision, analyze_capture

__all__ = ["analyze_base", "analyze_collision", "analyze_capture"]
