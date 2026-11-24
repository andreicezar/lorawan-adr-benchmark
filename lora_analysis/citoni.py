# -*- coding: utf-8 -*-
"""python3 -m lora_analysis citoni --etapa proba|complet

Citoni et al., IEEE Sensors J. 22(17), 2022 (Glasgow, 20 ED, 15 GW, ~3,5 saptamani): rularile ns-3
(scratch/reale/run_citoni.sh) si FLoRa (omnet/flora/simulations/ruleaza_citoni.sh) fata de desfasurarea reala
(Tabelele I si II, Fig. 3) si fata de simularea autorilor (Fig. 5, Tabelul III). Topologia e reconstruita
(scripturi/ned_topology/gen_citoni.py, documente/CITONI_RECONSTRUCTIE.md); datele publicate sunt in date_reale.py.

Pe brat, media pe repetitii:
  PDR pe ED   pachete primite (unic, la cel putin un GW) / pachete generate de aplicatie, ca PDR-ul autorilor
              (MyCounter numara si pachetele oprite de ciclul de functionare)
  dif. real   media pe ED a |PDR simulat - PDR masurat|, metrica din Tabelul III (autorii: 21,3 pp cu lantul
              lor cel mai bun, 25,14 pp fara pierderi de propagare, 37,13 pp fara fading)
  dif. Fig. 5 aceeasi medie fata de PDR-ul simulat de autori (Fig. 5): cat de aproape e reconstructia noastra
              de simularea lor, care avea pozitiile adevarate
  grupuri     PDR-ul mediu pe grup fata de Fig. 3
  Tabelul II  perechile GW-ED cu receptii: cate perechi reale reproducem, cate apar in plus, si partea
              fiecarui GW din receptii
Complet (--etapa complet): in plus, repetitiile lipsa (cu eroarea din logul FLoRa), soarta pachetelor in ED-urile
FLoRa (trimise, sterse de MAC, coada plina, ramase) si perechile ns-3 / FLoRa pe ED.
Proba (--etapa proba): verificari OK / ATENTIE pe rulare: parametrii folositi (ns-3: <brat>-rep<k>_parametri.csv;
FLoRa: liniile „par” din .sca), contoarele, traficul fata de topologie, comenzile ADR, perechea ns-3 / FLoRa.
Iesiri: ~/dev/rezultate/analize/citoni/<etapa>/raport.txt, citoni_<etapa>.csv, pdr_ed.png
"""
import argparse
import csv
import glob
import math
import os
import re
from collections import defaultdict

from . import date_reale as D
from . import flora, stats

REZ_NS3 = "/home/andrei/dev/rezultate/ns3/citoni"
REZ_FLORA = "/home/andrei/dev/rezultate/flora/citoni"
ANALIZE = "/home/andrei/dev/rezultate/analize/citoni"
TOPO = "/home/andrei/dev/ns3/ns-3-dev/scratch/reale/citoni"
# numele de brat pot avea cifre (xflorac1)
FIS_NS3 = re.compile(r"^(?P<brat>[a-z][a-z0-9]*)-rep(?P<rep>\d+)_ed\.csv$")
FIS_FLORA = re.compile(r"^(?P<brat>[a-z][a-z0-9]*)-rep(?P<rep>\d+)\.sca$")
EDS = sorted(D.TABEL1)

# Bratele ns-3 (run_citoni.sh): descrierea si parametrii pe care trebuie sa-i arate _parametri.csv
BRATE_NS3 = {
    "citoni": ("simularea autorilor (grupuri literal, SX1301, AdrComponent ns-3)", "grupuri",
               dict(pierdere="logdist", rayleigh="1", umbrire="4", sensibilitateGw="sx1301", adr="ns3",
                    marjaAdr="0", cadentaTtn="0", canale="8", ciclu="subbanda", pastreazaCanale="0")),
    "citonitabel": ("la fel, traficul Tabelului I", "tabel",
                    dict(pierdere="logdist", rayleigh="1", umbrire="4", sensibilitateGw="sx1301", adr="ns3",
                         ciclu="subbanda", pastreazaCanale="0")),
    "real": ("cel mai aproape de desfasurare (Tabelul I, 0,125 % pe canal, 8 canale pastrate)", "tabel",
             dict(pierdere="logdist", rayleigh="1", umbrire="4", sensibilitateGw="sx1301", adr="ns3",
                  ciclu="canal", pastreazaCanale="1")),
    "zero": ("fara pierderi de propagare (Tabelul III: 25,14)", "grupuri",
             dict(pierdere="zero", rayleigh="0", umbrire="0", adr="ns3")),
    "regfara": ("regresia fara fading si umbrire (Tabelul III: 37,13)", "grupuri",
                dict(pierdere="logdist", rayleigh="0", umbrire="0", adr="ns3")),
    "faraadr": ("real fara ADR (SF12, 14 dBm)", "tabel",
                dict(pierdere="logdist", rayleigh="1", umbrire="4", adr="fara", ciclu="canal")),
    "xflora": ("perechea FLoRa: sensibilitatea FLoRa, ADR-ul serverului FLoRa (max, marja 15)", "tabel",
               dict(pierdere="logdist", rayleigh="1", umbrire="4", sensibilitateGw="flora", adr="flora",
                    marjaAdr="15", backoffFlora="1", ciclu="canal", pastreazaCanale="1", ldroAuto="0")),
    "xfaraadr": ("perechea FLoRa, ADR oprit", "tabel",
                 dict(pierdere="logdist", rayleigh="1", umbrire="4", sensibilitateGw="flora", adr="fara",
                      ciclu="canal")),
}
BRATE_FLORA = {"xflora": True, "xfaraadr": False, "xflorac1": True, "xfaraadrc1": False}   # brat -> ADR pornit
PERECHE_NS3 = {"xflora": "xflora", "xfaraadr": "xfaraadr", "xflorac1": "xflora",
               "xfaraadrc1": "xfaraadr"}   # bratul ns-3 echivalent
COADA_1 = {"xflorac1", "xfaraadrc1"}   # bratele cu LoRaNic.queue.packetCapacity = 1 (restul: -1, ca in furca)


# ----------------------------------------------------------------------------------------------- citire
def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return int(f) if f.is_integer() else f


def rulare_ns3(pref):
    """{ed: {gen, prim, tx, amanate, cmds, sf, tp, txsf}, gwed: {(gw, ed): n}, gw: {gw: {...}}, par: {}}"""
    ed = {}
    with open(pref + "_ed.csv") as f:
        for r in csv.DictReader(f):
            ed[int(r["ed"])] = dict(gen=int(r["generate"]), prim=int(r["primite"]), tx=int(r["transmisii"]),
                                    amanate=int(r["amanate"]), cmds=int(r["comenzi_adr"]),
                                    sf=int(r["sf_final"]), tp=float(r["tp_final"]),
                                    txsf=[int(r["tx_sf%d" % s]) for s in range(7, 13)],
                                    primul=float(r["primul_s"]), ultimul=float(r["ultimul_s"]))
    gwed = {}
    if os.path.exists(pref + "_gw_ed.csv"):
        with open(pref + "_gw_ed.csv") as f:
            for r in csv.DictReader(f):
                gwed[(int(r["gw"]), int(r["ed"]))] = int(r["receptii"])
    gw = {}
    if os.path.exists(pref + "_gw.csv"):
        with open(pref + "_gw.csv") as f:
            for r in csv.DictReader(f):
                gw[int(r["gw"])] = {k: _num(v) for k, v in r.items()}
    par = {}
    if os.path.exists(pref + "_parametri.csv"):
        with open(pref + "_parametri.csv") as f:
            par = {r["cheie"]: r["valoare"] for r in csv.DictReader(f)}
    return dict(ed=ed, gwed=gwed, gw=gw, par=par, sursa=pref)


def _scalari(sca):
    """{(modul, nume): valoare} din .sca; numele cu spatii sunt intre ghilimele."""
    sc = {}
    with open(sca, errors="replace") as f:
        for line in f:
            if line.startswith("scalar "):
                m = re.match(r'scalar (\S+) ("[^"]*"|\S+) (\S+)', line)
                if m:
                    sc[(m.group(1), m.group(2).strip('"'))] = _num(m.group(3))
    return sc


BAZA_MAC = 0x0AAA00000000   # adresele automate INET: 0A-AA-00-00-00-01 = primul ED (loRaNodes[0]) ...


def _receptii_gw(vec):
    """{(gw, ed): n} din vectorii trace_pf_forward_addr. Valoarea e adresa MAC a ED-ului ca intreg (adresele
    automate INET, 0x0AAA00000000 + k, k = 1 ... 20 pentru loRaNodes[0 ... 19], adica ED-ul k); GW = j + 1."""
    ids, n = {}, defaultdict(int)
    if not os.path.exists(vec):
        return None
    with open(vec, errors="replace") as f:
        for line in f:
            if line.startswith("vector "):
                q = line.split()
                m = re.search(r"loRaGW\[(\d+)\]\.packetForwarder$", q[2]) if len(q) > 3 else None
                if m and q[3] == "trace_pf_forward_addr":
                    ids[q[1]] = int(m.group(1)) + 1
            elif line[:1].isdigit() and ids:
                q = line.split()
                if len(q) >= 4 and q[0] in ids:
                    adresa = int(float(q[3]))
                    n[(ids[q[0]], adresa - BAZA_MAC if adresa > BAZA_MAC else adresa)] += 1
    return dict(n)


def rulare_flora(sca):
    sc = _scalari(sca)
    ns = "LoRaNetworkTest.networkServer.app[0]"
    ed = {}
    for e in EDS:
        app = "LoRaNetworkTest.loRaNodes[%d].app[0]" % (e - 1)
        if (app, "sentPackets") not in sc:
            continue
        mac = "LoRaNetworkTest.loRaNodes[%d].LoRaNic.mac" % (e - 1)
        coada = "LoRaNetworkTest.loRaNodes[%d].LoRaNic.queue" % (e - 1)
        ed[e] = dict(gen=int(sc[(app, "sentPackets")]), prim=int(sc.get((ns, "numReceivedFromNode %d" % (e - 1)), 0)),
                     cmds=int(sc.get((app, "receivedADRCommands"), 0)), sf=int(sc.get((app, "finalSF"), 0)),
                     tp=float(sc.get((app, "finalTP"), math.nan)),
                     dropdc=sc.get((mac, "numDroppedDC")), trimise=sc.get((mac, "numSent")),
                     plin=sc.get((coada, "droppedPacketsQueueOverflow:count")),
                     coada_max=sc.get((coada, "queueLength:max")), coada_fin=sc.get((coada, "queueLength:last")))
    return dict(ed=ed, gwed=_receptii_gw(sca[:-4] + ".vec"), gw={}, par=flora.params(sca), sursa=sca,
                terminata=any(k[1] == "uniqueReceivedPackets" for k in sc))


def colecteaza(etapa):
    """{(sim, brat): {rep: rulare}}"""
    rez = defaultdict(dict)
    for f in sorted(glob.glob(os.path.join(REZ_NS3, etapa, "*_ed.csv"))):
        m = FIS_NS3.match(os.path.basename(f))
        if m:
            rez[("ns-3", m.group("brat"))][int(m.group("rep"))] = rulare_ns3(f[:-len("_ed.csv")])
    for f in sorted(glob.glob(os.path.join(REZ_FLORA, etapa, "*.sca"))):
        m = FIS_FLORA.match(os.path.basename(f))
        if m:
            rez[("FLoRa", m.group("brat"))][int(m.group("rep"))] = rulare_flora(f)
    return rez


# ----------------------------------------------------------------------------------------------- metrici
def pdr_ed(r):
    return {e: 100.0 * v["prim"] / v["gen"] for e, v in r["ed"].items() if v["gen"] > 0}


def dif_medie(pdr, referinta):
    d = [abs(pdr[e] - referinta[e]) for e in EDS if e in pdr]
    return sum(d) / len(d) if d else math.nan


REAL = {e: D.TABEL1[e][4] for e in EDS}


def metrici(r):
    p = pdr_ed(r)
    gen = sum(v["gen"] for v in r["ed"].values())
    prim = sum(v["prim"] for v in r["ed"].values())
    grupuri = {}
    for g in range(1, 6):
        v = [p[e] for e in EDS if D.TABEL1[e][0] == g and e in p]
        grupuri[g] = sum(v) / len(v) if v else math.nan
    m = dict(pdr=p, total=100.0 * prim / gen if gen else math.nan, dif_real=dif_medie(p, REAL),
             dif_fig5=dif_medie(p, D.FIG5_SIMULAT), grupuri=grupuri,
             gen_raport={e: r["ed"][e]["gen"] / D.TABEL1[e][2] for e in r["ed"]})
    if r["gwed"]:
        reale = {(g, e) for e in EDS for g in range(1, 16) if D.TABEL2[e][g - 1] > 0}
        sim = {k for k, n in r["gwed"].items() if n > 0}
        m["perechi"] = (len(reale & sim), len(reale), len(sim - reale))
        tot = sum(r["gwed"].values()) or 1
        m["parte_gw"] = {g: 100.0 * sum(n for (gg, _e), n in r["gwed"].items() if gg == g) / tot
                         for g in range(1, 16)}
    return m


PARTE_GW_REALA = {g: 100.0 * sum(D.TABEL2[e][g - 1] for e in EDS) / sum(sum(v) for v in D.TABEL2.values())
                  for g in range(1, 16)}


def _ci99(valori):
    """(media, semilatimea intervalului Student de 99 %) peste repetitii, fara NaN; 0 sub doua valori."""
    v = [x for x in valori if x is not None and not math.isnan(x)]
    if not v:
        return math.nan, 0.0
    if len(v) == 1:
        return v[0], 0.0
    return stats.mean(v), stats._t_crit(len(v)) * stats.sd(v) / math.sqrt(len(v))


def medie_brat(rulari):
    """Mediile pe repetitii ale metricilor unui brat; ci99 pe dif_real si total."""
    ms = [metrici(r) for _rep, r in sorted(rulari.items())]
    out = dict(n=len(ms), ms=ms)
    out["pdr"] = {e: stats.mean([m["pdr"].get(e) for m in ms]) for e in EDS}
    for k in ("total", "dif_real", "dif_fig5"):
        out[k] = _ci99([m[k] for m in ms])
    out["grupuri"] = {g: stats.mean([m["grupuri"][g] for m in ms]) for g in range(1, 6)}
    if all("perechi" in m for m in ms):
        out["perechi"] = tuple(stats.mean([m["perechi"][i] for m in ms]) for i in range(3))
        out["parte_gw"] = {g: stats.mean([m["parte_gw"][g] for m in ms]) for g in range(1, 16)}
    return out


# ----------------------------------------------------------------------------------------------- verificari
def _asteptat_topologie(varianta, durata):
    """{ed: numarul asteptat de pachete in [0, durata)} pentru traficul cu ritm fix (None la rapid / rapid3)."""
    exp = {}
    with open(os.path.join(TOPO, "topologie_%s.csv" % varianta)) as f:
        for r in csv.DictReader(f):
            if r["tip"] != "ED":
                continue
            mod, p1, p2 = r["trafic"], float(r["p1"]), float(r["p2"] or 0)
            start, stop, mx = float(r["start"]), float(r["stop"]), int(r["max_pachete"])
            m = {"fix": p1, "uniform": (p1 + p2) / 2, "zinoapte": (72 * p1 + 6 * p2) / 78}.get(mod)
            if m is None:
                exp[int(r["id"])] = None
                continue
            fereastra = min(stop, durata if durata else stop) - start
            n = max(0, math.floor(fereastra / m) + 1)
            exp[int(r["id"])] = min(n, mx) if mx else n
    return exp


def verificari(rez, etapa):
    atentie = 0

    def rezultat(ok, text):
        nonlocal atentie
        atentie += not ok
        print("  %-8s %s" % ("OK" if ok else "ATENTIE", text))

    durata = 86400.0 if etapa == "proba" else 0.0
    for (sim, brat), rulari in sorted(rez.items()):
        r = rulari.get(min(rulari))
        print("\n%s %s (repetitia %d)" % (sim, brat, min(rulari)))
        rezultat(len(r["ed"]) == 20, "%d ED in iesiri (20)" % len(r["ed"]))
        if sim == "ns-3":
            if brat not in BRATE_NS3:
                print("  info     brat necunoscut, sar verificarile parametrilor")
                continue
            _d, var, cerute = BRATE_NS3[brat]
            gresite = ["%s=%s (cerut %s)" % (k, r["par"].get(k), v) for k, v in cerute.items()
                       if r["par"].get(k) != v]
            rezultat(not gresite, "parametrii bratului in _parametri.csv" + (": " + ", ".join(gresite) if gresite else ""))
            rezultat(os.path.basename(r["par"].get("topologie", "")) == "topologie_%s.csv" % var,
                     "topologia %s (traficul „%s”)" % (os.path.basename(r["par"].get("topologie", "?")), var))
            if r["par"].get("sensibilitateGw") == "sx1301":
                rezultat(r["par"].get("sensibilitateGw_sf7") == "-130", "sensibilitatea GW la SF7: %s dBm (SX1301: -130)"
                         % r["par"].get("sensibilitateGw_sf7"))
            rezultat(r["par"].get("gw") == "15", "%s GW (15)" % r["par"].get("gw"))
            # traficul fata de topologie, numai unde ritmul nu depinde de SF
            exp = _asteptat_topologie(var, durata)
            abateri = [(e, r["ed"][e]["gen"], n) for e, n in exp.items()
                       if n is not None and e in r["ed"] and abs(r["ed"][e]["gen"] - n) > max(3, 0.05 * n)]
            rezultat(not abateri, "pachete generate fata de topologie (ritm fix): %d ED in afara a 5 %%%s"
                     % (len(abateri), (" " + ", ".join("ED %d %d / %d" % a for a in abateri[:6])) if abateri else ""))
            tx = sum(v["tx"] for v in r["ed"].values())
            gen = sum(v["gen"] for v in r["ed"].values())
            am = sum(v["amanate"] for v in r["ed"].values())
            rezultat(all(v["prim"] <= v["gen"] for v in r["ed"].values()),
                     "primite <= generate pe fiecare ED; generate %d, transmisii %d, amanate de ciclu %d" % (gen, tx, am))
            if r["gwed"]:
                rezultat(all(sum(n for (g, e2), n in r["gwed"].items() if e2 == e) >= v["prim"]
                             for e, v in r["ed"].items()),
                         "receptiile GW-ED (cu duplicate) acopera pachetele primite ale fiecarui ED")
            if cerute.get("adr", "ns3") != "fara":
                cu = sum(1 for v in r["ed"].values() if v["cmds"] > 0)
                sfs = sorted(v["sf"] for v in r["ed"].values())
                rezultat(cu > 0, "comenzi ADR primite de %d ED; SF final: %s" % (cu, sfs))
            else:
                rezultat(all(v["cmds"] == 0 and v["sf"] == 12 for v in r["ed"].values()),
                         "fara ADR: nicio comanda, toate ED-urile raman la SF12")
        else:
            rezultat(r["terminata"], "rularea a ajuns la finish() (uniqueReceivedPackets in .sca)")
            pl = r["par"].get("LoRaNetworkTest.LoRaMedium.pathLoss", {})
            cerut = {"gamma": "1.819", "d0": "1m", "PL_d0_db": "79.063dB", "sigma": "0",
                     "enableRayleighFading": "true", "correlatedSigma": "4"}
            gresite = ["%s=%s" % (k, pl.get(k)) for k, v in cerut.items() if pl.get(k) != v]
            rezultat(not gresite, "propagarea in .sca (regresie, Rayleigh, umbrire corelata 4 dB)%s"
                     % (": " + ", ".join(gresite) if gresite else ""))
            rezultat(pl.get("shadowingSeed") == str(min(rulari) + 1),
                     "samanta umbririi %s (ns-3: rngRun = samanta = repetitia + 1 = %d)"
                     % (pl.get("shadowingSeed"), min(rulari) + 1))
            moduri = {r["par"].get("LoRaNetworkTest.loRaNodes[%d].app[0]" % (e - 1), {}).get("trafficMode", "?")
                      .strip('"\\') for e in EDS}
            rezultat(moduri <= {"fix", "uniform", "rapid", "rapid3", "zinoapte"},
                     "traficul pe grupuri in .sca (trafficMode): %s" % sorted(moduri))
            mac = r["par"].get("LoRaNetworkTest.loRaNodes[0].LoRaNic.mac", {})
            app = r["par"].get("LoRaNetworkTest.loRaNodes[0].app[0]", {})
            rezultat(mac.get("dutyCycleEnabled") == "true" and mac.get("numberOfChannels") == "8"
                     and app.get("numberOfChannels") == "8" and app.get("initialLoRaCR") == "1",
                     "ED 1: ciclul de 1 %% %s, canale MAC %s / aplicatie %s, CR %s (cerut: true, 8, 8, 1 = 4/5)"
                     % (mac.get("dutyCycleEnabled"), mac.get("numberOfChannels"), app.get("numberOfChannels"),
                        app.get("initialLoRaCR")))
            coada = r["par"].get("LoRaNetworkTest.loRaNodes[0].LoRaNic.queue", {}).get("packetCapacity")
            rezultat(coada == ("1" if brat in COADA_1 else "-1"),
                     "coada ED 1 (LoRaNic.queue.packetCapacity): %s (cerut %s)"
                     % (coada, "1" if brat in COADA_1 else "-1, nelimitata, ca in furca"))
            nsp = r["par"].get("LoRaNetworkTest.networkServer.app[0]", {})
            adr = BRATE_FLORA.get(brat)
            rezultat(nsp.get("evaluateADRinServer") == ("true" if adr else "false"),
                     "ADR la server: %s (cerut %s)" % (nsp.get("evaluateADRinServer"), adr))
            rezultat(all(v["prim"] <= v["gen"] for v in r["ed"].values()) and r["ed"],
                     "primite <= trimise pe fiecare ED (numReceivedFromNode, sentPackets)")
            if r["gwed"] is None:
                rezultat(False, "lipseste .vec cu trace_pf_forward_addr (Tabelul II)")
            else:
                adrese = {e for (_g, e) in r["gwed"]}
                rezultat(adrese <= set(EDS), "adresele din trace_pf_forward_addr sunt ED 1-20: %s" % sorted(adrese))
            if adr:
                cu = sum(1 for v in r["ed"].values() if v["cmds"] > 0)
                rezultat(cu > 0, "comenzi ADR primite de %d ED; SF final: %s"
                         % (cu, sorted(v["sf"] for v in r["ed"].values())))
    # perechile ns-3 / FLoRa
    for brat in BRATE_FLORA:
        a, b = rez.get(("ns-3", PERECHE_NS3[brat])), rez.get(("FLoRa", brat))
        if not a or not b:
            continue
        rep = min(set(a) & set(b)) if set(a) & set(b) else None
        if rep is None:
            continue
        pa, pb = pdr_ed(a[rep]), pdr_ed(b[rep])
        d = [abs(pa[e] - pb[e]) for e in EDS if e in pa and e in pb]
        print("\nperechea %s, repetitia %d: |PDR ns-3 - PDR FLoRa| pe ED, medie %.1f pp, maxim %.1f pp"
              % (brat, rep, sum(d) / len(d), max(d)))
        rezultat(sum(d) / len(d) < 15.0, "ns-3 si FLoRa apropiate pe ED (media sub 15 pp in proba)")
    print("\nVerdictul probei: %s" % ("toate verificarile trec" if not atentie else "%d atentionari" % atentie))
    return atentie


# ----------------------------------------------------------------------------------------------- raport
def _f(x, d=1):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else ("%." + str(d) + "f") % x

REPETITII_COMPLET = 5   # gen_citoni.py, ETAPE["complet"]


def _eroare_flora(etapa, brat, rep):
    """Eroarea OMNeT++ din logul rularii FLoRa (ruleaza_citoni.sh), scurtata: textul, modulul, timpul."""
    log = os.path.join(REZ_FLORA, etapa, "logs", "citoni_%s_%s-run%d.log" % (etapa, brat, rep))
    if not os.path.exists(log):
        return "fara log"
    with open(log, errors="replace") as f:
        for line in f:
            m = re.search(r"Error: (.*?) -- in module \(\S+\) (\S+) .*?at t=(\S+?)s?, event #(\d+)", line)
            if m:
                return "%s (%s, t = %s s, evenimentul %s)" % (m.group(1), m.group(2).replace("LoRaNetworkTest.", ""),
                                                              m.group(3), m.group(4))
    return "fara eroare in log"


def _sectiuni_complet(rez, medii, etapa):
    L = []
    lipsa = ["%s %s rep %d%s" % (sim, brat, k, ": " + _eroare_flora(etapa, brat, k) if sim == "FLoRa" else "")
             for (sim, brat), rulari in sorted(rez.items()) for k in range(REPETITII_COMPLET) if k not in rulari]
    L.append("\nRepetitii lipsa (din %d): %s" % (REPETITII_COMPLET, "; ".join(lipsa) if lipsa else "niciuna"))
    # FLoRa: ce se intampla cu pachetele generate in ED (LoRaNic: coada DropTailQueue, apoi LoRaMac)
    L.append("\nFLoRa: soarta pachetelor generate in ED, % din generate (suma pe ED, media pe repetitii)")
    L.append("  trimise = numSent; sterse MAC = numDroppedDC: pachetul scos din coada si sters in pauza ciclului de 1 %,"
             " cand FSM-ul LoRaMac reintra la intrarea in IDLE (D11); coada plina = droppedPacketsQueueOverflow;"
             " ramase = queueLength:last")
    for (sim, brat), rulari in sorted(rez.items()):
        if sim != "FLoRa":
            continue
        cote = defaultdict(list)
        maxim, ed_max, sterse_ed = 0, 0, defaultdict(list)
        for r in rulari.values():
            gen = sum(v["gen"] for v in r["ed"].values()) or 1
            for k in ("trimise", "dropdc", "plin", "coada_fin"):
                cote[k].append(100.0 * sum(v.get(k) or 0 for v in r["ed"].values()) / gen)
            for e, v in r["ed"].items():
                if (v.get("coada_max") or 0) > maxim:
                    maxim, ed_max = int(v["coada_max"]), e
                if v["gen"]:
                    sterse_ed[e].append(100.0 * (v.get("dropdc") or 0) / v["gen"])
        top = sorted(((stats.mean(x), e) for e, x in sterse_ed.items()), reverse=True)[:4]
        L.append("  %-9s trimise %5.1f %%, sterse MAC %5.1f %%, coada plina %4.1f %%, ramase %4.1f %%; coada maxima %d"
                 " (ED %d); cele mai multe sterse: %s" % (
                     brat, stats.mean(cote["trimise"]), stats.mean(cote["dropdc"]), stats.mean(cote["plin"]),
                     stats.mean(cote["coada_fin"]), maxim, ed_max,
                     ", ".join("ED %d %.1f %%" % (e, x) for x, e in top if x > 0) or "-"))
    # perechile ns-3 / FLoRa
    L.append("\nPerechile ns-3 / FLoRa: |PDR ns-3 - PDR FLoRa| pe ED (pp), pe mediile repetitiilor; apoi pe fiecare"
             " repetitie comuna")
    for brat in BRATE_FLORA:
        a, b = medii.get(("ns-3", PERECHE_NS3[brat])), medii.get(("FLoRa", brat))
        if not a or not b:
            continue
        d = {e: abs(a["pdr"][e] - b["pdr"][e]) for e in EDS
             if not (math.isnan(a["pdr"][e]) or math.isnan(b["pdr"][e]))}
        top = sorted(d.items(), key=lambda kv: -kv[1])[:4]
        ra, rb = rez[("ns-3", PERECHE_NS3[brat])], rez[("FLoRa", brat)]
        per_rep = []
        for k in sorted(set(ra) & set(rb)):
            pa, pb = pdr_ed(ra[k]), pdr_ed(rb[k])
            x = [abs(pa[e] - pb[e]) for e in EDS if e in pa and e in pb]
            per_rep.append("%d: %.1f" % (k, sum(x) / len(x)))
        L.append("  FLoRa %-9s / ns-3 %-8s medie %4.1f pp, maxim %4.1f pp; cele mai mari: %s; pe repetitie: %s" % (
            brat, PERECHE_NS3[brat], sum(d.values()) / len(d), max(d.values()),
            ", ".join("ED %d %.1f" % kv for kv in top), ", ".join(per_rep)))
    return L


def raport(rez, etapa, out):
    L = []
    L.append("Citoni et al. 2022 (Glasgow), etapa %s: simularile fata de desfasurare (Tabelul I) si fata de "
             "simularea autorilor (Fig. 5)" % etapa)
    L.append("Masurat: PDR total %.2f %%, dif. medie a simularii autorilor 21,3 pp (Fig. 5 digitizat: %.2f pp)"
             % (D.TABEL1_TOTAL[2], dif_medie(D.FIG5_SIMULAT, REAL)))
    if etapa == "proba":
        L.append("PROBA: numai prima zi (orele de functionare reale sunt 7-597 h): cifrele nu se compara cu articolul")
    L.append("")
    L.append("%-6s %-12s %3s  %13s  %13s  %10s  %s" % ("sim", "brat", "rep", "PDR total", "dif. real", "dif. Fig.5",
                                                     "PDR pe grup G1..G5 (Fig. 3: 79,7 73,1 67,8 72,9 79,1)"))
    medii = {}
    for (sim, brat), rulari in sorted(rez.items(), key=lambda kv: (kv[0][0] != "ns-3", kv[0][1])):
        mb = medie_brat(rulari)
        medii[(sim, brat)] = mb
        (t, tc), (dr, drc), (df, _dfc) = mb["total"], mb["dif_real"], mb["dif_fig5"]
        L.append("%-6s %-12s %3d  %6s +- %-4s  %6s +- %-4s  %10s  %s" % (
            sim, brat, mb["n"], _f(t), _f(tc), _f(dr), _f(drc), _f(df),
            " ".join("%5s" % _f(mb["grupuri"][g]) for g in range(1, 6))))
    L.append("(+- = semilatimea intervalului de 99 % peste repetitii)")
    # PDR pe ED
    L.append("\nPDR pe ED (%), media pe repetitii")
    chei = list(medii)
    L.append("%3s %2s %7s %7s " % ("ED", "G", "real", "Fig.5") + " ".join("%11s" % ("%s:%s" % (s[0:1], b))[:11]
                                                                          for s, b in chei))
    for e in EDS:
        L.append("%3d %2d %7.2f %7.1f " % (e, D.TABEL1[e][0], REAL[e], D.FIG5_SIMULAT[e]) +
                 " ".join("%11s" % _f(medii[k]["pdr"][e]) for k in chei))
    # Tabelul II
    L.append("\nTabelul II: perechi GW-ED cu receptii (reale reproduse / reale / in plus fata de real) si partea "
             "GW-urilor 1, 2, 8, 11, 14 din receptii (%)")
    L.append("  real: %d perechi; parte GW 1 %.1f, GW 2 %.1f, GW 8 %.1f, GW 11 %.1f, GW 14 %.1f" % (
        sum(1 for e in EDS for n in D.TABEL2[e] if n > 0), PARTE_GW_REALA[1], PARTE_GW_REALA[2], PARTE_GW_REALA[8],
        PARTE_GW_REALA[11], PARTE_GW_REALA[14]))
    for k, mb in medii.items():
        if "perechi" in mb:
            p = mb["perechi"]
            L.append("  %-5s %-12s %4.1f / %d / %4.1f; parte GW 1 %.1f, GW 2 %.1f, GW 8 %.1f, GW 11 %.1f, GW 14 %.1f"
                     % (k[0], k[1], p[0], p[1], p[2], mb["parte_gw"][1], mb["parte_gw"][2], mb["parte_gw"][8],
                        mb["parte_gw"][11], mb["parte_gw"][14]))
    # trafic: generate / trimise din Tabelul I (numai etapa completa e comparabila)
    if etapa == "complet":
        L.append("\nPachete generate / trimise in Tabelul I, pe ED (media pe repetitii)")
        for k, mb in medii.items():
            rap = {e: stats.mean([m["gen_raport"].get(e) for m in mb["ms"]]) for e in EDS}
            L.append("  %-5s %-12s " % k + " ".join("%d:%s" % (e, _f(rap[e], 2)) for e in EDS))
        L.extend(_sectiuni_complet(rez, medii, etapa))
    text = "\n".join(L) + "\n"
    print(text)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "raport.txt"), "w") as f:
        f.write(text)
    with open(os.path.join(out, "citoni_%s.csv" % etapa), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sim", "brat", "repetitii", "pdr_total", "dif_real", "dif_real_ci99", "dif_fig5"]
                   + ["pdr_ed%d" % e for e in EDS] + ["pdr_g%d" % g for g in range(1, 6)])
        for (sim, brat), mb in medii.items():
            w.writerow([sim, brat, mb["n"], _f(mb["total"][0], 3), _f(mb["dif_real"][0], 3), _f(mb["dif_real"][1], 3),
                        _f(mb["dif_fig5"][0], 3)] + [_f(mb["pdr"][e], 3) for e in EDS]
                       + [_f(mb["grupuri"][g], 3) for g in range(1, 6)])
    figura(medii, out, etapa)
    return medii


def figura(medii, out, etapa):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(EDS, [REAL[e] for e in EDS], "x", color="tab:blue", ms=9, mew=2, label="masurat (Tabelul I)")
    ax.plot(EDS, [D.FIG5_SIMULAT[e] for e in EDS], "+", color="tab:red", ms=11, mew=2,
            label="simularea autorilor (Fig. 5)")
    stil = {"citoni": ("o", "tab:orange"), "real": ("s", "tab:green"), "xflora": ("^", "tab:purple"),
            "faraadr": ("D", "tab:gray")}
    for (sim, brat), mb in medii.items():
        if brat not in stil:
            continue
        mk, c = stil[brat]
        ax.plot(EDS, [mb["pdr"][e] for e in EDS], mk, mfc="none" if sim == "FLoRa" else c, color=c, ms=6,
                label="%s %s (dif. %.1f pp)" % (sim, brat, mb["dif_real"][0]))
    ax.set_xticks(EDS)
    ax.set_xlabel("ED")
    ax.set_ylabel("PDR (%)")
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2, loc="lower left")
    ax.set_title("Citoni 2022: PDR pe ED, etapa %s" % etapa)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "pdr_ed.png"), dpi=130)
    plt.close(fig)
    print("  ->", os.path.join(out, "pdr_ed.png"))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis citoni",
                                 description="Citoni et al. 2022 (Glasgow): ns-3 si FLoRa fata de desfasurarea reala")
    ap.add_argument("--etapa", default="proba", choices=("proba", "complet"))
    ap.add_argument("--out", help="folderul raportului (implicit ~/dev/rezultate/analize/citoni/<etapa>)")
    a = ap.parse_args(argv)
    rez = colecteaza(a.etapa)
    if not rez:
        print("nicio rulare in %s/%s sau %s/%s" % (REZ_NS3, a.etapa, REZ_FLORA, a.etapa))
        return 1
    print("rulari: " + ", ".join("%s %s x%d" % (s, b, len(v)) for (s, b), v in sorted(rez.items())))
    out = a.out or os.path.join(ANALIZE, a.etapa)
    raport(rez, a.etapa, out)
    if a.etapa == "proba":
        verificari(rez, a.etapa)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
