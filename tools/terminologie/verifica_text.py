#!/usr/bin/env python3
"""Cauta termenii vechi si simbolurile englezesti in textul documentelor in romana dintr-o proba (docx: paragrafe +
tabele; pptx: slide-uri + note). Termenii aprobati: documente/TERMINOLOGIE.md.

    python3 verifica_text.py ~/dev/rezultate/proba_articol_2_<data>
    python3 verifica_text.py --proiect      # documentele din proiect, după ce le reface utilizatorul
"""
import re
import sys
import zipfile
from pathlib import Path

from docx import Document

TIPAR = re.compile(r"în aer|ciclu\w* de funcționare|\bToA\b|\bT_a\b|[Mm]ătur")   # 2026-12-03: „măturare” → „baleiaj”
PERMIS = ["(în engleză time on air, ToA)"]
# termenul: (folosirea, definiția); definiția trebuie să fie la prima folosire (același paragraf sau următorul, în docx;
# același slide, cu notele lui, în pptx)
TERMENI = {
    "timp de emisie": (re.compile(r"[Tt]imp(ul|ului)? de emisie"),
                       re.compile(r"în engleză time on air|este durata în care emițătorul|timpul de emisie e cât ocupă")),
    "ciclu de utilizare": (re.compile(r"[Cc]iclu(l|lui)? de utilizare"),
                           re.compile(r"în engleză duty cycle|fracțiunea dintr-o oră|din fiecare oră")),
}
# nu contează: rezumatul, cuvintele cheie, titlurile numerotate și cuprinsul; definiția vine în corpul textului
SARIT = re.compile(r"^\s*(Abstract|Rezumat|Index Terms|Cuvinte cheie)|^\s*\d+(\.\d+)*\.?\s+\S.{0,110}$")


def text_docx(p):
    d = Document(p)
    out = [x.text for x in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            out.append(" | ".join(c.text for c in r.cells))
    return "\n".join(out)


def text_pptx(p):
    out = []
    with zipfile.ZipFile(p) as z:
        for n in sorted(z.namelist()):
            if re.fullmatch(r"ppt/(slides|notesSlides)/\w+\.xml", n):
                out += [m.group(1) for m in re.finditer(r"<a:t>(.*?)</a:t>", z.read(n).decode("utf-8"), re.S)]
    return "\n".join(out)


def prima_folosire(p):
    """Pentru fiecare termen: unde e folosit prima dată și unde e definit (paragraful, la docx; slide-ul, la pptx)."""
    if p.suffix == ".docx":
        W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        corp = Document(p).element.body
        blocuri = [(i, "".join(t.text or "" for t in par.iter(W + "t"))) for i, par in enumerate(corp.iter(W + "p"), 1)]
        blocuri = [(i, t) for i, t in blocuri if not SARIT.search(t)]
        toleranta, loc = 1, "§"
    else:
        from lxml import etree
        from pptx import Presentation
        blocuri = []
        for i, s in enumerate(Presentation(p).slides, 1):
            parti = [s._element] + ([s.notes_slide._element] if s.has_notes_slide else [])
            text = " ".join(" ".join(re.findall(r"<a:t>(.*?)</a:t>", etree.tostring(x, encoding="unicode"), re.S))
                            for x in parti)
            blocuri.append((i, text))
        toleranta, loc = 0, "slide "
    probleme = 0
    for nume, (folosire, definitie) in TERMENI.items():
        f = next(((i, t) for i, t in blocuri if folosire.search(t)), None)
        if f is None:
            continue
        d = next(((i, t) for i, t in blocuri if definitie.search(t)), None)
        bine = d is not None and d[0] <= f[0] + toleranta
        probleme += not bine
        m = folosire.search(f[1])
        ctx = f[1][max(0, m.start() - 40): m.end() + 30].replace("\n", " / ")
        print(f"   {nume}: prima folosire {loc}{f[0]} (…{ctx}…), definiția "
              f"{loc + str(d[0]) if d else 'lipsește'} → {'ok' if bine else 'ATENȚIE'}")
        if not bine:
            for i, t in blocuri:
                if (d is None or i < d[0]) and folosire.search(t):
                    print(f"      {loc}{i}: {t[:110]}")
    return probleme


DEV = Path("/home/andrei/dev")
PROIECT = [DEV / "articol_2/Articol2_ADRopt_IEEE_RO.docx", DEV / "documente/RAPORT_ADRopt_UTCN.docx",
           DEV / "articol_2/prezentare/Prezentare_ADRopt_RO.pptx",
           DEV / "articol_2/prezentare/Prezentare_ADRopt_RO_comisie.pptx",
           DEV / "documente/Derivarea_corectiilor_ADRopt.docx"]


def main():
    if sys.argv[1] == "--proiect":
        ro = PROIECT
    else:
        T = Path(sys.argv[1])
        ro = [T / "Articol2_RO.docx", T / "RAPORT.docx", T / "Prezentare_RO.pptx", T / "Prezentare_RO_comisie.pptx"]
        ro += sorted(T.glob("gen/Derivarea*.docx"))
    total = 0
    for p in ro:
        if not p.exists():
            print(f"lipsește: {p.name}")
            continue
        text = text_docx(p) if p.suffix == ".docx" else text_pptx(p)
        gasite = []
        for m in TIPAR.finditer(text):
            ctx = text[max(0, m.start() - 50): m.end() + 30].replace("\n", " / ")
            if not any(x in ctx for x in PERMIS):
                gasite.append(ctx)
        total += len(gasite)
        print(f"{p.name}: {len(gasite)}")
        for c in gasite:
            print("   …" + c + "…")
        total += prima_folosire(p)
    print("total:", total)


if __name__ == "__main__":
    main()
