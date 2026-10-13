# -*- coding: utf-8 -*-
"""Cauza pierderilor la poarta si pasul 0 fara codare (2026-09-27).

Folosire (din radacina ns-3):
  python3 lora_analysis/analyze_loss_causes.py --run results/run_dense1k_cauze_<data>

Trei verificari, in ordine:
  1. Regresie fata de campania plasa: aceleasi seminte si contoarele gw_* nu
     consuma numere aleatoare, deci livrarea si cadrele trebuie sa iasa identice.
  2. Contabilitate: cele cinci rezultate gw_* insumeaza exact transmisiile fizice
     (suma sentPackets din _nodes.csv) * nGateways. NU mac_sent: trackerul ns-3
     retine pachetele dupa pointer, iar repetitiile 2..NbTrans folosesc aceeasi copie,
     deci mac_sent numara cel mult doua transmisii per pachet (verificat 2026-09-27).
  3. Cauza pierderilor pe brat, ca procent din transmisiile fizice (acelasi calcul ca
     tabelul FLoRa: coliziune = interferenta, acoperire = sub sensibilitate), apoi
     efectul puterii fata de ADRopt simplu: livrare, sigma, energie.
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_energy import load, fnum, mean, sigma, pct, regression  # noqa: E402

try:
    sys.path.insert(0, "/home/andrei/dev/articol_2")
    from date_bilant import _ns3_run   # energia recalculata cu tabelul de curenti FLoRa
except Exception:                    # fara articol_2 ramane doar energia nativa ns-3
    _ns3_run = None

REF = ["results/run_dense1k_plasa_20260925_144900"]
ORDER = ["adrttn_nofec", "adropt_nofec", "adropt_eta2_nofec", "adropt_pow_nofec",
         "adropt_powguard_r0.3_nofec"]
KINDS = [("gw_received", "receptionat"), ("gw_interfered", "coliziune"),
         ("gw_no_more_rx", "fara demod."), ("gw_under_sens", "sub sensib."),
         ("gw_lost_tx", "poarta emitea")]


def tx_fizic(run_dir, arm, r):
    """Transmisii fizice: suma sentPackets pe dispozitive (fiecare repetitie NbTrans)."""
    p = os.path.join(run_dir, "summaries", "%s_rep%d_nodes.csv" % (arm, r["_rep"]))
    with open(p) as f:
        return sum(int(float(q["sentPackets"])) for q in csv.DictReader(f))


def energy_flora(run_dir, arm, rows):
    if _ns3_run is None:
        return float("nan")
    vals = [_ns3_run(os.path.join(run_dir, "summaries", "%s_rep%d.csv" % (arm, r["_rep"])))[1]
            for r in rows]
    vals = [v for v in vals if v is not None]
    return mean(vals) if vals else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--ref", nargs="*", default=REF)
    a = ap.parse_args()
    arms = load(a.run)
    if not arms:
        sys.exit("nicio rulare in %s/summaries" % a.run)
    regression(arms, a.ref, "fata de plasa")

    print("\n=== 2. Contabilitate: suma gw_* = transmisii fizice * nGateways ===")
    bad = 0
    for arm, rows in sorted(arms.items()):
        for r in rows:
            if "gw_received" not in r:
                print("   %-28s rep%d  fara coloane gw_* (binar vechi?)" % (arm, r["_rep"]))
                bad += 1
                continue
            s = sum(fnum(r, k) for k, _ in KINDS)
            want = tx_fizic(a.run, arm, r) * int(r["nGateways"])
            if s != want:
                print("   %-28s rep%d  suma %d != %d" % (arm, r["_rep"], s, want))
                bad += 1
    print("   abateri: %d" % bad)

    print("\n=== 3. Cauza pierderilor, % din transmisiile fizice (medie pe repetitii) ===")
    print("   %-28s %7s %8s %8s" % ("brat", "DER %", "tx fizic", "mac_sent") +
          "".join(" %12s" % n for _, n in KINDS) + " %9s %9s" % ("E ns-3 J", "E FLoRa J"))
    names = [n for n in ORDER if n in arms] + sorted(n for n in arms if n not in ORDER)
    for arm in names:
        rows = arms[arm]
        if "gw_received" not in rows[0]:
            continue
        tx = [tx_fizic(a.run, arm, r) for r in rows]
        sent = [t * int(r["nGateways"]) for t, r in zip(tx, rows)]
        line = "   %-28s %7.3f %8.0f %8.0f" % (arm, mean([fnum(r, "der_extr") * 100 for r in rows]),
                                                mean(tx), mean([fnum(r, "mac_sent") for r in rows]))
        for k, _ in KINDS:
            line += " %11.1f%%" % mean([100.0 * fnum(r, k) / s for r, s in zip(rows, sent)])
        line += " %9.3f %9.3f" % (mean([fnum(r, "energy_all_eds_J") / int(r["nDevices"]) for r in rows]),
                                   energy_flora(a.run, arm, rows))
        print(line)

    base = arms.get("adropt_nofec")
    if base:
        print("\n=== Pasul 0: efectul puterii fata de ADRopt simplu (adropt_nofec) ===")
        der_b = [fnum(r, "der_extr") * 100 for r in base]
        e_b = energy_flora(a.run, "adropt_nofec", base)
        for arm in ("adropt_pow_nofec", "adropt_powguard_r0.3_nofec", "adropt_eta2_nofec"):
            if arm not in arms:
                continue
            der = [fnum(r, "der_extr") * 100 for r in arms[arm]]
            print("   %-28s livrare %+6.2f pp (%+5.1f sigma)   energie FLoRa %+6.1f%%"
                  % (arm, mean(der) - mean(der_b), sigma(der, der_b),
                     pct(energy_flora(a.run, arm, arms[arm]), e_b)))


if __name__ == "__main__":
    main()
