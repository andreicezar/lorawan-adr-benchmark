# Cifrele citate in articolul 2, raport si prezentari care nu ies direct din `python3 date_ue.py`: livrarea, pasii
# cu sigma, energia si NbTrans pe datele documentelor (date_fec128 + date_plasa aplicate), pragurile SNR, 4 km si
# partea din comenzile emise de GW pe care o primesc ED-urile FLoRa (D9). Numai citire.
#   python3 ~/dev/scripturi/tools/articol_2/cifre.py
import statistics as st
import sys

sys.path.insert(0, "/home/andrei/dev/articol_2")
sys.path.insert(0, "/home/andrei/dev/scripturi")
import date_ue as U  # noqa: E402
import date_fec128  # noqa: E402
import date_plasa  # noqa: E402

date_fec128.aplica()
date_plasa.aplica()


def liv(scen, a):
    n, f = U.stat(scen, "ns3", a), U.stat(scen, "flora", a)
    return "ns-3 %6.2f  FLoRa %6.2f  | NbTrans %.2f / %.2f | E %.3f / %.3f J" % (
        n["der"], f["der"], n["nb"] or 0, f["nb"] or 0, n["e"] or 0, f["e"] or 0)


def pas(lbl, scen, a, b):
    s3, sf = U.step(scen, "ns3", a, b), U.step(scen, "flora", a, b)
    print("  %-44s ns-3 %+6.2f (z = %+5.1f, E %+4.0f%%)  FLoRa %+6.2f (z = %+5.1f, E %+4.0f%%)  %s" % (
        lbl, s3[0], s3[1], s3[3] or 0, sf[0], sf[1], sf[3] or 0, U.verdict(s3, sf)))


def primite(scen, arms):
    v = [st.mean(100.0 * r["cmds"] * r["nDev"] / r["down"] for r in U.reps(scen, "flora", a) if r.get("down"))
         for a in arms]
    return "%.0f–%.0f %%" % (min(v), max(v))


print("== Celula densa (P2), cu codare")
for a in ("adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05", "adropt_pow", "adropt_powguard_r0.3",
          "adropt_eta8_t0.05_powguard"):
    print("  %-28s %s" % (a, liv("P2", a)))
pas("ADRopt + limita fata de standard", "P2", "adropt", "adrttn")
pas("+ marja", "P2", "adropt_eta8", "adropt")
pas("+ prag", "P2", "adropt_eta8_t0.05", "adropt_eta8")
pas("marja + prag fata de ADRopt + limita", "P2", "adropt_eta8_t0.05", "adropt")
pas("marja + prag fata de standard", "P2", "adropt_eta8_t0.05", "adrttn")
pas("putere fara garda", "P2", "adropt_pow", "adropt")
pas("garda fata de putere fara garda", "P2", "adropt_powguard_r0.3", "adropt_pow")
pas("putere cu garda peste marja + prag", "P2", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05")
pas("idem, fata de standard", "P2", "adropt_eta8_t0.05_powguard", "adrttn")
print("== Celula densa (P2), fara codare")
for a in ("adrttn_nofec", "adropt_nofec", "adropt_eta8_nofec", "adropt_eta8_t0.05_nofec"):
    print("  %-28s %s" % (a, liv("P2", a)))
pas("ADRopt + limita fata de standard", "P2", "adropt_nofec", "adrttn_nofec")
pas("+ marja", "P2", "adropt_eta8_nofec", "adropt_nofec")
pas("marja + prag fata de ADRopt + limita", "P2", "adropt_eta8_t0.05_nofec", "adropt_nofec")
for fec, F in (("cu codare (ns-3: plasa fidela)", "_fectrue"), ("fara codare", "_fecfalse")):
    print("== Topologia de verificare (HO), " + fec)
    for a in ("adrttn", "stock_dc", "eta8_dc", "eta8_t0.05_dc", "eta8_t0.05_pow_dc"):
        print("  %-28s %s" % (a + F, liv("HO", a + F)))
    pas("ADRopt + limita fata de standard", "HO", "stock_dc" + F, "adrttn" + F)
    pas("+ marja", "HO", "eta8_dc" + F, "stock_dc" + F)
    pas("+ prag", "HO", "eta8_t0.05_dc" + F, "eta8_dc" + F)
    pas("marja + prag fata de ADRopt + limita", "HO", "eta8_t0.05_dc" + F, "stock_dc" + F)
    pas("marja + prag fata de standard", "HO", "eta8_t0.05_dc" + F, "adrttn" + F)
    pas("limita pe ADRopt", "HO", "stock_dc" + F, "stock" + F)
    pas("+ putere dupa marja + prag", "HO", "eta8_t0.05_pow_dc" + F, "eta8_t0.05_dc" + F)
print("== Pragul SNR (DER < 0,01), campania finala, 1/2/4/8 GW; lucrarea:", [U.PAPER[g] for g in U.GWS])
for m in ("adropt", "adrttn"):
    for s in ("ns3", "flora"):
        print("  %-7s %-5s %s" % (m, s, [U.threshold(m, "ue", s, g) for g in U.GWS]))
print("== 4 km, ADRopt + limita − standard (pp), N =", U.NED_N)
for s in ("ns3", "flora"):
    print("  %-5s %s" % (s, ["%+.2f" % (U.ned4km_stat(s, "adropt", n)[0] - U.ned4km_stat(s, "adrttn", n)[0])
                             for n in U.NED_N]))
print("== D9: ED-urile FLoRa primesc din comenzile emise de GW")
print("  celula densa, cu codare:", primite("P2", ("adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05")))
print("  celula densa, fara codare:", primite("P2", ("adrttn_nofec", "adropt_nofec", "adropt_eta8_nofec",
                                                     "adropt_eta8_t0.05_nofec")))
print("  verificare, cu si fara codare:", primite("HO", tuple(a + f for a in ("adrttn", "stock_dc", "eta8_dc",
                                                                             "eta8_t0.05_dc")
                                                            for f in ("_fectrue", "_fecfalse"))))
