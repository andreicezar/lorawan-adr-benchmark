# Citoni 2022: (1) varfurile acelor rosii din Fig. 2 (pixeli), (2) Fig. 4 la 300 dpi si coloanele de puncte
# (log10 distanta ED - GW11). Numai citire din PDF / imagini.
import sys
import fitz
pdf, harta, out4 = sys.argv[1], sys.argv[2], sys.argv[3]
pix = fitz.Pixmap(harta)
W, H, n, s = pix.width, pix.height, pix.n, pix.samples
def rosu(x, y):
    i = (y * W + x) * n
    r, g, b = s[i], s[i + 1], s[i + 2]
    return r > 140 and g < 70 and b < 70
vazut = set()
ace = []
for y in range(H):
    for x in range(W):
        if (x, y) in vazut or not rosu(x, y):
            continue
        stiva, comp = [(x, y)], []
        vazut.add((x, y))
        while stiva:
            a, b = stiva.pop()
            comp.append((a, b))
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (a + da, b + db)
                if 0 <= c[0] < W and 0 <= c[1] < H and c not in vazut and rosu(*c):
                    vazut.add(c)
                    stiva.append(c)
        if len(comp) > 150:
            ymax = max(b for _a, b in comp)
            vx = [a for a, b in comp if b >= ymax - 2]
            ace.append((sum(vx) / len(vx), ymax, len(comp)))
for a in sorted(ace, key=lambda t: (t[1], t[0])):
    print("ac: varf (%.0f, %d), %d px" % a)
doc = fitz.open(pdf)
page = doc[6]
r = page.rect
clip = fitz.Rect(r.width * 0.51, r.height * 0.07, r.width * 0.89, r.height * 0.32)
p4 = page.get_pixmap(dpi=300, clip=clip)
p4.save(out4)
print("fig4", p4.width, p4.height)
