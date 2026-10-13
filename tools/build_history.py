# -*- coding: utf-8 -*-
"""Genereaza ADROPT_HISTORY.md: fiecare scenariu, fiecare rezultat, ce avem si ce nu.

Folosire:  cd ~/dev && python3 tools/build_history.py
Tabelele se calculeaza la fiecare rulare din datele brute (tools/history_data.py), deci
cifrele nu se scriu de mana. Textul explicativ sta aici, langa tabelele pe care le comenteaza.
Corecturile se fac in acest fisier, niciodata in ADROPT_HISTORY.md.

Conventii:
  cadre   = transmisii FIZICE (ns-3: suma sentPackets din _nodes.csv; FLoRa: suma numSent
            din LoRaNic.mac). NU mac_sent, care in ns-3 pierde repetitiile 3..NbTrans.
  energie = J per dispozitiv; ns-3 recalculat cu tabelul de curenti FLoRa (comparabil relativ,
            nu absolut: nivelurile difera ~7x intre simulatoare).
  sigma   = diferenta mediilor / (s_pooled * sqrt(2/n)), n = 3 repetitii.
  verdict = semnificativ inseamna |sigma| >= 3.
"""
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import history_data as hd  # noqa: E402

OUT = "/home/andrei/dev/ADROPT_HISTORY.md"
SIG = 3.0

NS3 = hd.ns3_all()
FLO = hd.flora_all()


# ------------------------------------------------------------------ utilitare
def ro(x, d=2, sign=False):
    if x is None:
        return "—"
    s = ("%+.*f" if sign else "%.*f") % (d, x)
    return s.replace(".", ",").replace("-", "−")


def thousands(x):
    if x is None:
        return "—"
    return "{:,.0f}".format(x).replace(",", ".")


def ns3(camp, arm):
    c = NS3.get(camp)
    if not c or arm not in c["arms"]:
        return None
    return c["arms"][arm]


def flo(arm):
    return FLO.get(arm)


def m(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]
    return st.mean(v) if v else None


def sd(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]
    return st.stdev(v) if len(v) > 1 else None


def energy(rows, sim):
    return m(rows, "e_fl" if sim == "ns3" else "e_ed")


def sigma(a, b, k="der"):
    xa = [r[k] for r in a]
    xb = [r[k] for r in b]
    sp = ((st.stdev(xa) ** 2 + st.stdev(xb) ** 2) / 2.0) ** 0.5
    se = sp * (2.0 / min(len(xa), len(xb))) ** 0.5
    if se == 0:
        return 0.0 if st.mean(xa) == st.mean(xb) else float("inf")
    return (st.mean(xa) - st.mean(xb)) / se


def pct(a, b):
    if a is None or b is None or not b:
        return None
    return 100.0 * (a - b) / b


def step(A, B, sim):
    if not A or not B:
        return None
    d = m(A, "der") - m(B, "der")
    return {"d": d, "s": sigma(A, B), "tx": pct(m(A, "tx"), m(B, "tx")),
            "e": pct(energy(A, sim), energy(B, sim)),
            "ident": all(abs(x["der"] - y["der"]) < 1e-12 for x, y in zip(A, B))}


def verdict(sn, sf):
    if sn is None and sf is None:
        return "—"
    if sf is None:
        return "doar ns-3"
    if sn is None:
        return "doar FLoRa"
    if sn["ident"] and sf["ident"]:
        return "identic bit cu bit în ambele"
    a, b = abs(sn["s"]) >= SIG, abs(sf["s"]) >= SIG
    if a and b:
        return "**se reproduce**" if (sn["d"] > 0) == (sf["d"] > 0) else "**semne opuse**"
    if not a and not b:
        return "nesemnificativ în ambele"
    return "semnificativ doar în " + ("ns-3" if a else "FLoRa")


def cell_step(s):
    if s is None:
        return "—", "—", "—"
    if s["ident"]:
        return "identic", ro(s["tx"], 1, True) + "%", ro(s["e"], 1, True) + "%" if s["e"] is not None else "—"
    return ("%s (%s σ)" % (ro(s["d"], 2, True), ro(s["s"], 1, True)),
            ro(s["tx"], 1, True) + "%" if s["tx"] is not None else "—",
            ro(s["e"], 1, True) + "%" if s["e"] is not None else "—")


# ------------------------------------------------------------------ tabele
def arms_table(spec, extra_cols=()):
    """spec: [(eticheta, (camp, arm) | None, flora_arm | None)]."""
    h = ("| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | "
         "FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |")
    out = [h, "|" + "---|" * 9]
    for lbl, n, f in spec:
        N = ns3(*n) if n else None
        F = flo(f) if f else None
        row = [lbl]
        for rows, sim in ((N, "ns3"), (F, "flo")):
            if rows:
                row += ["%s ± %s" % (ro(m(rows, "der"), 3), ro(sd(rows, "der"), 2)),
                        thousands(m(rows, "tx")), ro(m(rows, "nb"), 2), ro(energy(rows, sim), 2)]
            else:
                row += ["nerulat"] + ["—"] * 3
        out.append("| " + " | ".join(row) + " |")
    return "\n".join(out)


def steps_table(spec):
    """spec: [(eticheta, (campA, armA), (campB, armB), floraA, floraB)] (oricare poate fi None)."""
    out = ["| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | "
           "FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |", "|" + "---|" * 8]
    for lbl, na, nb, fa, fb in spec:
        sn = step(ns3(*na), ns3(*nb), "ns3") if na and nb else None
        sf = step(flo(fa), flo(fb), "flo") if fa and fb else None
        out.append("| " + " | ".join([lbl, *cell_step(sn), *cell_step(sf), verdict(sn, sf)]) + " |")
    return "\n".join(out)


def ns3_only_table(spec, cols=("der", "tx", "nb", "sf", "e_fl")):
    names = {"der": "livrare %", "tx": "cadre", "nb": "NbTrans", "sf": "SF", "e_fl": "E J/ED",
             "cmds": "comenzi/ED", "at14": "% la 14 dBm", "mac_sent": "mac_sent"}
    out = ["| Braț | " + " | ".join(names[c] for c in cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for lbl, n in spec:
        rows = ns3(*n)
        if not rows:
            out.append("| %s | " % lbl + " | ".join(["nerulat"] + ["—"] * (len(cols) - 1)) + " |")
            continue
        cells = []
        for c in cols:
            if c == "der":
                cells.append("%s ± %s" % (ro(m(rows, "der"), 3), ro(sd(rows, "der"), 2)))
            elif c in ("tx", "mac_sent"):
                cells.append(thousands(m(rows, c)))
            else:
                cells.append(ro(m(rows, c), 2))
        out.append("| %s | " % lbl + " | ".join(cells) + " |")
    return "\n".join(out)


def ns3_steps_table(spec):
    out = ["| Comparație (ns-3) | Δ livrare pp (σ) | Δ cadre | Δ energie |", "|---|---|---|---|"]
    for lbl, a, b in spec:
        s = step(ns3(*a), ns3(*b), "ns3")
        out.append("| %s | %s | %s | %s |" % ((lbl,) + cell_step(s)))
    return "\n".join(out)


def regression_line(camp_a, camp_b, arms):
    same, diff = 0, []
    for a in arms:
        A, B = ns3(camp_a, a), ns3(camp_b, a)
        if not A or not B:
            continue
        if all(abs(x["der"] - y["der"]) < 1e-9 and x.get("tx") == y.get("tx") for x, y in zip(A, B)):
            same += 1
        else:
            diff.append(a)
    return same, diff


# ------------------------------------------------------------------ scriere
if __name__ == "__main__":
    import history_text as ht  # textul, separat de masinaria de tabele
    doc = ht.build(sys.modules[__name__])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(doc)
    print("scris %s (%d linii, %d cuvinte)" % (OUT, doc.count("\n"), len(doc.split())))
