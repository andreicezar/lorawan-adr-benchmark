# -*- coding: utf-8 -*-
"""Recalculeaza fiecare scenariu din datele brute, ambele simulatoare -> history_data.json.

Cadre = transmisii FIZICE: ns-3 suma sentPackets din _nodes.csv (NU mac_sent), FLoRa suma
LoRaNic.mac numSent. Energie ns-3 recalculata cu tabelul de curenti FLoRa. Rularile se citesc cu
lora_analysis.ns3.run si lora_analysis.flora.run, ca in toate celelalte analize.
"""
import glob, json, os, sys
from multiprocessing import Pool

sys.path.insert(0, "/home/andrei/dev/scripturi")
from lora_analysis import flora, ns3  # noqa: E402

FL = flora.REZ   # rularile FLoRa ("src" e fata de el; articol_2/prezentare/.../date_stare.py il foloseste)

NS = "/home/andrei/dev/rezultate/ns3/results/"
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

def ns3_all():
    res = {}
    for cname, d in CAMP.items():
        arms = {}
        for arm, _, p in ns3.summary_paths(NS + d):
            arms.setdefault(arm, []).append(ns3.run(p))
        res[cname] = {"dir": d, "arms": arms}
    return res


def flora_all():
    """Bratele FLoRa (lora_analysis.flora.run). Topologia de verificare (etichete *_fectrue / *_fecfalse)
    se citeste din flora_2809/ (repetitiile NbTrans reparate 2026-09-28); rularile vechi ale acelor brate,
    facute fara repetitii, raman disponibile ca <eticheta>_vechi, numai pentru comparatie."""
    old = sorted(glob.glob(FL + "/full_rerun_archive_clean/*/*.sca") + glob.glob(FL + "/flora_2609/*/*.sca"))
    new = sorted(glob.glob(FL + "/flora_2809/*/*.sca"))
    with Pool(10) as pool:
        reps_old = [r for r in pool.map(flora.run, old) if r]
        reps_new = [r for r in pool.map(flora.run, new) if r]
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
