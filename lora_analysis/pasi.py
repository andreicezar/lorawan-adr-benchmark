# -*- coding: utf-8 -*-
"""Lantul de corectii al ADRopt, pas cu pas, in ambele simulatoare, cu si fara FEC (cadenta noua,
2026-10-01): standard -> ADRopt -> + marja eta 8 -> + pragul t 0,05.

  python3 -m lora_analysis pasi --ns3 <folderele run_dense1k_* | run_holdout_*> --flora <folder cu .sca>
                                [--set p2p3|p5|putere|verificare_putere|permax]

  p2p3               (implicit) P2, celula densa, sau P3, topologia de verificare (etichetele <brat>_fec<b>
                     se recunosc singure)
  p5                 (2026-10-02) limita ciclului de 1% in cautarea ADRopt (bratele _dc), pe topologia de
                     verificare, fata de bratele P3 (aceleasi setari)
  putere             (P6, 2026-10-05) bratele cu control de putere (regula articolului), cu FEC, fata de P2
  verificare_putere  (2026-10-05) controlul de putere pe topologia de verificare, fata de P3 / P5
  permax             (2026-10-05) pragul la PERmax 0,25 fata de 0,01, fara FEC, celula densa
Comenzile complete sunt in tools/ruleaza_*.sh. sigma, pasul si verdictul: lora_analysis.stats (diferenta
mediilor / (s_pooled · √(2/n)); semnificativ = |sigma| >= 3; se reproduce = semnificativ in ambele, acelasi
semn). Rularile: lora_analysis.ns3.arms si lora_analysis.flora.arms. cadre = transmisii fizice (ns-3 Σ
sentPackets din _nodes.csv, FLoRa Σ numSent).
"""
import argparse
import statistics as st

from . import flora, ns3, stats

STEPS = [  # (eticheta, brat A, brat B) — sufixul _nofec se adauga fara FEC
    ("ADRopt față de standard", "adropt", "adrttn"),
    ("+ marja η = 8", "adropt_eta8", "adropt"),
    ("+ pragul t = 0,05 (după marjă)", "adropt_eta8_t0.05", "adropt_eta8"),
    ("corecțiile față de ADRopt", "adropt_eta8_t0.05", "adropt"),
    ("corectat față de standard", "adropt_eta8_t0.05", "adrttn"),
]
ARMS = ["adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05"]
# topologia de verificare: numele bratelor din run_holdout.sh / gen_holdout_nou_inis.py
HO = {"adrttn": "adrttn", "adropt": "stock", "adropt_eta8": "eta8", "adropt_eta8_t0.05": "eta8_t0.05"}
# P5: bratele cu limita ciclului de 1% (_dc) fata de bratele P3, numai topologia de verificare
STEPS_P5 = [
    ("limita 1% pe ADRopt", "stock_dc", "stock"),
    ("limita 1% pe ADRopt + η 8", "eta8_dc", "eta8"),
    ("limita 1% pe setul complet (η 8 + t 0,05)", "eta8_t0.05_dc", "eta8_t0.05"),
    ("+ η 8, cu limita", "eta8_dc", "stock_dc"),
    ("ADRopt cu limita față de standard", "stock_dc", "adrttn"),
    ("set complet cu limita față de standard", "eta8_t0.05_dc", "adrttn"),
]
ARMS_P5 = ["adrttn", "stock", "stock_dc", "eta8", "eta8_dc", "eta8_t0.05", "eta8_t0.05_dc"]
# P6 (2026-10-05): bratele cu control de putere (regula de putere a articolului), numai cu FEC,
# fata de bratele P2 fara putere din aceleasi conditii (celula densa, 1000 de dispozitive)
STEPS_PUTERE = [
    ("+ putere (față de ADRopt)", "adropt_pow", "adropt"),
    ("+ putere cu gardă (față de ADRopt)", "adropt_powguard_r0.3", "adropt"),
    ("garda (față de putere fără gardă)", "adropt_powguard_r0.3", "adropt_pow"),
    ("+ putere cu gardă, după marjă + prag", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05"),
    ("marjă + prag + putere cu gardă față de standard", "adropt_eta8_t0.05_powguard", "adrttn"),
]
ARMS_PUTERE = ["adrttn", "adropt", "adropt_pow", "adropt_powguard_r0.3", "adropt_eta8_t0.05",
               "adropt_eta8_t0.05_powguard"]
# 2026-10-05: controlul de putere pe topologia de verificare (regula articolului), peste eta 8 +
# t 0,05 cu limita (P5), cu si fara FEC; standardul vine din P3. Nume ca la P5: <brat>_fec<b>
STEPS_VP = [
    ("+ putere, după marjă + prag", "eta8_t0.05_pow_dc", "eta8_t0.05_dc"),
    ("garda (față de putere fără gardă)", "eta8_t0.05_powguard_dc", "eta8_t0.05_pow_dc"),
    ("+ putere cu gardă, după marjă + prag", "eta8_t0.05_powguard_dc", "eta8_t0.05_dc"),
    ("marjă + prag + putere cu gardă față de standard", "eta8_t0.05_powguard_dc", "adrttn"),
]
ARMS_VP = ["adrttn", "eta8_t0.05_dc", "eta8_t0.05_pow_dc", "eta8_t0.05_powguard_dc"]
# 2026-10-05: pragul t = 0,05 dupa tinta de eroare, fara FEC, cu eta = 8 (celula densa; la 0,01 din P2)
STEPS_PERMAX = [
    ("pragul t = 0,05 la PERmax 0,01", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec"),
    ("pragul t = 0,05 la PERmax 0,25", "adropt_eta8_t0.05_nofec_pm0.25", "adropt_eta8_nofec_pm0.25"),
]
ARMS_PERMAX = ["adropt_eta8_nofec", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec_pm0.25",
               "adropt_eta8_t0.05_nofec_pm0.25"]
SETS = {"p2p3": (ARMS, STEPS), "p5": (ARMS_P5, STEPS_P5), "putere": (ARMS_PUTERE, STEPS_PUTERE),
        "verificare_putere": (ARMS_VP, STEPS_VP), "permax": (ARMS_PERMAX, STEPS_PERMAX)}


def name(arm, fec, set_, holdout):
    """Numele bratului in rulare: <brat>_fec<b> pe topologia de verificare (P5 si puterea pe ea au deja
    numele de acolo, P3 le ia din HO), cu PERmax numele contin deja _nofec, altfel _nofec fara FEC."""
    if set_ in ("p5", "verificare_putere"):
        return arm + ("_fectrue" if fec else "_fecfalse")
    if set_ == "permax":
        return arm
    if holdout:
        return HO[arm] + ("_fectrue" if fec else "_fecfalse")
    return arm if fec else arm + "_nofec"


def fmt(r):
    """Un pas (lora_analysis.stats.step): livrare, σ, cadre si energie (ns-3 cu curentii FLoRa)."""
    if r is None:
        return "—"
    return "%+.2f pp (%+.1f σ%s; cadre %s; energie %s)" % (
        r["d"], r["s"], "" if abs(r["s"]) >= stats.SIG else ", ns",
        "—" if r["tx"] is None else "%+.0f%%" % r["tx"], "—" if r["e"] is None else "%+.0f%%" % r["e"])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis pasi",
                                 description="lantul de corectii, ambele simulatoare")
    ap.add_argument("--ns3", nargs="+", default=[], help="folderele run_dense1k_* / run_holdout_* ale rularii")
    ap.add_argument("--flora", default=None, help="folderul cu .sca (redus/n<N>_ue, redus/holdout_nou)")
    ap.add_argument("--set", choices=list(SETS), default="p2p3",
                    help="p2p3 (implicit), p5 (limita ciclului de 1%% fata de bratele P3), putere "
                         "(P6: bratele cu control de putere fata de P2, cu FEC), verificare_putere "
                         "(controlul de putere pe topologia de verificare) sau permax (pragul la PERmax 0,25)")
    a = ap.parse_args(argv)
    arms, steps = SETS[a.set]
    N3 = ns3.arms(a.ns3)
    FL = flora.arms(a.flora) if a.flora else {}
    holdout = any(k.endswith(("_fectrue", "_fecfalse")) for s in (N3, FL) for k in s)
    ndev = sorted({r["nDev"] for s in (N3, FL) for rows in s.values() for r in rows})
    print("Topologie: %s; dispozitive: %s" % ("verificare (holdout)" if holdout else "celula densă", ndev))
    if a.set == "putere":
        print("Energia ns-3 a brațelor cu putere folosește puterea finală (aproximare; jurnalul edcfg/ "
              "al rulării permite calculul exact).")
    nf = lambda arm, fec: name(arm, fec, a.set, holdout)  # noqa: E731
    for fec in ((True,) if a.set == "putere" else (False,) if a.set == "permax" else (True, False)):
        print("\n%s — livrare %% pe brațe (medie ± abatere, %s)" % ("CU FEC" if fec else "FĂRĂ FEC",
                                                                 "3 repetiții"))
        print("| Braț | ns-3 | FLoRa |")
        print("|---|---|---|")
        for arm in arms:
            f = lambda rows: "—" if not rows else "%.2f ± %.2f" % (  # noqa: E731
                st.mean(r["der"] for r in rows), st.stdev(r["der"] for r in rows) if len(rows) > 1 else 0)
            print("| %s | %s | %s |" % (nf(arm, fec), f(N3.get(nf(arm, fec))), f(FL.get(nf(arm, fec)))))
        print("\n| Pas | ns-3 | FLoRa | Verdict |")
        print("|---|---|---|---|")
        for lbl, x, y in steps:
            s3 = stats.step(N3.get(nf(x, fec)), N3.get(nf(y, fec)))
            sf = stats.step(FL.get(nf(x, fec)), FL.get(nf(y, fec)))
            print("| %s | %s | %s | %s |" % (lbl, fmt(s3), fmt(sf), stats.VERDICT_RAPORT[stats.verdict(s3, sf)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
