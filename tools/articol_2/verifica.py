# Cauta in documentele articolului 2 cifrele vechi (care nu mai trebuie sa apara) si pe cele noi (care trebuie sa
# apara), dupa actualizarea din 2026-10-24 (FLoRa cu decodorul corectat, verificarea ns-3 cu plasa fidela,
# diferentele declarate). Textul: paragrafe + celule de tabel (docx), runs din slide-uri si note (pptx).
#   python3 verifica.py                 documentele din proiect (dupa ce le reface utilizatorul)
#   python3 verifica.py --proba FOLDER  iesirile din proba.sh
# Valorile vechi care apar voit (alte marimi cu aceeasi valoare, istoricul din raport 6.11 / 6.12) sunt in PERMISE.
import re
import sys
import zipfile

from docx import Document

A, D = "/home/andrei/dev/articol_2/", "/home/andrei/dev/documente/"
PROIECT = {"articol RO": A + "Articol2_ADRopt_IEEE_RO.docx", "articol EN": A + "Articol2_ADRopt_IEEE_EN.docx",
           "raport": D + "RAPORT_ADRopt_UTCN.docx", "rezumat": A + "I_O_Puiu_Abstract_SIITME2026_EN.docx",
           "prezentare RO": A + "prezentare/Prezentare_ADRopt_RO.pptx",
           "prezentare EN": A + "prezentare/Prezentare_ADRopt_EN.pptx"}
PROBA = {"articol RO": "Articol2_RO.docx", "articol EN": "Articol2_EN.docx", "raport": "RAPORT.docx",
         "rezumat": "Abstract_EN.docx", "prezentare RO": "Prezentare_RO.pptx", "prezentare EN": "Prezentare_EN.pptx"}
VECHI = ["cel mult 1,2 puncte", "within 1.2 percentage", "9,44", "9.44", "−1,14", "−1.14", "+8,66", "+8.66",
         "+0,78", "+0.78", "−0,84", "−0.84", "0,00–0,15", "0.00–0.15", "— 200 de pachete per dispozitiv —",
         "— 200 packets per device —", "1–1,5 dB", "1-1.5 dB", "1–1.5 dB", "1–4 dB", "1-4 dB", "4,4 în FLoRa",
         "4.4 more in FLoRa", "4.1 and 4.4", "2,1 peste", "2.1 above", "Șase nu se reproduc", "Six do not reproduce",
         "Patru dintre cele cinci", "Four of the five", "egalează standardul în ambele", "matches the standard in both",
         "82%", "3,94", "3.94", "6,49", "6.49", "+37 … +69%", "37–69%", "37 până la 69%", "37 to 69%", "1,68 în FLoRa",
         "1.68 in FLoRa", "cu 9 până la 11", "by 9 to 11", "0,96 în FLoRa", "0.96 in FLoRa", "2,3 în FLoRa",
         "2.3 in FLoRa", "22% / +31%", "22% și 31%", "22% and 31%", "patru exemple proprii",
         # 2026-11-22: cadența de 20 de cadre e citirea noastră, nu a lucrării (AUDIT_MODIFICARI.md 1.3, punctul 1)
         "cadența lucrării", "the paper's cadence", "Lucrarea originală ia o decizie ADR",
         "takes one ADR decision per 20 frames", "lucrarea originală decide o dată la 20",
         # 2026-11-24: pragul de ~1 dB din FLoRa e tabelul lui Croce et al. 2018 (SX1272), nu al lui Bor et al. 2016
         "de Bor și colaboratorii", "by Bor et al. with real devices"]
# (document, valoare veche, fragment din context) care apar voit
PERMISE = [(None, "82%", "82% dintre dispozitive"), (None, "82%", "82% of devices"), (None, "82%", "74–82%"),
           (None, "82%", "82% și 83%"), ("raport", "−1,14", "(−1,14 și +0,82) la"),
           ("raport", "1–1,5 dB", "trece de la 1–1,5 dB la 0–0,5 dB")]
NOI = {"articol RO": ["3,19", "7,39", "0,00–0,39", "Șapte nu se reproduc", "30–85%", "fereastră de codare de 32",
                      "65.000 s, circa 216", "40 diferă", "−0,32", "+1,21", "+7,71",
                      "Fiecare dintre propunerile de nivel de rețea de mai sus",       # 2026-10-29: secțiunea II
                      "Un audit al codului, făcut după campanie",                       # 2026-11-22: abaterile
                      "Trei detalii ale implementărilor noastre",                       # din AUDIT_MODIFICARI §5
                      "Lucrarea originală nu spune cât de des decide ADRopt",
                      "Disponibilitatea codului și a datelor:",                        # 2026-12-01
                      "github.com/andreicezar/lorawan-adr-benchmark (versiunea v1.0.0)"],
       "articol EN": ["3.19", "7.39", "0.00–0.39", "Seven do not reproduce", "30–85%", "32-packet coding window",
                      "65,000 s, about 216", "40 differ", "−0.32", "+1.21", "+7.71",
                      "Each network-level proposal above is therefore evaluated",     # 2026-10-29: Section II
                      "A code audit after the campaign found smaller differences",    # 2026-11-22: abaterile
                      "Three details of our implementations depart",                  # din AUDIT_MODIFICARI §5
                      "The original paper does not state how often ADRopt decides",
                      "Code and data availability:",                                  # 2026-12-01
                      "github.com/andreicezar/lorawan-adr-benchmark (version v1.0.0)"],
       "raport": ["−3,19", "7,39", "0,00–0,39", "Cinci nu se reproduc", "30–85%", "6.12", "fereastra de codare",
                  "+7,71", "−0,32", "+1,21", "71,86", "cinci exemple proprii",
                  "Lucrarea originală nu spune cât de des decide ADRopt",                 # 2026-11-22
                  "Aproximarea are o urmare pe care timpul în aer real nu o are"],
       "rezumat": ["0-0.5 dB", "1-2.5 dB", "4.1 and 0.4", "0.3 above it", "error in our FLoRa coding decoder",
                   "one decision per 20 frames"],                                            # 2026-11-22
       "prezentare RO": ["0–0,5 dB", "1–2,5 dB", "99%", "7,39", "3,2 pp", "Ce am verificat după campania finală",
                         "30–85%", "citirea noastră a lucrării",                             # 2026-11-22
                         "măsurată experimental de Croce și colaboratorii"],                 # 2026-11-24
       "prezentare EN": ["0–0.5 dB", "1–2.5 dB", "99%", "7.39", "3.2 pp", "What we checked after the final campaign",
                         "30–85%", "our reading of the paper",                               # 2026-11-22
                         "measured experimentally by Croce et al."]}                         # 2026-11-24


def docx_text(p):
    d = Document(p)
    out = [x.text for x in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            out.append(" | ".join(c.text for c in r.cells))
    return "\n".join(out)


def pptx_text(p):
    out = []
    with zipfile.ZipFile(p) as z:
        for n in sorted(z.namelist()):
            if re.match(r"ppt/(slides|notesSlides)/[^/]+\.xml$", n):
                out += re.findall(r"<a:t>(.*?)</a:t>", z.read(n).decode("utf-8"), re.S)
    return "\n".join(out)


fis = PROIECT
if len(sys.argv) > 2 and sys.argv[1] == "--proba":
    fis = {k: sys.argv[2].rstrip("/") + "/" + v for k, v in PROBA.items()}
rau = 0
for nume, cale in fis.items():
    txt = pptx_text(cale) if cale.endswith(".pptx") else docx_text(cale)
    for v in VECHI:
        for m in re.finditer(re.escape(v), txt):
            ctx = txt[max(0, m.start() - 90):m.end() + 60].replace("\n", " / ")
            if any((doc is None or doc == nume) and v == vv and frag in ctx for doc, vv, frag in PERMISE):
                continue
            print("VECHI  %-14s %-28r … %s …" % (nume, v, ctx))
            rau += 1
    for v in NOI.get(nume, []):
        if v not in txt:
            print("LIPSA  %-14s %r" % (nume, v))
            rau += 1
print("probleme: %d (%s)" % (rau, "documentele din proiect" if fis is PROIECT else sys.argv[2]))
sys.exit(1 if rau else 0)
