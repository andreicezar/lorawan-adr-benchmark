# -*- coding: utf-8 -*-
"""Umbrirea corelata determinista, geamana Python a celei din ns-3 (scratch/reale/reale.cc,
UmbrireCorelata) si din FLoRa (omnet/flora_reala, LoRaLogNormalShadowing::correlatedSigma).

Algoritmul e cel din CorrelatedShadowingPropagationLossModel (modulul lorawan, Magrin et al.): patratul de
latura D in care sta emitatorul are o harta; valoarea la pozitia receptorului se interpoleaza (kriging, cu
aceeasi matrice K^-1) din cele 4 varfuri ale patratului receptorului. Varfurile sunt sigma * N(0, 1) trase
determinist (SplitMix64 + Box-Muller) din (samanta, patratul emitatorului, varful), deci aceeasi realizare in
cele doua simulatoare si aici, pentru aceleasi pozitii.
"""
import math

_MASCA = (1 << 64) - 1
_KINV = [
    [1.27968707244633, -0.366414485833771, -0.0415206295795327, -0.366414485833771],
    [-0.366414485833771, 1.27968707244633, -0.366414485833771, -0.0415206295795327],
    [-0.0415206295795327, -0.366414485833771, 1.27968707244633, -0.366414485833771],
    [-0.366414485833771, -0.0415206295795327, -0.366414485833771, 1.27968707244633],
]


def splitmix64(x):
    x = (x + 0x9E3779B97F4A7C15) & _MASCA
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & _MASCA
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & _MASCA
    return x ^ (x >> 31)


def normala(samanta, a, b, c, d):
    """N(0, 1) determinista pentru cheia (samanta, a, b, c, d); intregii negativi in complement fata de 2."""
    h = splitmix64(samanta & _MASCA)
    for v in (a, b, c, d):
        h = splitmix64(h ^ (v & _MASCA))
    h2 = splitmix64(h)
    u1 = ((h >> 11) + 0.5) / 9007199254740992.0
    u2 = (h2 >> 11) / 9007199254740992.0
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def _patrat(v, D):
    v = float(v)
    semn = (v > 0) - (v < 0)
    return int(semn * ((abs(v) + D / 2) / D))      # trunchiere spre zero, ca int-ul din C++


def valoare(xa, ya, xb, yb, sigma, D=110.0, samanta=1):
    """Umbrirea (dB, pierdere in plus) a legaturii emitator (xa, ya) -> receptor (xb, yb)."""
    ia, ja = _patrat(xa, D), _patrat(ya, D)
    ib, jb = _patrat(xb, D), _patrat(yb, D)
    xmin, xmax = ib * D - D / 2, ib * D + D / 2
    ymin, ymax = jb * D - D / 2, jb * D + D / 2
    varf = lambda k, l: sigma * normala(samanta, ia, ja, k, l)
    q11, q21, q22, q12 = varf(ib - 1, jb - 1), varf(ib, jb - 1), varf(ib, jb), varf(ib - 1, jb)
    c = [[xmin, xmax, xmax, xmin], [ymin, ymin, ymax, ymax]]
    phi = [0.0, 0.0, 0.0, 0.0]
    for j in range(4):
        dist = math.sqrt((c[0][j] - xb) * (c[0][j] - xb) + (c[1][j] - yb) * (c[1][j] - yb))
        k = math.exp(-dist / D)
        for i in range(4):
            phi[i] += _KINV[i][j] * k
    return q11 * phi[0] + q21 * phi[1] + q22 * phi[2] + q12 * phi[3]
