#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificarea parametrilor unei campanii: niciun parametru nu ramane nesetat fara o valoare stiuta.

    python3 verifica.py garlisi --sim flora|ns3|ambele --etapa proba|lucrare|ue [--trafic poisson|flora]
                       [--scrie-implicite]

Regula utilizatorului (2026-11-17, scenariul Garlisi): fiecare parametru e setat explicit; daca nu, ii stim
implicitul. Specificatia: ~/dev/documente/SCENARIU_GARLISI.md §4-5.

FLoRa (fiecare .sca al etapei; liniile „config” = ini-ul aplicat, liniile „par” = valoarea efectiva a fiecarui
parametru al fiecarui modul):
  F1  fiecare linie a ini-ului care atribuie un parametru se potriveste cu cel putin un parametru inregistrat;
      altfel cheia e moarta (nume gresit, modul inexistent; ca pathLossType in FLoRa 1.x);
  F2  fiecare parametru potrivit de o linie a ini-ului are valoarea acelei linii (prima potrivire castiga, ca in
      OMNeT++): prinde parametrii fixati in NED, pe care ini-ul nu-i poate schimba;
  F3  fiecare parametru nepotrivit de nicio linie (implicitul NED) e in implicite_flora.tsv, cu aceeasi valoare;
  F4  valorile cerute de specificatie (tabelul SPEC de mai jos, scris din §4 separat de generator) si pozitiile /
      SF-urile fiecarui ED din garlisi_topologie.json.
ns-3 (<nume>-rep<k>.cmd = linia de comanda; in proba si <nume>-rep<k>_atribute.txt = ConfigStore, RawText):
  N1  linia de comanda are fiecare optiune a lui adropt.cc (cmd.AddValue), o singura data, in afara de cele doua
      nedate cu implicitul NaN (meanSnrDb, edGwDistanceM) si de cele cu implicitul gol cand le vrem goale
      (fecDropPattern, frameLogFile, attributeDumpFile in afara probei: ns-3 respinge „--optiune=”);
  N2  valorile optiunilor sunt cele din specificatie (SPEC, plus implicitele lui adropt.cc pentru cele nefolosite);
  N3  (proba) fiecare atribut al fiecarui obiect (liniile „value”) si fiecare implicit al tipurilor din modulele
      folosite (liniile „default”, filtrate dupa nume) e in implicite_ns3.tsv, cu aceeasi valoare sau „*” (variaza
      pe obiect; pozitiile si SF-ul initial al fiecarui ED se verifica separat, N4);
  N4  (proba) pozitia si SF-ul initial al fiecarui ED fata de garlisi_topologie.json.
--scrie-implicite: scrie implicite_<sim>.tsv.nou din rularile etapei (o valoare comuna sau „*”), ca lista sa fie
revazuta, adnotata in coloana „observatie” si redenumita in implicite_<sim>.tsv.
Raportul: ~/dev/rezultate/analize/verifica_parametri/garlisi_<etapa>_<trafic>_<sim>.txt; codul de iesire 1 la
ATENTIE. Rularile: ~/dev/rezultate/<sim>/garlisi/<etapa> (trafic poisson) sau <etapa>_traficflora (trafic flora).
"""
import argparse
import collections
import glob
import json
import math
import os
import re
import sys

DEV = "/home/andrei/dev"
AICI = os.path.dirname(os.path.abspath(__file__))
TOPO = DEV + "/scripturi/ned_topology"
REZ = {"flora": DEV + "/rezultate/flora/garlisi", "ns3": DEV + "/rezultate/ns3/garlisi"}
RAPOARTE = DEV + "/rezultate/analize/verifica_parametri"
ADROPT_CC = DEV + "/ns3/ns-3-dev/scratch/adropt/adropt.cc"
NEDATE_NS3 = {"meanSnrDb", "edGwDistanceM"}       # implicitul NaN; linia de comanda ns-3 nu primeste „nan”
OPTIUNI_OMNET = {"vector-recording", "scalar-recording", "param-recording", "result-recording-modes",
                 "vector-recording-intervals", "vector-record-eventnumbers", "cmdenv-log-level",
                 "statistic-recording", "bin-recording", "vector-buffer"}


# ------------------------------------------------------------------------------------------- valori si unitati
UNITATI = {"Hz": ("Hz", 1), "kHz": ("Hz", 1e3), "MHz": ("Hz", 1e6), "GHz": ("Hz", 1e9),
           "s": ("s", 1), "ms": ("s", 1e-3), "us": ("s", 1e-6), "ns": ("s", 1e-9), "ps": ("s", 1e-12),
           "min": ("s", 60), "h": ("s", 3600), "d": ("s", 86400),
           "m": ("m", 1), "km": ("m", 1e3), "B": ("b", 8), "b": ("b", 1), "KiB": ("b", 8192),
           "W": ("W", 1), "mW": ("W", 1e-3), "bps": ("bps", 1), "kbps": ("bps", 1e3), "Mbps": ("bps", 1e6),
           "dBm": ("dBm", 1), "dB": ("dB", 1), "deg": ("deg", 1), "mps": ("mps", 1), "J": ("J", 1)}
NUMAR = re.compile(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?nan|[-+]?inf)\s*([A-Za-z]*)$")


def dezghilimeaza(v):
    """Valoarea unei linii config/par: "\\"text\\"" -> text; "nan deg" -> nan deg."""
    v = v.strip()
    for _ in range(2):
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            v = v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return v


def cantitate(v):
    m = NUMAR.match(v.strip())
    if not m:
        return None
    x = float(m.group(1))
    u = m.group(2)
    if u == "":
        return (x, "")
    if u not in UNITATI:
        return None
    baza, f = UNITATI[u]
    return (x * f, baza)


def egale(a, b, nume=""):
    """a = valoarea ceruta (ini / specificatie), b = valoarea inregistrata."""
    a, b = dezghilimeaza(a), dezghilimeaza(b)
    if a == b:
        return True
    if re.fullmatch(r"[\d\s.+\-*/()eE]+", a) and re.search(r"\d\s*[-+*/]\s*\d", a):
        a = repr(eval(a, {"__builtins__": {}}))   # o expresie aritmetica din ini („0 + 1”, dupa ${repetition})
    if nume == "typename":        # .sca da numele complet (flora.LoRaPhy.LoRaLogNormalShadowing)
        return b.split(".")[-1] == a.split(".")[-1]
    m = re.match(r'^xmldoc\("([^"]+)"\)$', a)
    if m:                         # .sca: "<root>...</root> at /.../examples//../energyConsumptionParameters.xml:2"
        return ("/" + os.path.basename(m.group(1)) + ":") in b
    qa, qb = cantitate(a), cantitate(b)
    if qa and qb:
        if qa[1] != qb[1] and not (qa[1] == "" or qb[1] == ""):
            return False
        if math.isnan(qa[0]) and math.isnan(qb[0]):
            return True
        # liniile „par” scriu numerele cu 6 cifre semnificative (10948.02m -> 10948m, 1179055s -> 1.17906e+06s)
        return math.isclose(qa[0], qb[0], rel_tol=1e-5, abs_tol=1e-12)
    bools = {"true": "1", "false": "0", "1": "1", "0": "0"}
    if a.lower() in bools and b.lower() in bools:
        return bools[a.lower()] == bools[b.lower()]
    return re.sub(r"\s+", "", a) == re.sub(r"\s+", "", b) or expresii_egale(a, b)


# un numar din interiorul unei expresii, cu unitatea lipita; nu cifrele dintr-un nume (LoRa868, app0)
NUMAR_IN_EXPRESIE = re.compile(r"(?<![A-Za-z_\d.])((?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)([A-Za-z]*)")


def expresii_egale(a, b):
    """exponential(12.34285714s) cerut == exponential(12.3429s) inregistrat: si in expresii, linia „par”
    scrie numerele cu 6 cifre semnificative. Restul expresiei trebuie sa fie identic (fara spatii)."""
    def desparte(s):
        numere = []

        def inlocuieste(m):
            q = cantitate(m.group(1) + m.group(2))
            if q is None:                 # unitate necunoscuta: ramane text si se compara exact
                return m.group(0)
            numere.append(q)
            return "#"
        return NUMAR_IN_EXPRESIE.sub(inlocuieste, re.sub(r"\s+", "", s)), numere
    sa, na = desparte(a)
    sb, nb = desparte(b)
    if sa != sb or not na or len(na) != len(nb):
        return False
    return all(x[1] == y[1] and math.isclose(x[0], y[0], rel_tol=1e-5, abs_tol=1e-12) for x, y in zip(na, nb))


# ------------------------------------------------------------------------------------------- tipare OMNeT++
def tipar_regex(p):
    """Tiparul unei chei de ini OMNeT++ ca expresie regulata: ** orice, * orice fara punct, ? un caracter."""
    out, i = [], 0
    while i < len(p):
        if p.startswith("**", i):
            out.append(".*")
            i += 2
        elif p[i] == "*":
            out.append("[^.]*")
            i += 1
        elif p[i] == "?":
            out.append("[^.]")
            i += 1
        else:
            out.append(re.escape(p[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def generalizeaza(modul):
    """LoRaNetworkTest.loRaNodes[12].app[0] -> LoRaNetworkTest.loRaNodes[*].app[*]"""
    return re.sub(r"\[\d+\]", "[*]", modul)


def citeste_lista(path):
    """{cheie: (valoare, observatie)} din implicite_<sim>.tsv (coloanele cheie, valoare, observatie)."""
    d = {}
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i == 0 or not line.strip() or line.startswith("#"):
                continue
            q = line.rstrip("\n").split("\t")
            d[q[0]] = (q[1] if len(q) > 1 else "", q[2] if len(q) > 2 else "")
    return d


# ------------------------------------------------------------------------------------------- specificatia
def rulari(etapa, trafic):
    """[{nume, regim, brat, rata, T, D, B, repetitii, trafic, dosar}] din garlisi_rulari.tsv"""
    out = []
    with open(TOPO + "/garlisi_rulari.tsv") as f:
        cap = f.readline().rstrip("\n").split("\t")
        for line in f:
            r = dict(zip(cap, line.rstrip("\n").split("\t")))
            if r["etapa"] == etapa and r["trafic"] == trafic:
                out.append(dict(nume=r["nume"], regim=r["regim"], brat=r["brat"], rata=int(r["rata"]),
                                T=r["T_s"], D=r["durata_s"], B=r["buget_s"], repetitii=int(r["repetitii"]),
                                trafic=r["trafic"], dosar=r["dosar"]))
    return out


def brat_param(brat):
    """Bratele din P5: ADR, ADRopt, PERmax, eta, t, puterea (garda r, regula lucrarii)."""
    putere = brat == "adropt_limita_putere"
    return dict(adr=brat != "static", adropt=brat.startswith("adropt"), per="0.3" if "per03" in brat else "0.01",
                eta="8" if "marja" in brat else "0", prag="0.05" if "prag" in brat else "1",
                garda="0.3" if putere else "1", putere=putere)


def spec_flora(r):
    """[(tipar relativ la LoRaNetworkTest, valoare)] din SCENARIU_GARLISI.md §4, pentru o rulare."""
    b = brat_param(r["brat"])
    ue = r["regim"] == "ue"
    canale = "3" if ue else "1"
    tf = lambda x: "true" if x else "false"   # noqa: E731
    ns = "networkServer.app[0]."
    ed = "loRaNodes[*]."
    return [
        ("numberOfNodes", "268"), ("numberOfGateways", "1"),
        (ed + "mobility.initialZ", "0m"), ("loRaGW[0].mobility.initialX", "30000m"),
        ("loRaGW[0].mobility.initialY", "30000m"), ("loRaGW[0].mobility.initialZ", "0m"),
        ("LoRaMedium.pathLoss.typename", "LoRaLogNormalShadowing"), ("LoRaMedium.pathLoss.d0", "40m"),
        ("LoRaMedium.pathLoss.gamma", "2.9"), ("LoRaMedium.pathLoss.PL_d0_db", "66dB"),
        ("LoRaMedium.pathLoss.sigma", "2.449"), ("LoRaMedium.pathLoss.enableRayleighFading", "false"),
        ("LoRaMedium.pathLoss.fixedMeanSnrDb", "nan"),
        (ed + "app[0].initialLoRaTP", "14dBm"), (ed + "app[0].initialLoRaBW", "125kHz"),
        (ed + "app[0].initialLoRaCR", "1"), (ed + "app[0].initialLoRaCF", "868.1MHz"),
        (ed + "app[0].dataSize", "11B"), (ed + "app[0].numberOfPacketsToSend", "0"),
        (ed + "app[0].timeToFirstPacket", "exponential(%ss)" % r["T"]),
        (ed + "app[0].timeToNextPacket", "exponential(%ss)" % r["T"]),
        (ed + "app[0].minIntervalPerSF", tf(r["trafic"] == "flora")),
        (ed + "app[0].confirmedData", "false"), (ed + "app[0].numberOfChannels", canale),
        (ed + "app[0].enableFecEncoder", "false"), (ed + "app[0].evaluateADRinNode", tf(b["adr"])),
        (ed + "LoRaNic.mac.dutyCycleEnabled", tf(ue)), (ed + "LoRaNic.mac.dutyCyclePercent", "1"),
        (ed + "LoRaNic.mac.numberOfChannels", canale), (ed + "LoRaNic.mac.baseCF", "868.1MHz"),
        (ed + "LoRaNic.mac.headerLength", "9B"), (ed + "LoRaNic.mac.useAckEnabled", "false"),
        (ed + "LoRaNic.mac.deferFsmEntryActions", tf(r["trafic"] == "poisson")),
        (ed + "LoRaNic.mac.keepQueuedDuringDutyCycle", tf(r["trafic"] == "poisson")),
        (ed + "LoRaNic.queue.packetCapacity", "1"),
        (ns + "evaluateADRinServer", tf(b["adr"])), (ns + "enableADRopt", tf(b["adropt"])),
        (ns + "enableFEC", "false"), (ns + "adrMethod", "adropt" if b["adropt"] else "adrttn"),
        (ns + "adrDeviceMargin", "15"), (ns + "adrTtnCadence", "true"), (ns + "adrOptTrueSnr", "true"),
        (ns + "adrOptHistoryRange", "20"), (ns + "adrOptDecisionPeriod", "20"),
        (ns + "adrOptAlwaysSendDecision", "true"), (ns + "adrOptPerTarget", b["per"]),
        (ns + "adrOptDutyCycleBudget", r["B"] + "s"), (ns + "adrOptDutyCyclePayload", "20B"),
        (ns + "adrOptMarginEta", b["eta"]), (ns + "adrOptNbTransFloorPer", b["prag"]),
        (ns + "adrOptTxPowerPerRatio", b["garda"]), (ns + "adrOptTxPowerPaperRule", tf(b["putere"])),
        (ns + "adrOptEnablePowerControl", tf(b["putere"])), (ns + "adroptOptimizeTxPower", tf(b["putere"])),
    ]


def spec_flora_globale(r, etapa):
    return {"network": "flora.simulations.LoRaNetworkTest", "sim-time-limit": r["D"] + "s",
            "repeat": "1" if etapa == "proba" else "3", "seed-set": "${repetition}",
            "rng-class": "cMersenneTwister", "num-rngs": "1"}


def spec_ns3(r, rep, etapa):
    """{optiune: valoare} pentru toate optiunile date (SCENARIU_GARLISI.md §4 + implicitele adropt.cc)."""
    b = brat_param(r["brat"])
    unul = "true" if r["regim"] == "lucrare" else "false"
    tf = lambda x: "true" if x else "false"   # noqa: E731
    pref = "%s/%s/%s-rep%d" % (REZ["ns3"], r["dosar"], r["nume"], rep)
    s = dict(nDevices="268", nGateways="1", simTime=r["D"], pktInterval=r["T"], pktSize="11", initialTP="14",
             pathLossExponent="2.9", refDistance="40", refLoss="66", fadingModel="none", useNakagami="false",
             shadowingSigmaDb="2.449", topologyFile=TOPO + "/garlisi_topologie.csv", gwHeight="0",
             codingRate="1", autoLdro="true", fec="false", traffic=r["trafic"], singleChannel=unul,
             noDutyCycle=unul, edAdrBit=tf(b["adr"]),
             historyRange="20", adrDecisionPeriod="20", adrAlwaysSendDecision="true", adrDutyCycleBudget=r["B"],
             adrDutyCyclePayload="20", adrTtnCadence="true", deviceMargin="15", adrFallbackKeepTxPower="true",
             derSeriesBin="%.10g" % (float(r["D"]) / 2.0), rngSeed="1", rngRun=str(rep + 1),
             floraTxPowerTable="false", floraAdrAverage="false",
             enableAdr=tf(b["adr"]), adrType="ns3::AdrComponent" if r["brat"] == "adrstd" else "ns3::AdrOptComponent",
             perMax=b["per"], optimizeTxPower=tf(b["putere"]), adrMarginEta=b["eta"],
             adrTxPowerPerRatio=b["garda"], adrNbTransFloorPer=b["prag"], adrTxPowerPaperRule=tf(b["putere"]),
             floraAdrBackoff=tf(b["adr"]),
             # nefolosite aici: implicitele lui adropt.cc
             distanceBetweenNodes="4000", initialSF="12", rayleighDopplerHz="80", rayleighOscillators="20",
             fecRedundancy="2", fecWindow="32", fecDropPattern="", frameLogFile="", adrTxPowerStepDbm="2",
             # iesirile
             outputFile=pref + ".csv", derSeriesFile=pref + "_der.csv", edConfigLogFile=pref + "_edcfg.csv",
             attributeDumpFile=(pref + "_atribute.txt") if etapa == "proba" else "")
    return s


def topologie_ed():
    with open(TOPO + "/garlisi_topologie.json") as f:
        return json.load(f)["ed"]


# ------------------------------------------------------------------------------------------- FLoRa
def citeste_sca(path):
    """(config [(cheie, valoare)], par [(modul, nume, valoare)], attr {}, scalari {(modul, nume): valoare})"""
    config, par, attr, sc = [], [], {}, {}
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("par "):
                m = re.match(r"par (\S+) (\S+) (.*)$", line.rstrip("\n"))
                if m:
                    par.append((m.group(1), m.group(2), m.group(3)))
            elif line.startswith("config "):
                m = re.match(r"config (\S+) (.*)$", line.rstrip("\n"))
                if m:
                    config.append((m.group(1), m.group(2)))
            elif line.startswith("attr "):
                q = line.rstrip("\n").split(" ", 2)
                if len(q) == 3:
                    attr[q[1]] = q[2]
            elif line.startswith("scalar "):
                m = re.match(r'scalar (\S+) ("[^"]*"|\S+) (\S+)', line)
                if m:
                    sc[(m.group(1), m.group(2).strip('"'))] = m.group(3)
    return config, par, attr, sc


def adauga_include(config, attr):
    """Daca liniile „config” nu contin intrarile fisierelor incluse (include ...), le citeste din ini-ul rularii
    (attr inifile) si le pune in fata: in ini-urile noastre include-ul sta inaintea oricarei linii cu parametri,
    deci prima potrivire ramane aceeasi."""
    ini = dezghilimeaza(attr.get("inifile", ""))
    if not ini or not os.path.exists(ini):
        return config
    chei = {k for k, _v in config}
    noi = []
    with open(ini) as f:
        for line in f:
            m = re.match(r"^\s*include\s+(\S+)", line)
            if not m:
                continue
            inc = os.path.join(os.path.dirname(ini), m.group(1))
            if not os.path.exists(inc):
                continue
            with open(inc) as g:
                for l2 in g:
                    l2 = re.sub(r"\s+#.*$", "", l2.strip()) if not l2.lstrip().startswith("#") else ""
                    m2 = re.match(r"^(\S+)\s*=\s*(.+)$", l2)
                    if m2 and m2.group(1) not in chei:
                        noi.append((m2.group(1), m2.group(2).strip()))
    return noi + config


def verifica_flora_sca(path, r, etapa, lista, eds, colecteaza=None):
    """[(nivel, text)] pentru un .sca; colecteaza = {cheie generalizata: Counter(valori)} pentru --scrie-implicite"""
    probleme = []
    config, par, attr, sc = citeste_sca(path)
    config = adauga_include(config, attr)
    if not par:
        return [("ATENTIE", "%s: nicio linie „par” (param-recording oprit sau rulare neterminata)" % path)]
    if not any(k == "uniqueReceivedPackets" for (_m, k) in sc):
        probleme.append(("ATENTIE", "rulare neterminata (lipseste uniqueReceivedPackets)"))
    # o rulare oprita (Ctrl-C, kill) scrie totusi rezultatele si „Calling finish()”: jurnalul o arata
    lf = os.path.join(os.path.dirname(path), "logs", os.path.basename(path)[:-4] + ".log")
    if os.path.exists(lf):
        with open(lf, errors="replace") as f:
            jurnal = f.read()
        if "SIGINT or SIGTERM received" in jurnal or "Calling finish()" not in jurnal:
            probleme.append(("ATENTIE", "rulare oprita sau neterminata (jurnalul n-are un sfarsit normal)"))
    # liniile ini-ului care atribuie parametri, in ordine, indexate dupa numele parametrului
    atrib = []
    for i, (k, v) in enumerate(config):
        if "." not in k:
            continue
        ultim = k.rsplit(".", 1)[1]
        if ultim in OPTIUNI_OMNET or (":" in k and ultim in OPTIUNI_OMNET):
            continue
        if any(k.endswith("." + o) for o in OPTIUNI_OMNET):
            continue
        atrib.append((i, k, v, ultim, tipar_regex(k)))
    if not any(re.search(r"loRaNodes\[0\]\.mobility\.initialX", k) for (_i, k, _v, _u, _rx) in atrib):
        probleme.append(("ATENTIE", "liniile „config” nu contin include-ul garlisi_ed.ini.inc"))
    dupa_nume = collections.defaultdict(list)
    for a in atrib:
        dupa_nume[a[3]].append(a)
    potrivite = collections.Counter()
    efectiv = {}                       # cale completa -> valoare inregistrata
    gresite, implicite_lipsa, implicite_dif = [], collections.Counter(), collections.Counter()
    for modul, nume, val in par:
        cale = modul + "." + nume
        efectiv[cale] = val
        castig = None
        for a in dupa_nume.get(nume, []):
            if a[4].match(cale):
                castig = a
                break
        if castig is not None:
            potrivite[castig[0]] += 1
            if not egale(castig[2], val, nume):
                gresite.append("%s = %s, inregistrat %s" % (cale, dezghilimeaza(castig[2]), dezghilimeaza(val)))
            continue
        cheie = generalizeaza(modul) + "." + nume
        if colecteaza is not None:
            colecteaza[cheie][dezghilimeaza(val)] += 1
        if lista is None:
            continue
        if cheie not in lista:
            implicite_lipsa[cheie] += 1
        elif lista[cheie][0] != "*" and not egale(lista[cheie][0], val, nume):
            implicite_dif["%s: lista %s, inregistrat %s" % (cheie, lista[cheie][0], dezghilimeaza(val))] += 1
    moarte = [k for (i, k, _v, _u, _rx) in atrib if potrivite[i] == 0]
    for k in moarte:
        probleme.append(("ATENTIE", "F1 cheie moarta (nu atinge niciun parametru): %s" % k))
    for t in gresite[:20]:
        probleme.append(("ATENTIE", "F2 valoarea din ini nu s-a aplicat: " + t))
    if len(gresite) > 20:
        probleme.append(("ATENTIE", "F2 ... inca %d" % (len(gresite) - 20)))
    if lista is None:
        probleme.append(("ATENTIE", "F3 lipseste lista implicitelor revazute (implicite_flora.tsv): "
                                    "--scrie-implicite, apoi revizuirea"))
    else:
        for k, n in sorted(implicite_lipsa.items()):
            probleme.append(("ATENTIE", "F3 implicit nerevazut: %s (%d instante)" % (k, n)))
        for k, n in sorted(implicite_dif.items()):
            probleme.append(("ATENTIE", "F3 implicit diferit: %s (%d instante)" % (k, n)))
    # F4: specificatia si topologia (cautare dupa numele parametrului, apoi dupa tipar)
    dupa_param = collections.defaultdict(list)
    for c, x in efectiv.items():
        dupa_param[c.rsplit(".", 1)[1]].append((c, x))
    for tipar, v in spec_flora(r):
        rx = tipar_regex("LoRaNetworkTest." + tipar)
        gasite = [(c, x) for c, x in dupa_param.get(tipar.rsplit(".", 1)[-1], []) if rx.match(c)]
        if not gasite:
            probleme.append(("ATENTIE", "F4 parametrul specificatiei lipseste: %s" % tipar))
            continue
        rele = [c for c, x in gasite if not egale(v, x, tipar.rsplit(".", 1)[-1])]
        if rele:
            probleme.append(("ATENTIE", "F4 %s = %s cerut, %d din %d instante altfel (de ex. %s = %s)" % (
                tipar, v, len(rele), len(gasite), rele[0], dezghilimeaza(efectiv[rele[0]]))))
    glob_ini = dict((k, v) for k, v in config if "." not in k)
    glob_spec = spec_flora_globale(r, etapa)
    glob_spec["seed-set"] = dezghilimeaza(attr.get("repetition", "?"))   # .sca scrie ${repetition} inlocuit
    for k, v in glob_spec.items():
        if k not in glob_ini or not egale(v, glob_ini[k]):
            probleme.append(("ATENTIE", "F4 optiunea %s = %s cerut, ini-ul are %s" % (k, v, glob_ini.get(k))))
    rele = 0
    for e in eds:
        base = "LoRaNetworkTest.loRaNodes[%d]." % e["idx"]
        ok = (egale("%.3fm" % e["x"], efectiv.get(base + "mobility.initialX", "?"))
              and egale("%.3fm" % e["y"], efectiv.get(base + "mobility.initialY", "?"))
              and egale(str(e["sf"]), efectiv.get(base + "app[0].initialLoRaSF", "?")))
        rele += 0 if ok else 1
    if rele:
        probleme.append(("ATENTIE", "F4 %d ED cu pozitia sau SF-ul initial diferit de garlisi_topologie.json" % rele))
    if not probleme:
        probleme.append(("OK", "%d linii de ini aplicate, %d parametri inregistrati, %d implicite revazute" % (
            len(atrib), len(par), len(par) - sum(potrivite.values()))))
    return probleme


# ------------------------------------------------------------------------------------------- ns-3
def optiuni_adropt():
    with open(ADROPT_CC) as f:
        return set(re.findall(r'cmd\.AddValue\("([A-Za-z0-9_]+)"', f.read()))


def citeste_cmd(path):
    d, dubluri = {}, []
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            m = re.match(r"^--([^=]+)=(.*)$", line)
            if not m:
                continue
            if m.group(1) in d:
                dubluri.append(m.group(1))
            d[m.group(1)] = m.group(2)
    return d, dubluri


TIPURI_FOLOSITE = re.compile(r"Lora|Lorawan|Adr|EndDevice|Gateway|NetworkServer|NetworkController|NetworkStatus|"
                             r"Forwarder|Fec|Flora|Propagation|Mobility|Energy|Sender|Simulator|Scheduler|"
                             r"RandomVariable|RngStream|PointToPoint|Node|Channel|Queue|Application|Packet")


def citeste_atribute(path):
    """[(tip, cheie, valoare)]: tip = default / global / value; cheia unei valori are indicii generalizati."""
    out = []
    with open(path, errors="replace") as f:
        for line in f:
            m = re.match(r'^(default|global|value) (\S+) "(.*)"\s*$', line.rstrip("\n"))
            if not m:
                continue
            tip, k, v = m.groups()
            out.append((tip, k, v))
    return out


def cheie_ns3(tip, k):
    if tip == "value":
        return "value " + re.sub(r"/\d+(?=/|$)", "/*", k)
    return tip + " " + k


def verifica_ns3(pref, r, rep, etapa, lista, eds, sursa, colecteaza=None):
    probleme = []
    if not os.path.exists(pref + ".cmd"):
        return [("ATENTIE", "lipseste %s.cmd" % pref)]
    cmd, dubluri = citeste_cmd(pref + ".cmd")
    for d in dubluri:
        probleme.append(("ATENTIE", "N1 optiune data de doua ori: --%s" % d))
    # optiunile cu implicitul gol, cand le vrem goale, raman nedate: ns-3 respinge „--optiune=” fara valoare
    goale = {o for o, v in spec_ns3(r, rep, etapa).items() if v == ""}
    lipsa = sorted(sursa - NEDATE_NS3 - goale - set(cmd))
    straine = sorted(set(cmd) - sursa)
    nedate_date = sorted(NEDATE_NS3 & set(cmd))
    for o in lipsa:
        probleme.append(("ATENTIE", "N1 optiune lipsa: --%s" % o))
    for o in straine:
        probleme.append(("ATENTIE", "N1 optiune necunoscuta lui adropt.cc: --%s" % o))
    for o in nedate_date:
        probleme.append(("ATENTIE", "N1 --%s e data, dar trebuie lasata la NaN (modul topologie)" % o))
    for o, v in spec_ns3(r, rep, etapa).items():
        if o not in cmd:
            continue
        if not egale(v, cmd[o]):
            probleme.append(("ATENTIE", "N2 --%s=%s, specificatia cere %s" % (o, cmd[o], v)))
    nespec = sorted(set(cmd) - set(spec_ns3(r, rep, etapa)))
    for o in nespec:
        probleme.append(("ATENTIE", "N2 --%s nu are valoare in specificatie (de adaugat in verifica.py)" % o))
    if not os.path.exists(pref + ".csv"):
        probleme.append(("ATENTIE", "rulare neterminata (lipseste %s.csv)" % os.path.basename(pref)))
    atr = pref + "_atribute.txt"
    if etapa == "proba":
        if not os.path.exists(atr):
            probleme.append(("ATENTIE", "N3 lipseste %s (--attributeDumpFile)" % os.path.basename(atr)))
        else:
            linii = citeste_atribute(atr)
            vazute = collections.defaultdict(collections.Counter)
            for tip, k, v in linii:
                if tip == "default" and not TIPURI_FOLOSITE.search(k):
                    continue
                vazute[cheie_ns3(tip, k)][v] += 1
            if colecteaza is not None:
                for k, c in vazute.items():
                    colecteaza[k].update(c)
            if lista is None:
                probleme.append(("ATENTIE", "N3 lipseste lista revazuta (implicite_ns3.tsv): --scrie-implicite"))
            else:
                for k, c in sorted(vazute.items()):
                    if k not in lista:
                        probleme.append(("ATENTIE", "N3 atribut nerevazut: %s = %s" % (k, ", ".join(sorted(c)[:3]))))
                    elif lista[k][0] != "*":
                        alt = [v for v in c if not egale(lista[k][0], v)]
                        if alt:
                            probleme.append(("ATENTIE", "N3 %s: lista %s, rularea %s" % (k, lista[k][0], alt[0])))
            # N4: pozitia, SF-ul initial (DataRate = 12 - SF) si bitul ADR al fiecarui ED, din liniile „value”
            # (caile: /$ns3::NodeListPriv/NodeList/<n>/$ns3::Node/...; ED-urile sunt nodurile 0 ... 267)
            nod = r"^(?:/\$ns3::NodeListPriv)?/NodeList/(\d+)/(?:\$ns3::Node/)?"
            poz, dr, adr = {}, {}, {}
            for tip, k, v in linii:
                if tip != "value":
                    continue
                m = re.match(nod + r"\$ns3::\w*MobilityModel/Position$", k)
                if m:
                    poz[int(m.group(1))] = v
                m = re.match(nod + r"DeviceList/0/\$ns3::LoraNetDevice/Mac/.*/(DataRate|ADR)$", k)
                if m:
                    (dr if m.group(2) == "DataRate" else adr)[int(m.group(1))] = v
            adr_cerut = "true" if brat_param(r["brat"])["adr"] else "false"
            # ED-urile sunt nodurile cu MAC de ED, in ordinea id-urilor (nodul 0 e GW-ul: ED k = nodul k + 1),
            # in aceeasi ordine ca randurile ED din topologie
            noduri_ed = sorted(dr)
            if len(noduri_ed) != len(eds):
                probleme.append(("ATENTIE", "N4 %d noduri cu MAC de ED, nu %d" % (len(noduri_ed), len(eds))))
            rele = rele_adr = 0
            for e, n in zip(eds, noduri_ed):
                p = poz.get(n)
                q = [float(x) for x in p.split(":")] if p else None
                # Vector se scrie cu 6 cifre semnificative (30297.5:30189.4:0)
                aproape = lambda a, b: abs(a - b) <= max(1e-3, 1e-5 * abs(b))   # noqa: E731
                ok = q is not None and aproape(q[0], e["x"]) and aproape(q[1], e["y"]) and abs(q[2]) < 1e-9
                ok = ok and dr.get(n) == str(12 - e["sf"])
                rele += 0 if ok else 1
                rele_adr += 0 if adr.get(n) == adr_cerut else 1
            if rele:
                probleme.append(("ATENTIE", "N4 %d ED cu pozitia sau SF-ul initial diferit de topologie "
                                            "(pozitii gasite: %d, DataRate gasit: %d)" % (rele, len(poz), len(dr))))
            if rele_adr:
                probleme.append(("ATENTIE", "N4 %d ED cu bitul ADR diferit de %s (--edAdrBit; gasite: %d)" % (
                    rele_adr, adr_cerut, len(adr))))
    if not probleme:
        probleme.append(("OK", "%d optiuni date, %d nedate (NaN), %d nedate cu implicitul gol%s" % (
            len(cmd), len(NEDATE_NS3), len(goale - set(cmd)), ", atributele revazute" if etapa == "proba" else "")))
    return probleme


# ------------------------------------------------------------------------------------------- CLI
def scrie_lista(path, colectat, veche):
    with open(path, "w", encoding="utf-8") as f:
        f.write("cheie\tvaloare\tobservatie\n")
        for k in sorted(colectat):
            c = colectat[k]
            v = next(iter(c)) if len(c) == 1 else "*"
            obs = veche[k][1] if veche and k in veche else ("variaza: %d valori" % len(c) if len(c) > 1 else "")
            f.write("%s\t%s\t%s\n" % (k, v, obs))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scenariu", choices=["garlisi"])
    ap.add_argument("--sim", choices=["flora", "ns3", "ambele"], default="ambele")
    ap.add_argument("--etapa", choices=["proba", "lucrare", "ue"], default="proba")
    ap.add_argument("--trafic", choices=["poisson", "flora"], default="poisson")
    ap.add_argument("--scrie-implicite", action="store_true")
    a = ap.parse_args(argv)
    sims = ["flora", "ns3"] if a.sim == "ambele" else [a.sim]
    eds = topologie_ed()
    os.makedirs(RAPOARTE, exist_ok=True)
    atentie = 0
    for sim in sims:
        lista_path = os.path.join(AICI, "implicite_%s.tsv" % sim)
        lista = citeste_lista(lista_path)
        colectat = collections.defaultdict(collections.Counter) if a.scrie_implicite else None
        sursa = optiuni_adropt() if sim == "ns3" else None
        linii = ["Verificarea parametrilor: garlisi, %s, etapa %s, trafic %s (lista implicitelor: %s)" % (
            sim, a.etapa, a.trafic, lista_path if lista is not None else "LIPSESTE")]
        lipsa = 0
        for r in rulari(a.etapa, a.trafic):
            for rep in range(r["repetitii"]):
                if sim == "flora":
                    f = "%s/%s/%s-rep%d.sca" % (REZ["flora"], r["dosar"], r["nume"], rep)
                    if not os.path.exists(f):
                        lipsa += 1
                        continue
                    pr = verifica_flora_sca(f, r, a.etapa, lista, eds, colectat)
                else:
                    pref = "%s/%s/%s-rep%d" % (REZ["ns3"], r["dosar"], r["nume"], rep)
                    if not os.path.exists(pref + ".cmd"):
                        lipsa += 1
                        continue
                    pr = verifica_ns3(pref, r, rep, a.etapa, lista, eds, sursa, colectat)
                for nivel, text in pr:
                    linii.append("  %-7s %s rep %d: %s" % (nivel, r["nume"], rep, text))
                    atentie += nivel != "OK"
        if lipsa:
            linii.append("  INFO    %d rulari ale etapei n-au rezultate inca" % lipsa)
        if a.scrie_implicite and colectat:
            nou = lista_path + ".nou"
            scrie_lista(nou, colectat, lista)
            linii.append("  INFO    lista implicitelor scrisa: %s (%d chei); de revazut si redenumit" % (nou, len(colectat)))
        text = "\n".join(linii)
        print(text)
        with open(os.path.join(RAPOARTE, "garlisi_%s_%s_%s.txt" % (a.etapa, a.trafic, sim)), "w",
                  encoding="utf-8") as f:
            f.write(text + "\n")
    return 1 if atentie else 0


if __name__ == "__main__":
    sys.exit(main())
