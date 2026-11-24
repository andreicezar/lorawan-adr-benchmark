# -*- coding: utf-8 -*-
"""Scenariul agricol din Yascaribay et al., Agriculture 12(6):786, 2022 (FLoRa, 5 x 5 km, ED uniform, 1 sau
2 GW): rularile omnet/flora/simulations/ruleaza_agricol.sh fata de curbele articolului.

  python3 -m lora_analysis agricol [--etapa calibrare|proba|validare|pristin] [--in <folder>] [--out <folder>]
                                   [--rural <propagare>] [--ideal <propagare>] [--gw2 <asezare>]
  python3 -m lora_analysis agricol --etapa diag [--in <folder>]   (= python3 -m lora_analysis downlink_diag)

Bratele ADR: faraadr; adrflora / adrfloraavg = ADR-ul serverului FLoRa 1.0.0 (adrMethod "flora" in fork-ul nostru,
cu adrFloraCombining "max" / "avg"; in FLoRa 1.3.2 neschimbat, adrMethod "max" / "avg"), cel din articol, deci
tinta reproducerii (articolul nu spune varianta: "max" e implicitul, "avg" e in toate ini-urile FLoRa); adrstd =
ADR-TTN al campaniei, alt algoritm, pentru comparatie. Toate bratele cu ADR se compara cu curba „cu ADR” a articolului.
  pristin    aceleasi tabele si figuri ca validarea, pentru rularile pe FLoRa 1.3.2 neschimbat (referinta:
             ADR-ul FLoRa original), ca sa se vada ca adrMethod "flora" din fork face acelasi lucru
  articol    scenariul articolului cat se poate de identic: aceleasi tabele si figuri, cu mediile simple pe cele
             5 repetitii si fara corectia de camp (ca in articol), plus verificarile probei la N = 100 (grila
             din Fig. 9)
  exemple    exemplele FLoRa 1.0.0 (n100-gw1, n1000-gw1, n1000-gw2: pozitiile, SF / TP si GW-urile lor), cu
             propagarea lor (lns357, sigma 3,57, comparata cu cazul rural al articolului) si fara umbrire (lns0,
             comparata cu cazul ideal); la fel, medii pe 5 repetitii fara corectia de camp

Rularile: <in>/<brat>-n<N>-rep<k>.sca, bratul = <propagare>_<GW>_<ADR> (scripturi/ned_topology/
gen_agricol_inis.py); implicit <in> = ~/dev/rezultate/flora/agricol/<etapa> si <out> =
~/dev/rezultate/analize/agricol/<etapa>. O rulare oprita (jurnalul logs/<ini>-run<k>.log fara
„Calling finish()” sau cu „SIGINT or SIGTERM received”) se sare: OMNeT++ scrie rezultate si atunci.
  calibrare  livrarea fara ADR la N = 100 si 500, pe brat, fata de cele trei cazuri ale articolului
             (rural 1 GW, ideal 1 GW, rural 2 GW): ce propagare si ce asezare a GW se potrivesc, si
             optiunile generatorului pentru validare (GEN_ARGS)
  proba      bratele validarii cu N = 100: tabelele validarii plus verificarile ADR-ului, brat cu ADR fata
             de perechea fara ADR pe acelasi camp (acelasi camp, noduri fantoma la server, comenzi trimise
             si primite, SF / TP schimbate, ED scoase din acoperire de comenzi, castigul ADR); fara figuri
  validare   pe caz si N: livrarea noastra fata de articol, castigul ADR, energia pe ED, coliziunile la
             GW, SF / TP / NbTrans finale, comenzile ADR primite, ED-urile scoase / aduse in acoperire de ADR
             si cele acoperite la pornire care n-au primit nicio comanda (repetitia 0, fata de perechea fara
             ADR pe acelasi camp); figurile pereche ale articolului: livrare.png (Fig. 10-12), energie.png
             (Fig. 13), coliziuni.png (Fig. 14)
In ambele: agricol_<etapa>.csv cu mediile pe (brat, N). Livrarea = LoRa_NS_DER (pachete unice la server /
pachete trimise de ED), ca in articol; ± = semilatimea intervalului Student de 99 % peste repetitii (campuri),
numai cu cel putin doua (implicit e o rulare pe brat si N: gen_agricol_inis.py --repetitii).
Corectia de camp (bratele fara ADR): fara ADR, livrarea FLoRa = acoperirea campului (cadre peste sensibilitatea
SF-ului la cel putin un GW) minus coliziunile (verificat 2026-10-16: la 0,7-1 pp sub ea cu 100 de ED, 2,5-5 pp cu
500). Campul tras (pozitii, SF / TP initiale) poate abate livrarea cu ~5 pp la 100 de ED fata de media campurilor;
„corectat” = livrarea + (acoperirea medie a modelului - acoperirea campului). Comparatia cu articolul si alegerea
din calibrare folosesc livrarea corectata; diferentele intre brate (acelasi camp la acelasi N) raman cele masurate.
Cazurile validarii se deduc din brate (propagarea care apare si cu 2 GW = rural, cealalta = ideal);
--rural / --ideal le impun. Punctele articolului sunt citite de pe figuri (livrarea ± 1 pp; din Fig. 14
numai cateva puncte lizibile pentru curbele de jos).
"""
import argparse
import csv
import functools
import glob
import math
import os
import random
import re
from collections import defaultdict

from . import flora, stats

REZ = "/home/andrei/dev/rezultate/flora/agricol"
ANALIZE = "/home/andrei/dev/rezultate/analize/agricol"
FISIER = re.compile(r"^(?P<brat>(?P<prop>[a-z0-9]+)_(?P<gw>gw\d[a-z]?)_(?P<adr>faraadr|adrfloraavg|adrflora|adrstd))"
                    r"-n(?P<n>\d+)-rep(?P<rep>\d+)\.sca$")

# ---------------------------------------------------------------- punctele articolului (citite de pe figuri)
N_ART = list(range(100, 1001, 100))
LIVRARE_ART = {   # %, (caz, numarul de GW, „adr” = cu ADR / „faraadr”): Fig. 10 (ideal), Fig. 11 / 12 (rural)
    ("ideal", 1, "adr"): [94, 94, 93, 93, 92, 91, 90, 90, 89, 88],
    ("ideal", 1, "faraadr"): [84, 84, 83, 83, 82, 77, 76, 76, 75, 71],
    ("rural", 1, "adr"): [69, 69, 68, 68, 67, 66, 65, 65, 64, 63],
    ("rural", 1, "faraadr"): [59, 59, 58, 58, 57, 56, 55, 55, 54, 53],
    ("rural", 2, "adr"): [87, 87, 86, 86, 85, 85, 84, 84, 84, 83],
    ("rural", 2, "faraadr"): [58, 58, 58, 57, 57, 56, 55, 54, 54, 53],
}
# J pe ED intr-o zi, Fig. 13: cele patru curbe rurale (1 / 2 GW, cu / fara ADR) se suprapun
ENERGIE_ART = [6.5, 7.0, 7.5, 9.0, 10.5, 11.5, 14.0, 15.0, 15.7, 16.5]
COLIZIUNI_ART = {   # Fig. 14, coliziuni la toate GW intr-o zi: {N: valoare}, (numarul de GW, „adr” / „faraadr”)
    (2, "adr"): dict(zip(N_ART, [9500, 15500, 19000, 25000, 28000, 33500, 37500, 47000, 58000, 66000])),
    (2, "faraadr"): {100: 500, 500: 5500, 1000: 11000},
    (1, "adr"): {100: 0, 500: 1500, 1000: 6500},
    (1, "faraadr"): {100: 0, 500: 1500, 1000: 5500},
}
# Bratele ADR: adrflora / adrfloraavg = ADR-ul serverului FLoRa 1.0.0 (adrMethod "flora"), cel din articol,
# deci tinta reproducerii; articolul nu spune varianta: "max" e implicitul din NED, "avg" e cea din toate
# ini-urile FLoRa (exemplele si omnetpp.ini). adrstd = ADR-TTN al campaniei noastre, alt algoritm, pentru comparatie.
ADR_BRATE = ("faraadr", "adrflora", "adrfloraavg", "adrstd")
ADR_PORNIT = ("adrflora", "adrfloraavg", "adrstd")
ADR_TEXT = {"faraadr": "fără ADR", "adrflora": "ADR FLoRa max", "adrfloraavg": "ADR FLoRa avg", "adrstd": "ADR-TTN"}


def articol(caz, ngw, adr, n):
    """Livrarea din articol (%) pentru cazul dat la N ED (orice brat cu ADR se compara cu curba „cu ADR” a
    articolului); None in afara grilei 100 ... 1000."""
    v = LIVRARE_ART.get((caz, ngw, "faraadr" if adr == "faraadr" else "adr"))
    return v[N_ART.index(n)] if v and n in N_ART else None


# ---------------------------------------------------------------- rularile
def terminata(path, logs):
    """True / False dupa jurnalul rularii (logs/<ini fara .ini>-run<k>.log, numele si numarul rularii din
    antetul .sca); None daca jurnalul lipseste."""
    ini = nr = None
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("run ") and nr is None:
                m = re.match(r"run [^-\s]+-(\d+)-", line)
                nr = int(m.group(1)) if m else None
            elif line.startswith("attr inifile "):
                ini = line.split(None, 2)[2].strip()
            elif line.startswith("attr runnumber "):
                nr = int(line.split()[2])
            elif line.startswith(("par ", "scalar ", "statistic ")):
                break
    if not ini or nr is None:
        return None
    lf = os.path.join(logs, "%s-run%d.log" % (os.path.splitext(os.path.basename(ini))[0], nr))
    if not os.path.exists(lf):
        return None
    with open(lf, errors="replace") as f:
        txt = f.read()
    return "Calling finish()" in txt and "SIGINT or SIGTERM received" not in txt


def rulare(path, prop=None, gw=None, adr=None, corectie=True):
    """Cifrele unei rulari: der (%), e_ed (J pe ED), coll / sub (coliziuni / receptii sub sensibilitate,
    adunate pe GW), tx (cadre fizice), nED, nGW, sf / tp / nb / cmds (medii pe ED: SF, TP in dBm,
    NbTrans finale, comenzi ADR primite), down / dropDC (downlink-uri trimise / pierdute din cauza
    ciclului GW, adunate pe GW). Bratele fara ADR (SF / TP finale = initiale) au si acop (acoperirea campului,
    %, ponderata cu pachetele trimise), acop_medie si der_cor = der + acop_medie - acop."""
    data = flora.scalars(path)
    nsc = flora.ns(data)
    r = {"der": 100.0 * float(nsc.get("LoRa_NS_DER", float("nan"))), "coll": 0.0, "sub": 0.0, "tx": 0.0,
         "down": 0.0, "dropDC": 0.0, "nGW": 0}
    e = ne = 0.0
    app = defaultdict(float)
    nn = 0
    camp = corectie and adr == "faraadr" and prop in MODEL and gw in GW_POZ
    ajung = trimise = 0.0
    for mod, s in data.items():
        if "loRaNodes[" in mod:
            if mod.endswith("energyConsumer") and "totalEnergyConsumed" in s:
                e += float(s["totalEnergyConsumed"])
                ne += 1
            elif mod.endswith("LoRaNic.mac") and "numSent" in s:
                r["tx"] += float(s["numSent"])
            elif mod.endswith("app[0]") and "finalSF" in s:
                nn += 1
                app["sf"] += float(s["finalSF"])
                app["tp"] += float(s.get("finalTP", 0.0))
                app["nb"] += float(s.get("finalNbTrans", 0.0))
                app["cmds"] += float(s.get("receivedADRCommands", 0.0))
                if camp and "positionX" in s:
                    k = float(s.get("sentPackets", 0.0))
                    ajung += k * p_ajunge(prop, gw, float(s["positionX"]), float(s["positionY"]),
                                          float(s["finalSF"]), float(s.get("finalTP", 0.0)))
                    trimise += k
        elif "loRaGW[" in mod:
            if mod.endswith("radio.receiver"):
                r["nGW"] += 1
                r["coll"] += float(s.get("numCollisions", 0.0))
                r["sub"] += float(s.get("rcvBelowSensitivity", 0.0))
            elif mod.endswith("LoRaGWNic.mac"):
                r["down"] += float(s.get("GW_forwardedDown", 0.0))
                r["dropDC"] += float(s.get("GW_droppedDC", 0.0))
    r["e_ed"] = e / ne if ne else float("nan")
    r["nED"] = nn
    for k in ("sf", "tp", "nb", "cmds"):
        r[k] = app[k] / nn if nn else float("nan")
    r["acop"] = r["acop_medie"] = r["der_cor"] = float("nan")
    if camp and trimise:
        r["acop"] = 100.0 * ajung / trimise
        r["acop_medie"] = acoperire_medie(prop, gw)
        r["der_cor"] = r["der"] + r["acop_medie"] - r["acop"]
    return r


# modelul de propagare pe care il cere fiecare brat, cum apare in .sca: (clasa, sigma; None = fara sigma)
MODEL = {"hata": ("LoRaHataOkumura", None), "oulu0": ("LoRaPathLossOulu", 0.0), "oulu78": ("LoRaPathLossOulu", 7.8),
         # etapa exemple: propagarea exemplelor FLoRa 1.0.0 (127,41 dB la 40 m, gamma 2,08), cu sigma lor si fara
         "lns357": ("LoRaLogNormalShadowing", 3.57), "lns0": ("LoRaLogNormalShadowing", 0.0)}

# ---------------------------------------------------------------- acoperirea (corectia de camp)
# Distributiile campului sunt cele din gen_agricol_inis.py: ED uniform pe 5 x 5 km, SF 7-12, TP {2, 5, 8, 11,
# 14} dBm, GW la pozitiile de mai jos; daca generatorul se schimba, se schimba si aici.
SENS = {7: -124, 8: -127, 9: -130, 10: -133, 11: -135, 12: -137}   # dBm, BW 125 kHz (LoRaReceiver)
TPS = (2, 5, 8, 11, 14)
GW_POZ = {"gw1": [(2500, 2500)], "gw2a": [(2500, 2500), (2550, 2500)], "gw2s": [(1250, 2500), (3750, 2500)],
          # GW-urile exemplelor FLoRa (n100-gw1 / n1000-gw1 si n1000-gw2)
          "gw1e": [(544, 544)], "gw2e": [(544, 544), (1300, 544)]}
LATURA = 5000.0


def _pl(prop, d):
    """Pierderea medie pe drum (dB) a modelului FLoRa, fara umbrire."""
    if prop.startswith("lns"):   # LoRaLogNormalShadowing (FLoRa 1.0.0): fara limita sub d0, ca in FLoRa
        return 127.41 + 10 * 2.08 * math.log10(max(d, 1e-3) / 40.0)
    d = max(d, 1.0)
    if prop == "hata":
        return 127.5 + 35.2 * math.log10(d / 1000.0)
    return 128.95 + 23.2 * math.log10(d / 1000.0) - 2.0     # LoRaPathLossOulu, castig de antena 2 dB


def p_ajunge(prop, gw, x, y, sf, tp):
    """Probabilitatea ca un cadru al ED-ului (x, y, SF, TP in dBm) sa treaca de sensibilitate la cel putin un
    GW; umbrirea (sigma) e trasa la fiecare receptie, independent pe GW."""
    sigma = MODEL[prop][1] or 0.0
    rateaza = 1.0
    for gx, gy in GW_POZ[gw]:
        marja = tp - _pl(prop, math.hypot(x - gx, y - gy)) - SENS[int(sf)]
        p = (1.0 if marja >= 0 else 0.0) if sigma == 0 else 0.5 * (1 + math.erf(marja / (sigma * math.sqrt(2))))
        rateaza *= 1.0 - p
    return 1.0 - rateaza


_MEDII = {}


def acoperire_medie(prop, gw, esantioane=100000):
    """Acoperirea (%) medie pe campuri aleatoare; asteptarea nu depinde de N (abaterea ~0,2 pp)."""
    if (prop, gw) not in _MEDII:
        r = random.Random(12345)
        s = sum(p_ajunge(prop, gw, r.uniform(0, LATURA), r.uniform(0, LATURA), r.randint(7, 12), r.choice(TPS))
                for _ in range(esantioane))
        _MEDII[(prop, gw)] = 100.0 * s / esantioane
    return _MEDII[(prop, gw)]


def model(path):
    """(clasa modelului de propagare, sigma sau None) din liniile „par” ale .sca (LoRaMedium.pathLoss)."""
    p = flora.params(path).get("LoRaNetworkTest.LoRaMedium.pathLoss", {})
    tip = p.get("typename", "").strip('"\\').split(".")[-1]
    try:
        sigma = float(p["sigma"])
    except (KeyError, ValueError):
        sigma = None
    return tip, sigma


def colecteaza(folder, corectie=True):
    """({(brat, N): [rulare()]}, [rulari oprite], [rulari cu alt model de propagare decat cere bratul],
    cate .sca nu au jurnal). Cele oprite si cele cu alt model se sar (2026-10-15: cheia pathLossType a fost
    ignorata de OMNeT++ si toate bratele au rulat LoRaLogNormalShadowing). corectie=False: fara corectia de
    camp (etapa articol: mediile simple pe repetitii, ca in articol)."""
    runs, oprite, gresite, fara_jurnal = defaultdict(list), [], [], 0
    logs = os.path.join(folder, "logs")
    for sca in sorted(glob.glob(os.path.join(folder, "*.sca"))):
        m = FISIER.match(os.path.basename(sca))
        if not m:
            continue
        ok = terminata(sca, logs)
        if ok is False:
            oprite.append(os.path.basename(sca))
            continue
        cerut = MODEL.get(m.group("prop"))
        tip, sigma = model(sca)      # tip gol: .sca fara liniile „par”, nu se poate verifica
        if cerut and tip and (tip != cerut[0] or (cerut[1] is not None and sigma != cerut[1])):
            gresite.append("%s (%s, sigma %s)" % (os.path.basename(sca), tip or "?", sigma))
            continue
        fara_jurnal += ok is None
        r = rulare(sca, m.group("prop"), m.group("gw"), m.group("adr"), corectie)
        r["rep"] = int(m.group("rep"))
        r["sca"] = sca
        runs[(m.group("brat"), int(m.group("n")))].append(r)
    return runs, oprite, gresite, fara_jurnal


def parti(brat):
    """(propagare, GW, ADR) din numele bratului."""
    p, g, a = brat.split("_")
    return p, g, a


def ngw(gw):
    return int(gw[2])


def medie(rs, k):
    return stats.mean([r[k] for r in rs])


def are_valoare(x):
    """Media exista: stats.mean da None cand toate valorile lipsesc (de ex. acoperirea fara corectia de camp)."""
    return x is not None and not math.isnan(x)


def rezumat(runs):
    """[{brat, propagare, gw, adr, N, rep, der, der_ci, ...}] ordonat dupa brat si N."""
    import pandas as pd
    out = []
    for (brat, n), rs in sorted(runs.items()):
        p, g, a = parti(brat)
        der, ci = stats.ci99(pd.Series([r["der"] for r in rs]))
        row = {"brat": brat, "propagare": p, "gw": g, "adr": a, "N": n, "rep": len(rs), "der": der, "der_ci": ci}
        for k in ("acop", "acop_medie", "der_cor", "e_ed", "coll", "sub", "tx", "sf", "tp", "nb", "cmds", "down",
                  "dropDC"):
            row[k] = medie(rs, k)
        out.append(row)
    # Bratele cu ADR: aceeasi corectie de camp ca perechea fara ADR (acelasi camp la acelasi N). ADR-ul din
    # server nu poate aduce ED-urile pe care nu le aude, deci abaterea acoperirii campului trece la fel.
    pereche = {(r["propagare"], r["gw"], r["N"]): r for r in out if r["adr"] == "faraadr"}
    for r in out:
        p = pereche.get((r["propagare"], r["gw"], r["N"]))
        if r["adr"] != "faraadr" and p and are_valoare(p["acop"]):
            r["acop"], r["acop_medie"] = p["acop"], p["acop_medie"]
            r["der_cor"] = r["der"] + p["acop_medie"] - p["acop"]
    return out


def livr(r):
    """Livrarea pentru comparatia cu articolul: corectata pe camp cand exista (bratele fara ADR), altfel
    cea masurata."""
    v = r.get("der_cor")
    return v if v is not None and not math.isnan(v) else r["der"]


def scrie_csv(rows, path, cazuri=None):
    keys = ["brat", "propagare", "gw", "adr", "N", "rep", "der", "der_ci", "acop", "acop_medie", "der_cor",
            "articol_der", "e_ed", "coll", "sub", "tx", "sf", "tp", "nb", "cmds", "down", "dropDC"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            caz = (cazuri or {}).get(r["brat"])
            out = dict(r, articol_der=articol(caz, ngw(r["gw"]), r["adr"], r["N"]) if caz else None)
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()})
    print("  -> %s" % path)


def _fmt(x, ci=None, d=1):
    """Valoarea, cu „± ci” cand intervalul exista (ci > 0: cel putin doua repetitii)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    s = "%.*f" % (d, x)
    return s + (" ± %.*f" % (d, ci) if ci else "")


# ---------------------------------------------------------------- calibrarea
def calibrare(rows):
    """Tabelul calibrarii si alegerea propagarii / asezarii; intoarce GEN_ARGS pentru validare."""
    pe = {(r["brat"], r["N"]): r for r in rows}
    ns = sorted({r["N"] for r in rows})
    brate = sorted({r["brat"] for r in rows})
    print("\nCalibrare (fara ADR), livrarea %: masurata (acoperirea campului) -> corectata pe camp; "
          "acoperirea medie a modelului")
    print("%-22s" % "brat" + "".join("%28s" % ("N=%d" % n) for n in ns) + "%10s" % "medie")
    for b in brate:
        cel = []
        for n in ns:
            r = pe.get((b, n))
            cel.append("%s (%s) -> %s" % (_fmt(r["der"], r["der_ci"]), _fmt(r["acop"]), _fmt(r["der_cor"]))
                       if r else "-")
        med = next((pe[(b, n)]["acop_medie"] for n in ns if (b, n) in pe), None)
        print("%-22s" % b + "".join("%28s" % c for c in cel) + "%10s" % _fmt(med))
    for caz, g in (("rural", 1), ("ideal", 1), ("rural", 2)):
        print("%-22s" % ("articol: %s %d GW" % (caz, g))
              + "".join("%28s" % _fmt(articol(caz, g, "faraadr", n), d=0) for n in ns))

    def abatere(brat, caz, g):
        d = [abs(livr(pe[(brat, n)]) - articol(caz, g, "faraadr", n)) for n in ns
             if (brat, n) in pe and articol(caz, g, "faraadr", n) is not None]
        return sum(d) / len(d) if d else None

    print("\nPotrivirea: abaterea medie |noi (corectat pe camp) - articol| pe N (pp)")
    alegeri = {}
    unu = [b for b in brate if parti(b)[1] == "gw1"]
    for caz in ("rural", "ideal"):
        ab = {parti(b)[0]: abatere(b, caz, 1) for b in unu}
        ab = {p: v for p, v in ab.items() if v is not None}
        if ab:
            alegeri[caz] = min(ab, key=ab.get)
            print("  %s 1 GW: " % caz + ", ".join("%s %.1f" % (p, v) for p, v in sorted(ab.items()))
                  + "  -> %s" % alegeri[caz])
    doi = [b for b in brate if parti(b)[1].startswith("gw2")]
    ab2 = {}
    for b in doi:
        p, g, _a = parti(b)
        v = abatere(b, "rural", 2)
        unul = "%s_gw1_faraadr" % p
        dif = [pe[(b, n)]["der"] - pe[(unul, n)]["der"] for n in ns if (b, n) in pe and (unul, n) in pe]
        if v is not None:
            ab2[g] = v
            print("  rural 2 GW, %s (%s): %.1f; 2 GW - 1 GW = %s pp (articolul: -1 ... 0)"
                  % (g, p, v, "/".join("%+.1f" % x for x in dif) or "-"))
    if ab2:
        alegeri["gw2"] = min(ab2, key=ab2.get)
        print("  -> %s" % alegeri["gw2"])
    gen = ",".join("--%s,%s" % (k, alegeri[k]) for k in ("rural", "ideal", "gw2") if k in alegeri)
    print("\nValidarea cu aceste alegeri (merge si din PowerShell):\n  bash "
          "~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=validare GEN_ARGS=%s" % gen)
    return gen


# ---------------------------------------------------------------- validarea
def cazuri_validare(rows, rural=None, ideal=None, gw2=None):
    """({brat: caz}, rural, ideal, gw2): rural = propagarea care apare si cu 2 GW (sau --rural), ideal =
    cealalta cu 1 GW (sau --ideal), gw2 = asezarea celor doua GW (sau --gw2); daca in folder sunt rezultate
    pentru mai multe alegeri (generatorul rulat cu alte optiuni), se ia prima si se spune."""
    props2 = sorted({r["propagare"] for r in rows if r["gw"].startswith("gw2")})
    props1 = sorted({r["propagare"] for r in rows if r["gw"].startswith("gw1")})   # gw1 sau gw1e (exemplele)
    gws2 = sorted({r["gw"] for r in rows if r["gw"].startswith("gw2")})
    rural = rural or (props2[0] if props2 else (props1[0] if props1 else None))
    ideal = ideal or next((p for p in props1 if p != rural), None)
    gw2 = gw2 or (gws2[0] if gws2 else None)
    if len(props2) > 1 or len(gws2) > 1 or len(props1) > 2:
        print("atentie: rezultate pentru mai multe alegeri (%s cu 1 GW; %s cu 2 GW, %s); folosesc rural = %s, "
              "ideal = %s, 2 GW = %s (--rural / --ideal / --gw2)" % ("/".join(props1), "/".join(props2),
                                                                     "/".join(gws2), rural, ideal, gw2))
    out = {}
    for r in rows:   # exemplele au si propagarea „ideal” cu 2 GW (articolul nu are curba ei)
        if (r["gw"].startswith("gw1") or r["gw"] == gw2) and r["propagare"] in (rural, ideal):
            out[r["brat"]] = "rural" if r["propagare"] == rural else "ideal"
    return out, rural, ideal, gw2


def validare(rows, cazuri, sca=None):
    """Tabelele pe caz; sca = {(brat, N): {repetitie: .sca}} adauga ED-urile scoase / aduse in acoperire."""
    pe = {(r["brat"], r["N"]): r for r in rows}
    ns = sorted({r["N"] for r in rows})
    for caz, g in (("ideal", 1), ("rural", 1), ("rural", 2), ("ideal", 2)):
        br = {}
        for b, c in cazuri.items():
            _p, gw, a = parti(b)
            if c == caz and ngw(gw) == g:
                br[a] = b
        if not br:
            continue
        brate = [a for a in ADR_BRATE if a in br]
        pornite = [a for a in ADR_PORNIT if a in br]
        print("\n=== %s, %d GW (%s) — livrarea %%: noi (-> corectat pe camp) | articol | diferenta (pp)"
              % (caz, g, ", ".join(br[a] for a in brate)))
        print("%6s" % "N" + "".join("%38s" % ADR_TEXT[a] for a in brate)
              + "".join("%26s" % ("castig %s (noi / art.)" % {"adrflora": "FL max", "adrfloraavg": "FL avg",
                                                                        "adrstd": "TTN"}[a])
                        for a in pornite if "faraadr" in br))
        abateri = defaultdict(list)
        for n in ns:
            line, castig = "%6d" % n, {}
            for a in brate:
                r = pe.get((br[a], n))
                art = articol(caz, g, a, n)
                if r is None:
                    line += "%38s" % "-"
                    continue
                castig[a] = (r["der"], art)      # castigul ADR: acelasi camp, deci livrarile masurate
                v = livr(r)
                cor = "" if v == r["der"] else " -> %s" % _fmt(v)
                line += "%38s" % ("%s%s | %s | %s" % (_fmt(r["der"], r["der_ci"]), cor, _fmt(art, d=0),
                                                      _fmt(v - art, d=1) if art is not None else "-"))
                if art is not None:
                    abateri[a].append(v - art)
            for a in pornite:
                if "faraadr" not in br:
                    continue
                if a in castig and "faraadr" in castig:
                    c_noi = castig[a][0] - castig["faraadr"][0]
                    c_art = (castig[a][1] - castig["faraadr"][1]) if castig[a][1] is not None else None
                    line += "%26s" % ("%+.1f / %s" % (c_noi, "%+d" % c_art if c_art is not None else "-"))
                    if c_art is not None:
                        abateri["castig_" + a].append(c_noi - c_art)
                else:
                    line += "%26s" % "-"
            print(line)
        for a in brate:
            d = abateri.get(a)
            if d:
                print("  %-22s fata de articol: abaterea medie %+.1f pp, medie absoluta %.1f pp, maxima %.1f pp (%d N)"
                      % (ADR_TEXT[a], sum(d) / len(d), sum(abs(x) for x in d) / len(d), max(abs(x) for x in d),
                         len(d)))
        for a in pornite:
            d = abateri.get("castig_" + a)
            if d:
                print("  castigul %-13s fata de articol: abaterea medie %+.1f pp, medie absoluta %.1f pp"
                      % (ADR_TEXT[a], sum(d) / len(d), sum(abs(x) for x in d) / len(d)))
        for a in pornite + (["faraadr"] if "faraadr" in br else []):
            print("  %-13s SF / TP (dBm) / NbTrans finale, comenzi ADR primite pe ED, downlink-uri trimise / "
                  "pierdute la GW (ciclu)%s:"
                  % (ADR_TEXT[a], "; ED scoase / aduse in acoperire de ADR, din cele acoperite la pornire, si "
                                  "cele acoperite fara nicio comanda" if a != "faraadr" and sca else ""))
            for n in ns:
                r = pe.get((br[a], n))
                if r:
                    print("    N=%-5d SF %.2f  TP %5.2f  NbTrans %.2f  comenzi %.2f  downlink %.0f / %.0f  "
                          "energie %.2f J/ED  coliziuni %.0f%s"
                          % (n, r["sf"], r["tp"], r["nb"], r["cmds"], r["down"], r["dropDC"], r["e_ed"], r["coll"],
                             _scoase_text(br, a, n, sca)))


def _scoase_text(br, a, n, sca):
    """„  scoase X / aduse Y din Z acoperite, W fara comanda” pentru bratul cu ADR a la N, fata de perechea fara
    ADR pe acelasi camp (aceeasi repetitie); cu mai multe repetitii, mediile pe ele. Gol pentru bratul fara ADR
    sau fara .sca."""
    if a == "faraadr" or not sca or (br[a], n) not in sca or (br.get("faraadr"), n) not in sca:
        return ""
    prop, gw, _a = parti(br[a])
    reps = sorted(set(sca[(br[a], n)]) & set(sca[(br["faraadr"], n)]))
    if not reps:
        return ""
    tot = defaultdict(int)
    for rep in reps:
        start, _inf = ed_uri(sca[(br["faraadr"], n)][rep])
        final, _inf = ed_uri(sca[(br[a], n)][rep])
        c = acoperire_ed(prop, gw, start, final)
        if c is None:
            return "  (alt camp decat perechea fara ADR, repetitia %d)" % rep
        for k in ("scoase", "aduse", "acoperite"):
            tot[k] += len(c[k])
        tot["fara"] += sum(1 for i in c["acoperite"] if final[i].get("cmds", 0) == 0)
    if len(reps) == 1:
        return "  scoase %d / aduse %d din %d acoperite, %d fara comanda" % (tot["scoase"], tot["aduse"],
                                                                            tot["acoperite"], tot["fara"])
    k = float(len(reps))
    return "  scoase %.1f / aduse %.1f din %.1f acoperite, %.1f fara comanda (medii pe %d repetitii)" % (
        tot["scoase"] / k, tot["aduse"] / k, tot["acoperite"] / k, tot["fara"] / k, len(reps))


# ---------------------------------------------------------------- proba: verificarile ADR-ului
@functools.lru_cache(maxsize=None)
def ed_uri(path):
    """({idx: {x, y, sf, tp, nb, cmds, trimise}} pe ED, {"der", "cunoscute", "unice", "trimise_ns", "down",
    "dropDC"}) dintr-un .sca. cunoscute = ED-urile cunoscute de server (cate o linie „Send ADR for node” pe
    ED, scrisa in finish()); unice / trimise_ns = contoarele serverului; down / dropDC adunate pe GW."""
    nume = {"positionX": "x", "positionY": "y", "finalSF": "sf", "finalTP": "tp", "finalNbTrans": "nb",
            "receivedADRCommands": "cmds", "sentPackets": "trimise"}
    eds = defaultdict(dict)
    inf = {"der": float("nan"), "cunoscute": 0, "unice": float("nan"), "trimise_ns": float("nan"), "down": 0.0,
           "dropDC": 0.0}
    with open(path, errors="replace") as f:
        for line in f:
            if not line.startswith("scalar "):
                continue
            m = re.match(r'scalar (\S+) ("[^"]*"|\S+) (\S+)', line)
            if not m:
                continue
            mod, name, val = m.group(1), m.group(2).strip('"'), float(m.group(3))
            mi = re.search(r"loRaNodes\[(\d+)\]\.app\[0\]$", mod)
            if mi and name in nume:
                eds[int(mi.group(1))][nume[name]] = val
            elif mod.endswith("networkServer.app[0]"):
                if name == "Send ADR for node":
                    inf["cunoscute"] += 1
                elif name in ("LoRa_NS_DER", "uniqueReceivedPackets", "sentPacketsFromNodes"):
                    inf[{"LoRa_NS_DER": "der", "uniqueReceivedPackets": "unice",
                         "sentPacketsFromNodes": "trimise_ns"}[name]] = val
            elif "loRaGW[" in mod and mod.endswith("LoRaGWNic.mac") and name in ("GW_forwardedDown", "GW_droppedDC"):
                inf["down" if name == "GW_forwardedDown" else "dropDC"] += val
    return dict(eds), inf


def acoperire_ed(prop, gw, start, final, tol=1e-6):
    """Acoperirea ED cu ED pe acelasi camp. start = ED-urile cu SF / TP de pornire (bratul fara ADR), final = cu
    SF / TP finale (bratul cu ADR), ambele {idx: {x, y, sf, tp, ...}} ca din ed_uri(). Intoarce {acoperite,
    scoase, aduse: [idx], acop0, acop1: acoperirea pe ED, %}, sau None daca ED-urile ori pozitiile (la tol m)
    nu se potrivesc, adica alt camp."""
    ids = sorted(set(start) & set(final))
    if not ids or len(ids) != len(start) or any(abs(final[i]["x"] - start[i]["x"]) > tol or
                                                abs(final[i]["y"] - start[i]["y"]) > tol for i in ids):
        return None
    r0 = {i: p_ajunge(prop, gw, start[i]["x"], start[i]["y"], start[i]["sf"], start[i]["tp"]) for i in ids}
    r1 = {i: p_ajunge(prop, gw, final[i]["x"], final[i]["y"], final[i]["sf"], final[i]["tp"]) for i in ids}
    return {"acoperite": [i for i in ids if r0[i] >= 0.5], "scoase": [i for i in ids if r0[i] >= 0.5 > r1[i]],
            "aduse": [i for i in ids if r1[i] >= 0.5 > r0[i]],
            "acop0": 100.0 * sum(r0.values()) / len(ids), "acop1": 100.0 * sum(r1.values()) / len(ids)}


def verificari(folder, ns=None):
    """Proba: fiecare brat cu ADR fata de perechea fara ADR (aceeasi propagare si GW, acelasi N, repetitia 0;
    ns = numai aceste N). Tipareste OK / ATENTIE pe verificare si intoarce numarul de atentionari."""
    fis = {}
    for sca in sorted(glob.glob(os.path.join(folder, "*.sca"))):
        m = FISIER.match(os.path.basename(sca))
        if m and m.group("rep") == "0" and (ns is None or int(m.group("n")) in ns):
            fis[(m.group("prop"), m.group("gw"), m.group("adr"), int(m.group("n")))] = sca
    atentie = 0

    def rezultat(ok, text):
        nonlocal atentie
        atentie += not ok
        print("  %-8s %s" % ("OK" if ok else "ATENTIE", text))

    print("\n=== Verificarile probei: bratul cu ADR fata de perechea fara ADR, pe acelasi camp")
    for (prop, gw, adr, n), sca in sorted(fis.items()):
        if adr not in ADR_PORNIT or (prop, gw, "faraadr", n) not in fis:
            continue
        a_ed, a_inf = ed_uri(sca)
        f_ed, f_inf = ed_uri(fis[(prop, gw, "faraadr", n)])
        ids = sorted(set(a_ed) & set(f_ed))
        print("\n%s_%s, %s, N = %d (%d ED)" % (prop, gw, ADR_TEXT[adr], n, len(ids)))
        rezultat(len(ids) == n and all(abs(a_ed[i]["x"] - f_ed[i]["x"]) < 1e-6 and
                                       abs(a_ed[i]["y"] - f_ed[i]["y"]) < 1e-6 for i in ids),
                 "acelasi camp (pozitiile ED identice in cele doua brate)")
        # suprascrierile au intrat (mai ales cand exemplul FLoRa e inclus dedesubt): liniile „par” ale .sca
        par = flora.params(sca)
        if adr in ("adrflora", "adrfloraavg"):
            app = par.get("LoRaNetworkTest.networkServer.app[0]", {})
            meth, comb = app.get("adrMethod", "?").strip('"\\'), app.get("adrFloraCombining", "?").strip('"\\')
            rezultat(meth == "flora" and comb == ("avg" if adr == "adrfloraavg" else "max"),
                     "ADR-ul bratului in .sca: adrMethod %s, adrFloraCombining %s" % (meth, comb))
        if prop in MODEL and MODEL[prop][0] == "LoRaLogNormalShadowing":
            pl = par.get("LoRaNetworkTest.LoRaMedium.pathLoss", {})
            rezultat(pl.get("PL_d0_db", "?").startswith("127.41") and pl.get("sigma") is not None
                     and float(pl["sigma"]) == MODEL[prop][1],
                     "propagarea in .sca: PL(d0) %s, sigma %s (exemplele FLoRa: 127,41 dB; sigma al bratului %s)"
                     % (pl.get("PL_d0_db", "?"), pl.get("sigma", "?"), MODEL[prop][1]))
        for eticheta, inf in (("fara ADR", f_inf), ("ADR", a_inf)):
            rezultat(inf["cunoscute"] <= n and inf["unice"] <= inf["trimise_ns"],
                     "%-8s serverul cunoaste %d ED (din %d), pachete unice %d <= trimise %d"
                     % (eticheta, inf["cunoscute"], n, inf["unice"], inf["trimise_ns"]))
        cu_cmd = sum(1 for i in ids if a_ed[i].get("cmds", 0) > 0)
        rezultat(cu_cmd > 0 and a_inf["down"] > 0,
                 "comenzi ADR: %d ED au primit cel putin una; GW au trimis %.0f downlink-uri, %.0f pierdute din "
                 "cauza ciclului GW" % (cu_cmd, a_inf["down"], a_inf["dropDC"]))
        sf_sch = sum(1 for i in ids if a_ed[i]["sf"] != f_ed[i]["sf"])
        tp_sch = sum(1 for i in ids if a_ed[i]["tp"] != f_ed[i]["tp"])
        nb2 = sum(1 for i in ids if a_ed[i].get("nb", 1) > 1)
        print("  %-8s SF schimbat la %d ED, TP la %d, NbTrans > 1 la %d" % ("info", sf_sch, tp_sch, nb2))
        c = acoperire_ed(prop, gw, f_ed, a_ed)
        if c is not None:   # alt camp: verificarea de mai sus a dat deja ATENTIE
            scoase = c["scoase"]
            rezultat(not scoase, "ED scoase din acoperire de comenzi: %d%s; aduse in acoperire: %d (acoperirea "
                     "pe ED %.1f %% -> %.1f %%)" % (len(scoase), (" (" + ", ".join(map(str, scoase[:10])) + ")")
                                                   if scoase else "", len(c["aduse"]), c["acop0"], c["acop1"]))
        castig = 100.0 * (a_inf["der"] - f_inf["der"])
        rezultat(castig >= -1.0, "livrarea: fara ADR %.1f %%, cu ADR %.1f %%, castigul ADR %+.1f pp"
                 % (100.0 * f_inf["der"], 100.0 * a_inf["der"], castig))
    print("\nVerdictul probei: %s" % ("toate verificarile trec" if not atentie else "%d atentionari" % atentie))
    return atentie


def figuri(rows, cazuri, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pe = {(r["brat"], r["N"]): r for r in rows}
    culori = {"faraadr": "#c0392b", "adrflora": "#1e8449", "adrfloraavg": "#7d3c98", "adrstd": "#2471a3"}
    art_culoare = {"faraadr": "#c0392b", "adr": "#1e8449"}   # curbele articolului: fara ADR / cu ADR

    def serie(brat, k):
        ns = sorted(n for (b, n) in pe if b == brat)
        return ns, [pe[(brat, n)][k] for n in ns], [pe[(brat, n)].get(k + "_ci", 0.0) for n in ns]

    def brat_pt(caz, g, a):
        return next((b for b, c in cazuri.items() if c == caz and ngw(parti(b)[1]) == g and parti(b)[2] == a), None)

    # livrarea: Fig. 10 (ideal, 1 GW), Fig. 11 (rural, 1 GW), Fig. 12 (rural, 2 GW)
    panouri = [("ideal", 1, "Fig. 10: ideal, 1 GW"), ("rural", 1, "Fig. 11: rural, 1 GW"),
               ("rural", 2, "Fig. 12: rural, 2 GW")]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), sharey=True)
    for ax, (caz, g, titlu) in zip(axes, panouri):
        for a in ADR_BRATE:
            b = brat_pt(caz, g, a)
            if b:
                ns, y, ci = serie(b, "der")
                ax.errorbar(ns, y, yerr=ci, marker="o", ms=4, capsize=3, color=culori[a],
                            label="noi, %s (%s)" % (ADR_TEXT[a], parti(b)[0]))
                ns_c, y_c, _ci = serie(b, "der_cor")
                pts = [(x, v) for x, v in zip(ns_c, y_c) if v is not None and not math.isnan(v)]
                if pts:
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], ls=":", marker="o", ms=3, mfc="none",
                            color=culori[a], label="noi, %s, corectat pe câmp" % ADR_TEXT[a])
        for k, text in (("faraadr", "fără ADR"), ("adr", "cu ADR")):
            ax.plot(N_ART, LIVRARE_ART[(caz, g, k)], ls="--", marker="x", color=art_culoare[k], alpha=0.6,
                    label="articol, %s" % text)
        ax.set_title(titlu, fontsize=10)
        ax.set_xlabel("Numărul de ED")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    axes[0].set_ylabel("Livrarea la server (%)")
    fig.suptitle("Yascaribay et al. 2022, scenariul agricol: FLoRa (noi) față de articol; ADR-ul articolului = "
                 "ADR FLoRa", fontsize=10)
    fig.tight_layout()
    _salveaza(fig, out, "livrare.png")

    # energia pe ED (Fig. 13) si coliziunile la GW (Fig. 14), cazul rural cu 1 si 2 GW
    for k, nume, eticheta, titlu in (("e_ed", "energie.png", "Energia pe ED într-o zi (J)", "Fig. 13"),
                                     ("coll", "coliziuni.png", "Coliziuni la toate GW într-o zi", "Fig. 14")):
        fig, ax = plt.subplots(figsize=(7, 4.4))
        for g, stil in ((1, "-"), (2, ":")):
            for a in ADR_BRATE:
                b = brat_pt("rural", g, a)
                if b:
                    ns, y, _ci = serie(b, k)
                    ax.plot(ns, y, ls=stil, marker="o", ms=4, color=culori[a],
                            label="noi, %d GW, %s" % (g, ADR_TEXT[a]))
            if k == "coll":
                for ka, text in (("faraadr", "fără ADR"), ("adr", "cu ADR")):
                    pts = COLIZIUNI_ART[(g, ka)]
                    ax.plot(sorted(pts), [pts[n] for n in sorted(pts)], ls="--" if len(pts) > 3 else "none",
                            marker="x" if g == 1 else "+", ms=8, color=art_culoare[ka], alpha=0.6,
                            label="articol, %d GW, %s" % (g, text))
        if k == "e_ed":
            ax.plot(N_ART, ENERGIE_ART, ls="--", marker="x", color="gray", label="articol (toate cele 4 curbe)")
        ax.set_xlabel("Numărul de ED")
        ax.set_ylabel(eticheta)
        ax.set_title("%s, rural: noi față de articol" % titlu, fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
        fig.tight_layout()
        _salveaza(fig, out, nume)


def _salveaza(fig, out, nume):
    import matplotlib.pyplot as plt
    p = os.path.join(out, nume)
    fig.savefig(p, dpi=150)
    plt.close(fig)
    print("  -> %s" % p)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis agricol",
                                 description="scenariul agricol (Yascaribay et al. 2022): FLoRa fata de articol")
    ap.add_argument("--etapa", default="calibrare",
                    choices=("calibrare", "proba", "diag", "validare", "pristin", "articol", "exemple"),
                    help="diag trece la analizorul downlink_diag; pristin = validarea pe FLoRa 1.3.2 neschimbat")
    ap.add_argument("--in", dest="folder", help="folderul cu .sca (implicit ~/dev/rezultate/flora/agricol/<etapa>)")
    ap.add_argument("--out", help="folderul figurilor si al CSV (implicit ~/dev/rezultate/analize/agricol/<etapa>)")
    ap.add_argument("--rural", help="propagarea cazului rural in validare (implicit: cea care apare si cu 2 GW)")
    ap.add_argument("--ideal", help="propagarea cazului ideal in validare (implicit: cealalta cu 1 GW)")
    ap.add_argument("--gw2", help="asezarea celor doua GW in validare, gw2a / gw2s (implicit: cea din folder)")
    a = ap.parse_args(argv)
    folder = a.folder or os.path.join(REZ, a.etapa)
    if a.etapa == "diag":   # contoarele bibliotecii omnet/flora_diag au analizorul lor
        from . import downlink_diag
        return downlink_diag.main([folder])
    out = a.out or os.path.join(ANALIZE, a.etapa)
    # articol si exemple: mediile simple pe cele 5 repetitii, fara corectia de camp, ca in articol
    runs, oprite, gresite, fara_jurnal = colecteaza(folder, corectie=a.etapa not in ("articol", "exemple"))
    if gresite:
        print("%d rulari cu alt model de propagare decat cere bratul, sarite (rulati din nou etapa, fara REIA):"
              % len(gresite))
        for g in gresite:
            print("  " + g)
    if not runs:
        print("nicio rulare valida <brat>-n<N>-rep<k>.sca in %s" % folder)
        return 1
    print("%s: %d rulari in %d (brat, N)%s%s" % (folder, sum(len(v) for v in runs.values()), len(runs),
                                                "; %d oprite, sarite: %s" % (len(oprite), ", ".join(oprite))
                                                if oprite else "",
                                                "; %d fara jurnal (luate)" % fara_jurnal if fara_jurnal else ""))
    rows = rezumat(runs)
    os.makedirs(out, exist_ok=True)
    if a.etapa == "calibrare":
        calibrare(rows)
        scrie_csv(rows, os.path.join(out, "agricol_calibrare.csv"))
        return 0
    if a.etapa == "exemple":   # sigma 3,57 a exemplelor = „pierderi moderate”, sigma 0 = „aproape fara pierderi”
        a.rural, a.ideal, a.gw2 = a.rural or "lns357", a.ideal or "lns0", a.gw2 or "gw2e"
    cazuri, rural, ideal, gw2 = cazuri_validare(rows, a.rural, a.ideal, a.gw2)
    print("cazuri: rural = %s (1 GW si %s), ideal = %s (1 GW)" % (rural, gw2, ideal))
    sca = defaultdict(dict)
    for k, rs in runs.items():
        for r in rs:
            sca[k][r["rep"]] = r["sca"]
    validare(rows, cazuri, sca)
    scrie_csv(rows, os.path.join(out, "agricol_%s.csv" % a.etapa), cazuri)
    if a.etapa == "proba":
        verificari(folder)
        return 0
    if a.etapa in ("articol", "exemple"):   # verificarile probei (NS=100)
        verificari(folder, ns={100})
    figuri(rows, cazuri, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
