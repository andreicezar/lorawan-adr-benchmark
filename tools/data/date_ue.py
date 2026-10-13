# -*- coding: utf-8 -*-
"""Datele campaniei finale (2026-10-01…03), sursa figurilor si a numerelor din documente:
cadenta lucrarii (o decizie ADRopt la 20 de cadre, cadenta TTN pentru algoritmul standard),
propagarea FLoRa in ambele simulatoare (2,08 cu 103,139 dB la 100 m), ciclul de functionare UE de
1% pe dispozitive in ambele si ADRopt cu limita in cautare (bugetul de 3 s = 1% x 300 s).

  P1   celula densa, 500 de dispozitive: eta 0 / 2 / 8 / 16 / 32, cu si fara codare
  P2   celula densa, 1000 de dispozitive: standard, ADRopt, + eta 8, + eta 8 + t 0,05; din P6
       (2026-10-05) si bratele cu putere, cu codare, cu regula de putere a articolului in ambele:
       adropt_pow, adropt_powguard_r0.3, adropt_eta8_t0.05_powguard; tot din 2026-10-05, fara
       codare, pragul la PERmax 0,25: adropt_eta8_nofec_pm0.25, adropt_eta8_t0.05_nofec_pm0.25
  HO   topologia de verificare (500 de dispozitive, raza dubla; ciclul era pornit in ambele):
       standard; ADRopt cu limita: stock_dc, eta8_dc, eta8_t0.05_dc; fara limita: stock, eta8, ...;
       din 2026-10-05 controlul de putere cu regula articolului, peste eta8_t0.05_dc:
       eta8_t0.05_pow_dc, eta8_t0.05_powguard_dc
  SNR fara codare (2026-10-05): snr_fara_fec(), un dispozitiv, o poarta (tools/snr_fara_fec.py)
  DL   blocarea downlink-ului (2026-10-05): dlstarv(), d = 500 m, o poarta, 1 / 50 / 200 de
       dispozitive x SF initial 7..12, ADRopt cu codare
  RW   P6, pornirea flotei (1000 de dispozitive din SF12 / 14 dBm, fara codare, 1 / 2 / 4 porti):
       rw_adrttn_gw<g>, rw_stock_gw<g> (ADRopt + limita), rw_eta8_t0.05_gw<g>
  SNR  baleiajul restrans (-26..-12 dB), pragul DER < 0,01, ADRopt si standard cu codare
  4 km P6, ned4km(): o poarta la 4 km, 1..200 de dispozitive, Rayleigh + umbrire, cu codare

Energia ns-3 (e_fl): curentul de emisie din tabelul FLoRa. Rularile ENERGIE (P6) reiau bratele
P2 cu codare, bratele cu putere si standardul fara codare cu energyTxFloraJ (fiecare emisie,
exact si cand puterea se schimba); energia lor o inlocuieste pe cea aproximata dupa puterea
finala, cu conditia ca livrarea sa fie identica bit cu bit cu rularea originala.

Folderele sunt fixate, ca o rulare ulterioara sa nu se amestece. Numele bratelor: ca in
tools/p2_steps.py (densa: <brat>[_nofec]; verificare: <brat>_fec{true,false}).

    python3 date_ue.py      # tipareste toate numerele folosite in text
"""
import collections
import csv
import glob
import os
import re
import statistics as st
import sys
from functools import lru_cache

sys.path.insert(0, "/home/andrei/dev/tools")
import history_data as hd  # noqa: E402

NS = "/home/andrei/dev/ns3/ns-3-dev/results_redus/"
FL = "/home/andrei/dev/omnet/flora/simulations/redus/"
DIRS = {
    "P1": ([NS + "run_dense1k_n500_ue_plflora_eta_20261003_112523",
            NS + "run_dense1k_n500_ue_plflora_eta_plasa_20261003_110210"], FL + "n500_ue"),
    "P2": ([NS + "run_dense1k_n1000_ue_plflora_final_20261003_125429",
            NS + "run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746",
            NS + "run_dense1k_n1000_ue_plflora_putere_20261005_012136",
            NS + "run_dense1k_n1000_ue_plflora_permax_plasa_20261005_184115"], FL + "n1000_ue",
           ["dense1k-*.sca", "dense1k_[!r]*.sca"]),      # fara pornirea flotei (dense1k_rw_*)
    "RW": ([NS + "run_dense1k_rw_ue_20261005_020440"], FL + "n1000_ue", ["dense1k_rw_*.sca"]),
    "HO": ([NS + "run_holdout_nou_plflora_20261002_005034",
            NS + "run_holdout_nou_plflora_plasa_20261002_003320",
            NS + "run_holdout_dc_plflora_20261002_195700",
            NS + "run_holdout_dc_plflora_plasa_20261002_194941",
            NS + "run_holdout_putere_plflora_20261005_183520",
            NS + "run_holdout_putere_plflora_plasa_20261005_182658"], FL + "holdout_nou"),
}
# pragul SNR: (ns-3, FLoRa) pentru fiecare metoda; "ue" = campania finala, "ref" = aceeasi cadenta,
# FLoRa fara ciclu si ADRopt fara limita (ns-3 aplica oricum ciclul dispozitivelor)
SNR = {
    ("adropt", "ue"): (NS + "snr_ue/run_snr_20261003_104922", FL + "snr_prag_ue"),
    ("adrttn", "ue"): (NS + "run_snr_20261002_185713", FL + "snr_prag_adrttn_ue"),
    ("adropt", "ref"): (NS + "run_snr_20261001_005126", FL + "snr_prag"),
    ("adrttn", "ref"): (NS + "run_snr_20261002_185713", FL + "snr_prag_adrttn"),
}
PAPER = {1: -21.5, 2: -22.5, 4: -24.0, 8: -25.0}
GWS = [1, 2, 4, 8]


# P6: rularile cu energia exacta (energyTxFloraJ) ale bratelor P2; numai energia se ia de aici
ENERGIE = {"P2": [NS + "run_dense1k_n1000_ue_energie_20261005_132910",
                  NS + "run_dense1k_n1000_ue_energie_nofec_20261005_133413"]}


def _ns3_summaries(d):
    for p in glob.glob(os.path.join(d, "summaries", "*_rep*.csv")):
        m = re.match(r"(.+)_rep(\d+)\.csv$", os.path.basename(p))
        if m:
            yield m.group(1), int(m.group(2)), p


@lru_cache(maxsize=None)
def _load(scen, sim):
    arms = collections.defaultdict(list)
    ns_dirs, fl_dir = DIRS[scen][:2]
    pats = DIRS[scen][2] if len(DIRS[scen]) > 2 else ["*.sca"]
    if sim == "ns3":
        for d in ns_dirs:
            for arm, rep, p in _ns3_summaries(d):
                r = hd.ns3_rep(p)
                r["rep"] = rep
                arms[arm].append(r)
        for d in ENERGIE.get(scen, []):
            for arm, rep, p in _ns3_summaries(d):
                x = hd.ns3_rep(p)
                hit = [r for r in arms.get(arm, []) if r["rep"] == rep]
                if len(hit) != 1 or hit[0]["der"] != x["der"] or hit[0].get("tx") != x.get("tx"):
                    raise SystemExit("energia exacta: %s rep %d din %s nu reproduce rularea originala"
                                     % (arm, rep, os.path.basename(d)))
                hit[0]["e_fl"] = x["e_fl"]
                hit[0]["e_exact"] = True
    else:
        for pat in pats:
            for sca in glob.glob(os.path.join(fl_dir, pat)):
                r = hd.flora_rep(sca)
                if r:
                    arms[r["label"]].append(r)
    return dict(arms)


def reps(scen, sim, arm):
    return _load(scen, sim).get(arm, [])


def _energy(r, sim):
    return r.get("e_fl") if sim == "ns3" else r.get("e_ed")


def stat(scen, sim, arm):
    """media livrarii (%), abaterea, energia per dispozitiv (J), cadre, retransmisii, SF, n."""
    rr = reps(scen, sim, arm)
    if not rr:
        return None
    der = [r["der"] for r in rr]
    es = [_energy(r, sim) for r in rr if _energy(r, sim)]
    m = lambda k: st.mean(r[k] for r in rr if r.get(k) is not None) if any(r.get(k) is not None for r in rr) else None
    return {"der": st.mean(der), "sd": st.stdev(der) if len(der) > 1 else 0.0, "der_all": der,
            "e": st.mean(es) if es else None, "tx": m("tx"), "nb": m("nb"), "sf": m("sf"), "n": len(rr)}


def step(scen, sim, a, b):
    """(diferenta de livrare in pp, sigma, cadre in %, energie in %) pentru a fata de b."""
    A, B = stat(scen, sim, a), stat(scen, sim, b)
    if not A or not B or A["n"] < 2 or B["n"] < 2:
        return None
    d = A["der"] - B["der"]
    sp = ((A["sd"] ** 2 + B["sd"] ** 2) / 2.0) ** 0.5
    se = sp * (2.0 / min(A["n"], B["n"])) ** 0.5
    s = d / se if se else (0.0 if d == 0 else float("inf"))
    tx = 100.0 * (A["tx"] - B["tx"]) / B["tx"] if A["tx"] and B["tx"] else None
    e = 100.0 * (A["e"] - B["e"]) / B["e"] if A["e"] and B["e"] else None
    return d, s, tx, e


def verdict(s3, sf):
    if s3 is None or sf is None:
        return "incomplet"
    a, b = abs(s3[1]) >= 3, abs(sf[1]) >= 3
    if a and b:
        return "se reproduce" if (s3[0] > 0) == (sf[0] > 0) else "semne opuse"
    if not a and not b:
        return "nesemnificativ în ambele"
    return "numai în " + ("ns-3" if a else "FLoRa")


# ---------------------------------- pragul SNR ----------------------------------
@lru_cache(maxsize=None)
def snr_curve(method, camp, sim, g):
    """[(SNR, livrare medie 0..1)] pentru metoda, campania si numarul de porti date."""
    ns_dir, fl_dir = SNR[(method, camp)]
    a = collections.defaultdict(list)
    if sim == "ns3":
        pref = "adropt_" if method == "adropt" else "adr_"
        for f in glob.glob(os.path.join(ns_dir, "summaries", "*.csv")):
            b = os.path.basename(f)
            if not b.startswith(pref) or "nofec" in b or "gw%d_" % g not in b or b.endswith("_nodes.csv"):
                continue
            for r in __import__("csv").DictReader(open(f)):
                a[float(r["meanSnrDb"])].append(float(r["der_extr"]))
    else:
        pat = re.compile(r'a1-snr(-?[0-9.]+)-ngw(\d+)-"%s"-fectrue-rep\d+\.sca$' % method)
        for p in glob.glob(os.path.join(fl_dir, "*.sca")):
            m = pat.search(os.path.basename(p))
            if not m or int(m.group(2)) != g:
                continue
            for line in open(p, errors="replace"):
                if line.startswith("scalar ") and "networkServer" in line and " LoRa_NS_DER_after_FEC_gf256 " in line:
                    a[float(m.group(1))].append(float(line.split()[3]))
                    break
    return tuple(sorted((s, st.mean(v)) for s, v in a.items()))


def threshold(method, camp, sim, g, target=0.99):
    for s, d in snr_curve(method, camp, sim, g):
        if d >= target:
            return s
    return None


def lora_toa(sf, pl_bytes=28, bw=125000, n_pre=8, cr=1):
    """Timpul de emisie LoRa (s), formula Semtech, ca lora_analysis/paper_figures.lora_toa:
    28 B = 15 B de aplicatie + 13 B de antet LoRaWAN, CRC, antet explicit, optimizare la SF11-12."""
    import math
    de = 1 if sf >= 11 else 0
    t_sym = (2 ** sf) / bw
    n = math.ceil((8 * pl_bytes - 4 * sf + 28 + 16) / (4 * (sf - 2 * de))) * (cr + 4)
    return (n_pre + 4.25) * t_sym + (8 + max(n, 0)) * t_sym


@lru_cache(maxsize=None)
def snr_cost(method, camp, sim, g):
    """[(SNR, media, abaterea, repetitii)] costului in timp de emisie per pachet al aplicatiei, fata
    de o transmisie la SF7 fara codare (ca figura 4 a lucrarii originale): 2 (codarea, un cadru de
    redundanta per pachet) x NbTrans final x ToA(SF final) / ToA(SF7). Aceeasi definitie in ambele
    simulatoare; analizorul lora_analysis imparte mac_sent la pachete, iar in ns-3 mac_sent include si
    repetitii, deci le numara de doua ori (2026-10-06)."""
    ns_dir, fl_dir = SNR[(method, camp)]
    ref = lora_toa(7)
    a = collections.defaultdict(list)
    if sim == "ns3":
        pref = "adropt_" if method == "adropt" else "adr_"
        for f in glob.glob(os.path.join(ns_dir, "summaries", "*.csv")):
            b = os.path.basename(f)
            if not b.startswith(pref) or "nofec" in b or "gw%d_" % g not in b or b.endswith("_nodes.csv"):
                continue
            nodes = f[:-4] + "_nodes.csv"
            if not os.path.exists(nodes):
                continue
            snr = float(next(csv.DictReader(open(f)))["meanSnrDb"])
            n = next(csv.DictReader(open(nodes)))
            a[snr].append(2 * float(n["finalNbTrans"]) * lora_toa(int(float(n["finalSF"]))) / ref)
    else:
        pat = re.compile(r'a1-snr(-?[0-9.]+)-ngw(\d+)-"%s"-fectrue-rep\d+\.sca$' % method)
        for p in glob.glob(os.path.join(fl_dir, "*.sca")):
            m = pat.search(os.path.basename(p))
            if not m or int(m.group(2)) != g:
                continue
            v = {}
            for line in open(p, errors="replace"):
                q = line.split()
                if len(q) >= 4 and q[0] == "scalar" and q[1].endswith("loRaNodes[0].app[0]") \
                        and q[2] in ("finalSF", "finalNbTrans"):
                    v[q[2]] = float(q[3])
            if len(v) == 2:
                a[float(m.group(1))].append(2 * v["finalNbTrans"] * lora_toa(int(v["finalSF"])) / ref)
    return tuple(sorted((s, st.mean(x), st.stdev(x) if len(x) > 1 else 0.0, len(x)) for s, x in a.items()))


# ------------------------------------ tiparire ------------------------------------
# ------------------------------ 4 km (P6, gen_fig3.py) ------------------------------
NED4KM = (NS + "run_neddist_ned4km_ue_20261005_020219", FL + "ned4km_ue")
NED_N = [1, 10, 50, 100, 200]


@lru_cache(maxsize=None)
def ned4km(sim):
    """{(metoda, nED): [(livrare dupa codare %, pierdere de pachete inainte de codare)]}, o poarta
    la 4 km; metoda "adropt" (ADRopt + limita) sau "adrttn" (standard)."""
    out = collections.defaultdict(list)
    if sim == "ns3":
        for f in glob.glob(os.path.join(NED4KM[0], "summaries", "*.csv")):
            m = re.search(r"_ned(\d+)_d4000_gw1_fec_r\d+\.csv$", os.path.basename(f))
            if not m:
                continue
            for r in csv.DictReader(open(f)):
                alg = "adropt" if "AdrOpt" in r["adrType"] else "adrttn"
                out[(alg, int(m.group(1)))].append(
                    (100.0 * float(r["der_extr"]), 1.0 - float(r["logical_recv"]) / float(r["logical_sent"])))
    else:
        for p in glob.glob(os.path.join(NED4KM[1], "*.sca")):
            m = re.search(r'-d4000-ned(\d+)-ngw1-"(\w+)"-rep\d+\.sca$', os.path.basename(p))
            if not m:
                continue
            v = {}
            for line in open(p, errors="replace"):
                q = line.split()
                if len(q) >= 4 and q[0] == "scalar" and "networkServer" in q[1] and q[2] in (
                        "LoRa_NS_DER_after_FEC_gf256", "LoRa_NS_DER"):
                    v[q[2]] = float(q[3])
            out[(m.group(2), int(m.group(1)))].append(
                (100.0 * v["LoRa_NS_DER_after_FEC_gf256"], 1.0 - v["LoRa_NS_DER"]))
    return dict(out)


def ned4km_stat(sim, alg, n):
    """(livrare medie %, abatere, pierdere medie inainte de codare, repetitii)."""
    rr = ned4km(sim).get((alg, n), [])
    d = [x[0] for x in rr]
    return st.mean(d), st.stdev(d), st.mean(x[1] for x in rr), len(rr)


# ------------------- SNR fara codare (2026-10-05, Tabelul I; tools/snr_fara_fec.py) -------------------
def snr_fara_fec(method, sim):
    """(primul SNR cu livrare medie >= 0,99 sau None, eroarea medie la SNR >= 0 dB, rulari);
    un dispozitiv, o poarta, -30..+10 dB, ADRopt + limita ("adropt") sau standard ("adrttn")."""
    import snr_fara_fec as sff
    return sff.metrics(sff.ns3(method) if sim == "ns3" else sff.flora(method))


# ------------- blocarea downlink-ului (2026-10-05, Fig. 12; downlink_starvation/reproduce_ue.sh) -------------
DLSTARV = (NS + "dlstarv_ue_20261005_154011", FL + "dlstarv_ue")
DL_N = [1, 50, 200]
DL_SF = [7, 8, 9, 10, 11, 12]


@lru_cache(maxsize=None)
def dlstarv(sim):
    """{(dispozitive, SF initial): {"der": livrare %, "sf": SF final dominant, "drop": comenzi
    pierdute la poarta}}; d = 500 m, o poarta, ADRopt cu codare. ns-3 da numai livrarea."""
    out = {}
    if sim == "ns3":
        for n in DL_N:
            for sf in DL_SF:
                p = os.path.join(DLSTARV[0], "ns3_n%d_sf%d.csv" % (n, sf))
                rows = list(csv.DictReader(open(p))) if os.path.exists(p) else []
                if rows:
                    out[(n, sf)] = {"der": 100.0 * float(rows[-1]["der_extr"])}
        return out
    for p in glob.glob(os.path.join(DLSTARV[1], "dlstarv-*.sca")):
        m = re.search(r"dlstarv-ned(\d+)-sf(\d+)-", os.path.basename(p))
        sfs, der, drop = collections.Counter(), None, None
        for line in open(p, errors="replace"):
            q = line.split()
            if len(q) < 4 or q[0] != "scalar":
                continue
            if q[2] == "finalSF":
                sfs[int(float(q[3]))] += 1
            elif q[2] == "LoRa_NS_DER_after_FEC_gf256":
                der = 100.0 * float(q[3])
            elif q[2] == "GW_droppedDC":
                drop = int(float(q[3]))
        out[(int(m.group(1)), int(m.group(2)))] = {
            "der": der, "sf": sfs.most_common(1)[0][0] if sfs else None, "drop": drop}
    return out


def _f(x, d=2):
    return "—" if x is None else ("%+.*f" % (d, x)).replace(".", ",").replace("-", "−")


def _row(lbl, scen, a, b):
    s3, sf = step(scen, "ns3", a, b), step(scen, "flora", a, b)
    cell = lambda s: "—" if s is None else "%s (%s σ; cadre %s; E %s)" % (
        _f(s[0]), _f(s[1], 1), _f(s[2], 0) + "%" if s[2] is not None else "—",
        _f(s[3], 0) + "%" if s[3] is not None else "—")
    print("| %s | %s | %s | %s |" % (lbl, cell(s3), cell(sf), verdict(s3, sf)))


if __name__ == "__main__":
    print("== Pragul SNR (dB), 1/2/4/8 porti")
    for method in ("adropt", "adrttn"):
        for camp in ("ue", "ref"):
            for sim in ("ns3", "flora"):
                print("%-7s %-4s %-6s %s" % (method, camp, sim, [threshold(method, camp, sim, g) for g in GWS]))
    for scen, fecs in (("P2", (True, False)),):
        for fec in fecs:
            sfx = "" if fec else "_nofec"
            print("\n== %s %s — livrare (%%), energie (J), retransmisii, SF" % (scen, "cu FEC" if fec else "fara FEC"))
            for a in ("adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05"):
                for sim in ("ns3", "flora"):
                    s = stat(scen, sim, a + sfx)
                    if s:
                        print("  %-22s %-5s %6.2f ± %.2f  E %s  nb %.2f  sf %.2f  tx %.0f" % (
                            a + sfx, sim, s["der"], s["sd"], "%.3f" % s["e"] if s["e"] else "—",
                            s["nb"] or 0, s["sf"] or 0, s["tx"] or 0))
            print("| Pas | ns-3 | FLoRa | Verdict |")
            _row("ADRopt față de standard", scen, "adropt" + sfx, "adrttn" + sfx)
            _row("+ η 8", scen, "adropt_eta8" + sfx, "adropt" + sfx)
            _row("+ t 0,05", scen, "adropt_eta8_t0.05" + sfx, "adropt_eta8" + sfx)
            _row("corecțiile față de ADRopt", scen, "adropt_eta8_t0.05" + sfx, "adropt" + sfx)
            _row("corectat față de standard", scen, "adropt_eta8_t0.05" + sfx, "adrttn" + sfx)
    for fec in (True, False):
        sfx = "" if fec else "_nofec"
        print("\n== P1 %s, fata de eta 0" % ("cu FEC" if fec else "fara FEC"))
        for eta in ("2", "8", "16", "32"):
            _row("η = " + eta, "P1", "adropt_eta%s%s" % (eta, sfx), "adropt" + sfx)
    for fec in ("true", "false"):
        f = "_fec" + fec
        print("\n== Verificare, FEC %s" % fec)
        for a in ("adrttn", "stock", "stock_dc", "eta8", "eta8_dc", "eta8_t0.05", "eta8_t0.05_dc"):
            for sim in ("ns3", "flora"):
                s = stat("HO", sim, a + f)
                if s:
                    print("  %-16s %-5s %6.2f ± %.2f  E %s  nb %.2f  sf %.2f" % (
                        a + f, sim, s["der"], s["sd"], "%.3f" % s["e"] if s["e"] else "—", s["nb"] or 0, s["sf"] or 0))
        print("| Pas | ns-3 | FLoRa | Verdict |")
        _row("ADRopt (limită) față de standard", "HO", "stock_dc" + f, "adrttn" + f)
        _row("+ η 8 (limită)", "HO", "eta8_dc" + f, "stock_dc" + f)
        _row("+ t 0,05 (limită)", "HO", "eta8_t0.05_dc" + f, "eta8_dc" + f)
        _row("corecțiile (limită) față de ADRopt (limită)", "HO", "eta8_t0.05_dc" + f, "stock_dc" + f)
        _row("corectat (limită) față de standard", "HO", "eta8_t0.05_dc" + f, "adrttn" + f)
        _row("limita pe ADRopt", "HO", "stock_dc" + f, "stock" + f)
        _row("limita pe η 8", "HO", "eta8_dc" + f, "eta8" + f)
        _row("limita pe setul complet", "HO", "eta8_t0.05_dc" + f, "eta8_t0.05" + f)
    print("\n== P6 putere, celula densa, cu FEC (regula de putere a articolului in ambele porturi)")
    for a in ("adrttn", "adropt", "adropt_pow", "adropt_powguard_r0.3", "adropt_eta8", "adropt_eta8_t0.05",
              "adropt_eta8_t0.05_powguard"):
        for sim in ("ns3", "flora"):
            s = stat("P2", sim, a)
            if s:
                ex = all(r.get("e_exact") for r in reps("P2", sim, a)) if sim == "ns3" else True
                print("  %-28s %-5s %6.2f ± %.2f  E %s%s  tx %.0f  nb %.2f" % (
                    a, sim, s["der"], s["sd"], "%.3f" % s["e"] if s["e"] else "—", "" if ex else " (aprox.)",
                    s["tx"] or 0, s["nb"] or 0))
    print("| Pas | ns-3 | FLoRa | Verdict |")
    _row("ADRopt față de standard", "P2", "adropt", "adrttn")
    _row("+ marjă față de standard", "P2", "adropt_eta8", "adrttn")
    _row("+ putere", "P2", "adropt_pow", "adropt")
    _row("+ putere cu gardă", "P2", "adropt_powguard_r0.3", "adropt")
    _row("garda (față de putere fără gardă)", "P2", "adropt_powguard_r0.3", "adropt_pow")
    _row("+ putere cu gardă, după marjă + prag", "P2", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05")
    _row("marjă + prag față de standard", "P2", "adropt_eta8_t0.05", "adrttn")
    _row("marjă + prag + putere cu gardă față de standard", "P2", "adropt_eta8_t0.05_powguard", "adrttn")
    print("  fara FEC, energia standardului (exacta):",
          {sim: round(stat("P2", sim, "adrttn_nofec")["e"], 3) for sim in ("ns3", "flora")})
    print("\n== P6 pornirea flotei (fara FEC)")
    for g in (1, 2, 4):
        for a in ("adrttn", "stock", "eta8_t0.05"):
            for sim in ("ns3", "flora"):
                s = stat("RW", sim, "rw_%s_gw%d" % (a, g))
                if s:
                    rr = reps("RW", sim, "rw_%s_gw%d" % (a, g))
                    print("  gw%d %-11s %-5s %6.2f ± %.2f  comenzi/disp %.2f  SF %.2f" % (
                        g, a, sim, s["der"], s["sd"], st.mean(r["cmds"] for r in rr), s["sf"] or 0))
        print("| Pas, %d porti | ns-3 | FLoRa | Verdict |" % g)
        _row("ADRopt + limită față de standard", "RW", "rw_stock_gw%d" % g, "rw_adrttn_gw%d" % g)
        _row("+ marjă + prag", "RW", "rw_eta8_t0.05_gw%d" % g, "rw_stock_gw%d" % g)
    print("\n== P6 4 km, o poarta, cu FEC: livrare ADRopt + limita / standard (pierdere inainte de codare)")
    for n in NED_N:
        cells = []
        for sim in ("ns3", "flora"):
            a, b = ned4km_stat(sim, "adropt", n), ned4km_stat(sim, "adrttn", n)
            sp = ((a[1] ** 2 + b[1] ** 2) / 2.0) ** 0.5
            s = (a[0] - b[0]) / (sp * (2.0 / min(a[3], b[3])) ** 0.5) if sp else float("inf")
            cells.append("%s %.2f / %.2f (%+.2f, %+.1f σ; pierdere %.2f / %.2f)" % (
                sim, a[0], b[0], a[0] - b[0], s, a[2], b[2]))
        print("  %3d disp.  %s   %s" % (n, cells[0], cells[1]))
    print("\n== 2026-10-05 SNR fara codare (Tabelul I): prag DER < 0,01 / eroarea medie la SNR >= 0 dB")
    for method in ("adropt", "adrttn"):
        for sim in ("ns3", "flora"):
            thr, err, n = snr_fara_fec(method, sim)
            print("  %-7s %-5s prag %s  eroare %.3f  (%d rulari)" % (
                method, sim, "neatins" if thr is None else "%.1f dB" % thr, err, n))
    print("\n== 2026-10-05 pragul la PERmax 0,25, fara FEC, celula densa (perechea la 0,01 din P2)")
    for a in ("adropt_eta8_nofec", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec_pm0.25",
              "adropt_eta8_t0.05_nofec_pm0.25"):
        for sim in ("ns3", "flora"):
            s = stat("P2", sim, a)
            print("  %-31s %-5s %6.2f ± %.2f  nb %.2f  tx %.0f" % (a, sim, s["der"], s["sd"], s["nb"] or 0, s["tx"] or 0))
    print("| Pas | ns-3 | FLoRa | Verdict |")
    _row("pragul t = 0,05 la PERmax 0,01", "P2", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec")
    _row("pragul t = 0,05 la PERmax 0,25", "P2", "adropt_eta8_t0.05_nofec_pm0.25", "adropt_eta8_nofec_pm0.25")
    _row("scoaterea codării, marjă + prag", "P2", "adropt_eta8_t0.05_nofec", "adropt_eta8_t0.05")
    print("  retransmisii medii, marjă + prag cu / fără codare:",
          {sim: (round(stat("P2", sim, "adropt_eta8_t0.05")["nb"], 2),
                 round(stat("P2", sim, "adropt_eta8_t0.05_nofec")["nb"], 2)) for sim in ("ns3", "flora")})
    print("\n== 2026-10-05 controlul de putere pe topologia de verificare (regula articolului in ambele)")
    for fec in ("true", "false"):
        f = "_fec" + fec
        for a in ("adrttn", "eta8_t0.05_dc", "eta8_t0.05_pow_dc", "eta8_t0.05_powguard_dc"):
            for sim in ("ns3", "flora"):
                s = stat("HO", sim, a + f)
                print("  %-28s %-5s %6.2f ± %.2f  E %s  nb %.2f" % (
                    a + f, sim, s["der"], s["sd"], "%.3f" % s["e"] if s["e"] else "—", s["nb"] or 0))
        print("| Pas, FEC %s | ns-3 | FLoRa | Verdict |" % fec)
        _row("+ putere, după marjă + prag", "HO", "eta8_t0.05_pow_dc" + f, "eta8_t0.05_dc" + f)
        _row("garda (față de putere fără gardă)", "HO", "eta8_t0.05_powguard_dc" + f, "eta8_t0.05_pow_dc" + f)
        _row("marjă + prag + putere cu gardă față de standard", "HO", "eta8_t0.05_powguard_dc" + f, "adrttn" + f)
    print("\n== 2026-10-05 blocarea downlink-ului: livrare % (SF final, comenzi pierdute la poarta)")
    for n in DL_N:
        fl, ns = dlstarv("flora"), dlstarv("ns3")
        print("  %3d disp.  FLoRa %s" % (n, "  ".join(
            "SF%d %.1f (SF%s, %s)" % (sf, fl[(n, sf)]["der"], fl[(n, sf)]["sf"], fl[(n, sf)]["drop"]) for sf in DL_SF)))
        print("            ns-3  %s" % "  ".join("SF%d %.1f" % (sf, ns[(n, sf)]["der"]) for sf in DL_SF))
