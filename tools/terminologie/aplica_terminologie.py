#!/usr/bin/env python3
"""Aplica terminologia romaneasca aprobata pe 2026-12-03 (documente/TERMINOLOGIE.md) in generatoarele documentelor
in romana: „timp in aer” -> „timp de emisie”, „ciclu de functionare” -> „ciclu de utilizare”, simbolurile
ToA -> C (costul) si T_a -> T_e (timpul de emisie), plus definitiile la prima aparitie.

Intai inlocuirile punctuale (fiecare cu numarul exact de aparitii verificat), apoi cele generale. Raporteaza ce
a ramas si masoara cele doua casete de pe slide-uri care se schimba. Fara --scrie nu scrie nimic.

    python3 aplica_terminologie.py            # numai raportul
    python3 aplica_terminologie.py --scrie    # scrie, cu copii in ~/dev/rezultate/terminologie/backup_<data>/

Aplicat pe 2026-12-03 (copii in ~/dev/rezultate/terminologie/backup_20261203_085545/). E de o singura folosire: rulat
din nou, se opreste la prima inlocuire punctuala, care nu-si mai gaseste textul, fara sa scrie nimic. Dupa el s-au
corectat de mana 7 aparitii rupte intre doua siruri (1 in articol, 6 in raport) si, dupa verificarea primei folosiri
(verifica_text.py), forma scurta a ciclului de utilizare din introducerea raportului si definitia timpului de emisie
din nota de derivare.
"""
import re
import shutil
import sys
import time
from pathlib import Path

DEV = Path("/home/andrei/dev")

GENERIC = [
    ("timp minim în aer", "timp de emisie minim"),
    ("timpul minim în aer", "timpul de emisie minim"),
    ("Timpul în aer", "Timpul de emisie"),
    ("timpului în aer", "timpului de emisie"),
    ("timpul în aer", "timpul de emisie"),
    ("timp în aer", "timp de emisie"),
    ("Ciclul de funcționare", "Ciclul de utilizare"),
    ("ciclului de funcționare", "ciclului de utilizare"),
    ("ciclul de funcționare", "ciclul de utilizare"),
    ("ciclu de funcționare", "ciclu de utilizare"),
]

RAPORT_DEF_TE = (
    'T("Timpul de emisie (în engleză time on air, ToA) al unui cadru LoRa este durata în care emițătorul "\n'
    '  "ocupă canalul radio cu acel cadru, de la începutul preambulului până la ultimul simbol al sarcinii "\n'
    '  "utile. Fișa de catalog a circuitului SX1276 îl dă ca sumă a duratelor preambulului și sarcinii "\n'
    '  "utile (Semtech):")\n'
    'T("T_e = (n_preambul + 4,25) · T_sim + n_sarcină · T_sim,   T_sim = 2^SF / BW", size=12, italic=True,\n'
    '  align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_before=6, space_after=0, spacing=1.0)\n'
    'T("n_sarcină = 8 + max(⌈(8·PL − 4·SF + 28 + 16·CRC − 20·IH) / (4·(SF − 2·DE))⌉ · (CR + 4), 0)", size=12,\n'
    '  italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_before=0, space_after=6, spacing=1.0)\n'
    'NOT([("T_e", "timpul de emisie al cadrului, în secunde"),\n'
    '     ("T_sim", "durata unui simbol LoRa, în secunde"),\n'
    '     ("n_preambul", "lungimea programată a preambulului, în simboluri; 8 în LoRaWAN"),\n'
    '     ("n_sarcină", "numărul de simboluri ale sarcinii utile"),\n'
    '     ("SF", "factorul de împrăștiere, întreg între 7 și 12"),\n'
    '     ("BW", "lățimea de bandă, în Hz; aici 125 kHz"),\n'
    '     ("PL", "numărul de octeți ai sarcinii utile LoRa, adică ai cadrului MAC LoRaWAN întreg: antet, "\n'
    '            "date și MIC"),\n'
    '     ("CR", "rata de codare: 1 pentru 4/5 … 4 pentru 4/8"),\n'
    '     ("CRC", "1 când sarcina are cod de verificare CRC, 0 altfel"),\n'
    '     ("IH", "0 cu antet explicit, 1 fără antet"),\n'
    '     ("DE", "1 cu optimizarea pentru rate mici, obligatorie la SF11 și SF12 cu 125 kHz; 0 altfel")])\n'
    'T("Timpul de emisie nu este timpul de propagare, d/c, în care unda parcurge distanța până la GW: la 5 km "\n'
    '  "acesta este de circa 17 µs, pe când un cadru de 28 de octeți la SF12 are un timp de emisie de circa "\n'
    '  "1,65 s. Cu N transmisii, timpul de emisie al pachetului este N · T_e.")\n'
)

RAPORT_DEF_CU = (
    'T("Ciclul de utilizare (în engleză duty cycle) este definit de ANCOM ca raportul, exprimat ca procent, "\n'
    '  "dintre timpul cumulat de funcționare al emițătorului, Σ(Ton), și perioada de observație Tobs, de o "\n'
    '  "oră (ANCOM). În banda 868–868,6 MHz, folosită de LoRaWAN în Europa, reglementarea admite, ca "\n'
    '  "alternativă la tehnicile de acces la spectru, o limită a ciclului de utilizare de 1%: suma timpilor "\n'
    '  "de emisie ai unui dispozitiv nu poate depăși 36 s într-o oră.")\n'
)

# (fisier, [(vechi, nou, aparitii)])
PUNCTUALE = {
    "articol_2/build_article2_ieee.py": [
        (' "de retransmisii astfel încât să atingă o rată-țintă de erori cu timp minim în aer. A fost "',
         ' "de retransmisii astfel încât să atingă o rată-țintă de erori cu timp de emisie minim. Timpul de "\n'
         ' "emisie al unui cadru (în engleză time on air) este durata în care emițătorul ocupă canalul radio "\n'
         ' "cu acel cadru, de la începutul preambulului până la ultimul simbol. A fost "', 1),
        ('în condițiile ciclului de funcționare european, care arată că "',
         'în condițiile ciclului de utilizare european (fracțiunea dintr-o oră "\n'
         ' "în care un dispozitiv emite, limitată la 1%), care arată că "', 1),
        ('cu o formulă proprie a timpului în aer, deci "\n "cadrele FLoRa rămân în aer cu 6–36% mai mult.',
         'cu o formulă proprie a timpului de emisie, deci "\n "timpul de emisie al cadrelor FLoRa e cu 6–36% mai mare.', 1),
        ('eq("ToA(SF, N) = 2^{SF − 7} ⋅ N")', 'eq("C(SF, N) = 2^{SF − 7} ⋅ N")', 1),
        ('p("unde N este numărul de transmisii ale aceluiași pachet, întreg între 1 și 3. Costul nu este o "',
         'p("unde C este costul configurației (SF, N), iar N numărul de transmisii ale aceluiași pachet, "\n'
         ' "întreg între 1 și 3. Costul nu este o "', 1),
        (' "minim în aer. Ambele mărimi — rata de erori și timpul în aer — sunt calculate, nu măsurate, iar "',
         ' "de emisie minim. Ambele mărimi — rata de erori și timpul de emisie — sunt calculate, nu măsurate, iar "', 1),
        (' "minim în aer fără să dea o formulă;', ' "de emisie minim fără să dea o formulă;', 1),
        ('un cadru care durează T_a, dispozitivul trebuie să tacă 99·T_a,',
         'un cadru care durează T_e, dispozitivul trebuie să tacă 99·T_e,', 1),
        ('eq("T_a(SF) ⋅ N ≤ d ⋅ T_p")', 'eq("T_e(SF) ⋅ N ≤ d ⋅ T_p")', 1),
        ('p("unde T_a(SF) este durata unui cadru la factorul de împrăștiere SF, în secunde, calculată după "',
         'p("unde T_e(SF) este timpul de emisie al unui cadru la factorul de împrăștiere SF, în secunde, calculat după "', 1),
        ('"admite numai configurațiile cu T_a(SF) · N ≤ 3 s"', '"admite numai configurațiile cu T_e(SF) · N ≤ 3 s"', 1),
    ],
    "articol_2/prezentare/build_prez_ro.js": [
        ('"ToA(SF, N) ∝ 2ˢᶠ⁻⁷ · N"', '"C(SF, N) = 2ˢᶠ⁻⁷ · N"', 1),
        ('"∝ „proporțional cu”   ·   SF ∈ {7 … 12},  N ∈ {1, 2, 3}"', '"C = costul   ·   SF ∈ {7 … 12},  N ∈ {1, 2, 3}"', 1),
        ('"Criteriul „ToA minim” este din lucrarea originală; relația de mai sus este ordonarea din implementarea noastră, '
         'proporțională cu durata reală a cadrului."',
         '"Criteriul „timp de emisie minim” este din lucrarea originală; costul C este ordonarea din implementarea noastră, '
         'proporțională cu timpul de emisie real al pachetului."', 1),
        ('"T_a(SF) · N ≤ d · T_p"', '"T_e(SF) · N ≤ d · T_p"', 1),
        ('alegerea configurației valide cu timpul minim în aer, dar nu dă o formă închisă pentru acest timp.',
         'alegerea configurației valide cu timpul de emisie minim, dar nu dă o formă închisă pentru acest timp. Timpul de '
         'emisie al unui cadru este durata în care emițătorul ocupă canalul radio cu el, de la începutul preambulului până '
         'la ultimul simbol.', 1),
        ('canal urban realist, ciclul de funcționare de 1%.',
         'canal urban realist, ciclul de utilizare de 1% (dispozitivul emite cel mult 1% din fiecare oră).', 1),
    ],
    "documente/build_raport_utcn.py": [
        ('T("Algoritmul alege apoi configurația cu timp minim în aer care satisface PER(SF, N) ≤ PER_țintă.")\n',
         'T("Algoritmul alege apoi configurația cu timp de emisie minim care satisface PER(SF, N) ≤ PER_țintă.")\n'
         + RAPORT_DEF_TE, 1),
        ('"subcapitolul 4.5.")\nT("Primele trei limitări au aceeași formă logică',
         '"subcapitolul 4.5.")\n' + RAPORT_DEF_CU + 'T("Primele trei limitări au aceeași formă logică', 1),
        ('T("ToA(SF, N) = 2^(SF − 7) · N"', 'T("C(SF, N) = 2^(SF − 7) · N"', 1),
        ('("ToA(SF, N)", "costul configurației (SF, N),', '("C(SF, N)", "costul configurației (SF, N),', 1),
        ('ToA(SF, 2) = 2 · ToA(SF, 1)', 'C(SF, 2) = 2 · C(SF, 1)', 1),
        ('după un cadru care durează T_a, trebuie să tacă 99·T_a.', 'după un cadru care durează T_e, trebuie să tacă 99·T_e.', 1),
        ('"ToA(SF, N) = 2^(SF − 7) · N, ordonează', '"C(SF, N) = 2^(SF − 7) · N, ordonează', 1),
        ('T_a(SF) · N ≤ d · T_p, unde T_a(SF) se calculează', 'T_e(SF) · N ≤ d · T_p, unde T_e(SF) se calculează', 1),
        ('"admite numai configurațiile cu T_a(SF) · N ≤ 1% · 300 s = 3 s"',
         '"admite numai configurațiile cu T_e(SF) · N ≤ 1% · 300 s = 3 s"', 1),
        ('"în aer pe interval încape în buget, T_a(SF) · N ≤ d · T_p, cu d = 0,01 și T_p = 300 s, adică "',
         '"de emisie pe interval încape în buget, T_e(SF) · N ≤ d · T_p, cu d = 0,01 și T_p = 300 s, adică "', 1),
        (' "vol. 11, nr. 1, art. 164, 2022.",\n "Bor, M., Roedig',
         ' "vol. 11, nr. 1, art. 164, 2022.",\n'
         ' "ANCOM (Autoritatea Națională pentru Administrare și Reglementare în Comunicații), „Reglementare "\n'
         ' "tehnică pentru interfața radio privind dispozitive radio de proximitate (cu rază mică de acțiune) "\n'
         ' "nespecifice”, RO-IR SRD-01, ediția 4, 2022.",\n'
         ' "Bor, M., Roedig', 1),
        (' "Slabicki, M., Premsankar, G.,',
         ' "Semtech Corporation, „SX1276/77/78/79 – 137 MHz to 1020 MHz Low Power Long Range Transceiver”, "\n'
         ' "fișă de catalog, rev. 7, mai 2020.",\n'
         ' "Slabicki, M., Premsankar, G.,', 1),
    ],
    "documente/build_derivare.js": [
        ("t: 'ToA ∝ 2^(SF", "t: 'timp de emisie ∝ 2^(SF", 1),
    ],
    "articol_2/build_fig_bilant.py": [
        ('Comenzi pierdute la gateway (ciclul de\\nfuncționare)', 'Comenzi pierdute la gateway (ciclul de\\nutilizare)', 1),
        ('"nc": "Cost = 2 (codarea) × NbTrans × ToA(SF) / ToA(SF7), cu SF-ul și NbTrans de la sfârșitul "',
         '"nc": "Cost = 2 (codarea) × NbTrans × T_e(SF) / T_e(SF7), unde T_e e timpul de emisie al unui cadru, "\n'
         '              "cu SF-ul și NbTrans de la sfârșitul "', 1),
    ],
    "articol_2/build_figures_ro.py": [],
}

RAMAS = re.compile(r"în aer|ciclu\w* de\s*(\\n)?funcționare|\bToA\b|\bT_a\b")
PERMIS = ("durata de funcționare", "punctul de funcționare")


def masoara():
    try:
        from PIL import ImageFont
    except ImportError:
        print("PIL lipsește; nu măsor casetele")
        return

    def randuri(text, font, latime_pt):
        out, cur = [], ""
        for w in text.split(" "):
            t = (cur + " " + w) if cur else w
            if font.getlength(t) <= latime_pt * 100:
                cur = t
            else:
                out.append(cur)
                cur = w
        out.append(cur)
        return len(out)

    F = "/mnt/c/Windows/Fonts/"
    cazuri = [
        ("slide 5, explicația costului", "calibri.ttf", 12.5, 5.05, 18, 0.85,
         "Criteriul „ToA minim” este din lucrarea originală; relația de mai sus este ordonarea din implementarea "
         "noastră, proporțională cu durata reală a cadrului.",
         "Criteriul „timp de emisie minim” este din lucrarea originală; costul C este ordonarea din implementarea "
         "noastră, proporțională cu timpul de emisie real al pachetului."),
        ("slide 6, titlul cardului 2", "cambriab.ttf", 15.5, 2.3, 19, 0.72,
         "Cost numai pe timpul în aer", "Cost numai pe timpul de emisie"),
    ]
    for nume, ff, pt, w_in, pas, h_in, vechi, nou in cazuri:
        font = ImageFont.truetype(F + ff, size=int(pt * 100))
        for eticheta, t in (("vechi", vechi), ("nou", nou)):
            n = randuri(t, font, w_in * 72)
            print(f"  {nume}, {eticheta}: {n} rânduri, {n * pas:.0f} din {h_in * 72:.0f} pt")


def main():
    scrie = "--scrie" in sys.argv
    backup = DEV / "rezultate" / "terminologie" / ("backup_" + time.strftime("%Y%m%d_%H%M%S"))
    for rel, punctuale in PUNCTUALE.items():
        p = DEV / rel
        text = p.read_text(encoding="utf-8")
        orig = text
        print(f"== {rel}")
        for vechi, nou, n in punctuale:
            c = text.count(vechi)
            if c != n:
                sys.exit(f"  OPRIT: {vechi[:70]!r} apare de {c} ori, aștept {n}; nu am scris nimic")
            text = text.replace(vechi, nou)
        print(f"  punctuale: {len(punctuale)}")
        for a, b in GENERIC:
            c = text.count(a)
            if c:
                print(f"  {a!r} → {b!r}: {c}")
                text = text.replace(a, b)
        for i, linie in enumerate(text.split("\n"), 1):
            for m in RAMAS.finditer(linie):
                ctx = linie[max(0, m.start() - 40): m.end() + 40]
                if not any(x in ctx for x in PERMIS):
                    print(f"  rămas, r. {i}: …{ctx.strip()}…")
        if scrie and text != orig:
            (backup / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, backup / rel)
            p.write_text(text, encoding="utf-8")
            print("  scris")
    print("== măsurători")
    masoara()
    print("backup:", backup if scrie else "(nimic scris, rulare de probă)")


if __name__ == "__main__":
    main()
