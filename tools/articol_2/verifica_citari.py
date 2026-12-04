# Verifica citarile articolelor 2 RO / EN: fiecare [n] din text (corp si tabele) trebuie sa fie un camp Zotero
# (ZOTERO_ITEM), nu text simplu. Facut pe 2026-12-03: citarea din Tabelul I („ca in [1]”) ramasese text, deci arata
# [1] in loc de numarul real al lucrarii originale in lista ([8]).
#   python3 verifica_citari.py                 articolele din proiect
#   python3 verifica_citari.py --proba FOLDER  iesirile din proba.sh
# Iese cu 1 daca gaseste o eticheta [n] in afara campurilor Zotero, un camp de citare fara eticheta [n] sau un
# camp Word simplu (fldSimple, adica o citare Word ramasa).
import re
import sys
import zipfile

A = "/home/andrei/dev/articol_2/"
PROIECT = {"articol RO": A + "Articol2_ADRopt_IEEE_RO.docx", "articol EN": A + "Articol2_ADRopt_IEEE_EN.docx"}
PROBA = {"articol RO": "Articol2_RO.docx", "articol EN": "Articol2_EN.docx"}
TOKEN = re.compile(r'<w:fldChar w:fldCharType="(begin|separate|end)"/>'
                   r'|<w:instrText(?:\s[^>]*)?>(.*?)</w:instrText>'
                   r'|<w:t(?:\s[^>]*)?>(.*?)</w:t>'
                   r'|(<w:fldSimple )', re.S)
ETICHETA = re.compile(r"\[\d{1,3}\]")


def verifica(cale):
    """(câmpuri ZOTERO_ITEM, câte au ca rezultat exact o etichetă [n], [(etichetă, context)] din textul aflat în afara
    câmpurilor Zotero, câmpuri fldSimple)."""
    x = zipfile.ZipFile(cale).read("word/document.xml").decode("utf-8")
    stiva, campuri, etichete, simple, afara = [], 0, 0, 0, []
    for m in TOKEN.finditer(x):
        fel, instr, t, fs = m.groups()
        if fs:
            simple += 1
        elif fel == "begin":
            stiva.append({"instr": "", "rezultat": False, "text": ""})
        elif fel == "separate":
            if stiva:
                stiva[-1]["rezultat"] = True
        elif fel == "end":
            if stiva:
                f = stiva.pop()
                if "ZOTERO_ITEM" in f["instr"]:
                    campuri += 1
                    etichete += bool(ETICHETA.fullmatch(f["text"].strip()))
        elif instr is not None:
            if stiva:
                stiva[-1]["instr"] += instr
        elif t is not None:
            if stiva and stiva[-1]["rezultat"]:
                stiva[-1]["text"] += t
            if not any("ZOTERO_" in f["instr"] for f in stiva):
                afara.append(t)
    text = "".join(afara)
    libere = [(e.group(0), text[max(0, e.start() - 70):e.end() + 30]) for e in ETICHETA.finditer(text)]
    return campuri, etichete, libere, simple


fis = PROIECT
if len(sys.argv) > 2 and sys.argv[1] == "--proba":
    fis = {k: sys.argv[2].rstrip("/") + "/" + v for k, v in PROBA.items()}
rau = 0
for nume, cale in fis.items():
    campuri, etichete, libere, simple = verifica(cale)
    print("%-11s câmpuri Zotero de citare: %d (cu etichetă [n]: %d) | [n] ca text simplu: %d | fldSimple: %d"
          % (nume, campuri, etichete, len(libere), simple))
    for l, ctx in libere:
        print("   TEXT  %s  … %s …" % (l, ctx))
    rau += len(libere) + (campuri - etichete) + simple + (campuri == 0)
print("probleme: %d" % rau)
sys.exit(1 if rau else 0)
