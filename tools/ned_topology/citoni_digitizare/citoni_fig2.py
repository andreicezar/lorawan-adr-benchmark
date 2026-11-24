# Fig. 2 din Citoni 2022 (harta GW-urilor) la rezolutie mare, decupata, pentru citirea pozitiilor.
import sys
import fitz
pdf, out = sys.argv[1], sys.argv[2]
doc = fitz.open(pdf)
page = doc[4]                                   # pagina 5 a PDF-ului = pagina 4 a revistei
r = page.rect
clip = fitz.Rect(r.width * 0.095, r.height * 0.585, r.width * 0.475, r.height * 0.925)
pix = page.get_pixmap(dpi=300, clip=clip)
pix.save(out)
print(pix.width, pix.height, clip)
