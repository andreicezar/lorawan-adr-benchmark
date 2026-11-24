# -*- coding: utf-8 -*-
"""python3 -m lora_analysis garlisi --etapa proba|lucrare|ue [--trafic poisson|flora]

Scenariul Garlisi et al., IEEE Trans. Wireless Commun. 20(3), 2021 (268 de contoare de apa, un GW; EXPLoRa-C):
rularile ns-3 (scratch/adropt/run_garlisi.sh) si FLoRa (omnet/flora/simulations/ruleaza_garlisi.sh) fata de
Fig. 9-b. Specificatia: ~/dev/documente/SCENARIU_GARLISI.md. Traficul (G9): poisson, ca lucrarea (rularile din
<etapa>/), sau flora, cu minimul pe SF al SimpleLoRaApp (<etapa>_traficflora/).

DER-ul unei rulari, cu acelasi numitor in ambele (G11): pachete unice primite / pachete generate de aplicatie.
  toata rularea  ns-3: logical_recv / suma coloanei generated din _der.csv (FloraTrafficApp, de la 2026-11-17;
                 fara ea, logical_sent = pachetele ajunse la radio); FLoRa: uniqueReceivedPackets / suma
                 sentPackets.
  a doua jumatate  pachetele generate de la D/2: ns-3 randul al doilea din _der.csv (primite dupa prima emisie,
                 generate dupa momentul generarii); FLoRa vectorii LoRa_AppPacketSent / LoRa_ServerPacketReceived,
                 inregistrati numai de la D/2 (receptia la server = prima receptie + 1,2 s). Efectul de margine
                 e de acelasi fel in ambele si sub 0,1 %.
Pe brat, rata si simulator: media si abaterea standard pe repetitii.
  lucrare  validarea: alocarea statica fata de curba „LoRaWAN” din Fig. 9-b (si EXPLoRa-C, numai ca referinta)
  ue       comparatia: fiecare brat fata de alocarea statica, pe a doua jumatate
  proba    verificari OK / ATENTIE pe rulare: rularea terminata, pachetele pe ED fata de traficul asteptat
           (nominal D / T si cu intervalul minim FLoRa pe SF), SF-urile alocarii statice neschimbate, comenzile
           GW-ului in bratul static, ciclul efectiv, comenzile ADR primite, pachetele pierdute inainte de radio
           (FLoRa: coada plina, stergerile D11), perechea ns-3 / FLoRa
Iesiri: ~/dev/rezultate/analize/garlisi/<etapa>[_traficflora]/raport.txt, garlisi_<etapa>.csv, der_<etapa>.png
"""
import argparse
import collections
import csv
import json
import math
import os
import re

from . import stats

DEV = "/home/andrei/dev"
REZ = {"ns-3": DEV + "/rezultate/ns3/garlisi", "FLoRa": DEV + "/rezultate/flora/garlisi"}
ANALIZE = DEV + "/rezultate/analize/garlisi"
TOPO = DEV + "/scripturi/ned_topology"

# Fig. 9-b, citita la 400 dpi (SCENARIU_GARLISI.md §1): DER fata de pachetele pe zi pe ED
FIG9B_RATE = [18, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000]
FIG9B = {"LoRaWAN": [0.81, 0.67, 0.58, 0.50, 0.44, 0.39, 0.34, 0.30, 0.26],
         "EXPLoRa-C": [0.82, 0.71, 0.62, 0.56, 0.50, 0.46, 0.41, 0.38, 0.34]}
# Intervalul minim intre doua pachete al SimpleLoRaApp (FLoRa) si al FloraTrafficApp (ns-3, --traffic=flora), s
MIN_FLORA = {7: 7.808, 8: 13.9776, 9: 24.6784, 10: 49.3568, 11: 85.6064, 12: 171.2128}
BRATE = ["static", "adrstd", "adropt_limita", "adropt_limita_marja", "adropt_limita_putere", "adropt_limita_per03",
         "adropt_limita_per03_prag"]
NUME = re.compile(r"^(?P<regim>lucrare|ue)_(?P<brat>[a-z0-9_]+)_r(?P<rata>\d+)$")


def toa_ns3(sf, pl=20, cr=1, bw=125e3):
    """Durata cadrului in ns-3 (formula Semtech): antet explicit, CRC, LDRO la SF11-SF12, preambul 8."""
    de = 1 if sf >= 11 else 0
    ts = 2 ** sf / bw
    n = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16) / (4.0 * (sf - 2 * de))) * (cr + 4), 0)
    return (8 + 4.25 + n) * ts


def toa_flora(sf, pl=20, cr=1, bw=125e3):
    """Durata cadrului in FLoRa (LoRaTransmitter.cc): impartire intreaga, fara LDRO, 8 simboluri in plus."""
    ts = 2 ** sf / bw
    n = 8 + int((8 * pl - 4 * sf + 28 + 16) // (4 * sf)) * (cr + 4)
    n = max(n, 8)
    return (8 + 4.25) * ts + (8 + n) * ts


def rulari(etapa, trafic):
    out = []
    with open(TOPO + "/garlisi_rulari.tsv") as f:
        cap = f.readline().rstrip("\n").split("\t")
        for line in f:
            r = dict(zip(cap, line.rstrip("\n").split("\t")))
            if r["etapa"] == etapa and r["trafic"] == trafic:
                out.append(dict(nume=r["nume"], regim=r["regim"], brat=r["brat"], rata=int(r["rata"]),
                                T=float(r["T_s"]), D=float(r["durata_s"]), reps=int(r["repetitii"]),
                                trafic=r["trafic"], dosar=r["dosar"]))
    return out


def sf_p1():
    with open(TOPO + "/garlisi_topologie.json") as f:
        return {e["idx"]: e["sf"] for e in json.load(f)["ed"]}


# ----------------------------------------------------------------------------------------------- citirea
def _csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def rulare_ns3(pref):
    if not os.path.exists(pref + ".csv"):
        return None
    r = _csv(pref + ".csv")[-1]
    out = dict(trimise=float(r["logical_sent"]), primite=float(r["logical_recv"]), gw_tx=float(r["gw_lost_tx"]),
               gw_interf=float(r["gw_interfered"]), gw_sub=float(r["gw_under_sens"]))
    der = _csv(pref + "_der.csv") if os.path.exists(pref + "_der.csv") else []
    if len(der) >= 2:
        out["trimise2"], out["primite2"] = float(der[1]["logical_sent"]), float(der[1]["logical_recv"])
        if "generated" in der[1]:      # numitorul FLoRa: pachetele generate (2026-11-17)
            out["gen"] = sum(float(d["generated"]) for d in der)
            out["gen2"] = float(der[1]["generated"])
    ed = {}
    if os.path.exists(pref + "_nodes.csv"):
        for k, n in enumerate(_csv(pref + "_nodes.csv")):
            ed[k] = dict(sf=int(n["finalSF"]), tp=float(n["finalTP_dBm"]), nb=int(n["finalNbTrans"]),
                         cmds=int(n["receivedADRCommands"]), cadre=int(n["sentPackets"]))
    out["ed"] = ed
    sch = collections.Counter()
    if os.path.exists(pref + "_edcfg.csv"):
        for e in _csv(pref + "_edcfg.csv"):
            sch[(e["what"], e["source"])] += 1
    out["schimbari"] = sch
    return out


def _scalari(sca):
    sc = {}
    with open(sca, errors="replace") as f:
        for line in f:
            if line.startswith("scalar "):
                m = re.match(r'scalar (\S+) ("[^"]*"|\S+) (\S+)', line)
                if m:
                    try:
                        sc[(m.group(1), m.group(2).strip('"'))] = float(m.group(3))
                    except ValueError:
                        pass
    return sc


def _numara_vec(vec):
    """{nume vector: numarul de valori} din .vec (vectorii inregistrati numai de la D/2)"""
    ids, n = {}, collections.Counter()
    if not os.path.exists(vec):
        return None
    with open(vec, errors="replace") as f:
        for line in f:
            if line.startswith("vector "):
                q = line.split()
                if len(q) >= 4:
                    ids[q[1]] = q[3]
            elif line[:1].isdigit():
                q = line.split(None, 1)
                if q[0] in ids:
                    n[ids[q[0]]] += 1
    for nume in set(ids.values()):
        n.setdefault(nume, 0)
    return n


def oprita_flora(sca):
    """O rulare oprita (Ctrl-C, kill) isi scrie totusi rezultatele si „Calling finish()”: o recunoastem dupa
    jurnalul ei, logs/<nume>-rep<k>.log, ca rulatorul (REIA)."""
    lf = os.path.join(os.path.dirname(sca), "logs", os.path.basename(sca)[:-4] + ".log")
    if not os.path.exists(lf):
        return True
    with open(lf, errors="replace") as f:
        text = f.read()
    return "Calling finish()" not in text or "SIGINT or SIGTERM received" in text


def rulare_flora(sca):
    if not os.path.exists(sca):
        return None
    if oprita_flora(sca):
        return dict(neterminata=True)
    sc = _scalari(sca)
    ns = "LoRaNetworkTest.networkServer.app[0]"
    if (ns, "uniqueReceivedPackets") not in sc:
        return dict(neterminata=True)
    ed = {}
    k = 0
    while ("LoRaNetworkTest.loRaNodes[%d].app[0]" % k, "sentPackets") in sc:
        app = "LoRaNetworkTest.loRaNodes[%d].app[0]" % k
        mac = "LoRaNetworkTest.loRaNodes[%d].LoRaNic.mac" % k
        coada = "LoRaNetworkTest.loRaNodes[%d].LoRaNic.queue" % k
        ed[k] = dict(gen=sc[(app, "sentPackets")], prim=sc.get((ns, "numReceivedFromNode %d" % k), 0.0),
                     sf=int(sc.get((app, "finalSF"), 0)), tp=sc.get((app, "finalTP"), math.nan),
                     nb=int(sc.get((app, "finalNbTrans"), 1)), cmds=sc.get((app, "receivedADRCommands"), 0.0),
                     cadre=sc.get((mac, "numSent"), 0.0), dc=sc.get((mac, "numDroppedDC"), 0.0),
                     plin=sc.get((coada, "droppedPacketsQueueOverflow:count"), 0.0))
        k += 1
    gen = sum(e["gen"] for e in ed.values())
    out = dict(trimise=gen, gen=gen, primite=sc[(ns, "uniqueReceivedPackets")], ed=ed,
               gw_jos=sc.get(("LoRaNetworkTest.loRaGW[0].LoRaGWNic.mac", "GW_forwardedDown"), math.nan))
    v = _numara_vec(sca[:-4] + ".vec")
    if v is not None:
        out["trimise2"], out["primite2"] = v.get("LoRa_AppPacketSent:vector"), v.get("LoRa_ServerPacketReceived:vector")
        out["gen2"] = out["trimise2"]
    return out


def colecteaza(etapa, trafic):
    """{(sim, nume): {rep: rulare}} si specificatia rularilor {nume: rulare}"""
    spec = {r["nume"]: r for r in rulari(etapa, trafic)}
    rez = collections.defaultdict(dict)
    for nume, r in spec.items():
        for rep in range(r["reps"]):
            a = rulare_ns3("%s/%s/%s-rep%d" % (REZ["ns-3"], r["dosar"], nume, rep))
            if a is not None:
                rez[("ns-3", nume)][rep] = a
            b = rulare_flora("%s/%s/%s-rep%d.sca" % (REZ["FLoRa"], r["dosar"], nume, rep))
            if b is not None:
                rez[("FLoRa", nume)][rep] = b
    return rez, spec


# ----------------------------------------------------------------------------------------------- metrici
def der(r):
    """primite / generate (G11); ns-3 fara coloana generated: primite / ajunse la radio"""
    n = r.get("gen") or r.get("trimise")
    return r["primite"] / n if n else math.nan


def der2(r):
    n = r.get("gen2") if r.get("gen2") is not None else r.get("trimise2")
    if not n or r.get("primite2") is None:
        return math.nan
    return r["primite2"] / n


def medii(rez, spec):
    """[{sim, nume, regim, brat, rata, n, der, der_sd, der2, der2_sd}]"""
    out = []
    for (sim, nume), reps in sorted(rez.items()):
        ok = [r for r in reps.values() if not r.get("neterminata")]
        s = spec[nume]
        d1 = [der(r) for r in ok]
        d2 = [der2(r) for r in ok if not math.isnan(der2(r))]
        out.append(dict(sim=sim, nume=nume, regim=s["regim"], brat=s["brat"], rata=s["rata"], n=len(ok),
                        der=stats.mean(d1) if d1 else math.nan, der_sd=stats.sd(d1) if len(d1) > 1 else math.nan,
                        der2=stats.mean(d2) if d2 else math.nan, der2_sd=stats.sd(d2) if len(d2) > 1 else math.nan))
    return out


def _f(x, d=3):
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else ("%.*f" % (d, x))


# ----------------------------------------------------------------------------------------------- verificari
def verificari(rez, spec):
    """[(nivel, text)]"""
    out = []
    p1 = sf_p1()
    n_sf = collections.Counter(p1.values())
    pereche = collections.defaultdict(dict)
    for (sim, nume), reps in sorted(rez.items()):
        s = spec[nume]
        for rep, r in sorted(reps.items()):
            et = "%s %s rep %d" % (sim, nume, rep)
            if r.get("neterminata"):
                out.append(("ATENTIE", "%s: rulare neterminata" % et))
                continue
            pereche[(nume, rep)][sim] = der(r)
            ed = r.get("ed", {})
            if len(ed) != 268:
                out.append(("ATENTIE", "%s: %d ED in rezultate, nu 268" % (et, len(ed))))
            # pachetele generate fata de traficul asteptat (static: SF-urile P1 raman): poisson D/T pe ED, flora
            # D/(T + minimul SF-ului) pe ED
            nominal = 268 * s["D"] / s["T"]
            cu_min = sum(n * s["D"] / (s["T"] + MIN_FLORA[sf]) for sf, n in n_sf.items())
            asteptat = nominal if s["trafic"] == "poisson" else cu_min
            gen = r.get("gen") or r["trimise"]
            if s["brat"] == "static":
                z = (gen - asteptat) / math.sqrt(max(asteptat, 1.0))
                niv = "OK" if abs(z) < 5 else "ATENTIE"
                out.append((niv, "%s: %d pachete generate; nominal (D/T) %.0f = %.0f %%; asteptat cu traficul %s "
                                 "%.0f (abatere %.1f sigma)" % (et, gen, nominal, 100.0 * gen / nominal,
                                                                 s["trafic"], asteptat, z)))
            # pierdute inainte de radio: cu traficul FLoRa, ~0 (minimul pe SF e mai lung decat pauza de 1 % si
            # decat ferestrele RX); cu Poisson, asteptate (ED ocupat dupa uplink, pauza de 1 %): numai informatie
            if sim == "ns-3" and r.get("gen"):
                pierd = (r["gen"] - r["trimise"]) / r["gen"]
                niv = "ATENTIE" if (s["trafic"] == "flora" and pierd > 0.001) else "OK"
                out.append((niv, "%s: pierdute inainte de radio %.2f %% (generate %d, ajunse la radio %d)" % (
                    et, 100.0 * pierd, r["gen"], r["trimise"])))
            elif sim == "ns-3":
                out.append(("ATENTIE", "%s: _der.csv fara coloana generated (binar vechi?)" % et))
                schimbate = sum(1 for k, e in ed.items() if e["sf"] != p1.get(k))
                if schimbate:
                    out.append(("ATENTIE", "%s: %d ED si-au schimbat SF-ul in bratul static (revenirea ADR din ED)"
                                % (et, schimbate)))
                if sim == "ns-3" and r.get("gw_tx", 0) > 0:
                    out.append(("ATENTIE", "%s: GW-ul a emis (%d uplink-uri pierdute cat emitea): raspunsuri la "
                                           "ADRACKReq in bratul static" % (et, r["gw_tx"])))
                if sim == "ns-3":
                    alt = {k: v for k, v in r["schimbari"].items() if k[0] != "cmd"}
                    if alt:
                        out.append(("ATENTIE", "%s: schimbari de configuratie in bratul static: %s" % (et, dict(alt))))
            # ciclul efectiv pe ED: cadre x durata / D, cu SF-ul final (exact in bratul static)
            toa = toa_ns3 if sim == "ns-3" else toa_flora
            cicluri = [e["cadre"] * toa(e["sf"]) / s["D"] for e in ed.values() if e.get("sf")]
            if cicluri:
                mx = max(cicluri)
                # exact numai in bratul static; in cele dinamice e cu SF-ul final, deci numai o informatie
                niv = "OK" if (s["regim"] == "lucrare" or s["brat"] != "static" or mx <= 0.0101) else "ATENTIE"
                out.append((niv, "%s: ciclul efectiv pe ED mediu %.3f %%, maxim %.3f %% (regimul %s%s)" % (
                    et, 100.0 * sum(cicluri) / len(cicluri), 100.0 * mx, s["regim"],
                    "" if s["brat"] == "static" else "; cu SF-ul final, aproximativ")))
            if s["brat"] != "static":
                cmds = sum(e["cmds"] for e in ed.values())
                out.append(("OK" if cmds > 0 else "ATENTIE", "%s: %d comenzi ADR primite de ED-uri (%d ED cu cel "
                            "putin una)" % (et, cmds, sum(1 for e in ed.values() if e["cmds"] > 0))))
            if sim == "FLoRa":
                g = max(sum(e["gen"] for e in ed.values()), 1.0)
                plin, dc = sum(e["plin"] for e in ed.values()), sum(e["dc"] for e in ed.values())
                # stergerile MAC (D11) nu mai trebuie sa apara cu corectiile (trafic Poisson)
                rau = (s["trafic"] == "flora" and (plin + dc) / g > 0.001) or (s["trafic"] == "poisson" and dc > 0)
                out.append(("ATENTIE" if rau else "OK", "%s: pierdute inainte de radio %.2f %% (coada plina %d, "
                            "sterse de MAC / D11 %d)" % (et, 100.0 * (plin + dc) / g, plin, dc)))
            if s["rata"] == 18 and s["brat"] == "static":
                out.append(("OK", "%s: DER la 18 pachete pe zi %.3f (lucrarea: 0,81; sensibilitatile noastre "
                                  "ajung mai departe, G2)" % (et, der(r))))
            if math.isnan(der2(r)):
                out.append(("ATENTIE", "%s: lipseste DER-ul pe a doua jumatate" % et))
    for (nume, rep), d in sorted(pereche.items()):
        if len(d) == 2:
            out.append(("OK", "pereche %s rep %d: DER ns-3 %.3f, FLoRa %.3f, diferenta %+.1f pp" % (
                nume, rep, d["ns-3"], d["FLoRa"], 100.0 * (d["FLoRa"] - d["ns-3"]))))
    return out


# ----------------------------------------------------------------------------------------------- raportul
def raport(rez, spec, etapa, out):
    m = medii(rez, spec)
    L = ["Scenariul Garlisi 2021, etapa %s (%s)" % (etapa, ", ".join("%s %d rulari" % (s, sum(
        len(v) for (ss, _n), v in rez.items() if ss == s)) for s in ("ns-3", "FLoRa")))]
    dupa = {(x["sim"], x["regim"], x["brat"], x["rata"]): x for x in m}
    for regim in ("lucrare", "ue"):
        brate = [b for b in BRATE if any(k[1] == regim and k[2] == b for k in dupa)]
        if not brate:
            continue
        L.append("")
        L.append("Regimul %s: DER pe toata rularea / pe a doua jumatate (media pe repetitii; abaterea standard)" % (
            "„ca in lucrare” (fara ciclu, un canal)" if regim == "lucrare" else "UE (1 %, trei canale)"))
        cap = "%-26s %6s" % ("brat", "rata") + "".join("  %-21s" % s for s in ("ns-3", "FLoRa")) + "  Fig.9-b LoRaWAN"
        L.append(cap)
        for b in brate:
            for rata in FIG9B_RATE:
                if not any((s, regim, b, rata) in dupa for s in ("ns-3", "FLoRa")):
                    continue
                cel = []
                for s in ("ns-3", "FLoRa"):
                    x = dupa.get((s, regim, b, rata))
                    cel.append("%s / %s (%s)" % (_f(x["der"]), _f(x["der2"]), _f(x["der2_sd"], 3)) if x else "—")
                ref = FIG9B["LoRaWAN"][FIG9B_RATE.index(rata)]
                L.append("%-26s %6d" % (b, rata) + "".join("  %-21s" % c for c in cel) + "  %.2f" % ref)
        if regim == "ue" and len(brate) > 1:
            L.append("")
            L.append("Regimul UE, fata de alocarea statica (a doua jumatate, puncte procentuale):")
            L.append("%-26s" % "brat" + "".join("%8d" % r for r in FIG9B_RATE))
            for s in ("ns-3", "FLoRa"):
                for b in brate[1:]:
                    row = []
                    for rata in FIG9B_RATE:
                        x, y = dupa.get((s, regim, b, rata)), dupa.get((s, regim, "static", rata))
                        row.append("%8s" % (("%+.1f" % (100.0 * (x["der2"] - y["der2"])))
                                            if x and y and not math.isnan(x["der2"]) and not math.isnan(y["der2"])
                                            else "—"))
                    L.append("%-26s" % ("%s %s" % (s, b))[:26] + "".join(row))
    L.append("")
    L.append("Verificari:")
    for niv, t in verificari(rez, spec):
        L.append("  %-7s %s" % (niv, t))
    os.makedirs(out, exist_ok=True)
    text = "\n".join(L) + "\n"
    with open(os.path.join(out, "raport.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(out, "garlisi_%s.csv" % etapa), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sim", "nume", "regim", "brat", "rata", "n", "der", "der_sd", "der2",
                                          "der2_sd"])
        w.writeheader()
        w.writerows(m)
    print(text)
    return m


def figura(m, out, etapa):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, axe = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, sim in zip(axe, ("ns-3", "FLoRa")):
        for k, v in FIG9B.items():
            ax.plot(FIG9B_RATE, v, "k--" if k == "LoRaWAN" else "k:", label="Fig. 9-b " + k)
        for (regim, brat) in sorted({(x["regim"], x["brat"]) for x in m if x["sim"] == sim}):
            pts = sorted((x["rata"], x["der2"]) for x in m
                         if x["sim"] == sim and x["regim"] == regim and x["brat"] == brat and not math.isnan(x["der2"]))
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", ms=3, label="%s %s" % (regim, brat))
        ax.set_title(sim)
        ax.set_xlabel("pachete pe zi pe ED")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7, loc="upper right")
    axe[0].set_ylabel("DER, a doua jumatate")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "der_%s.png" % etapa), dpi=130)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lora_analysis garlisi")
    ap.add_argument("--etapa", choices=["proba", "lucrare", "ue"], default="proba")
    ap.add_argument("--trafic", choices=["poisson", "flora"], default="poisson")
    a = ap.parse_args(argv)
    rez, spec = colecteaza(a.etapa, a.trafic)
    dosar = a.etapa + ("_traficflora" if a.trafic == "flora" else "")
    out = os.path.join(ANALIZE, dosar)
    if not rez:
        print("garlisi %s, trafic %s: nicio rulare in %s/%s sau %s/%s" % (
            a.etapa, a.trafic, REZ["ns-3"], dosar, REZ["FLoRa"], dosar))
        return 1
    m = raport(rez, spec, a.etapa, out)
    figura(m, out, a.etapa)
    print("iesiri: %s" % out)
    return 0
