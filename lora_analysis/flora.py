# -*- coding: utf-8 -*-
"""Singurul cititor al rezultatelor FLoRa (OMNeT++): fisierele .sca ale rularilor si exporturile JSON
ale baleiajelor (opp_scavetool, tools/exporta_json_flora.sh).

Fisierele .sca (simulations/redus/<set>/, arhivele full_rerun_archive_clean/, flora_2609/, flora_2809/):
  scalars(p)        {modul: {nume: valoare}} din liniile „scalar”; valoarea e float cand se poate
  params(p)         {modul: {parametru: text}} din liniile „par” (parametrii rularii)
  values(p)         {(modul, nume): text} cu scalarii si campurile statisticilor, plus liniile config:
                    pentru comparatiile bit cu bit (omnet/flora_fec128/fec128.py)
  scalar_lines(p)   liniile „scalar” sortate (garda: doua rulari identice)
  extract(p)        rularea pe dispozitive: livrarea bruta si dupa decodare, SF / NbTrans / comenzi ADR /
                    pozitia fiecarui dispozitiv, statisticile portii 0 (celula)
  run(p)            cifrele rularii (pasi, eta, istoricul, articol_2): livrarea %, energia pe dispozitiv,
                    cadrele fizice, NbTrans / SF / comenzi / putere medii, partea la 14 dBm, portile
  arms(folder)      {brat: [run()]} pentru toate .sca dintr-un folder
  energy(p), energy_arms(radacini)   energia dispozitivelor (totalEnergyConsumed), arhiva din august
  tx_counts(p)      transmisiile fizice, pachetele aplicatiei si NbTrans mediu (repetitii)
Baleiajele: snr_runs / snr_points (SNR, un dispozitiv), ned_runs (multi-dispozitiv la o distanta),
dlstarv (blocarea downlink-ului). Exporturile JSON: table(dir), tabelul rularilor cu coloanele
tabelului ns-3 (lora_analysis.ns3.table), si fer_bursts(dir), din vectorii aplicatiei.

Conventiile, aceleasi in toate analizele:
  livrare  LoRa_NS_DER_after_FEC_gf256 (dupa decodare) cand codarea e pornita, altfel LoRa_NS_DER,
           ambele scrise de NetworkServerApp::finish()
  cadre    transmisiile fizice = suma numSent din LoRaNic.mac pe dispozitive (fiecare repetitie NbTrans)
  energie  J pe dispozitiv, totalEnergyConsumed (LoRaEnergyConsumer, curentul de emisie dupa putere)
  brat     numele din ns-3 (label_of), din numele fisierului fara -rep<k>.sca
"""
import glob
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

SIM = "/home/andrei/dev/omnet/flora/simulations"   # ini-urile, topologiile si rulatoarele FLoRa
REZ = "/home/andrei/dev/rezultate/flora"           # rezultatele FLoRa: .sca, seturile reduse, exporturile JSON
RESULTS = REZ + "/results"
REP = re.compile(r"(.+)-rep(\d+)\.sca$")
PACKETS_PER_ED = 200  # numberOfPacketsToSend in adropt_dense1k*.ini / adropt_holdout_*.ini

# (tipar pe numele fisierului fara -rep<k>.sca) -> eticheta (numele bratului din ns-3)
LABELS = [
    (r'^dense1k-"adropt"$', "adropt"),
    (r'^dense1k-"adrttn"$', "adrttn"),
    (r"^dense1k_eta2$", "adropt_eta2"),
    (r"^dense1k_pow$", "adropt_pow"),
    (r"^dense1k_eta2pow$", "adropt_eta2pow"),
    (r"^dense1k_powguard-r([0-9.]+)$", "adropt_powguard_r{0}"),
    (r"^dense1k_nbfloor-t([0-9.]+)$", "adropt_nbfloor_t{0}"),
    (r"^dense1k_nbeta$", "adropt_nbeta"),
    (r"^dense1k_nbeta_pow$", "adropt_nbeta_pow"),     # 2026-09-25: putere fara garda
    (r"^dense1k_nofec_stock$", "adropt_nofec"),       # 2026-09-25: eta 0, fara prag
    (r"^dense1k_nofec_eta([0-9.]+)$", "adropt_eta{0}_nofec"),  # eta fara prag (2: 09-25; 8/16/32: 10-01)
    (r"^dense1k_eta([0-9.]+)_t([0-9.]+)$", "adropt_eta{0}_t{1}"),            # 10-01: eta + prag, cu FEC
    (r"^dense1k_eta([0-9.]+)_t([0-9.]+)_powguard$", "adropt_eta{0}_t{1}_powguard"),  # 10-05: + putere cu garda
    (r"^dense1k_eta([0-9.]+)_t([0-9.]+)_pow$", "adropt_eta{0}_t{1}_pow"),            # 10-05: + putere fara garda
    (r"^dense1k_nofec_eta([0-9.]+)_t([0-9.]+)$", "adropt_eta{0}_t{1}_nofec"),  # 10-01: eta + prag, fara FEC
    (r"^dense1k_eta([0-9.]+)$", "adropt_eta{0}"),      # 2026-09-26: eta cu codare
    (r"^dense1k_nofec_(eta2|nbeta)_pm([0-9.]+)$", "adropt_{0}_nofec_pm{1}"),  # PERmax
    (r"^dense1k_nofec_eta([0-9.]+)_pm([0-9.]+)$", "adropt_eta{0}_nofec_pm{1}"),  # 10-05: PERmax, eta 8
    (r"^dense1k_nofec_eta([0-9.]+)_t([0-9.]+)_pm([0-9.]+)$", "adropt_eta{0}_t{1}_nofec_pm{2}"),  # + prag
    (r"^dense1k_all$", "adropt_all"),
    (r'^dense1k_nofec-"adropt"$', "adropt_nbeta_nofec"),  # eta 2 + t 0,05, fara codare
    (r'^dense1k_nofec-"adrttn"$', "adrttn_nofec"),
    (r"^holdout_([\w.]+)-fec(true|false)$", "{0}_fec{1}"),  # [\w.]: si eta8_t0.05 (P3)
    (r"^dense1k_rw_([\w.]+)-gw(\d+)$", "rw_{0}_gw{1}"),  # [\w.]: si eta8_t0.05 (10-05)
]


def label_of(stem):
    """Numele bratului (ca in ns-3) pentru numele fisierului fara -rep<k>.sca; None daca nu e un brat."""
    for pat, lbl in LABELS:
        m = re.match(pat, stem)
        if m:
            return lbl.format(*m.groups())
    return None


# ------------------------------------------------------------------ fisierele .sca
def scalars(path):
    """{modul: {nume: valoare}} din liniile „scalar” ale unui .sca; valoarea e float cand se poate."""
    data = defaultdict(dict)
    with open(path, errors="replace") as f:
        for line in f:
            line = line.strip()
            if line.startswith("scalar "):
                parts = line.split(None, 3)
                if len(parts) >= 4:
                    mod, name = parts[1], parts[2]
                    try:
                        data[mod][name] = float(parts[3])
                    except ValueError:
                        data[mod][name] = parts[3]
    return data


def params(path):
    """{modul: {parametru: valoare ca text}} din liniile „par” ale unui .sca (valorile intr-un singur
    cuvant: numere, true / false)."""
    data = defaultdict(dict)
    with open(path, errors="replace") as f:
        for line in f:
            q = line.split()
            if len(q) >= 4 and q[0] == "par":
                data[q[1]][q[2]] = q[3]
    return data


def ns(data):
    """Scalarii serverului de retea (networkServer.app[0]) din scalars(); {} daca lipsesc."""
    return next((s for mod, s in data.items() if "networkServer" in mod and "app" in mod), {})


def node(data, idx=0):
    """Scalarii aplicatiei dispozitivului idx (loRaNodes[idx].app[0]) din scalars(); {} daca lipsesc."""
    suffix = "loRaNodes[%d].app[0]" % idx
    return next((s for mod, s in data.items() if mod.endswith(suffix)), {})


def values(path):
    """{(modul, nume): valoare ca text} pentru scalari si campurile statisticilor (nume:camp,
    nume:bin<k>), plus {cheie: valoare} din liniile config (fara output-*)."""
    sc, cfg, stat = {}, {}, None
    with open(path, errors="replace") as f:
        for line in f:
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


def scalar_lines(path):
    """Liniile „scalar” ale unui .sca, sortate (doua rulari identice au aceleasi linii)."""
    with open(path, errors="replace") as f:
        return sorted(line for line in f if line.startswith("scalar "))


def extract(path):
    """Rularea pe dispozitive: {"der_raw", "der_fec", "der_err", "der_extr", "nodes", "gw", "mac_sent",
    "unique_received", "fec_recovered"}. Fara codare (scalarul de dupa decodare lipsa sau 0) livrarea
    e cea bruta. nodes: pozitia, distanta pana la poarta si setarile finale ale fiecarui dispozitiv;
    gw: comenzile trimise si pierdute (ciclul de functionare), coliziunile si receptiile portii 0."""
    data = scalars(path)
    nsc = ns(data)
    nodes = []
    for mod, sc in data.items():
        if "loRaNodes[" in mod and "app[0]" in mod:
            m = re.search(r"loRaNodes\[(\d+)\]", mod)
            idx = int(m.group(1)) if m else -1
            x = sc.get("positionX", 0.0)
            y = sc.get("positionY", 0.0)
            nodes.append({
                "idx": idx,
                "x": x, "y": y, "dist": math.hypot(x, y),
                "finalSF": int(sc.get("finalSF", 0)),
                "finalTP": sc.get("finalTP", 0.0),
                "finalNbTrans": int(sc.get("finalNbTrans", 0)),
                "finalCR": int(sc.get("finalCR", 0)),
                "receivedADRCommands": int(sc.get("receivedADRCommands", 0)),
                "sentPackets": int(sc.get("sentPackets", 0)),
            })
    gw = {}
    for mod, sc in data.items():
        if "loRaGW[0]" in mod:
            for key, name in (("droppedDC", "GW_droppedDC"), ("forwardedDown", "GW_forwardedDown"),
                              ("collisions", "numCollisions"), ("belowSensitivity", "rcvBelowSensitivity"),
                              ("rxStarted", "LoRaGWRadioReceptionStarted:count"),
                              ("rxCorrect", "LoRaGWRadioReceptionFinishedCorrect:count")):
                if name in sc:
                    gw[key] = int(sc[name])
    der_raw = nsc.get("LoRa_NS_DER", 0.0)
    der_fec = nsc.get("LoRa_NS_DER_after_FEC_gf256", 0.0)
    if der_fec <= 0.0:
        der_fec = der_raw
    return {
        "der_raw": der_raw,
        "der_fec": der_fec,
        "der_err": 1.0 - der_fec,
        "der_extr": der_fec,
        "nodes": nodes,
        "gw": gw,
        "mac_sent": nsc.get("sentPacketsFromNodes", 0),
        "unique_received": nsc.get("uniqueReceivedPackets", 0),
        "fec_recovered": nsc.get("FEC_gf256_total_recovered", 0),
    }


def run(path):
    """Cifrele unei rulari, None daca numele fisierului nu e al unui brat (label_of): label, rep, src (fata
    de REZ), der (%), e_ed (J pe dispozitiv), tx (cadre fizice), nGW, nb / sf / cmds / tp (medii pe
    dispozitiv), at14 (% la 14 dBm), nDev; cu cadre, si coll / sens / rxok (% din cadre la porti),
    down (comenzi trimise), dropDC (comenzi pierdute din cauza ciclului portii)."""
    m = REP.match(os.path.basename(path))
    lbl = label_of(m.group(1)) if m else None
    if lbl is None:
        return None
    data = scalars(path)
    nsc = ns(data)
    der = nsc.get("LoRa_NS_DER_after_FEC_gf256", 0.0)
    if not der or der <= 0.0:
        der = nsc.get("LoRa_NS_DER", 0.0)
    e = n = 0.0
    tx = 0.0
    nb = sf = cmds = at14 = tp = 0.0
    nn = 0
    gw = {"coll": 0.0, "sens": 0.0, "down": 0.0, "dropDC": 0.0, "rxStarted": 0.0, "rxOk": 0.0}
    ngw = 0
    for mod, s in data.items():
        if "loRaNodes[" in mod:
            if mod.endswith("energyConsumer") and "totalEnergyConsumed" in s:
                e += float(s["totalEnergyConsumed"])
                n += 1
            if mod.endswith("LoRaNic.mac") and "numSent" in s:
                tx += float(s["numSent"])
            if mod.endswith("app[0]") and "finalSF" in s:
                nn += 1
                nb += float(s.get("finalNbTrans", 0))
                sf += float(s["finalSF"])
                cmds += float(s.get("receivedADRCommands", 0))
                tp += float(s.get("finalTP", 0))
                at14 += float(s.get("finalTP", 0)) >= 14
        elif "loRaGW[" in mod:
            if mod.endswith("radio.receiver"):
                ngw += 1
                gw["coll"] += float(s.get("numCollisions", 0))
                gw["sens"] += float(s.get("rcvBelowSensitivity", 0))
            if mod.endswith("LoRaGWNic.mac"):
                gw["down"] += float(s.get("GW_forwardedDown", 0))
                gw["dropDC"] += float(s.get("GW_droppedDC", 0))
            if mod.endswith("LoRaGWNic.radio"):
                gw["rxStarted"] += float(s.get("LoRaGWRadioReceptionStarted:count", 0))
                gw["rxOk"] += float(s.get("LoRaGWRadioReceptionFinishedCorrect:count", 0))
    out = {"label": lbl, "rep": int(m.group(2)), "src": os.path.relpath(os.path.realpath(path), REZ),
           "der": 100.0 * der, "e_ed": e / n if n else None, "tx": tx, "nGW": ngw,
           "nb": nb / nn if nn else None, "sf": sf / nn if nn else None,
           "cmds": cmds / nn if nn else None, "at14": 100.0 * at14 / nn if nn else None,
           "tp": tp / nn if nn else None, "nDev": nn}
    if tx:
        out.update({"coll": 100.0 * gw["coll"] / tx, "sens": 100.0 * gw["sens"] / tx,
                    "rxok": 100.0 * gw["rxOk"] / tx, "down": gw["down"], "dropDC": gw["dropDC"]})
    return out


def arms(folder, patterns=("*.sca",)):
    """{brat: [run()]} pentru fisierele .sca din folder care se potrivesc tiparelor glob, in ordinea
    numelor (fisierele care nu sunt ale unui brat se sar)."""
    out = {}
    for pat in patterns:
        for p in sorted(glob.glob(os.path.join(folder, pat))):
            r = run(p)
            if r:
                out.setdefault(r["label"], []).append(r)
    return out


def energy(path):
    """(energia totala a dispozitivelor in J, numarul lor, cate termina la 14 dBm)."""
    e, n, at14 = 0.0, 0, 0
    for mod, sc in scalars(path).items():
        if "loRaNodes[" in mod and mod.endswith("energyConsumer") and "totalEnergyConsumed" in sc:
            e += float(sc["totalEnergyConsumed"])
            n += 1
        if "loRaNodes[" in mod and mod.endswith("app[0]") and "finalTP" in sc:
            at14 += float(sc["finalTP"]) >= 14
    return e, n, at14


def energy_arms(roots):
    """{brat: [{"rep", "raw", "der", "e_ed", "e_pkt", "at14"}]} din <radacina>/*/*.sca (un subfolder pe
    brat, ca arhiva din august); radacinile relative sunt fata de REZ. raw = (livrarea, energia), pentru
    identitatea bit cu bit; e_pkt in mJ pe pachet livrat. Se opreste daca un brat nu are exact 3
    repetitii, ca sa nu amestece generatii de date."""
    out = defaultdict(list)
    files = [s for root in roots for s in sorted(glob.glob(os.path.join(REZ, root, "*", "*.sca")))]
    for sca in files:
        m = REP.match(os.path.basename(sca))
        if not m:
            continue
        lbl = label_of(m.group(1))
        if lbl is None:
            continue
        info = extract(sca)
        e, n, at14 = energy(sca)
        der = info["der_extr"]
        out[lbl].append({
            "rep": int(m.group(2)),
            "raw": (info["der_extr"], e),
            "der": 100.0 * der,
            "e_ed": e / n if n else float("nan"),
            "e_pkt": 1000.0 * e / (der * PACKETS_PER_ED * n) if der and n else float("nan"),
            "at14": 100.0 * at14 / n if n else float("nan"),
        })
    bad = {k: len(v) for k, v in out.items() if len(v) != 3}
    if bad:
        raise SystemExit("brate fara exact 3 repetitii (generatii amestecate?): %s" % bad)
    return out


def tx_counts(path):
    """(transmisiile fizice Σ LoRaTransmissionCreated:count, pachetele aplicatiei Σ sentPackets,
    NbTrans final mediu, pachetele ajunse la MAC) pe dispozitivele rularii. Pachetele ajunse la MAC =
    Σ queue outgoingPackets:count − Σ numDroppedDC (ies din coada NIC-ului si nu sunt aruncate de ciclul de
    functionare); nan daca rularea n-are statisticile cozii. Diferenta fata de sentPackets e ce arunca coada de un
    pachet cand ED-ul e ocupat (de ex. Garlisi ue la 8000 pe zi: 72-84 % la SF12)."""
    tx = pk = iesite = dc = 0.0
    are_coada = False
    nb = Counter()
    with open(path, errors="replace") as f:
        for line in f:
            if not line.startswith("scalar ") or "loRaNodes[" not in line:
                continue
            p = line.split()
            name, v = p[2], p[-1]
            if name == "LoRaTransmissionCreated:count":
                tx += float(v)
            elif name == "sentPackets":
                pk += float(v)
            elif name == "finalNbTrans":
                nb[int(float(v))] += 1
            elif name == "outgoingPackets:count" and p[1].endswith(".LoRaNic.queue"):
                iesite += float(v)
                are_coada = True
            elif name == "numDroppedDC":
                dc += float(v)
    n = sum(nb.values())
    return (tx, pk, (sum(k * c for k, c in nb.items()) / n if n else float("nan")),
            (iesite - dc) if are_coada else float("nan"))


# ------------------------------------------------------------------ baleiaje
def snr_runs(folder, method, gw=None, fec=True):
    """[(SNR, fisier)] ale baleiajului SNR cu un dispozitiv (a1-snr<s>-ngw<g>-"<metoda>"-fec<b>-rep<k>.sca),
    pentru metoda (adropt / adrttn), cu sau fara codare si, optional, un numar de porti; dupa nume."""
    pat = re.compile(r'a1-snr(-?[0-9.]+)-ngw(\d+)-"%s"-fec%s-rep\d+\.sca$' % (method, "true" if fec else "false"))
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.sca"))):
        m = pat.search(os.path.basename(p))
        if m and (gw is None or int(m.group(2)) == gw):
            out.append((float(m.group(1)), p))
    return out


def snr_points(runs, fec=True):
    """{SNR (dB): [livrarea fiecarei rulari, 0..1]} din snr_runs(): dupa decodare cu codare, bruta
    fara; rularile fara scalar (oprite) lipsesc."""
    name = "LoRa_NS_DER_after_FEC_gf256" if fec else "LoRa_NS_DER"
    a = defaultdict(list)
    for snr, p in runs:
        v = ns(scalars(p)).get(name)
        if v is not None:
            a[snr].append(v)
    return a


def ned_runs(folder, distance, gw=1):
    """[(numarul de dispozitive, metoda, fisier)] ale baleiajului multi-dispozitiv la distanta data
    (...-d<m>-ned<n>-ngw<g>-"<metoda>"-rep<k>.sca), dupa nume."""
    pat = re.compile(r'-d%d-ned(\d+)-ngw%d-"(\w+)"-rep\d+\.sca$' % (distance, gw))
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.sca"))):
        m = pat.search(os.path.basename(p))
        if m:
            out.append((int(m.group(1)), m.group(2), p))
    return out


def dlstarv(folder):
    """{(dispozitive, SF initial): (SF final dominant, livrarea dupa decodare 0..1, comenzi pierdute la
    poarta)} din dlstarv-ned<n>-sf<sf>-rep<k>.sca (downlink_starvation/reproduce*.sh)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(folder, "dlstarv-*.sca"))):
        m = re.search(r"dlstarv-ned(\d+)-sf(\d+)-", os.path.basename(p))
        sfs, der, drop = Counter(), None, None
        with open(p, errors="replace") as f:
            for line in f:
                q = line.split()
                if len(q) < 4 or q[0] != "scalar":
                    continue
                if q[2] == "finalSF":
                    sfs[int(float(q[3]))] += 1
                elif q[2] == "LoRa_NS_DER_after_FEC_gf256":
                    der = float(q[3])
                elif q[2] == "GW_droppedDC":
                    drop = int(float(q[3]))
        out[(int(m.group(1)), int(m.group(2)))] = (sfs.most_common(1)[0][0] if sfs else None, der, drop)
    return out


# ------------------------------------------------------------------ exporturile JSON (pandas)
def _int(val):
    try:
        return None if val is None else int(val)
    except (TypeError, ValueError):
        return None


def _float(val):
    try:
        return None if val is None else float(val)
    except (TypeError, ValueError):
        return None


def _find(scalars_list, name):
    for s in scalars_list:
        if s.get("name") == name:
            try:
                return float(s["value"])
            except (TypeError, ValueError, KeyError):
                pass
    return None


def _scalar_row(path):
    """Randul unei rulari din <rulare>_scalars.json: variabilele de iteratie (ngw, simHours, perMax,
    snrDb, dist, fec, adrMethod), parametrii codarii, scalarii serverului si, pe dispozitive, pachetele
    trimise si setarile finale; None daca fisierul nu se poate citi sau nu are pachete."""
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[flora.table] Error reading {path.name}: {e}")
        return None
    if not isinstance(data, dict):
        return None
    for run_data in data.values():          # o rulare pe fisier
        if not isinstance(run_data, dict):
            continue
        itervars = run_data.get("itervars", {})
        scl = run_data.get("scalars", [])
        if not scl:
            continue
        fec = itervars.get("fec", "false").lower() in ("true", "1")
        fec_window = fec_redundancy = None
        cfg = run_data.get("config", {})
        if isinstance(cfg, dict):
            for ck, cv in cfg.items():
                if ck.endswith(".fecWindowSize"):
                    fec_window = _int(str(cv).strip().rstrip("Bb"))
                elif ck.endswith(".fecRedundancy") and "Ratio" not in ck:
                    fec_redundancy = _int(str(cv).strip())
        nss = [s for s in scl if "networkServer" in s.get("module", "") and "app[0]" in s.get("module", "")]
        unique_received = _find(nss, "uniqueReceivedPackets")
        total_received = _find(nss, "totalReceivedPackets")
        ns_der = _find(nss, "LoRa_NS_DER")
        fec_recovered = _find(nss, "FEC_gf256_total_recovered")
        # pachetele trimise: suma sentPackets pe dispozitive; SF / NbTrans finale (ultimul dispozitiv)
        mac_sent = n_devices = 0
        final_sf = final_nbtrans = None
        for s in scl:
            mod, name = s.get("module", ""), s.get("name", "")
            if "loRaNodes[" in mod and "app[0]" in mod:
                if name == "sentPackets":
                    mac_sent += int(s.get("value", 0))
                    n_devices += 1
                elif name == "finalSF":
                    final_sf = int(s.get("value", 0))
                elif name == "finalNbTrans":
                    final_nbtrans = int(s.get("value", 0))
        # receptionate la server (fara dubluri intre porti, inainte de decodare)
        if unique_received is not None:
            mac_received = int(unique_received)
        elif ns_der is not None and mac_sent > 0:
            mac_received = int(round(ns_der * mac_sent))
        else:
            mac_received = int(total_received) if total_received is not None else 0
        if mac_sent == 0:
            return None
        return {
            "nDevices": n_devices if n_devices > 0 else None,
            "nGateways": _int(itervars.get("ngw")),
            "simHours": _float(itervars.get("simHours")),
            "perMax": _float(itervars.get("perMax")),
            "snrDb": _float(itervars.get("snrDb")),
            "distance_m": _float(itervars.get("dist")),   # baleiajele cu propagare reala
            "fec": fec,
            "adrMethod": str(itervars.get("adrMethod", "ADRopt")).strip(),
            "mac_sent": mac_sent,
            "mac_received": mac_received,
            "fec_recovered": int(fec_recovered) if fec_recovered is not None else 0,
            "fecWindow": fec_window,
            "fecRedundancy": fec_redundancy,
            "der_after_fec_gf256": _find(nss, "LoRa_NS_DER_after_FEC_gf256"),
            "fec_gf256_source_sent": _find(nss, "FEC_gf256_source_sent"),
            "ns_der": ns_der,
            "finalSF": final_sf,
            "finalNbTrans": final_nbtrans,
            "source_file": path.name,
        }
    return None


def table(json_dir):
    """Toate rularile unui export JSON (*_scalars.json, si in subfoldere daca nu sunt direct in folder)
    intr-un DataFrame, un rand pe rulare, in ordinea numelor, cu coloanele tabelului ns-3: nDevices,
    nGateways, simHours, perMax, snrDb, distance_m, fec (boolean), mac_sent, mac_received, plr,
    source_sent, der_extr, der_err, fec_recovered, adr_type (adropt / adrttn)."""
    import pandas as pd

    json_dir = Path(json_dir)
    files = sorted(json_dir.glob("*_scalars.json")) or sorted(json_dir.rglob("*_scalars.json"))
    if not files:
        print("[flora.table] No *_scalars.json files found.")
        return pd.DataFrame()
    rows = [r for r in map(_scalar_row, files) if r is not None]
    if not rows:
        print("[flora.table] No valid data extracted from scalar files.")
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["plr"] = 1.0 - (df["mac_received"] / df["mac_sent"]).clip(0, 1)
    df["plr"] = df["plr"].fillna(1.0)

    # pachetele-sursa (fara redundanta): scalarul exact FEC_gf256_source_sent; numai rularile vechi,
    # fara el, primesc estimarea (R - 1) / R (un cadru CODED la R - 1 cadre SOURCE)
    def source_sent(r):
        ss = r.get("fec_gf256_source_sent")
        if r["fec"] and ss is not None and ss > 0:
            return int(ss)
        fr = r.get("fecRedundancy")
        if r["fec"] and fr and fr > 0:
            return int(round(r["mac_sent"] * max(fr - 1, 0) / fr))
        return r["mac_sent"]

    df["source_sent"] = df.apply(source_sent, axis=1)

    # livrarea vine din simulator (LoRa_NS_DER_after_FEC_gf256, aceeasi definitie ca der_extr din ns-3:
    # pachete-sursa refacute de decodor / trimise); se recalculeaza numai daca scalarul lipseste
    def der_extr(r):
        if r["mac_sent"] <= 0:
            return 0.0
        if not r["fec"]:
            return r["mac_received"] / r["mac_sent"]
        v = r.get("der_after_fec_gf256")
        if v is not None and not pd.isna(v):
            return min(1.0, float(v))
        denom = r.get("source_sent") or r["mac_sent"]
        if denom <= 0:
            denom = r["mac_sent"]
        return min(1.0, r.get("fec_recovered", 0) / denom)

    df["der_extr"] = df.apply(der_extr, axis=1).clip(0, 1)
    df["der_err"] = 1.0 - df["der_extr"]
    for col in ("nDevices", "nGateways", "mac_sent", "mac_received", "fec_recovered",
                "source_sent", "fec_gf256_source_sent", "fecWindow", "fecRedundancy"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    for col in ("simHours", "perMax", "plr", "der_extr", "der_err", "der_after_fec_gf256"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "fec" in df.columns:
        df["fec"] = df["fec"].astype(bool)
    adr_map = {"adropt": "adropt", "adrttn": "adrttn", "adr_ttn": "adrttn", "max": "adrttn"}
    if "adrMethod" in df.columns:
        mapped = (df["adrMethod"].astype(str).str.replace('"', '', regex=False).str.strip().str.lower()
                  .map(adr_map))
        unmapped = df.loc[mapped.isna() & df["adrMethod"].notna(), "adrMethod"].unique()
        if len(unmapped):
            print(f"[flora.table] WARNING: unmapped adr_type values defaulting to 'adropt': {unmapped.tolist()}")
        df["adr_type"] = mapped.fillna("adropt")
    else:
        df["adr_type"] = "adropt"
    return df


def app_series(json_dir):
    """(serii pe dispozitiv, rafale) din <rulare>_app_vectors.json: pe dispozitiv cadrele trimise si
    primite (numerele de secventa la server), FER-ul si setarile finale; o rafala = cadre pierdute
    consecutiv. Numerele de secventa ale serverului se pun pe dispozitivul citit inainte, deci seriile
    sunt corecte numai cu un dispozitiv pe rulare (baleiajul SNR)."""
    import pandas as pd

    json_dir = Path(json_dir)
    app_files = sorted(json_dir.glob("*_app_vectors.json")) or sorted(json_dir.rglob("*_app_vectors.json"))
    node_rows, burst_rows = [], []
    node_re = re.compile(r"loRaNodes\[(\d+)\]\.app\[0\]")
    empty = lambda: {"sf": [], "tp": [], "nbtrans": [], "rx_seq": []}  # noqa: E731
    for app_file in app_files:
        try:
            with app_file.open("r", encoding="utf-8") as f:
                payload = json.load(f)
        except Exception as e:
            print(f"[flora.app_series] Failed reading {app_file.name}: {e}")
            continue
        if not isinstance(payload, dict):
            continue
        for run_data in payload.values():
            if not isinstance(run_data, dict):
                continue
            itervars = run_data.get("itervars", {})
            vectors = run_data.get("vectors", [])
            if not isinstance(vectors, list) or not vectors:
                continue
            try:
                ngw = int(itervars.get("ngw", 0))
            except Exception:
                ngw = 0
            fec_val = str(itervars.get("fec", "false")).lower() in ("true", "1")
            node_data, current = {}, None
            for vec in vectors:
                module, name = str(vec.get("module", "")), str(vec.get("name", ""))
                vals = vec.get("value", [])
                if not isinstance(vals, list):
                    vals = []
                m = node_re.search(module)
                if m:
                    current = int(m.group(1))
                    nd = node_data.setdefault(current, empty())
                    if name == "SF Vector":
                        nd["sf"] = vals
                    elif name == "TP Vector":
                        nd["tp"] = vals
                    elif name == "NbTrans Vector":
                        nd["nbtrans"] = vals
                    continue
                if current is None or "networkServer.app[0]" not in module:
                    continue
                if name == "Received Sequence number":
                    node_data.setdefault(current, empty())["rx_seq"] = vals
            for node_id, nd in node_data.items():
                sf_vals = [int(v) for v in nd["sf"] if isinstance(v, (int, float))]
                tp_vals = [float(v) for v in nd["tp"] if isinstance(v, (int, float))]
                nb_vals = [int(v) for v in nd["nbtrans"] if isinstance(v, (int, float))]
                rx_seq = [int(v) for v in nd["rx_seq"] if isinstance(v, (int, float))]
                sent = max(len(sf_vals), len(tp_vals), len(nb_vals), len(rx_seq))
                if sent <= 0:
                    continue
                rx_valid = [s for s in rx_seq if 0 <= s < sent]
                final_sf = sf_vals[-1] if sf_vals else math.nan
                final_tp = tp_vals[-1] if tp_vals else math.nan
                node_rows.append({"source_file": app_file.name, "node_id": node_id, "nGateways": ngw,
                                  "fec": fec_val, "sent": sent, "received": len(rx_valid),
                                  "fer": 1.0 - len(rx_valid) / sent, "final_sf": final_sf,
                                  "final_tp": final_tp})
                rx_set, run_len = set(rx_valid), 0
                for seq in range(sent):
                    if seq not in rx_set:
                        run_len += 1
                    elif run_len > 0:
                        burst_rows.append({"node_id": node_id, "burst_len": run_len})
                        run_len = 0
                if run_len > 0:
                    burst_rows.append({"node_id": node_id, "burst_len": run_len})
    return pd.DataFrame(node_rows), pd.DataFrame(burst_rows)


def fer_bursts(json_dir):
    """(FER pe (SF final, putere finala), media pe dispozitive in %, coloanele sf / tp / fer;
    lungimile rafalelor) din vectorii aplicatiei; (None, []) daca exportul nu are vectorii."""
    import pandas as pd

    try:
        series, bursts = app_series(json_dir)
    except Exception as e:
        print(f"[flora.fer_bursts] App vector extraction failed: {e}")
        return None, []
    fer = None
    if not series.empty:
        print(f"App vectors: {len(series)} node-series extracted")
        g = series.groupby(["final_sf", "final_tp"]).agg(fer_mean=("fer", "mean")).reset_index()
        fer = pd.DataFrame({"sf": g["final_sf"], "tp": g["final_tp"], "fer": g["fer_mean"] * 100})
    return fer, (bursts["burst_len"].tolist() if not bursts.empty else [])
