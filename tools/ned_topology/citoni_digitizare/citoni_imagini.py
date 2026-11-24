# Citoni 2022: extrage imaginile native ale figurilor 3, 4, 5 (pagini 6 si 7). Numai citire din PDF.
import sys
import fitz
pdf, outdir = sys.argv[1], sys.argv[2]
doc = fitz.open(pdf)
for pag, xref, nume in ((6, 34, "fig3"), (6, 35, "fig4"), (7, 47, "fig5")):
    pix = fitz.Pixmap(doc, xref)
    if pix.n - pix.alpha > 3:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    pix.save("%s/%s_original.png" % (outdir, nume))
    print(nume, pix.width, pix.height)
