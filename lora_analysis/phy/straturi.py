# -*- coding: utf-8 -*-
"""Articolul 1 pe straturile FLoRa (2026-10-15): BASE / COLLISION / CAPTURE pe variantele din
scripturi/tools/flora_straturi/ruleaza_articol1.sh, fata de FLoRa-ul articolului (fork-ul nostru vechi,
rularile din 2026-07-20) si de ns-3 (aceleasi rulari ca in articol_1/build_article1_rev1_figs.py).

    python3 -m lora_analysis phy_straturi [--dir DIR] [--out OUT]

Citeste DIR/<varianta>/<scenariu>/LogDistance/detailed.csv, scrise de analizorul PHY FLoRa
(python3 -m lora_analysis phy --sim flora, pasul 2 din analizeaza_articol1.sh), deci DER-ul si
rezultatele (BOTH_OK, ED1_WIN, ...) au exact definitiile din articol. Pentru ns-3, DER-ul vine din
phy_compara si rezultatele din incarcatoarele lui phy_rezultate. Scrie in OUT:
  comparatie.txt           pe scenariu: celulele, DER-ul mediu si rezultatele fiecarei surse, apoi
                           celulele in care difera perechile de surse (straturi vecine, fata de
                           articol, fata de ns-3), cu primele celule diferite
  celule_<scenariu>.csv    fiecare celula, cu DER-ul (si rezultatul) fiecarei surse
  rezultate_<scenariu>.png COLLISION si CAPTURE: ponderea rezultatelor, pe surse
  base_der.png             BASE: DER-ul fiecarei surse, medie pe cele 13 TP, distanta x SF; titlul spune
                           cate celule difera de ns-3
  collision_scara.png      COLLISION: rezultatul in functie de dRSSI, pe surse (ca figura 3)
"""
from __future__ import annotations

import argparse
import contextlib
import io
from pathlib import Path

import numpy as np
import pandas as pd

from .compara import load_ns3_base, load_ns3_collision, load_ns3_capture, _normalise_der

DEV = Path.home() / "dev"
AN = DEV / "rezultate/analize/flora_straturi/articol1"
NS3 = DEV / "rezultate/ns3/results"
FL = DEV / "rezultate/analize/flora"
# rularile articolului 1
NS3_RUN = {"base": NS3 / "run_base_20260720_225349",
           "collision": NS3 / "run_2ed_collision_20260720_225606",
           "capture": NS3 / "run_capture_full_20260720_225615"}
FL_RUN = {"base": FL / "json_20260720_225704_omnetpp-scenario-base_1581",
          "collision": FL / "json_20260720_225704_omnetpp-scenario-collision_6900",
          "capture": FL / "json_20260720_225704_omnetpp-scenario-capture_1042"}
ED2 = {"distance": 3000, "sf": 12, "tp": 14}

SURSE = [  # (cheie, eticheta), in ordinea tabelelor
    ("ns3", "ns-3 (articolul 1)"),
    ("articol", "FLoRa, articolul 1 (fork-ul vechi)"),
    ("flora132", "FLoRa 1.3.2"),
    ("aflora_original", "AFLoRa original"),
    ("flora132_aflora", "FLoRa 1.3.2 + AFLoRa"),
    ("flora132_aflora_noi", "FLoRa 1.3.2 + AFLoRa + corecțiile noastre"),
]
ETICHETA = dict(SURSE)
VARIANTE = [k for k, _ in SURSE if k not in ("ns3", "articol")]
PERECHI = [  # (a, b, ce arata)
    ("flora132", "flora132_aflora", "efectul AFLoRa"),
    ("flora132_aflora", "flora132_aflora_noi", "efectul corecțiilor noastre"),
    ("aflora_original", "flora132_aflora", "AFLoRa original față de portarea lui"),
    ("articol", "flora132", "fork-ul vechi față de FLoRa 1.3.2"),
    ("articol", "flora132_aflora_noi", "fork-ul vechi față de baza nouă cu corecțiile"),
] + [(k, "ns3", "față de ns-3") for k, _ in SURSE if k != "ns3"]
CHEI = {"base": ["distance", "sf", "tp"], "collision": ["d1", "sf", "tp"], "capture": ["d1", "sf1", "tp1"]}
REZULTATE = ["BOTH_OK", "ED1_WIN", "ED2_WIN", "COLLISION", "BOTH_LOST", "PARTIAL"]
NIVEL = {"BOTH_OK": 2, "ED1_WIN": 1, "PARTIAL": 0.5, "COLLISION": 0, "BOTH_LOST": 0, "ED2_WIN": -1}
CULORI = {"ns3": "#1f4e79", "articol": "#c0504d", "flora132": "#7f7f7f", "aflora_original": "#9467bd",
          "flora132_aflora": "#2ca02c", "flora132_aflora_noi": "#ff7f0e"}


def _quiet(f, *a, **k):
    """Incarcatoarele ns-3 scriu mult pe stdout; aici conteaza doar tabelul."""
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def _flora(folder: Path, scenariu: str) -> pd.DataFrame | None:
    p = folder / "LogDistance" / "detailed.csv"
    if not p.exists():
        return None
    df = pd.read_csv(p)
    df["der"] = _normalise_der(df["der"])
    cols = CHEI[scenariu] + ["der"] + (["outcome"] if "outcome" in df else []) \
        + (["delta_rssi"] if "delta_rssi" in df else [])
    return df[cols].drop_duplicates(subset=CHEI[scenariu], keep="first")


def _ns3(scenariu: str) -> pd.DataFrame | None:
    run = NS3_RUN[scenariu]
    if not run.exists():
        return None
    der = {"base": load_ns3_base, "collision": load_ns3_collision, "capture": load_ns3_capture}[scenariu](run)
    der = der[CHEI[scenariu] + ["der"]]
    if scenariu == "base":
        return der
    if scenariu == "collision":
        from .loaders.collision_loader import CollisionLoader
        rez = _quiet(lambda: CollisionLoader(run).load())
    else:
        from .loaders.capture_loader import CaptureLoader
        rez = _quiet(lambda: CaptureLoader(run).load(ED2))
    rez = rez[CHEI[scenariu] + ["outcome"]].drop_duplicates(subset=CHEI[scenariu], keep="first")
    return der.drop_duplicates(subset=CHEI[scenariu], keep="first").merge(rez, on=CHEI[scenariu], how="left")


def incarca(dir_: Path, scenariu: str) -> dict[str, pd.DataFrame]:
    """{cheia sursei: tabel cu cheile scenariului, der si (daca exista) outcome} pentru sursele
    care au rezultate."""
    surse = {}
    ns3 = _ns3(scenariu)
    if ns3 is not None:
        surse["ns3"] = ns3
    art = _flora(FL_RUN[scenariu], scenariu)
    if art is not None:
        surse["articol"] = art
    for v in VARIANTE:
        df = _flora(dir_ / v / scenariu, scenariu)
        if df is not None:
            surse[v] = df
    for df in surse.values():
        for k in CHEI[scenariu]:
            df[k] = pd.to_numeric(df[k], errors="coerce")
    return surse


def tabel_celule(surse: dict[str, pd.DataFrame], scenariu: str) -> pd.DataFrame:
    """O linie pe celula, coloanele der__<sursa> si outcome__<sursa>."""
    chei = CHEI[scenariu]
    out = None
    for k, df in surse.items():
        d = df.rename(columns={"der": f"der__{k}", "outcome": f"outcome__{k}", "delta_rssi": f"drssi__{k}"})
        out = d if out is None else out.merge(d, on=chei, how="outer")
    drssi = [c for c in out.columns if c.startswith("drssi__")]
    if drssi:   # dRSSI prezis e acelasi in toate sursele FLoRa (aceeasi pierdere pe drum)
        out["delta_rssi"] = out[drssi].bfill(axis=1).iloc[:, 0]
        out = out.drop(columns=drssi)
    return out.sort_values(chei).reset_index(drop=True)


def compara_pereche(t: pd.DataFrame, a: str, b: str, chei: list[str], max_linii: int = 25) -> list[str]:
    ca, cb = f"der__{a}", f"der__{b}"
    if ca not in t or cb not in t:
        return []
    m = t.dropna(subset=[ca, cb])
    d = (m[cb] - m[ca]).abs()
    dif = m[d > 1e-9]
    oa, ob = f"outcome__{a}", f"outcome__{b}"
    rez = ""
    dif_rez = pd.DataFrame()
    if oa in m and ob in m:
        mm = m.dropna(subset=[oa, ob])
        dif_rez = mm[mm[oa] != mm[ob]]
        rez = f"; rezultat diferit în {len(dif_rez)} / {len(mm)}"
    linii = [f"  {ETICHETA[a]} -> {ETICHETA[b]}: DER diferit în {len(dif)} / {len(m)} celule"
             f" (|ΔDER| maxim {d.max() if len(d) else float('nan'):.4f}){rez}"]
    arata = dif if len(dif) >= len(dif_rez) else m.loc[dif_rez.index]
    for _, r in arata.head(max_linii).iterrows():
        cheie = ", ".join(f"{k} = {r[k]:g}" for k in chei)
        s = f"      {cheie}: DER {r[ca]:.3f} -> {r[cb]:.3f}"
        if oa in m and ob in m:
            s += f", {r.get(oa)} -> {r.get(ob)}"
        linii.append(s)
    if max_linii and len(arata) > max_linii:
        linii.append(f"      ... încă {len(arata) - max_linii}")
    return linii


def raport_scenariu(t: pd.DataFrame, surse: dict, scenariu: str) -> list[str]:
    chei = CHEI[scenariu]
    linii = [f"== {scenariu.upper()} ({len(t)} celule) ==",
             f"  {'sursa':44s} {'celule':>7s} {'DER medie':>10s}"]
    for k, _ in SURSE:
        if k in surse:
            linii.append(f"  {ETICHETA[k]:44s} {surse[k]['der'].notna().sum():7d} {surse[k]['der'].mean():10.4f}")
    if scenariu != "base":
        linii += ["", "  Rezultatele (numărul de configurații):",
                  "  " + f"{'':44s}" + "".join(f"{r:>10s}" for r in REZULTATE)]
        for k, _ in SURSE:
            if k in surse and "outcome" in surse[k]:
                vc = surse[k]["outcome"].value_counts()
                linii.append("  " + f"{ETICHETA[k]:44s}" + "".join(f"{int(vc.get(r, 0)):10d}" for r in REZULTATE))
    linii += ["", "  Perechi (celulele diferite le arată doar perechile de straturi; cele față de ns-3"
                  " sunt în celule_<scenariu>.csv):"]
    for a, b, ce in PERECHI:
        if a in surse and b in surse:
            p = compara_pereche(t, a, b, chei, max_linii=0 if b == "ns3" else 25)
            if p:
                p[0] += f"   [{ce}]"
                linii += p
    return linii + [""]


# ---------------------------------------------------------------------------------------- figuri
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "figure.dpi": 150, "savefig.dpi": 200,
                         "savefig.bbox": "tight"})
    return plt


def figura_rezultate(surse: dict, scenariu: str, out: Path) -> Path | None:
    plt = _plt()
    chei = [k for k, _ in SURSE if k in surse and "outcome" in surse[k]]
    if not chei:
        return None
    rez = [r for r in REZULTATE if any((surse[k]["outcome"] == r).any() for k in chei)]
    fig, ax = plt.subplots(figsize=(7.5, 0.5 + 0.32 * len(rez) * len(chei)))
    h = 0.8 / len(chei)
    y0 = np.arange(len(rez))[::-1]
    for i, k in enumerate(chei):
        n = surse[k]["outcome"].notna().sum()
        vals = [100.0 * (surse[k]["outcome"] == r).sum() / n for r in rez]
        cnt = [int((surse[k]["outcome"] == r).sum()) for r in rez]
        y = y0 + 0.4 - h * (i + 0.5)
        ax.barh(y, vals, h * 0.92, color=CULORI[k], label=ETICHETA[k])
        for yy, v, c in zip(y, vals, cnt):
            ax.text(v + 1, yy, f"{c} ({v:.1f} %)", va="center", fontsize=7, color=CULORI[k])
    ax.set_yticks(y0, rez)
    ax.set_xlim(0, 125)
    ax.set_xlabel("Ponderea configurațiilor (%)")
    ax.set_title(f"{scenariu.upper()}: rezultatele pe surse")
    ax.grid(axis="x", alpha=0.25)
    ax.legend(loc="lower right", fontsize=7, framealpha=0.95)
    p = out / f"rezultate_{scenariu}.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def figura_base(t: pd.DataFrame, surse: dict, out: Path) -> Path | None:
    """DER-ul fiecarei surse (medie pe cele 13 TP), distanta x SF; titlul spune cate celule difera de
    ns-3. O harta a diferentelor ar fi alba cand sursele coincid, deci se deseneaza DER-ul insusi."""
    plt = _plt()
    chei = [k for k, _ in SURSE if k in surse]
    if not chei:
        return None
    D = sorted(t["distance"].dropna().unique())
    SF = sorted(t["sf"].dropna().unique())
    fig, axes = plt.subplots(len(chei), 1, figsize=(10.5, 1.55 * len(chei) + 0.6), sharex=True, squeeze=False)
    im = None
    for ax, k in zip(axes[:, 0], chei):
        mat = (t.assign(d=100 * t[f"der__{k}"])
                .pivot_table(index="distance", columns="sf", values="d", aggfunc="mean")
                .reindex(index=D, columns=SF))
        m = mat.values.T
        im = ax.imshow(m, cmap="viridis", vmin=0, vmax=100, aspect="auto")
        ax.set_yticks(range(len(SF)), [f"SF{int(s)}" for s in SF], fontsize=7)
        if k == "ns3":
            titlu = f"{ETICHETA[k]}: referința"
        elif "der__ns3" in t:
            n = int(((t[f"der__{k}"] - t["der__ns3"]).abs() > 1e-9).sum())
            titlu = f"{ETICHETA[k]}: {n} / {len(t)} celule diferă de ns-3"
        else:
            titlu = ETICHETA[k]
        ax.set_title(titlu, fontsize=8.5)
        # valorile doar in zona de trecere (unele TP ajung, altele nu)
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                if np.isfinite(m[i, j]) and 0.5 < m[i, j] < 99.5:
                    ax.text(j, i, f"{m[i, j]:.0f}", ha="center", va="center", fontsize=5.5,
                            color="white" if m[i, j] < 50 else "black")
    axes[-1, 0].set_xticks(range(len(D)), [f"{d / 1000:g}" for d in D], fontsize=7)
    axes[-1, 0].set_xlabel("Distanța (km)")
    cb = fig.colorbar(im, ax=axes[:, 0], fraction=0.02, pad=0.01)
    cb.set_label("DER medie pe cele 13 TP (%)", fontsize=7.5)
    p = out / "base_der.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def figura_scara(t: pd.DataFrame, surse: dict, out: Path) -> Path | None:
    plt = _plt()
    if "delta_rssi" not in t:
        return None
    chei = [k for k, _ in SURSE if k in surse and f"outcome__{k}" in t]
    if not chei:
        return None
    m = t.sort_values("delta_rssi")
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for i, k in enumerate(chei):
        y = [NIVEL.get(o, np.nan) for o in m[f"outcome__{k}"]]
        ax.plot(m["delta_rssi"], np.array(y) + 0.06 * (i - (len(chei) - 1) / 2), "o-", ms=4, lw=1.2,
                color=CULORI[k], label=ETICHETA[k])
    ax.set_yticks([-1, 0, 0.5, 1, 2], ["ED2_WIN", "BOTH_LOST /\nCOLLISION", "PARTIAL", "ED1_WIN", "BOTH_OK"])
    ax.set_xlabel("ΔRSSI = RSSI(ED1) − RSSI(ED2) (dB); ED2 fix la 3000 m, SF12, 14 dBm")
    ax.invert_xaxis()
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7, loc="best")
    ax.set_title("COLLISION: rezultatul pe ΔRSSI, pe surse")
    p = out / "collision_scara.png"
    fig.savefig(p)
    plt.close(fig)
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis phy_straturi",
                                 description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=AN,
                    help="analizele variantelor, <dir>/<varianta>/<scenariu>/LogDistance/detailed.csv "
                         "(implicit %(default)s)")
    ap.add_argument("--out", type=Path, default=None, help="iesirea (implicit <dir>/comparatie)")
    ap.add_argument("--scenarii", nargs="+", default=["base", "collision", "capture"],
                    choices=["base", "collision", "capture"])
    a = ap.parse_args(argv)
    out = a.out or a.dir / "comparatie"
    out.mkdir(parents=True, exist_ok=True)
    linii = [f"Articolul 1 pe straturile FLoRa: {a.dir}",
             "Referințe: ns-3 și FLoRa din rularile articolului 1 (2026-07-20).", ""]
    for s in a.scenarii:
        surse = incarca(a.dir, s)
        lipsa = [ETICHETA[v] for v in VARIANTE if v not in surse]
        if not any(v in surse for v in VARIANTE):
            linii += [f"== {s.upper()} == nicio variantă analizată în {a.dir} "
                      "(analizeaza_articol1.sh, pașii 1 și 2)", ""]
            continue
        t = tabel_celule(surse, s)
        t.to_csv(out / f"celule_{s}.csv", index=False)
        linii += raport_scenariu(t, surse, s)
        if lipsa:
            linii.insert(len(linii) - 1, f"  (fără rezultate: {', '.join(lipsa)})")
        figs = [figura_base(t, surse, out)] if s == "base" else [figura_rezultate(surse, s, out)]
        if s == "collision":
            figs.append(figura_scara(t, surse, out))
        for f in figs:
            if f is not None:
                print("scris", f)
    text = "\n".join(linii)
    print(text)
    (out / "comparatie.txt").write_text(text + "\n", encoding="utf-8")
    print("scris", out / "comparatie.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
