# Ajutor pentru modificarea prezentarii: build_prez_en.py traduce deck-ul RO fragment cu fragment (<a:t>) printr-un
# dictionar TR, iar notele schimbate se obtin cu _derive (o cheie veche, gasita dupa marcaje, plus inlocuiri exacte).
#   python3 prezentare.py cauta PPTX_RO MARCAJ...   fragmentele RO care contin un marcaj, cu traducerea lor din TR
#   python3 prezentare.py lipsa PPTX_RO             fragmentele RO fara traducere (si fara SKIP)
#   python3 prezentare.py derive                    fiecare _derive: cate chei se potrivesc (trebuie 1), inlocuiri lipsa
# Textul e luat ca in build_prez_en.py: XML brut, CRLF normalizat la LF. Numai citire; nu scrie nimic.
import re
import sys
import zipfile

SRC = "/home/andrei/dev/articol_2/prezentare/build_prez_en.py"
EXTRAGERE = ("if WORK.exists():\n    shutil.rmtree(WORK)\nWORK.mkdir(parents=True)\n"
             "with zipfile.ZipFile(SRC) as z:\n    z.extractall(WORK)\n")
# asertiunile din _derive, inlocuite la "derive" cu mesaje, ca sa apara toate problemele intr-o singura rulare
RAPORT = {"    assert len(old) == 1, (must_have, len(old))\n":
          "    if len(old) != 1:\n        print('CHEI %d pentru %r' % (len(old), must_have))\n        return\n",
          "        assert ro.count(a) == 1, a\n":
          "        if ro.count(a) != 1:\n            print('INLOCUIRE RO de %d ori: %r' % (ro.count(a), a[:90]))\n",
          "        assert en.count(a) == 1, a\n":
          "        if en.count(a) != 1:\n            print('INLOCUIRE EN de %d ori: %r' % (en.count(a), a[:90]))\n"}


def incarca(raporteaza):
    """TR si SKIP dupa toate actualizarile din build_prez_en.py, fara despachetare si fara traducere."""
    src = open(SRC, encoding="utf-8").read().split("missed, hits = [], 0")[0]
    assert EXTRAGERE in src and all(a in src for a in RAPORT), "build_prez_en.py s-a schimbat; actualizeaza prezentare.py"
    src = src.replace(EXTRAGERE, "")
    if raporteaza:
        for a, b in RAPORT.items():
            src = src.replace(a, b)
    g = {"__name__": "prezentare"}
    exec(compile(src, SRC, "exec"), g)
    return g["TR"], g["SKIP"]


def fragmente(pptx):
    with zipfile.ZipFile(pptx) as z:
        nume = [n for n in z.namelist() if re.match(r"ppt/(slides|notesSlides)/[^/]+\.xml$", n)]
        for n in sorted(nume, key=lambda x: (x.split("/")[1], int(re.findall(r"\d+", x.split("/")[-1])[0]))):
            for raw in re.findall(r"<a:t>(.*?)</a:t>", z.read(n).decode("utf-8"), re.S):
                yield n, raw.replace("\r\n", "\n").replace("\r", "\n")


if len(sys.argv) < 2 or sys.argv[1] not in ("cauta", "lipsa", "derive"):
    sys.exit(__doc__ or "folosire: prezentare.py cauta|lipsa|derive ...")
if sys.argv[1] == "derive":
    incarca(True)
    print("gata: fiecare problema de _derive e tiparita mai sus (nimic = toate gasesc exact o cheie)")
else:
    TR, SKIP = incarca(False)
    for n, t in fragmente(sys.argv[2]):
        if sys.argv[1] == "lipsa":
            if t.strip() and t not in TR and t not in SKIP:
                print("=== %s\nRO: %r\n" % (n, t))
        elif any(m in t for m in sys.argv[3:]):
            print("=== %s\nRO: %r\nEN: %r\n" % (n, t, TR.get(t, "<<LIPSA>>")))
