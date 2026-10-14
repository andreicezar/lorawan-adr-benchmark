# -*- coding: utf-8 -*-
"""Tabelul I, randurile fara codare (2026-10-05): baleiajul SNR fara FEC, o poarta, in conditiile finale
(ciclul de 1%, ADRopt cu limita de 3 s, cadenta lucrarii).

  python3 -m lora_analysis prag_fara_codare

Pentru fiecare simulator si metoda: primul SNR cu livrare medie >= 0,99 (pragul DER < 0,01; „neatins”
daca nu exista pana la +10 dB) si eroarea medie (1 - livrarea) la SNR >= 0 dB.
  ns-3   results_redus/snr_fara_fec_ue/run_snr_*/summaries/{adropt,adr}_snr*_gw1_nofec*.csv
  FLoRa  redus/snr_fara_fec_ue/ (ADRopt), redus/snr_fara_fec_adrttn_ue/ (standard), LoRa_NS_DER
articol_2/date_ue.snr_fara_fec foloseste points_ns3 / points_flora si metrics.
"""
import argparse
import glob
import os
import statistics as st

from . import flora, ns3, stats

NS = "/home/andrei/dev/rezultate/ns3/results_redus/snr_fara_fec_ue/"
FL = flora.REZ + "/redus/"


def points_ns3(method):
    """{SNR: [livrarea]}; o rulare reluata (folder run_snr_* mai nou) o inlocuieste pe cea intrerupta,
    dupa numele fisierului."""
    files = {os.path.basename(f): f
             for f in ns3.snr_runs(sorted(glob.glob(NS + "run_snr_*")), method, gw=1, fec=False)}
    return ns3.snr_points(files.values())


def points_flora(method):
    d = FL + ("snr_fara_fec_ue" if method == "adropt" else "snr_fara_fec_adrttn_ue")
    return flora.snr_points(flora.snr_runs(d, method, gw=1, fec=False), fec=False)


def metrics(a):
    """(primul SNR cu livrare medie >= 0,99 sau None, eroarea medie la SNR >= 0 dB, rulari)."""
    curve = stats.curve(a)
    thr = stats.cross(curve, 0.99)
    err = [1 - d for s, d in curve if s >= 0]
    return thr, (st.mean(err) if err else None), sum(len(v) for v in a.values())


def summary(a):
    if not a:
        return "— (lipsesc datele)"
    thr, err, n = metrics(a)
    return "prag %s; eroarea medie la SNR >= 0 dB %s; %d rulari" % (
        ("%.1f dB" % thr) if thr is not None else "neatins pana la +10 dB",
        ("%.3f" % err) if err is not None else "—", n)


def main(argv=None):
    argparse.ArgumentParser(prog="python3 -m lora_analysis prag_fara_codare",
                            description="Tabelul I fara codare: pragul SNR si eroarea medie").parse_args(argv)
    for sim, get in (("ns-3", points_ns3), ("FLoRa", points_flora)):
        for method, name in (("adropt", "ADRopt + limită"), ("adrttn", "standard")):
            print("%-6s %-16s %s" % (sim, name, summary(get(method))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
