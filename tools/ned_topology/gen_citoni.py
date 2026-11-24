# -*- coding: utf-8 -*-
"""Citoni et al. 2022 (Glasgow, 20 ED, 15 GW): topologia reconstruita si intrarile celor doua simulatoare.

    python3 gen_citoni.py

Harta interactiva a autorilor nu mai exista, deci pozitiile se reconstruiesc (documente/CITONI_RECONSTRUCTIE.md):
  GW     din Fig. 2: o transformare afina pixel -> (lat, lon) potrivita pe etichetele de cartier
         (lora_analysis.date_reale.HARTA_ETICHETE), apoi metri locali fata de GW 11
  ED     distanta pana la GW 11 din Fig. 4 (13 distante pentru 20 ED); ce ED sta la ce distanta si in ce
         directie e o presupunere, PLASARE de mai jos, din text (7, 17, 20 in cladirea GW-urilor, 17 la
         1 m de GW 2, 7 cel mai sudic; 4, 14, 16 in aceeasi cladire, dincolo de parcul Kelvingrove; 18 la
         subsol) si din Tabelul II (ED-urile auzite de GW 1 si 2 din interior sunt aproape)
Traficul, doua variante:
  grupuri  regulile grupurilor, literal: G1 300 s; G2 rapid (100 x ToA la SF-ul curent); G3 U(300, 900) s;
           G4 U(f, 3 f), f ca la G2; G5 600 s ziua / 7200 s noaptea; fiecare ED se opreste dupa orele lui
           de functionare (Tabelul I), ca simularea autorilor
  tabel    ritmul real al fiecarui ED din Tabelul I: intervalul mediu = ore / trimise, cu forma grupului
           (G1, G2 fix; G3, G4 uniform intre 1/2 si 3/2 din medie; G5 ziua / noaptea 1 : 12, scalate),
           exact numarul de pachete trimise din Tabelul I
Scrie:
  ns-3   ~/dev/ns3/ns-3-dev/scratch/reale/citoni/topologie_<trafic>.csv (scratch/reale/reale.cc)
  FLoRa  ~/dev/omnet/flora/simulations/examples/citoni_<etapa>_<brat>.ini si citoni_<etapa>.lista, plus
         citoni_noduri_<trafic>.ini.inc (pozitii si trafic pe ED) si citoni_gw.ini.inc
  verificare  ~/dev/rezultate/analize/citoni/geometrie.txt si geometrie.png
"""
import math
import sys
from pathlib import Path

import numpy as np

AICI = Path(__file__).resolve().parent
sys.path.insert(0, str(AICI.parent))
from lora_analysis import date_reale as D  # noqa: E402
from lora_analysis import umbrire  # noqa: E402

DEV = Path("/home/andrei/dev")
NS3_TOPO = DEV / "ns3/ns-3-dev/scratch/reale/citoni"
FLORA_EX = DEV / "omnet/flora/simulations/examples"
REZ_FLORA = DEV / "rezultate/flora/citoni"
ANALIZE = DEV / "rezultate/analize/citoni"

# Inaltimi (m): GW 11 pe acoperisul James Watt South, GW 1 si 2 in interior, GW-urile IoT Scotland pe
# acoperisuri / catarge (necunoscute). Pozitiile GW 1 si 2 fata de GW 11 (m, x spre est, y spre nord): 2 pe
# latura de sud, pe etajul lui 17 (la 1 m de el), 1 pe latura de nord (aude ED-urile din nord, Tabelul II).
Z_GW11, Z_GW_ALTE = 25.0, 15.0
GW1 = (5.0, 15.0, 9.0)
# PLASARE: ED -> (distanta 3D pana la GW 11 din Fig. 4, azimut in grade de la nord spre est, inaltime z)
# Toate ED-urile in afara de 7, 17 si 20 stau la nord de cladire (7 e cel mai sudic, 17 al doilea).
PLASARE = {
    10: (23, 60, 9), 17: (29, 180, 12), 20: (30, 160, 12), 7: (34, 195, 12), 8: (43, 40, 15),
    3: (126, 10, 10), 2: (136, 330, 10), 13: (136, 60, 10), 1: (157, 20, 10), 18: (157, 300, 0),
    9: (166, 315, 10), 11: (166, 35, 10), 5: (173, 350, 10), 6: (173, 50, 10),
    12: (319, 75, 10), 19: (319, 285, 15), 15: (431, 300, 10),
    4: (513, 85, 10), 14: (513, 85, 6), 16: (513, 85, 14),
}
MARGINE = 200.0          # m intre cel mai vestic / sudic nod si marginea zonei (coordonate >= 0 in FLoRa)
SARCINA = 10             # B
ZI_NOAPTE = 86400.0 / 78  # intervalul mediu al grupului 5: 72 x 600 s + 6 x 7200 s pe 24 h
ETAPE = {"proba": (1, 86400.0), "complet": (5, None), "diag": (1, 86400.0)}   # repetitii, durata (None = toata)
# diag (2026-10-18): proba xflora cu toti vectorii ED-urilor 7 si 17 (FLoRa le pierde 85 % / 32 % din pachete
# inainte de transmisie; ns-3 2 %): SF-ul si puterea la fiecare pachet, starile radioului si ale MAC-ului
DIAG_ED = (7, 17)
# Etapa „eroare” (2026-10-18): rularea xflora, repetitia 2, a etapei complete se opreste determinist la
# t = 8766,2 s, evenimentul 229222, in radioul ED 9 (D11, documente/DIFERENTE_DE_MODEL_DOWNLINK.md). Ini-ul ei e
# inclus neschimbat; deasupra, numai iesirile, durata si jurnalul ED-ului (prima potrivire castiga).
EROARE = dict(brat="xflora", rep=2, ed=9, limita=8767.0)


def georeferentiere():
    """Transformarea afina pixel -> (lat, lon), potrivita pe etichete; elimina etichetele cu reziduu > 600 m."""
    et = list(D.HARTA_ETICHETE)
    eliminate = []
    while True:
        A = np.array([[1.0, px, py] for _n, px, py, _la, _lo in et])
        lat = np.array([la for *_r, la, _lo in et])
        lon = np.array([lo for *_r, lo in et])
        ca, *_ = np.linalg.lstsq(A, lat, rcond=None)
        co, *_ = np.linalg.lstsq(A, lon, rcond=None)
        rez = [math.hypot((A[i] @ ca - lat[i]) * 110574.0,
                          (A[i] @ co - lon[i]) * 111320.0 * math.cos(math.radians(lat[i])))
               for i in range(len(et))]
        i = int(np.argmax(rez))
        if rez[i] <= 600.0 or len(et) <= 8:
            return ca, co, et, rez, eliminate
        eliminate.append((et[i][0], rez[i]))
        del et[i]


def metri(lat, lon, lat0, lon0):
    return ((lon - lon0) * 111320.0 * math.cos(math.radians(lat0)), (lat - lat0) * 110574.0)


def geometrie():
    ca, co, et, rez, eliminate = georeferentiere()
    px2ll = lambda px, py: (ca @ [1.0, px, py], co @ [1.0, px, py])
    lat0, lon0 = px2ll(*D.HARTA_CAMPUS)
    gw = {11: (0.0, 0.0, Z_GW11), 1: GW1}
    for g, (px, py) in D.HARTA_GW.items():
        x, y = metri(*px2ll(px, py), lat0, lon0)
        gw[g] = (x, y, Z_GW_ALTE)
    ed = {}
    for e, (d, az, z) in PLASARE.items():
        dz = Z_GW11 - z
        h = math.sqrt(max(d * d - dz * dz, 1.0))
        ed[e] = (h * math.sin(math.radians(az)), h * math.cos(math.radians(az)), float(z))
    # GW 2 la 1 m nord de ED 17, pe acelasi etaj
    x17, y17, z17 = ed[17]
    gw[2] = (x17, y17 + 1.0, z17)
    # coordonate >= 0 pentru FLoRa: aceeasi translatie in ambele simulatoare (umbrirea depinde de x, y)
    toate = list(gw.values()) + list(ed.values())
    dx = MARGINE - min(p[0] for p in toate)
    dy = MARGINE - min(p[1] for p in toate)
    gw = {g: (round(float(x + dx), 2), round(float(y + dy), 2), float(z)) for g, (x, y, z) in sorted(gw.items())}
    ed = {e: (round(float(x + dx), 2), round(float(y + dy), 2), float(z)) for e, (x, y, z) in sorted(ed.items())}
    univ = metri(*D.UNIVERSITATE, lat0, lon0)
    info = dict(ca=ca, co=co, etichete=et, reziduuri=rez, eliminate=eliminate, campus=(lat0, lon0),
                universitate_m=univ, translatie=(dx, dy))
    return gw, ed, info


def trafic(e, varianta):
    """(mod, p1, p2, start, stop, max) pentru ED-ul e."""
    grup, ore, trimise, _liv, _pdr = D.TABEL1[e]
    start = 10.0 + 15.0 * (e - 1)          # pornirile esalonate pe primele 5 minute
    durata = ore * 3600.0
    if varianta == "grupuri":
        reguli = {1: ("fix", 300, 0), 2: ("rapid", 100, 0), 3: ("uniform", 300, 900),
                  4: ("rapid3", 100, 0), 5: ("zinoapte", 600, 7200)}
        mod, p1, p2 = reguli[grup]
        return mod, p1, p2, start, start + durata, 0
    m = durata / trimise                     # intervalul mediu real al ED-ului
    if grup in (1, 2):
        mod, p1, p2 = "fix", m, 0
    elif grup in (3, 4):
        mod, p1, p2 = "uniform", 0.5 * m, 1.5 * m
    else:
        k = m / ZI_NOAPTE
        mod, p1, p2 = "zinoapte", 600 * k, 7200 * k
    # exact numarul de pachete din Tabelul I; oprirea dupa timp e doar o plasa de siguranta
    return mod, round(p1, 4), round(p2, 4), start, start + 1.25 * durata, trimise


def scrie_ns3(gw, ed):
    NS3_TOPO.mkdir(parents=True, exist_ok=True)
    for var in ("grupuri", "tabel"):
        f = NS3_TOPO / ("topologie_%s.csv" % var)
        with open(f, "w") as o:
            o.write("tip,id,x,y,z,trafic,p1,p2,start,stop,max_pachete,grup\n")
            for g, (x, y, z) in gw.items():
                o.write("GW,%d,%.2f,%.2f,%.1f,,,,,,,\n" % (g, x, y, z))
            for e, (x, y, z) in ed.items():
                mod, p1, p2, st, sp, mx = trafic(e, var)
                o.write("ED,%d,%.2f,%.2f,%.1f,%s,%s,%s,%.1f,%.1f,%d,%d\n"
                        % (e, x, y, z, mod, p1, p2, st, sp, mx, D.TABEL1[e][0]))
        print("  ->", f)


# Bratele FLoRa (perechile ns-3 sunt in scratch/reale/run_citoni.sh, cu aceleasi nume):
#   xflora   regresia + Rayleigh + umbrirea corelata sigma 4 dB, ADR-ul serverului FLoRa (max, marja 15 dB,
#            revenirea din ED), traficul „tabel”
#   xfaraadr acelasi canal si trafic, ADR oprit (SF12, 14 dBm)
#   xflorac1 xflora cu coada ED-ului de un singur pachet (2026-10-18). In furca, aplicatia pune pachetele
#            intr-o coada nelimitata (LoRaNic.queue, packetCapacity = -1) in fata MAC-ului limitat de ciclul de 1 %;
#            ED-urile rapide adunau mii de pachete vechi, cu SF-ul de la generare (proba diag: ED 7 a avut 3139 in
#            coada la sfarsitul zilei, 10 h de asteptare), le trimiteau ore sau zile mai tarziu, iar MAC-ul sterge
#            pachete din coada la fiecare inchidere a RX2 cat dureaza pauza ciclului (D11, numDroppedDC).
#            RN2483 (The Things Uno) nu are coada: trimiterea esueaza; ns-3 tine un singur pachet amanat.
#            Perechea ns-3 e xflora.
#   xfaraadrc1 xfaraadr cu aceeasi coada de un pachet (2026-10-18); perechea ns-3 e xfaraadr. Fara ea, FLoRa
#            xfaraadr trimite coada adunata pana la 116 h dupa ce ED-ul real s-a oprit (ED 2: 3884 cadre fata de
#            1153 in ns-3), iar PDR-ul ei nu se compara cu ns-3 sau cu desfasurarea.
BRATE_FLORA = {"xflora": True, "xfaraadr": False, "xflorac1": True, "xfaraadrc1": False}
COADA_1 = "**.loRaNodes[*].LoRaNic.queue.packetCapacity = 1\n"
EXTRA_FLORA = {"xflorac1": COADA_1, "xfaraadrc1": COADA_1}


def scrie_flora(gw, ed):
    FLORA_EX.mkdir(parents=True, exist_ok=True)
    xmax = max(p[0] for p in list(gw.values()) + list(ed.values())) + MARGINE
    ymax = max(p[1] for p in list(gw.values()) + list(ed.values())) + MARGINE
    gws = sorted(gw)
    with open(FLORA_EX / "citoni_gw.ini.inc", "w") as o:
        o.write("# generat de scripturi/ned_topology/gen_citoni.py: GW-urile reconstruite (m), indice FLoRa = GW - 1\n")
        for j, g in enumerate(gws):
            x, y, z = gw[g]
            o.write("**.loRaGW[%d].**.initialX = %.2fm\n**.loRaGW[%d].**.initialY = %.2fm\n"
                    "**.loRaGW[%d].**.initialZ = %.1fm\n" % (j, x, j, y, j, z))
    for var in ("tabel", "grupuri"):
        with open(FLORA_EX / ("citoni_noduri_%s.ini.inc" % var), "w") as o:
            o.write("# generat de scripturi/ned_topology/gen_citoni.py: ED-urile (indice FLoRa = ED - 1), "
                    "traficul „%s”\n" % var)
            for e, (x, y, z) in ed.items():
                i = e - 1
                mod, p1, p2, st, sp, mx = trafic(e, var)
                o.write("**.loRaNodes[%d].**.initialX = %.2fm\n**.loRaNodes[%d].**.initialY = %.2fm\n"
                        "**.loRaNodes[%d].**.initialZ = %.1fm\n" % (i, x, i, y, i, z))
                o.write('**.loRaNodes[%d].app[0].trafficMode = "%s"\n**.loRaNodes[%d].app[0].trafficP1 = %s\n'
                        "**.loRaNodes[%d].app[0].trafficP2 = %s\n**.loRaNodes[%d].app[0].trafficStart = %.1fs\n"
                        "**.loRaNodes[%d].app[0].stopTime = %.1fs\n**.loRaNodes[%d].app[0].numberOfPacketsToSend = %d\n"
                        % (i, mod, i, p1, i, p2, i, st, i, sp, i, mx))
    sfarsit = max(trafic(e, "tabel")[4] for e in ed) + 600.0
    for etapa, (rep, durata) in ETAPE.items():
        lista = []
        for brat, adr in BRATE_FLORA.items():
            if etapa == "diag" and brat != "xflora":
                continue
            nume = "citoni_%s_%s.ini" % (etapa, brat)
            lista.append(nume)
            limita = durata if durata else sfarsit
            with open(FLORA_EX / nume, "w") as o:
                o.write(INI_FLORA.format(
                    etapa=etapa, brat=brat, rez=REZ_FLORA / etapa, rep=rep, limita=limita,
                    xmax=xmax, ymax=ymax, ngw=len(gws), ned=len(ed),
                    adr_server="true" if adr else "false", adr_ed="true" if adr else "false",
                    vectori="".join("**.loRaNodes[%d].**.vector-recording = true\n" % (e - 1) for e in DIAG_ED)
                    if etapa == "diag" else "", extra=EXTRA_FLORA.get(brat, "")))
        (FLORA_EX / ("citoni_%s.lista" % etapa)).write_text("\n".join(lista) + "\n")
        print("  ->", FLORA_EX / ("citoni_%s.lista" % etapa), "(%d ini-uri)" % len(lista))
    nume = "citoni_eroare_%s.ini" % EROARE["brat"]
    (FLORA_EX / nume).write_text(INI_EROARE.format(rez=REZ_FLORA / "eroare", i=EROARE["ed"] - 1, **EROARE))
    (FLORA_EX / "citoni_eroare.lista").write_text(nume + "\n")
    print("  ->", FLORA_EX / nume, "(etapa eroare)")


INI_EROARE = """# generat de scripturi/ned_topology/gen_citoni.py (nu edita de mana)
# Citoni, etapa eroare: rularea {brat} a etapei complete (ini-ul ei, inclus neschimbat la sfarsit), reluata pana la
# t = {limita:.0f} s cu jurnalul ED {ed} (loRaNodes[{i}]). Repetitia {rep} se opreste la t = 8766,2 s, evenimentul
# 229222: pe fiecare linie a jurnalului, evenimentul, timpul si modulul arata cum ajung la radio doua cadre deodata
# (D11). Rulatorul porneste numai repetitia {rep} (REPS={rep}). Deasupra numai suprascrierile.
[General]
output-scalar-file = {rez}/{brat}-rep${{repetition}}.sca
output-vector-file = {rez}/{brat}-rep${{repetition}}.vec
sim-time-limit = {limita:.0f}s
cmdenv-express-mode = false
cmdenv-event-banners = false
cmdenv-log-prefix = "%e %t %M: "
**.loRaNodes[{i}].**.cmdenv-log-level = detail
include citoni_complet_{brat}.ini
"""


INI_FLORA = """# generat de scripturi/ned_topology/gen_citoni.py (nu edita de mana)
# Citoni et al. 2022 (Glasgow): etapa {etapa}, bratul {brat}; ruleaza cu biblioteca omnet/flora_reala
[General]
network = flora.simulations.LoRaNetworkTest
output-scalar-file = {rez}/{brat}-rep${{repetition}}.sca
output-vector-file = {rez}/{brat}-rep${{repetition}}.vec
cmdenv-express-mode = true
**.cmdenv-log-level = off
# numai receptiile fiecarui GW (adresa ED-ului pe fiecare cadru trimis spre server): Tabelul II
**.loRaGW[*].packetForwarder.trace_pf_forward_addr.vector-recording = true
{vectori}**.vector-recording = false
rng-class = "cMersenneTwister"
seed-set = ${{repetition}}
repeat = {rep}
sim-time-limit = {limita:.0f}s
simtime-resolution = -11

# 20 ED si 15 GW la pozitiile reconstruite (m); aceleasi pozitii ca topologiile ns-3
**.numberOfNodes = {ned}
**.numberOfGateways = {ngw}
**.constraintAreaMinX = 0m
**.constraintAreaMinY = 0m
**.constraintAreaMinZ = 0m
**.constraintAreaMaxX = {xmax:.0f}m
**.constraintAreaMaxY = {ymax:.0f}m
**.constraintAreaMaxZ = 100m
**.loRaNodes[*].**.initFromDisplayString = false
**.loRaGW[*].**.initFromDisplayString = false
include citoni_gw.ini.inc
include citoni_noduri_tabel.ini.inc

# propagarea: log-distance de regresie (Fig. 4: PL = 79,063 + 18,19 log10(d / 1 m)), Rayleigh pe cadru,
# umbrirea corelata a modulului lorawan din ns-3 cu sigma 4 dB, aceeasi realizare ca ns-3 (samanta = rep + 1)
**.LoRaMedium.pathLoss.typename = "LoRaLogNormalShadowing"
**.LoRaMedium.pathLoss.d0 = 1m
**.LoRaMedium.pathLoss.gamma = 1.819
**.LoRaMedium.pathLoss.PL_d0_db = 79.063dB
**.LoRaMedium.pathLoss.sigma = 0
**.LoRaMedium.pathLoss.enableRayleighFading = true
**.LoRaMedium.pathLoss.correlatedSigma = 4
**.LoRaMedium.pathLoss.correlationDistance = 110m
**.LoRaMedium.pathLoss.shadowingSeed = ${{repetition}} + 1
**.radio.radioMediumModule = "LoRaMedium"
**.maxTransmissionDuration = 4s
**.energyDetection = -110dBm
**.alohaChannelModel = false
**.minInterferenceTime = 0s

# ED: SF12, 14 dBm, CR 4/5, 10 B, 8 canale, ciclul de 1 %, traficul pe ED (include-ul de mai sus)
**.loRaNodes[*].numApps = 1
**.loRaNodes[*].app[0].typename = "SimpleLoRaApp"
**.loRaNodes[*].**.initialLoRaSF = 12
**.loRaNodes[*].**.initialLoRaTP = 14dBm
**.loRaNodes[*].**.initialLoRaBW = 125kHz
**.loRaNodes[*].**.initialLoRaCR = 1
**.loRaNodes[*].app[0].dataSize = 10B
**.loRaNodes[*].app[0].confirmedData = false
**.loRaNodes[*].app[0].numberOfChannels = 8
**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 8
**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true
**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1
{extra}**.loRaNodes[*].LoRaNic.radio.energyConsumer.typename = "LoRaEnergyConsumer"
**.loRaNodes[*].**.energySourceModule = "^.IdealEpEnergyStorage"
**.loRaNodes[*].LoRaNic.radio.energyConsumer.configFile = xmldoc("../energyConsumptionParameters.xml")

# GW si serverul de retea
**.loRaGW[*].numUdpApps = 1
**.loRaGW[*].packetForwarder.localPort = 2000
**.loRaGW[*].packetForwarder.destPort = 1000
**.loRaGW[*].packetForwarder.destAddresses = "networkServer"
**.loRaGW[*].packetForwarder.indexNumber = 0
**.LoRaGWNic.radio.iAmGateway = true
**.networkServer.numApps = 1
**.networkServer.app[0].typename = "NetworkServerApp"
**.networkServer.app[0].destPort = 2000
**.networkServer.app[0].localPort = 1000

# ADR: al serverului FLoRa (adrMethod "flora", maxim, marja 15 dB) + revenirea din ED; perechea ns-3:
# --adr=flora --marjaAdr=15 --backoffFlora=true
**.networkServer.**.evaluateADRinServer = {adr_server}
**.loRaNodes[*].**.evaluateADRinNode = {adr_ed}
**.networkServer.app[0].adrMethod = "flora"
**.networkServer.app[0].adrFloraCombining = "max"
**.networkServer.app[0].adrDeviceMargin = 15

**.displayAddresses = false
LoRaNetworkTest.**.radio.separateTransmissionParts = false
LoRaNetworkTest.**.radio.separateReceptionParts = false
**.ipv4Delayer.config = xmldoc("../cloudDelays.xml")
"""


def verificare(gw, ed, info):
    ANALIZE.mkdir(parents=True, exist_ok=True)
    L = []
    L.append("Citoni 2022: geometria reconstruita (gen_citoni.py)")
    L.append("georeferentierea: %d etichete folosite, reziduu median %.0f m, maxim %.0f m"
             % (len(info["etichete"]), float(np.median(info["reziduuri"])), max(info["reziduuri"])))
    for n, r in info["eliminate"]:
        L.append("  eticheta eliminata: %s (reziduu %.0f m)" % (n, r))
    ux, uy = info["universitate_m"]
    L.append("campusul (GW 1, 2, 11) pe harta: %.5f N, %.5f E; cladirea Gilbert Scott la %.0f m (%.0f E, %.0f N)"
             % (info["campus"][0], info["campus"][1], math.hypot(ux, uy), ux, uy))
    x11, y11, z11 = gw[11]
    L.append("\nGW (x, y, z m; distanta orizontala pana la GW 11)")
    for g, (x, y, z) in gw.items():
        L.append("  GW %2d: %9.1f %9.1f %5.1f   %7.0f m" % (g, x, y, z, math.hypot(x - x11, y - y11)))
    a, b = D.REGRESIE
    L.append("\nED (x, y, z m; distanta 3D pana la GW 11, PL de regresie, GW-uri sub 2 km; Tabelul II: GW-uri auzite)")
    for e, (x, y, z) in ed.items():
        d11 = math.dist((x, y, z), gw[11])
        sub2 = [g for g, p in gw.items() if math.dist((x, y, z), p) < 2000]
        auzite = [g + 1 for g, n in enumerate(D.TABEL2[e]) if n > 0]
        L.append("  ED %2d (G%d): %8.1f %8.1f %4.1f  d11 %4.0f m  PL %5.1f dB  sub 2 km %s  real %s"
                 % (e, D.TABEL1[e][0], x, y, z, d11, b + 10 * a * math.log10(d11), sub2, auzite))
    # umbrirea primei realizari (samanta 1) pe legaturile ED -> GW 11, pentru control vizual
    L.append("\numbrirea corelata, samanta 1, sigma 4 dB, ED -> GW 11 (dB): " + ", ".join(
        "%d: %+.1f" % (e, umbrire.valoare(x, y, gw[11][0], gw[11][1], 4.0, 110.0, 1)) for e, (x, y, z) in ed.items()))
    text = "\n".join(L) + "\n"
    (ANALIZE / "geometrie.txt").write_text(text)
    print(text)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.5))
    for ax, raza in ((ax1, None), (ax2, 700)):
        for g, (x, y, z) in gw.items():
            ax.plot((x - x11) / (1000 if raza is None else 1), (y - y11) / (1000 if raza is None else 1),
                    "v", color="tab:red", ms=8)
            ax.annotate("GW %d" % g, ((x - x11) / (1000 if raza is None else 1),
                                      (y - y11) / (1000 if raza is None else 1)), fontsize=8,
                        xytext=(3, 3), textcoords="offset points")
        for e, (x, y, z) in ed.items():
            ax.plot((x - x11) / (1000 if raza is None else 1), (y - y11) / (1000 if raza is None else 1),
                    "o", color="C%d" % D.TABEL1[e][0], ms=5)
            if raza:
                ax.annotate(str(e), (x - x11, y - y11), fontsize=8, xytext=(3, -8), textcoords="offset points")
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
    ax1.set_title("GW-urile (km fata de GW 11)")
    ax1.set_xlabel("est (km)")
    ax1.set_ylabel("nord (km)")
    ax2.set_xlim(-700, 700)
    ax2.set_ylim(-250, 700)
    ax2.set_title("ED-urile pe campus (m fata de GW 11; culoarea = grupul)")
    ax2.set_xlabel("est (m)")
    fig.tight_layout()
    fig.savefig(ANALIZE / "geometrie.png", dpi=130)
    print("  ->", ANALIZE / "geometrie.png")


def main():
    gw, ed, info = geometrie()
    verificare(gw, ed, info)
    scrie_ns3(gw, ed)
    scrie_flora(gw, ed)


if __name__ == "__main__":
    main()
