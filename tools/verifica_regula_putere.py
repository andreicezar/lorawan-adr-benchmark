# -*- coding: utf-8 -*-
"""Verificarea regulii de putere a articolului in ambele porturi (2026-10-05), pe o rulare scurta.

Cu regula (ns-3 --adrTxPowerPaperRule, FLoRa adrOptTxPowerPaperRule), orice configuratie
diferita de (SF7, NbTrans = 1) se trimite la puterea maxima. Pornirea celulei dense este la
(SF7, 1) cu 2 dBm, deci la sfarsit un dispozitiv care nu e la (SF7, 1) trebuie sa fie la 14 dBm.
Cu regulile vechi raman dispozitive la SF > 7 sau NbTrans > 1 sub 14 dBm.

Rularea: celula densa cu propagarea FLoRa, ciclul UE de 1% si limita de 3 s, primele 100 de
dispozitive, 13 000 s (~43 de cadre: doua decizii ADRopt), ADRopt + putere FARA FEC (tinta 0,01
impinge multe dispozitive peste (SF7, 1), deci verificarea deosebeste regulile).
FLoRa: ini-ul generat cu gen_redus_inis.py --n 100 --mod ue; .sca confirma si parametrul.

    python3 ~/dev/tools/verifica_regula_putere.py      # iesire 0 = regula se aplica in ambele
Rezultatele: omnet/flora/simulations/redus/verificare_putere/.
"""
import collections
import glob
import os
import subprocess
import sys
import time

sys.path.insert(0, "/home/andrei/dev")
from lora_analysis import ns3 as N3  # noqa: E402

DEV = "/home/andrei/dev"
NS = DEV + "/ns3/ns-3-dev"
SIM = DEV + "/omnet/flora/simulations"
OUT = SIM + "/redus/verificare_putere"
FLORA_SRC = DEV + "/omnet/flora/src"
INET_SRC = DEV + "/omnet/inet4.4/src"
OMNET = "/home/andrei/tools/omnetpp-6.2.0"
N, T = 100, 13000


def run(cmd, cwd, log, env=None):
    t0 = time.time()
    with open(log, "w") as f:
        rc = subprocess.call(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, env=env, timeout=3600)
    return rc, time.time() - t0


def summary(name, rows):
    """rows: (sf, nbTrans, tp_dBm, comenzi). Intoarce True daca regula se aplica."""
    n = len(rows)
    cmd = sum(1 for r in rows if r[3] > 0)
    other = [r for r in rows if not (r[0] == 7 and r[1] == 1)]
    bad = [r for r in other if r[2] < 14 - 1e-6]
    at71 = collections.Counter(int(round(r[2])) for r in rows if r[0] == 7 and r[1] == 1)
    cfg = collections.Counter((r[0], r[1]) for r in other)
    print("%-6s %d dispozitive, %d cu comenzi; la (SF7, 1): %d, puteri %s" % (
        name, n, cmd, sum(at71.values()), dict(sorted(at71.items()))))
    print("       altfel: %d %s; dintre ele sub 14 dBm: %d" % (len(other), dict(sorted(cfg.items())), len(bad)))
    if not n or not cmd:
        print("       EROARE: nicio comanda ADRopt aplicata, verificarea nu spune nimic")
        return False
    if bad:
        print("       EROARE: regula nu se aplica (exemple: %s)" % bad[:5])
        return False
    if not other:
        print("       atentie: toate dispozitivele sunt la (SF7, 1); verificarea nu deosebeste regulile")
    return True


def ns3():
    binp = sorted(glob.glob(NS + "/build/scratch/adropt/ns*-adropt-optimized"))
    if not binp:
        print("ns-3   EROARE: lipseste binarul adropt (./ns3 build adropt)")
        return False
    out = OUT + "/ns3.csv"
    cmd = [binp[0], "--topologyFile=%s/ned_topology/dense1k_topology.csv" % DEV,
           "--nDevices=%d" % N, "--nGateways=1", "--simTime=%d" % T, "--pktInterval=300",
           "--pktSize=15", "--initialSF=7", "--initialTP=2", "--fadingModel=rayleigh",
           "--shadowingSigmaDb=3.57", "--adrMarginEta=0", "--optimizeTxPower=true",
           "--adrTxPowerPerRatio=1.0", "--adrNbTransFloorPer=1.0", "--historyRange=20",
           "--deviceMargin=15", "--adrType=ns3::AdrOptComponent", "--fec=false",
           "--outputFile=" + out, "--rngRun=1",
           "--pathLossExponent=2.08", "--refDistance=100", "--refLoss=103.139",
           "--adrDutyCycleBudget=3", "--adrTxPowerPaperRule=true"]
    env = dict(os.environ, LD_LIBRARY_PATH="%s/build/lib:%s" % (NS, os.environ.get("LD_LIBRARY_PATH", "")))
    rc, dt = run(cmd, NS, OUT + "/ns3.log", env)
    nodes = N3.nodes_path(out)
    if rc != 0 or not os.path.exists(nodes):
        print("ns-3   EROARE: rularea a esuat (cod %d; jurnal %s/ns3.log)" % (rc, OUT))
        return False
    rows = [(int(float(q["finalSF"])), int(float(q["finalNbTrans"])), float(q["finalTP_dBm"]),
             float(q["receivedADRCommands"])) for q in N3.read(nodes)]
    print("ns-3   rulare: %.0f s" % dt)
    return summary("ns-3", rows)


def flora():
    rc = subprocess.call([sys.executable, DEV + "/ned_topology/gen_redus_inis.py", "--n", str(N),
                          "--mod", "ue", "--inis", "adropt_dense1k_pow.ini"], stdout=subprocess.DEVNULL)
    ini = "redus_n%d_ue_adropt_dense1k_pow.ini" % N
    if rc != 0 or not os.path.exists(SIM + "/examples/" + ini):
        print("FLoRa  EROARE: generarea ini-ului a esuat")
        return False
    sca = OUT + "/flora.sca"
    cmd = [OMNET + "/bin/opp_run", "-u", "Cmdenv", "-c", "General", "-r", "0", "-f", ini,
           "-n", ".:..:%s:%s" % (FLORA_SRC, INET_SRC), "-l", FLORA_SRC + "/flora", "-l", INET_SRC + "/INET",
           "--sim-time-limit=%ds" % T, "--output-scalar-file=" + sca,
           "--output-vector-file=" + OUT + "/flora.vec",
           "--**.networkServer.app[0].enableFEC=false",
           "--**.loRaNodes[*].app[0].enableFecEncoder=false"]
    env = dict(os.environ, PATH=OMNET + "/bin:" + os.environ.get("PATH", ""),
               LD_LIBRARY_PATH=OMNET + "/lib:" + os.environ.get("LD_LIBRARY_PATH", ""))
    rc, dt = run(cmd, SIM + "/examples", OUT + "/flora.log", env)
    if rc != 0 or not os.path.exists(sca):
        print("FLoRa  EROARE: rularea a esuat (cod %d; jurnal %s/flora.log)" % (rc, OUT))
        return False
    dev = collections.defaultdict(dict)
    par = {}
    for line in open(sca, errors="replace"):
        p = line.split()
        if len(p) >= 4 and p[0] == "scalar" and ".loRaNodes[" in p[1] and p[1].endswith(".app[0]"):
            dev[p[1]][p[2]] = p[3]
        elif len(p) >= 4 and p[0] == "par" and p[1].endswith("networkServer.app[0]"):
            par[p[2]] = p[3]
    print("FLoRa  rulare: %.0f s; parametri: adrOptTxPowerPaperRule = %s, adroptOptimizeTxPower = %s, "
          "enableFEC = %s, adrOptDutyCycleBudget = %s" % (
              dt, par.get("adrOptTxPowerPaperRule"), par.get("adroptOptimizeTxPower"),
              par.get("enableFEC"), par.get("adrOptDutyCycleBudget")))
    if par.get("adrOptTxPowerPaperRule") != "true":
        print("FLoRa  EROARE: parametrul adrOptTxPowerPaperRule nu este true in rulare")
        return False
    rows = [(int(float(s["finalSF"])), int(float(s.get("finalNbTrans", 1))), float(s["finalTP"]),
             float(s.get("receivedADRCommands", 0))) for s in dev.values() if "finalSF" in s]
    return summary("FLoRa", rows)


os.makedirs(OUT, exist_ok=True)
print("Regula de putere a articolului: %d dispozitive, %d s, ADRopt + putere fara FEC, conditiile UE" % (N, T))
ok3 = ns3()
okf = flora()
print("REZULTAT: %s" % ("regula se aplica in ambele porturi" if ok3 and okf else "VERIFICAREA A ESUAT"))
sys.exit(0 if ok3 and okf else 1)
