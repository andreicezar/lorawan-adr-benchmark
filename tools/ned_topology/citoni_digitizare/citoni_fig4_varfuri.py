# Fig. 4 Citoni: varfurile profilului orizontal al punctelor albastre (coloane apropiate separate).
import sys
import fitz
pix = fitz.Pixmap(sys.argv[1])
W, H, n, s = pix.width, pix.height, pix.n, pix.samples
def albastru(x, y):
    i = (y * W + x) * n
    return s[i + 2] > 150 and s[i] < 90 and s[i + 1] < 90
X0, X1 = 135.0, 938.0
col = [sum(albastru(x, y) for y in range(40, 690)) for x in range(W)]
# varfuri locale (fereastra +-3 px), peste 8 px albastri
v = []
for x in range(3, W - 3):
    if col[x] >= 8 and col[x] == max(col[x - 3:x + 4]) and (not v or x - v[-1][0] > 3):
        v.append((x, col[x]))
for x, c in v:
    # centrul de greutate pe +-3 px
    xs = range(x - 3, x + 4)
    cg = sum(i * col[i] for i in xs) / sum(col[i] for i in xs)
    lg = 1 + (cg - X0) / (X1 - X0) * 2
    ys = [y for i in xs for y in range(40, 690) if albastru(i, y)]
    pl = lambda yy: 150 - (yy - 50.0) / 630.0 * 70
    print("x %6.1f px  log10 d %.3f  d %5.0f m  PL %3.0f..%3.0f dB  %3d px" % (cg, lg, 10 ** lg, pl(max(ys)), pl(min(ys)), c))
print("profil 300..420:", col[300:420])
print("profil 600..650:", col[600:650])
