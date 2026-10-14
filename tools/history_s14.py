# -*- coding: utf-8 -*-
"""S14 din ADROPT_HISTORY.md: figurile ramase pe campaniile initiale, refacute in conditiile finale
(P6, 2026-10-05). Cifrele vin din articol_2/date_ue.py, ca figurile si textele articolului."""
import sys

sys.path.insert(0, "/home/andrei/dev/articol_2")
sys.path.insert(0, "/home/andrei/dev/scripturi")
import date_ue as U  # noqa: E402
from lora_analysis import ns3  # noqa: E402


def _d(x):
    return ("%+.2f" % x).replace(".", ",").replace("-", "−")


def _cell(s):
    if s is None:
        return "—"
    return "%s pp (%s σ)" % (_d(s[0]), ("%+.1f" % s[1]).replace(".", ",").replace("-", "−"))


def _u(scen, a, b):
    return U.step(scen, "ns3", a, b), U.step(scen, "flora", a, b)


def _e_aprox(arm):
    """energia ns-3 a bratului din rularea originala, convertita dupa puterea finala (metoda veche)."""
    v = []
    for d in U.DIRS["P2"][0]:
        for _, _, p in ns3.summary_paths(d, arm):
            e = ns3.run(p).get("e_fl")
            if e:
                v.append(e)
    return sum(v) / len(v) if v else None


def s14(B):
    out = []
    A = out.append
    A("""### S14. Figurile rămase, în condițiile finale (P6, 2026-10-05) — ambele simulatoare

**De ce.** După S13, trei figuri ale articolului rămăseseră pe campaniile inițiale: frontiera de energie
(Fig. 8), canalul realist la 4 km (Fig. 3) și pornirea flotei (Fig. 11). Concluziile lor se puteau
schimba, deci au fost reluate în condițiile din S13. Controlul de putere cerea întâi aceeași regulă în
ambele porturi: ns-3 păstra puterea curentă în afara lui (SF7, 1), FLoRa o urca spre maxim, deci
verdictele de putere din campaniile inițiale compară doi algoritmi diferiți.

**Regula de putere a lucrării**, opțiune nouă, implicit oprită în ambele porturi (ns-3
`TxPowerPaperRule` / `--adrTxPowerPaperRule`, FLoRa `adrOptTxPowerPaperRule`; o pornește `MOD=ue`):
(SF, NbTrans) se aleg la puterea maximă — ToA minim, apoi PER prezis mai mic, apoi SF mai mic; orice
configurație în afară de (SF7, 1) primește puterea maximă; la (SF7, 1), cea mai mică putere care atinge
ținta, dacă garda nu blochează scăderea. Verificată cu `scripturi/tools/verifica_regula_putere.py` (100 de
dispozitive, fără FEC): cu regula, niciun dispozitiv în afara (SF7, 1) sub 14 dBm, în ambele; cu regula
oprită (control invers, `redus/verificare_putere/control/`), 26 din 26 în ns-3 și 39 din 40 în FLoRa.

**Energia ns-3** se calculează din 2026-10-05 pe fiecare emisie cu tabelul de curenți FLoRa
(`energyTxFloraJ` în `_nodes.csv`, adropt.cc). Conversia veche, după puterea finală, greșea acolo unde
puterea se schimbă în timpul rulării. Brațele P2 cu FEC, cele cu putere și standardul fără FEC au fost
reluate numai pentru energie; livrarea și cadrele se reproduc bit cu bit (verificat la încărcare, în
`date_ue.py`).

| Braț (celula densă, 1.000 de dispozitive) | E ns-3 după puterea finală | E ns-3 pe fiecare emisie |
|---|---|---|""")
    for a, lbl in (("adrttn", "ADR standard, cu FEC"), ("adrttn_nofec", "ADR standard, fără FEC"),
                   ("adropt", "ADRopt + limită"), ("adropt_pow", "ADRopt + limită + putere"),
                   ("adropt_powguard_r0.3", "ADRopt + limită + putere cu gardă"),
                   ("adropt_eta8_t0.05", "ADRopt + limită + marjă + prag"),
                   ("adropt_eta8_t0.05_powguard", "ADRopt + limită + marjă + prag + putere cu gardă")):
        s = U.stat("P2", "ns3", a)
        A("| %s | %s | %s |" % (lbl, B.ro(_e_aprox(a), 3), B.ro(s["e"], 3)))
    A("""
**Puterea, celula densă, cu FEC** (regula lucrării în ambele; livrare %, energie J per dispozitiv):

| Braț | livrare ns-3 | livrare FLoRa | E ns-3 | E FLoRa |
|---|---|---|---|---|""")
    for a, lbl in (("adrttn", "ADR standard"), ("adropt", "ADRopt + limită"),
                   ("adropt_pow", "+ putere"), ("adropt_powguard_r0.3", "+ putere cu gardă (r = 0,3)"),
                   ("adropt_eta8", "+ marjă"), ("adropt_eta8_t0.05", "+ marjă + prag"),
                   ("adropt_eta8_t0.05_powguard", "+ marjă + prag + putere cu gardă")):
        n, f = U.stat("P2", "ns3", a), U.stat("P2", "flora", a)
        A("| %s (`%s`) | %s ± %s | %s ± %s | %s | %s |" % (
            lbl, a, B.ro(n["der"]), B.ro(n["sd"]), B.ro(f["der"]), B.ro(f["sd"]), B.ro(n["e"], 3),
            B.ro(f["e"], 3)))
    A("""
| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for lbl, a, b in (("+ putere, față de ADRopt + limită", "adropt_pow", "adropt"),
                      ("+ putere cu gardă, față de ADRopt + limită", "adropt_powguard_r0.3", "adropt"),
                      ("garda, față de putere fără gardă", "adropt_powguard_r0.3", "adropt_pow"),
                      ("+ putere cu gardă, după marjă + prag", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05"),
                      ("marjă + prag față de standard", "adropt_eta8_t0.05", "adrttn"),
                      ("marjă + prag + putere cu gardă față de standard", "adropt_eta8_t0.05_powguard", "adrttn")):
        s3, sf = _u("P2", a, b)
        A("| %s | %s | %s | %s |" % (lbl, _cell(s3), _cell(sf), U.verdict(s3, sf)))
    A("""
Cu pragul activ garda nu poate acționa (t = 0,05 < r · PER_max = 0,09), deci „+ marjă + prag + putere
cu gardă” ia aceleași decizii ca „+ marjă + prag + putere”: pierderea vine din controlul de putere, pe
care pragul îl lasă să coboare puterea la (SF7, 1).

**4 km, o poartă, cu FEC** (ADRopt + limită / standard, livrare %; între paranteze diferența și pierderea
de pachete înainte de codare a lui ADRopt + limită):

| Dispozitive | ns-3 | FLoRa |
|---|---|---|""")
    for n in U.NED_N:
        cells = []
        for sim in ("ns3", "flora"):
            a, b = U.ned4km_stat(sim, "adropt", n), U.ned4km_stat(sim, "adrttn", n)
            sp = ((a[1] ** 2 + b[1] ** 2) / 2.0) ** 0.5
            sg = (a[0] - b[0]) / (sp * (2.0 / min(a[3], b[3])) ** 0.5) if sp else float("inf")
            cells.append("%s / %s (%s, %s σ; pierdere %s)" % (
                B.ro(a[0]), B.ro(b[0]), _d(a[0] - b[0]), ("%+.1f" % sg).replace(".", ",").replace("-", "−"),
                B.ro(a[2], 2)))
        A("| %d | %s | %s |" % (n, cells[0], cells[1]))
    A("""
**Pornirea flotei** (1.000 de dispozitive din SF12 / 14 dBm, fără FEC; livrare %):

| Porți | Braț | ns-3 | FLoRa | comenzi primite / dispozitiv (ns-3 / FLoRa) |
|---|---|---|---|---|""")
    for g in (1, 2, 4):
        for a, lbl in (("adrttn", "ADR standard"), ("stock", "ADRopt + limită"),
                       ("eta8_t0.05", "ADRopt + limită + marjă + prag")):
            arm = "rw_%s_gw%d" % (a, g)
            n, f = U.stat("RW", "ns3", arm), U.stat("RW", "flora", arm)
            cn = sum(r["cmds"] for r in U.reps("RW", "ns3", arm)) / n["n"]
            cf = sum(r["cmds"] for r in U.reps("RW", "flora", arm)) / f["n"]
            A("| %d | %s | %s ± %s | %s ± %s | %s / %s |" % (
                g, lbl, B.ro(n["der"]), B.ro(n["sd"]), B.ro(f["der"]), B.ro(f["sd"]), B.ro(cn, 2), B.ro(cf, 2)))
    A("""
| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for g in (1, 2, 4):
        for lbl, a, b in (("ADRopt + limită față de standard", "stock", "adrttn"),
                          ("+ marjă + prag", "eta8_t0.05", "stock")):
            s3, sf = _u("RW", "rw_%s_gw%d" % (a, g), "rw_%s_gw%d" % (b, g))
            A("| %s, %d porți | %s | %s | %s |" % (lbl, g, _cell(s3), _cell(sf), U.verdict(s3, sf)))
    A("""
În FLoRa dispozitivele aproape nu primesc comenzi, deci diferențele de acolo nu vin din reconfigurare:
pentru ADR standard, gateway-ul emite de 2,6–3,1 ori mai multe comenzi (`GW_forwardedDown`).

**Ce se schimbă față de campaniile inițiale.**
- Controlul de putere fără gardă scade livrarea și cu regula comună, iar efectul se reproduce acum
  (inițial semne opuse pe topologia de verificare, cu reguli diferite).
- Garda transformă controlul de putere din pierdere în câștig, în ambele simulatoare.
- „+ marjă + prag + putere cu gardă” nu mai depășește standardul în ns-3 la energie mai mică: adăugată
  peste marjă și prag, puterea scade livrarea în ambele simulatoare.
- La 4 km, ADRopt + limită rămâne sub standard de la 10 la 100 de dispozitive, în ambele; cu un
  dispozitiv egalitate în ns-3, cu 200 standardul coboară sub el în FLoRa.
- Pornirea flotei: aceeași concluzie (FLoRa nu converge; în ns-3 ADRopt + limită peste standard), cu
  avansuri mai mici în ns-3.

**Recomandarea**, neschimbată: cu FEC, ADRopt + limită + marjă + prag (η = 8, t = 0,05), fără control de
putere; fără FEC, ADRopt + limită. Garda rămâne corecția potrivită dacă se folosește control de putere
fără prag.

**Unelte:** `scripturi/tools/ruleaza_actualizare.sh` (FLoRa + ns-3, jurnal `redus/actualizare.log`),
`scripturi/tools/verifica_regula_putere.py`; ns-3 `run_dense1k_redus.sh SET=putere`, `run_ned_dist_sweep.sh`
(`EXTRA_ARGS`), `run_dense1k_realworld.sh` (`ARMS_ONLY`, `EXTRA_ARGS`); FLoRa `ruleaza.sh SET=putere|rw`,
`gen_ned4km_ue_ini.py` + `ruleaza_redus_ned4km.sh`; comparația `python3 -m lora_analysis pasi --set putere`.
""")
    s14b(B, A)
    return "\n".join(out) + "\n"


def s14b(B, A):
    """Rezultatele ramase, reluate in seara de 2026-10-05 (scripturi/tools/ruleaza_scurte.sh,
    scripturi/tools/ruleaza_putere_permax.sh)."""
    A("""#### S14b. Rezultatele rămase (2026-10-05, seara)

**Baleiajul SNR fără codare** (un dispozitiv, o poartă, −30…+10 dB; Tabelul I):

| Algoritm | ns-3: primul SNR cu DER ≥ 0,99 | ns-3: eroarea la SNR ≥ 0 dB | FLoRa: primul SNR | FLoRa: eroarea |
|---|---|---|---|---|""")
    for m, lbl in (("adropt", "ADRopt + limită"), ("adrttn", "ADR standard")):
        c = []
        for sim in ("ns3", "flora"):
            thr, err, _ = U.snr_fara_fec(m, sim)
            c += ["neatins" if thr is None else "%s dB" % B.ro(thr, 1), B.ro(err, 3)]
        A("| %s | %s | %s | %s | %s |" % (lbl, c[0], c[1], c[2], c[3]))
    A("""
În ns-3, ADRopt + limită fără codare stă la ținta lui de 0,01 între −7 și +5 dB, deci primul SNR cu
DER ≥ 0,99 nu e un prag net; eroarea la SNR ≥ 0 dB e măsura folosită în Tabelul I.

**Controlul de putere pe topologia de verificare** (regula lucrării în ambele; livrare %):

| Braț | ns-3 cu FEC | FLoRa cu FEC | ns-3 fără FEC | FLoRa fără FEC |
|---|---|---|---|---|""")
    for a, lbl in (("adrttn", "ADR standard"), ("stock_dc", "ADRopt + limită"),
                   ("eta8_t0.05_dc", "+ marjă + prag"), ("eta8_t0.05_pow_dc", "+ marjă + prag + putere"),
                   ("eta8_t0.05_powguard_dc", "+ marjă + prag + putere cu gardă")):
        v = [U.stat("HO", sim, a + f)["der"] for f in ("_fectrue", "_fecfalse") for sim in ("ns3", "flora")]
        A("| %s (`%s`) | %s | %s | %s | %s |" % (lbl, a, B.ro(v[0]), B.ro(v[1]), B.ro(v[2]), B.ro(v[3])))
    A("""
| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for f, fl in (("_fectrue", "cu FEC"), ("_fecfalse", "fără FEC")):
        for lbl, a, b in (("+ putere după marjă + prag", "eta8_t0.05_pow_dc", "eta8_t0.05_dc"),
                          ("garda", "eta8_t0.05_powguard_dc", "eta8_t0.05_pow_dc"),
                          ("marjă + prag + putere față de ADRopt + limită", "eta8_t0.05_pow_dc", "stock_dc")):
            s3, sf = _u("HO", a + f, b + f)
            A("| %s, %s | %s | %s | %s |" % (lbl, fl, _cell(s3), _cell(sf), U.verdict(s3, sf)))
    A("""
Fără FEC, câștigul puterii vine din puterea de pornire: fără control de putere, ADRopt păstrează 2 dBm
(SF mediu 10,2 / 10,5), cu regula lucrării 85–90% dintre dispozitive trec la 14 dBm (SF 7,5 / 8,2).
În campaniile inițiale, pasul de putere cu FEC avea semne opuse (−1,95 / +1,63), cu reguli diferite.

**Pragul după ținta de eroare** (celula densă, fără FEC, η = 8; livrare %):

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for lbl, a, b in (("pragul la PER_max 0,01", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec"),
                      ("pragul la PER_max 0,25", "adropt_eta8_t0.05_nofec_pm0.25", "adropt_eta8_nofec_pm0.25")):
        s3, sf = _u("P2", a, b)
        A("| %s | %s | %s | %s |" % (lbl, _cell(s3), _cell(sf), U.verdict(s3, sf)))
    fl, ns = U.dlstarv("flora"), U.dlstarv("ns3")
    A("""
**Blocarea downlink-ului** (o poartă la 500 m, ADRopt cu FEC; 200 de dispozitive): FLoRa livrează
%s / %s / %s / %s / %s / %s %% pornind de la SF7…SF12 (comenzi pierdute la poartă: %s); ns-3 %s %%.
Debutul e tot la SF11, ca în campaniile inițiale.

**Garda cu pragul activ** (`python3 -m lora_analysis garda`): ns-3 identic în toate repetițiile (densă
și verificare); FLoRa identic bit cu bit pe verificare (3/3) și la rep1, rep2 pe celula densă, dar la rep0
diferă toate dispozitivele, deși codul face garda inertă. Testul de repetabilitate
(`scripturi/tools/verifica_repetabilitate_flora.sh`, `redus/repetabilitate/`, 2026-10-06) a reluat rep0 al ambelor
brațe: pow reluat = pow de dinainte, powguard reluat = pow reluat (0 scalari diferiți), dar powguard
reluat ≠ powguard din P6 (11.153 de scalari). Garda e deci inertă și în FLoRa; rularea P6 powguard rep0
nu se reproduce pe sine (aceeași configurație, același binar). FLoRa nu reproduce întotdeauna aceeași
rulare; cauza nu e găsită.

**Derivarea gărzii, abandonată (2026-10-06).** r = 10^(−ΔTP/10) (0,631 la 2 dB, 0,398 la 4 dB)
presupune că puterea scade câte un pas. La (SF7, 1) ambele implementări — cu regulile inițiale și cu
regula lucrării — coboară însă dintr-odată la cea mai mică putere fezabilă: în P6, ns-3, celula densă
(`edcfg/`), numai 32%% dintre reduceri sunt de un pas și 15%% de 12 dB; cu garda r = 0,3, 98%% sunt de
mai mulți pași. Testul la 4 dB (campania 5) nu s-a reluat; r = 0,3 rămâne ales din simulări.

**Unelte:** `scripturi/tools/ruleaza_scurte.sh`, `scripturi/tools/ruleaza_putere_permax.sh` (amândouă se reiau de unde au
rămas), `python3 -m lora_analysis prag_fara_codare`, `python3 -m lora_analysis pasi --set verificare_putere|permax`,
`scripturi/downlink_starvation/reproduce_ue.sh`; Fig. 12 din `articol_2/build_fig_bilant.py`.
""" % tuple([B.ro(fl[(200, s)]["der"], 1) for s in U.DL_SF]
            + [", ".join(str(fl[(200, s)]["drop"]) for s in U.DL_SF),
               " / ".join(B.ro(ns[(200, s)]["der"], 1) for s in U.DL_SF)]))
