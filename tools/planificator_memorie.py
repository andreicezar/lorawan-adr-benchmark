#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Porneste rularile ca GNU parallel, dar fara sa treaca de un buget de memorie (2026-11-18, scenariul Garlisi).

    python3 planificator_memorie.py --jobs 10 --mem-mb 9400 --joblog +<fisier> --comanda 'run_one {1} {2}' \\
        [--jurnal '<dosar>/logs/{1}-rep{2}.log'] < lista

De ce: o rulare FLoRa tine memoria fiecarei transmisii pana la sfarsit (masurat 2026-11-18, etapa lucrare: 157 MB
la 805 transmisii, 1480 MB la 175 747, 3563 MB la 334 506). Zece rulari Garlisi de 4 h la 8000 de pachete pe zi au
trecut de cei 12 GB ai WSL (oom-killer). In regimul UE, repetitiile NbTrans schimba numarul de transmisii, deci
varful nu se stie dinainte: de aceea rularile se si urmaresc.

Lista (stdin): o linie pe rulare, „<varf_mb> <arg1> <arg2> ...”; cu --jurnal, „<varf_mb> <durata_s> <arg1> ...”
(durata simulata, in s). In --comanda si in --jurnal, {1}, {2} ... se inlocuiesc cu argumentele.

Pornirea: cea mai grea intai. O rulare porneste numai daca are loc (--jobs), daca suma estimarilor celor in curs,
plus a ei, incape in --mem-mb si daca memoria disponibila a sistemului (MemAvailable), minus cresterea inca
asteptata a celor in curs si estimarea ei, ramane peste --rezerva-mb (asa se vede si ce ruleaza alaturi, de ex.
ns-3). O rulare mai mare decat bugetul porneste numai singura.

Urmarirea (la fiecare --pas secunde): memoria fiecarei rulari in curs (suma RSS a grupului ei de procese) si, cu
--jurnal, progresul ei (ultimul „t=” scris de Cmdenv in jurnal, fata de durata). Varful proiectat e cea mai mare
dintre doua extrapolari liniare pana la sfarsit (memoria FLoRa creste cu timpul simulat): de la prima masurare si
din ultimele 5 procente de progres (prinde o crestere care se accelereaza, de ex. cand ADR-ul ridica NbTrans),
plus 5 %. Estimarea unei rulari in curs: sub 5 % progres, cea din lista; de la 5 %, proiectia; niciodata sub RSS-ul
masurat. Daca suma estimarilor trece cu peste 10 % de buget (bugetul e tinta pornirilor; asa nu se pierde o
rulare aproape gata pentru o depasire mica), sau memoria disponibila minus cresterea asteptata scade sub rezerva
(pragul tare: oom-killer), rularea pornita cel mai recent e oprita (SIGKILL pe grupul ei) si pusa inapoi in
coada, cu estimarea ei de atunci; reporneste de la zero cand incape (o linie „AMANAT” pe ecran; joblog-ul are
numai rularile terminate). O rulare care ruleaza singura nu se amana.

--joblog: formatul GNU parallel (Seq Host Starttime JobRuntime Send Receive Exitval Signal Command); cu „+” in
fata, se adauga la fisier, ca la cron_joblog din cronometru.sh. Comanda ruleaza in bash, cu functiile exportate
(export -f) de rulator, intr-o sesiune proprie (grupul ei de procese se masoara si se opreste intreg). Ctrl-C
(SIGINT), SIGTERM si SIGHUP ajung la toate rularile in curs (SIGINT ca SIGINT, celelalte ca SIGTERM); un al doilea
semnal le opreste cu SIGKILL. Planificatorul asteapta rularile, apoi iese cu acelasi semnal.
"""
import argparse
import os
import re
import signal
import subprocess
import sys
import time

PAGINA_MB = os.sysconf("SC_PAGE_SIZE") / 2.0 ** 20
EVENT_T = re.compile(rb"\*\* Event #\d+\s+t=([-+0-9.eE]+)")
PRAG_PROIECTIE = 0.05     # progresul de la care estimarea e proiectia
FEREASTRA = 0.05          # panta recenta: din ultimele 5 procente de progres
MARJA = 1.05              # peste proiectie
TOLERANTA = 1.10          # amanarea pentru buget: numai peste 110 % din el (pornirea ramane la 100 %)


def ora():
    return time.strftime("%H:%M:%S")


def spune(text):
    try:
        print("[%s] %s" % (ora(), text), flush=True)
    except OSError:
        pass


def rss_pe_grupuri(grupuri):
    """{pgid: suma RSS (MB) a proceselor din grup}, pentru grupurile cerute, dintr-o singura trecere prin /proc."""
    tot = dict.fromkeys(grupuri, 0.0)
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open("/proc/" + d + "/stat", "rb") as f:
                st = f.read()
            g = int(st[st.rindex(b")") + 2:].split()[2])      # dupa „(comm)”: stare, ppid, pgrp
            if g not in tot:
                continue
            with open("/proc/" + d + "/statm", "rb") as f:
                tot[g] += int(f.read().split()[1]) * PAGINA_MB
        except (OSError, ValueError, IndexError):
            pass
    return tot


def mem_disponibila_mb():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 1024.0
    except OSError:
        pass
    return float("inf")


def timp_simulat(cale, dupa):
    """Ultimul „t=” din jurnalul Cmdenv, daca jurnalul a fost scris dupa momentul „dupa”; altfel None."""
    try:
        if os.path.getmtime(cale) < dupa:
            return None
        with open(cale, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 16384))
            coada = f.read()
    except OSError:
        return None
    t = None
    for m in EVENT_T.finditer(coada):
        t = m.group(1)
    try:
        return float(t) if t is not None else None
    except ValueError:
        return None


class Rulare:
    def __init__(self, varf, durata, args, comanda, jurnal):
        self.varf, self.durata, self.args = varf, durata, args
        self.cmd = self.inlocuieste(comanda)
        self.jurnal = self.inlocuieste(jurnal) if jurnal else None
        self.reset()

    def inlocuieste(self, sablon):
        for k, v in enumerate(self.args, 1):
            sablon = sablon.replace("{%d}" % k, v)
        return sablon

    def reset(self):
        self.p, self.t0, self.seq = None, None, None
        self.probe, self.rss, self.proiectat = [], 0.0, None

    def progres(self):
        return self.probe[-1][0] if self.probe else 0.0

    def urmareste(self, rss):
        self.rss = rss
        if not self.jurnal or not self.durata:
            return
        t = timp_simulat(self.jurnal, self.t0)
        if t is None:
            return
        f = min(t / self.durata, 1.0)
        if self.probe and f <= self.probe[-1][0]:
            return                       # fara progres nou (de ex. finish(), la sfarsit)
        self.probe.append((f, self.rss))
        f0, m0 = self.probe[0]
        if f - f0 < FEREASTRA or f >= 1.0:
            return
        pante = [(self.rss - m0) / (f - f0)]
        for fk, mk in reversed(self.probe[:-1]):
            if f - fk >= FEREASTRA:
                pante.append((self.rss - mk) / (f - fk))
                break
        self.proiectat = (self.rss + max(pante) * (1.0 - f)) * MARJA

    def estimare(self):
        if self.proiectat is None or self.progres() < PRAG_PROIECTIE:
            return max(self.varf, self.rss)
        return max(self.proiectat, self.rss)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--mem-mb", type=float, required=True)
    ap.add_argument("--joblog", required=True)
    ap.add_argument("--comanda", required=True)
    ap.add_argument("--jurnal", default=None, help="jurnalul Cmdenv al unei rulari, cu {1}, {2} ...")
    ap.add_argument("--pas", type=float, default=10.0, help="secunde intre masurari (implicit 10)")
    ap.add_argument("--rezerva-mb", type=float, default=1000.0,
                    help="memoria disponibila care trebuie sa ramana libera (implicit 1000 MB)")
    a = ap.parse_args(argv)

    coada = []
    for line in sys.stdin:
        q = line.split()
        if a.jurnal and len(q) >= 3:
            coada.append(Rulare(float(q[0]), float(q[1]), q[2:], a.comanda, a.jurnal))
        elif not a.jurnal and len(q) >= 2:
            coada.append(Rulare(float(q[0]), None, q[1:], a.comanda, None))
    coada.sort(key=lambda r: -r.varf)

    path = a.joblog[1:] if a.joblog.startswith("+") else a.joblog
    if not a.joblog.startswith("+") or not os.path.exists(path) or os.path.getsize(path) == 0:
        with open(path, "w") as f:
            f.write("Seq\tHost\tStarttime\tJobRuntime\tSend\tReceive\tExitval\tSignal\tCommand\n")

    in_curs = {}        # pid -> Rulare
    semnale = []
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda semn, _f: semnale.append(semn))
    seq = 0
    urmatoarea = 0.0

    def scrie_joblog(r, stare):
        cod = os.waitstatus_to_exitcode(stare) if hasattr(os, "waitstatus_to_exitcode") else (stare >> 8)
        r.p.returncode = cod
        with open(path, "a") as f:
            f.write("%d\t:\t%.3f\t%10.3f\t0\t0\t%d\t%d\t%s\n" % (
                r.seq, r.t0, time.time() - r.t0, max(cod, 0), -cod if cod < 0 else 0, r.cmd))

    def culege():
        while in_curs:
            try:
                pid, stare = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                return
            if pid == 0:
                return
            r = in_curs.pop(pid, None)
            if r is not None:
                scrie_joblog(r, stare)

    def amana(r, motiv):
        try:
            os.killpg(r.p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            _, stare = os.waitpid(r.p.pid, 0)
        except ChildProcessError:
            stare = None
        del in_curs[r.p.pid]
        if stare is not None and not (os.WIFSIGNALED(stare) and os.WTERMSIG(stare) == signal.SIGKILL):
            scrie_joblog(r, stare)           # se terminase singura intre timp
            return
        nou = max(r.varf, r.estimare())
        spune("AMANAT %s: %s; estimarea de acum %.0f MB (la %.0f %% din rulare); reporneste de la zero cand "
              "incape" % (r.cmd, motiv, nou, 100 * r.progres()))
        r.varf = nou
        r.reset()
        coada.append(r)
        coada.sort(key=lambda x: -x.varf)

    def crestere():
        return sum(max(0.0, r.estimare() - r.rss) for r in in_curs.values())

    while coada or in_curs:
        if semnale:
            break
        culege()
        if time.time() >= urmatoarea:
            urmatoarea = time.time() + a.pas
            harta = rss_pe_grupuri(in_curs)          # grupul unei rulari = pid-ul ei (sesiune proprie)
            for pid, r in in_curs.items():
                r.urmareste(harta[pid])
            while len(in_curs) >= 2:
                folosit = sum(r.estimare() for r in in_curs.values())
                if folosit <= TOLERANTA * a.mem_mb:
                    break
                amana(max(in_curs.values(), key=lambda x: x.t0),
                      "suma estimarilor %.0f MB trece de 110 %% din bugetul de %.0f MB" % (folosit, a.mem_mb))
            if len(in_curs) >= 2:
                ramas = mem_disponibila_mb() - crestere()
                if ramas < a.rezerva_mb:     # o singura amanare pe pas: memoria se reciteste la pasul urmator
                    amana(max(in_curs.values(), key=lambda x: x.t0),
                          "memoria disponibila minus cresterea asteptata, %.0f MB, sub rezerva de %.0f MB"
                          % (ramas, a.rezerva_mb))
        while len(in_curs) < a.jobs and coada:
            folosit = sum(r.estimare() for r in in_curs.values())
            ramas = mem_disponibila_mb() - crestere()
            ales = next((r for r in coada if not in_curs or (folosit + r.varf <= a.mem_mb
                                                            and ramas - r.varf >= a.rezerva_mb)), None)
            if ales is None:
                break
            coada.remove(ales)
            seq += 1
            ales.p = subprocess.Popen(["bash", "-c", ales.cmd], start_new_session=True)
            ales.t0, ales.seq = time.time(), seq
            in_curs[ales.p.pid] = ales
        time.sleep(0.5)

    if not semnale:
        return 0
    semn = semnale[0]
    trimis = signal.SIGINT if semn == signal.SIGINT else signal.SIGTERM
    for r in in_curs.values():
        try:
            os.killpg(r.p.pid, trimis)
        except ProcessLookupError:
            pass
    fortat = False
    while in_curs:
        culege()
        if len(semnale) > 1 and not fortat:
            fortat = True
            for r in in_curs.values():
                try:
                    os.killpg(r.p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        time.sleep(0.2)
    signal.signal(semn, signal.SIG_DFL)
    os.kill(os.getpid(), semn)
    return 128 + semn


if __name__ == "__main__":
    sys.exit(main())
