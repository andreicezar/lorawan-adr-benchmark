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
# 2026-12-03: semnificația se notează z (σ e abaterea standard a umbririi, t pragul de retransmisii). Formele vechi
# ale σ-ului statistic („3,4 σ”, „|σ| < 3”, „σ ≈ 0,12”) nu mai au voie în niciun document, inclusiv nota de derivare
# și materialele comisiei, care primesc numai verificarea asta și NOI (lista VECHI e scrisă pentru cele șase de sus).
VECHI_RE = [r"\d\s*σ", r"\|σ\|", r"σ ≈", r"\| σ \|",     # a patra: o coloană de tabel numită σ
            r"\d+(?:[.,]\d+)?\s+(?:de\s+)?sigma\b", r"\b(?:un|one)\s+sigma\b",   # „sigma” spus în notele deck-ului
            r"[Mm]ătur"]   # 2026-12-03: „măturare” nu e corect în română (utilizatorul); se spune „baleiaj”
K = A + "prezentare/comisie/"
DOAR_RE = {"derivare": (D + "Derivarea_corectiilor_ADRopt.docx", "gen/Derivarea_corectiilor_ADRopt.docx"),
           "INTREBARI": (K + "INTREBARI.md", None), "CIFRE": (K + "CIFRE.md", None)}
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
         "de Bor și colaboratorii", "by Bor et al. with real devices",
         # 2026-12-03: terminologia documentelor în română (documente/TERMINOLOGIE.md)
         "timp în aer", "timpul în aer", "timpului în aer", "minim în aer", "rămân în aer", "Ciclul de funcționare",
         "ciclul de funcționare", "ciclului de funcționare", "ciclu de funcționare", "„ToA minim”",
         # 2026-12-03: rezultatul despre traficul confirmat e al modulului Van den Abeele, nu al ns-3-ului nostru
         "iar în ns-3 traficul pe downlink", "and in ns-3, downlink traffic",
         # 2026-12-03: etichetele Tabelului I spun și măsura fiecărui rând (utilizatorul le găsea neclare)
         "livrare ADRopt + limită − standard", "delivery ADRopt + budget − standard", "livrare ADRopt − standard",
         "Topologia de verificare, idem", "Verification topology, same", "topologia de verificare: idem",
         "idem, eroarea la SNR ≥ 0 dB", "same, error at SNR ≥ 0 dB", "Lucrarea originală: SNR pentru rata de eroare",
         "Original paper: SNR for error rate", "primul SNR cu DER < 0,01",
         # 2026-12-03: η folosit în secțiunea III înaintea definiției, „η = 32, 9,3%” citit ca un număr, perechi
         # ns-3 / FLoRa fără ordine spusă și energia în intervale (utilizatorul: „e confuz”)
         "fără efect la η = 8 (cel mult 0,1%", "without effect at η = 8 (at most 0.1%",
         "cu energie de la +6–10% la +31–77%", "with energy from +6–10% to +31–77%",
         "Baleiată în campania finală pe 500", "Swept in the final campaign on 500 devices"]
# (document, valoare veche, fragment din context) care apar voit
PERMISE = [(None, "82%", "82% dintre dispozitive"), (None, "82%", "82% of devices"), (None, "82%", "74–82%"),
           (None, "82%", "82% și 83%"), (None, "82%", "82% and 83%"), ("raport", "−1,14", "(−1,14 și +0,82) la"),
           ("raport", "1–1,5 dB", "trece de la 1–1,5 dB la 0–0,5 dB")]
# 2026-12-03: numai în articole (raportul le păstrează): articolul simplificat nu mai are campania lungă a pragului
# și fosta Fig. 9, deci are 11 figuri (documente/ARTICOL_2_SIMPLIFICARE.md)
VECHI_DOC = {"articol RO": ["Fig. 12", "analiză de varianță", "În interiorul acelei campanii lungi"],
             "articol EN": ["Fig. 12", "analysis of variance", "Within that long campaign"],
             # 2026-12-04: articolul 1 a apărut în IEEE Xplore; nu mai e „acceptat” și nu se citează cu titlul trimiterii
             "raport": ["Metodologie de validare între simulatoare"],
             "rezumat": ["A Cross-Simulator Validation Methodology"],
             "prezentare RO": ["SIITME 2026 (acceptată)"], "prezentare EN": ["SIITME 2026 paper (accepted)"]}
SIITME_DOI = "10.1109/SIITME71923.2026.11811431"   # 2026-12-04: referința completă a articolului 1
NOI = {"articol RO": ["3,19", "7,39", "−0,39 / −0,03", "Șapte nu se reproduc", "30–85%", "fereastră de codare de 32",
                      "65.000 s, circa 216", "40 dintre cele 2.437 de rulări refăcute", "−0,32", "+1,21", "+7,71",
                      "Fiecare dintre propunerile de nivel de rețea de mai sus",       # 2026-10-29: secțiunea II
                      "Un audit al codului, făcut după campanie",                       # 2026-11-22: abaterile
                      "Trei detalii ale implementărilor noastre",                       # din AUDIT_MODIFICARI §5
                      "Lucrarea originală nu spune cât de des decide ADRopt",
                      "Disponibilitatea codului și a datelor:",                        # 2026-12-01
                      "Lucrarea de față continuă lucrarea noastră anterioară",         # 2026-12-01: continuarea
                      "Verificarea la nivel fizic (din ",                              # articolului 1 (citarea e camp)
                      "github.com/andreicezar/lorawan-adr-benchmark (versiunea v1.0.0)",
                      "Timpul de emisie al unui cadru (în engleză time on air)",       # 2026-12-03
                      "ciclului de utilizare european (fracțiunea dintr-o oră",
                      "modelează captura și interferența dintre factorii de împrăștiere printr-o matrice teoretică",
                      "o găsește, în FLoRa, pentru comenzile ADR",
                      "nu filtrează polaritatea I/Q (neinversată la uplink, inversată la downlink",  # RP002
                      "SNR-ul de la care eroarea scade sub 0,01",                     # 2026-12-03: Tabelul I
                      "eroarea medie la SNR între 0 și +10 dB",
                      "diferența de livrare, ADRopt + limită − standard",
                      "Topologia de verificare (500 de dispozitive, rază dublă): idem",
                      "am adăugat o topologie de verificare, cu rol special",
                      "z este mărimea unei diferențe în erori standard, semnificativă de la z = 3",  # 12-03
                      "aceasta privește cel mult 0,1% dintre dispozitive",            # 12-03: fără η înainte de VII
                      # 2026-12-03: articolul simplificat (documente/ARTICOL_2_SIMPLIFICARE.md): termenii definiți
                      # la prima folosire, ordinea perechilor spusă o dată, fără campania lungă a pragului
                      "Lucrarea originală îl evaluează cu codare inter-pachet",
                      "Ținta însăși depinde de pierderile măsurate",
                      "Algoritmul standard, cu care comparăm ADRopt",
                      "Livrarea brută numără numai pachetele primite direct",
                      "Peste tot în lucrare, într-o pereche de valori prima este din ns-3",
                      "A patra: nici pragul t = 0,05 nu este un optim",
                      SIITME_DOI],                                                    # 2026-12-04: [7] completă
       "articol EN": ["3.19", "7.39", "−0.39 / −0.03", "Seven do not reproduce", "30–85%", "32-packet coding window",
                      "65,000 s, about 216", "40 of the 2,437 runs repeated after the decoder correction", "−0.32",
                      "+1.21", "+7.71",
                      "Each network-level proposal above is therefore evaluated",     # 2026-10-29: Section II
                      "A code audit after the campaign found smaller differences",    # 2026-11-22: abaterile
                      "Three details of our implementations depart",                  # din AUDIT_MODIFICARI §5
                      "The original paper does not state how often ADRopt decides",
                      "Code and data availability:",                                  # 2026-12-01
                      "This paper continues our previous work",                       # 2026-12-01: continuarea
                      "Physical-layer verification (from ",                           # articolului 1 (citarea e camp)
                      "github.com/andreicezar/lorawan-adr-benchmark (version v1.0.0)",
                      "models capture and interference between spreading factors with a theoretical matrix of thresholds",
                      "finds in FLoRa for ADR commands",
                      "SNR from which the error rate drops below 0.01",               # 2026-12-03: Table I
                      "mean error rate at SNR between 0 and +10 dB",
                      "delivery difference, ADRopt + budget − standard",
                      "Verification topology (500 devices, twice the radius): same",
                      "we added a verification topology with a special role",
                      "z is the size of a difference in standard errors, significant from z = 3",  # 12-03
                      "this concerns at most 0.1% of the devices",                    # 12-03: no η before VII
                      # 2026-12-03: the simplified article (documente/ARTICOL_2_SIMPLIFICARE.md)
                      "The original paper evaluates it with inter-packet coding",
                      "The target itself depends on the measured losses",
                      "The standard algorithm, against which we compare ADRopt",
                      "Raw delivery counts only the packets received directly",
                      "Throughout the paper, in a pair of values the first is from ns-3",
                      "Fourth: the threshold t = 0.05 is not an optimum either",
                      SIITME_DOI],                                                    # 2026-12-04: [7] complete
       "raport": ["−3,19", "7,39", "0,00–0,39", "Cinci nu se reproduc", "30–85%", "6.12", "fereastra de codare",
                  "+7,71", "−0,32", "+1,21", "71,86", "cinci exemple proprii",
                  "Lucrarea originală nu spune cât de des decide ADRopt",                 # 2026-11-22
                  "Aproximarea are o urmare pe care timpul de emisie real nu o are",
                  "Timpul de emisie (în engleză time on air, ToA)",                       # 2026-12-03
                  "Ciclul de utilizare (în engleză duty cycle) este definit de ANCOM",
                  "(un dispozitiv emite cel mult 1% din fiecare oră; definiția exactă",
                  "SNR-ul de la care eroarea scade sub 0,01",                           # 2026-12-03: tabelul
                  "eroarea medie la SNR între 0 și +10 dB",                             # de replicare
                  "diferența de livrare, ADRopt + limită − standard",
                  "topologia de verificare (500 de dispozitive, rază dublă): idem",
                  "Distincția folosește peste tot aceeași măsură",                     # 2026-12-03: z
                  "z este mărimea diferenței dintre două variante, exprimată în erori",
                  "apare din întâmplare, fără un efect real, în aproximativ 4% din cazuri",  # fără p: p e pierderea
                  "a fost aleasă prin baleiaj pe scenariul",                           # 2026-12-03: nu „măturare”
                  "Benchmarking”, publicată la SIITME 2026", SIITME_DOI],              # 2026-12-04: articolul 1
       "derivare": ["mărimea unei diferențe dintre două variante, în erori standard",     # 2026-12-03: z
                    "De la valori alese prin baleiaj la reguli de calcul"],               # 2026-12-03: nu „măturare”
       "INTREBARI": ["Fiecare diferență e raportată prin z, mărimea ei în erori standard",
                     "a apărut în IEEE Xplore, în volumul SIITME 2026 (pp. 43–50)",     # 2026-12-04
                     "11 pagini, 11 figuri, 31 de referințe verificate"],
       "CIFRE": ["z = mărimea unei diferențe în erori standard",
                 "publicat în IEEE Xplore (SIITME 2026, pp. 43–50, DOI " + SIITME_DOI,   # 2026-12-04
                 "11 pagini, 11 figuri, 31 de referințe", "~525 USD la 11"],
       "rezumat": ["0-0.5 dB", "1-2.5 dB", "4.1 and 0.4", "0.3 above it", "error in our FLoRa coding decoder",
                   "one decision per 20 frames",                                             # 2026-11-22
                   SIITME_DOI],                                                              # 2026-12-04
       "prezentare RO": ["0–0,5 dB", "1–2,5 dB", "99%", "7,39", "3,2 pp", "Ce am verificat după campania finală",
                         "30–85%", "citirea noastră a lucrării",                             # 2026-11-22
                         "măsurată experimental de Croce și colaboratorii",                  # 2026-11-24
                         "Timpul de emisie al unui cadru este durata",                       # 2026-12-03
                         "ciclul de utilizare de 1% (dispozitivul emite cel mult 1% din fiecare oră)",
                         "z = mărimea diferenței în erori standard; semnificativă de la z = 3",  # 2026-12-03: z
                         "z, mărimea diferenței în erori standard, e sub 1",
                         "ambele la peste 40 de erori standard",
                         "continuă lucrarea SIITME 2026 (publicată)"],                       # 2026-12-04
       "prezentare EN": ["0–0.5 dB", "1–2.5 dB", "99%", "7.39", "3.2 pp", "What we checked after the final campaign",
                         "30–85%", "our reading of the paper",                               # 2026-11-22
                         "measured experimentally by Croce et al.",                          # 2026-11-24
                         "The time on air of a frame is the time the transmitter occupies",  # 2026-12-03
                         "(the device transmits at most 1% of each hour)",
                         "z = size of the difference in standard errors; significant from z = 3",  # 2026-12-03
                         "z, the size of the difference in standard errors, is below 1",
                         "both above 40 standard errors",
                         "follows our SIITME 2026 paper (published)"]}                       # 2026-12-04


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


def text(cale):
    if cale.endswith(".md"):
        return open(cale, encoding="utf-8").read()
    return pptx_text(cale) if cale.endswith(".pptx") else docx_text(cale)


fis = PROIECT
proba = len(sys.argv) > 2 and sys.argv[1] == "--proba"
if proba:
    fis = {k: sys.argv[2].rstrip("/") + "/" + v for k, v in PROBA.items()}
doar_re = {k: (sys.argv[2].rstrip("/") + "/" + pr if proba and pr else p) for k, (p, pr) in DOAR_RE.items()}
rau = 0
for nume, cale in list(fis.items()) + list(doar_re.items()):
    txt = text(cale)
    for v in VECHI_RE:
        for m in re.finditer(v, txt):
            ctx = txt[max(0, m.start() - 90):m.end() + 60].replace("\n", " / ")
            print("VECHI  %-14s %-28r … %s …" % (nume, v, ctx))
            rau += 1
    for v in NOI.get(nume, []):
        if v not in txt:
            print("LIPSA  %-14s %r" % (nume, v))
            rau += 1
    if nume in doar_re:
        continue
    for v in VECHI + VECHI_DOC.get(nume, []):
        for m in re.finditer(re.escape(v), txt):
            ctx = txt[max(0, m.start() - 90):m.end() + 60].replace("\n", " / ")
            if any((doc is None or doc == nume) and v == vv and frag in ctx for doc, vv, frag in PERMISE):
                continue
            print("VECHI  %-14s %-28r … %s …" % (nume, v, ctx))
            rau += 1
print("probleme: %d (%s)" % (rau, "documentele din proiect" if fis is PROIECT else sys.argv[2]))
sys.exit(1 if rau else 0)
