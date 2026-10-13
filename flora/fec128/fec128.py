# -*- coding: utf-8 -*-
"""Verificarea corectiei ferestrei FEC din FLoRa (2026-10-12, ADROPT_HISTORY.md S15) si comparatia
rularilor reluate cu arhiva. Rularile se fac cu ruleaza.sh (acelasi folder); aici raman:

  python3 fec128.py verifica              procedura de verificare din 2026-10-12: doua rulari scurte
                                          (4 km run 0; SNR -19 dB, o poarta), cu biblioteca veche si cu
                                          cea corectata, comparate cu arhiva (porneste 4 simulari scurte)
  python3 fec128.py compara A.sca B.sca   compara doua fisiere .sca (arhiva, reluare)

Corectia nu schimba lungimea sau momentele cadrelor si nu consuma numere aleatoare, iar decodarea
nu intra in ADR: orice scalar in afara celor de dupa decodare trebuie sa iasa identic bit cu bit.
compara() e folosit de articol_2/prezentare/stare_2026-10-12/date_stare.py si tools/history_s15.py.
"""
import os
import re
import subprocess
import sys
import time

SIM = "/home/andrei/dev/omnet/flora/simulations"
EX = SIM + "/examples"
INET = "/home/andrei/dev/omnet/inet4.4/src"
LIB = {"vechi": "/home/andrei/dev/omnet/flora/src",
       "nou": "/home/andrei/dev/omnet/flora_fec128/src"}
ENV = dict(os.environ,
           PATH="/home/andrei/tools/omnetpp-6.2.0/bin:" + os.environ.get("PATH", ""),
           LD_LIBRARY_PATH="/home/andrei/tools/omnetpp-6.2.0/lib:" + os.environ.get("LD_LIBRARY_PATH", ""))
# scalarii care au voie sa difere (numaratoarea dupa decodare) sau sa apara (verificarea continutului)
POT_DIFERI = {"FEC_gf256_total_recovered", "LoRa_NS_DER_after_FEC_gf256"}
NOI = {"FEC_gf256_payload_mismatch"}

def _out(ini, sub):
    """Iesirile ini-ului mutate din ../redus/<set>/ in ../redus/<sub(set)>/."""
    txt = open(os.path.join(EX, ini)).read()
    res = []
    for key in ("output-scalar-file", "output-vector-file"):
        val = re.search(r"^%s\s*=\s*(\S+)" % key, txt, re.M).group(1)
        m = re.match(r"\.\./redus/([^/]+)/(.+)$", val)
        if not m:
            raise SystemExit("cale neasteptata in %s: %s" % (ini, val))
        d = sub(m.group(1))
        os.makedirs(os.path.join(SIM, "redus", d, "logs"), exist_ok=True)
        res.append("--%s=../redus/%s/%s" % (key, d, m.group(2)))
    return res, m.group(1)


def runs(ini):
    out = subprocess.run(["opp_run", "-s", "-u", "Cmdenv", "-c", "General", "-f", ini, "-n",
                          ".:..:%s:%s" % (LIB["nou"], INET), "-q", "runnumbers"],
                         cwd=EX, env=ENV, capture_output=True, text=True).stdout
    return [int(x) for x in re.findall(r"\d+", out)]


def run_one(lib, ini, r, sub, extra=()):
    opts, s = _out(ini, sub)
    log = os.path.join(SIM, "redus", sub(s), "logs", "%s-run%d.log" % (ini[:-4], r))
    cmd = ["opp_run", "-u", "Cmdenv", "-c", "General", "-r", str(r), "-f", ini,
           "-n", ".:..:%s:%s" % (LIB[lib], INET), "-l", LIB[lib] + "/flora", "-l", INET + "/INET",
           *opts, *extra]
    t = time.time()
    with open(log, "w") as f:
        rc = subprocess.run(cmd, cwd=EX, env=ENV, stdout=f, stderr=subprocess.STDOUT).returncode
    ok = rc == 0 and "Calling finish()" in open(log, errors="replace").read()
    return ok, time.time() - t, log


def parse(p):
    """{(modul, nume): valoare} pentru scalari si campurile statisticilor, plus liniile config."""
    sc, cfg, stat = {}, {}, None
    for line in open(p, errors="replace"):
        if line.startswith("scalar "):
            m = re.match(r'scalar (\S+) ("[^"]*"|\S+) (\S+)', line)
            if m:                      # o rulare oprita poate lasa o linie trunchiata
                sc[(m.group(1), m.group(2))] = m.group(3)
        elif line.startswith("statistic "):
            m = re.match(r'statistic (\S+) ("[^"]*"|\S+)', line)
            stat = (m.group(1), m.group(2))
        elif line.startswith("field ") and stat:
            q = line.split()
            sc[(stat[0], stat[1] + ":" + q[1])] = q[2]
        elif line.startswith("bin ") and stat:
            q = line.split()
            sc[(stat[0], stat[1] + ":bin" + q[1])] = q[2]
        elif line.startswith("config "):
            q = line.rstrip("\n").split(" ", 2)
            if not q[1].startswith("output-"):
                cfg[q[1]] = q[2] if len(q) > 2 else ""
    return sc, cfg


def compara(a, b, quiet=False):
    """Compara arhiva a cu reluarea b. Intoarce (identic_in_afara_FEC, diferente_FEC, mismatch)."""
    A, ca = parse(a)
    B, cb = parse(b)
    dif_cfg = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    rest, fec = [], []
    for k in sorted(set(A) | set(B)):
        if k[1] in NOI:
            continue
        if A.get(k) != B.get(k):
            (fec if k[1] in POT_DIFERI else rest).append((k, A.get(k), B.get(k)))
    mism = [v for k, v in B.items() if k[1] == "FEC_gf256_payload_mismatch"]
    if not quiet:
        print("  config diferite: %s" % (dif_cfg or "niciunul"))
        print("  %d valori comparate; diferite in afara FEC: %d" % (len(set(A) | set(B)), len(rest)))
        for k, x, y in rest[:10]:
            print("    ", k, x, "->", y)
        for k, x, y in fec:
            print("  FEC  %s %s: %s -> %s" % (k[0], k[1], x, y))
        print("  FEC_gf256_payload_mismatch: %s" % (mism or "absent"))
    return not rest and not dif_cfg, fec, mism


def verifica():
    """Rulari scurte (4 km, un punct SNR langa prag) cu biblioteca veche si cea noua, comparate cu
    fisierele din arhiva: vechi = repetabilitatea FLoRa, nou = identitatea in afara FEC."""
    cazuri = [("redus_ned4km_ue.ini", 0)]
    out = subprocess.run(["opp_run", "-s", "-u", "Cmdenv", "-c", "General", "-f",
                          "redus_snr_prag_ue.ini", "-n", ".:..:%s:%s" % (LIB["nou"], INET), "-q", "runs"],
                         cwd=EX, env=ENV, capture_output=True, text=True).stdout
    m = re.search(r"Run (\d+): \$snrDb=-19, \$ngw=1,.*\$repetition=0\b", out)
    cazuri.append(("redus_snr_prag_ue.ini", int(m.group(1))))
    for ini, r in cazuri:
        for lib in ("vechi", "nou"):
            sub = lambda s, lib=lib: "_verificare_fec128/%s/%s" % (lib, s)
            ok, dt, log = run_one(lib, ini, r, sub)
            _, s = _out(ini, sub)
            d = os.path.join(SIM, "redus", sub(s))
            sca = max((os.path.join(d, f) for f in os.listdir(d) if f.endswith(".sca")), key=os.path.getmtime)
            print("%s run %d, biblioteca %s: %s in %.0f s -> %s" % (ini, r, lib, "ok" if ok else "ESEC", dt, sca))
            arh = os.path.join(SIM, "redus", s, os.path.basename(sca))
            print("  arhiva: %s" % arh)
            compara(arh, sca)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "verifica":
        verifica()
    elif a[0] == "compara":
        compara(a[1], a[2])
