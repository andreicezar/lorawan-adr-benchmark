# Citoni 2022 Fig. 2: cutiile etichetelor de text (pixeli gri inchis) -> centre, pentru georeferentiere.
import sys
import fitz
pix = fitz.Pixmap(sys.argv[1])
W, H, n, s = pix.width, pix.height, pix.n, pix.samples
def gri(x, y):
    i = (y * W + x) * n
    r, g, b = s[i], s[i + 1], s[i + 2]
    return max(r, g, b) < 218 and min(r, g, b) > 150 and abs(r - g) < 14 and abs(g - b) < 18 and abs(r - b) < 18
vazut = bytearray(W * H)
comp = []
for y in range(H):
    for x in range(W):
        if vazut[y * W + x] or not gri(x, y):
            continue
        st, pts = [(x, y)], []
        vazut[y * W + x] = 1
        while st:
            a, b = st.pop()
            pts.append((a, b))
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    c, d = a + da, b + db
                    if 0 <= c < W and 0 <= d < H and not vazut[d * W + c] and gri(c, d):
                        vazut[d * W + c] = 1
                        st.append((c, d))
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if 3 <= len(pts) and max(ys) - min(ys) <= 30 and max(xs) - min(xs) <= 40:
            comp.append([min(xs), min(ys), max(xs), max(ys)])
# litere -> cuvinte (pe acelasi rand, distanta orizontala mica)
comp.sort()
cuv = []
for c in comp:
    for w in cuv:
        if c[0] - w[2] <= 9 and min(c[3], w[3]) - max(c[1], w[1]) >= 3:
            w[0] = min(w[0], c[0]); w[1] = min(w[1], c[1]); w[2] = max(w[2], c[2]); w[3] = max(w[3], c[3])
            break
    else:
        cuv.append(list(c))
for w in sorted(cuv, key=lambda w: (w[1], w[0])):
    if w[2] - w[0] >= 25:
        print("cuvant %4d..%4d x %4d..%4d  centru (%.0f, %.0f)" % (w[0], w[2], w[1], w[3], (w[0] + w[2]) / 2, (w[1] + w[3]) / 2))
