# -*- coding: utf-8 -*-
"""Aceleasi brate, doua campanii ns-3: ce se schimba in livrare, energie si putere.

  python3 -m lora_analysis campanii --a <folder> --b <folder> [--la "eticheta A" --lb "eticheta B"]

Pentru fiecare brat prezent in ambele campanii: livrarea (cu sigma), energia de emisie pe dispozitiv si
pe pachet livrat (energia nativa ns-3, energy_tx_all_eds_J), partea dispozitivelor care termina la
14 dBm si daca rularile sunt identice bit cu bit. Un brat identic arata ca optiunea comparata nu il
atinge (de exemplu ADR standard, sau bratele cu control de putere).
"""
import argparse

from . import ns3, stats

NAN = float("nan")


def _n(x):
    return NAN if x is None else x


def mean(xs):
    return _n(stats.mean(xs))


def fnum(r, k):
    v = r.get(k, "")
    return float(v) if v not in ("", None) else NAN


def delivered(r):
    """Pachete-sursa livrate: decodorul FEC cu codare, perechile (adresa, FCnt) fara."""
    return fnum(r, "fec_recovered") if r["fec"] == "true" else fnum(r, "logical_recv")


def metrics(rows):
    """Pe repetitii: livrarea (%), cadrele MAC, energia de emisie si totala pe dispozitiv (J) si pe
    pachet livrat (mJ)."""
    out = {"der": [], "frames": [], "etx": [], "eall": [], "etx_pkt": [], "eall_pkt": []}
    for r in rows:
        n = int(r["nDevices"])
        d = delivered(r)
        etx, eall = fnum(r, "energy_tx_all_eds_J"), fnum(r, "energy_all_eds_J")
        out["der"].append(fnum(r, "der_extr") * 100.0)
        out["frames"].append(fnum(r, "mac_sent"))
        out["etx"].append(etx / n)
        out["eall"].append(eall / n)
        out["etx_pkt"].append(1000.0 * etx / d if d else NAN)
        out["eall_pkt"].append(1000.0 * eall / d if d else NAN)
    return out


def share_at_max_tp(run_dir, arm):
    """Partea dispozitivelor (toate repetitiile) care termina la 14 dBm, in %."""
    devs = ns3.nodes_by_device(run_dir, arm).values()
    tot = len(devs)
    return 100.0 * sum(float(r["finalTP_dBm"]) >= 14 for r in devs) / tot if tot else NAN


def identical(ra, rb):
    ka = {r["_rep"]: r for r in ra}
    kb = {r["_rep"]: r for r in rb}
    common = set(ka) & set(kb)
    return bool(common) and all(ns3.identical(ka[k], kb[k]) for k in common)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis campanii", description=__doc__.split("\n")[0])
    ap.add_argument("--a", required=True, help="prima campanie (referinta)")
    ap.add_argument("--b", required=True, help="a doua campanie")
    ap.add_argument("--la", default="A")
    ap.add_argument("--lb", default="B")
    a = ap.parse_args(argv)

    A, B = ns3.summaries(a.a), ns3.summaries(a.b)
    arms = sorted(set(A) & set(B))
    print("A = %s  (%s)\nB = %s  (%s)\n" % (a.la, a.a, a.lb, a.b))
    print("%-28s %8s %8s %16s %8s %8s %8s %9s %11s  %s"
          % ("brat", "livr A", "livr B", "dif pp (s)", "Etx A", "Etx B", "dif %",
             "Etx/pkt", "la 14 dBm", "identic"))
    for arm in arms:
        ma, mb = metrics(A[arm]), metrics(B[arm])
        print("%-28s %8.3f %8.3f %+8.3f (%+5.1f) %8.3f %8.3f %+7.1f%% %+8.1f%% %4.1f->%4.1f%%  %s"
              % (arm, mean(ma["der"]), mean(mb["der"]),
                 mean(mb["der"]) - mean(ma["der"]), _n(stats.sigma(mb["der"], ma["der"])),
                 mean(ma["etx"]), mean(mb["etx"]), _n(stats.pct(mean(mb["etx"]), mean(ma["etx"]))),
                 _n(stats.pct(mean(mb["etx_pkt"]), mean(ma["etx_pkt"]))),
                 share_at_max_tp(a.a, arm), share_at_max_tp(a.b, arm),
                 "da" if identical(A[arm], B[arm]) else "nu"))
    only = sorted(set(A) ^ set(B))
    if only:
        print("\nnumai intr-una din campanii: %s" % ", ".join(only))


if __name__ == "__main__":
    main()
