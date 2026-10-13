# -*- coding: utf-8 -*-
"""Recalculeaza fiecare scenariu din datele brute, ambele simulatoare -> history_data.json.

Cadre = transmisii FIZICE: ns-3 suma sentPackets din _nodes.csv (NU mac_sent), FLoRa suma
LoRaNic.mac numSent. Energie ns-3 recalculata cu tabelul de curenti FLoRa (date_bilant._ns3_run).
"""
import csv, glob, json, os, re, statistics as st, sys
from multiprocessing import Pool

sys.path.insert(0, "/home/andrei/dev/articol_2")
from date_bilant import _ns3_run  # noqa: E402

FL = "/home/andrei/dev/omnet/flora/simulations"
sys.path.insert(0, FL)
from flora_analysis.analyze_dense1k import parse_sca  # noqa: E402
from flora_analysis.energy_from_sca import label_of  # noqa: E402

NS = "/home/andrei/dev/ns3/ns-3-dev/results/"
CAMP = {
    "BAZA_0718": "run_dense1k_20260718_223159",
    "T049_0914": "run_dense1k_20260914_212339",
    "LUNG260k_0914": "run_dense1k_20260914_232754",
    "T049NOFEC_0915": "run_dense1k_20260915_184602",
    "ETAFEC_0915": "run_dense1k_20260915_203257",
    "ENERGIE_0924": "run_dense1k_energie_20260924_205132",
    "PLASA_0925": "run_dense1k_plasa_20260925_144900",
    "CAUZE_0927": "run_dense1k_cauze_20260927_215155",
    "RW_0720": "run_dense1k_rw_20260720_133019",
    "HO_0723": "run_holdout_20260723_013222",
    "HO_0924": "run_holdout_20260924_225801",
    "HOPLASA_0925": "run_holdout_plasa_20260925_161345",
    "NOFECSW_0827": "run_nofec_sweep_20260827_113103",
}
for d in sorted(glob.glob(NS + "run_fec_t_sweep_*")):
    CAMP["FECT_" + d.split("run_fec_t_sweep_")[1]] = os.path.basename(d)

GWK = ["gw_received", "gw_interfered", "gw_no_more_rx", "gw_under_sens", "gw_lost_tx"]


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def ns3_rep(p):
    r = list(csv.DictReader(open(p)))[0]
    np_ = p.replace(".csv", "_nodes.csv")
    nodes = list(csv.DictReader(open(np_))) if os.path.exists(np_) else []
    out = {
        "der": 100.0 * float(r["der_extr"]),
        "mac_sent": fl(r.get("mac_sent")),
        "fec": r.get("fec"), "perMax": fl(r.get("perMax")), "simTime": fl(r.get("simTime_s")),
        "nDev": int(r["nDevices"]), "nGW": int(r["nGateways"]), "adrType": r.get("adrType"),
        "R": fl(r.get("historyRange")),
    }
    if nodes:
        n = len(nodes)
        out["tx"] = sum(int(float(q["sentPackets"])) for q in nodes)
        out["nb"] = sum(float(q["finalNbTrans"]) for q in nodes) / n
        out["sf"] = sum(float(q["finalSF"]) for q in nodes) / n
        out["cmds"] = sum(float(q["receivedADRCommands"]) for q in nodes) / n
        tpk = "finalTP_dBm" if "finalTP_dBm" in nodes[0] else ("finalTP" if "finalTP" in nodes[0] else None)
        if tpk:
            out["at14"] = 100.0 * sum(float(q[tpk]) >= 14 for q in nodes) / n
            out["tp"] = sum(float(q[tpk]) for q in nodes) / n
    try:
        out["e_fl"] = _ns3_run(p)[1]
    except Exception:
        out["e_fl"] = None
    if "energy_all_eds_J" in r:
        out["e_ns3"] = float(r["energy_all_eds_J"]) / out["nDev"]
    if "gw_received" in r:
        tot = sum(int(r[k]) for k in GWK)
        out.update({k: 100.0 * int(r[k]) / tot for k in GWK})
    return out


def ns3_all():
    res = {}
    for cname, d in CAMP.items():
        arms = {}
        for p in sorted(glob.glob(NS + d + "/summaries/*_rep*.csv")):
            m = re.match(r"(.+)_rep(\d+)\.csv$", os.path.basename(p))
            if not m:
                continue
            arms.setdefault(m.group(1), []).append(ns3_rep(p))
        res[cname] = {"dir": d, "arms": arms}
    return res


def flora_rep(sca):
    m = re.match(r"(.+)-rep(\d+)\.sca$", os.path.basename(sca))
    lbl = label_of(m.group(1)) if m else None
    if lbl is None:
        return None
    data = parse_sca(sca)
    ns = next((s for mod, s in data.items() if "networkServer" in mod and "app" in mod), {})
    der = ns.get("LoRa_NS_DER_after_FEC_gf256", 0.0)
    if not der or der <= 0.0:
        der = ns.get("LoRa_NS_DER", 0.0)
    e = n = 0.0
    tx = 0.0
    nb = sf = cmds = at14 = tp = 0.0
    nn = 0
    gw = {"coll": 0.0, "sens": 0.0, "down": 0.0, "dropDC": 0.0, "rxStarted": 0.0, "rxOk": 0.0}
    ngw = 0
    for mod, s in data.items():
        if "loRaNodes[" in mod:
            if mod.endswith("energyConsumer") and "totalEnergyConsumed" in s:
                e += float(s["totalEnergyConsumed"]); n += 1
            if mod.endswith("LoRaNic.mac") and "numSent" in s:
                tx += float(s["numSent"])
            if mod.endswith("app[0]") and "finalSF" in s:
                nn += 1
                nb += float(s.get("finalNbTrans", 0)); sf += float(s["finalSF"])
                cmds += float(s.get("receivedADRCommands", 0))
                tp += float(s.get("finalTP", 0)); at14 += float(s.get("finalTP", 0)) >= 14
        elif "loRaGW[" in mod:
            if mod.endswith("radio.receiver"):
                ngw += 1
                gw["coll"] += float(s.get("numCollisions", 0)); gw["sens"] += float(s.get("rcvBelowSensitivity", 0))
            if mod.endswith("LoRaGWNic.mac"):
                gw["down"] += float(s.get("GW_forwardedDown", 0)); gw["dropDC"] += float(s.get("GW_droppedDC", 0))
            if mod.endswith("LoRaGWNic.radio"):
                gw["rxStarted"] += float(s.get("LoRaGWRadioReceptionStarted:count", 0))
                gw["rxOk"] += float(s.get("LoRaGWRadioReceptionFinishedCorrect:count", 0))
    out = {"label": lbl, "rep": int(m.group(2)), "src": os.path.relpath(sca, FL),
           "der": 100.0 * der, "e_ed": e / n if n else None, "tx": tx, "nGW": ngw,
           "nb": nb / nn if nn else None, "sf": sf / nn if nn else None,
           "cmds": cmds / nn if nn else None, "at14": 100.0 * at14 / nn if nn else None,
           "tp": tp / nn if nn else None, "nDev": nn}
    if tx:
        out.update({"coll": 100.0 * gw["coll"] / tx, "sens": 100.0 * gw["sens"] / tx,
                    "rxok": 100.0 * gw["rxOk"] / tx, "down": gw["down"], "dropDC": gw["dropDC"]})
    return out


def flora_all():
    """Bratele FLoRa. Topologia de verificare (etichete *_fectrue / *_fecfalse) se citeste din
    flora_2809/ (repetitiile NbTrans reparate 2026-09-28); rularile vechi ale acelor brate, facute
    fara repetitii, raman disponibile ca <eticheta>_vechi, numai pentru comparatie."""
    old = sorted(glob.glob(FL + "/full_rerun_archive_clean/*/*.sca") + glob.glob(FL + "/flora_2609/*/*.sca"))
    new = sorted(glob.glob(FL + "/flora_2809/*/*.sca"))
    with Pool(10) as pool:
        reps_old = [r for r in pool.map(flora_rep, old) if r]
        reps_new = [r for r in pool.map(flora_rep, new) if r]
    fixed = {r["label"] for r in reps_new}
    arms = {}
    for r in reps_old:
        lbl = r["label"] + "_vechi" if r["label"] in fixed else r["label"]
        arms.setdefault(lbl, []).append(r)
    for r in reps_new:
        arms.setdefault(r["label"], []).append(r)
    return arms


if __name__ == "__main__":
    out = {"ns3": ns3_all()}
    print("ns-3 gata:", sum(len(c["arms"]) for c in out["ns3"].values()), "brate")
    out["flora"] = flora_all()
    print("FLoRa gata:", len(out["flora"]), "brate;", {k: len(v) for k, v in out["flora"].items() if len(v) != 3})
    json.dump(out, open(sys.argv[1], "w"), indent=0)
    print("scris", sys.argv[1])
