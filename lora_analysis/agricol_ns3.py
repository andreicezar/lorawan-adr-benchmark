# -*- coding: utf-8 -*-
"""Scenariul agricol din Yascaribay et al. 2022 in ns-3, fata de FLoRa (acelasi camp) si de articol.

  python3 -m lora_analysis agricol_ns3 --camp [--etape proba,validare]
  python3 -m lora_analysis agricol_ns3 --etapa proba|validare|articol|exemple [--in <folder ns-3>] [--flora <folder FLoRa>]

articol: scenariul articolului (5 repetitii, grila din Fig. 9 la N = 100); exemple: exemplele FLoRa 1.0.0
(n100-gw1, n1000-gw1, n1000-gw2) cu umbrirea lor (lns357, fata de cazul rural al articolului) si fara (lns0,
fata de cel ideal). In ambele: mediile simple pe repetitii, fara corectia de camp (ca in articol); detaliile ADR
sunt medii, tabelul ED cu ED aduna repetitiile.

--camp: campul fiecarei rulari FLoRa fara ADR (rezultate/flora/agricol/<etapa>/<prop>_<gw>_faraadr-n<N>-rep<k>.sca:
pozitiile ED si SF / TP initiale, care fara ADR sunt cele finale) devine topologia ns-3
rezultate/ns3/agricol/campuri/<etapa>/<prop>_<gw>-n<N>-rep<k>.csv, cu coloanele
kind,for_ngw,index,x_m,y_m,z_m,sf,tp_dBm (ED in ordinea loRaNodes[i], GW la pozitiile din FLoRa, la sol).
Toate bratele FLoRa cu acelasi N si aceeasi repetitie au acelasi camp, deci si ns-3 il primeste pe acesta.

--etapa: pentru fiecare caz (rural / ideal, 1 / 2 GW), brat (fara ADR, ADR FLoRa max, ADR FLoRa avg) si N,
livrarea ns-3 (der_extr: pachete unice la server / pachete trimise, ca LoRa_NS_DER din FLoRa) fata de FLoRa
pe acelasi camp si fata de articol. Corectia de camp e a FLoRa (acelasi camp, deci aceeasi acoperire).
Plus, din <brat>-n<N>-rep<k>_nodes.csv: SF / TP finale, comenzile ADR primite si ED-urile scoase din
acoperire de comenzi (aceeasi propagare determinista ca in FLoRa); apoi, ED cu ED pe acelasi camp, ce ED-uri
scoate fiecare simulator si cate din cele scoase doar de ns-3 n-au primit nicio comanda in FLoRa (comenzile
pierdute in FLoRa le-au protejat: D2 / D9).
Rularile ns-3: ns3/ns-3-dev/scratch/adropt/run_agricol.sh.
"""
import argparse
import csv
import glob
import math
import os
import re
from collections import defaultdict

from . import agricol, stats

REZ_NS3 = "/home/andrei/dev/rezultate/ns3/agricol"
CAMPURI = os.path.join(REZ_NS3, "campuri")
FIS_NS3 = re.compile(r"^(?P<brat>(?P<prop>[a-z0-9]+)_(?P<gw>gw\d[a-z]?)_(?P<adr>faraadr|adrfloraavg|adrflora|adrstd))"
                     r"-n(?P<n>\d+)-rep(?P<rep>\d+)\.csv$")
BRATE = ("faraadr", "adrflora", "adrfloraavg")


# ---------------------------------------------------------------- campurile FLoRa -> topologii ns-3
def exporta_campuri(etape):
    scrise = 0
    for etapa in etape:
        folder = os.path.join(agricol.REZ, etapa)
        out = os.path.join(CAMPURI, etapa)
        for sca in sorted(glob.glob(os.path.join(folder, "*_faraadr-n*-rep*.sca"))):
            m = agricol.FISIER.match(os.path.basename(sca))
            if not m or m.group("adr") != "faraadr":
                continue
            prop, gw, n, rep = m.group("prop"), m.group("gw"), int(m.group("n")), int(m.group("rep"))
            eds, _inf = agricol.ed_uri(sca)
            if len(eds) != n or any(k not in eds[i] for i in eds for k in ("x", "y", "sf", "tp")):
                print("  sar %s: %d ED cu pozitie / SF / TP din %d" % (os.path.basename(sca), len(eds), n))
                continue
            os.makedirs(out, exist_ok=True)
            dest = os.path.join(out, "%s_%s-n%d-rep%d.csv" % (prop, gw, n, rep))
            with open(dest, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["kind", "for_ngw", "index", "x_m", "y_m", "z_m", "sf", "tp_dBm"])
                gws = agricol.GW_POZ[gw]
                for i, (x, y) in enumerate(gws):
                    w.writerow(["GW", len(gws), i, x, y, 0, "", ""])
                for i in range(n):
                    e = eds[i]
                    w.writerow(["ED", "", i, "%.6f" % e["x"], "%.6f" % e["y"], 0, int(e["sf"]), "%g" % e["tp"]])
            scrise += 1
    print("campuri scrise: %d, in %s" % (scrise, CAMPURI))
    return 0 if scrise else 1


# ---------------------------------------------------------------- rularile ns-3
def citeste_rulare(path):
    """{der, sent, recv, gw_*, energie} din CSV-ul unei rulari (un rand) si [noduri] din _nodes.csv."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    r = rows[-1]
    out = {"der": 100.0 * float(r["der_extr"]), "trimise": float(r["logical_sent"]),
           "primite": float(r["logical_recv"]), "e_ed": float(r["energy_all_eds_J"]) / max(float(r["nDevices"]), 1),
           "gw_ok": float(r["gw_received"]), "gw_interf": float(r["gw_interfered"]),
           "gw_sub": float(r["gw_under_sens"]), "gw_tx": float(r["gw_lost_tx"])}
    noduri = []
    pn = path[:-4] + "_nodes.csv"
    if os.path.exists(pn):
        with open(pn, newline="") as f:
            noduri = list(csv.DictReader(f))
    out["noduri"] = noduri
    return out


def camp_ns3(etapa, prop, gw, n, rep):
    """[(x, y, sf, tp)] pe ED din topologia folosita de ns-3."""
    p = os.path.join(CAMPURI, etapa, "%s_%s-n%d-rep%d.csv" % (prop, gw, n, rep))
    if not os.path.exists(p):
        return None
    with open(p, newline="") as f:
        return [(float(r["x_m"]), float(r["y_m"]), int(r["sf"]), float(r["tp_dBm"]))
                for r in csv.DictReader(f) if r["kind"] == "ED"]


def _medie(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def _rulari(ns3, prop, gw, a, n):
    """[(repetitie, rulare)] ns-3 ale bratului la N, in ordinea repetitiilor."""
    return [(k[4], r) for k, r in sorted(ns3.items()) if k[:4] == (prop, gw, a, n)]


def raport(etapa, folder, flora_folder):
    ns3 = {}
    for p in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        m = FIS_NS3.match(os.path.basename(p))
        if not m:
            continue
        r = citeste_rulare(p)
        if r is None:
            continue
        ns3[(m.group("prop"), m.group("gw"), m.group("adr"), int(m.group("n")), int(m.group("rep")))] = r
    if not ns3:
        print("nicio rulare ns-3 <brat>-n<N>-rep<k>.csv in %s" % folder)
        return 1
    corectie = etapa not in ("articol", "exemple")   # acolo: mediile simple pe repetitii, ca in articol
    runs, _oprite, _gresite, _fj = agricol.colecteaza(flora_folder, corectie=corectie)
    fl = {(r["propagare"], r["gw"], r["adr"], r["N"]): r for r in agricol.rezumat(runs)}
    fl_sca = {agricol.parti(brat) + (n, r["rep"]): r["sca"] for (brat, n), rs in runs.items() for r in rs}
    cazuri = sorted({(k[0], k[1]) for k in ns3})
    reps = sorted({k[4] for k in ns3})
    print("ns-3: %d rulari in %s; FLoRa: %s%s" % (len(ns3), folder, flora_folder,
                                                 "; repetitiile %s, medii" % ",".join(map(str, reps))
                                                 if len(reps) > 1 else ""))
    for prop, gw in cazuri:
        # exemplele FLoRa: fara umbrire (lns0) fata de cazul ideal, cu umbrirea lor (lns357) fata de cel rural
        caz = "ideal" if prop.startswith("oulu") or prop == "lns0" else "rural"
        g = agricol.ngw(gw)
        ns = sorted({k[3] for k in ns3 if k[0] == prop and k[1] == gw})
        if corectie:
            print("\n=== %s_%s (%s, %d GW) — livrarea %%: ns-3 (-> corectat pe camp) | FLoRa (corectat) | articol"
                  % (prop, gw, caz, g))
        else:
            print("\n=== %s_%s (%s, %d GW) — livrarea %%, medii pe repetitii, fara corectia de camp (ca in articol): "
                  "ns-3 | FLoRa | articol" % (prop, gw, caz, g))
        print("%6s" % "N" + "".join("%36s" % agricol.ADR_TEXT[a] for a in BRATE)
              + "".join("%22s" % ("castig %s ns-3 / FL" % {"adrflora": "max", "adrfloraavg": "avg"}[a])
                        for a in BRATE[1:]))
        dif = defaultdict(list)
        alt_numar = False
        for n in ns:
            line, castig = "%6d" % n, {}
            # corectia de camp e aceeasi pentru toate bratele (acelasi camp): din bratul FLoRa fara ADR
            rf0 = fl.get((prop, gw, "faraadr", n))
            shift = (rf0["acop_medie"] - rf0["acop"]) if rf0 and agricol.are_valoare(rf0.get("acop")) else 0.0
            for a in BRATE:
                rs = _rulari(ns3, prop, gw, a, n)
                rf = fl.get((prop, gw, a, n))
                art = agricol.articol(caz, g, a, n)
                if not rs:
                    line += "%36s" % "-"
                    continue
                der = _medie([r["der"] for _rep, r in rs])
                stea = "*" if rf and rf["rep"] != len(rs) else ""   # alt numar de repetitii in FLoRa
                alt_numar = alt_numar or bool(stea)
                cor = der + shift
                vf = agricol.livr(rf) if rf else None
                castig[a] = (der, rf["der"] if rf else None)
                vfs = "%.1f" % vf if vf is not None else "-"
                arts = "%d" % art if art is not None else "-"
                line += "%36s" % ("%.1f -> %.1f%s | %s | %s" % (der, cor, stea, vfs, arts) if corectie
                                  else "%.1f%s | %s | %s" % (der, stea, vfs, arts))
                if vf is not None:
                    dif[a].append(cor - vf)
            for a in BRATE[1:]:
                if a in castig and "faraadr" in castig:
                    cn = castig[a][0] - castig["faraadr"][0]
                    cf = (castig[a][1] - castig["faraadr"][1]) if castig[a][1] is not None and castig["faraadr"][1] is not None else None
                    line += "%22s" % ("%+.1f / %s" % (cn, "%+.1f" % cf if cf is not None else "-"))
                    if cf is not None:
                        dif["castig_" + a].append(cn - cf)
                else:
                    line += "%22s" % "-"
            print(line)
        for a in BRATE:
            d = dif.get(a)
            if d:
                print("  %-16s ns-3 - FLoRa: medie %+.1f pp, medie absoluta %.1f pp, maxima %.1f pp (%d N)"
                      % (agricol.ADR_TEXT[a], sum(d) / len(d), sum(abs(x) for x in d) / len(d),
                         max(abs(x) for x in d), len(d)))
        for a in BRATE[1:]:
            d = dif.get("castig_" + a)
            if d:
                print("  castig %-9s ns-3 - FLoRa: medie %+.1f pp, medie absoluta %.1f pp"
                      % (agricol.ADR_TEXT[a], sum(d) / len(d), sum(abs(x) for x in d) / len(d)))
        if alt_numar:
            print("  * FLoRa are alt numar de repetitii decat ns-3 la acest brat si N (mediile nu sunt pe aceleasi campuri)")
        # detaliile ADR in ns-3: comenzi, SF / TP finale, ED scoase din acoperire (medii pe repetitii)
        for a in BRATE[1:]:
            for n in ns:
                vals = []
                for rep, rn in _rulari(ns3, prop, gw, a, n):
                    camp = camp_ns3(etapa, prop, gw, n, rep)
                    if not rn["noduri"] or not camp or len(camp) != len(rn["noduri"]):
                        continue
                    nod = rn["noduri"]
                    r0 = [agricol.p_ajunge(prop, gw, x, y, sf, tp) for (x, y, sf, tp) in camp]
                    r1 = [agricol.p_ajunge(prop, gw, camp[i][0], camp[i][1], float(nod[i]["finalSF"]),
                                           float(nod[i]["finalTP_dBm"])) for i in range(len(camp))]
                    cmds = [float(x["receivedADRCommands"]) for x in nod]
                    vals.append({"cmds": sum(cmds) / len(cmds), "cu": sum(1 for c in cmds if c > 0),
                                 "sf": sum(float(x["finalSF"]) for x in nod) / len(nod),
                                 "tp": sum(float(x["finalTP_dBm"]) for x in nod) / len(nod),
                                 "scoase": sum(1 for i in range(len(camp)) if r0[i] >= 0.5 > r1[i]),
                                 "aduse": sum(1 for i in range(len(camp)) if r1[i] >= 0.5 > r0[i]),
                                 "a0": 100.0 * sum(r0) / len(r0), "a1": 100.0 * sum(r1) / len(r1),
                                 "gw_ok": rn["gw_ok"], "gw_interf": rn["gw_interf"], "gw_sub": rn["gw_sub"],
                                 "gw_tx": rn["gw_tx"]})
                if not vals:
                    continue
                m = {k: _medie([v[k] for v in vals]) for k in vals[0]}
                c = "%d" if len(vals) == 1 else "%.1f"   # numaratorile: intregi pe o rulare, medii pe mai multe
                print(("  ns-3 %-13s N=%-5d comenzi primite %.2f / ED (" + c + " ED cu cel putin una); SF %.2f, TP %.2f "
                       "dBm finale; ED scoase din acoperire " + c + ", aduse " + c + " (acoperirea %.1f %% -> %.1f %%); "
                       "GW: primite %.0f, interferenta %.0f, sub sensibilitate %.0f, pierdute cat emitea %.0f%s")
                      % (agricol.ADR_TEXT[a], n, m["cmds"], m["cu"], m["sf"], m["tp"], m["scoase"], m["aduse"],
                         m["a0"], m["a1"], m["gw_ok"], m["gw_interf"], m["gw_sub"], m["gw_tx"],
                         "" if len(vals) == 1 else " (medii pe %d repetitii)" % len(vals)))
        for a in BRATE[1:]:
            ed_cu_ed(etapa, prop, gw, a, ns, ns3, fl_sca)
    return 0


def ed_cu_ed(etapa, prop, gw, a, ns, ns3, fl_sca):
    """ED cu ED pe acelasi camp: ce ED-uri acoperite la pornire scoate din acoperire fiecare simulator si daca
    ED-urile scoase doar de ns-3 au primit vreo comanda in FLoRa. Daca nu, le-a protejat pierderea comenzilor din
    FLoRa (D2: ciclul GW, D9: receptorul ED preluat; documente/DIFERENTE_DE_MODEL_DOWNLINK.md)."""
    linii, doar_tot, fara_tot, mai_multe = [], 0, 0, False
    for n in ns:
        t, nrep = defaultdict(int), 0
        for rep, rn in _rulari(ns3, prop, gw, a, n):
            camp = camp_ns3(etapa, prop, gw, n, rep)
            p_fl = fl_sca.get((prop, gw, a, n, rep))
            if not rn["noduri"] or not camp or len(camp) != len(rn["noduri"]) or not p_fl:
                continue
            unde = "" if rep == 0 else " (repetitia %d)" % rep
            nod = rn["noduri"]
            if any(abs(float(nod[i]["x_m"]) - camp[i][0]) > 0.5 or abs(float(nod[i]["y_m"]) - camp[i][1]) > 0.5
                   for i in range(len(camp))):
                linii.append("    N=%-5d ED-urile ns-3 nu sunt in ordinea campului%s, sar" % (n, unde))
                continue
            start = {i: {"x": c[0], "y": c[1], "sf": c[2], "tp": c[3]} for i, c in enumerate(camp)}
            e3 = {i: {"x": camp[i][0], "y": camp[i][1], "sf": float(nod[i]["finalSF"]),
                      "tp": float(nod[i]["finalTP_dBm"]), "cmds": float(nod[i]["receivedADRCommands"])}
                  for i in range(len(camp))}
            ef, _inf = agricol.ed_uri(p_fl)
            c3 = agricol.acoperire_ed(prop, gw, start, e3)
            cf = agricol.acoperire_ed(prop, gw, start, ef, tol=1e-3)   # campul are pozitiile cu 6 zecimale
            if c3 is None or cf is None:
                linii.append("    N=%-5d campul FLoRa nu e cel al rularii ns-3%s, sar" % (n, unde))
                continue
            s3, sf = set(c3["scoase"]), set(cf["scoase"])
            doar3 = s3 - sf
            acop = c3["acoperite"]
            t["acop"] += len(acop)
            t["s3"] += len(s3)
            t["sf"] += len(sf)
            t["ambele"] += len(s3 & sf)
            t["doar3"] += len(doar3)
            t["fara"] += sum(1 for i in doar3 if ef[i].get("cmds", 0) == 0)
            t["doarf"] += len(sf - s3)
            t["fc3"] += sum(1 for i in acop if e3[i]["cmds"] == 0)
            t["fcf"] += sum(1 for i in acop if ef[i].get("cmds", 0) == 0)
            nrep += 1
        if not nrep:
            continue
        mai_multe = mai_multe or nrep > 1
        doar_tot += t["doar3"]
        fara_tot += t["fara"]
        linii.append("    N=%-5d acoperite %4d  scoase: ns-3 %4d, FLoRa %4d, de ambele %4d  doar de ns-3 %4d "
                     "(%4d fara nicio comanda in FLoRa)  doar de FLoRa %3d  acoperite fara comanda: ns-3 %4d, "
                     "FLoRa %4d%s" % (n, t["acop"], t["s3"], t["sf"], t["ambele"], t["doar3"], t["fara"], t["doarf"],
                                      t["fc3"], t["fcf"], "  (sume pe %d repetitii)" % nrep if nrep > 1 else ""))
    if not linii:
        return
    print("  %s, ED cu ED pe acelasi camp (ED-urile acoperite la pornire), ns-3 fata de FLoRa:" % agricol.ADR_TEXT[a])
    for linie in linii:
        print(linie)
    if doar_tot:
        print("    scoase doar de ns-3, pe toate N%s: %d ED; %d (%.0f %%) n-au primit nicio comanda in FLoRa"
              % (" si repetitiile" if mai_multe else "", doar_tot, fara_tot, 100.0 * fara_tot / doar_tot))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis agricol_ns3",
                                 description="scenariul agricol in ns-3: campurile FLoRa si comparatia ns-3 / FLoRa / articol")
    ap.add_argument("--camp", action="store_true", help="exporta campurile FLoRa fara ADR ca topologii ns-3")
    ap.add_argument("--etape", default="proba,validare", help="etapele FLoRa din care se exporta (cu --camp)")
    ap.add_argument("--etapa", choices=("proba", "validare", "articol", "exemple"),
                    help="analiza rularilor ns-3 ale etapei")
    ap.add_argument("--in", dest="folder", help="folderul rularilor ns-3 (implicit rezultate/ns3/agricol/<etapa>)")
    ap.add_argument("--flora", help="folderul FLoRa de comparat (implicit rezultate/flora/agricol/<etapa>)")
    a = ap.parse_args(argv)
    if a.camp:
        return exporta_campuri([e for e in a.etape.split(",") if e])
    if not a.etapa:
        ap.error("--camp sau --etapa")
    return raport(a.etapa, a.folder or os.path.join(REZ_NS3, a.etapa), a.flora or os.path.join(agricol.REZ, a.etapa))


if __name__ == "__main__":
    raise SystemExit(main())
