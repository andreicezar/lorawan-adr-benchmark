# Compara articolele RO si EN din doua probe (proba.sh): textul paragrafelor si al tabelelor, sursele din
# customXml si lista de referinte memorata (controlul de continut „Bibliografie”, inainte de F9, sau, din
# 2026-12-03, campul Zotero ZOTERO_BIBL).
#   python3 compara_probe.py PROBA_VECHE PROBA_NOUA
# Facut pe 2026-12-03, la paranteza despre polaritatea I/Q (articolul EN trebuia sa iasa identic).
import re
import sys
import zipfile

from docx import Document

FISIERE = ["Articol2_EN.docx", "Articol2_RO.docx"]


CITARE = re.compile(r"\[\d{1,3}\]")


def text(p):
    """Textul corpului, fără etichetele [n] ale citărilor și fără lista de referințe.

    Câmpurile CITATION ale lui Word (până în 2026-12-03) nu intră în textul python-docx, cele Zotero intră; fără
    etichete, cele două forme se pot compara."""
    d = Document(p)
    out = [CITARE.sub("", x.text) for x in d.paragraphs if x.style.name != "Bibliography"]
    for t in d.tables:
        for r in t.rows:
            out.append(" | ".join(c.text for c in r.cells))
    return out


def surse(p):
    with zipfile.ZipFile(p) as z:
        return re.findall(r"<b:Tag>(.*?)</b:Tag>", z.read("customXml/item1.xml").decode("utf-8"))


def _text_xml(par):
    par = re.sub(r"<w:instrText[^>]*>.*?</w:instrText>", "", par, flags=re.S)
    par = re.sub(r"<w:tab/>", "<w:t>\t</w:t>", par)
    return "".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", par, re.S))


def bibliografie(p):
    """Lista de referințe memorată: controlul „Bibliografie” (câmpul Word) sau câmpul ZOTERO_BIBL."""
    with zipfile.ZipFile(p) as z:
        x = z.read("word/document.xml").decode("utf-8")
    m = re.search(r'<w:alias w:val="Bibliografie"/>.*?</w:sdt>', x, re.S)
    if m:
        par = re.findall(r"<w:p[ >].*?</w:p>", m.group(0), re.S)
    else:
        par, inside = [], False
        for q in re.findall(r"<w:p[ >].*?</w:p>", x, re.S):
            inside = inside or "ZOTERO_BIBL" in q
            if inside:
                par.append(q)
                if 'w:fldCharType="end"' in q:
                    break
    return [t for t in (_text_xml(q) for q in par) if t.strip()]


def diferente(a, b):
    n = max(len(a), len(b))
    return [(i, a[i] if i < len(a) else None, b[i] if i < len(b) else None)
            for i in range(n) if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None)]


veche, noua = sys.argv[1].rstrip("/"), sys.argv[2].rstrip("/")
for f in FISIERE:
    a, b = veche + "/" + f, noua + "/" + f
    print("==", f)
    for nume, fa, fb in (("text", text(a), text(b)), ("bibliografie", bibliografie(a), bibliografie(b))):
        d = diferente(fa, fb)
        print("  %s: %d -> %d intrari, %d diferite" % (nume, len(fa), len(fb), len(d)))
        for i, x, y in d[:6]:
            print("    #%d" % i)
            print("      vechi:", (x or "—")[:400])
            print("      nou:  ", (y or "—")[:400])
    sa, sb = surse(a), surse(b)
    print("  surse customXml: %d -> %d | noi: %s | scoase: %s"
          % (len(sa), len(sb), sorted(set(sb) - set(sa)), sorted(set(sa) - set(sb))))
