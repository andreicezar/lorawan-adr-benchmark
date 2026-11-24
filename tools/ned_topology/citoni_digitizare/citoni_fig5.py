# Citoni 2022 Fig. 5: PDR simulat (+ rosu) si masurat (x albastru) pe ED. Axa y se calibreaza pe valorile
# masurate din Tabelul I (x albastre), apoi se citesc valorile simulate. Numai citire din imagine.
import sys
import fitz
pix = fitz.Pixmap(sys.argv[1])
W, H, n, s = pix.width, pix.height, pix.n, pix.samples
def px(x, y):
    i = (y * W + x) * n
    return s[i], s[i + 1], s[i + 2]
rosu = lambda c: c[0] > 200 and c[1] < 80 and c[2] < 80
albastru = lambda c: c[2] > 200 and c[0] < 80 and c[1] < 80
TABEL1 = [84.55, 85.96, 89.51, 74.12, 78, 78.07, 99.58, 99.12, 92.03, 99.68, 61.21, 33.37, 62.75, 29.11,
          38.51, 95, 99.83, 19.65, 69.56, 100]
def centre(culoare, x0, x1):
    pts = [(x, y) for x in range(x0, x1) for y in range(30, 575) if culoare(px(x, y))]
    if not pts:
        return None
    # cel mai mare grup pe verticala (un singur marcaj pe coloana de ED)
    ys = sorted(set(y for _x, y in pts))
    grupuri, g = [], [ys[0]]
    for y in ys[1:]:
        if y - g[-1] <= 3:
            g.append(y)
        else:
            grupuri.append(g)
            g = [y]
    grupuri.append(g)
    g = max(grupuri, key=len)
    sel = [(x, y) for x, y in pts if g[0] <= y <= g[-1]]
    return sum(y for _x, y in sel) / len(sel)
# coloanele ED: cautam centrele x ale marcajelor albastre
X1, X20 = 150.0, 806.0
pas = (X20 - X1) / 19
alb, ros = [], []
for k in range(20):
    xc = X1 + k * pas
    alb.append(centre(albastru, int(xc - pas / 2.5), int(xc + pas / 2.5)))
    ros.append(centre(rosu, int(xc - pas / 2.5), int(xc + pas / 2.5)))
# regresie liniara y_px -> PDR pe punctele albastre
pp = [(y, v) for y, v in zip(alb, TABEL1) if y is not None]
mx = sum(y for y, _ in pp) / len(pp); mv = sum(v for _, v in pp) / len(pp)
a = sum((y - mx) * (v - mv) for y, v in pp) / sum((y - mx) ** 2 for y, _ in pp)
b = mv - a * mx
rez = max(abs(a * y + b - v) for y, v in pp)
print("calibrare: PDR = %.5f * y + %.2f; abatere max pe Tabelul I %.2f pp" % (a, b, rez))
dif = []
for k in range(20):
    sim = a * ros[k] + b if ros[k] is not None else float("nan")
    mas = a * alb[k] + b if alb[k] is not None else float("nan")
    dif.append(abs(sim - TABEL1[k]))
    print("ED %2d: simulat %6.1f  masurat (fig) %6.1f  Tabel I %6.2f  |dif| %5.1f" % (k + 1, sim, mas, TABEL1[k], dif[-1]))
print("media |PDR simulat - PDR masurat| = %.2f pp (articolul: 21,3)" % (sum(dif) / len(dif)))
