"""lora_analysis: sursa unica a analizelor rezultatelor ns-3 si FLoRa pentru studiul ADRopt.

  ns3.py       singurul cititor al rezultatelor ns-3 (rezumate, _nodes.csv, jurnale, baleiaje)
  flora.py     singurul cititor al rezultatelor FLoRa (.sca, exporturile JSON, baleiaje)
  stats.py     sigma, pasul intre doua brate, verdictul celor doua simulatoare, pragul SNR, IC 99 %
  lora.py      timpul de emisie, curentii de emisie (FLoRa si ns-3)
  config.py    constantele PHY si configuratia unei analize de dupa rulare
  phy/         scenariile PHY ale articolului 1 (BASE / COLLISION / CAPTURE); phy/flora/ analizorul FLoRa
  snr.py ned.py celula.py cauze.py putere.py campanii.py repetitii.py   cate o analiza
  pasi.py eta.py prag.py prag_fara_codare.py garda.py downlink.py      cate o comparatie a simulatoarelor
  cli.py       python3 -m lora_analysis <analiza> [--sim ns3|flora] ...  (python3 -m lora_analysis --help)

Din Python, numai ce trebuie (importul pachetului nu incarca matplotlib):
  from lora_analysis import flora, ns3, stats
  arms = ns3.arms(["results_redus/run_dense1k_..."])
  stats.step(arms["adropt_eta8"], arms["adropt"])
  flora.arms(".../simulations/redus/n1000_ue")
"""

__version__ = "3.1.0"


def analyze(input_path, scenario="auto", output="plots", profile="standard", sim="ns3", **kwargs):
    """Analiza de dupa o rulare (aceeasi ca python3 -m lora_analysis --input ... --scenario ...); cu
    sim="flora", baleiajele FLoRa (adropt / adrttn / ned)."""
    from .cli import analyze as _analyze
    return _analyze(input_path, scenario, output, profile, sim=sim, **kwargs)
