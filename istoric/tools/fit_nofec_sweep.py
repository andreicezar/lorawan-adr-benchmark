#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fit_nofec_sweep.py — curves from the no-FEC t/eta sweep, and their equations.

Two sweeps, each with the other parameter disabled, so every curve is
attributable to one parameter:

  set A   t swept (eta = 0)     -- t acts only through the integer k it selects
  set B   eta swept (t = 1.0)

For each measured quantity a small family of candidate forms is fitted, ranked
by adjusted R-squared, and then the winner is refitted with one point held out
and asked to predict it.  That held-out check is the whole point: a curve that
interpolates its own fit points proves nothing.

Usage:
    python3 fit_nofec_sweep.py [--run results/run_nofec_sweep_YYYYmmdd_HHMMSS]
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
try:
    from scipy.optimize import curve_fit
    HAVE_SCIPY = True
except ImportError:
    HAVE_SCIPY = False

NS3 = Path.home() / "dev/ns3/ns-3-dev"
R_HIST = 20

# the t used for each arm -> the integer k it selects (PER = k/(R+k) > t)
T_OF_ARM = {"t_k1": 0.03, "t_k2": 0.07, "t_k3": 0.11,
            "t_k4": 0.15, "t_k5": 0.18, "t_k6": 0.21}


def k_selected(t: float, R: int = R_HIST) -> int:
    return next(k for k in range(1, 5 * R) if k / (R + k) > t)


# --- candidate forms -------------------------------------------------------
def f_gamma(x, a, b, c):
    """Unimodal and finite at x=0: rises, peaks at x=1/c, then decays."""
    return a + b * x * np.exp(-c * x)


def f_logquad(x, a, b, c):
    """Downward parabola in ln(x) — a peak on a logarithmic axis."""
    lx = np.log(np.clip(x, 1e-9, None))
    return a + b * lx + c * lx * lx


def f_lin(x, a, b):
    return a + b * x


def f_exp(x, a, b, c):
    return a + b * np.exp(-c * x)


def f_pow(x, a, b, c):
    return a + b * np.power(np.clip(x, 1e-9, None), c)


def f_log(x, a, b):
    return a + b * np.log(np.clip(x, 1e-9, None))


def f_logistic(x, a, b, c, d):
    return a + b / (1.0 + np.exp(-c * (x - d)))


FORMS = [
    ("liniar        y = a + b*x", f_lin, 2, lambda x, y: [y.mean(), 0.0]),
    ("exponential   y = a + b*exp(-c*x)", f_exp, 3,
     lambda x, y: [y.min(), y.max() - y.min(), 0.5]),
    ("putere        y = a + b*x^c", f_pow, 3,
     lambda x, y: [y.min(), y.max() - y.min(), 0.5]),
    ("logaritmic    y = a + b*ln(x)", f_log, 2, lambda x, y: [y.mean(), 1.0]),
    ("logistic      y = a + b/(1+exp(-c(x-d)))", f_logistic, 4,
     lambda x, y: [y.min(), y.max() - y.min(), 1.0, np.median(x)]),
    ("unimodal      y = a + b*x*exp(-c*x)", f_gamma, 3,
     lambda x, y: [y[0], (y.max() - y[0]) * np.e, 1.0]),
    ("parabola-log  y = a + b*ln(x) + c*ln(x)^2", f_logquad, 3,
     lambda x, y: [y.max(), 0.0, -0.1]),
]


def adj_r2(y, yhat, p):
    ss_res = float(((y - yhat) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    if ss_tot == 0:
        return float("nan")
    n = len(y)
    if n - p - 1 <= 0:
        return float("nan")
    return 1 - (ss_res / (n - p - 1)) / (ss_tot / (n - 1))


def fit_all(x, y):
    out = []
    for name, fn, npar, guess in FORMS:
        if len(x) <= npar:
            continue
        try:
            popt, _ = curve_fit(fn, x, y, p0=guess(x, y), maxfev=200000)
            yhat = fn(x, *popt)
            rmse = float(np.sqrt(((y - yhat) ** 2).mean()))
            out.append((adj_r2(y, yhat, npar), rmse, name, fn, popt))
        except Exception:
            continue
    out.sort(key=lambda r: (-(r[0] if r[0] == r[0] else -9e9), r[1]))
    return out


def holdout(x, y, fn, npar, guess, idx):
    """Refit without point idx, predict it."""
    m = np.ones(len(x), bool)
    m[idx] = False
    if m.sum() <= npar:
        return None
    popt, _ = curve_fit(fn, x[m], y[m], p0=guess(x[m], y[m]), maxfev=200000)
    return float(fn(np.array([x[idx]]), *popt)[0])


# --- data ------------------------------------------------------------------
def load(run_dir: Path) -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(str(run_dir / "summaries" / "*.csv"))):
        base = os.path.basename(f)
        if base.endswith("_nodes.csv"):
            continue
        m = re.match(r"(.+)_rep(\d+)\.csv$", base)
        if not m:
            continue
        arm, rep = m.group(1), int(m.group(2))
        try:
            d = pd.read_csv(f)
        except Exception:
            continue
        if d.empty:
            continue
        rows.append(dict(arm=arm, rep=rep,
                         der=float(d.der_extr.iloc[0]) * 100,
                         frames=float(d.mac_sent.iloc[0]),
                         plr=float(d.plr.iloc[0]) * 100))
    return pd.DataFrame(rows)


FLORA_RESULTS = Path.home() / "dev/omnet/flora/simulations/results"


def parse_sca(path: Path) -> dict:
    """Network-server scalars, plus the physical transmission count.

    Delivery comes from the server (LoRa_NS_DER). The frame count must NOT:
    sentPacketsFromNodes there is application level and ignores NbTrans, so it
    is exactly nDevices x nPackets in every run. The radio-level counter on the
    nodes is what carries the repetitions.
    """
    ns = {}
    tx_total = 0.0
    with open(path, errors="ignore") as f:
        for line in f:
            if not line.startswith("scalar "):
                continue
            parts = line.split(None, 3)
            if len(parts) < 4:
                continue
            mod, name, val = parts[1], parts[2], parts[3].strip()
            try:
                v = float(val)
            except ValueError:
                v = None
            if name == "LoRaTransmissionCreated:count" and v is not None:
                tx_total += v
            if "networkServer" in mod and "app" in mod:
                ns[name] = v if v is not None else val
    ns["__tx_physical__"] = tx_total
    return ns


def load_flora(results: Path = FLORA_RESULTS) -> pd.DataFrame:
    """Same shape as load(): arm, rep, der, frames.

    Arm labels are normalised to the ns-3 ones so a FLoRa run and an ns-3 run
    can be reported by identical code.
    """
    rows = []
    for f in sorted(results.glob("nofec_*.sca")):
        name = f.name
        m = re.match(r"nofec_(ref|tsweep|etasweep)-(.+?)-rep(\d+)\.sca$", name)
        if not m:
            continue
        kind, value, rep = m.group(1), m.group(2).strip('"'), int(m.group(3))
        if kind == "ref":
            arm = "base" if value == "adropt" else value
        elif kind == "tsweep":
            arm = "t_k%d" % k_selected(float(value))
        else:
            eta = float(value)
            arm = "base" if eta == 0 else ("eta%g" % eta)
        ns = parse_sca(f)
        der = ns.get("LoRa_NS_DER")
        frames = ns.get("__tx_physical__") or None
        if der is None or frames is None:
            print("  ! sar peste %s (scalari lipsă — rulare neterminată?)" % name)
            continue
        rows.append(dict(arm=arm, rep=rep, der=der * 100, frames=frames))
    return pd.DataFrame(rows)


def report(title, x, y, sd, xlabel, unit, holdout_x):
    print("=" * 74)
    print(title)
    print("=" * 74)
    print("  %-8s %14s %12s" % (xlabel, "măsurat", "±σ"))
    for xi, yi, si in zip(x, y, sd):
        print("  %-8g %14.3f %12.3f" % (xi, yi, si))
    if not HAVE_SCIPY:
        print("\n  (scipy lipsește — nu pot potrivi curbe)")
        return
    fits = fit_all(x, y)
    if not fits:
        print("\n  nicio potrivire reușită")
        return
    print("\n  potriviri, ordonate după R² ajustat:")
    for r2, rmse, name, _, popt in fits:
        print("    %-42s R²aj=%7.4f  RMSE=%9.4f %s" % (name, r2, rmse, unit))
        print("        %s" % ", ".join("%s=%.6g" % (c, v)
                                       for c, v in zip("abcd", popt)))
    # held-out validation on the requested x
    if holdout_x is not None and holdout_x in list(x):
        idx = list(x).index(holdout_x)
        print("\n  validare: se refac potrivirile FĂRĂ %s=%g, apoi îl prezic" %
              (xlabel, holdout_x))
        print("    %-42s %10s %10s %10s" % ("formă", "prezis", "măsurat", "eroare"))
        for r2, rmse, name, fn, _ in fits[:3]:
            spec = next(s for s in FORMS if s[0] == name)
            try:
                pred = holdout(x, y, fn, spec[2], spec[3], idx)
            except Exception:
                pred = None
            if pred is None:
                continue
            err = pred - y[idx]
            print("    %-42s %10.3f %10.3f %+10.3f  (%.2f %%)"
                  % (name, pred, y[idx], err, 100 * abs(err) / max(abs(y[idx]), 1e-9)))
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=str, default=None)
    ap.add_argument("--sim", choices=("ns3", "flora"), default="ns3",
                    help="ns3 citește CSV-urile din results/run_nofec_sweep_*; "
                         "flora citește .sca din simulations/results")
    a = ap.parse_args()
    if a.sim == "flora":
        run_dir = Path(a.run) if a.run else FLORA_RESULTS
        print("FLoRa, din:", run_dir, "\n")
        df = load_flora(run_dir)
        if df.empty:
            raise SystemExit("niciun .sca complet încă")
        return analyse(df)
    if a.run:
        run_dir = Path(a.run)
        if not run_dir.is_absolute():
            run_dir = NS3 / run_dir
    else:
        cands = sorted(glob.glob(str(NS3 / "results/run_nofec_sweep_*")))
        if not cands:
            raise SystemExit("nicio rulare run_nofec_sweep_* găsită")
        run_dir = Path(cands[-1])
    print("rulare:", run_dir, "\n")

    df = load(run_dir)
    if df.empty:
        raise SystemExit("niciun rezultat încă")
    return analyse(df)


def analyse(df):
    g = df.groupby("arm").agg(der=("der", "mean"), der_sd=("der", "std"),
                              frames=("frames", "mean"), frames_sd=("frames", "std"),
                              n=("der", "size")).reset_index()
    print("brațe complete (din 3 repetiții):")
    print(g.to_string(index=False))
    print()

    have = set(g.arm)
    base = g[g.arm == "base"]

    # ---- set A: t, through k ---------------------------------------------
    arms_t = [a_ for a_ in T_OF_ARM if a_ in have]
    if len(arms_t) >= 4:
        ks, der, ders, fr, frs = [], [], [], [], []
        for a_ in sorted(arms_t, key=lambda s: T_OF_ARM[s]):
            r = g[g.arm == a_].iloc[0]
            ks.append(k_selected(T_OF_ARM[a_]))
            der.append(r.der); ders.append(r.der_sd)
            fr.append(r.frames); frs.append(r.frames_sd)
        x = np.array(ks, float)
        if not base.empty:
            print("referință (podea dezactivată): DER %.3f %%, cadre %.0f\n"
                  % (base.der.iloc[0], base.frames.iloc[0]))
        report("SET A — cadre transmise în funcție de k (pragul t)",
               x, np.array(fr), np.array(frs), "k", "cadre", 4.0)
        report("SET A — livrare în funcție de k (pragul t)",
               x, np.array(der), np.array(ders), "k", "pp", 4.0)

    # ---- set B: eta -------------------------------------------------------
    eta_arms = {a_: float(a_[3:]) for a_ in have if a_.startswith("eta")}
    if not base.empty:
        eta_arms["base"] = 0.0
    if len(eta_arms) >= 4:
        items = sorted(eta_arms.items(), key=lambda kv: kv[1])
        x = np.array([v for _, v in items], float)
        der = np.array([g[g.arm == k_].der.iloc[0] for k_, _ in items])
        ders = np.array([g[g.arm == k_].der_sd.iloc[0] for k_, _ in items])
        fr = np.array([g[g.arm == k_].frames.iloc[0] for k_, _ in items])
        frs = np.array([g[g.arm == k_].frames_sd.iloc[0] for k_, _ in items])
        report("SET B — cadre transmise în funcție de η", x, fr, frs, "η", "cadre", 2.0)
        report("SET B — livrare în funcție de η", x, der, ders, "η", "pp", 2.0)

    if "adrttn" in have:
        r = g[g.arm == "adrttn"].iloc[0]
        print("linia de referință ADR-TTN: DER %.3f %%, cadre %.0f" % (r.der, r.frames))


if __name__ == "__main__":
    main()
