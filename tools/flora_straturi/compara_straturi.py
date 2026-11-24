"""Compara rezultatele validarii straturilor (valideaza_straturi.sh), 2026-10-15.

1. baza (FLoRa 1.3.2) fata de aflora0 (stratul AFLoRa cu valorile implicite): fiecare scalar comun trebuie
   sa fie identic; scalarii care exista doar in aflora0 trebuie sa fie statisticile adaugate de AFLoRa.
2. aflora0 fata de aflora (cu aflora.ini): cateva marimi cheie, medii pe repetari, una langa alta.

Folosire:  python3 -I ~/dev/scripturi/tools/flora_straturi/compara_straturi.py [--dir DIR]
Scrie raportul si in DIR/comparatie.txt.
"""
import argparse
import collections
import math
import pathlib
import re

# Statisticile adaugate de stratul AFLoRa (AFLORA.md); orice alt scalar nou e o surpriza.
AFLORA_SCALARI = {
    "numADRCommandReceived", "numAckReceivedNoRetry", "numSentConFrames", "numSentUnconFrames",
    "numAckReceived", "numAckSent", "numAckNotReceived", "numDroppedUpPackets", "numPckTxPending",
    "receivedPackets", "totalReceivedFrames1GW", "totalRcvdConfFrames1GW", "totalRcvdUnconfFrames1GW",
    "LoRa_GW_Frw_FramesRcvd", "LoRa_GW_DER_MAC", "LoRa_GW_CountPacketsNodes",
    "LoRa_MacFrameSent:count",
}
# Coada INET a NIC-ului: in stratul AFLoRa MAC-ul o goleste imediat (AFLORA.md), deci statisticile ei
# proprii (lungime, timp de asteptare) difera in mod asteptat; se raporteaza separat.
COADA_NIC = re.compile(r"\.LoRaNic\.queue$")
CHEIE = [  # (eticheta, modul regex, nume scalar, agregare)
    ("DER la server", r"networkServer\.app\[0\]$", "LoRa_NS_DER", "sum"),
    ("pachete trimise (ED)", r"loRaNodes\[\d+\]\.app\[0\]$", "sentPackets", "sum"),
    ("cadre trimise (ED)", r"loRaNodes\[\d+\]\.LoRaNic\.mac$", "numSent", "sum"),
    ("downlink-uri trimise (GW)", r"loRaGW\[\d+\]\.LoRaGWNic\.mac$", "GW_forwardedDown", "sum"),
    ("downlink-uri aruncate de DC (GW)", r"loRaGW\[\d+\]\.LoRaGWNic\.mac$", "GW_droppedDC", "sum"),
    ("coliziuni la GW", r"loRaGW\[\d+\]\.LoRaGWNic\.radio\.receiver$", "numCollisions", "sum"),
    ("comenzi ADR primite (ED)", r"loRaNodes\[\d+\]\.app\[0\]$", "receivedADRCommands", "sum"),
    ("SF final mediu", r"loRaNodes\[\d+\]\.app\[0\]$", "finalSF", "mean"),
    ("TP final mediu (dBm)", r"loRaNodes\[\d+\]\.app\[0\]$", "finalTP", "mean"),
]


def citeste_sca(path):
    """{(modul, scalar): valoare} dintr-un fisier .sca (fara prefixul retelei)."""
    out = {}
    with open(path, errors="replace") as f:
        for line in f:
            if not line.startswith("scalar "):
                continue
            m = re.match(r'scalar (\S+) ("(?:[^"\\]|\\.)*"|\S+) (\S+)', line)
            if not m:
                continue
            mod = m.group(1).split(".", 1)[1] if "." in m.group(1) else m.group(1)
            name = m.group(2).strip('"')
            try:
                val = float(m.group(3))
            except ValueError:
                continue
            out[(mod, name)] = val
    return out


def rulari(d):
    """{eticheta rulare: dict scalari} pentru un director de scenariu."""
    return {p.stem: citeste_sca(p) for p in sorted(d.glob("*.sca"))}


def egal(a, b):
    if math.isnan(a) and math.isnan(b):
        return True
    return a == b


def compara_implicite(root, scenariu, linii):
    b, a = root / "baza" / scenariu, root / "aflora0" / scenariu
    if not (b.is_dir() and a.is_dir()):
        linii.append(f"  {scenariu}: lipsesc rezultatele ({b} sau {a})")
        return True
    rb, ra = rulari(b), rulari(a)
    ok = True
    for run in sorted(set(rb) | set(ra)):
        if run not in rb or run not in ra:
            linii.append(f"  {scenariu}/{run}: lipseste intr-una din variante")
            ok = False
            continue
        sb, sa = rb[run], ra[run]
        comune = set(sb) & set(sa)
        dif_toate = [k for k in sorted(comune) if not egal(sb[k], sa[k])]
        dif_coada = [k for k in dif_toate if COADA_NIC.search(k[0])]
        dif = [k for k in dif_toate if not COADA_NIC.search(k[0])]
        doar_b = sorted(set(sb) - set(sa))
        noi = sorted(set(sa) - set(sb))
        surprize = [k for k in noi if k[1] not in AFLORA_SCALARI]
        stare = "IDENTIC" if not dif and not doar_b and not surprize else "DIFERIT"
        ok &= stare == "IDENTIC"
        linii.append(f"  {scenariu}/{run}: {stare}; {len(comune)} scalari comuni, {len(dif)} diferiti "
                     f"(+{len(dif_coada)} ai cozii NIC, asteptat), {len(noi)} noi "
                     f"(AFLoRa: {len(noi) - len(surprize)}), {len(doar_b)} lipsa in aflora0")
        for k in dif[:8]:
            linii.append(f"      diferit  {k[0]} {k[1]}: {sb[k]:g} -> {sa[k]:g}")
        for k in doar_b[:5]:
            linii.append(f"      lipsa    {k[0]} {k[1]}")
        for k in surprize[:5]:
            linii.append(f"      nou neasteptat {k[0]} {k[1]}")
    return ok


def agrega(scal, mod_re, nume, how):
    vals = [v for (m, n), v in scal.items() if n == nume and re.search(mod_re, m)]
    if not vals:
        return float("nan")
    return sum(vals) if how == "sum" else sum(vals) / len(vals)


def compara_aflora(root, scenariu, linii):
    a0, a = root / "aflora0" / scenariu, root / "aflora" / scenariu
    if not (a0.is_dir() and a.is_dir()):
        linii.append(f"  {scenariu}: lipsesc rezultatele ({a0} sau {a})")
        return
    r0, r1 = rulari(a0), rulari(a)
    linii.append(f"  {scenariu} ({len(r0)} / {len(r1)} repetari), media pe repetari:")
    linii.append(f"    {'marime':38s} {'implicit':>12s} {'aflora.ini':>12s}")
    for et, mod_re, nume, how in CHEIE:
        m0 = [agrega(s, mod_re, nume, how) for s in r0.values()]
        m1 = [agrega(s, mod_re, nume, how) for s in r1.values()]
        f = lambda xs: (sum(xs) / len(xs)) if xs else float("nan")
        linii.append(f"    {et:38s} {f(m0):12.4g} {f(m1):12.4g}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="/home/andrei/dev/rezultate/flora/validare_straturi")
    args = ap.parse_args()
    root = pathlib.Path(args.dir)
    scenarii = sorted({p.name for v in ("baza", "aflora0", "aflora") for p in (root / v).glob("*") if p.is_dir()})
    linii = [f"Validarea straturilor, {root}", "",
             "1. FLoRa 1.3.2 (baza) fata de stratul AFLoRa cu valorile implicite (aflora0):"]
    if not scenarii:
        linii.append(f"  nu exista rezultate in {root} (ruleaza intai valideaza_straturi.sh)")
    else:
        ok = all([compara_implicite(root, s, linii) for s in scenarii])
        linii.append(f"  verdict: {'valorile implicite pastreaza FLoRa 1.3.2' if ok else 'DIFERENTE, vezi mai sus'}")
    linii += ["", "2. Stratul AFLoRa: valori implicite fata de aflora.ini:"]
    for s in scenarii:
        compara_aflora(root, s, linii)
    text = "\n".join(linii)
    print(text)
    (root / "comparatie.txt").write_text(text + "\n")


if __name__ == "__main__":
    main()
