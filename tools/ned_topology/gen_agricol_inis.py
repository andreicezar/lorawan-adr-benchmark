# -*- coding: utf-8 -*-
"""Scenariul agricol din Yascaribay, Huerta, Silva, Clotet, Agriculture 12(6):786, 2022 (FLoRa; PDF in
articol_3): reproducerea curbelor articolului fara ADR si cu ADR standard, inainte de ADRopt.

    python3 gen_agricol_inis.py [--rural hata] [--ideal oulu0] [--gw2 gw2a] [--repetitii 1]

Scrie examples/agricol_<etapa>_<brat>.ini si examples/agricol_<etapa>.lista, pentru etapele:
  calibrare  fara ADR, N = 100 si 500 ED: care model de propagare reproduce cazurile „rural” si „ideal”
             si unde stau cele doua GW (bratele: hata / oulu0 / oulu78 cu 1 GW; hata cu gw2a / gw2s)
  proba      bratele validarii numai cu N = 100 (cateva zeci de secunde), cu vectorii SF / TP / NbTrans ai
             ED-urilor: verifica ADR-ul (comenzi, ED scoase din acoperire, noduri fantoma) inaintea validarii
  diag       oulu0 si hata cu 1 GW si ADR standard, N = 100, 500 si 1000, rulate cu biblioteca de diagnostic
             omnet/flora_diag (contoarele D9: ce se intampla cu fiecare comanda adresata unui ED si ce semnal
             ii ia locul; D5: uplink-urile ajunse la GW cat acesta emite)
  validare   N = 100 ... 1000 ED (pas 100): rural cu 1 GW si cu 2 GW, ideal cu 1 GW, fiecare fara ADR si
             cu fiecare ADR (Fig. 10-14 din articol); --rural / --ideal / --gw2 aleg dupa calibrare
  pristin    aceleasi cazuri, N = 100, 500 si 1000, fara ADR si cu ADR-ul FLoRa (max / avg) pe FLoRa 1.3.2
             NESCHIMBAT (omnet/flora132_validare/baza, INET 4.6): referinta pentru adrMethod "flora" din fork;
             ini-urile nu au parametrii fork-ului, iar fisierele XML sunt ale lui 1.3.2
  articol    scenariul articolului cat se poate de identic (2026-10-17): aceleasi cazuri si brate ca pristin, pe
             fork, N = 100 ... 1000, 5 repetitii (repeat = 5 din examples/n100-gw1.ini al FLoRa 1.0.0, de la care
             au pornit autorii), mediate ca in articol; la N = 100 ED-urile stau pe grila din Fig. 9
             (<brat>_grila.ini, GRILA_FIG9), peste 100 uniform (articolul nu le arata). Ce ramane presupus:
             propagarea (coeficientii nu sunt dati), GW-ul in centru, SF / TP initiale aleatoare
  exemple    ini-urile de exemplu ale FLoRa 1.0.0 (n100-gw1, n1000-gw1-noADR / -ADR, n1000-gw2: pozitiile,
             SF / TP si GW-urile lor), copiate neschimbate in omnet/flora/simulations/exemple_flora_1.0.0 si
             incluse la sfarsit; deasupra doar suprascrierile (iesiri, 5 repetitii, ADR-ul bratului, umbrirea,
             compatibilitatea cu fork-ul, inclusiv PL(d0) = 127,41 dB). Propagarea: lns357 = a exemplelor
             (sigma 3,57 dB, tras la fiecare receptie), lns0 = aceeasi fara umbrire. GW: gw1e (544, 544) m,
             gw2e (544, 544) si (1300, 544) m. N = 100 (gw1e) si 1000 (gw1e, gw2e); ales de utilizator 2026-10-17
Bratul e <propagare>_<GW>_<ADR>:
  propagare  hata    LoRaHataOkumura cu implicitele FLoRa (K1 127,5 dB, K2 35,2): fara umbrire
             oulu0   LoRaPathLossOulu (128,95 dB la 1 km, n 2,32, castig de antena 2 dB), sigma 0
             oulu78  acelasi, cu umbrirea implicita sigma 7,8 dB (tras la fiecare receptie)
  GW         gw1     un GW in centru (2500, 2500) m
             gw2a    doua GW alaturate in centru, la 50 m unul de altul (2 GW fara ADR = 1 GW, ca in articol)
             gw2s    doua GW simetrice, (1250, 2500) si (3750, 2500) m
  ADR        faraadr     ED pastreaza SF / TP initiale (ADR oprit in ED si in server)
             adrflora    ADR-ul din articol: ADR-ul serverului FLoRa 1.0.0 (adrMethod "flora"; in FLoRa 1.3.2
                         neschimbat, ADR-ul implicit "max"): la fiecare 20 de cadre, maximul SNIR-ului FLoRa
                         (SNIR-ul minim al cadrului: zgomot = sensibilitatea SF-ului + interferenta de pe canal,
                         orice SF) din ultimele 19, marja 15 dB, round(marja / 3) pasi, SF pana la
                         7, apoi TP -3 dB pana la 2 dBm (pasi negativi: +3 dB pana la 14); plus revenirea din ED
             adrfloraavg acelasi, cu media in loc de maxim ("avg", varianta din toate ini-urile FLoRa; articolul
                         nu spune care)
             adrstd      ADR-TTN al campaniei (fereastra de 20 de cadre, marja 15 dB, NbTrans 1-3, SNR calibrat
                         adrOptTrueSnr) plus revenirea din ED (ADR_ACK_LIMIT 64 + ADR_ACK_DELAY 32): alt algoritm
Configuratia din articol: 5 x 5 km, ED uniform, 10 B, un canal, fara ciclu de functionare (902-928 MHz),
o zi simulata. Ce nu spune articolul: trafic exponential(1000 s) si CR 4/8, ca in ini-urile FLoRa
(n1000-gw1-ADR.ini); SF initial uniform 7-12 si TP initial uniform {2, 5, 8, 11, 14} dBm. Pornirea aleatoare NU
vine din ini-urile FLoRa (acolo SF / TP sunt fixe pe ED, majoritar SF 10-12 la 14 dBm, sau SF12 / 14 dBm): o
sustine calibrarea fara ADR (livrarea rurala de 58-59 % a articolului cere ~60 % acoperire, cat da pornirea
aleatoare cu Hata; cu pornirea din exemple aproape toate ED-urile ar fi acoperite).
Diferente stiute: Fig. 9 arata 100 de ED pe o grila 10 x 10 cu pas de 500 m (aici uniform; acoperirea
difera cu <= 2 pp, calcul fara coliziuni).
Repetitiile (--repetitii, implicit 1; decizia din 2026-10-15): o repetitie = un camp (pozitiile ED, SF / TP
initiale, momentele de trimitere). Seed-set = repetitia, deci toate bratele vad acelasi camp la acelasi N si
se compara pe acelasi camp. Articolul a mediat 5 rulari: pe un singur camp, livrarea fara ADR poate iesi
alaturi de a lui doar din camp (abaterea standard intre campuri ~5 pp la 100 de ED, ~1,6 pp la 1000).
Rularile: omnet/flora/simulations/ruleaza_agricol.sh (ETAPA=calibrare | validare), iesiri in
~/dev/rezultate/flora/agricol/<etapa>/; analiza: python3 -m lora_analysis agricol.
Ini-urile se suprascriu la fiecare rulare a generatorului — nu se editeaza de mana.
"""
import argparse
import os
import subprocess
import sys

EX = "/home/andrei/dev/omnet/flora/simulations/examples"
REZ = "/home/andrei/dev/rezultate/flora/agricol"
PRISTIN_SIM = "/home/andrei/dev/omnet/flora132_validare/baza/simulations"   # FLoRa 1.3.2 neschimbat
LATURA = 5000  # m

# Modelul se alege cu pathLoss.typename (FLoRa 1.x pe INET 4). Cheia pathLossType din exemplele FLoRa
# (n1000-gw1-*.ini, din vremea INET 3) nu mai e parametru al LoRaMedium: OMNeT++ o ignora fara avertisment si
# ramane LoRaLogNormalShadowing (calibrarea din 2026-10-15 23:31 a rulat asa; analiza o recunoaste si o sare).
PROPAGARE = {
    "hata": ['**.LoRaMedium.pathLoss.typename = "LoRaHataOkumura"   # K1 127,5 dB, K2 35,2 (implicitele FLoRa)'],
    "oulu0": ['**.LoRaMedium.pathLoss.typename = "LoRaPathLossOulu"   # 128,95 dB la 1 km, n 2,32, castig 2 dB',
              "**.LoRaMedium.pathLoss.sigma = 0"],
    "oulu78": ['**.LoRaMedium.pathLoss.typename = "LoRaPathLossOulu"   # 128,95 dB la 1 km, n 2,32, castig 2 dB',
               "**.LoRaMedium.pathLoss.sigma = 7.8"],
}
GW = {
    "gw1": [(2500, 2500)],
    "gw2a": [(2500, 2500), (2550, 2500)],
    "gw2s": [(1250, 2500), (3750, 2500)],
}
ADR = ("faraadr", "adrflora", "adrfloraavg", "adrstd")
ADR_PRISTIN = ("faraadr", "adrflora", "adrfloraavg")   # FLoRa 1.3.2 nu are ADR-TTN
N_CALIBRARE = "100,500"
N_PROBA = "100"
N_DIAG = "100,500,1000"
N_VALIDARE = "100..1000 step 100"
N_PRISTIN = "100,500,1000"
N_ARTICOL = "200..1000 step 100"   # plus N = 100 pe grila din Fig. 9, intr-un ini separat
REPETITII_ARTICOL = 5              # „am rulat simularea de cinci ori” (repeat = 5 in examples/n100-gw1.ini, FLoRa 1.0.0)
# Fig. 9 a articolului (captura Qtenv, N = 100): grila 10 x 10 cu pas de 500 m, numerotata pe coloane (coloana
# dreapta = loRaNodes[90..99], de sus in jos); masurata pe pixeli la 500, 1000, ..., 5000 m pe ambele axe.
GRILA_FIG9 = [(500 + 500 * (i // 10), 500 + 500 * (i % 10)) for i in range(100)]
# etapa exemple: ini-urile de exemplu ale FLoRa 1.0.0 (versiunea articolului), copiate neschimbate din eticheta
# upstream si incluse la sfarsitul ini-urilor noastre (deasupra doar suprascrierile). n1000-gw1-ADR / -noADR au
# aceeasi asezare si difera doar prin ADR, pe care il da oricum bratul.
FLORA_ORIG = "/home/andrei/original/flora"
EXEMPLE_TAG = "v1.0.0"
EXEMPLE_DIR = "/home/andrei/dev/omnet/flora/simulations/exemple_flora_1.0.0"
EXEMPLE = [("gw1e", 100, "n100-gw1.ini", "n100-gw1.ini"),          # (GW, N, ini fara ADR, ini cu ADR)
           ("gw1e", 1000, "n1000-gw1-noADR.ini", "n1000-gw1-ADR.ini"),
           ("gw2e", 1000, "n1000-gw2.ini", "n1000-gw2.ini")]
PROP_EXEMPLE = {"lns357": [], "lns0": ["**.sigma = 0   # fara umbrire (exemplul are 3,57)"]}


def brate(etapa, rural, ideal, gw2):
    """[(brat, propagare, GW, ADR)] ale etapei."""
    if etapa == "calibrare":
        return [("%s_%s_faraadr" % (p, g), p, g, "faraadr")
                for p, g in (("hata", "gw1"), ("oulu0", "gw1"), ("oulu78", "gw1"), ("hata", "gw2a"), ("hata", "gw2s"))]
    if etapa == "diag":
        return [("%s_gw1_adrstd" % p, p, "gw1", "adrstd") for p in (ideal, rural)]
    out = []                      # proba si validare: aceleasi brate; pristin si articol: fara ADR-TTN
    for p, g in ((rural, "gw1"), (rural, gw2), (ideal, "gw1")):
        out += [("%s_%s_%s" % (p, g, a), p, g, a) for a in (ADR_PRISTIN if etapa in ("pristin", "articol") else ADR)]
    return out


def ini_adr(adr, pristin):
    """Liniile ADR ale bratului (in FLoRa 1.3.2 neschimbat, ADR-ul FLoRa e adrMethod "max" / "avg")."""
    if adr == "faraadr":
        return ["# ADR: oprit (SF / TP initiale)",
                "**.networkServer.**.evaluateADRinServer = false",
                "**.loRaNodes[*].**.evaluateADRinNode = false"]
    L = ["**.networkServer.**.evaluateADRinServer = true",
         "**.loRaNodes[*].**.evaluateADRinNode = true"]
    if adr == "adrstd":
        return ["# ADR: ADR-TTN in server + revenirea din ED"] + L + [
            "**.networkServer.app[0].adrMethod = \"adrttn\"",
            "**.networkServer.app[0].adrOptTrueSnr = true"]
    comb = "avg" if adr == "adrfloraavg" else "max"
    L = ["# ADR: ADR-ul serverului FLoRa 1.0.0 (cel din articol), varianta %s, + revenirea din ED" % comb] + L
    if pristin:
        return L + ["**.networkServer.app[0].adrMethod = \"%s\"" % comb,
                    "**.networkServer.app[0].adrDeviceMargin = 15"]
    return L + ["**.networkServer.app[0].adrMethod = \"flora\"",
                "**.networkServer.app[0].adrFloraCombining = \"%s\"" % comb,
                "**.networkServer.app[0].adrDeviceMargin = 15"]


def ini(etapa, brat, prop, gw, adr, n_iter, repetitii, grila=False):
    """Textul ini-ului; grila = N = 100 cu ED-urile pe grila din Fig. 9 (GRILA_FIG9), nu uniform."""
    gws = GW[gw]
    pristin = etapa == "pristin"      # FLoRa 1.3.2 neschimbat: fara parametrii fork-ului, XML-urile lui 1.3.2
    xml = (PRISTIN_SIM + "/") if pristin else "../"
    L = [
        "# generat de scripturi/ned_topology/gen_agricol_inis.py (nu edita de mana)",
        "# Yascaribay et al. 2022, scenariul agricol: etapa %s, bratul %s" % (etapa, brat),
        "[General]",
        "network = flora.simulations.LoRaNetworkTest",
        "output-scalar-file = %s/%s/%s-n${N}-rep${repetition}.sca" % (REZ, etapa, brat),
        "output-vector-file = %s/%s/%s-n${N}-rep${repetition}.vec" % (REZ, etapa, brat),
        "cmdenv-express-mode = true",
        "**.cmdenv-log-level = off",
    ] + (["**.loRaNodes[*].app[0].vector-recording = true   # proba: SF / TP / NbTrans la fiecare pachet"]
         if etapa == "proba" else []) + [
        "**.vector-recording = false",
        "rng-class = \"cMersenneTwister\"",
        "seed-set = ${repetition}",
        "repeat = %d" % repetitii,
        "sim-time-limit = 1d",
        "simtime-resolution = -11",
        "",
        ("# aria 5 x 5 km, ED pe grila din Fig. 9 a articolului (10 x 10, pas 500 m, 500 ... 5000 m; coloana = i / 10,"
         " randul = i mod 10); GW la pozitii fixe" if grila else "# aria 5 x 5 km, ED uniform; GW la pozitii fixe"),
        "**.numberOfNodes = ${N=%s}" % ("100" if grila else n_iter),
        "**.numberOfGateways = %d" % len(gws),
        "**.constraintAreaMinX = 0m",
        "**.constraintAreaMinY = 0m",
        "**.constraintAreaMinZ = 0m",
        "**.constraintAreaMaxX = %dm" % LATURA,
        "**.constraintAreaMaxY = %dm" % LATURA,
        "**.constraintAreaMaxZ = 0m",
        "**.loRaNodes[*].**.initFromDisplayString = false",
    ]
    if grila:
        for i, (x, y) in enumerate(GRILA_FIG9):
            L += ["**.loRaNodes[%d].**.initialX = %dm" % (i, x), "**.loRaNodes[%d].**.initialY = %dm" % (i, y)]
    else:
        L += ["**.loRaNodes[*].**.initialX = uniform(0m, %dm)" % LATURA,
              "**.loRaNodes[*].**.initialY = uniform(0m, %dm)" % LATURA]
    L += ["**.loRaGW[*].**.initFromDisplayString = false"]
    for i, (x, y) in enumerate(gws):
        L += ["**.loRaGW[%d].**.initialX = %dm" % (i, x), "**.loRaGW[%d].**.initialY = %dm" % (i, y)]
    L += [
        "",
        "# propagarea",
    ] + PROPAGARE[prop] + [
        "**.radio.radioMediumModule = \"LoRaMedium\"",
        "**.maxTransmissionDuration = 4s",
        "**.energyDetection = -110dBm",
        "**.alohaChannelModel = false",
        "**.minInterferenceTime = 0s",
        "",
        "# ED: setarile initiale aleatoare (exemplele FLoRa), 10 B, trafic exponential(1000 s), un canal,",
        "# fara ciclu de functionare (banda de 902-928 MHz din articol nu il cere)",
        "**.loRaNodes[*].numApps = 1",
        "**.loRaNodes[*].app[0].typename = \"SimpleLoRaApp\"",
        "**.loRaNodes[*].**.initialLoRaSF = intuniform(7, 12)",
        "**.loRaNodes[*].**.initialLoRaTP = replaceUnit(2.0 + 3.0 * intuniform(0, 4), \"dBm\")",
        "**.loRaNodes[*].**.initialLoRaBW = 125kHz",
        "**.loRaNodes[*].**.initialLoRaCR = 4",
        "**.loRaNodes[*].app[0].dataSize = 10B",
    ] + ([] if pristin else [      # parametrii fork-ului (FLoRa 1.3.2 are un singur canal si niciun ciclu la ED)
        "**.loRaNodes[*].app[0].confirmedData = false",
        "**.loRaNodes[*].app[0].numberOfChannels = 1",
        "**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 1",
        "**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = false",
    ]) + [
        "**.numberOfPacketsToSend = 0",
        "**.timeToFirstPacket = exponential(1000s)",
        "**.timeToNextPacket = exponential(1000s)",
        "**.loRaNodes[*].LoRaNic.radio.energyConsumer.typename = \"LoRaEnergyConsumer\"",
        "**.loRaNodes[*].**.energySourceModule = \"^.IdealEpEnergyStorage\"",
        "**.loRaNodes[*].LoRaNic.radio.energyConsumer.configFile = xmldoc(\"%senergyConsumptionParameters.xml\")" % xml,
        "",
        "# GW si serverul de retea",
        "**.loRaGW[*].numUdpApps = 1",
        "**.loRaGW[*].packetForwarder.localPort = 2000",
        "**.loRaGW[*].packetForwarder.destPort = 1000",
        "**.loRaGW[*].packetForwarder.destAddresses = \"networkServer\"",
        "**.loRaGW[*].packetForwarder.indexNumber = 0",
        "**.LoRaGWNic.radio.iAmGateway = true",
        "**.networkServer.numApps = 1",
        "**.networkServer.app[0].typename = \"NetworkServerApp\"",
        "**.networkServer.app[0].destPort = 2000",
        "**.networkServer.app[0].localPort = 1000",
        "",
    ] + ini_adr(adr, pristin) + [
        "",
        "**.displayAddresses = false",
        "LoRaNetworkTest.**.radio.separateTransmissionParts = false",
        "LoRaNetworkTest.**.radio.separateReceptionParts = false",
        "**.ipv4Delayer.config = xmldoc(\"%scloudDelays.xml\")" % xml,
    ]
    return "\n".join(L) + "\n"


def exporta_exemple():
    """Copiaza neschimbate ini-urile de exemplu ale FLoRa EXEMPLE_TAG in EXEMPLE_DIR (din istoricul git)."""
    os.makedirs(EXEMPLE_DIR, exist_ok=True)
    for f in sorted({e[2] for e in EXEMPLE} | {e[3] for e in EXEMPLE}):
        text = subprocess.run(["git", "-C", FLORA_ORIG, "show", "%s:simulations/examples/%s" % (EXEMPLE_TAG, f)],
                              capture_output=True, text=True, check=True).stdout
        dest = os.path.join(EXEMPLE_DIR, f)
        if not os.path.exists(dest) or open(dest).read() != text:
            with open(dest, "w") as out:
                out.write(text)
    with open(os.path.join(EXEMPLE_DIR, "CITESTE.txt"), "w") as out:
        out.write("Ini-urile de exemplu ale FLoRa %s, neschimbate (git show %s:simulations/examples/<ini> in %s),\n"
                  "scrise de scripturi/ned_topology/gen_agricol_inis.py. Etapa exemple le include la sfarsitul\n"
                  "ini-urilor ei; xmldoc(\"../...\") din ele se rezolva fata de acest folder, deci in simulations/.\n"
                  % (EXEMPLE_TAG, EXEMPLE_TAG, FLORA_ORIG))


def ini_exemplu(brat, prop, adr, n, fisier):
    """Ini-ul unui brat din etapa exemple: suprascrierile, apoi exemplul FLoRa inclus neschimbat (in OMNeT++
    castiga prima linie potrivita, deci suprascrierile stau deasupra)."""
    L = [
        "# generat de scripturi/ned_topology/gen_agricol_inis.py (nu edita de mana)",
        "# Yascaribay et al. 2022 pe exemplul FLoRa %s %s, inclus neschimbat la sfarsit: etapa exemple, bratul %s"
        % (EXEMPLE_TAG, fisier, brat),
        "# Deasupra numai suprascrierile: iesirile, repetitiile, ADR-ul bratului, umbrirea bratului si",
        "# compatibilitatea cu fork-ul (parametri pe care FLoRa 1.0.0 nu-i are sau ii are cu alte implicite).",
        "[General]",
        "output-scalar-file = %s/exemple/%s-n%d-rep${repetition}.sca" % (REZ, brat, n),
        "output-vector-file = %s/exemple/%s-n%d-rep${repetition}.vec" % (REZ, brat, n),
        "cmdenv-express-mode = true",
        "**.cmdenv-log-level = off",
        "seed-set = ${repetition}",
        "repeat = %d   # ca in articol (exemplul n100-gw1 are tot 5)" % REPETITII_ARTICOL,
        "**.numberOfNodes = ${N=%d}   # = exemplul; variabila N pentru rulator" % n,
        "",
        "# propagarea exemplului: LoRaLogNormalShadowing, 127,41 dB la 40 m, gamma 2,08, sigma 3,57",
    ] + PROP_EXEMPLE[prop] + [
        "**.LoRaMedium.pathLoss.PL_d0_db = 127.41dB   # FLoRa 1.0.0 o are fixa; implicitul fork-ului e 103,139",
        "",
    ] + ini_adr(adr, False) + [
        "",
        "# compatibilitatea cu fork-ul (FLoRa 1.1.0 + modificarile noastre)",
        "**.loRaNodes[*].numApps = 1",
        "**.loRaNodes[*].app[0].typename = \"SimpleLoRaApp\"",
        "**.loRaNodes[*].**.energySourceModule = \"^.IdealEpEnergyStorage\"   # 1.0.0: \"IdealEpEnergyStorage\"",
        "**.loRaNodes[*].app[0].confirmedData = false",
        "**.loRaNodes[*].app[0].numberOfChannels = 1",
        "**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 1",
        "**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = false",
        "",
        "include %s/%s" % (EXEMPLE_DIR, fisier),
    ]
    return "\n".join(L) + "\n"


def scrie_exemple():
    """Etapa exemple: (propagare) x (exemplu) x (brat ADR); intoarce numele ini-urilor."""
    exporta_exemple()
    nume = []
    for prop in sorted(PROP_EXEMPLE):
        for gw, n, fara, cu in EXEMPLE:
            for adr in ADR_PRISTIN:
                brat = "%s_%s_%s" % (prop, gw, adr)
                f = "agricol_exemple_%s_n%d.ini" % (brat, n)
                with open(os.path.join(EX, f), "w") as out:
                    out.write(ini_exemplu(brat, prop, adr, n, fara if adr == "faraadr" else cu))
                nume.append(f)
    return nume


def main(argv=None):
    ap = argparse.ArgumentParser(description="ini-urile FLoRa ale scenariului agricol (Yascaribay et al. 2022)")
    ap.add_argument("--rural", default="hata", choices=sorted(PROPAGARE),
                    help="propagarea cazului „rural” in etapa de validare (implicit hata)")
    ap.add_argument("--ideal", default="oulu0", choices=sorted(PROPAGARE),
                    help="propagarea cazului „ideal” in etapa de validare (implicit oulu0)")
    ap.add_argument("--gw2", default="gw2a", choices=("gw2a", "gw2s"),
                    help="asezarea celor doua GW in etapa de validare (implicit gw2a, alaturate)")
    ap.add_argument("--repetitii", type=int, default=1,
                    help="campuri (seminte) pe brat si N, in ambele etape (implicit 1)")
    a = ap.parse_args(argv)
    if a.repetitii < 1:
        sys.exit("--repetitii: cel putin 1")
    if not os.path.isdir(EX):
        sys.exit("lipseste %s" % EX)
    for etapa, n_iter in (("calibrare", N_CALIBRARE), ("proba", N_PROBA), ("diag", N_DIAG), ("validare", N_VALIDARE),
                          ("pristin", N_PRISTIN), ("articol", N_ARTICOL), ("exemple", "100, 1000")):
        nume = scrie_exemple() if etapa == "exemple" else []
        rep = REPETITII_ARTICOL if etapa in ("articol", "exemple") else a.repetitii
        for brat, prop, gw, adr in ([] if etapa == "exemple" else brate(etapa, a.rural, a.ideal, a.gw2)):
            # articol: N = 200..1000 uniform, plus N = 100 pe grila din Fig. 9 (<brat>_grila.ini)
            for grila in ((False, True) if etapa == "articol" else (False,)):
                f = "agricol_%s_%s%s.ini" % (etapa, brat, "_grila" if grila else "")
                with open(os.path.join(EX, f), "w") as out:
                    out.write(ini(etapa, brat, prop, gw, adr, n_iter, rep, grila))
                nume.append(f)
        # ini-urile generate inainte pentru alte alegeri (--rural / --ideal / --gw2) ies din folder;
        # rezultatele lor raman in rezultate/flora/agricol/<etapa>/
        for f in sorted(os.listdir(EX)):
            if f.startswith("agricol_%s_" % etapa) and f.endswith(".ini") and f not in nume:
                with open(os.path.join(EX, f)) as vechi:
                    generat = "gen_agricol_inis.py" in vechi.readline()
                if generat:
                    os.remove(os.path.join(EX, f))
                    print("  sters %s (alta alegere de brate)" % f)
        with open(os.path.join(EX, "agricol_%s.lista" % etapa), "w") as out:
            out.write("\n".join(nume) + "\n")
        print("%-9s %d ini-uri (N = %s, %d %s), lista: examples/agricol_%s.lista"
              % (etapa, len(nume), ("100 pe grila + " + n_iter) if etapa == "articol" else n_iter, rep,
                 "repetitie" if rep == 1 else "repetitii", etapa))
    print("validare: rural = %s, ideal = %s, 2 GW = %s" % (a.rural, a.ideal, a.gw2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
