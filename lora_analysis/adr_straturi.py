#!/usr/bin/env python3
"""ADR intr-un scenariu simplu pe straturile FLoRa (tools/flora_straturi/ruleaza_adr.sh, 2026-10-15).

  python3 -m lora_analysis adr_straturi [--dir <folder>] [--out <folder>]

Citeste <dir>/<varianta>/<Configuratie>.vec (Aproape: ED-uri la 20-400 m; Departe: 1-16 km) pentru
fiecare varianta gasita (flora132, aflora_original, flora132_aflora, flora132_aflora_noi) si scrie in
--out (implicit <dir>/analiza):
  adr_sf_tp_<configuratie>.png  pe coloane variantele; pe randuri SF-ul, puterea si livrarea pe ultimele
                                20 de cadre, pentru fiecare ED, in timp
  adr_rezumat.txt               pe configuratie, varianta si ED: cadrele trimise si primite, fiecare
                                schimbare (minutul, SF, puterea), starea finala, prima comanda pe care o
                                prevede regula serverului si daca ED-ul se mai aude dupa ea
SF-ul si puterea vin din vectorii aplicatiei ("SF Vector", "TP Vector": FLoRa 1.3.2 si ramura) sau, unde
lipsesc, din ai MAC-ului ("SF node count", "TP tx frame": AFLoRa original), cate o valoare pe cadru.
Cadrele primite vin din vectorii serverului cu numerele de secventa ("Received SeqNo <adresa>"; in AFLoRa
original "Received Sequence number"), iar marja ADR din "Calculated SNRmargin ..."; vectorii serverului se
atribuie ED-urilor in ordinea primului cadru (ED-urile emit prima data in ordinea indicilor).
Regula (NetworkServerApp::evaluateADR, aceeasi in toate variantele): o decizie la 20 de cadre,
marja = SNR mediu - SNR cerut(SF) - 15 dB, pasi = round(marja / 3), intai SF-ul pana la 7, apoi puterea
in pasi de 3 dB pana la 2 dBm. SNR-ul serverului se masoara din prima decizie (SNR = marja + SNR cerut
la SF12 + 15 dB) si se da ca diferenta fata de RSSI; previziunea il foloseste pe acesta.
"""
import argparse
import math
import os
import re
import shlex
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DEFAULT_DIR = "/home/andrei/dev/rezultate/flora/adr_straturi"
VARIANTE = [
    ("flora132", "FLoRa 1.3.2"),
    ("aflora_original", "AFLoRa original"),
    ("flora132_aflora", "FLoRa 1.3.2 + AFLoRa"),
    ("flora132_aflora_noi", "FLoRa 1.3.2 + AFLoRa + corecțiile noastre"),
]
CONFIGURATII = [("Aproape", [20, 50, 100, 200, 400]), ("Departe", [1000, 2000, 4000, 8000, 16000])]
SF_VEC, TP_VEC = ("SF Vector", "SF node count"), ("TP Vector", "TP tx frame")
NS_KINDS = {"rssi": ("Vector of RSSI",), "margin": ("Calculated SNRmargin",),
            "seq": ("Received SeqNo", "Received Sequence number")}
REQ_SNR = {7: -7.5, 8: -10.0, 9: -12.5, 10: -15.0, 11: -17.5, 12: -20.0}
SENS_DBM = {7: -124.0, 8: -127.0, 9: -130.0, 10: -133.0, 11: -135.0, 12: -137.0}   # LoRaReceiver, BW 125 kHz
MARGIN_DB = 15.0
PL_100M, GAMMA = 103.139, 2.08                  # pierderea pe drum a scenariului (articolul 1)
WINDOW = 20


def _round_c(x):
    """round() din C: jumatatile se rotunjesc departe de zero (Python rotunjeste la par)."""
    return int(math.floor(x + 0.5)) if x >= 0 else int(math.ceil(x - 0.5))


def path_loss(dist_m):
    return PL_100M + 10 * GAMMA * math.log10(dist_m / 100.0)


def first_command(dist_m, offset_db, sf=12, tp=14.0):
    """(SF, putere) comandate la prima decizie, cu SNR = RSSI + offset_db."""
    n = _round_c((tp - path_loss(dist_m) + offset_db - REQ_SNR[sf] - MARGIN_DB) / 3)
    while n > 0 and sf > 7:
        sf, n = sf - 1, n - 1
    while n > 0 and tp > 2:
        tp, n = tp - 3, n - 1
    tp = max(tp, 2.0)
    while n < 0 and tp < 14:
        tp, n = tp + 3, n + 1
    return sf, min(tp, 14.0)


def read_vec(path):
    """ED: {(indice, nume): [(timp, valoare)]}; server: {tip: [[(timp, valoare)], ...]} in ordinea
    primului cadru al fiecarui ED."""
    ed_names = set(SF_VEC + TP_VEC)
    ids, ed, ns = {}, defaultdict(list), defaultdict(list)
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("vector "):
                tok = shlex.split(line)
                m = re.search(r"loRaNodes\[(\d+)\]", tok[2])
                if m and tok[3] in ed_names:
                    ids[tok[1]] = ("ed", (int(m.group(1)), tok[3]))
                elif "networkServer" in tok[2]:
                    for kind, prefixes in NS_KINDS.items():
                        if tok[3].startswith(prefixes):
                            ids[tok[1]] = ("ns", (kind, tok[1]))
            elif line[:1].isdigit():
                tok = line.split()
                key = ids.get(tok[0])
                if key and len(tok) >= 4:
                    (ed if key[0] == "ed" else ns)[key[1]].append((float(tok[2]), float(tok[3])))
    by_kind = defaultdict(list)
    for (kind, _), vals in ns.items():
        by_kind[kind].append(vals)
    for kind in by_kind:
        by_kind[kind].sort(key=lambda v: v[0][0])
    return ed, by_kind


def series(ed_vec, ed):
    """[(timp, SF, putere)] pe cadru pentru un ED, din vectorii aplicatiei sau ai MAC-ului."""
    sf = next((ed_vec[(ed, n)] for n in SF_VEC if ed_vec.get((ed, n))), [])
    tp = next((ed_vec[(ed, n)] for n in TP_VEC if ed_vec.get((ed, n))), [])
    return [(t, int(s), p) for (t, s), (_, p) in zip(sf, tp)]


def snr_offsets(ed_vec, ns, n_ed):
    """{SF: [SNR - RSSI la fiecare decizie]}: SNR = marja + SNR cerut(SF) + 15 dB, cu SF-ul si RSSI-ul
    cadrului care a declansat decizia."""
    out = defaultdict(list)
    for e in range(min(n_ed, len(ns["margin"]), len(ns["rssi"]))):
        rows = series(ed_vec, e)
        rssi = ns["rssi"][e]
        for tm, m in ns["margin"][e]:
            fr = [r for r in rows if r[0] <= tm]
            rs = [x for x in rssi if x[0] <= tm]
            if fr and rs:
                out[fr[-1][1]].append(m + REQ_SNR[fr[-1][1]] + MARGIN_DB - rs[-1][1])
    return out


def changes(rows):
    """Cadrele la care (SF, putere) se schimba fata de cadrul anterior (primul cadru inclus)."""
    out = []
    for t, s, p in rows:
        if not out or (s, p) != (out[-1][1], out[-1][2]):
            out.append((t, s, p))
    return out


def analyse(dirpath, cfg, dists, out_dir, lines):
    found = []
    for v, title in VARIANTE:
        p = os.path.join(dirpath, v, cfg + ".vec")
        if os.path.isfile(p):
            found.append((v, title) + read_vec(p))
    if not found:
        return False
    lines.append("######## %s: ED-uri la %s m" % (cfg, ", ".join(str(d) for d in dists)))
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    fig, axes = plt.subplots(3, len(found), figsize=(4.6 * len(found), 8.6), sharex=True, sharey="row",
                             squeeze=False)
    for col, (v, title, ed_vec, ns) in enumerate(found):
        offsets = []
        for e, dist in enumerate(dists):
            if e < len(ns["margin"]) and e < len(ns["rssi"]):
                offsets.append(ns["margin"][e][0][1] + REQ_SNR[12] + MARGIN_DB - ns["rssi"][e][0][1])
        off = statistics.median(offsets) if offsets else float("nan")
        per_sf = snr_offsets(ed_vec, ns, len(dists))
        lines.append("== %s: SNR-ul serverului = RSSI %+.1f dB la SF12; pe SF: %s" % (
            title, off, ", ".join("SF%d %+.1f" % (sf, statistics.median(v)) for sf, v in sorted(per_sf.items()))))
        for e, dist in enumerate(dists):
            rows = series(ed_vec, e)
            if not rows:
                lines.append("  ED%d %5d m: fara vectorii SF / putere" % (e, dist))
                continue
            got = {int(s) for _, s in ns["seq"][e]} if e < len(ns["seq"]) else set()
            recv = [1.0 if i in got else 0.0 for i in range(len(rows))]
            ch = changes(rows)
            sf1, tp1 = first_command(dist, off) if not math.isnan(off) else (None, None)
            heard = ""
            if sf1 is not None:
                rssi1 = tp1 - path_loss(dist)
                heard = " (RSSI %.1f dBm, %s sensibilitatea SF%d, %.0f)" % (
                    rssi1, "peste" if rssi1 >= SENS_DBM[sf1] else "SUB", sf1, SENS_DBM[sf1])
            lines.append("  ED%d %5d m: %3d cadre, %3d primite (%.0f %%); %s; final SF%d, %g dBm" % (
                e, dist, len(rows), sum(recv), 100.0 * sum(recv) / len(rows),
                ", ".join("%.0f min SF%d %g" % (t / 60, s, p) for t, s, p in ch[1:]) or "nicio schimbare",
                rows[-1][1], rows[-1][2]))
            if sf1 is not None:
                lines.append("             regula, prima comanda: SF%d, %g dBm%s" % (sf1, tp1, heard))
            t = [r[0] / 3600 for r in rows]
            kw = dict(where="post", color=colors[e % len(colors)], linewidth=1.6)
            axes[0][col].step(t, [r[1] for r in rows], label="ED%d, %s" % (
                e, "%d m" % dist if dist < 1000 else "%g km" % (dist / 1000)), **kw)
            axes[1][col].step(t, [r[2] for r in rows], **kw)
            roll = [100.0 * sum(recv[max(0, i - WINDOW + 1):i + 1]) / len(recv[max(0, i - WINDOW + 1):i + 1])
                    for i in range(len(recv))]
            axes[2][col].step(t, roll, **kw)
        lines.append("")
        axes[0][col].set_title(title, fontsize=10)
        axes[2][col].set_xlabel("Timp (h)")
    axes[0][0].set_ylabel("SF")
    axes[0][0].set_yticks(range(7, 13))
    axes[0][0].set_ylim(6.5, 12.5)
    axes[1][0].set_ylabel("Puterea de emisie (dBm)")
    axes[1][0].set_ylim(0, 15.5)
    axes[2][0].set_ylabel("Cadre primite, ultimele 20 (%)")
    axes[2][0].set_ylim(-5, 105)
    for ax in axes.ravel():
        ax.grid(True, alpha=0.3)
    axes[0][-1].legend(fontsize=8, loc="center right")
    fig.suptitle("ADR pe server, configurația %s: SF-ul, puterea și livrarea fiecărui ED" % cfg, fontsize=11)
    fig.tight_layout()
    png = os.path.join(out_dir, "adr_sf_tp_%s.png" % cfg.lower())
    fig.savefig(png, dpi=150)
    plt.close(fig)
    lines.append("  -> %s" % png)
    lines.append("")
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis adr_straturi",
                                 description="ADR in scenariul simplu, pe variantele FLoRa")
    ap.add_argument("--dir", default=DEFAULT_DIR, help="folderul rularilor (implicit %s)" % DEFAULT_DIR)
    ap.add_argument("--out", default=None, help="folderul de iesire (implicit <dir>/analiza)")
    args = ap.parse_args(argv)
    out_dir = args.out or os.path.join(args.dir, "analiza")
    os.makedirs(out_dir, exist_ok=True)
    lines = ["ADR in scenariul simplu (tools/flora_straturi/adr/adr_simplu.ini): 5 ED-uri, pornire SF12 /",
             "14 dBm, o decizie la 20 de cadre. Schimbarile: minutul cadrului, SF, puterea (dBm).", ""]
    if not any([analyse(args.dir, cfg, dists, out_dir, lines) for cfg, dists in CONFIGURATII]):
        print("Nicio rulare in %s (bash ~/dev/scripturi/tools/flora_straturi/ruleaza_adr.sh)" % args.dir)
        return 1
    txt = os.path.join(out_dir, "adr_rezumat.txt")
    with open(txt, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("  -> %s" % txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
