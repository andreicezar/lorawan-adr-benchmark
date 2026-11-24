# -*- coding: utf-8 -*-
"""D9 si D5 in FLoRa, din contoarele bibliotecii de diagnostic omnet/flora_diag: ce se intampla cu fiecare comanda
ADR adresata unui ED si cu uplink-urile care ajung la GW cat acesta emite.

  python3 -m lora_analysis downlink_diag [<folder cu .sca> ...]   (implicit ~/dev/rezultate/flora/agricol/diag)

Aduna pe ED scalarii diag_* (omnet/flora_diag/README.txt) si urmareste comenzile pas cu pas: generate la server
-> aruncate de ciclul GW / emise -> ajunse la radioul ED-ului -> la inceputul semnalului (radio oprit, canal /
banda / SF diferit, sub sensibilitate, coliziune, incercata) -> la sfarsit (trimisa la MAC, nereusita, inlocuita
de alta receptie, radio oprit, intrerupta) -> la MAC (in RECEIVING sau stearsa fara contor) -> primita.
Verifica si ca fiecare treapta se inchide (suma ramurilor = intrarea). Pe fiecare rulare tipareste cauzele
pierderii, in ordinea marimii, apoi:
  D9  semnalele care incep cat o comanda e receptia curenta a ED-ului: cate sunt refuzate (coliziune) si cate iau
      receptorul, pe clase (acelasi SF, alt SF, alt canal); cele care il iau, fata de sensibilitatea ED-ului si de
      puterea comenzii, si ce se intampla la sfarsitul lor; rata lor fata de rata cadrelor din retea si pierderea
      prezisa 1 - exp(-lambda T) fata de cea masurata;
  D5  uplink-urile ajunse la GW: incepute sau terminate cat GW emitea (pierdute fara contor in FLoRa), decise desi
      GW a emis in timpul lor, decise numai pentru ca timer-ul lor are adresa unui timer sters.
Documentatia: documente/DIFERENTE_DE_MODEL_DOWNLINK.md, D5 si D9.
"""
import argparse
import glob
import math
import os
import re
from collections import defaultdict

from . import flora

DEFAULT = os.path.join(flora.REZ, "agricol", "diag")
CLASE = (("acelasi SF", "samesf"), ("alt SF", "othersf"), ("alt canal", "othercf"))   # fata de comanda
DP = ("lt_m10", "m10_0", "0_6", "ge6")   # P_semnal - P_comanda: < -10, -10..0, 0..6, >= 6 dB


def sume(path):
    """{nume: suma pe ED} pentru scalarii diag_*, numSent, numReceived, receivedADRCommands; suma pe GW pentru
    diag_gw_*, GW_forwardedDown si GW_droppedDC; numarul de GW (ngw) si DER."""
    s = defaultdict(float)
    s["der"] = float("nan")
    for mod, sc in flora.scalars(path).items():
        if "loRaNodes[" in mod:
            if mod.endswith(("LoRaNic.radio", "LoRaNic.mac", "app[0]")):
                for k, v in sc.items():
                    if isinstance(v, float) and (k.startswith("diag_") or k in ("numSent", "numReceived", "receivedADRCommands")):
                        s[k] += v
        elif "loRaGW[" in mod and mod.endswith("LoRaGWNic.mac"):
            s["GW_forwardedDown"] += float(sc.get("GW_forwardedDown", 0.0))
            s["GW_droppedDC"] += float(sc.get("GW_droppedDC", 0.0))
        elif "loRaGW[" in mod and mod.endswith("LoRaGWNic.radio"):
            s["ngw"] += 1
            for k, v in sc.items():
                if isinstance(v, float) and k.startswith("diag_gw_"):
                    s[k] += v
        elif mod.endswith("networkServer.app[0]") and "LoRa_NS_DER" in sc:
            s["der"] = 100.0 * float(sc["LoRa_NS_DER"])
            s["sentPacketsFromNodes"] = float(sc.get("sentPacketsFromNodes", 0.0))
    return s


def durata_sim(path):
    """sim-time-limit din antetul .sca, in secunde (implicit o zi)."""
    unitate = {"": 1.0, "s": 1.0, "ms": 1e-3, "min": 60.0, "h": 3600.0, "d": 86400.0}
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("config sim-time-limit"):
                m = re.match(r"([\d.]+)\s*([a-z]*)", line.split(None, 2)[2].strip().strip('"'))
                if m and m.group(2) in unitate:
                    return float(m.group(1)) * unitate[m.group(2)]
            elif line.startswith(("par ", "scalar ")):
                break
    return 86400.0


def _stari(s, prefix):
    """„STARE n, STARE n” pentru scalarii cu prefixul dat, descrescator."""
    v = sorted(((k[len(prefix):], n) for k, n in s.items() if k.startswith(prefix) and n), key=lambda x: -x[1])
    return ", ".join("%s %d" % (k, n) for k, n in v) or "-"


def raport(path):
    s = sume(path)
    if not any(k.startswith("diag_") for k in s):
        print("\n%s: fara scalari diag_* (nu e rulat cu biblioteca omnet/flora_diag)" % os.path.basename(path))
        return 1
    g = lambda k: s.get(k, 0.0)
    emise, dc = g("GW_forwardedDown"), g("GW_droppedDC")
    sosite = g("diag_dl_arrived")
    start = {"radio oprit (ignorata)": g("diag_dl_start_radio_off"),
             "alt canal / banda / SF (refuzata fara contor)": g("diag_dl_start_mismatch"),
             "sub sensibilitate": g("diag_dl_start_below_sens"),
             "coliziune la inceput": g("diag_dl_start_collided")}
    incercate = g("diag_dl_start_attempted")
    final = {"nereusita la sfarsit (droppedPacket)": g("diag_dl_end_fail"),
             "inlocuita de alta receptie, terminata ignorata": g("diag_dl_end_replaced"),
             "radio oprit la sfarsit": g("diag_dl_end_radio_off"),
             "intrerupta (radio scos din receptie)": g("diag_dl_aborted"),
             "alt final": g("diag_dl_end_other"),
             "in curs la sfarsitul simularii": g("diag_dl_in_progress_at_end")}
    sus = g("diag_dl_end_ok")
    mac_noi = g("diag_mac_for_us")
    mac_sterse = sum(n for k, n in s.items() if k.startswith("diag_mac_dropped_state_"))
    primite = g("numReceived")

    print("\n%s  (livrare %.1f %%)" % (os.path.basename(path), s["der"]))
    print("  comenzi generate la server      %7.0f" % (emise + dc))
    print("    aruncate de ciclul GW          %7.0f  (%.1f %%)" % (dc, 100.0 * dc / (emise + dc) if emise + dc else 0))
    print("    emise de GW                    %7.0f" % emise)
    print("  ajunse la radioul ED-ului       %7.0f  %s" % (sosite, "" if sosite == emise else "(ATENTIE: diferit de emise)"))
    print("  la inceputul semnalului:")
    for k, n in start.items():
        print("    %-44s %7.0f" % (k, n))
    print("      starile MAC la sosire: %s" % _stari(s, "diag_dl_state_"))
    print("    incercate                                    %7.0f  (peste alta receptie in curs: %.0f)"
          % (incercate, g("diag_dl_start_over_other")))
    rest0 = sosite - sum(start.values()) - incercate
    print("  la sfarsitul celor incercate:")
    print("    trimise la MAC                               %7.0f" % sus)
    for k, n in final.items():
        print("    %-44s %7.0f" % (k, n))
    print("      inlocuite de: uplink-ul altui ED %.0f, comanda altui ED %.0f; starile MAC la intrerupere: %s"
          % (g("diag_dl_replaced_by_uplink"), g("diag_dl_replaced_by_downlink"), _stari(s, "diag_dl_abort_state_")))
    rest1 = incercate - sus - sum(final.values())
    print("  la MAC:")
    print("    sosite pentru ED                             %7.0f  %s" % (mac_noi, "" if mac_noi == sus else "(ATENTIE: diferit de trimise la MAC)"))
    print("    sterse fara contor (MAC nu era in RECEIVING) %7.0f  (%s)" % (mac_sterse, _stari(s, "diag_mac_dropped_state_")))
    print("    primite (numReceived)                        %7.0f  (receivedADRCommands %.0f)" % (primite, g("receivedADRCommands")))
    print("  sosirea fata de ultima emisie a ED-ului: <1 s %.0f | 1-2 s %.0f | 2-3 s %.0f | 3-4 s %.0f | >=4 s %.0f | fara emisie %.0f"
          % tuple(g("diag_dl_dt_" + b) for b in ("lt1s", "1to2s", "2to3s", "3to4s", "ge4s", "notx")))
    if abs(rest0) > 0.5 or abs(rest1) > 0.5:
        print("  ATENTIE: treptele nu se inchid (inceput %+.0f, sfarsit %+.0f)" % (rest0, rest1))
    pierderi = dict(start)
    pierderi.update(final)
    pierderi["sterse la MAC (nu era in RECEIVING)"] = mac_sterse
    pierderi["emise dar neajunse la radioul ED-ului"] = max(emise - sosite, 0.0)
    pierdute = emise - primite
    print("  emise si neprimite: %.0f din %.0f (%.1f %%); cauzele, descrescator:"
          % (pierdute, emise, 100.0 * pierdute / emise if emise else 0))
    for k, n in sorted(pierderi.items(), key=lambda x: -x[1]):
        if n:
            print("    %-46s %7.0f  (%.1f %% din emise)" % (k, n, 100.0 * n / emise if emise else 0))
    t_sim = durata_sim(path)
    d9(g, t_sim)
    d5(g, t_sim)
    return 0


def d9(g, t_sim):
    """D9: semnalele incepute cat o comanda era receptia curenta a ED-ului (diag_ch_*, diag_win_*)."""
    ch = {c: (g("diag_ch_%s_refused" % c), g("diag_ch_%s_won" % c)) for _, c in CLASE}
    prov = sum(r + w for r, w in ch.values())
    luat = sum(w for r, w in ch.values())
    expus, emis = g("diag_dl_exposure"), g("diag_dl_airtime")
    print("  D9, semnalele incepute cat o comanda era receptia curenta a ED-ului:")
    if not prov and not expus:
        print("    lipsesc scalarii diag_ch_* / diag_win_* (rulare cu o versiune mai veche a flora_diag)")
        return
    print("    %-12s %22s %22s" % ("", "refuzate (coliziune)", "au luat receptorul"))
    for nume, c in CLASE:
        print("    %-12s %22.0f %22.0f" % (nume, ch[c][0], ch[c][1]))
    print("    %-12s %22.0f %22.0f" % ("total", prov - luat, luat))
    if luat:
        print("    cele care au luat receptorul: fata de sensibilitatea ED-ului pentru SF-ul lor | P_semnal - P_comanda")
        print("    %-12s %10s %11s | %8s %8s %8s %8s" % ("", "sub sens.", "peste sens.", "<-10 dB", "-10..0", "0..6", ">=6 dB"))
        for nume, c in CLASE:
            if ch[c][1]:
                print("    %-12s %10.0f %11.0f | %8.0f %8.0f %8.0f %8.0f"
                      % ((nume, g("diag_win_%s_below_sens" % c), g("diag_win_%s_above_sens" % c))
                         + tuple(g("diag_win_%s_dp_%s" % (c, b)) for b in DP)))
        print("    la sfarsitul lor: trimise la MAC %.0f (cadre pentru alt ED, sterse de MAC), nereusite %.0f (droppedPacket), "
              "altfel %.0f, in curs la final %.0f" % (g("diag_win_end_ok"), g("diag_win_end_fail"),
                                                     g("diag_win_end_other"), g("diag_win_in_progress_at_end")))
    if expus:
        retea = (g("numSent") + g("GW_forwardedDown")) / t_sim
        print("    comenzile au fost receptia curenta %.0f s (din %.0f s de emisie incercata): %.3f semnale noi / s "
              "(reteaua emite %.3f cadre / s), %.3f preluari / s" % (expus, emis, prov / expus, retea, luat / expus))
        inc = g("diag_dl_start_attempted")
        if inc:
            T = emis / inc
            print("    pierderea prezisa 1 - exp(-%.3f / s x %.2f s) = %.1f %% (cu T mediu: limita de sus); masurata "
                  "(inlocuite / incercate) %.1f %%" % (luat / expus, T, 100.0 * (1 - math.exp(-luat / expus * T)),
                                                       100.0 * g("diag_dl_end_replaced") / inc))
    inloc = g("diag_dl_replaced_by_uplink") + g("diag_dl_replaced_by_downlink")
    sens = sum(g("diag_win_%s_below_sens" % c) + g("diag_win_%s_above_sens" % c) for _, c in CLASE)
    dp = sum(g("diag_win_%s_dp_%s" % (c, b)) for _, c in CLASE for b in DP)
    fin = sum(g("diag_win_" + k) for k in ("end_ok", "end_fail", "end_other", "in_progress_at_end"))
    gres = ["%s %+.0f" % (n, v - luat) for n, v in (("inlocuite", inloc), ("sensibilitate", sens), ("putere", dp),
                                                      ("sfarsit", fin)) if abs(v - luat) > 0.5]
    if gres:
        print("    ATENTIE: preluarile nu se inchid (%s)" % ", ".join(gres))


def d5(g, t_sim):
    """D5: uplink-urile ajunse la GW cat acesta emite (diag_gw_*)."""
    ngw = g("ngw") or 1
    sosite = g("diag_gw_ul_arrived")
    print("  D5, GW-ul cat emite o comanda (radioul GW e half-duplex numai prin iAmTransmiting):")
    if not sosite:
        print("    lipsesc scalarii diag_gw_* (rulare cu o versiune mai veche a flora_diag)")
        return
    if ngw > 1:
        print("    %d GW: sume pe GW; un uplink pierdut la un GW poate ajunge prin celalalt" % ngw)
    txt = g("diag_gw_tx_time")
    f = txt / (t_sim * ngw)
    print("    comenzi emise %.0f, %.0f s de emisie = %.2f %% din timp; predate radioului cat emitea deja "
          "(sterse fara contor) %.0f" % (g("diag_gw_tx"), txt, 100.0 * f, g("diag_gw_tx_busy")))
    st, stp = g("diag_gw_ul_start_tx"), g("diag_gw_ul_start_tx_possible")
    inc, ok, nok = g("diag_gw_ul_attempted"), g("diag_gw_ul_ok"), g("diag_gw_ul_fail")
    et, etp = g("diag_gw_ul_end_tx"), g("diag_gw_ul_end_tx_possible")
    alt, curs = g("diag_gw_ul_end_other"), g("diag_gw_ul_in_progress_at_end")
    print("    uplink-uri ajunse la GW                              %8.0f  (trimise de ED: %.0f)" % (sosite, g("numSent")))
    print("      incepute cat GW emitea, neincercate                %8.0f  (peste sensibilitate %.0f)" % (st, stp))
    print("      coliziune la inceput                               %8.0f" % (sosite - st - inc))
    print("      incercate                                          %8.0f" % inc)
    print("        decise la sfarsit: reusite / nereusite           %8.0f / %.0f" % (ok, nok))
    print("        terminate cat GW emitea, ignorate                %8.0f  (peste sensibilitate %.0f)" % (et, etp))
    print("        ignorate altfel / in curs la final               %8.0f / %.0f" % (alt, curs))
    print("        decise desi GW a emis o comanda intreaga in ele  %8.0f  (reusite %.0f)"
          % (g("diag_gw_ul_straddle"), g("diag_gw_ul_straddle_ok")))
    print("      neincercate, decise prin adresa unui timer sters   %8.0f  (reusite %.0f)"
          % (g("diag_gw_stale"), g("diag_gw_stale_ok")))
    print("    incepute cat GW emitea: %.2f %% din uplink-uri, cat fractia de timp in care GW emite (%.2f %%)"
          % (100.0 * st / sosite, 100.0 * f))
    trimise = g("sentPacketsFromNodes")
    print("    pierdute pentru ca GW emitea: %.0f = %.2f %% din uplink-uri; peste sensibilitate %.0f = %.2f %% din "
          "uplink-uri, %.2f %% din pachetele trimise" % (st + et, 100.0 * (st + et) / sosite, stp + etp,
                                                          100.0 * (stp + etp) / sosite,
                                                          100.0 * (stp + etp) / trimise if trimise else float("nan")))
    rest = inc - ok - nok - et - alt - curs
    if abs(rest) > 0.5:
        print("    ATENTIE: uplink-urile incercate nu se inchid (%+.0f)" % rest)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m lora_analysis downlink_diag",
                                 description="D9 si D5: drumul fiecarei comenzi ADR pana la ED si uplink-urile pierdute "
                                             "cat GW emite (FLoRa, biblioteca flora_diag)")
    ap.add_argument("folders", nargs="*", default=[DEFAULT],
                    help="folderele cu .sca rulate cu omnet/flora_diag (implicit ~/dev/rezultate/flora/agricol/diag)")
    a = ap.parse_args(argv)
    fisiere = [p for d in a.folders for p in sorted(glob.glob(os.path.join(d, "*.sca")))]
    if not fisiere:
        print("niciun .sca in %s" % ", ".join(a.folders))
        return 1
    rc = 0
    for p in fisiere:
        rc |= raport(p)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
