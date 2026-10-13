# -*- coding: utf-8 -*-
"""Energia si livrarea pe lanturile de atribuire (campania de energie, 2026-09-24).

Folosire (din radacina ns-3):
  python3 lora_analysis/analyze_energy.py \
      --dense results/run_dense1k_<data> --holdout results/run_holdout_<data>

Trei verificari, in ordine:
  1. Regresie. Bratele care exista si in campaniile de referinta trebuie sa dea
     exact aceeasi livrare si acelasi numar de cadre: aceleasi seminte, iar
     contorizarea energiei nu consuma numere aleatoare. O diferenta inseamna ca
     s-a schimbat comportamentul codului, deci cifrele vechi nu se amesteca cu
     cele noi. Lanturile de mai jos sunt oricum complete in campania noua.
  2. Atribuire pe pasi, fiecare pas schimband un singur lucru: livrare, cadre,
     energie de emisie, energie totala, energie de emisie per pachet livrat.
  3. PERmax fara codare: efectul pragului (nbeta - eta2) la fiecare tinta.

Tabelul complet se scrie in plots/<campanie>/energy_summary.csv.
"""
import argparse
import csv
import glob
import math
import os
import re
import statistics as st

REF_DENSE = ["results/run_dense1k_20260718_223159", "results/run_dense1k_20260915_184602"]
REF_HOLDOUT = ["results/run_holdout_20260723_013222"]
R_WINDOW = 20
T_FLOOR = 0.05


# ------------------------------------------------------------------ incarcare
def load(run_dir):
    """{brat: [rand, ...]} ordonat dupa repetitie; ignora fisierele _nodes/_der."""
    arms = {}
    for p in sorted(glob.glob(os.path.join(run_dir, "summaries", "*_rep*.csv"))):
        m = re.match(r"(.+)_rep(\d+)\.csv$", os.path.basename(p))
        if not m:
            continue
        with open(p) as f:
            rows = list(csv.DictReader(f))
        if rows:
            rows[0]["_rep"] = int(m.group(2))
            arms.setdefault(m.group(1), []).append(rows[0])
    for v in arms.values():
        v.sort(key=lambda r: r["_rep"])
    return arms


def fnum(r, k):
    v = r.get(k, "")
    return float(v) if v not in ("", None) else float("nan")


def delivered(r):
    """Pachete-sursa livrate: decodorul FEC cu codare, perechile (adresa, FCnt) fara."""
    return fnum(r, "fec_recovered") if r["fec"] == "true" else fnum(r, "logical_recv")


def metrics(rows):
    out = {"der": [], "frames": [], "etx": [], "eall": [], "etx_pkt": [], "eall_pkt": []}
    for r in rows:
        n = int(r["nDevices"])
        d = delivered(r)
        etx, eall = fnum(r, "energy_tx_all_eds_J"), fnum(r, "energy_all_eds_J")
        out["der"].append(fnum(r, "der_extr") * 100.0)
        out["frames"].append(fnum(r, "mac_sent"))
        out["etx"].append(etx / n)                      # J per dispozitiv
        out["eall"].append(eall / n)                    # J per dispozitiv
        out["etx_pkt"].append(1000.0 * etx / d if d else float("nan"))   # mJ / pachet livrat
        out["eall_pkt"].append(1000.0 * eall / d if d else float("nan"))
    return out


def mean(x):
    x = [v for v in x if not math.isnan(v)]
    return st.mean(x) if x else float("nan")


def sigma(a, b):
    """Diferenta mediilor in erori standard (acelasi calcul ca in rapoartele anterioare)."""
    a = [v for v in a if not math.isnan(v)]
    b = [v for v in b if not math.isnan(v)]
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    sp = ((st.stdev(a) ** 2 + st.stdev(b) ** 2) / 2.0) ** 0.5
    se = sp * (2.0 / min(len(a), len(b))) ** 0.5
    return (st.mean(a) - st.mean(b)) / se if se else float("nan")


def pct(a, b):
    return 100.0 * (a - b) / b if b and not math.isnan(b) else float("nan")


# ------------------------------------------------------------------ 1. regresie
def regression(new, refs, label):
    print("\n=== 1. Regresie %s: aceleasi seminte -> aceeasi livrare ===" % label)
    ref = {}
    for d in refs:
        if os.path.isdir(d):
            for arm, rows in load(d).items():
                for r in rows:
                    ref.setdefault((arm, r["_rep"], r["simTime_s"]), r)
    same = diff = 0
    for arm, rows in sorted(new.items()):
        for r in rows:
            o = ref.get((arm, r["_rep"], r["simTime_s"]))
            if o is None:
                continue
            keys = ("der_extr", "mac_sent", "mac_received")
            if all(o[k] == r[k] for k in keys):
                same += 1
            else:
                diff += 1
                print("   DIFERIT  %-24s rep%d  der %s -> %s   cadre %s -> %s"
                      % (arm, r["_rep"], o["der_extr"], r["der_extr"], o["mac_sent"], r["mac_sent"]))
    print("   identice: %d   diferite: %d" % (same, diff))
    if diff:
        print("   ATENTIE: codul nu mai reproduce referinta. Foloseste NUMAI campania noua;")
        print("   nu amesteca cifrele ei cu cele din documente fara sa le refaci.")


# ------------------------------------------------------------------ 2. atribuire
def sanity(arms, label):
    bad = [(a, r["_rep"]) for a, rows in arms.items() for r in rows
           if not (0.0 < fnum(r, "energy_tx_all_eds_J") <= fnum(r, "energy_all_eds_J"))]
    if bad:
        print("   ATENTIE %s: energie lipsa sau E_tx > E_total la %s" % (label, bad[:6]))


def arm_table(arms, names, title, rows_out, scen):
    print("\n--- %s ---" % title)
    print("   %-26s %9s %10s %10s %10s %12s" % ("brat", "livrare %", "cadre", "E_tx J/ED",
                                               "E_tot J/ED", "E_tx mJ/pkt"))
    for a in names:
        if a not in arms:
            print("   %-26s  (lipseste)" % a)
            continue
        m = metrics(arms[a])
        print("   %-26s %9.4f %10.0f %10.4f %10.4f %12.4f"
              % (a, mean(m["der"]), mean(m["frames"]), mean(m["etx"]), mean(m["eall"]),
                 mean(m["etx_pkt"])))
        rows_out.append({"scenariu": scen, "brat": a, "n": len(arms[a]),
                         "livrare_pct": mean(m["der"]), "cadre": mean(m["frames"]),
                         "etx_J_per_ED": mean(m["etx"]), "etot_J_per_ED": mean(m["eall"]),
                         "etx_mJ_per_pachet": mean(m["etx_pkt"]),
                         "etot_mJ_per_pachet": mean(m["eall_pkt"])})


def steps(arms, chain, title):
    print("\n--- %s: un singur lucru schimbat pe pas ---" % title)
    print("   %-38s %16s %9s %9s %11s" % ("pas", "livrare pp (s)", "cadre", "E_tx", "E_tx/pkt"))
    for lbl, a, b in chain:
        if a not in arms or b not in arms:
            print("   %-38s  (lipseste %s)" % (lbl, a if a not in arms else b))
            continue
        ma, mb = metrics(arms[a]), metrics(arms[b])
        print("   %-38s %+8.3f (%+5.1f) %+8.1f%% %+8.1f%% %+10.1f%%"
              % (lbl, mean(ma["der"]) - mean(mb["der"]), sigma(ma["der"], mb["der"]),
                 pct(mean(ma["frames"]), mean(mb["frames"])),
                 pct(mean(ma["etx"]), mean(mb["etx"])),
                 pct(mean(ma["etx_pkt"]), mean(mb["etx_pkt"]))))


def dense_chains(arms, rows_out):
    for sfx, regim in (("", "CU codare (PERmax 0,3)"), ("_nofec", "FARA codare (PERmax 0,01)")):
        names = ["adrttn" + sfx, "adropt" + sfx, "adropt_eta2" + sfx, "adropt_nbeta" + sfx,
                 "adropt_nbeta_pow" + sfx, "adropt_all" + sfx]
        arm_table(arms, names, "dense1k " + regim, rows_out, "dense1k" + sfx)
        steps(arms, [
            ("ADRopt fara corectii vs standard", "adropt" + sfx, "adrttn" + sfx),
            ("+ marja adaptiva (eta = 2)", "adropt_eta2" + sfx, "adropt" + sfx),
            ("+ prag retransmisii (t = 0,05)", "adropt_nbeta" + sfx, "adropt_eta2" + sfx),
            ("+ control de putere, fara garda", "adropt_nbeta_pow" + sfx, "adropt_nbeta" + sfx),
            ("+ garda r = 0,3", "adropt_all" + sfx, "adropt_nbeta_pow" + sfx),
            ("TOTAL: ADRopt corectat vs standard", "adropt_all" + sfx, "adrttn" + sfx),
        ], "dense1k " + regim)


def holdout_chains(arms, rows_out):
    for fec, regim in (("true", "CU codare"), ("false", "FARA codare")):
        s = "_fec" + fec
        arm_table(arms, [x + s for x in ("adrttn", "stock", "nbeta", "pow", "all")],
                  "holdout " + regim, rows_out, "holdout" + s)
        steps(arms, [
            ("ADRopt fara corectii vs standard", "stock" + s, "adrttn" + s),
            ("+ marja + prag", "nbeta" + s, "stock" + s),
            ("+ control de putere, fara garda", "pow" + s, "nbeta" + s),
            ("+ garda r = 0,3", "all" + s, "pow" + s),
            ("TOTAL: ADRopt corectat vs standard", "all" + s, "adrttn" + s),
        ], "holdout " + regim)


# ------------------------------------------------------------------ 3. PERmax
def k_of(theta, R=R_WINDOW):
    return math.floor(R * theta / (1.0 - theta)) + 1


def permax(arms, rows_out):
    print("\n=== 3. PERmax fara codare: efectul pragului t = 0,05 la fiecare tinta ===")
    print("   %-6s %-10s %10s %10s %16s %9s %9s" % ("PERmax", "[k_t,k_P)", "eta2 %", "nbeta %",
                                                     "prag pp (s)", "cadre", "E_tx"))
    kt = k_of(T_FLOOR)
    for pm in ("0.01", "0.03", "0.05", "0.10", "0.25"):
        e = "adropt_eta2_nofec" + ("" if pm == "0.01" else "_pm" + pm)
        n = "adropt_nbeta_nofec" + ("" if pm == "0.01" else "_pm" + pm)
        kp = k_of(float(pm))
        win = "goala" if kp <= kt else ("{%d}" % kt if kp == kt + 1 else "{%d..%d}" % (kt, kp - 1))
        if e not in arms or n not in arms:
            print("   %-6s %-10s  (lipseste)" % (pm, win))
            continue
        me, mn = metrics(arms[e]), metrics(arms[n])
        print("   %-6s %-10s %10.4f %10.4f %+8.3f (%+5.1f) %+8.1f%% %+8.1f%%"
              % (pm, win, mean(me["der"]), mean(mn["der"]),
                 mean(mn["der"]) - mean(me["der"]), sigma(mn["der"], me["der"]),
                 pct(mean(mn["frames"]), mean(me["frames"])),
                 pct(mean(mn["etx"]), mean(me["etx"]))))
        for a, m in ((e, me), (n, mn)):
            rows_out.append({"scenariu": "permax_" + pm, "brat": a, "n": len(arms[a]),
                             "livrare_pct": mean(m["der"]), "cadre": mean(m["frames"]),
                             "etx_J_per_ED": mean(m["etx"]), "etot_J_per_ED": mean(m["eall"]),
                             "etx_mJ_per_pachet": mean(m["etx_pkt"]),
                             "etot_mJ_per_pachet": mean(m["eall_pkt"])})


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dense", help="campania dense1k de energie (results/run_dense1k_...)")
    ap.add_argument("--holdout", help="campania holdout de energie (results/run_holdout_...)")
    a = ap.parse_args()
    if not (a.dense or a.holdout):
        ap.error("da cel putin --dense sau --holdout")

    rows_out = []
    if a.dense:
        arms = load(a.dense)
        regression(arms, REF_DENSE, "dense1k")
        sanity(arms, "dense1k")
        print("\n=== 2. Atribuire dense1k ===")
        dense_chains(arms, rows_out)
        permax(arms, rows_out)
    if a.holdout:
        arms = load(a.holdout)
        regression(arms, REF_HOLDOUT, "holdout")
        sanity(arms, "holdout")
        print("\n=== 2. Atribuire holdout ===")
        holdout_chains(arms, rows_out)

    if rows_out:
        tag = os.path.basename(os.path.normpath(a.dense or a.holdout))
        out_dir = os.path.join("plots", tag)
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "energy_summary.csv")
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
            w.writeheader()
            w.writerows(rows_out)
        print("\nTabel scris: %s" % path)


if __name__ == "__main__":
    main()
