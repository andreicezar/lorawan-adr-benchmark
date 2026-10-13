# -*- coding: utf-8 -*-
"""Tabelul I, randurile fara codare (2026-10-05): baleiajul SNR fara FEC, o poarta, in conditiile
finale (ciclul de 1%, ADRopt cu limita de 3 s, cadenta lucrarii).

Pentru fiecare simulator si metoda: primul SNR cu livrare medie >= 0,99 (pragul DER < 0,01; „neatins”
daca nu exista pana la +10 dB) si eroarea medie (1 - livrarea) la SNR >= 0 dB.
  ns-3   results_redus/snr_fara_fec_ue/run_snr_*/summaries/{adropt,adr}_snr*_gw1_nofec*.csv
  FLoRa  redus/snr_fara_fec_ue/ (ADRopt), redus/snr_fara_fec_adrttn_ue/ (standard), LoRa_NS_DER

    python3 ~/dev/tools/snr_fara_fec.py
"""
import collections
import csv
import glob
import os
import re
import statistics as st

NS = "/home/andrei/dev/ns3/ns-3-dev/results_redus/snr_fara_fec_ue/"
FL = "/home/andrei/dev/omnet/flora/simulations/redus/"


def ns3(method):
    pref = "adropt_" if method == "adropt" else "adr_"
    # o rulare reluata (folder run_snr_* mai nou) o inlocuieste pe cea intrerupta, dupa numele fisierului
    files = {}
    for f in sorted(glob.glob(os.path.join(NS, "run_snr_*", "summaries", pref + "snr*_gw1_nofec*.csv"))):
        if not f.endswith("_nodes.csv"):
            files[os.path.basename(f)] = f
    a = collections.defaultdict(list)
    for f in files.values():
        for r in csv.DictReader(open(f)):
            a[float(r["meanSnrDb"])].append(float(r["der_extr"]))
    return a


def flora(method):
    d = FL + ("snr_fara_fec_ue" if method == "adropt" else "snr_fara_fec_adrttn_ue")
    pat = re.compile(r'a1-snr(-?[0-9.]+)-ngw1-"%s"-fecfalse-rep\d+\.sca$' % method)
    a = collections.defaultdict(list)
    for p in glob.glob(os.path.join(d, "*.sca")):
        m = pat.search(os.path.basename(p))
        if not m:
            continue
        for line in open(p, errors="replace"):
            q = line.split()
            if len(q) >= 4 and q[0] == "scalar" and "networkServer" in q[1] and q[2] == "LoRa_NS_DER":
                a[float(m.group(1))].append(float(q[3]))
                break
    return a


def metrics(a):
    """(primul SNR cu livrare medie >= 0,99 sau None, eroarea medie la SNR >= 0 dB, rulari)."""
    curve = sorted((s, st.mean(v)) for s, v in a.items())
    thr = next((s for s, d in curve if d >= 0.99), None)
    err = [1 - d for s, d in curve if s >= 0]
    return thr, (st.mean(err) if err else None), sum(len(v) for v in a.values())


def summary(a):
    if not a:
        return "— (lipsesc datele)"
    thr, err, n = metrics(a)
    return "prag %s; eroarea medie la SNR >= 0 dB %s; %d rulari" % (
        ("%.1f dB" % thr) if thr is not None else "neatins pana la +10 dB",
        ("%.3f" % err) if err is not None else "—", n)


if __name__ == "__main__":
    for sim, get in (("ns-3", ns3), ("FLoRa", flora)):
        for method, name in (("adropt", "ADRopt + limită"), ("adrttn", "standard")):
            print("%-6s %-16s %s" % (sim, name, summary(get(method))))
