#!/usr/bin/env python3
"""Duratele rularilor de dinainte de cronometru, reconstituite din rezultate (2026-10-15).

  python3 -m lora_analysis durate [--rezultate <folder>] [--out <folder>]

Cronometrul (scripturi/tools/cronometru.sh) masoara rularile din 2026-10-15 incolo, in
rezultate/durate_rulari.tsv. Pentru cele de dinainte, duratele se scot din fisierele de rezultate:
  FLoRa  fiecare .sca are in antet momentul pornirii rularii (attr datetime), iar fisierul se scrie la sfarsitul
         ei, deci ora ultimei modificari e sfarsitul: durata pe simulare.
  ns-3   jurnalul fiecarei simulari (logs/<simulare>.log) se creeaza cand ea porneste, iar rezumatul ei
         (summaries/<simulare>.csv) se scrie la sfarsit: durata pe simulare (ora crearii prin statx; fara ea,
         ora scrierii jurnalului, daca e inaintea rezumatului).
Copiile nu dau durate:
  - o rulare FLoRa aflata in mai multe foldere se numara o data, cu cea mai veche ora de scriere (originalul);
  - un folder FLoRa ale carui fisiere s-au scris toate intr-un interval sub 5 % din intervalul pornirilor
    (copiat dupa rulare) se exclude, ca si o durata negativa sau mai lunga de 7 zile;
  - fisierele FLoRa dintr-o rescriere in masa se exclud: cel putin 20 de fisiere scrise in 2 minute, in orice
    foldere, cu porniri imprastiate pe peste o ora si cu peste o ora la cel putin jumatate dintre ele (copiere
    sau curatare a arhivei); din fereastra raman simularile sub 10 minute;
  - o simulare ns-3 al carei jurnal a fost creat dupa rezumat (folder copiat) n-are pornire si nu se numara.
O rulare oprita (SIGTERM) apare cu durata pana la oprire.
Scrie in --out (implicit --rezultate):
  durate_estimate.tsv  un rand pe simulare, FLoRa (tip estimat-flora) si ns-3 (tip estimat-ns3)
  durate_estimate.txt  rezumatul, pentru fiecare simulator: pe numarul de ED-uri (mediana si p90 pe simulare) si pe
                       folder / rulare (intervalul de la prima pornire la ultimul sfarsit, timpul activ in care a
                       rulat ceva, loturile separate de pauze de peste 10 minute, suma duratelor); folderele excluse
"""
import argparse
import os
import re
import statistics
import time
from collections import defaultdict

DEFAULT_REZ = "/home/andrei/dev/rezultate"
HEADER_END = ("scalar ", "statistic ", "par ", "vector ", "field ", "bin ", "attr unit")
NS3_DIR = re.compile(r".*_(\d{8})_(\d{6})$")
COPY_SHARE = 0.05
MAX_S = 7 * 86400
COLS = ["inceput", "sfarsit", "secunde", "durata", "tip", "simulator", "folder", "rulare", "configuratie",
        "ed", "pachete", "interval", "timp_simulat"]


def durata(s):
    s = int(round(s))
    if s >= 3600:
        return "%dh %02dm %02ds" % (s // 3600, s % 3600 // 60, s % 60)
    if s >= 60:
        return "%dm %02ds" % (s // 60, s % 60)
    return "%ds" % s


def iso(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def _unquote(v):
    v = v.strip()
    return v[1:-1].replace('\\"', '"') if len(v) >= 2 and v[0] == v[-1] == '"' else v


def sca_header(path):
    """Antetul unui .sca (OMNeT++ 5 / 6): run, datetime, configuratia, variabilele iteratiei, ED-urile etc."""
    h = {}
    with open(path, errors="replace") as f:
        for i, line in enumerate(f):
            if i > 600 or line.startswith(HEADER_END):
                break
            if line.startswith("run "):
                h["run"] = line[4:].strip()
            elif line.startswith("itervar "):
                parts = line[8:].rstrip("\n").split(" ", 1)
                if len(parts) == 2:
                    h.setdefault("itervars", {})[parts[0]] = _unquote(parts[1])
            elif line.startswith("attr "):
                parts = line[5:].rstrip("\n").split(" ", 1)
                if len(parts) == 2:
                    h.setdefault("attr_" + parts[0], _unquote(parts[1]))
            elif line.startswith("config "):
                parts = line[7:].rstrip("\n").split(" ", 1)
                if len(parts) == 2:
                    key, val = parts
                    for name, field in (("numberOfNodes", "ed"), ("numberOfPacketsToSend", "pachete"),
                                        ("timeToNextPacket", "interval"), ("sim-time-limit", "timp_simulat")):
                        if key.endswith(name) and field not in h:
                            h[field] = _unquote(val)
    # valorile date prin variabile de iteratie (${N=100,500}) vin din liniile itervar
    for field in ("ed", "pachete", "interval", "timp_simulat"):
        m = re.match(r"\$\{?(\w+)", h.get(field, ""))
        if m and m.group(1) in h.get("itervars", {}):
            h[field] = h["itervars"][m.group(1)]
    return h


def scan_flora(rez):
    """[(folder relativ, fisier, antet, inceput, sfarsit)] pentru toate .sca-urile din rezultate/flora."""
    out = []
    for root, _dirs, files in os.walk(os.path.join(rez, "flora")):
        for fn in files:
            if not fn.endswith(".sca"):
                continue
            p = os.path.join(root, fn)
            try:
                h = sca_header(p)
                t0 = time.mktime(time.strptime(h["attr_datetime"], "%Y%m%d-%H:%M:%S"))
                t1 = os.path.getmtime(p)
            except (KeyError, ValueError, OSError):
                continue
            out.append((os.path.relpath(root, rez), fn, h, t0, t1))
    return out


def is_copy(starts, ends):
    span_start = max(starts) - min(starts)
    return len(starts) >= 5 and span_start > 600 and (max(ends) - min(ends)) < COPY_SHARE * span_start


def mass_rewrites(rows, window=120.0, min_files=20, start_span=3600.0, long_s=3600.0, mark_s=600.0):
    """Indicii fisierelor scrise intr-o rescriere in masa (copiere, curatare a arhivei). O fereastra de window
    secunde cu cel putin min_files fisiere scrise, cu porniri imprastiate pe peste start_span secunde si in care
    cel putin jumatate dintre fisiere ar avea peste long_s secunde e o rescriere: o campanie adevarata termina in
    acelasi minut mai ales simulari scurte, pornite de curand (cu cateva lungi printre ele). Din fereastra se
    exclud numai fisierele cu peste mark_s secunde, ca simularile scurte terminate atunci sa ramana."""
    order = sorted(range(len(rows)), key=lambda i: rows[i][4])
    marked, j = set(), 0
    for i in range(len(order)):
        while rows[order[i]][4] - rows[order[j]][4] > window:
            j += 1
        if i - j + 1 < min_files:
            continue
        idx = order[j:i + 1]
        starts = [rows[k][3] for k in idx]
        if max(starts) - min(starts) <= start_span:
            continue
        durs = [rows[k][4] - rows[k][3] for k in idx]
        if 2 * sum(d > long_s for d in durs) >= len(durs):
            marked.update(k for k, d in zip(idx, durs) if d > mark_s)
    return marked


def _ns3_sizes(path):
    """(ED-uri, timp simulat) din primul rand al unui rezumat ns-3: coloanele nDevices si simTime_s."""
    import csv
    try:
        with open(path, newline="") as fh:
            row = next(csv.DictReader(fh), None) or {}
    except OSError:
        return "", ""
    simt = row.get("simTime_s") or ""
    return row.get("nDevices") or "", ("%gs" % float(simt)) if re.match(r"^[\d.e+-]+$", simt) else simt


def _birth_times(paths):
    """{cale: ora crearii fisierului} (statx, prin stat -c %W; 0 daca sistemul de fisiere nu o pastreaza)."""
    import subprocess
    out = {}
    if paths:
        r = subprocess.run(["xargs", "-0", "stat", "-c", "%W %n"], input="\0".join(paths).encode(),
                           capture_output=True)
        for line in r.stdout.decode(errors="replace").splitlines():
            t, _, p = line.partition(" ")
            try:
                out[p] = float(t)
            except ValueError:
                pass
    return out


def scan_ns3(rez):
    """[(folder relativ, pornirea rulatorului, [(simulare, inceput sau None, sfarsit, ED-uri, timp simulat)])]
    pentru folderele de rulare ns-3. Jurnalul unei simulari (logs/<simulare>.log) se creeaza cand ea porneste
    (redirectarea iesirii), iar rezumatul ei (summaries/<simulare>.csv) se scrie la sfarsit; fara ora crearii,
    ora scrierii jurnalului, daca e inaintea rezumatului (ns-3 scrie in jurnal numai la pornire)."""
    out = []
    base = os.path.join(rez, "ns3")
    for root, dirs, _files in os.walk(base):
        if root.count(os.sep) - base.count(os.sep) >= 3:
            dirs[:] = []
            continue
        for d in list(dirs):
            m = NS3_DIR.match(d)
            run = os.path.join(root, d)
            sdir, ldir = os.path.join(run, "summaries"), os.path.join(run, "logs")
            if not m or not os.path.isdir(sdir):
                continue
            dirs.remove(d)
            names = sorted(f[:-4] for f in os.listdir(sdir) if f.endswith(".csv") and not f.endswith("_nodes.csv"))
            if not names:
                continue
            logs = {n: os.path.join(ldir, n + ".log") for n in names if os.path.isfile(os.path.join(ldir, n + ".log"))}
            born = _birth_times(list(logs.values()))
            sims = []
            for n in names:
                summ = os.path.join(sdir, n + ".csv")
                t1 = os.path.getmtime(summ)
                t0 = None
                if n in logs:
                    b, lm = born.get(logs[n], 0.0), os.path.getmtime(logs[n])
                    if 0 < b < t1:
                        t0 = b
                    elif lm < t1 - 1:
                        t0 = lm
                ed, simt = _ns3_sizes(summ)
                sims.append((n, t0, t1, ed, simt))
            started = time.mktime(time.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S"))
            out.append((os.path.relpath(run, rez), started, sims))
    return out


def merge_intervals(iv, gap=600.0):
    """Intervalele (pornire, sfarsit) unite in loturi: doua intervale despartite de cel mult gap secunde intra in
    acelasi lot. Intoarce [(inceput, sfarsit)] pe lot."""
    seg = []
    for a, b in sorted(iv):
        if seg and a <= seg[-1][1] + gap:
            seg[-1][1] = max(seg[-1][1], b)
        else:
            seg.append([a, b])
    return [(a, b) for a, b in seg]


def pct(vals, q):
    v = sorted(vals)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis durate",
                                 description="duratele rularilor de dinainte de cronometru, din rezultate")
    ap.add_argument("--rezultate", default=DEFAULT_REZ, help="folderul rezultatelor (implicit %s)" % DEFAULT_REZ)
    ap.add_argument("--out", default=None, help="folderul de iesire (implicit --rezultate)")
    args = ap.parse_args(argv)
    out_dir = args.out or args.rezultate
    os.makedirs(out_dir, exist_ok=True)

    # ---- FLoRa: copiile (foldere copiate, rulari duplicate), apoi un rand pe simulare
    fl = scan_flora(args.rezultate)
    by_folder = defaultdict(list)
    for r in fl:
        by_folder[r[0]].append(r)
    copies = {f for f, rows in by_folder.items() if is_copy([r[3] for r in rows], [r[4] for r in rows])}
    rewritten = mass_rewrites(fl)
    rewritten_folders = defaultdict(int)
    for i in rewritten:
        rewritten_folders[fl[i][0]] += 1
    best = {}
    bad = 0
    for i, r in enumerate(fl):
        if r[0] in copies or i in rewritten:
            continue
        d = r[4] - r[3]
        if d < 0 or d > MAX_S:
            bad += 1
            continue
        key = r[2].get("run", r[0] + "/" + r[1])
        if key not in best or r[4] < best[key][4]:
            best[key] = r
    rows = []
    for folder, fn, h, t0, t1 in sorted(best.values(), key=lambda r: r[3]):
        cfg = " ".join(x for x in (h.get("attr_inifile", ""), h.get("attr_iterationvars", ""),
                                   "rep %s" % h["attr_repetition"] if "attr_repetition" in h else "") if x)
        rows.append([iso(t0), iso(t1), "%.0f" % (t1 - t0), durata(t1 - t0), "estimat-flora", "FLoRa", folder,
                     fn, cfg, h.get("ed", ""), h.get("pachete", ""), h.get("interval", ""),
                     h.get("timp_simulat", "")])

    # ---- ns-3: un rand pe simulare (cele cu pornirea cunoscuta)
    ns = scan_ns3(args.rezultate)
    ns_sims = []                      # (folder, simulare, inceput, sfarsit, ED-uri, timp simulat)
    for folder, _started, sims in sorted(ns, key=lambda r: r[1]):
        for n, t0, t1, ed, simt in sims:
            if t0 is not None and 0 <= t1 - t0 <= MAX_S:
                ns_sims.append((folder, n, t0, t1, ed, simt))
    for folder, n, t0, t1, ed, simt in sorted(ns_sims, key=lambda r: r[2]):
        rows.append([iso(t0), iso(t1), "%.0f" % (t1 - t0), durata(t1 - t0), "estimat-ns3", "ns-3", folder, n,
                     "", ed, "", "", simt])

    tsv = os.path.join(out_dir, "durate_estimate.tsv")
    with open(tsv, "w") as f:
        f.write("\t".join(COLS) + "\n")
        for r in rows:
            f.write("\t".join(str(x).replace("\t", " ") for x in r) + "\n")

    # ---- rezumatul
    lines = ["Duratele rularilor de dinainte de cronometru (python3 -m lora_analysis durate, %s)."
             % time.strftime("%Y-%m-%d %H:%M"),
             "Durata pe simulare. FLoRa: pornirea din antetul .sca, sfarsitul = ora scrierii lui. ns-3: pornirea =",
             "crearea jurnalului simularii, sfarsitul = scrierea rezumatului.",
             "Durata pe simulare e timp de perete: cu mai multe simulari in paralel pe aceeasi masina, fiecare merge",
             "mai incet decat singura.", ""]
    fl_rows = [r for r in best.values()]
    lines.append("== FLoRa, pe numarul de ED-uri (%d simulari; %d excluse ca durate imposibile)" % (len(fl_rows), bad))
    lines.append("  %8s %8s %12s %12s %12s   %s" % ("ED", "simulari", "mediana", "p90", "maxim", "pachete / interval"))
    by_ed = defaultdict(list)
    for r in fl_rows:
        by_ed[(r[2].get("ed", "?"), r[2].get("pachete", ""), r[2].get("interval", ""))].append(r[4] - r[3])
    def _ed_key(k):
        try:
            return (0, float(k[0]))
        except ValueError:
            return (1, 0.0)
    for k in sorted(by_ed, key=_ed_key):
        v = by_ed[k]
        if len(v) < 3:
            continue
        lines.append("  %8s %8d %12s %12s %12s   %s / %s" % (k[0], len(v), durata(statistics.median(v)),
                                                           durata(pct(v, 0.9)), durata(max(v)), k[1] or "-",
                                                           k[2] or "-"))
    lines += ["", "== FLoRa, pe folder (fara copii)",
              "  interval = de la prima pornire la ultimul sfarsit, cu pauzele dintre loturi; activ = cat timp a rulat",
              "  cel putin o simulare; loturi = rulari separate de pauze de peste 10 minute; suma = suma duratelor",
              "  simularilor (mai mare decat activ cand au rulat in paralel); +N = fisiere rescrise, fara durata",
              "  %-58s %12s %19s %12s %12s %6s %11s %12s" % ("folder", "simulari", "inceput", "interval", "activ",
                                                          "loturi", "mediana", "suma")]
    per_folder = defaultdict(list)
    for r in fl_rows:
        per_folder[r[0]].append(r)
    for folder in sorted(per_folder, key=lambda f: min(r[3] for r in per_folder[f])):
        rs = per_folder[folder]
        d = [r[4] - r[3] for r in rs]
        iv = [(r[3], r[4]) for r in rs]
        activ = sum(b - a for a, b in merge_intervals(iv, gap=0.0))
        n = "%d" % len(rs) + (" +%d" % rewritten_folders[folder] if rewritten_folders.get(folder) else "")
        lines.append("  %-58s %12s %19s %12s %12s %6d %11s %12s" % (
            folder, n, iso(min(r[3] for r in rs)), durata(max(r[4] for r in rs) - min(r[3] for r in rs)),
            durata(activ), len(merge_intervals(iv)), durata(statistics.median(d)), durata(sum(d))))
    n_fara = sum(1 for _f, _s, sims in ns for x in sims if x[1] is None)
    lines += ["", "== ns-3, pe numarul de ED-uri si timpul simulat (%d simulari; %d fara ora pornirii)"
              % (len(ns_sims), n_fara),
              "  pornirea = crearea jurnalului simularii (logs/<simulare>.log), sfarsitul = scrierea rezumatului",
              "  %8s %12s %8s %12s %12s %12s" % ("ED", "simulat", "simulari", "mediana", "p90", "maxim")]
    by_ed_ns = defaultdict(list)
    for _f, _n, t0, t1, ed, simt in ns_sims:
        by_ed_ns[(ed or "?", simt or "-")].append(t1 - t0)
    for k in sorted(by_ed_ns, key=lambda k: (_ed_key(k), k[1])):
        v = by_ed_ns[k]
        if len(v) < 3:
            continue
        lines.append("  %8s %12s %8d %12s %12s %12s" % (k[0], k[1], len(v), durata(statistics.median(v)),
                                                      durata(pct(v, 0.9)), durata(max(v))))
    lines += ["", "== ns-3, pe rulare (o rulare = un folder; aceleasi coloane ca la FLoRa)",
              "  %-72s %12s %19s %12s %12s %6s %11s %12s" % ("rulare", "simulari", "inceput", "interval", "activ",
                                                          "loturi", "mediana", "suma")]
    per_run = defaultdict(list)
    for x in ns_sims:
        per_run[x[0]].append(x)
    for folder, _started, sims in sorted(ns, key=lambda r: r[1]):
        rs = per_run.get(folder, [])
        fara = sum(1 for x in sims if x[1] is None)
        if not rs:
            lines.append("  %-72s %12s   (fara ora pornirii simularilor)" % (folder, "%d" % len(sims)))
            continue
        iv = [(x[2], x[3]) for x in rs]
        d = [b - a for a, b in iv]
        n = "%d" % len(rs) + (" +%d" % fara if fara else "")
        lines.append("  %-72s %12s %19s %12s %12s %6d %11s %12s" % (
            folder, n, iso(min(a for a, _ in iv)), durata(max(b for _, b in iv) - min(a for a, _ in iv)),
            durata(sum(b - a for a, b in merge_intervals(iv, gap=0.0))), len(merge_intervals(iv)),
            durata(statistics.median(d)), durata(sum(d))))
    excl = sorted(copies)
    lines += ["", "== Excluse (copii facute dupa rulare sau durate imposibile): %d foldere" % len(excl)]
    lines += ["  " + f for f in excl]
    lines += ["", "== Fisiere FLoRa rescrise in masa (ora scrierii nu e sfarsitul rularii), pe folder: %d fisiere"
              % len(rewritten)]
    lines += ["  %-58s %6d" % (f, n) for f, n in sorted(rewritten_folders.items())]
    txt = os.path.join(out_dir, "durate_estimate.txt")
    with open(txt, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:60]))
    print("...\n  -> %s\n  -> %s" % (tsv, txt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
