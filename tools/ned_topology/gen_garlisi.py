# -*- coding: utf-8 -*-
"""Scenariul Garlisi 2021 (268 de contoare de apa, EXPLoRa-C): topologia comuna, ini-urile FLoRa si lista rularilor.

Specificatia, aprobata de utilizator pe 2026-11-17: ~/dev/documente/SCENARIU_GARLISI.md (deciziile 1-4,
propunerile P1-P6). Lucrarea: Garlisi, Tinnirello, Bianchi, Cuomo, IEEE Trans. Wireless Commun. 20(3), 2021,
DOI 10.1109/TWC.2020.3038638.

    python3 gen_garlisi.py

Scrie (se suprascriu la fiecare rulare; nu se editeaza de mana):
  scripturi/ned_topology/garlisi_topologie.csv   268 ED + 1 GW, coloanele kind,forNgw,idx,x,y,z,sf,tp (ns-3)
  scripturi/ned_topology/garlisi_topologie.json  pe ED: RSSI mediu, distanta, SF-ul P1 (analiza, verificarea)
  scripturi/ned_topology/garlisi_rulari.tsv      o linie pe etapa si rulare: regimul, bratul, rata, T, durata,
                                                 bugetul ADRopt, repetitiile (rulatorul ns-3 si verificarea)
  omnet/flora/simulations/examples/garlisi_ed.ini.inc   pozitiile si SF-ul fiecarui ED (FLoRa)
  omnet/flora/simulations/examples/garlisi_<etapa>_<regim>_<brat>_r<rata>.ini, garlisi_<etapa>.lista

Etapele:
  proba     toate bratele ambelor regimuri, ratele 18 si 8000 de pachete pe zi pe ED, o repetitie (16 rulari)
  lucrare   regimul „ca in lucrare” (fara ciclu de functionare, un canal): numai alocarea statica, 9 rate, 3 rep.
  ue        regimul UE (ciclul de 1 %, trei canale): cele 7 brate din P5, 9 rate, 3 repetitii
Numele unei rulari: <regim>_<brat>_r<rata>, acelasi in ns-3 si in FLoRa (rezultatele <nume>-rep<k>.*).

Topologia (decizia 4, P1): un GW in (30 km, 30 km); cele 268 de ED au RSSI-urile medii din histograma Fig. 9-a
(cosuri de 5 dB, numarul de ED citit pe figura la 400 dpi, suma 268), distribuite uniform in cos; distanta vine
din atenuare (14 dBm, PL(40 m) = 66 dB, exponent 2,9), unghiul din spirala cu unghiul de aur; inaltimea 0 m
(distante in plan, ca LoRaSim). SF-ul static: cel mai mic SF cu RSSI + 117 - prag(SF) >= 10 dB, altfel SF12.

A doua jumatate a rularii (P4) in FLoRa: toti contorii FLoRa, in afara de numReceivedFromNode, sar peste
warmup-period, deci warmup-ul ar sterge DER-ul pe toata rularea. Nu-l folosim: inregistram doi vectori numai de
la D/2 (vector-recording-intervals), LoRa_AppPacketSent pe ED si LoRa_ServerPacketReceived la server, si le
numaram valorile. ns-3 da acelasi lucru cu --derSeriesFile si --derSeriesBin = D/2.
"""
import json
import math
import os

DEV = "/home/andrei/dev"
EX = DEV + "/omnet/flora/simulations/examples"
TOPO = DEV + "/scripturi/ned_topology"
REZ = DEV + "/rezultate/flora/garlisi"

# --- lucrarea (SCENARIU_GARLISI.md §1) ---
HIST_LO = [-135, -130, -125, -120, -115, -110, -105, -100, -95, -90, -85, -80]   # marginea de jos a cosului, dBm
HIST_N = [2, 15, 15, 19, 60, 60, 45, 24, 14, 6, 6, 2]                             # ED pe cos (Fig. 9-a), suma 268
COS_DB = 5.0
TX_DBM = 14.0
D0_M, PL_D0_DB, ETA = 40.0, 66.0, 2.9
SIGMA_DB = 2.449                              # sigma^2 = 6 dB^2 -> 2,449 dB, aceeasi cifra in ambele simulatoare
RATE = [18, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000]   # pachete pe zi pe ED (Fig. 9-b)
# --- deciziile si propunerile ---
GW_XY = (30000.0, 30000.0)
LATURA = 60000                                # aria FLoRa 0 ... 60 km pe fiecare axa
ZGOMOT_DBM = -117.0                           # SNR = RSSI + 117 dB, ca ADRopt / ADR-TTN
PRAG_SNR = {7: -7.5, 8: -10.0, 9: -12.5, 10: -15.0, 11: -17.5, 12: -20.0}
MARJA_P1_DB = 10.0
UNGHI_AUR = math.pi * (3.0 - math.sqrt(5.0))
DURATA_LUCRARE_S = 4 * 3600.0                 # Tabelul I
PACHETE_UE = 200                              # P4: regimul UE dureaza max(4 h, 200 de intervale medii)
REPETITII = 3
RATE_PROBA = [18, 8000]
DATE_B = 11                                   # P6: 9 B antet + 11 B date = cadrul PHY de 20 B
CADRU_B = 20

# Traficul (G9, hotararea utilizatorului 2026-11-17: ce are lucrarea, ca optiune in ambele simulatoare, fara sa
# fim obligati la ea): poisson = intervale exponential(T) fara minim (ca LoRaSim / lucrarea; FLoRa
# minIntervalPerSF = false, ns-3 --traffic=poisson); flora = minimul pe SF al SimpleLoRaApp (7,808 ... 171,2128 s).
# Sufixul folderului rezultatelor: <etapa> pentru poisson, <etapa>_traficflora pentru flora.
TRAFICURI = {"poisson": "", "flora": "_traficflora"}

# Bratele (P5)
BRATE_LUCRARE = ["static"]
BRATE_UE = ["static", "adrstd", "adropt_limita", "adropt_limita_marja", "adropt_limita_putere",
            "adropt_limita_per03", "adropt_limita_per03_prag"]


def fnum(x):
    """Un numar scris la fel in ini-ul FLoRa si pe linia de comanda ns-3 (10 cifre semnificative)."""
    return "%.10g" % x


def topologie():
    """[(idx, x, y, rssi, d, sf)], ED-urile de la cel mai puternic la cel mai slab."""
    eds = []
    for lo, n in sorted(zip(HIST_LO, HIST_N), reverse=True):
        hi = lo + COS_DB
        for k in range(n):
            eds.append(hi - (k + 0.5) * COS_DB / n)
    out = []
    for i, rssi in enumerate(eds):
        pl = TX_DBM - rssi
        d = D0_M * 10.0 ** ((pl - PL_D0_DB) / (10.0 * ETA))
        th = i * UNGHI_AUR
        x = round(GW_XY[0] + d * math.cos(th), 3)
        y = round(GW_XY[1] + d * math.sin(th), 3)
        snr = rssi - ZGOMOT_DBM
        sf = next((s for s in range(7, 13) if snr - PRAG_SNR[s] >= MARJA_P1_DB), 12)
        out.append((i, x, y, rssi, d, sf))
    assert len(out) == sum(HIST_N) == 268
    return out


def scrie_topologia(eds):
    csv = ["kind,forNgw,idx,x,y,z,sf,tp"]
    csv += ["ED,,%d,%.3f,%.3f,0,%d,%g" % (i, x, y, sf, TX_DBM) for i, x, y, _, _, sf in eds]
    csv.append("GW,1,0,%.3f,%.3f,0,," % GW_XY)
    scrie(TOPO + "/garlisi_topologie.csv", "\n".join(csv) + "\n")
    scrie(TOPO + "/garlisi_topologie.json", json.dumps(
        {"sursa": "gen_garlisi.py; Fig. 9-a din Garlisi et al. 2021",
         "gw": GW_XY, "tx_dbm": TX_DBM, "d0_m": D0_M, "pl_d0_db": PL_D0_DB, "eta": ETA,
         "marja_p1_db": MARJA_P1_DB,
         "ed": [{"idx": i, "x": x, "y": y, "rssi_mediu_dbm": round(r, 4), "d_m": round(d, 3), "sf": sf}
                for i, x, y, r, d, sf in eds]}, indent=1) + "\n")
    inc = ["# generat de scripturi/ned_topology/gen_garlisi.py (nu edita de mana): pozitia si SF-ul static",
           "# (P1) ale fiecaruia dintre cele 268 de ED; inclus inaintea liniilor cu *, ca sa castige."]
    for i, x, y, _, _, sf in eds:
        inc += ["**.loRaNodes[%d].mobility.initialX = %.3fm" % (i, x),
                "**.loRaNodes[%d].mobility.initialY = %.3fm" % (i, y),
                "**.loRaNodes[%d].app[0].initialLoRaSF = %d" % (i, sf)]
    scrie(EX + "/garlisi_ed.ini.inc", "\n".join(inc) + "\n")


def interval_s(rata):
    return 86400.0 / rata


def durata_s(regim, rata):
    if regim == "lucrare":
        return DURATA_LUCRARE_S
    return max(DURATA_LUCRARE_S, PACHETE_UE * interval_s(rata))


def setari_server(brat, buget_s):
    """Parametrii ADR ai serverului si ai ED-ului FLoRa pentru un brat (toti, in fiecare ini)."""
    adr = brat != "static"
    adropt = brat.startswith("adropt")
    putere = brat == "adropt_limita_putere"
    per = 0.3 if "per03" in brat else 0.01
    eta = 8 if "marja" in brat else 0
    prag = 0.05 if "prag" in brat else 1.0
    garda = 0.3 if putere else 1.0
    da = lambda b: "true" if b else "false"   # noqa: E731
    ns = "**.networkServer.app[0]."
    return [
        "# ADR: bratul %s" % brat,
        ns + "evaluateADRinServer = %s" % da(adr),
        "**.loRaNodes[*].app[0].evaluateADRinNode = %s   # revenirea ADR din ED (ADR_ACK 64 + 32)" % da(adr),
        ns + "adrMethod = \"%s\"" % ("adropt" if adropt else "adrttn"),
        ns + "adrDeviceMargin = 15",
        ns + "adrTtnCadence = true",
        ns + "adrFloraCombining = \"max\"   # numai pentru adrMethod \"flora\", nefolosit aici",
        ns + "adrOptTrueSnr = true",
        ns + "adrOptNoiseFloorDbm = -117",
        ns + "adrOptWarmupFrames = 0",
        ns + "adrOptLogSnrFeed = false",
        ns + "enableADRopt = %s" % da(adropt),
        ns + "enableFEC = false",
        ns + "adrOptHistoryRange = 20",
        ns + "adrOptPerTarget = %g   # fara codare" % per,
        ns + "adrOptFecPerTarget = 0.3   # nefolosit (enableFEC = false)",
        ns + "adrOptEnablePowerControl = %s" % da(putere),
        ns + "adrOptPayloadSize = %dB   # nefolosit de cautare" % DATE_B,
        ns + "adrOptMinTxPower = 2dBm",
        ns + "adrOptMaxTxPower = 14dBm",
        ns + "adrOptMinNbTrans = 1",
        ns + "adrOptMaxNbTrans = 3",
        ns + "adrOptMarginEta = %g" % eta,
        ns + "adrOptTxPowerPerRatio = %g" % garda,
        ns + "adrOptTxPowerPaperRule = %s" % da(putere),
        ns + "adrOptNbTransFloorPer = %g" % prag,
        ns + "adrOptDutyCycleBudget = %ss   # 1 %% x intervalul mediu (numai ADRopt)" % fnum(buget_s),
        ns + "adrOptDutyCyclePayload = %dB   # cadrul PHY" % CADRU_B,
        ns + "adrOptDecisionPeriod = 20",
        ns + "adrOptAlwaysSendDecision = true",
        "# numele vechi (enableADRopt le suprascrie, in afara de pasul de putere si de cautarea pe putere)",
        ns + "adroptHistoryRange = 20",
        ns + "adroptPerMax = %g" % per,
        ns + "adroptMinTxPowerDbm = 2",
        ns + "adroptMaxTxPowerDbm = 14",
        ns + "adroptTxPowerStepDbm = 2",
        ns + "adroptAllowTxPowerReduction = %s" % da(putere),
        ns + "adroptOptimizeTxPower = %s" % da(putere),
    ]


def ini(etapa, regim, brat, rata, trafic):
    T = interval_s(rata)
    dur = durata_s(regim, rata)
    ue = regim == "ue"
    canale = 3 if ue else 1
    nume = "%s_%s_r%d" % (regim, brat, rata)
    dosar = etapa + TRAFICURI[trafic]
    L = [
        "# generat de scripturi/ned_topology/gen_garlisi.py (nu edita de mana)",
        "# Garlisi et al. 2021, contoarele de apa: etapa %s, traficul %s, regimul %s, bratul %s, %d pachete pe zi"
        " pe ED" % (etapa, trafic, regim, brat, rata),
        "# Specificatia: ~/dev/documente/SCENARIU_GARLISI.md. Parametrii modelului sunt scrisi aici; restul,",
        "# cu valorile lor, se verifica din liniile „par” ale .sca (scripturi/tools/verifica_parametri).",
        "[General]",
        "network = flora.simulations.LoRaNetworkTest",
        "output-scalar-file = %s/%s/%s-rep${repetition}.sca" % (REZ, dosar, nume),
        "output-vector-file = %s/%s/%s-rep${repetition}.vec" % (REZ, dosar, nume),
        "cmdenv-express-mode = true",
        "**.cmdenv-log-level = off",
        "# a doua jumatate (P4): doi vectori, inregistrati numai de la D/2; nimic altceva in .vec",
        "**.loRaNodes[*].app[0].LoRa_AppPacketSent.result-recording-modes = count,vector",
        "**.networkServer.app[0].LoRa_ServerPacketReceived.result-recording-modes = count,vector",
        "**.LoRa_AppPacketSent:vector.vector-recording = true",
        "**.LoRa_ServerPacketReceived:vector.vector-recording = true",
        "**.vector-recording-intervals = %ss.." % fnum(dur / 2.0),
        "**.vector-record-eventnumbers = false",
        "**.vector-recording = false",
        "**.scalar-recording = true",
        "**.param-recording = true",
        "rng-class = \"cMersenneTwister\"",
        "num-rngs = 1",
        "seed-set = ${repetition}",
        "repeat = %d" % (1 if etapa == "proba" else REPETITII),
        "sim-time-limit = %ss" % fnum(dur),
        "simtime-resolution = -11",
        "",
        "# pozitiile si SF-ul static al fiecarui ED, inaintea liniilor cu * (prima linie potrivita castiga)",
        "include garlisi_ed.ini.inc",
        "",
        "# topologia (decizia 4): 268 de ED, un GW in centru, totul la inaltimea 0",
        "**.numberOfNodes = 268",
        "**.numberOfGateways = 1",
        "**.constraintAreaMinX = 0m",
        "**.constraintAreaMinY = 0m",
        "**.constraintAreaMinZ = 0m",
        "**.constraintAreaMaxX = %dm" % LATURA,
        "**.constraintAreaMaxY = %dm" % LATURA,
        "**.constraintAreaMaxZ = 0m",
        "**.loRaNodes[*].mobility.initFromDisplayString = false",
        "**.loRaNodes[*].mobility.initialZ = 0m",
        "**.loRaGW[*].mobility.initFromDisplayString = false",
        "**.loRaGW[0].mobility.initialX = %.3fm" % GW_XY[0],
        "**.loRaGW[0].mobility.initialY = %.3fm" % GW_XY[1],
        "**.loRaGW[0].mobility.initialZ = 0m",
        "",
        "# propagarea (Tabelul I + §VI-C): log-distanta, umbrire la fiecare cadru si receptor, fara estompare",
        "**.LoRaMedium.pathLoss.typename = \"LoRaLogNormalShadowing\"",
        "**.LoRaMedium.pathLoss.d0 = %gm" % D0_M,
        "**.LoRaMedium.pathLoss.PL_d0_db = %gdB" % PL_D0_DB,
        "**.LoRaMedium.pathLoss.gamma = %g" % ETA,
        "**.LoRaMedium.pathLoss.sigma = %g" % SIGMA_DB,
        "**.LoRaMedium.pathLoss.enableRayleighFading = false",
        "**.LoRaMedium.pathLoss.fixedMeanSnrDb = nan",
        "**.LoRaMedium.pathLoss.fixedTxPowerDbm = 14",
        "**.LoRaMedium.propagation.typename = \"ConstantSpeedPropagation\"",
        "**.LoRaMedium.analogModel.typename = \"LoRaAnalogModel\"",
        "**.LoRaMedium.analogModel.ignorePartialInterference = false",
        "**.LoRaMedium.backgroundNoise.power = -96.616dBm   # implicitul FLoRa, scris explicit",
        # (backgroundNoise.dimensions, pus si de LoRaMedium.ned, nu exista in DimensionalBackgroundNoise din INET 4.4:
        # cheie moarta, gasita de verificare in proba din 2026-11-17)
        "**.radio.radioMediumModule = \"LoRaMedium\"",
        "**.maxTransmissionDuration = 4s",
        "**.energyDetection = -110dBm",
        "**.alohaChannelModel = false",
        "**.minInterferenceTime = 0s",
        "",
        "# ED: radioul, traficul Poisson, cadrul de 20 B (P6), canalele (P3), ciclul (regimul)",
        "**.loRaNodes[*].numApps = 1",
        "**.loRaNodes[*].app[0].typename = \"SimpleLoRaApp\"",
        "**.loRaNodes[*].app[0].initialLoRaTP = %gdBm" % TX_DBM,
        "**.loRaNodes[*].app[0].initialLoRaBW = 125kHz",
        "**.loRaNodes[*].app[0].initialLoRaCR = 1   # CR 4/5 la toate SF-urile (P2)",
        "**.loRaNodes[*].app[0].initialLoRaCF = 868.1MHz",
        "**.loRaNodes[*].app[0].initialUseHeader = true   # antet explicit, ca LoRaWAN",
        "**.loRaNodes[*].app[0].dataSize = %dB" % DATE_B,
        "**.loRaNodes[*].app[0].numberOfPacketsToSend = 0   # nelimitat (implicitul e 1)",
        "**.loRaNodes[*].app[0].timeToFirstPacket = exponential(%ss)" % fnum(T),
        "**.loRaNodes[*].app[0].timeToNextPacket = exponential(%ss)" % fnum(T),
        "**.loRaNodes[*].app[0].minIntervalPerSF = %s   # traficul %s (G9)" % (
            "true" if trafic == "flora" else "false", trafic),
        "**.loRaNodes[*].app[0].confirmedData = false",
        "**.loRaNodes[*].app[0].numberOfChannels = %d" % canale,
        "**.loRaNodes[*].app[0].nbTransRepetitionDelay = 0s   # implicitul fork-ului, scris explicit",
        "**.loRaNodes[*].app[0].enableFecEncoder = false",
        "**.loRaNodes[*].app[0].fecWindowSize = 32   # nefolosit (fara codare)",
        "**.loRaNodes[*].app[0].fecRedundancy = 2   # nefolosit",
        "**.loRaNodes[*].app[0].fecPayloadSize = 15B   # nefolosit",
        "**.loRaNodes[*].app[0].fecDropPattern = \"\"   # nefolosit",
        "**.loRaNodes[*].LoRaNic.mac.numberOfChannels = %d" % canale,
        "**.loRaNodes[*].LoRaNic.mac.baseCF = 868.1MHz",
        "**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = %s" % ("true" if ue else "false"),
        "**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1",
        "**.loRaNodes[*].LoRaNic.mac.useAckEnabled = false",
        "**.loRaNodes[*].LoRaNic.mac.maxRetry = 8",
        "**.loRaNodes[*].LoRaNic.mac.headerLength = 9B",
        # D11 (2026-11-17): cu traficul Poisson, pachetele sosesc si cat ED-ul e ocupat (~4 s dupa fiecare
        # uplink); fara corectii, MAC-ul FLoRa le trimite de doua ori (oprire) sau le sterge in pauza de 1 %.
        # Corectiile sunt optionale in flora_fec128 (implicit oprite = FLoRa); traficul FLoRa nu le cere.
        "**.loRaNodes[*].LoRaNic.mac.deferFsmEntryActions = %s   # ca FLoRa 1.3.2 (FSMA_Delay_Action)" % (
            "true" if trafic == "poisson" else "false"),
        "**.loRaNodes[*].LoRaNic.mac.keepQueuedDuringDutyCycle = %s   # pachetul asteapta sfarsitul pauzei" % (
            "true" if trafic == "poisson" else "false"),
        "**.loRaNodes[*].LoRaNic.queue.packetCapacity = 1",
        "**.loRaNodes[*].LoRaNic.radio.energyConsumer.typename = \"LoRaEnergyConsumer\"",
        "**.loRaNodes[*].**.energySourceModule = \"^.IdealEpEnergyStorage\"",
        "**.loRaNodes[*].LoRaNic.radio.energyConsumer.configFile = xmldoc(\"../energyConsumptionParameters.xml\")",
        "",
        "# GW si serverul de retea",
        "**.loRaGW[*].numUdpApps = 1",
        "**.loRaGW[*].packetForwarder.localPort = 2000",
        "**.loRaGW[*].packetForwarder.destPort = 1000",
        "**.loRaGW[*].packetForwarder.destAddresses = \"networkServer\"",
        "**.loRaGW[*].packetForwarder.localAddress = \"\"",
        "**.LoRaGWNic.radio.iAmGateway = true",
        "**.networkServer.numApps = 1",
        "**.networkServer.app[0].typename = \"NetworkServerApp\"",
        "**.networkServer.app[0].destPort = 2000",
        "**.networkServer.app[0].localPort = 1000",
        "**.networkServer.app[0].localAddress = \"\"",
        "**.networkServer.app[0].headerLength = 8B   # implicitul FLoRa, scris explicit",
        "",
    ] + setari_server(brat, 0.01 * T) + [
        "",
        "**.displayAddresses = false",
        "LoRaNetworkTest.**.radio.separateTransmissionParts = false",
        "LoRaNetworkTest.**.radio.separateReceptionParts = false",
        "**.ipv4Delayer.config = xmldoc(\"../cloudDelays.xml\")",
    ]
    return nume, "\n".join(L) + "\n"


def etape():
    return {
        "proba": [("lucrare", b, r) for b in BRATE_LUCRARE for r in RATE_PROBA]
                 + [("ue", b, r) for b in BRATE_UE for r in RATE_PROBA],
        "lucrare": [("lucrare", b, r) for b in BRATE_LUCRARE for r in RATE],
        "ue": [("ue", b, r) for b in BRATE_UE for r in RATE],
    }


def scrie(path, text):
    """Scrie numai daca s-a schimbat, printr-un fisier temporar: o rulare FLoRa care citeste chiar atunci
    ini-ul (alta etapa, pornita in paralel) vede fie versiunea veche, fie pe cea noua, niciodata una trunchiata."""
    if os.path.exists(path):
        with open(path) as f:
            if f.read() == text:
                return
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def main():
    eds = topologie()
    scrie_topologia(eds)
    rulari = ["etapa\ttrafic\tdosar\tnume\tregim\tbrat\trata\tT_s\tdurata_s\tbuget_s\trepetitii"]
    scrise = set()
    for etapa, lista in etape().items():
        for trafic, suf in TRAFICURI.items():
            dosar = etapa + suf
            fis = []
            for regim, brat, rata in lista:
                nume, text = ini(etapa, regim, brat, rata, trafic)
                f = "garlisi_%s_%s.ini" % (dosar, nume)
                scrie(os.path.join(EX, f), text)
                fis.append(f)
                T = interval_s(rata)
                rulari.append("\t".join([etapa, trafic, dosar, nume, regim, brat, str(rata), fnum(T),
                                         fnum(durata_s(regim, rata)), fnum(0.01 * T),
                                         str(1 if etapa == "proba" else REPETITII)]))
            scrie(os.path.join(EX, "garlisi_%s.lista" % dosar), "\n".join(fis) + "\n")
            scrise.update(fis + ["garlisi_%s.lista" % dosar])
    scrie(TOPO + "/garlisi_rulari.tsv", "\n".join(rulari) + "\n")
    # ini-urile si listele ramase de la o versiune anterioara a acestui script (alte nume) se sterg
    for f in os.listdir(EX):
        if f.startswith("garlisi_") and (f.endswith(".ini") or f.endswith(".lista")) and f not in scrise:
            os.remove(os.path.join(EX, f))
    sf = {}
    for e in eds:
        sf[e[5]] = sf.get(e[5], 0) + 1
    print("garlisi: 268 ED, SF static (P1, marja %g dB): %s" % (MARJA_P1_DB, ", ".join(
        "SF%d %d" % (k, sf[k]) for k in sorted(sf))))
    print("distante: %.0f ... %.0f m" % (min(e[4] for e in eds), max(e[4] for e in eds)))
    for etapa, lista in etape().items():
        print("etapa %s: %d ini-uri, %d rulari pe simulator, pentru fiecare trafic (%s)" % (
            etapa, len(lista), len(lista) * (1 if etapa == "proba" else REPETITII), ", ".join(TRAFICURI)))


if __name__ == "__main__":
    main()
