# -*- coding: utf-8 -*-
"""Energia din rularile FLoRa existente, fara nicio rulare noua.

FLoRa scrie deja, pe fiecare dispozitiv, `totalEnergyConsumed` (LoRaEnergyConsumer,
../energyConsumptionParameters.xml): emisie cu curent dependent de putere (24 mA la
2 dBm ... 44 mA la 14 dBm), receptie 9,7 mA, repaus 0,0001 mA, la 3,3 V. Scriptul
citeste arhiva campaniei din august si da, pe brat: livrarea, energia pe dispozitiv,
energia pe pachet livrat si partea dispozitivelor care termina la 14 dBm; apoi pasii
de atribuire care exista in FLoRa.

Folosire (din simulations/):
  python3 -m flora_analysis.energy_from_sca [--root full_rerun_archive_clean] [--root flora_2609]

Radacinile implicite sunt arhiva din august si, daca exista, flora_2609/ (bratele
din 2026-09-25, acelasi binar FLoRa). Fiecare radacina are subdirectoare cu .sca.
Scriptul se opreste daca un brat nu are exact 3 repetitii, ca sa nu amestece
generatii de date.
"""
import argparse
import glob
import math
import os
import re
import statistics as st
from collections import defaultdict

from flora_analysis.analyze_dense1k import extract_run, parse_sca

PACKETS_PER_ED = 200  # numberOfPacketsToSend in adropt_dense1k*.ini / adropt_holdout_*.ini

# (tipar pe numele fisierului fara -repN.sca) -> eticheta (numele bratului din ns-3)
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
    for pat, lbl in LABELS:
        m = re.match(pat, stem)
        if m:
            return lbl.format(*m.groups())
    return None


def run_energy(sca):
    data = parse_sca(sca)
    e, n, at14 = 0.0, 0, 0
    for mod, sc in data.items():
        if "loRaNodes[" in mod and mod.endswith("energyConsumer") and "totalEnergyConsumed" in sc:
            e += float(sc["totalEnergyConsumed"])
            n += 1
        if "loRaNodes[" in mod and mod.endswith("app[0]") and "finalTP" in sc:
            at14 += float(sc["finalTP"]) >= 14
    return e, n, at14


def load(roots):
    arms = defaultdict(list)
    files = [s for root in roots for s in sorted(glob.glob(os.path.join(root, "*", "*.sca")))]
    for sca in files:
        m = re.match(r"(.+)-rep(\d+)\.sca$", os.path.basename(sca))
        if not m:
            continue
        lbl = label_of(m.group(1))
        if lbl is None:
            continue
        info = extract_run(sca)
        e, n, at14 = run_energy(sca)
        der = info["der_extr"]
        arms[lbl].append({
            "rep": int(m.group(2)),
            "raw": (info["der_extr"], e),   # pentru testul de identitate bit cu bit
            "der": 100.0 * der,
            "e_ed": e / n if n else float("nan"),
            "e_pkt": 1000.0 * e / (der * PACKETS_PER_ED * n) if der and n else float("nan"),
            "at14": 100.0 * at14 / n if n else float("nan"),
        })
    bad = {k: len(v) for k, v in arms.items() if len(v) != 3}
    if bad:
        raise SystemExit("brate fara exact 3 repetitii (generatii amestecate?): %s" % bad)
    return arms


def mean(rows, k):
    return st.mean(r[k] for r in rows)


def sigma(a, b, k):
    xa, xb = [r[k] for r in a], [r[k] for r in b]
    sp = ((st.stdev(xa) ** 2 + st.stdev(xb) ** 2) / 2.0) ** 0.5
    se = sp * (2.0 / 3) ** 0.5
    return (st.mean(xa) - st.mean(xb)) / se if se else float("nan")


def pct(a, b):
    return 100.0 * (a - b) / b if b else float("nan")


def table(arms, names, title):
    print("\n--- %s ---" % title)
    print("   %-24s %9s %10s %12s %9s" % ("brat", "livrare %", "E J/ED", "E mJ/pachet", "la 14 dBm"))
    for a in names:
        if a in arms:
            r = arms[a]
            print("   %-24s %9.3f %10.3f %12.3f %8.1f%%"
                  % (a, mean(r, "der"), mean(r, "e_ed"), mean(r, "e_pkt"), mean(r, "at14")))
        else:
            print("   %-24s  (nerulat in FLoRa)" % a)


def steps(arms, chain, title):
    print("\n--- %s ---" % title)
    print("   %-40s %16s %9s %11s" % ("pas", "livrare pp (s)", "E/ED", "E/pachet"))
    for lbl, a, b in chain:
        if a not in arms or b not in arms:
            print("   %-40s  (lipseste %s)" % (lbl, a if a not in arms else b))
            continue
        A, B = arms[a], arms[b]
        print("   %-40s %+8.3f (%+5.1f) %+8.1f%% %+10.1f%%"
              % (lbl, mean(A, "der") - mean(B, "der"), sigma(A, B, "der"),
                 pct(mean(A, "e_ed"), mean(B, "e_ed")), pct(mean(A, "e_pkt"), mean(B, "e_pkt"))))


def identity(arms, a, b, prediction):
    if a not in arms or b not in arms:
        print("   %-24s vs %-18s (lipseste)" % (a, b))
        return
    ra = {r["rep"]: r["raw"] for r in arms[a]}
    rb = {r["rep"]: r["raw"] for r in arms[b]}
    same = sum(ra[k] == rb[k] for k in ra if k in rb)
    print("   %-24s vs %-18s identice %d/3   (predictie: %s)" % (a, b, same, prediction))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", action="append")
    a = ap.parse_args()
    roots = a.root or ["full_rerun_archive_clean"] + (["flora_2609"] if os.path.isdir("flora_2609") else [])
    arms = load(roots)
    print("FLoRa, %s: %d brate x 3 repetitii" % (", ".join(roots), len(arms)))

    print("\n--- garda inerta cand t < r*PERmax: livrare si energie identice bit cu bit? ---")
    identity(arms, "adropt_nbeta_pow", "adropt_all", "identice, 0,05 < 0,3*0,3")
    identity(arms, "pow_fectrue", "all_fectrue", "identice, 0,05 < 0,3*0,3")
    identity(arms, "pow_fecfalse", "all_fecfalse", "pot diferi, 0,05 > 0,3*0,01")

    table(arms, ["adrttn", "adropt", "adropt_eta2", "adropt_nbeta", "adropt_all",
                 "adropt_pow", "adropt_powguard_r0.3", "adropt_eta2pow"], "dense1k CU codare")
    steps(arms, [
        ("ADRopt fara corectii vs standard", "adropt", "adrttn"),
        ("+ marja adaptiva (eta = 2)", "adropt_eta2", "adropt"),
        ("+ prag retransmisii (t = 0,05)", "adropt_nbeta", "adropt_eta2"),
        ("+ control de putere + garda (pachet)", "adropt_all", "adropt_nbeta"),
        ("   din care: control de putere", "adropt_nbeta_pow", "adropt_nbeta"),
        ("   din care: garda r = 0,3", "adropt_all", "adropt_nbeta_pow"),
        ("TOTAL: ADRopt corectat vs standard", "adropt_all", "adrttn"),
        ("[eta 0] control de putere singur", "adropt_pow", "adropt"),
        ("[eta 0] + garda r = 0,3", "adropt_powguard_r0.3", "adropt_pow"),
        ("[eta 2] control de putere singur", "adropt_eta2pow", "adropt_eta2"),
    ], "dense1k CU codare, pasi")
    table(arms, ["adrttn_nofec", "adropt_nofec", "adropt_eta2_nofec", "adropt_nbeta_nofec"],
          "dense1k FARA codare")
    steps(arms, [
        ("ADRopt fara corectii vs standard", "adropt_nofec", "adrttn_nofec"),
        ("+ marja adaptiva (eta = 2)", "adropt_eta2_nofec", "adropt_nofec"),
        ("+ prag retransmisii (t = 0,05)", "adropt_nbeta_nofec", "adropt_eta2_nofec"),
        ("ADRopt marja + prag vs standard", "adropt_nbeta_nofec", "adrttn_nofec"),
    ], "dense1k FARA codare, pasi")
    table(arms, ["adropt", "adropt_eta0.5", "adropt_eta1", "adropt_eta2", "adropt_eta4",
                 "adropt_eta8", "adropt_eta16"], "dense1k CU codare: baleiajul eta (fara prag)")
    table(arms, ["adropt_eta2_nofec", "adropt_nbeta_nofec", "adropt_eta2_nofec_pm0.25",
                 "adropt_nbeta_nofec_pm0.25"], "dense1k FARA codare: PERmax 0,01 si 0,25")
    steps(arms, [
        ("prag la PERmax 0,01 (fereastra goala)", "adropt_nbeta_nofec", "adropt_eta2_nofec"),
        ("prag la PERmax 0,25 (fereastra {2..6})", "adropt_nbeta_nofec_pm0.25",
         "adropt_eta2_nofec_pm0.25"),
    ], "efectul pragului t = 0,05, dupa PERmax")
    for fec, regim in (("true", "CU codare"), ("false", "FARA codare")):
        s = "_fec" + fec
        table(arms, [x + s for x in ("adrttn", "stock", "nbeta", "pow", "all")], "holdout " + regim)
        steps(arms, [
            ("ADRopt fara corectii vs standard", "stock" + s, "adrttn" + s),
            ("+ marja + prag", "nbeta" + s, "stock" + s),
            ("+ control de putere + garda (pachet)", "all" + s, "nbeta" + s),
            ("   din care: control de putere", "pow" + s, "nbeta" + s),
            ("   din care: garda r = 0,3", "all" + s, "pow" + s),
            ("TOTAL: ADRopt corectat vs standard", "all" + s, "adrttn" + s),
        ], "holdout %s, pasi" % regim)
    for g in ("1", "2", "4"):
        s = "_gw" + g
        steps(arms, [
            ("ADRopt fara corectii vs standard", "rw_stock" + s, "rw_adrttn" + s),
            ("+ marja + prag", "rw_nbeta" + s, "rw_stock" + s),
            ("+ control de putere + garda (pachet)", "rw_all" + s, "rw_nbeta" + s),
        ], "realworld %s porti, FARA codare, pasi" % g)


if __name__ == "__main__":
    main()
