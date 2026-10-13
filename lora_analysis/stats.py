# -*- coding: utf-8 -*-
"""Statistica tuturor comparatiilor, intr-un singur loc.

  sigma(a, b)    diferenta mediilor in erori standard: (m_a - m_b) / (s_p * sqrt(2 / n)), cu
                 s_p = sqrt((s_a^2 + s_b^2) / 2) si n = cel mai mic numar de repetitii
  step(A, B)     un pas intre doua brate date ca liste de repetitii: livrare (pp), sigma, cadre (%),
                 energie (%) si daca repetitiile au aceeasi livrare
  verdict(a, b)  regula celor doua simulatoare: semnificativ = |sigma| >= 3; un rezultat se reproduce
                 daca e semnificativ in ambele simulatoare, cu acelasi semn
  curve, cross   curba medie pe SNR si primul SNR la care livrarea medie atinge tinta (DER < 0,01)
  ci99           media si semilatimea intervalului de incredere Student de 99 %

Mediile si abaterile folosesc modulul statistics, care aduna exact: rezultatul nu depinde de ordinea
in care se citesc repetitiile.
"""
import math
import statistics as st

SIG = 3.0

# verdictul in cuvinte: in rapoartele de pasi (tools/p2_steps.py, ADROPT_HISTORY.md) si in textele
# documentelor (articol_2/date_ue.py, prezentari)
VERDICT_RAPORT = {"reproduce": "**se reproduce**", "opuse": "**semne opuse**",
                  "nesemnificativ": "nesemnificativ în ambele", "ns3": "semnificativ doar în ns-3",
                  "flora": "semnificativ doar în FLoRa", None: "incomplet"}
VERDICT_TEXT = {"reproduce": "se reproduce", "opuse": "semne opuse",
                "nesemnificativ": "nesemnificativ în ambele", "ns3": "numai în ns-3",
                "flora": "numai în FLoRa", None: "incomplet"}


def _ok(x):
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def mean(xs):
    """Media valorilor date, fara None si NaN; None daca nu ramane nimic."""
    v = [x for x in xs if _ok(x)]
    return st.mean(v) if v else None


def sd(xs):
    """Abaterea standard (n - 1), fara None si NaN; None sub doua valori."""
    v = [x for x in xs if _ok(x)]
    return st.stdev(v) if len(v) > 1 else None


def pct(a, b):
    """(a - b) / b in procente; None daca lipseste vreuna sau b e zero."""
    if not _ok(a) or not _ok(b) or not b:
        return None
    return 100.0 * (a - b) / b


def sigma(xa, xb):
    """Diferenta mediilor lui xa si xb in erori standard; None sub doua repetitii pe brat. Doua brate
    fara nicio variatie dau 0 daca mediile sunt egale, altfel +/- infinit."""
    xa, xb = list(xa), list(xb)
    if len(xa) < 2 or len(xb) < 2:
        return None
    sp = ((st.stdev(xa) ** 2 + st.stdev(xb) ** 2) / 2.0) ** 0.5
    se = sp * (2.0 / min(len(xa), len(xb))) ** 0.5
    d = st.mean(xa) - st.mean(xb)
    if not se:
        return 0.0 if d == 0 else math.copysign(math.inf, d)
    return d / se


def energy(r):
    """Energia pe dispozitiv a unei repetitii: e_fl (ns-3, cu curentii FLoRa) sau e_ed (FLoRa)."""
    e = r.get("e_fl")
    return r.get("e_ed") if e is None else e


def step(A, B):
    """Bratul A fata de bratul B. A si B sunt liste de repetitii, dictionare cu "der" (livrarea, %),
    "tx" (cadrele fizice) si energia (energy). Intoarce {"d": diferenta livrarii in pp, "s": sigma,
    "tx": diferenta cadrelor in %, "e": diferenta energiei in %, "ident": repetitiile au aceeasi
    livrare}, sau None daca vreun brat are sub doua repetitii."""
    if not A or not B or len(A) < 2 or len(B) < 2:
        return None
    xa, xb = [r["der"] for r in A], [r["der"] for r in B]
    return {"d": st.mean(xa) - st.mean(xb), "s": sigma(xa, xb),
            "tx": pct(mean(r.get("tx") for r in A), mean(r.get("tx") for r in B)),
            "e": pct(mean(energy(r) for r in A), mean(energy(r) for r in B)),
            "ident": all(abs(x - y) < 1e-12 for x, y in zip(xa, xb))}


def _ds(x):
    return (x["d"], x["s"]) if isinstance(x, dict) else (x[0], x[1])


def verdict(a, b):
    """Regula celor doua simulatoare pentru un pas masurat in ns-3 (a) si in FLoRa (b), fiecare un
    rezultat al lui step() sau un tuplu (diferenta, sigma, ...). Intoarce "reproduce" (semnificativ
    in ambele, acelasi semn), "opuse", "nesemnificativ" (in niciunul), "ns3" / "flora" (semnificativ
    numai acolo) sau None daca lipseste vreun pas. In cuvinte: VERDICT_RAPORT, VERDICT_TEXT."""
    if a is None or b is None:
        return None
    (da, sa), (db, sb) = _ds(a), _ds(b)
    A, B = abs(sa) >= SIG, abs(sb) >= SIG
    if A and B:
        return "reproduce" if (da > 0) == (db > 0) else "opuse"
    if not A and not B:
        return "nesemnificativ"
    return "ns3" if A else "flora"


def curve(points):
    """[(x, media valorilor)] ordonat dupa x, din {x: [valori]}."""
    return sorted((x, st.mean(v)) for x, v in points.items())


def cross(curve, target=0.99):
    """Primul x, crescator, la care media atinge tinta (pragul DER < 0,01 la 0,99); None altfel."""
    return next((x for x, y in curve if y >= target), None)


# Student, 99 % bilateral, dupa gradele de libertate (rezerva daca lipseste scipy)
_T99 = {1: 63.657, 2: 9.925, 3: 5.841, 4: 4.604, 5: 4.032, 6: 3.707, 7: 3.499, 8: 3.355, 9: 3.250}


def _t_crit(n):
    if n < 2:
        return float("nan")
    try:
        from scipy.stats import t
        return float(t.ppf(0.995, n - 1))
    except Exception:
        return _T99.get(n - 1, 3.0)


def ci99(values):
    """(media, semilatimea intervalului Student de 99 %) peste repetitii; semilatimea e 0 sub doua."""
    import pandas as pd
    x = pd.to_numeric(values, errors="coerce").dropna().to_numpy(dtype=float)
    n = len(x)
    if n == 0:
        return math.nan, 0.0
    if n == 1:
        return float(x[0]), 0.0
    return float(x.mean()), _t_crit(n) * x.std(ddof=1) / math.sqrt(n)
