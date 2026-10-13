"""lora_analysis: sursa unica a analizelor rezultatelor ns-3 pentru studiul ADRopt (FLoRa urmeaza).

  ns3.py       singurul cititor al rezultatelor ns-3 (rezumate, _nodes.csv, jurnale, baleiaje)
  stats.py     sigma, pasul intre doua brate, verdictul celor doua simulatoare, pragul SNR, IC 99 %
  lora.py      timpul de emisie, curentii de emisie (FLoRa si ns-3)
  config.py    constantele PHY si configuratia unei analize de dupa rulare
  phy/         scenariile PHY ale articolului 1 (BASE / COLLISION / CAPTURE)
  snr.py ned.py celula.py cauze.py putere.py campanii.py   cate o analiza
  cli.py       python3 -m lora_analysis <analiza> ...  (python3 -m lora_analysis --help)

Din Python, numai ce trebuie (importul pachetului nu incarca matplotlib):
  from lora_analysis import ns3, stats
  arms = ns3.arms(["results_redus/run_dense1k_..."])
  stats.step(arms["adropt_eta8"], arms["adropt"])
"""

__version__ = "3.0.0"


def analyze(input_path, scenario="auto", output="plots", profile="standard", **kwargs):
    """Analiza de dupa o rulare (aceeasi ca python3 -m lora_analysis --input ... --scenario ...)."""
    from .cli import analyze as _analyze
    return _analyze(input_path, scenario, output, profile, **kwargs)
