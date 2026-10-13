# -*- coding: utf-8 -*-
"""Cauza pierderilor la poarta si contabilitatea cadrelor, pe bratele unei rulari ns-3 (2026-09-27).

  python3 -m lora_analysis cauze --run <folder> [--ref <folder> ...]     (din radacina ns-3)

Trei verificari, in ordine:
  1. Regresie fata de campaniile de referinta (implicit plasa din 2026-09-25; --ref fara folder o
     sare): aceleasi seminte, iar contoarele gw_* nu consuma numere aleatoare, deci livrarea si
     cadrele trebuie sa iasa identice.
  2. Contabilitate: cele cinci rezultate gw_* insumeaza exact transmisiile fizice x nGateways.
  3. Cauza pierderilor pe brat, ca procent din transmisiile fizice (acelasi calcul ca tabelul FLoRa:
     coliziune = interferenta, acoperire = sub sensibilitate), cu energia ns-3 nativa si cu curentii
     FLoRa; apoi efectul puterii fata de ADRopt simplu (adropt_nofec): livrare, sigma, energie.
Energia cu curentii FLoRa foloseste puterea finala acolo unde rularea nu are energyTxFloraJ (inainte de
2026-10-05): exacta pentru bratele cu putere constanta, aproximativa pentru cele cu control de putere.
"""
import argparse
import os
import sys

from . import ns3, stats

REF = ["results/run_dense1k_plasa_20260925_144900"]
ORDER = ["adrttn_nofec", "adropt_nofec", "adropt_eta2_nofec", "adropt_pow_nofec",
         "adropt_powguard_r0.3_nofec"]
KINDS = [("gw_received", "receptionat"), ("gw_interfered", "coliziune"),
         ("gw_no_more_rx", "fara demod."), ("gw_under_sens", "sub sensib."),
         ("gw_lost_tx", "poarta emitea")]
NAN = float("nan")


def _n(x):
    return NAN if x is None else x


def mean(xs):
    return _n(stats.mean(xs))


def fnum(r, k):
    v = r.get(k, "")
    return float(v) if v not in ("", None) else NAN


def regression(new, refs, label):
    """Bratele care exista si in campaniile de referinta trebuie sa dea aceeasi livrare si aceleasi
    cadre (aceleasi seminte); o diferenta inseamna ca s-a schimbat comportamentul codului."""
    print("\n=== 1. Regresie %s: aceleasi seminte -> aceeasi livrare ===" % label)
    ref = {}
    for d in refs:
        if os.path.isdir(d):
            for arm, rows in ns3.summaries(d).items():
                for r in rows:
                    ref.setdefault((arm, r["_rep"], r["simTime_s"]), r)
    same = diff = 0
    for arm, rows in sorted(new.items()):
        for r in rows:
            o = ref.get((arm, r["_rep"], r["simTime_s"]))
            if o is None:
                continue
            if ns3.identical(o, r):
                same += 1
            else:
                diff += 1
                print("   DIFERIT  %-24s rep%d  der %s -> %s   cadre %s -> %s"
                      % (arm, r["_rep"], o["der_extr"], r["der_extr"], o["mac_sent"], r["mac_sent"]))
    print("   identice: %d   diferite: %d" % (same, diff))
    if diff:
        print("   ATENTIE: codul nu mai reproduce referinta. Foloseste NUMAI campania noua;")
        print("   nu amesteca cifrele ei cu cele din documente fara sa le refaci.")


def _tx(run_dir, arm, r):
    return ns3.physical_tx(ns3.summary_path(run_dir, arm, r["_rep"]))


def energy_flora(run_dir, arm, rows):
    """Energia medie pe dispozitiv (J) a bratului, cu curentii FLoRa."""
    vals = [ns3.energy(ns3.summary_path(run_dir, arm, r["_rep"])) for r in rows]
    return mean(v for v in vals if v is not None)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis cauze", description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True, help="folderul rularii")
    ap.add_argument("--ref", nargs="*", default=REF, help="campaniile de referinta pentru regresie")
    a = ap.parse_args(argv)
    arms = ns3.summaries(a.run)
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
            want = _tx(a.run, arm, r) * int(r["nGateways"])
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
        tx = [_tx(a.run, arm, r) for r in rows]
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
                  % (arm, mean(der) - mean(der_b), _n(stats.sigma(der, der_b)),
                     _n(stats.pct(energy_flora(a.run, arm, arms[arm]), e_b))))


if __name__ == "__main__":
    main()
