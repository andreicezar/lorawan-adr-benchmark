# -*- coding: utf-8 -*-
"""Textul din ADROPT_HISTORY.md. Tabelele si cifrele citate vin din build_history (B), deci
textul nu poate diverge de date. Corecturile se fac aici, niciodata in ADROPT_HISTORY.md."""

E, BZ, PL, CZ, EF = "ENERGIE_0924", "BAZA_0718", "PLASA_0925", "CAUZE_0927", "ETAFEC_0915"
HO, HP, H7, RW = "HO_0924", "HOPLASA_0925", "HO_0723", "RW_0720"
T49, L260, T49N, NSW = "T049_0914", "LUNG260k_0914", "T049NOFEC_0915", "NOFECSW_0827"


def build(B):
    def sn(a, b):
        return B.step(B.ns3(*a), B.ns3(*b), "ns3")

    def sf(a, b):
        return B.step(B.flo(a), B.flo(b), "flo")

    def pp(s):
        return "%s pp (%s σ)" % (B.ro(s["d"], 2, True), B.ro(s["s"], 1, True))

    def pc(x):
        return B.ro(x, 1, True) + "%"

    def lv(rows):
        return B.ro(B.m(rows, "der"), 2) + "%"

    s = []
    A = s.append

    # ================================================================ antet
    A("""# ADRopt — istoric complet și inventar: ce avem și ce nu avem

**Stare la 2026-10-12.** Generat de `scripturi/tools/build_history.py` (tabele) și `scripturi/tools/history_text.py`
(text) direct din rezultatele brute ale ambelor simulatoare; **nu se editează de mână** — orice
corectură se face în generator, apoi `cd ~/dev && python3 scripturi/tools/build_history.py`.

Documentul acesta răspunde la o singură întrebare: *ce putem afirma, exact, pe baza a tot ce am
rulat?* Relația cu celelalte două documente: `ADROPT_CHANGELOG.md` este jurnalul datat al
schimbărilor, `ADROPT_REPLICATION_HANDOFF.md` este starea tehnică (cum se rulează). Acesta este
inventarul rezultatelor, refăcut de la zero din date, cu trei probleme de măsurare descoperite
pe 2026-09-27 deja corectate în tabele (secțiunea 3).

**Cadența deciziilor.** Toate campaniile din tabele au rulat cu **cadența inițială**: ADRopt
redecidea la fiecare cadru recepționat, iar ADR standard era evaluat diferit în cele două
simulatoare. Din 2026-09-28/29 codul decide la cadența lucrării originale (o decizie la 20 de
cadre; ADR standard la cadența TTN, identic în ambele). Ce se schimbă cu ea, măsurat pe celula
redusă și pe baleiajul SNR, este în **S12**.

**Campania finală (S13).** Din 2026-10-03 ciclul de funcționare de 1%, obligatoriu în UE, se aplică
în fiecare scenariu. FLoRa original îl aplică numai gateway-ului; pe dispozitive l-am preluat noi din
AFLoRa (unde e mereu activ), ca opțiune oprită implicit, deci celula densă și baleiajele SNR din S2–S12 au rulat în FLoRa fără el (ns-3 îl aplică mereu; topologia de verificare și pornirea din
valorile implicite îl aveau în ambele). Campania finală — cadența lucrării, propagarea FLoRa în ambele
simulatoare, ciclul de 1% pe dispozitive și ADRopt cu limita de 1% în căutare — este în **S13** și
este sursa documentelor de la 2026-10-03. Figurile rămase pe campaniile inițiale — controlul de
putere cu garda și energia, canalul realist la 4 km, pornirea flotei — au fost refăcute în aceleași
condiții pe 2026-10-05, cu aceeași regulă de putere în ambele porturi: **S14**. Restul documentului
descrie **campaniile inițiale**.

**Codarea în FLoRa (S15, 2026-10-12).** Decodorul FEC din FLoRa, portat de noi din ns-3, folosea cel
mult 32 de surse din fereastră, iar ini-urile cer 128: cu mai puțin de 128 de surse per dispozitiv, FLoRa
putea reface numai primele 32, iar în baleiajele SNR lăsa neacoperite ultimele 96 de surse, exact în zona
pragului. Eroarea e în toate rulările FLoRa cu codare din tabelele de mai jos. Corectată pe 2026-10-12
(convenția din ns-3, într-o copie a surselor) și verificată bit cu bit; reluate în aceeași zi baleiajele
SNR ale campaniei finale, 4 km și downlink-ul (S15), iar campania finală întreagă a fost rulată din nou cu
100 de dispozitive, în ambele simulatoare (S16). Rămân de reluat seturile FLoRa cu codare de 1000 / 500 de
dispozitive (celula densă, η la 500, verificarea). ns-3 și rezultatele fără codare nu sunt atinse. Tot în
S15: structura cadrelor FEC diferă de lucrare în ambele porturi.

**Convenții, valabile în tot documentul**

- *livrare* = pachete logice livrate / pachete generate (`der_extr` în ns-3; `LoRa_NS_DER` sau
  cel de după FEC în FLoRa). Media ± abaterea standard pe 3 repetiții.
- *cadre* = transmisii **fizice**, inclusiv repetițiile NbTrans: ns-3 Σ `sentPackets` din
  `_nodes.csv`, FLoRa Σ `numSent` (`LoRaNic.mac`). **Nu** `mac_sent` (secțiunea 3.1).
- *energie* = J per dispozitiv. În ns-3 este calculată cu tabelul de curenți al FLoRa — pe fiecare
  emisie în rulările din 2026-10-05 (S14), după puterea finală în cele mai vechi —, deci diferențele
  relative se compară între simulatoare, nivelurile absolute nu (diferă de ~7 ori).
- *σ* = diferența mediilor / (s_pooled · √(2/3)). **Semnificativ = |σ| ≥ 3.**
- *Verdict* (coloana din tabelele de pași): **se reproduce** = semnificativ în ambele, același
  semn; **semne opuse** = semnificativ în ambele, semn diferit; *semnificativ doar în X*;
  *nesemnificativ în ambele*; *doar ns-3* = nerulat în FLoRa. Un efect „se reproduce” numai dacă
  scenariul e valid în ambele simulatoare — vezi 3.2 pentru topologia de verificare.
- Brațe, numite după ce conțin: *ADRopt* = algoritmul publicat, replicat ca atare (η = 0, t = 1,
  r = 1, putere constantă, fără limită); *ADRopt + limită* = cu căutarea limitată la ciclul de 1%
  (toate variantele din campania finală, S13–S14); *ADRopt + marjă + prag + putere cu gardă* = în
  campaniile inițiale η = 2, t = 0,05, r = 0,3; în S14 η = 8, cu limită și regula de putere a lucrării;
  *η* = marja adaptivă; *t* = pragul de retransmisii (NbTrans ≥ 2 când PER măsurat > t);
  *r* = garda pe reducerea puterii; *putere* = ADRopt optimizează și puterea de emisie;
  *ADR standard* = ADR-TTN.
""")

    # ================================================================ 0. pe scurt
    d_opt_nf = (sn((PL, "adropt_nofec"), (PL, "adrttn_nofec")), sf("adropt_nofec", "adrttn_nofec"))
    d_eta_nf = (sn((PL, "adropt_eta2_nofec"), (PL, "adropt_nofec")), sf("adropt_eta2_nofec", "adropt_nofec"))
    d_t_nf = (sn((PL, "adropt_nbeta_nofec"), (PL, "adropt_eta2_nofec")), sf("adropt_nbeta_nofec", "adropt_eta2_nofec"))
    d_p0 = sn((CZ, "adropt_pow_nofec"), (CZ, "adropt_nofec"))
    d_p0g = sn((CZ, "adropt_powguard_r0.3_nofec"), (CZ, "adropt_nofec"))
    d_set_fec = (sn((E, "adropt_all"), (E, "adropt")), sf("adropt_all", "adropt"))
    d_set_std = (sn((E, "adropt_all"), (E, "adrttn")), sf("adropt_all", "adrttn"))
    A(pe_scurt_ue(B))
    A("""**Campaniile inițiale (S2–S12)** — cadența inițială; în FLoRa, celula densă și baleiajul SNR fără
ciclul de funcționare:

**Fără codare (FEC), nicio corecție a noastră nu aduce un câștig atribuibil algoritmului.**
Ce avem fără codare, reprodus în ambele simulatoare, este ADRopt însuși: față de ADR standard,
în celula densă, %s în ns-3 și %s în FLoRa. Peste el:

- marja η = 2: %s în ns-3, **%s** în FLoRa — semne opuse, deci ține de simulator. Mecanismul este
  acum identificat (secțiunea S8.6): marja scade pierderile sub sensibilitate în ambele, dar
  prelungește timpul în aer, iar în FLoRa (captură ~1 dB) asta triplează coliziunile;
- pragul t = 0,05: %s / %s — inert, pentru că la ținta 0,01 fereastra în care ar putea acționa
  este goală (demonstrat și direct, S8.4);
- controlul de putere fără marjă și fără prag („pasul 0”, rulat pe 2026-09-27, numai ns-3): %s, cu gardă
  %s — negativ, clar.

**Cu codare, corecțiile aduc un câștig reprodus**, în celula densă: ADRopt + marjă + prag + putere cu gardă față de ADRopt
%s în ns-3 și %s în FLoRa. Față de ADR standard însă ordinea nu se reproduce (%s / %s): ADRopt
simplu este sub standard cu codare, iar corecțiile doar recuperează diferența.

**Trei probleme de măsurare, descoperite pe 2026-09-27, schimbă o parte din ce credeam că avem:**

1. `mac_sent` din ns-3 nu numără repetițiile 3…NbTrans — toate cifrele de cadre din ns-3 din
   documente sunt subestimate, diferit pe brațe (3.1). Exemplu: „+22,7%% cadre față de standard”
   este de fapt %s.
2. În FLoRa, pe topologia de verificare și la pornirea din valorile implicite, **nicio repetiție
   NbTrans nu a fost transmisă** — o eroare în codul nostru, activată de ciclul de funcționare (3.2).
   **Reparată și reluată pe 2026-09-28**: cu repetițiile transmise, topologia de verificare se
   reproduce acum în ambele simulatoare la majoritatea pașilor (S9) — inclusiv ADRopt peste
   standard fără FEC și, tot fără FEC, marja + pragul sub ADRopt (în FLoRa nesemnificativ).
3. Campania pragului (Fig. 9 din articol) a rulat 150.000 s, nu 260.000 s, și are 123 de rulări
   pe disc, nu 114 (3.4).

**Cadența lucrării (S12, 2026-09-29 … 10-01).** Replicarea se apropie de lucrare: pragurile coboară
cu până la 2,5 dB, acord 0–1 dB între simulatoare și 0,5–2 dB față de lucrare. Pe celula densă
cu 500 de dispozitive, 10 din 17 verdicte rămân la fel: ADRopt față de standard (cu și fără FEC),
pragul cu FEC și efectele PERmax 0,25 se păstrează; marja η = 2 cu FEC și efectul puterii fără gardă
slăbesc. Celula cu 500 de dispozitive păstrează verdictele celei de 1.000 (13 din 17, toate cele
din 5.1), dar nu și mărimile, iar semnele opuse din FLoRa apar numai la 1.000 (efect de densitate).

Inventarul complet — ce e atribuit algoritmului, ce depinde de simulator, ce e doar ns-3, ce e
negativ, ce e invalid și ce e greșit în documente — este în **secțiunea 5**.
""" % (pp(d_opt_nf[0]), pp(d_opt_nf[1]), pp(d_eta_nf[0]), pp(d_eta_nf[1]), pp(d_t_nf[0]), pp(d_t_nf[1]),
       pp(d_p0), pp(d_p0g), pp(d_set_fec[0]), pp(d_set_fec[1]), pp(d_set_std[0]), pp(d_set_std[1]),
       pc(d_set_std[0]["tx"]) + " fizic"))

    # ================================================================ 1. cronologie
    A("""## 1. Cum am ajuns aici — cronologia afirmației „ADRopt fără FEC, mai bun”

| Data | Ce am afirmat | Pe ce se baza | Ce a schimbat-o | Starea acum |
|---|---|---|---|---|
| 2026-07-18/19 | „ADRopt cu corecții bate standardul cu 7–10 pp fără FEC” | brațul η=2+t=0,05 față de ADR standard, în ambele simulatoare | lipsea brațul ADRopt fără FEC, deci tot câștigul era pus pe seama corecțiilor | cifra rămâne adevărată (%s / %s), dar e aproape toată a lui ADRopt (%s / %s) |
| 2026-07-23 | „Corecțiile generalizează” — criteriile pre-înregistrate trec în ambele simulatoare pe topologia de verificare | 24 de rulări/simulator | 09-25: plasa de siguranță fidelă (ns-3); 09-27: FLoRa nu transmitea repetițiile pe acea topologie | criteriul (a) pică fără FEC (ns-3 %s; FLoRa reluat, același semn, S9) |
| 2026-08-27 | „+7,51 pp e ADRopt, +2,35 pp e marja, pragul 0” | baleiaj fără FEC, doar ns-3 | 09-26: FLoRa dă marjei %s | marja fără FEC nu se reproduce |
| 2026-09-24 | în sesiune: „corecțiile aduc +2,35 pp (dens) și +3,70 pp (verificare) fără FEC; contribuția solidă e η” | doar ns-3, plasa veche | 09-25 și 09-26 | infirmat în ambele puncte |
| 2026-09-25 | plasa fidelă (putere constantă, ca în lucrarea originală) | ns-3 | — | pe verificare fără FEC, marja+pragul trec de la +3,38 la %s |
| 2026-09-26 | campania FLoRa de verificare (36 de rulări) | dens, ambele | — | marja fără FEC: semne opuse; η cu FEC: formă diferită |
| 2026-09-27 | cauza pierderilor, pasul 0, cele trei probleme de măsurare | acest document | — | fără FEC nu avem o corecție care să aducă un plus |
| 2026-09-28 | FLoRa: repetițiile NbTrans reparate, topologia de verificare reluată (30 de rulări) | ambele | — | fără FEC, marja + pragul sub ADRopt în ambele (%s / %s); ADRopt peste standard în ambele |
| 2026-10-03 | campania finală în condițiile UE (S13): ciclul de 1%% în ambele, ADRopt cu limita de 1%% | ambele | — | ADRopt + limită fără FEC peste standard (dens %s; verificare %s); marja (η = 8) fără FEC: dens %s, verificare %s |
| 2026-10-05 | puterea, 4 km și pornirea flotei în condițiile finale (S14), cu regula de putere a lucrării în ambele porturi | ambele | — | fără FEC, concluzia de mai sus nu se schimbă |
""" % (pp(sn((PL, "adropt_nbeta_nofec"), (PL, "adrttn_nofec"))), pp(sf("adropt_nbeta_nofec", "adrttn_nofec")),
       pp(d_opt_nf[0]), pp(d_opt_nf[1]), pp(sn((HP, "nbeta_fecfalse"), (HP, "stock_fecfalse"))),
       pp(d_eta_nf[1]), pp(sn((HP, "nbeta_fecfalse"), (HP, "stock_fecfalse"))),
       pp(sn((HP, "nbeta_fecfalse"), (HP, "stock_fecfalse"))), pp(sf("nbeta_fecfalse", "stock_fecfalse")),
       ue_pair("P2", "adropt_nofec", "adrttn_nofec"), ue_pair("HO", "stock_dc_fecfalse", "adrttn_fecfalse"),
       ue_pair("P2", "adropt_eta8_nofec", "adropt_nofec"), ue_pair("HO", "eta8_dc_fecfalse", "stock_dc_fecfalse")))

    # ================================================================ 2. date
    A("""## 2. Sursele de date

Toate rulările: 1000 de dispozitive și o poartă în celula densă (disc de 1 km, sămânța
topologiei 20260705), 500 de dispozitive pe topologia de verificare (disc de 2 km, sămânța
20260721), canal Rayleigh + umbrire log-normală σ = 3,57 dB, 200 de pachete per dispozitiv la
300 s, pornire SF7/2 dBm (SF12/14 dBm la pornirea din valorile implicite), 3 repetiții pe braț
cu aceleași semințe (0, 1, 2) în ambele simulatoare.

**ns-3** (`~/dev/rezultate/ns3/results/`):

| Cheie | Folder | Durata simulată | Ce conține |
|---|---|---|---|
| BAZA_0718 | `run_dense1k_20260718_223159` | 65.000 s | cele 15 brațe inițiale, dens (fără energie) |
| T049_0914 | `run_dense1k_20260914_212339` | 65.000 s | transferul pragului t = 0,49, cu FEC |
| LUNG260k_0914 | `run_dense1k_20260914_232754` | 260.000 s | seria de livrare pe intervale, t = 0,05 / 0,49 |
| T049NOFEC_0915 | `run_dense1k_20260915_184602` | 65.000 s | t = 0,49 fără FEC |
| ETAFEC_0915 | `run_dense1k_20260915_203257` | 65.000 s | η cu FEC, pasul de putere 4 dB, fereastra FEC 32 |
| ENERGIE_0924 | `run_dense1k_energie_20260924_205132` | 65.000 s | lanțurile complete cu energie; PERmax (plasa veche) |
| PLASA_0925 | `run_dense1k_plasa_20260925_144900` | 65.000 s | brațele fără FEC și fără putere, cu plasa fidelă |
| CAUZE_0927 | `run_dense1k_cauze_20260927_215155` | 65.000 s | cauza pierderilor la poartă; pasul 0 |
| NOFECSW_0827 | `run_nofec_sweep_20260827_113103` | 65.000 s | baleiaj η și t fără FEC (plasa veche) |
| FECT_* | `run_fec_t_sweep_*` (7 foldere) | 150.000 s | campania pragului, R = 20 și 40 |
| RW_0720 | `run_dense1k_rw_20260720_133019` | 65.000 s | pornirea din valorile implicite, 1/2/4 porți |
| HO_0723 / HO_0924 / HOPLASA_0925 | `run_holdout_*` | 65.000 s | topologia de verificare (inițial / cu energie / plasa fidelă) |

**FLoRa** (`~/dev/omnet/flora/simulations/`): arhiva `full_rerun_archive_clean/` (rularea completă
din august, binar neschimbat din 2026-07-16) și `flora_2609/` (campania de verificare din 25–26.09,
același binar). %d brațe × 3 repetiții.

Unde același braț există în mai multe campanii ns-3, rezultatele sunt identice bit cu bit
(verificat: BAZA_0718 ≡ ENERGIE_0924 pe %d brațe comune; HO_0723 ≡ HO_0924 pe %d brațe), deci
tabelele folosesc campania care are și energia, respectiv plasa fidelă.

**Campania finală (S13):** folderele sunt fixate în `articol_2/date_ue.py` — ns-3 în `results_redus/`,
FLoRa în `simulations/redus/` (`n500_ue`, `n1000_ue`, `holdout_nou`, `snr_prag_ue`, `snr_prag_adrttn_ue`);
lista completă în S13.
""" % (len(B.FLO), B.regression_line(BZ, E, ["adrttn", "adropt", "adropt_eta2", "adropt_nbeta", "adropt_all"])[0],
       B.regression_line(H7, HO, [x + y for x in ("adrttn", "stock", "nbeta", "all") for y in ("_fectrue", "_fecfalse")])[0]))

    # ================================================================ 3. probleme de masurare
    A("""## 3. Probleme de măsurare și diferențe de model — ce afectează ce

### 3.1 `mac_sent` din ns-3 subnumără transmisiile (găsit 2026-09-27)

`LoraPacketTracker` reține pachetele după pointer. Repetițiile 2…NbTrans retrimit aceeași copie
(`m_retxParams.packet`), deci `mac_sent` numără cel mult două transmisii per pachet; la fel
`mac_received` și `plr`. Numărul corect este Σ `sentPackets` din `_nodes.csv` — verificat egal,
exact, cu suma celor cinci contoare noi de la poartă în toate cele 15 rulări din CAUZE_0927.
Livrarea și energia **nu** sunt afectate (energia se integrează pe fiecare transmisie).
""")
    rows = [("ADR standard, dens, FEC", E, "adrttn"), ("ADRopt, dens, FEC", E, "adropt"),
            ("ADRopt + marjă + prag + putere cu gardă, dens, FEC", E, "adropt_all"), ("ADR standard, dens, fără FEC", PL, "adrttn_nofec"),
            ("ADRopt, dens, fără FEC", PL, "adropt_nofec"), ("ADRopt + η=2, dens, fără FEC", PL, "adropt_eta2_nofec"),
            ("ADRopt, verificare, fără FEC", HP, "stock_fecfalse"), ("ADR standard, verificare, FEC", HO, "adrttn_fectrue")]
    t = ["| Braț | `mac_sent` | transmisii fizice | ne-numărate |", "|---|---|---|---|"]
    for lbl, c, a in rows:
        r = B.ns3(c, a)
        t.append("| %s | %s | %s | %s%% |" % (lbl, B.thousands(B.m(r, "mac_sent")), B.thousands(B.m(r, "tx")),
                                          B.ro(100 * (1 - B.m(r, "mac_sent") / B.m(r, "tx")), 1)))
    A("\n".join(t))
    A("""
**Impact:** orice cifră de cadre din ns-3 din articol, raport, prezentare și handoff (luată din
`mac_sent`) este greșită, iar eroarea diferă între brațe, deci și comparațiile relative sunt
distorsionate. Cele mai vizibile: „varianta corectată transmite cu 23%% mai multe cadre decât
standardul” → **%s**; „fără codare, t 0,05 → 0,49 mută cadrele cu 3,3%%” → **%s**. FLoRa numără
fizic, deci comparațiile de cadre ns-3 ↔ FLoRa din documente erau inconsistente. Corectura nu
cere rulări: `_nodes.csv` există în toate campaniile.
""" % (pc(d_set_std[0]["tx"]), pc(sn((T49N, "adropt_nbeta_nofec_t0.49"), (T49N, "adropt_nbeta_nofec"))["tx"])))

    fl_ho = B.flo("stock_fecfalse_vechi")
    fl_hn = B.flo("stock_fecfalse")
    A("""### 3.2 FLoRa: repetițiile NbTrans nu se transmit când ciclul de funcționare e activ (găsit 2026-09-27)

În `omnet/flora/src/LoRa/LoRaMac.cc` (cod adăugat de noi pentru ADRopt), repetiția NbTrans se
programează la 10–50 ms după închiderea ferestrei RX2 (`nbTransRetx`). Dacă în acel moment
dispozitivul este încă în pauza ciclului de funcționare (`dcTimeOff`), repetiția este abandonată
și nu mai este reprogramată — handler-ul `endDCTimeOff` repornește doar pachetele din coadă. La 1%%
pauza este de 99 de ori durata cadrului (≥ 5,5 s la SF7), întotdeauna mai lungă decât ferestrele
de recepție (~2 s), deci **nicio repetiție nu pleacă**.

Ciclul de funcționare al dispozitivelor este activ numai în `adropt_holdout_*.ini` (topologia de
verificare) și `adropt_dense1k_rw_*.ini` (pornirea din valorile implicite). Dovada, FLoRa,
topologia de verificare, ADRopt fără FEC: NbTrans mediu final **%s**, dar **%s** cadre pentru
100.000 de pachete. În celula densă (ciclul oprit) repetițiile se fac: ADRopt fără FEC, NbTrans
%s, %s cadre pentru 200.000 de pachete. ns-3 transmite repetițiile și cu ciclul activ (le
amână), deci pe topologia de verificare cele două simulatoare nu rulează același algoritm.

**Impact:** toate rezultatele FLoRa vechi de pe topologia de verificare în care contează NbTrans
(ADRopt, marja, pragul, controlul de putere, ordinea față de standard) erau invalide ca
verificare între simulatoare — inclusiv paragraful din articol (secțiunea V), panoul FLoRa din
Fig. 7 și rândul „Control de putere, verificare” din Tabelul I. La pornirea din valorile
implicite efectul e mic (NbTrans rămâne ~1, iar dispozitivele FLoRa nu primesc oricum comenzi);
acolo nu s-a reluat nimic.
**Originea codului, verificată 2026-09-28:** FLoRa 1.1.0 original nu are nici NbTrans, nici ciclul de
funcționare pe dispozitive; AFLoRa (`lluiscas/AFLoRa`) are ciclul de funcționare — și amână
transmisiile în pauză, nu le pierde — dar nu are NbTrans. Repetițiile NbTrans sunt codul nostru
(ADRopt), iar ciclul de funcționare e portat de noi după AFLoRa; eroarea e deci a noastră.

**Reparat 2026-09-28** în `LoRaMac.cc`: repetiția se programează la max(acum + 10–50 ms, sfârșitul
pauzei) — aceeași regulă ca retransmisia mesajelor confirmate (`handleRx2Timeout`) — iar
handler-ul o reprogramează în loc s-o abandoneze; un pachet nou apărut între timp înlocuiește
repetițiile rămase, ca în ns-3 (`PostponeTransmission`). Verificat pe o rulare redusă (100 de
dispozitive, 40 de pachete): cu ciclul oprit, valorile măsurate sunt identice bit cu bit cu
biblioteca veche (deci celula densă FLoRa nu se schimbă); cu ciclul pornit, 4.265 de transmisii
pentru 4.000 de pachete, față de 4.000 înainte. Biblioteca are aceleași simboluri, inclusiv
`evaluateADROpt`.

**Reluat 2026-09-28** (`scripturi/istoric/flora_2809/verificare.sh`, 30 de rulări, 08:57–11:26, 6 în paralel;
rezultate în `flora_2809/verificare/`, separat de arhivă): toate cele 10 brațe transmit acum
repetițiile — ADRopt fără FEC, NbTrans %s, **%s** cadre pentru 100.000 de pachete (înainte %s).
Garda rămâne inertă bit cu bit cu FEC. S9 folosește numai rulările reluate; cele vechi apar doar
în S9.3, pentru comparație. `python3 -m lora_analysis repetitii <folder>` verifică orice folder.
""" % (B.ro(B.m(fl_ho, "nb"), 2), B.thousands(B.m(fl_ho, "tx")), B.ro(B.m(B.flo("adropt_nofec"), "nb"), 2),
       B.thousands(B.m(B.flo("adropt_nofec"), "tx")), B.ro(B.m(fl_hn, "nb"), 2), B.thousands(B.m(fl_hn, "tx")),
       B.thousands(B.m(fl_ho, "tx"))))

    A("""### 3.3 Plasa de siguranță ridica puterea la maxim (ns-3, găsit 2026-09-25)

Când nicio configurație nu atinge ținta, implementarea noastră trecea pe SF12, NbTrans maxim **și
putere maximă**; lucrarea originală definește acea configurație la putere constantă. Cu
controlul de putere oprit, ADRopt nu mai cobora puterea (clichet). În ns-3 se adaugă backoff-ul
LoRaWAN din dispozitiv, care urcă întâi puterea (D8). Opțiunea `FallbackKeepTxPower` (implicit
oprită, rezultate vechi reproductibile) repară asta; tabelele de mai jos folosesc plasa fidelă
pentru brațele fără putere.

""" + B.ns3_steps_table([
        ("dens, ADRopt, fără FEC: fidelă − veche", (PL, "adropt_nofec"), (E, "adropt_nofec")),
        ("dens, + η=2, fără FEC", (PL, "adropt_eta2_nofec"), (E, "adropt_eta2_nofec")),
        ("dens, + η=2 + t, fără FEC", (PL, "adropt_nbeta_nofec"), (E, "adropt_nbeta_nofec")),
        ("verificare, ADRopt, fără FEC", (HP, "stock_fecfalse"), (HO, "stock_fecfalse")),
        ("verificare, + η=2 + t, fără FEC", (HP, "nbeta_fecfalse"), (HO, "nbeta_fecfalse")),
        ("verificare, + η=2 + t, cu FEC", (HP, "nbeta_fectrue"), (HO, "nbeta_fectrue")),
    ]) + """

În celula densă plasa nu contează (livrare identică în limita zgomotului); pe topologia de
verificare fără FEC, câștigul marjei + pragului venea în întregime din clichet. Clichetul este
numai ns-3: plasa FLoRa păstrează puterea când controlul de putere e oprit, cum e în toate brațele
FLoRa fără putere (`adrOptEnablePowerControl = false`), și o urcă la 14 dBm numai cu el pornit,
implicitul NED; puterea medie finală a brațelor ADRopt FLoRa este 2,00 dBm. FLoRa are și el backoff
în dispozitiv, dar acesta urcă SF-ul, nu puterea: ADRACKReq după 64 de uplink-uri fără downlink,
SF + 1 după încă 32 (D8). Corectat 2026-11-18 (`AUDIT_MODIFICARI.md` 1.4); aici scria că FLoRa nu
are backoff în dispozitiv.
""")

    fect_n = sum(len(v) for k, c in B.NS3.items() if k.startswith("FECT_") for v in c["arms"].values()
                 if v[0].get("simTime") == 150000.0)
    fect_a = sum(1 for k, c in B.NS3.items() if k.startswith("FECT_") for v in c["arms"].values()
                 if v[0].get("simTime") == 150000.0)
    A("""### 3.4 Campania pragului: 150.000 s și %d de rulări, nu 260.000 s și 114

Toate rezumatele din `run_fec_t_sweep_*` au `simTime = 150000` (%d brațe × 3 = %d rulări; în plus o
probă de 3 rulări cu 200 de dispozitive la 301.000 s). Handoff §9c o descrie corect (linia
„simTime=150000”), dar articolul (VI.A și legenda Fig. 9), handoff E2/§9e și cifra „114 rulări”
o confundă cu campania de 260.000 s din 14.09 (LUNG260k_0914, 12 rulări, 4 brațe), care este cea
cu livrarea brută 78,3%% / 83,5%%. Corectat în generatoarele articolului pe 2026-09-28 și în handoff
pe 2026-11-18; catalogul păstrează versiunea datată.

### 3.5 Diferențe de model cunoscute (nu erori)

- **Captura pe același SF:** 6 dB în ns-3 (Goursaud; coincide cu CCR = −6 dB din foaia de catalog
  SX1272), ~1 dB în FLoRa (Bor et al., măsurat pe porți reale). Numărul de coliziuni nu se compară
  între simulatoare; efectele care depind de coliziuni pot avea semne diferite (S8.6).
- **Downlink-ul:** ns-3 folosește RX2 dedicat; FLoRa trimite pe canalul și SF-ul uplink-ului (RX1),
  cu ciclul de funcționare al porții — sursa saturării downlink-ului (S11).
- **Ciclul de funcționare al dispozitivelor:** ns-3 îl aplică mereu (regiunea EU868); FLoRa numai
  unde e activat explicit (și acolo cu eroarea din 3.2). În campania finală (S13) e pornit în ambele,
  în toate scenariile.
- **Propagarea:** în campaniile inițiale celula densă din ns-3 folosea 3,76 / 7,7 dB la 1 m, FLoRa
  2,08 / 103,139 dB la 100 m (în celula densă, 3–20 dB diferență); în campania finală ambele folosesc
  modelul FLoRa.
- **Backoff-ul ADR din dispozitiv** (D8, după 64 + 32 de uplink-uri fără downlink): există în ambele.
  ns-3 urcă întâi puterea la 14 dBm, apoi SF-ul; FLoRa cere ADRACKReq la 64 și urcă SF-ul cu 1, fără să
  atingă puterea (corectat 2026-11-18; aici scria „puterea urcă: numai ns-3”).
- **Energia:** ns-3 model liniar al amplificatorului (4,9 mA la 2 dBm, 76 mA la 14 dBm), FLoRa tabel
  (24 / 44 mA). Nivelurile absolute diferă de ~7 ori, cauză neverificată.
- **Contoare FLoRa înșelătoare:** `sentPacketsFromNodes` (server) este nivel aplicație, orb la
  NbTrans; `finalSF`/`finalNbTrans` sunt valori de final, nu medii în timp.
""" % (fect_n, fect_a, fect_n))

    # ================================================================ 4. scenarii
    A("## 4. Scenariile, unul câte unul\n")
    A("""### S1. Pre-validarea fizică (BASE / COLLISION / CAPTURE) — ambele simulatoare

**Întrebarea:** au cele două simulatoare același nivel fizic? **Configurație:** deterministă
(fără umbrire, fără estompare, o repetiție, semințe fixe). **Rulări:** ns-3
`run_base_20260720_225349`, `run_2ed_collision_20260720_225606`, `run_capture_full_20260720_225615`;
FLoRa `json_20260720_225704_omnetpp-scenario-{base,collision,capture}_*`; grila extinsă 2026-08-18
(ns-3 `run_2ed_collision_ext_20260818_222641`, FLoRa `json_20260818_223655_…collision-ext_1985`).

| Scenariu | Rânduri comparate | Rânduri cu \\|Δ livrare\\| > 0,05 | Mediana Δ |
|---|---|---|---|
| BASE | 2028 / 2028 | 0 | 0,0000 |
| COLLISION | 14 / 14 | 5 (35,7%) | 0,0000 |
| CAPTURE | 294 / 294 | 18 (6,1%) | 0,0000 |

**Rezultat:** propagarea și sensibilitatea sunt identice (BASE exact). Toate rândurile divergente
sunt la SF12 și au aceeași semnătură — pragul de captură (6 vs ~1 dB). Grila extinsă plasează
tranziția ns-3 între 1400 m (+6,88 dB) și 1600 m (+5,68 dB). **Stare:** fundația metodei;
publicat în articolul 1 (SIITME 2026). **Avem:** echivalența fizică, cu o singură diferență
cuantificată.

*Captura între SF-uri diferite (2026-09-12):* cele 245 de celule cross-SF ale grilei CAPTURE publicate
concordă, dar bugetul de legătură singur prezice concordanța celulă cu celulă — regula de
interferență nu era exercitată. O grilă nouă (interferentul la 300 m, 420 de celule, ambele
simulatoare) o exercită: fiecare simulator își reproduce propria matrice în toate cele 420, iar
diferă exact în cele 137 de celule prezise în scris înainte (FLoRa respinge sistematic mai des).
Rezultatul a intrat în articolul 1 (V.C).

### S2. Replicarea lucrării: baleiajul de SNR — ambele simulatoare

**Configurație:** 1 dispozitiv, SNR mediu fix −30…+10 dB (pas 0,5), 1/2/4/8 porți, ADRopt și ADR
standard, cu și fără FEC, 5 repetiții — 6.480 de rulări per simulator (ns-3
`run_snr_20260621_191821`, FLoRa `json_20260622_074328_adropt_snr_sweep_7856`).
**Rezultat — primul SNR la care ADRopt + FEC atinge DER < 0,01:**

| Porți | FLoRa | ns-3 | Lucrarea originală |
|---|---|---|---|
| 1 | −18,0 dB | −18,0 dB | −21,5 dB |
| 2 | −20,5 dB | −21,0 dB | −22,5 dB |
| 4 | −20,5 dB | −22,5 dB | −24,0 dB |
| 8 | −23,5 dB | −24,0 dB | −25,0 dB |

Tabelul de mai sus e cu **cadența inițială** (redecizie la fiecare cadru). **Cu cadența lucrării**
(2026-10-01, baleiaj restrâns −26…−12 dB, numai ADRopt cu FEC, 5 repetiții, 580 de rulări per
simulator; ns-3 `results_redus/run_snr_20261001_005126`, FLoRa `simulations/redus/snr_prag`;
comparația în `simulations/redus/comparatie_snr_prag.md`, `python3 -m lora_analysis prag`):

| Porți | FLoRa inițial → lucrare | ns-3 inițial → lucrare | Lucrarea originală |
|---|---|---|---|
| 1 | −18,0 → −19,5 dB | −18,0 → −19,5 dB | −21,5 dB |
| 2 | −20,5 → −21,0 dB | −21,0 → −22,0 dB | −22,5 dB |
| 4 | −20,5 → −23,0 dB | −22,5 → −23,0 dB | −24,0 dB |
| 8 | −23,5 → −23,5 dB | −24,0 → −24,0 dB | −25,0 dB |

Cu cadența inițială, zona de tranziție era bimodală (± 25–36 pp între repetiții, configurația
oscila; în FLoRa 100–500 de comenzi pe rulare lângă prag); cu cadența lucrării, tranziția e curată.

**În condițiile UE** (ciclul de 1% în ambele, ADRopt cu limita; campania finală): pragurile, acordul
și comparația cu ADR standard sunt în **S13**.

**Avem:** replicarea, cu acord de 0–1 dB între simulatoare și 0,5–2 dB față de lucrare, cu cadența
lucrării (0–2 dB și 2–3,5 dB cu cea inițială); diferență comună, deci concluziile se formulează ca
ordonări.

**Ce compară, de fapt, lucrarea (verificat 2026-09-28, aceleași date, cadența inițială; ADR standard
nu a fost remăsurat cu cadența lucrării).** Lucrarea compară ADRopt
**cu** codare față de ADR standard **fără** codare: curba standardului din Fig. 3 a lucrării stă pe
un palier de ~0,1 până aproape de 0 dB și coboară sub 0,01 abia spre +10 dB, ca varianta noastră
fără codare; cu codare, standardul nostru coboară sub 0,01 deja de la −17…−18,5 dB. Același
criteriu („primul SNR cu DER < 0,01”, care reproduce exact pragurile ADRopt publicate mai sus):

| Porți | ns-3 ADRopt / standard, ambii cu FEC | FLoRa ADRopt / standard, ambii cu FEC |
|---|---|---|
| 1 | −18,0 / −17,0 dB | −18,0 / −18,5 dB |
| 2 | −21,0 / −20,0 dB | −20,5 / −20,0 dB |
| 4 | −22,5 / −22,5 dB | −20,5 / −22,0 dB |
| 8 | −24,0 / −24,0 dB | −23,5 / −23,0 dB |

Fără FEC pentru niciunul (eroarea medie la SNR ≥ 0 dB, 1 poartă): ns-3 ADRopt 0,10 / standard 0,29;
FLoRa 0,003 / 0,10. **Concluzie:** comparația lucrării se reproduce (ADRopt + FEC < 0,01 de la
−18 dB, standardul fără FEC nu atinge pragul), dar avantajul vine în principal din codare — cu FEC
pentru ambii, cei doi sunt echivalenți în condițiile lucrării (±1,5 dB, fără câștigător constant);
fără FEC pentru ambii, ADRopt e mai bun. Surse: ns-3 `run_snr_20260621_191821`, FLoRa
`analysis_results/json_20260622_074328_adropt_snr_sweep_7856/adropt_analysis.csv`.

### S3. Scalare și canal — ambele simulatoare

- **Mai multe dispozitive la SNR fix** (nED 1…10, 800 de rulări/simulator): livrarea rămâne plată —
  fără contenție la 300 s.
- **Distanță reală** (nED până la 200, 640 de rulări/simulator, fără estompare): contenția apare la
  nED = 200. La SF12 de start, FLoRa rămâne blocat (S11).
- **Grila de canal** (Rayleigh / umbrire / ambele, 360 de rulări pe canal și simulator): ordinea
  pierderilor `ambele > Rayleigh > umbrire` în ambele; **ADRopt își depășește ținta sub umbrire**
  (livrare ~0,87 față de ~1,0) — modelul lui este numai Rayleigh. De aici a pornit marja η.
- **Topologia împrăștiată** (200 de dispozitive, disc de 4 km, sămânța 20260705): la 1 poartă cu
  canal realist, în ns-3 ADR standard (96,3%) bate ADRopt (~92%); η = 2 ridică ADRopt la 99% în
  ns-3 și numai la 89% în FLoRa (saturarea downlink-ului). 4–8 porți vindecă totul.

**Avem:** subestimarea sub umbrire, în ambele simulatoare — motivația marjei.
""")

    # ---------------- S4
    A("""### S4. Celula densă, cu FEC — ambele simulatoare

**Întrebarea:** ce face fiecare corecție, izolat și cumulat, în regimul lucrării originale (FEC
inter-pachet, PERmax = 0,3)? **Configurație:** 1000 de dispozitive, 1 poartă, 3 repetiții.
**Campanii:** ns-3 ENERGIE_0924 (brațele cu energie) și BAZA_0718 (pragul singur, puterea, garda);
FLoRa arhiva din august + `flora_2609/putere_garda` (`nbeta_pow`).

""")
    A(B.arms_table([
        ("ADR standard", (E, "adrttn"), "adrttn"),
        ("ADRopt", (E, "adropt"), "adropt"),
        ("ADRopt + η=2", (E, "adropt_eta2"), "adropt_eta2"),
        ("ADRopt + t=0,05", (BZ, "adropt_nbfloor_t0.05"), "adropt_nbfloor_t0.05"),
        ("ADRopt + t=0,10", (BZ, "adropt_nbfloor_t0.10"), "adropt_nbfloor_t0.10"),
        ("ADRopt + t=0,20", (BZ, "adropt_nbfloor_t0.20"), "adropt_nbfloor_t0.20"),
        ("ADRopt + η=2 + t=0,05", (E, "adropt_nbeta"), "adropt_nbeta"),
        ("… + putere (r=1)", (E, "adropt_nbeta_pow"), "adropt_nbeta_pow"),
        ("… + putere + gardă r=0,3", (E, "adropt_all"), "adropt_all"),
        ("ADRopt + putere (η=0, r=1)", (BZ, "adropt_pow"), "adropt_pow"),
        ("ADRopt + putere + gardă r=0,3", (BZ, "adropt_powguard_r0.3"), "adropt_powguard_r0.3"),
        ("ADRopt + putere + gardă r=0,5", (BZ, "adropt_powguard_r0.5"), "adropt_powguard_r0.5"),
        ("ADRopt + putere + gardă r=0,7", (BZ, "adropt_powguard_r0.7"), "adropt_powguard_r0.7"),
        ("ADRopt + η=2 + putere", (BZ, "adropt_eta2pow"), "adropt_eta2pow"),
    ]))
    A("\n*Energia ns-3 lipsește la brațele din BAZA_0718, rulate înainte de 2026-09-24.*\n")
    A(B.steps_table([
        ("ADRopt față de ADR standard", (E, "adropt"), (E, "adrttn"), "adropt", "adrttn"),
        ("+ marja η=2", (E, "adropt_eta2"), (E, "adropt"), "adropt_eta2", "adropt"),
        ("+ pragul t=0,05", (E, "adropt_nbeta"), (E, "adropt_eta2"), "adropt_nbeta", "adropt_eta2"),
        ("+ controlul de putere", (E, "adropt_nbeta_pow"), (E, "adropt_nbeta"), "adropt_nbeta_pow", "adropt_nbeta"),
        ("+ garda r=0,3", (E, "adropt_all"), (E, "adropt_nbeta_pow"), "adropt_all", "adropt_nbeta_pow"),
        ("ADRopt + marjă + prag + putere cu gardă față de ADRopt", (E, "adropt_all"), (E, "adropt"), "adropt_all", "adropt"),
        ("ADRopt + marjă + prag + putere cu gardă față de ADR standard", (E, "adropt_all"), (E, "adrttn"), "adropt_all", "adrttn"),
        ("pragul singur t=0,05 (η=0)", (BZ, "adropt_nbfloor_t0.05"), (BZ, "adropt"), "adropt_nbfloor_t0.05", "adropt"),
        ("pragul singur t=0,10", (BZ, "adropt_nbfloor_t0.10"), (BZ, "adropt"), "adropt_nbfloor_t0.10", "adropt"),
        ("pragul singur t=0,20", (BZ, "adropt_nbfloor_t0.20"), (BZ, "adropt"), "adropt_nbfloor_t0.20", "adropt"),
        ("puterea singură (η=0)", (BZ, "adropt_pow"), (BZ, "adropt"), "adropt_pow", "adropt"),
        ("garda r=0,3 peste putere", (BZ, "adropt_powguard_r0.3"), (BZ, "adropt_pow"), "adropt_powguard_r0.3", "adropt_pow"),
        ("garda r=0,5 peste putere", (BZ, "adropt_powguard_r0.5"), (BZ, "adropt_pow"), "adropt_powguard_r0.5", "adropt_pow"),
        ("garda r=0,7 peste putere", (BZ, "adropt_powguard_r0.7"), (BZ, "adropt_pow"), "adropt_powguard_r0.7", "adropt_pow"),
        ("r=0,3 față de r=0,5", (BZ, "adropt_powguard_r0.3"), (BZ, "adropt_powguard_r0.5"), "adropt_powguard_r0.3", "adropt_powguard_r0.5"),
        ("r=0,5 față de r=0,7", (BZ, "adropt_powguard_r0.5"), (BZ, "adropt_powguard_r0.7"), "adropt_powguard_r0.5", "adropt_powguard_r0.7"),
        ("puterea cu η=2", (BZ, "adropt_eta2pow"), (BZ, "adropt_eta2"), "adropt_eta2pow", "adropt_eta2"),
    ]))
    A("""
**Analiză.**
- *ADRopt este sub standard cu FEC* în ambele simulatoare — consecința subestimării sub
  umbrire (S3). Corecțiile de mai jos pornesc de aici.
- *Marja, pragul, și cele două împreună cresc livrarea în ambele* (se reproduce). Cadrele pragului
  singur scad cu t în ambele; câștigul de livrare scade cu t în FLoRa și rămâne ~1 pp în ns-3 — t
  reglează costul mai mult decât livrarea.
- *Controlul de putere singur strică* (în ambele), pentru că ADRopt folosește marja câștigată ca
  să treacă la NbTrans = 1 (brațele cu putere și fără prag au NbTrans ≈ 1,0) — iar modelul lui e
  prea optimist. *Garda repară asta* în ambele, la oricare r testat. Ordinea r = 0,3 > 0,5 > 0,7 este
  semnificativă numai în FLoRa (S7).
- *Garda peste prag e inertă, bit cu bit, în ambele* — prezisă înainte de rulare (S7).
- *Față de ADR standard, ADRopt + marjă + prag + putere cu gardă dă semne opuse* (ns-3 peste, FLoRa sub): FLoRa este limitat
  de livrarea comenzilor (S11). Energia față de standard: ns-3 %s la %s cadre fizice; FLoRa %s
  la %s cadre. Cadrele nu măsoară energia (3.1 schimbă doar mărimea
  acestei observații, nu direcția ei).

**Avem (algoritm):** marja, pragul și combinația lor cresc livrarea cu FEC; puterea fără gardă
strică, garda repară; garda inertă sub prag. **Depinde de simulator:** poziția față de ADR
standard; efectul pasului de putere peste η+t.
""" % (pc(d_set_std[0]["e"]), pc(d_set_std[0]["tx"]), pc(d_set_std[1]["e"]), pc(d_set_std[1]["tx"])))

    # ---------------- S5
    eta = [("0", (E, "adropt"), "adropt"), ("0,5", (EF, "adropt_eta0.5"), "adropt_eta0.5"),
           ("1", (EF, "adropt_eta1"), "adropt_eta1"), ("2", (E, "adropt_eta2"), "adropt_eta2"),
           ("4", (EF, "adropt_eta4"), "adropt_eta4"), ("8", (EF, "adropt_eta8"), "adropt_eta8"),
           ("16", (EF, "adropt_eta16"), "adropt_eta16")]
    A("""### S5. Marja η cu FEC: baleiaj 0,5…16 — ambele simulatoare

**Întrebarea:** există un η optim? Derivarea (D4) prezicea o limită de stabilitate de câteva ori
mai mare cu FEC decât fără. **Campanii:** ns-3 ETAFEC_0915 + ENERGIE_0924; FLoRa arhiva +
`flora_2609/eta_codare`.

""")
    A(B.arms_table([("η = " + l, n, f) for l, n, f in eta]))
    A("\n" + B.steps_table([("η = %s față de η = 0" % l, n, (E, "adropt"), f, "adropt") for l, n, f in eta[1:]]))
    A("""
**Analiză.** Orice η > 0 crește livrarea în ambele (se reproduce). Forma diferă: în ns-3 platou
de la η = 1 (câștig ~1 pp, oricât de mare e η), în FLoRa creștere monotonă până la η = 16, cu
energie aproape dublă. Nicio inversare în niciunul (predicția D4 nu se observă în livrare).
**Avem:** η > 0 ajută cu FEC (algoritm). **Nu avem:** un η optim — η = 2 este o alegere, iar
forma curbei ține de simulator.
""")

    # ---------------- S6
    A("""### S6. Pragul t cu FEC: optimul, durata, transferul — numai ns-3 (în afară de S4)

**Întrebarea:** ce valoare pentru t? Rata măsurată e cuantizată, p̂ = k/(R+k), deci t selectează
un întreg k; pragul acționează numai în fereastra [k_t, k_P) (k_P = 9 la R = 20 cu PERmax 0,3).

**S6.1 Campania pragului** (FECT_*, 150.000 s, FEC, η = 0; R = 20 și R = 40; numai ns-3):
""")
    t = ["| Braț | R | k | livrare % | cadre fizice | NbTrans |", "|---|---|---|---|---|---|"]
    import re as _re
    items = []
    for camp, c in B.NS3.items():
        if not camp.startswith("FECT_"):
            continue
        for arm, reps in c["arms"].items():
            if reps[0].get("simTime") != 150000.0:
                continue
            mR = _re.match(r"R(\d+)_", arm)
            mk = _re.search(r"_k(\d+)", arm)
            k = int(mk.group(1)) if mk else 10 ** 6
            items.append((int(mR.group(1)), k, arm, reps))
    for R, k, arm, reps in sorted(items):
        t.append("| %s | %d | %s | %s ± %s | %s | %s |" % (
            arm, R, "fără prag" if k == 10 ** 6 else str(k), B.ro(B.m(reps, "der"), 3), B.ro(B.sd(reps, "der"), 2),
            B.thousands(B.m(reps, "tx")), B.ro(B.m(reps, "nb"), 3)))
    A("\n".join(t))
    k2 = B.ns3("FECT_20260829_212541", "R20_k2")
    k20 = B.ns3("FECT_20260904_085211", "R20_k20")
    A("""
Livrarea este statistic constantă pe tot intervalul admisibil (ANOVA din handoff §9c: R = 20
F = 0,67, p ≈ 0,70; R = 40 F = 1,54, p ≈ 0,17), iar cadrele scad monoton cu k. La R = 20, k = 20
(t ≈ 0,49) față de k = 2 (t = 0,05): %s, cadre %s. Platoul se rupe la p̂ ≈ 0,47…0,50 la ambele
ferestre. *Cifrele de cadre de aici nu sunt afectate de 3.1 (cu FEC, NbTrans ≤ 2 aproape
peste tot).*

**S6.2 Durata de 260.000 s** (LUNG260k_0914, seria de livrare pe intervale):
""" % (pp(B.step(k20, k2, "ns3")), pc(B.step(k20, k2, "ns3")["tx"])))
    A(B.ns3_only_table([("t = 0,05", (L260, "adropt_nbfloor_t0.05")), ("t = 0,49", (L260, "adropt_nbfloor_t0.49")),
                        ("η=2 + t = 0,05", (L260, "adropt_nbeta")), ("η=2 + t = 0,49", (L260, "adropt_nbeta_t0.49"))],
                       cols=("der", "tx", "nb")))
    A("""
**S6.3 Transferul t = 0,49 la durata scenariilor (65.000 s)** și variantele lui:
""")
    A(B.ns3_steps_table([
        ("pragul singur: t 0,49 față de 0,05 (65.000 s)", (T49, "adropt_nbfloor_t0.49"), (BZ, "adropt_nbfloor_t0.05")),
        ("η=2 + t: 0,49 față de 0,05 (65.000 s)", (T49, "adropt_nbeta_t0.49"), (E, "adropt_nbeta")),
        ("ADRopt + marjă + prag + putere cu gardă: 0,49 față de 0,05 (65.000 s)", (T49, "adropt_all_t0.49"), (E, "adropt_all")),
        ("pragul singur, 260.000 s", (L260, "adropt_nbfloor_t0.49"), (L260, "adropt_nbfloor_t0.05")),
        ("η=2 + t, 260.000 s", (L260, "adropt_nbeta_t0.49"), (L260, "adropt_nbeta")),
        ("η=2 + t, FĂRĂ FEC, 65.000 s", (T49N, "adropt_nbeta_nofec_t0.49"), (T49N, "adropt_nbeta_nofec")),
        ("fereastra FEC 32: t 0,49 față de 0,05", (EF, "adropt_fw32_t0.49"), (EF, "adropt_fw32_t0.05")),
    ]))
    A("""
**Analiză.** p̂ ≈ 0,5 nu se transferă la 65.000 s: livrarea scade semnificativ (pragul singur,
ADRopt + marjă + prag + putere cu gardă), iar ADRopt + marjă + prag nu mai egalează standardul. La 260.000 s diferența se
estompează, dar nu dispare. Fără FEC, t nu schimbă nimic (fereastra goală, S8.4). Fereastra FEC
de 32 nu salvează t = 0,49. **Avem (ns-3):** mecanismul ferestrei, curba de compromis la 150.000 s.
**Nu avem:** o valoare recomandată pentru t care să se transfere; nimic din S6.1–S6.3 în FLoRa.
""")

    # ---------------- S7
    A("""### S7. Controlul de putere și garda r (cu FEC)

**S7.1 Pasul de putere (derivarea D3: r = 10^(−ΔTP/10), 0,631 la 2 dB, 0,398 la 4 dB)** — ns-3
BAZA_0718 (2 dB) și ETAFEC_0915 (4 dB):
""")
    A(B.ns3_only_table([("2 dB, r = 0,3", (BZ, "adropt_powguard_r0.3")), ("2 dB, r = 0,5", (BZ, "adropt_powguard_r0.5")),
                        ("2 dB, r = 0,7", (BZ, "adropt_powguard_r0.7")), ("2 dB, r = 1 (fără gardă)", (BZ, "adropt_pow")),
                        ("4 dB, r = 0,3", (EF, "adropt_tp4_r0.3")), ("4 dB, r = 0,4", (EF, "adropt_tp4_r0.4")),
                        ("4 dB, r = 0,5", (EF, "adropt_tp4_r0.5")), ("4 dB, r = 0,7", (EF, "adropt_tp4_r0.7"))],
                       cols=("der", "tx", "nb", "cmds")))
    A("""
În ns-3 cea mai mare scădere e între 0,5 și 0,7 la 2 dB și între 0,4 și 0,5 la 4 dB — deplasare în
direcția prezisă, nerezolvată statistic (1,24 σ și 1,41 σ). În FLoRa (numai 2 dB, S4) livrarea
scade semnificativ la fiecare pas, începând deja între 0,3 și 0,5 (r = 0,3 față de 0,5: %s):
marginea e sub 0,631. Cadrele
sunt practic identice la toate r, deci efectul gărzii se vede numai în energie (FLoRa: r = 0,3
costă %s energie față de r = 1).

**S7.2 Inerția gărzii (t < r·PERmax ⇒ garda nu poate schimba nicio decizie).** Prezisă înainte de
rulare:
""" % (pp(sf("adropt_powguard_r0.3", "adropt_powguard_r0.5")), pc(sf("adropt_powguard_r0.3", "adropt_pow")["e"])))
    A(B.steps_table([
        ("dens, FEC: ADRopt + marjă + prag + putere cu gardă față de η+t+putere", (E, "adropt_all"), (E, "adropt_nbeta_pow"), "adropt_all", "adropt_nbeta_pow"),
        ("verificare, FEC: idem", (HO, "all_fectrue"), (HO, "pow_fectrue"), "all_fectrue", "pow_fectrue"),
        ("verificare, fără FEC (garda activă)", (HO, "all_fecfalse"), (HO, "pow_fecfalse"), "all_fecfalse", "pow_fecfalse"),
        ("dens, fără FEC (garda activă)", (E, "adropt_all_nofec"), (E, "adropt_nbeta_pow_nofec"), None, None),
    ]))
    A("""
**Avem:** inerția, bit cu bit în ambele (proprietate a algoritmului — identitatea rămâne validă și
pe topologia de verificare, pentru că nu depinde de NbTrans). Fără FEC garda e activă, dar efectul
ei e zgomot. **Nu avem:** poziția marginii D3 confirmată (ns-3 nerezolvat, FLoRa sub valoare).
""")

    # ---------------- S8
    A("""### S8. Celula densă, fără FEC — configurația din rețelele reale

**Întrebarea:** ce aduce fiecare corecție când singurul mecanism de recuperare este retransmisia
(PERmax = 0,01)? **Campanii:** ns-3 PLASA_0925 (brațele fără putere, plasa fidelă), ENERGIE_0924
(brațele cu putere), CAUZE_0927 (pasul 0); FLoRa arhiva (`dense1k_nofec`) + `flora_2609/fara_codare`.

**S8.1 Brațe și lanț**
""")
    A(B.arms_table([
        ("ADR standard", (PL, "adrttn_nofec"), "adrttn_nofec"),
        ("ADRopt", (PL, "adropt_nofec"), "adropt_nofec"),
        ("ADRopt + η=2", (PL, "adropt_eta2_nofec"), "adropt_eta2_nofec"),
        ("ADRopt + η=2 + t=0,05", (PL, "adropt_nbeta_nofec"), "adropt_nbeta_nofec"),
        ("… + putere", (E, "adropt_nbeta_pow_nofec"), None),
        ("… + putere + gardă r=0,3", (E, "adropt_all_nofec"), None),
        ("ADRopt + putere (η=0) — pasul 0", (CZ, "adropt_pow_nofec"), None),
        ("ADRopt + putere + gardă (η=0) — pasul 0", (CZ, "adropt_powguard_r0.3_nofec"), None),
    ]))
    A("\n" + B.steps_table([
        ("ADRopt față de ADR standard", (PL, "adropt_nofec"), (PL, "adrttn_nofec"), "adropt_nofec", "adrttn_nofec"),
        ("+ marja η=2", (PL, "adropt_eta2_nofec"), (PL, "adropt_nofec"), "adropt_eta2_nofec", "adropt_nofec"),
        ("+ pragul t=0,05", (PL, "adropt_nbeta_nofec"), (PL, "adropt_eta2_nofec"), "adropt_nbeta_nofec", "adropt_eta2_nofec"),
        ("marja + prag față de ADRopt", (PL, "adropt_nbeta_nofec"), (PL, "adropt_nofec"), "adropt_nbeta_nofec", "adropt_nofec"),
        ("marja + prag față de ADR standard", (PL, "adropt_nbeta_nofec"), (PL, "adrttn_nofec"), "adropt_nbeta_nofec", "adrttn_nofec"),
        ("+ putere (peste η+t)", (E, "adropt_nbeta_pow_nofec"), (PL, "adropt_nbeta_nofec"), None, None),
        ("+ gardă (peste η+t+putere)", (E, "adropt_all_nofec"), (E, "adropt_nbeta_pow_nofec"), None, None),
        ("ADRopt + marjă + prag + putere cu gardă față de ADRopt", (E, "adropt_all_nofec"), (PL, "adropt_nofec"), None, None),
        ("pasul 0: puterea singură (η=0)", (CZ, "adropt_pow_nofec"), (CZ, "adropt_nofec"), None, None),
        ("pasul 0: putere + gardă față de ADRopt", (CZ, "adropt_powguard_r0.3_nofec"), (CZ, "adropt_nofec"), None, None),
    ]))
    A("""
*Brațul FLoRa „η=2 + t” este cel din arhivă (07-18); plasa FLoRa nu ridică puterea (3.3), deci e
comparabil.*

**S8.2 Marja η fără FEC, baleiaj** (NOFECSW_0827, numai ns-3, plasa veche — irelevantă în celula
densă, 3.3):
""")
    arms = ["base", "eta0.5", "eta1", "eta2", "eta4", "eta8", "eta16"]
    A(B.ns3_only_table([("ADRopt (η=0)" if a == "base" else "η = " + a[3:].replace(".", ","), (NSW, a)) for a in arms], cols=("der", "tx", "nb", "sf")))
    A("\n" + B.ns3_steps_table([("η = %s față de η = 0" % a[3:].replace(".", ","), (NSW, a), (NSW, "base")) for a in arms[1:]]))
    A("""
În ns-3 orice η ∈ [0,5; 16] ajută (platou η ≈ 1–2); în FLoRa η = 2 strică (S8.1). Baleiajul nu a
rulat în FLoRa (oglinda din august s-a oprit la 3 din 45 de rulări).

**S8.3 Pragul t fără FEC, baleiaj k = 1…6** (NOFECSW_0827, numai ns-3):
""")
    arms = ["t_k1", "t_k2", "t_k3", "t_k4", "t_k5", "t_k6"]
    A(B.ns3_steps_table([("k = %s față de ADRopt" % a[3:], (NSW, a), (NSW, "base")) for a in arms]))
    A("""
Niciun k nu schimbă livrarea (ANOVA F = 0,64, p = 0,67); cadrele cresc. Motivul: la PERmax = 0,01,
k_P = 1, deci ținta se strânge la prima pierdere, înaintea pragului.

**S8.4 PERmax: fereastra pragului, verificată direct.** Diferența η2+t − η2 la fiecare țintă
(PLASA_0925; FLoRa numai 0,01 și 0,25):
""")
    pm = [("0,01", "adropt_eta2_nofec", "adropt_nbeta_nofec", True), ("0,03", "adropt_eta2_nofec_pm0.03", "adropt_nbeta_nofec_pm0.03", False),
          ("0,05", "adropt_eta2_nofec_pm0.05", "adropt_nbeta_nofec_pm0.05", False), ("0,10", "adropt_eta2_nofec_pm0.10", "adropt_nbeta_nofec_pm0.10", False),
          ("0,25", "adropt_eta2_nofec_pm0.25", "adropt_nbeta_nofec_pm0.25", True)]
    A(B.steps_table([("prag la PERmax %s" % p, (PL, b), (PL, a), b if f else None, a if f else None) for p, a, b, f in pm]))
    A("\n" + B.steps_table([("η2+t la PERmax %s față de ADRopt la 0,01" % p, (PL, b), (PL, "adropt_nofec"), b if f else None, "adropt_nofec" if f else None) for p, a, b, f in pm]))
    A("""
**Analiză.** Efectul pragului crește monoton cu lățimea ferestrei, iar la 0,25 se reproduce
puternic — mecanismul ferestrei este al algoritmului. Dar relaxarea țintei ca să deschizi
fereastra costă mai multă livrare decât aduce pragul: la orice PERmax > 0,01, η2+t livrează sub
ADRopt la 0,01 (în ambele la 0,25). Ca soluție fără FEC, calea aceasta nu merge.

**S8.5 Plasa de siguranță:** irelevantă în celula densă (3.3).

**S8.6 Cauza pierderilor, % din transmisiile fizice** (ns-3 CAUZE_0927 — contoare la poartă,
mereu active de la 2026-09-27; FLoRa din contoarele porții, aceleași rulări ca S8.1):
""")
    t = ["| Braț | ns-3 recepționat | ns-3 coliziune | ns-3 sub sensibilitate | ns-3 poarta emitea | ns-3 comenzi/ED | "
         "FLoRa recepționat | FLoRa coliziune | FLoRa sub sensibilitate | FLoRa comenzi/ED |", "|" + "---|" * 10]
    for lbl, a, f in [("ADR standard", "adrttn_nofec", "adrttn_nofec"), ("ADRopt", "adropt_nofec", "adropt_nofec"),
                      ("ADRopt + η=2", "adropt_eta2_nofec", "adropt_eta2_nofec"), ("ADRopt + putere", "adropt_pow_nofec", None),
                      ("ADRopt + putere + gardă", "adropt_powguard_r0.3_nofec", None)]:
        r = B.ns3(CZ, a)
        row = [lbl] + ["%s%%" % B.ro(B.m(r, k), 1) for k in ("gw_received", "gw_interfered", "gw_under_sens", "gw_lost_tx")] + [B.ro(B.m(r, "cmds"), 2)]
        if f:
            F = B.flo(f)
            row += ["%s%%" % B.ro(B.m(F, k), 1) for k in ("rxok", "coll", "sens")] + [B.ro(B.m(F, "cmds"), 2)]
        else:
            row += ["nerulat", "—", "—", "—"]
        t.append("| " + " | ".join(row) + " |")
    A("\n".join(t))
    rn = {a: B.ns3(CZ, a) for a in ("adropt_nofec", "adropt_eta2_nofec", "adropt_pow_nofec")}
    A("""
*„Niciun demodulator liber” este 0,0%% în toate brațele ns-3. În FLoRa, restul până la 100%% sunt
cadre începute dar pierdute altfel (poarta emitea etc.) — contorul FLoRa nu le separă.*

**Analiză.**
- *Marja repară acoperirea în ambele*: pierderile sub sensibilitate scad (ns-3 %s%% → %s%%, FLoRa
  %s%% → %s%%) — se reproduce.
- *Plătește în alt loc, diferit pe simulator*: în FLoRa urcă SF-ul (%s → %s), timpul în aer
  crește și coliziunile se triplează (%s%% → %s%%); în ns-3 coliziunile nu cresc (captura de 6 dB),
  dar cresc pierderile cât poarta emite downlink (%s%% → %s%%). **Acesta este mecanismul semnelor
  opuse ale marjei fără FEC** (ipoteza capturii, confirmată prin contoare).
- *Pasul 0*: cu putere, ADRopt trece dispozitivele pe SF7 și renunță la repetiții (NbTrans %s → %s),
  pe baza modelului. Pierderea per transmisie scade (%s%% → %s%%), dar fără repetiții livrarea per
  pachet scade (%s).

**Avem (algoritm):** ADRopt bate standardul fără FEC; pragul inert la ținta 0,01 (și de ce);
mecanismul ferestrei; marja reduce pierderile de acoperire. **Depinde de simulator:** efectul net
al marjei. **Negativ (ns-3):** puterea singură, puterea peste η+t, relaxarea PERmax. **Nu avem:**
nicio corecție care să aducă un plus reprodus fără FEC.
""" % (B.ro(B.m(rn["adropt_nofec"], "gw_under_sens"), 1), B.ro(B.m(rn["adropt_eta2_nofec"], "gw_under_sens"), 1),
       B.ro(B.m(B.flo("adropt_nofec"), "sens"), 1), B.ro(B.m(B.flo("adropt_eta2_nofec"), "sens"), 1),
       B.ro(B.m(B.flo("adropt_nofec"), "sf"), 2), B.ro(B.m(B.flo("adropt_eta2_nofec"), "sf"), 2),
       B.ro(B.m(B.flo("adropt_nofec"), "coll"), 1), B.ro(B.m(B.flo("adropt_eta2_nofec"), "coll"), 1),
       B.ro(B.m(rn["adropt_nofec"], "gw_lost_tx"), 1), B.ro(B.m(rn["adropt_eta2_nofec"], "gw_lost_tx"), 1),
       B.ro(B.m(rn["adropt_nofec"], "nb"), 2), B.ro(B.m(rn["adropt_pow_nofec"], "nb"), 2),
       B.ro(100 - B.m(rn["adropt_nofec"], "gw_received"), 1), B.ro(100 - B.m(rn["adropt_pow_nofec"], "gw_received"), 1),
       pp(d_p0)))

    # ---------------- S9
    A("""### S9. Topologia de verificare (parametri înghețați) — ambele simulatoare (FLoRa reluat 2026-09-28)

**Întrebarea:** se generalizează corecțiile pe o topologie pe care nu au fost reglate? 500 de
dispozitive, disc de 2 km (legături de ~2 ori mai lungi), sămânță independentă; criterii
pre-înregistrate pe 2026-07-22: (a) η+t ≥ ADRopt în ambele regimuri; (b) fără FEC, η+t > ADR
standard. **Campanii:** ns-3 HO_0924 (standard, putere, set complet) și HOPLASA_0925 (ADRopt,
η+t — plasa fidelă); FLoRa `flora_2809/verificare/` — reluat cu repetițiile NbTrans reparate (3.2).
Plasa de siguranță a FLoRa nu ridică puterea (3.3), deci brațele FLoRa sunt comparabile cu cele
ns-3 cu plasa fidelă.
""")
    for fec, lbl in (("true", "cu FEC"), ("false", "fără FEC")):
        x = "_fec" + fec
        A("\n**S9.%s %s**\n" % ("1" if fec == "true" else "2", "Cu FEC" if fec == "true" else "Fără FEC"))
        A(B.arms_table([
            ("ADR standard", (HO, "adrttn" + x), "adrttn" + x),
            ("ADRopt", (HP, "stock" + x), "stock" + x),
            ("ADRopt + η=2 + t", (HP, "nbeta" + x), "nbeta" + x),
            ("… + putere", (HO, "pow" + x), "pow" + x),
            ("… + putere + gardă", (HO, "all" + x), "all" + x),
        ]))
        A("\n" + B.steps_table([
            ("ADRopt față de ADR standard", (HP, "stock" + x), (HO, "adrttn" + x), "stock" + x, "adrttn" + x),
            ("+ marja + pragul", (HP, "nbeta" + x), (HP, "stock" + x), "nbeta" + x, "stock" + x),
            ("+ controlul de putere", (HO, "pow" + x), (HP, "nbeta" + x), "pow" + x, "nbeta" + x),
            ("+ garda", (HO, "all" + x), (HO, "pow" + x), "all" + x, "pow" + x),
            ("ADRopt + marjă + prag + putere cu gardă față de ADRopt", (HO, "all" + x), (HP, "stock" + x), "all" + x, "stock" + x),
            ("ADRopt + marjă + prag + putere cu gardă față de ADR standard", (HO, "all" + x), (HO, "adrttn" + x), "all" + x, "adrttn" + x),
            ("marja + pragul față de ADR standard", (HP, "nbeta" + x), (HO, "adrttn" + x), "nbeta" + x, "adrttn" + x),
        ]))
    a_fec = (sn((HP, "nbeta_fectrue"), (HP, "stock_fectrue")), sf("nbeta_fectrue", "stock_fectrue"))
    a_nf = (sn((HP, "nbeta_fecfalse"), (HP, "stock_fecfalse")), sf("nbeta_fecfalse", "stock_fecfalse"))
    b_nf = (sn((HP, "nbeta_fecfalse"), (HO, "adrttn_fecfalse")), sf("nbeta_fecfalse", "adrttn_fecfalse"))
    all_nf = (sn((HO, "all_fecfalse"), (HP, "stock_fecfalse")), sf("all_fecfalse", "stock_fecfalse"))
    pw_fec = (sn((HO, "pow_fectrue"), (HP, "nbeta_fectrue")), sf("pow_fectrue", "nbeta_fectrue"))
    A("""
**S9.3 FLoRa înainte și după reparația repetițiilor** (livrare %, aceleași semințe și configurații):
""")
    t = ["| Braț | FEC | FLoRa fără repetiții (vechi) | FLoRa cu repetiții (reluat) | Δ | ns-3 |", "|---|---|---|---|---|---|"]
    for a in ("adrttn", "stock", "nbeta", "pow", "all"):
        for x, lx in (("_fectrue", "cu"), ("_fecfalse", "fără")):
            o, n_ = B.flo(a + x + "_vechi"), B.flo(a + x)
            c = HP if a in ("stock", "nbeta") else HO
            t.append("| %s | %s | %s | %s | %s | %s |" % (a, lx, lv(o), lv(n_), B.ro(B.m(n_, "der") - B.m(o, "der"), 2, True),
                                                       lv(B.ns3(c, a + x))))
    A("\n".join(t))
    A("""
**Analiză (ambele simulatoare valide).**
- Criteriul (a): cu FEC ✔ în ambele (%s / %s); **fără FEC ✘ în ambele** — marja + pragul scad livrarea
  (%s / %s; în FLoRa sub pragul de 3 σ, dar în aceeași direcție). Criteriul (b) ✔ în ambele (%s / %s).
  Concluzia din 07-23 se reduce la: corecțiile generalizează cu FEC, nu și fără.
- **ADRopt bate standardul fără FEC și pe această topologie**, în ambele — rezultatul din celula densă
  se generalizează. Cu FEC, ADRopt e sub standard în ambele (ca în celula densă).
- Fără FEC, pasul de putere ajută în ambele, iar ADRopt + marjă + prag + putere cu gardă bate standardul în ambele; față de
  ADRopt însă, ADRopt + marjă + prag + putere cu gardă e peste în ambele dar semnificativ numai în ns-3 (%s / %s), la %s / %s
  energie. În celula densă același set dă %s față de ADRopt (ns-3). Nu e un plus atribuibil.
- Cu FEC rămân diferențe între simulatoare: pasul de putere are semne opuse (%s / %s), iar poziția
  față de standard diferă (marja + prag: %s / %s; ADRopt + marjă + prag + putere cu gardă: %s / %s). Explicația pentru putere
  (backoff-ul din dispozitiv, numai ns-3) rămâne neverificată.

**Avem (algoritm):** ADRopt peste standard fără FEC și sub el cu FEC; marja + pragul și ADRopt + marjă + prag + putere cu gardă
ridică ADRopt cu FEC; puterea ajută fără FEC pe această topologie; garda inertă cu FEC. **Nu avem:**
un plus al corecțiilor fără FEC; efectul net al puterii cu FEC.
""" % (pp(a_fec[0]), pp(a_fec[1]), pp(a_nf[0]), pp(a_nf[1]), pp(b_nf[0]), pp(b_nf[1]),
       pp(all_nf[0]), pp(all_nf[1]), pc(all_nf[0]["e"]), pc(all_nf[1]["e"]),
       pp(sn((E, "adropt_all_nofec"), (PL, "adropt_nofec"))), pp(pw_fec[0]), pp(pw_fec[1]),
       pp(sn((HP, "nbeta_fectrue"), (HO, "adrttn_fectrue"))), pp(sf("nbeta_fectrue", "adrttn_fectrue")),
       pp(sn((HO, "all_fectrue"), (HO, "adrttn_fectrue"))), pp(sf("all_fectrue", "adrttn_fectrue"))))

    # ---------------- S10
    A("""### S10. Pornirea din valorile implicite (SF12 / 14 dBm), fără FEC, 1/2/4 porți

**Întrebarea:** cât de repede coboară flota din configurația de aderare? **Campanii:** ns-3
RW_0720; FLoRa arhiva `dense1k_rw`. Puterea pornește de la maxim, deci plasa de siguranță (3.3) nu
contează; în FLoRa ciclul de funcționare e activ (3.2), dar NbTrans rămâne ~1 oricum.
""")
    for g in ("1", "2", "4"):
        x = "_gw" + g
        A("\n**%s**\n" % {"1": "1 poartă", "2": "2 porți", "4": "4 porți"}[g])
        A(B.arms_table([(lbl, (RW, "rw_%s%s" % (a, x)), "rw_%s%s" % (a, x)) for lbl, a in
                        (("ADR standard", "adrttn"), ("ADRopt", "stock"), ("ADRopt + marjă + prag", "nbeta"), ("ADRopt + marjă + prag + putere cu gardă", "all"))]))
        A("\n" + B.steps_table([
            ("ADRopt față de ADR standard", (RW, "rw_stock" + x), (RW, "rw_adrttn" + x), "rw_stock" + x, "rw_adrttn" + x),
            ("+ marja + pragul", (RW, "rw_nbeta" + x), (RW, "rw_stock" + x), "rw_nbeta" + x, "rw_stock" + x),
            ("+ putere + gardă", (RW, "rw_all" + x), (RW, "rw_nbeta" + x), "rw_all" + x, "rw_nbeta" + x),
        ]))
    A("""
**Analiză.** În FLoRa dispozitivele nu primesc practic nicio comandă (%s comenzi/dispozitiv la 1
poartă) și rămân pe SF12: algoritmii nu ajung să acționeze, diferențele dintre brațe sunt mici și
nu țin de ADR. În ns-3 ADRopt coboară dintr-o singură comandă și bate standardul cu 7–18 pp;
corecțiile nu adaugă nimic (sau scad la 1 poartă). **Avem:** limita de fezabilitate impusă de
downlink (semne opuse = modelul de downlink); avantajul de coborâre al ADRopt, numai ns-3.
**Nu avem:** vreun efect al corecțiilor la aderare.
""" % B.ro(B.m(B.flo("rw_stock_gw1"), "cmds"), 2))

    # ---------------- S11
    A("""### S11. Saturarea downlink-ului în FLoRa (2026-06-29, reprodus în `~/dev/scripturi/downlink_starvation/`)

FLoRa trimite comanda ADR pe canalul și SF-ul uplink-ului (RX1), iar poarta are ciclu de
funcționare; ns-3 folosește RX2 dedicat. La nED = 200 cu SF de start ≥ 11, dispozitivele FLoRa
rămân blocate pe SF12 (livrare ~0,75), iar ns-3 rămâne la ~1,0 la orice SF. Diferență de model,
nu eroare (ns-3 e mai aproape de standard). **Avem:** mecanismul care explică de ce, la densitate
mare, FLoRa nu poate arăta câștigul oricărui algoritm ADR care depinde de comenzi.
""")

    # ---------------- S12
    A("""### S12. Cadența deciziilor și celula redusă (2026-09-28 … 10-01) — ambele simulatoare

**Problema.** Până la 2026-09-28 ambele porturi redecideau ADRopt la fiecare cadru recepționat
(fereastra corectă, ultimele 20 de cadre, dar decizie la fiecare cadru, comandă numai la schimbare);
ADR standard era evaluat la fiecare cadru în ns-3 și o dată la 20 de cadre în FLoRa. **Acum:**
ADRopt decide o dată la 20 de cadre unice și trimite mereu decizia; ADR standard urmează cadența
TTN în ambele. Cadența veche rămâne disponibilă (`--adrDecisionPeriod=1 --adrTtnCadence=false`,
respectiv `adrOptDecisionPeriod = 1`, `adrTtnCadence = false`) și reproduce bit cu bit rulările vechi.
Detalii în changelog.

**Celula redusă, calibrată față de arhivă (cadența inițială, 3 repetiții).** Aceeași celulă densă
(disc de 1 km, 300 s, 200 de pachete, pornire SF7/2 dBm), primele N dispozitive din topologia
înghețată; aceleași perechi de brațe ca 5.1–5.2 (17 afirmații):

| N | Verdicte identice cu celula de 1.000 | Ce se schimbă |
|---|---|---|
| 250 | 7 din 17 | ns-3 cu FEC ajunge la 99,2–99,9% la toate brațele (efectele dispar); cele 3 rezultate cu semne opuse dispar |
| 500 | 13 din 17, **toate cele din 5.1** | cele 3 cu semne opuse și pasul de putere; mărimile diferă (ns-3 cu FEC ≈ jumătate) |

Semnele opuse din FLoRa sunt un efect de densitate (legătură doză–răspuns): marja fără FEC
+0,78 / +0,09 / −1,88 pp la 250 / 500 / 1.000 de dispozitive; ADRopt + marjă + prag + putere cu gardă față de standard cu
FEC +1,46 / −0,05 / −0,49 pp. FLoRa cu FEC e limitat de legătură (21–30% din cadre sub
sensibilitate, la orice N), ns-3 nu (16–17%) — compatibil cu diferența de propagare din
`adropt.cc`. Comparațiile: `simulations/redus/comparatie_n250_vechi.md`, `comparatie_n500_vechi.md`.

**Cadența lucrării față de cea inițială, ambele la 500 de dispozitive: 10 din 17 verdicte rămân.**
Se păstrează: ADRopt față de standard fără FEC (+7,62 / +11,05 pp) și cu FEC (−0,84 / −5,60),
pragul t = 0,05 cu FEC (după marjă +0,64 / +5,27; singur +0,83 / +5,69; ADRopt + marjă + prag + putere cu gardă +0,82 / +5,76),
ambele efecte PERmax 0,25, puterea strică și cu η = 2. Slăbesc: marja η = 2 cu FEC (+0,12, nesemnificativ,
/ +0,47; înainte +0,54 / +2,16) — marja se integrează acum o dată la 20 de cadre, deci η trebuie
reacordat; η = 0,5 nesemnificativ în ambele; puterea fără gardă nesemnificativă (−0,59 / −0,09),
garda +0,70 (2,9 σ) / +2,27. Marja fără FEC devine pozitivă în ambele (+0,74 / +0,86, se reproduce);
pragul la PERmax 0,01 dă +0,36 pp în ns-3 (3,1 σ, la limită). Livrarea absolută a brațelor FLoRa cu
FEC scade cu 1–3 pp. Comparația: `scripturi/istoric/tools/compare_redus.py --ref-ns3 … --ref-flora …`.

**Pragul de SNR cu cadența lucrării:** tabelul din S2 (pragurile coboară cu 0–2,5 dB).

**Avem:** replicarea cu cadența lucrării; lista afirmațiilor din celula densă care supraviețuiesc
cadenței (verdict, la 500 de dispozitive). **Nu avem:** cifrele celulei de 1.000 de dispozitive cu
cadența lucrării; ADR standard în baleiajul SNR cu cadența lucrării; η reacordat.

**Unelte:** `scripturi/ned_topology/gen_redus_inis.py` + `simulations/ruleaza_redus.sh` (FLoRa),
`scratch/adropt/run_dense1k_redus.sh` (ns-3, `N_DEVICES`, `EXTRA_ARGS` în `run_dense1k_sweep.sh`),
`scripturi/ned_topology/gen_snr_prag_ini.py` + `simulations/ruleaza_redus_snr_prag.sh`,
`scripturi/istoric/tools/compare_redus.py`, `python3 -m lora_analysis prag`. Rezultatele reduse stau în `results_redus/`
(ns-3) și `simulations/redus/` (FLoRa), separat de `results/`.
""")

    # ---------------- S13, S14
    A(s13(B))
    import history_s14  # noqa: E402  (P6, 2026-10-05)
    A(history_s14.s14(B))
    import history_s15  # noqa: E402  (fereastra FEC din FLoRa, 2026-10-12)
    A(history_s15.s15(B))
    A(history_s15.s16(B))   # campania finala cu 100 de dispozitive, 2026-10-12
    A(history_s15.s17(B))   # seturile cu codare de 1000 / 500 si verificarea, corectate 2026-10-18 ... 19
    A(history_s15.s18(B))   # verificarea configuratiei, plasa cu FEC pe verificare, 2026-10-24

    # ================================================================ 5. inventar
    A("""## 5. Inventarul — ce avem și ce nu avem

Tabelele 5.1–5.4 sunt din campaniile inițiale. Verdictele campaniei finale sunt în S13 și, unde
diferă, au prioritate; documentele de la 2026-10-03 le folosesc pe ele.

### 5.1 Atribuite algoritmului (se reproduc în ambele, scenariu valid în ambele)

| # | Rezultat | ns-3 | FLoRa | Scenariu |
|---|---|---|---|---|""")
    inv = [
        ("ADRopt bate ADR standard fără FEC", sn((PL, "adropt_nofec"), (PL, "adrttn_nofec")), sf("adropt_nofec", "adrttn_nofec"), "S8, dens"),
        ("ADRopt e sub ADR standard cu FEC (subestimarea sub umbrire)", sn((E, "adropt"), (E, "adrttn")), sf("adropt", "adrttn"), "S4, dens"),
        ("marja η=2 crește livrarea cu FEC", sn((E, "adropt_eta2"), (E, "adropt")), sf("adropt_eta2", "adropt"), "S4"),
        ("orice η ∈ [0,5; 16] crește livrarea cu FEC (η=0,5)", sn((EF, "adropt_eta0.5"), (E, "adropt")), sf("adropt_eta0.5", "adropt"), "S5"),
        ("pragul t=0,05 (după marjă) crește livrarea cu FEC", sn((E, "adropt_nbeta"), (E, "adropt_eta2")), sf("adropt_nbeta", "adropt_eta2"), "S4"),
        ("pragul singur t=0,05 crește livrarea cu FEC", sn((BZ, "adropt_nbfloor_t0.05"), (BZ, "adropt")), sf("adropt_nbfloor_t0.05", "adropt"), "S4"),
        ("ADRopt + marjă + prag + putere cu gardă față de ADRopt, cu FEC", sn((E, "adropt_all"), (E, "adropt")), sf("adropt_all", "adropt"), "S4"),
        ("puterea fără gardă strică (cu FEC)", sn((BZ, "adropt_pow"), (BZ, "adropt")), sf("adropt_pow", "adropt"), "S4"),
        ("garda r=0,3 repară puterea (cu FEC)", sn((BZ, "adropt_powguard_r0.3"), (BZ, "adropt_pow")), sf("adropt_powguard_r0.3", "adropt_pow"), "S4"),
        ("puterea strică și cu η=2", sn((BZ, "adropt_eta2pow"), (BZ, "adropt_eta2")), sf("adropt_eta2pow", "adropt_eta2"), "S4"),
        ("pragul e inert fără FEC la PERmax 0,01", sn((PL, "adropt_nbeta_nofec"), (PL, "adropt_eta2_nofec")), sf("adropt_nbeta_nofec", "adropt_eta2_nofec"), "S8.4"),
        ("pragul acționează când PERmax deschide fereastra (0,25)", sn((PL, "adropt_nbeta_nofec_pm0.25"), (PL, "adropt_eta2_nofec_pm0.25")), sf("adropt_nbeta_nofec_pm0.25", "adropt_eta2_nofec_pm0.25"), "S8.4"),
        ("relaxarea PERmax la 0,25 scade livrarea sub ADRopt", sn((PL, "adropt_nbeta_nofec_pm0.25"), (PL, "adropt_nofec")), sf("adropt_nbeta_nofec_pm0.25", "adropt_nofec"), "S8.4"),
        ("ADRopt bate ADR standard fără FEC — și pe topologia de verificare", sn((HP, "stock_fecfalse"), (HO, "adrttn_fecfalse")), sf("stock_fecfalse", "adrttn_fecfalse"), "S9"),
        ("ADRopt e sub ADR standard cu FEC — și pe topologia de verificare", sn((HP, "stock_fectrue"), (HO, "adrttn_fectrue")), sf("stock_fectrue", "adrttn_fectrue"), "S9"),
        ("marja + pragul cresc livrarea cu FEC, verificare", sn((HP, "nbeta_fectrue"), (HP, "stock_fectrue")), sf("nbeta_fectrue", "stock_fectrue"), "S9"),
        ("ADRopt + marjă + prag + putere cu gardă față de ADRopt cu FEC, verificare", sn((HO, "all_fectrue"), (HP, "stock_fectrue")), sf("all_fectrue", "stock_fectrue"), "S9"),
        ("puterea peste η+t fără FEC, verificare", sn((HO, "pow_fecfalse"), (HP, "nbeta_fecfalse")), sf("pow_fecfalse", "nbeta_fecfalse"), "S9"),
        ("ADRopt + marjă + prag + putere cu gardă bate standardul fără FEC, verificare", sn((HO, "all_fecfalse"), (HO, "adrttn_fecfalse")), sf("all_fecfalse", "adrttn_fecfalse"), "S9"),
        ("marja + pragul peste standard fără FEC, verificare (criteriul b)", sn((HP, "nbeta_fecfalse"), (HO, "adrttn_fecfalse")), sf("nbeta_fecfalse", "adrttn_fecfalse"), "S9"),
    ]
    for i, (lbl, a, b, sc) in enumerate(inv, 1):
        A("| %d | %s | %s | %s | %s |" % (i, lbl, pp(a), pp(b), sc))
    n = len(inv)
    A("""| %d | garda e inertă când pragul e activ (t < r·PERmax) | identic | identic | S7.2 |
| %d | marja scade pierderile sub sensibilitate fără FEC | %s%% → %s%% | %s%% → %s%% | S8.6 |
| %d | echivalența la nivel fizic (cu diferența de captură) | — | — | S1 |
| %d | replicarea ADRopt, acord 0–1 dB între simulatoare (cadența lucrării; 0–2 dB cu cea inițială) | — | — | S2 |
| %d | subestimarea sub umbrire (motivația marjei) | — | — | S3 |
""" % (n + 1, n + 2, B.ro(B.m(rn["adropt_nofec"], "gw_under_sens"), 1), B.ro(B.m(rn["adropt_eta2_nofec"], "gw_under_sens"), 1),
       B.ro(B.m(B.flo("adropt_nofec"), "sens"), 1), B.ro(B.m(B.flo("adropt_eta2_nofec"), "sens"), 1), n + 3, n + 4, n + 5))

    A("""### 5.2 Depind de simulator (semne opuse sau formă diferită)

| Rezultat | ns-3 | FLoRa | Mecanism |
|---|---|---|---|
| marja η=2 fără FEC | %s | %s | coliziunile (captura 6 vs ~1 dB), S8.6 |
| marja + prag față de ADRopt, fără FEC | %s | %s | idem |
| forma curbei η cu FEC | platou de la η=1 | crește până la 16 | neidentificat |
| ADRopt + marjă + prag + putere cu gardă față de ADR standard, cu FEC | %s | %s | livrarea comenzilor în FLoRa (S11) |
| pasul de putere peste η+t, cu FEC | %s | %s | neidentificat |
| ordinea r = 0,3 / 0,5 / 0,7 | nerezolvată | semnificativă | — |
| ADRopt față de standard la aderare (1 poartă) | %s | %s | downlink-ul FLoRa (S10) |
| pasul de putere cu FEC, verificare | %s | %s | neverificat (backoff-ul din dispozitiv?) |
| marja + pragul față de standard cu FEC, verificare | %s | %s | neidentificat |

### 5.3 Numai ns-3 (nerulate sau invalide în FLoRa)

- campania pragului (S6.1, %d de rulări, 150.000 s) și regula „p̂ ≈ 0,5”;
- durata de 260.000 s și transferul t = 0,49 (S6.2–S6.3), fereastra FEC 32;
- pasul de putere 4 dB (S7.1);
- baleiajele η și t fără FEC (S8.2–S8.3); PERmax 0,03 / 0,05 / 0,10 (S8.4);
- toate brațele cu putere fără FEC în celula densă, inclusiv pasul 0 (S8.1);
- pe topologia de verificare: ADRopt + marjă + prag + putere cu gardă față de ADRopt fără FEC (FLoRa același semn, 2,8 σ);
  ADRopt + marjă + prag + putere cu gardă față de standard cu FEC (FLoRa +0,12, nesemnificativ);
- efectul corecțiilor la aderare (S10), pentru că în FLoRa algoritmii nu ajung să acționeze;
- cauza pierderilor „poarta emitea” (numai ns-3 o separă).

### 5.4 Rezultate negative (testate, nu funcționează)

| Ce s-a încercat | Rezultat | Unde |
|---|---|---|
| marja fără FEC | %s în FLoRa (ns-3 %s) | S8.1 |
| marja + pragul fără FEC, verificare (plasa fidelă) | %s (FLoRa: același semn, S9) | S9 |
| pragul fără FEC, orice k | nesemnificativ (ANOVA p = 0,67) | S8.3 |
| relaxarea PERmax ca să deschidă fereastra | %s față de ADRopt la 0,01 | S8.4 |
| puterea singură fără FEC (pasul 0) | %s | S8.1, ns-3 |
| putere + gardă fără FEC (pasul 0) | %s | S8.1, ns-3 |
| putere peste η+t fără FEC, dens | %s | S8.1, ns-3 |
| t = 0,49 la durata scenariilor | %s (pragul singur) | S6.3, ns-3 |
| corecțiile la aderare, 1 poartă | %s (η+t), %s (putere+gardă) | S10, ns-3 |
""" % (pp(d_eta_nf[0]), pp(d_eta_nf[1]), pp(sn((PL, "adropt_nbeta_nofec"), (PL, "adropt_nofec"))), pp(sf("adropt_nbeta_nofec", "adropt_nofec")),
       pp(d_set_std[0]), pp(d_set_std[1]), pp(sn((E, "adropt_nbeta_pow"), (E, "adropt_nbeta"))), pp(sf("adropt_nbeta_pow", "adropt_nbeta")),
       pp(sn((RW, "rw_stock_gw1"), (RW, "rw_adrttn_gw1"))), pp(sf("rw_stock_gw1", "rw_adrttn_gw1")),
       pp(sn((HO, "pow_fectrue"), (HP, "nbeta_fectrue"))), pp(sf("pow_fectrue", "nbeta_fectrue")),
       pp(sn((HP, "nbeta_fectrue"), (HO, "adrttn_fectrue"))), pp(sf("nbeta_fectrue", "adrttn_fectrue")),
       fect_n,
       pp(d_eta_nf[1]), pp(d_eta_nf[0]), pp(a_nf[0]), pp(sn((PL, "adropt_nbeta_nofec_pm0.25"), (PL, "adropt_nofec"))),
       pp(d_p0), pp(d_p0g), pp(sn((E, "adropt_nbeta_pow_nofec"), (PL, "adropt_nbeta_nofec"))),
       pp(sn((T49, "adropt_nbfloor_t0.49"), (BZ, "adropt_nbfloor_t0.05"))),
       pp(sn((RW, "rw_nbeta_gw1"), (RW, "rw_stock_gw1"))), pp(sn((RW, "rw_all_gw1"), (RW, "rw_nbeta_gw1")))))

    A("""### 5.5 Invalid sau de refăcut

- **FLoRa, topologia de verificare — rezolvat 2026-09-28**: eroarea reparată, cele 30 de rulări reluate
  (S9). Rulările vechi (`full_rerun_archive_clean/holdout`, `flora_2609/putere_garda` holdout) nu se
  mai folosesc; documentele încă le citează (5.7).
- **FLoRa, pornirea din valorile implicite**: aceeași eroare, efect mic (NbTrans ~1); concluzia
  despre downlink rămâne.
- **Orice cifră de cadre din ns-3 din documente** (3.1): se recalculează din `_nodes.csv`, fără rulări.
- **FLoRa, rezultatele cu codare** (S15): fereastra FEC efectivă era 32, nu 128. Corectată 2026-10-12;
  reluate baleiajele SNR, 4 km, downlink-ul și campania cu 100 de dispozitive (S16), apoi pe 2026-10-18 … 19
  celula densă de 1000 (`n1000_ue`, 24 de rulări), η la 500 (`n500_ue`, 18) și verificarea (`holdout_nou`, 27):
  S17; baleiajele SNR „ref” pe 2026-10-19 (S17). Campaniile inițiale nu se reiau. ns-3 și rezultatele fără codare
  rămân valabile.

### 5.6 Netestat

- în condițiile UE: campania pragului și testul derivării gărzii (pasul de 4 dB) — rămân din campaniile
  inițiale, etichetate așa în documente (puterea, garda, pornirea flotei și energia sunt în S14);
- orice corecție gândită pentru FEC oprit care să nu adauge timp în aer sau comenzi (de ex. marja
  aplicată numai dispozitivelor limitate de acoperire; histerezis pe comenzi);
- în FLoRa: controlul de putere fără FEC în celula densă; pasul de 4 dB; campania pragului;
  PERmax intermediar; baleiajul η fără FEC;
- mai multe porți în celula densă; alte densități decât 500 și 1000; alte intervale decât 300 s;
- date de teren (niciun rezultat nu are un punct de referință experimental).

### 5.7 Erori găsite în documente — corectate în generatoare pe 2026-09-28

Toate rândurile de mai jos sunt corectate în articolul RO/EN, abstractul SIITME, raportul UTCN și
prezentarea RO/EN (cu excepția handoff-ului §8 istoric și a catalogului, care păstrează versiunea
datată). În plus, documentele spun acum explicit condițiile fiecărei comparații ADRopt–standard
(S2: lucrarea compară ADRopt cu FEC față de standardul fără FEC).

| Document | Afirmația | Problema | Corect |
|---|---|---|---|
| articol RO/EN, VI.A + Fig. 8 | „transmite cu 23%% mai multe cadre” | `mac_sent` (3.1) | %s fizic |
| articol RO/EN, VI.A | „fără codare … cadrele cu numai 3,3%%” | `mac_sent` | %s fizic |
| articol, raport, prezentare, handoff | alte cifre de cadre ns-3 | `mac_sent` | de recalculat |
| articol RO/EN, VI.A + legenda Fig. 9 | campania pragului „a rulat 260 000 s” | durata greșită (3.4) | 150.000 s |
| articol, handoff, catalog | „114 rulări” | numărătoare | %d pe disc |
| articol RO/EN, V (verificare) + Fig. 7 | cifrele FLoRa: +4,49 (marja+prag, FEC), +3,81 (set/standard, FEC), +11,51 (set/standard, fără FEC), +4,50 „semne opuse” (marja+prag, fără FEC) | FLoRa fără repetiții (3.2) | reluate: +4,06; +0,12 (nesemnificativ); +5,80; −1,53 (același semn cu ns-3) — din S9 |
| articol, Tabelul I | „Control de putere, verificare, cu codare: −1,95 / +7,74” | idem | −1,95 / +1,63 (tot semne opuse) |
| articol, V | explicația prin backoff-ul din dispozitiv | neverificată | de marcat ca ipoteză |
| handoff §8 / changelog 07-23 | „fixes generalise, objection closed” | plasa fidelă + 3.2 | criteriul (a) pică fără FEC, în ambele |
""" % (pc(d_set_std[0]["tx"]), pc(sn((T49N, "adropt_nbeta_nofec_t0.49"), (T49N, "adropt_nbeta_nofec"))["tx"]), fect_n))

    # ================================================================ 6. ce urmeaza
    A("""## 6. Ce ar trebui făcut, în ordine

1. ~~Reluarea celor 30 de rulări FLoRa de verificare~~ — făcut 2026-09-28 (S9).
2. ~~Corectura cadrelor (3.1), a duratei (3.4) și a numărătorii în generatoare~~ — făcut 2026-09-28
   (articol, abstract, raport, prezentare).
3. ~~Decizia despre direcția fără FEC~~ — luată 2026-09-28, în documente: fără FEC, ADRopt e deja
   peste standard în ambele simulatoare (S2, S8, S9), iar corecțiile nu adaugă nimic atribuibil algoritmului.
   Rămâne deschisă doar ca direcție de cercetare: unde pierde ADRopt fără FEC în celula densă (ns-3:
   %s%% sub sensibilitate, %s%% coliziune, %s%% poarta emitea); orice corecție de până acum repară o cauză
   plătind în alta, iar o corecție care să repare acoperirea fără timp în aer și fără comenzi suplimentare
   nu a fost testată.
4. Rulările FLoRa din lumea reală (`adropt_dense1k_rw_*.ini`, S10) au același ciclu de funcționare (3.2),
   dar **nu trebuie reluate**: dispozitivele nu primesc nicio comandă, deci NbTrans rămâne 1 și eroarea
   de repetiții nu se manifestă.
5. ~~Cadența deciziilor în documente~~ — făcut 2026-10-01: figura 2 cu cadența lucrării, eticheta
   „cadența inițială” la restul, paragraful de verificare (articol RO/EN, abstract, raport, prezentare).
6. ~~Campania finală~~ — făcută 2026-10-01 … 10-03 (S13): propagarea FLoRa în ambele, η reacordat (8),
   ADR standard în baleiajul SNR, ciclul de 1%% în ambele și limita în căutare. Regula de putere comună:
   făcută 2026-10-05 (S14).
7. ~~Documentele cu campania finală~~ — făcut 2026-10-03: articol RO/EN, abstract SIITME, raport UTCN,
   prezentare RO/EN, acest document; ce a rămas din campaniile inițiale e etichetat așa.
8. ~~Controlul de putere, garda, pornirea flotei și frontiera de energie în condițiile UE~~ — făcute
   2026-10-05 (S14), cu energia ns-3 pe fiecare emisie. Deschisă: campania pragului în condițiile UE,
   numai dacă devine afirmație centrală.
9. Fereastra FEC din FLoRa (S15): ~~corecția în cod și verificarea bit cu bit~~ — făcute 2026-10-12,
   împreună cu reluarea baleiajelor SNR, a 4 km, a downlink-ului, cu campania de 100 de dispozitive (S16),
   cu reluarea celor 7 rulări oprite și cu rularea de control (nerepetabilitatea FLoRa, S15).
   ~~Seturile cu codare de 1000 / 500 și verificarea~~ — făcute 2026-10-18 … 19 (S17). Rămân: trecerea corecției
   în `omnet/flora/src`; lista cadrelor FEC primite, salvată de server (nefăcută); apoi documentele, regenerate
   cu `articol_2/date_fec128.py`. Separat: structura cadrelor FEC (S15) se declară în documente.

## 7. Reproducere

```bash
cd ~/dev && python3 scripturi/tools/build_history.py            # acest document
cd ~/dev/ns3/ns-3-dev && python3 lora_analysis/analyze_loss_causes.py --run results/run_dense1k_cauze_20260927_215155
cd ~/dev/articol_2 && python3 date_bilant.py          # cifrele din documente (cadre fizice, Σ sentPackets)
cd ~/dev/articol_2 && python3 date_ue.py              # campania finală (S13): toate cifrele
```
""" % (B.ro(B.m(rn["adropt_nofec"], "gw_under_sens"), 1), B.ro(B.m(rn["adropt_nofec"], "gw_interfered"), 1),
       B.ro(B.m(rn["adropt_nofec"], "gw_lost_tx"), 1)))

    return "\n".join(s) + "\n"


# ================================================================ campania finala (S13)
# Cifrele vin din articol_2/date_ue.py, aceeasi sursa ca figurile si textele articolului, deci
# istoricul nu poate diverge de documente. Verdictele se calculeaza, nu se scriu de mana.
import os as _os  # noqa: E402
import sys as _sys  # noqa: E402

_sys.path.insert(0, "/home/andrei/dev/articol_2")
import date_ue as U  # noqa: E402

_NS = "/home/andrei/dev/rezultate/ns3/"      # caile din tabel se scriu fata de radacinile rezultatelor
_FL = "/home/andrei/dev/rezultate/flora/"


def _db(x):
    if x is None:
        return "—"
    v = ("%.1f" % x).rstrip("0").rstrip(".")
    return v.replace(".", ",").replace("-", "−")


def _rng(v):
    v = [x for x in v if x is not None]
    lo, hi = min(v), max(v)
    return _db(lo) if lo == hi else "%s–%s" % (_db(lo), _db(hi))


def _u(scen, a, b):
    return U.step(scen, "ns3", a, b), U.step(scen, "flora", a, b)


def _d(x):
    return ("%+.2f" % x).replace(".", ",").replace("-", "−")


def _cell(s):
    if s is None:
        return "—"
    return "%s pp (%s σ)" % (_d(s[0]), ("%+.1f" % s[1]).replace(".", ",").replace("-", "−"))


def ue_pair(scen, a, b):
    """'ns-3 / FLoRa (verdict)', pentru text."""
    s3, sf = _u(scen, a, b)
    return "%s / %s, %s" % ("—" if s3 is None else _d(s3[0]), "—" if sf is None else _d(sf[0]), U.verdict(s3, sf))


def _thr(m, c, sim):
    return [U.threshold(m, c, sim, g) for g in U.GWS]


def _good_eta():
    good = []
    for eta in (2, 8, 16, 32):
        ok = True
        for sfx in ("", "_nofec"):
            s3, sf = _u("P1", "adropt_eta%d%s" % (eta, sfx), "adropt" + sfx)
            ok = ok and U.verdict(s3, sf) == "se reproduce" and s3[0] > 0
        if ok:
            good.append("η = %d" % eta)
    return ", ".join(good) or "niciuna"


def pe_scurt_ue(B):
    a_ns, a_fl = _thr("adropt", "ue", "ns3"), _thr("adropt", "ue", "flora")
    t_ns, t_fl = _thr("adrttn", "ue", "ns3"), _thr("adrttn", "ue", "flora")
    return """## 0. Pe scurt

> **2026-10-19:** cifrele FLoRa cu FEC din această secțiune, la 1000 / 500 de ED, pe topologia de verificare și
> la 4 km, sunt cu decodorul vechi (fereastra 32). Valorile corectate și verdictele schimbate sunt în **S17**:
> cu FEC, FLoRa livrează ~99 %% în celula densă, iar efectele corecțiilor noastre sunt în FLoRa de 3–10 ori mai
> mici.

**Campania finală (S13, 2026-10-01 … 10-03), în condițiile UE** — cadența lucrării, aceeași propagare
și ciclul de funcționare de 1%% în ambele simulatoare. Toate variantele ADRopt au limita de 1%% în
căutare: „ADRopt + limită”, apoi „+ marjă” (η = 8) și „+ prag” (t = 0,05). Valori ns-3 / FLoRa, în
puncte procentuale, cu verdictul:

- **Replicarea:** acord de %s dB între simulatoare, %s dB mai conservator decât lucrarea. Cu FEC
  pentru ambii, ADR standard atinge același prag de SNR sau unul mai bun (diferența ADRopt + limită −
  standard: %s dB).
- **Celula densă (1.000 de dispozitive), cu FEC:** ADRopt + limită față de standard %s; + marjă: %s;
  + prag: %s; ADRopt + limită + marjă + prag față de standard %s.
- **Celula densă, fără FEC:** ADRopt + limită față de standard %s; + marjă: %s; + prag: %s.
- **Topologia de verificare:** cu FEC, marja și pragul față de ADRopt + limită %s; fără FEC, + marjă: %s
  (coliziuni, nu ciclul de funcționare); ADRopt + limită față de standard fără FEC %s.
- **Limita de 1%% pe ADRopt** (verificare): cu FEC %s; fără FEC %s.
- **Marja** (500 de dispozitive): pozitivă și semnificativă în ambele simulatoare, cu și fără FEC,
  numai la %s.
- **Puterea** (S14, cu FEC, aceeași regulă în ambele porturi): + putere față de ADRopt + limită %s;
  garda față de putere fără gardă %s; + putere cu gardă după marjă + prag %s.
- **4 km și pornirea flotei** (S14): la 4 km ADRopt + limită e sub standard de la 10 la 100 de
  dispozitive, în ambele; la pornirea flotei FLoRa nu converge, iar în ns-3 ADRopt + limită e peste
  standard.
- **Recomandarea:** cu FEC, ADRopt + limită + marjă + prag (η = 8, t = 0,05), fără control de putere;
  fără FEC, ADRopt + limită.
""" % (_rng([abs(x - y) for x, y in zip(a_ns, a_fl)]),
       _rng([x - U.PAPER[g] for v in (a_ns, a_fl) for g, x in zip(U.GWS, v)]),
       _rng([x - y for x, y in zip(a_ns + a_fl, t_ns + t_fl)]),
       ue_pair("P2", "adropt", "adrttn"), ue_pair("P2", "adropt_eta8", "adropt"),
       ue_pair("P2", "adropt_eta8_t0.05", "adropt_eta8"), ue_pair("P2", "adropt_eta8_t0.05", "adrttn"),
       ue_pair("P2", "adropt_nofec", "adrttn_nofec"), ue_pair("P2", "adropt_eta8_nofec", "adropt_nofec"),
       ue_pair("P2", "adropt_eta8_t0.05_nofec", "adropt_eta8_nofec"),
       ue_pair("HO", "eta8_t0.05_dc_fectrue", "stock_dc_fectrue"),
       ue_pair("HO", "eta8_dc_fecfalse", "stock_dc_fecfalse"),
       ue_pair("HO", "stock_dc_fecfalse", "adrttn_fecfalse"),
       ue_pair("HO", "stock_dc_fectrue", "stock_fectrue"), ue_pair("HO", "stock_dc_fecfalse", "stock_fecfalse"),
       _good_eta(), ue_pair("P2", "adropt_pow", "adropt"), ue_pair("P2", "adropt_powguard_r0.3", "adropt_pow"),
       ue_pair("P2", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05"))


def s13(B):
    out = []
    A = out.append
    row = lambda v: " / ".join(_db(x) for x in v)
    a_ns, a_fl = _thr("adropt", "ue", "ns3"), _thr("adropt", "ue", "flora")
    r_ns, r_fl = _thr("adropt", "ref", "ns3"), _thr("adropt", "ref", "flora")
    t_ns, t_fl = _thr("adrttn", "ue", "ns3"), _thr("adrttn", "ue", "flora")
    A("""### S13. Campania finală: condițiile UE (2026-10-01 … 10-03) — ambele simulatoare

**De ce.** Cerința din 2026-10-03: ciclul de funcționare de 1%, obligatoriu în UE, se aplică în fiecare
scenariu, iar ADRopt nu alege configurații care îl încalcă. ns-3 îl aplică mereu (`LorawanMacHelper::EU`,
sub-banda 868,0–868,6 MHz la 1%); FLoRa original îl aplică numai gateway-ului, iar pe dispozitive
l-am preluat noi din AFLoRa (unde e mereu activ), ca opțiune oprită implicit (`LoRaMac.ned`,
`dutyCycleEnabled = default(false)`), pornită numai de ini-urile topologiei de verificare și ale pornirii
din valorile implicite (verificat pe sursele originale, `~/original/flora` și `~/original/AFLoRa`,
2026-10-12). Celula densă și baleiajele SNR din FLoRa (S2–S12) au rulat deci fără el. Tot acolo propagarea
diferea (3.5).

**Condițiile, identice în ambele simulatoare:** cadența lucrării (S12); propagarea FLoRa (2,08 /
103,139 dB la 100 m); ciclul de 1% pe dispozitive; ADRopt cu limita în căutare, T_a(SF) · N ≤ d · T_p,
cu bugetul d · T_p = 1% × 300 s = 3 s și T_a după Semtech AN1200.13 la 28 B (15 B aplicație + 13 B antet
și MIC). Cu aceste valori limita exclude numai SF12 cu NbTrans 2–3, iar configurația de rezervă devine
cea admisă cu PER prezis minim. Limita e oprită implicit în ambele porturi (`DutyCycleAirtimeBudget` în
ns-3, `adrOptDutyCycleBudget` în FLoRa, implicit 0) și, oprită, reproduce bit cu bit rulările anterioare
(verificat în ambele).

**Pragul de SNR** (primul SNR cu livrare medie ≥ 0,99; cu FEC; 1 / 2 / 4 / 8 porți; dB):

| Metoda | ns-3 | FLoRa |
|---|---|---|""")
    A("| ADRopt, campania finală | %s | %s |" % (row(a_ns), row(a_fl)))
    A("| ADRopt fără limită (FLoRa și fără ciclul dispozitivelor) | %s | %s |" % (row(r_ns), row(r_fl)))
    A("| ADR standard, campania finală | %s | %s |" % (row(t_ns), row(t_fl)))
    A("| ADR standard, FLoRa fără ciclul dispozitivelor | — | %s |" % row(_thr("adrttn", "ref", "flora")))
    A("| lucrarea originală (ADRopt) | %s | |" % row([U.PAPER[g] for g in U.GWS]))
    A("""
Acordul ADRopt între simulatoare: %s dB (fără limită %s dB); față de lucrare, %s dB mai conservator
(fără limită %s dB). Limita costă ADRopt %s dB în ns-3 și %s dB în FLoRa, unde a fost pornit odată cu ea
și ciclul dispozitivelor. Cu FEC pentru ambii, diferența ADRopt − standard este %s dB: standardul atinge
același prag sau unul mai bun.
""" % (_rng([abs(x - y) for x, y in zip(a_ns, a_fl)]), _rng([abs(x - y) for x, y in zip(r_ns, r_fl)]),
       _rng([x - U.PAPER[g] for v in (a_ns, a_fl) for g, x in zip(U.GWS, v)]),
       _rng([x - U.PAPER[g] for v in (r_ns, r_fl) for g, x in zip(U.GWS, v)]),
       _rng([x - y for x, y in zip(a_ns, r_ns)]), _rng([x - y for x, y in zip(a_fl, r_fl)]),
       _rng([x - y for x, y in zip(a_ns + a_fl, t_ns + t_fl)])))

    A("""**P1 — marja η, celula densă, 500 de dispozitive** (ADRopt + limită + marjă față de ADRopt + limită,
3 repetiții):

| Braț | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for fec, sfx in (("cu FEC", ""), ("fără FEC", "_nofec")):
        for eta in (2, 8, 16, 32):
            s3, sf = _u("P1", "adropt_eta%d%s" % (eta, sfx), "adropt" + sfx)
            A("| η = %d, %s | %s | %s | %s |" % (eta, fec, _cell(s3), _cell(sf), U.verdict(s3, sf)))
    A("""
Pozitivă și semnificativă în ambele simulatoare, cu și fără FEC: **%s**. Cu FEC livrarea crește monoton
cu η în ambele (în campaniile inițiale curba era plată în ns-3 și crescătoare în FLoRa, S5); fără FEC
câștigul are un maxim și devine pierdere la η = 32. η = 8 este deci o alegere, nu un optim; e valoarea
folosită în P2 și pe topologia de verificare.
""" % _good_eta())

    A("""**P2 — celula densă, 1.000 de dispozitive** (livrare %, NbTrans mediu, energie J per dispozitiv; ns-3
cu tabelul FLoRa, pe fiecare emisie — rulările de energie din S14):

| Braț | livrare ns-3 | livrare FLoRa | NbTrans ns-3 | NbTrans FLoRa | E ns-3 | E FLoRa |
|---|---|---|---|---|---|---|""")
    NUME = {"adrttn": "ADR standard", "adropt": "ADRopt + limită", "adropt_eta8": "ADRopt + limită + marjă",
            "adropt_eta8_t0.05": "ADRopt + limită + marjă + prag"}
    for sfx in ("", "_nofec"):
        for a in ("adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05"):
            n, f = U.stat("P2", "ns3", a + sfx), U.stat("P2", "flora", a + sfx)
            A("| %s, %s (`%s`) | %s ± %s | %s ± %s | %s | %s | %s | %s |" % (
                NUME[a], "fără FEC" if sfx else "cu FEC", a + sfx, B.ro(n["der"]), B.ro(n["sd"]),
                B.ro(f["der"]), B.ro(f["sd"]), B.ro(n["nb"]), B.ro(f["nb"]), B.ro(n["e"], 3), B.ro(f["e"], 3)))
    A("""
| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for fec, sfx in (("cu FEC", ""), ("fără FEC", "_nofec")):
        for lbl, a, b in (("ADRopt + limită față de standard", "adropt", "adrttn"),
                          ("+ marjă (η = 8)", "adropt_eta8", "adropt"),
                          ("+ prag (t = 0,05)", "adropt_eta8_t0.05", "adropt_eta8"),
                          ("marja și pragul față de ADRopt + limită", "adropt_eta8_t0.05", "adropt"),
                          ("ADRopt + limită + marjă + prag față de standard", "adropt_eta8_t0.05", "adrttn")):
            s3, sf = _u("P2", a + sfx, b + sfx)
            A("| %s, %s | %s | %s | %s |" % (lbl, fec, _cell(s3), _cell(sf), U.verdict(s3, sf)))

    A("""
**Topologia de verificare** (500 de dispozitive, disc de 2 km, parametri înghețați; ciclul de 1% pornit în
ambele încă din campaniile inițiale; P3 fără limită, P5 cu limită):

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    for fec, f in (("cu FEC", "_fectrue"), ("fără FEC", "_fecfalse")):
        for lbl, a, b in (("ADRopt + limită față de standard", "stock_dc", "adrttn"),
                          ("+ marjă (η = 8)", "eta8_dc", "stock_dc"),
                          ("+ prag (t = 0,05)", "eta8_t0.05_dc", "eta8_dc"),
                          ("marja și pragul față de ADRopt + limită", "eta8_t0.05_dc", "stock_dc"),
                          ("ADRopt + limită + marjă + prag față de standard", "eta8_t0.05_dc", "adrttn"),
                          ("limita pe ADRopt", "stock_dc", "stock"),
                          ("limita pe ADRopt + marjă", "eta8_dc", "eta8"),
                          ("limita pe ADRopt + marjă + prag", "eta8_t0.05_dc", "eta8_t0.05")):
            s3, sf = _u("HO", a + f, b + f)
            A("| %s, %s | %s | %s | %s |" % (lbl, fec, _cell(s3), _cell(sf), U.verdict(s3, sf)))

    A("""
**De ce strică marja fără FEC pe verificare** (analiza cauzelor, changelog 2026-10-02/03). η = 8 mută
dispozitivele depărtate pe SF11–12 cu aproape 3 transmisii (în ns-3 67% la SF12, față de 1% fără marjă).
Pierderile sub sensibilitate scad (ns-3 43 → 29%, FLoRa 32 → 24% din cadre), dar coliziunile cresc
(2 → 12%, respectiv 6 → 13%). Cu limita, SF12 dispare (67% → 2% în ns-3) și cadrele pe pachet revin
(1,92 → 2,30), dar coliziunile urcă la 19% / 16% (sub sensibilitate 28% / 23%), deci livrarea nu revine.
Modelul ADRopt e al unei legături izolate și nu vede coliziunile; cu FEC ținta de 0,30 ține
dispozitivele la SF mic, iar efectul nu apare.

**Față de campaniile inițiale:** ADRopt (acum ADRopt + limită) rămâne peste standard fără FEC și sub
el cu FEC, pe ambele topologii; forma curbei η cu FEC se reproduce acum; marja fără FEC în celula densă
rămâne nereprodusă (acum numai ns-3, inițial semne opuse, S8.6); varianta cu marjă și prag față de
standard, cu FEC, rămâne nereprodusă în celula densă (acum ns-3 sub standard, FLoRa peste); marja
fără FEC strică pe verificare în ambele, ca în S9.

**Recomandarea:** cu FEC, ADRopt + limită + marjă + prag (η = 8, t = 0,05); fără FEC, ADRopt + limită.

**Avem:** replicarea și lanțul corecțiilor în condițiile UE, în ambele simulatoare, pe ambele topologii;
η reacordat; ADR standard în baleiajul SNR cu cadența lucrării. Controlul de putere și garda, pornirea
din valorile implicite și frontiera de energie (Fig. 8 din articol) au urmat pe 2026-10-05, în S14.
**Nu avem**, în condițiile UE: campania pragului — rămâne din campaniile inițiale, etichetată așa în
documente.

**Date** (fixate în `articol_2/date_ue.py`; `python3 date_ue.py` tipărește toate cifrele):
""")
    for k, v in U.DIRS.items():
        nsd, fld = v[:2]
        pat = " (%s)" % ", ".join("`%s`" % p for p in v[2]) if len(v) > 2 else ""
        A("- %s: ns-3 %s; FLoRa `%s`%s" % (k, ", ".join("`%s`" % _os.path.relpath(d, _NS) for d in nsd),
                                          _os.path.relpath(fld, _FL), pat))
    for k, nsd in U.ENERGIE.items():
        A("- %s, energia exactă (numai energia): ns-3 %s" % (
            k, ", ".join("`%s`" % _os.path.relpath(d, _NS) for d in nsd)))
    A("- 4 km: ns-3 `%s`; FLoRa `%s`" % (_os.path.relpath(U.NED4KM[0], _NS), _os.path.relpath(U.NED4KM[1], _FL)))
    for (m, c), (nsd, fld) in U.SNR.items():
        A("- SNR %s, %s: ns-3 `%s`; FLoRa `%s`" % (m, "campania finală" if c == "ue" else (
            "fără limită (FLoRa și fără ciclul dispozitivelor)" if m == "adropt" else "FLoRa fără ciclul dispozitivelor"),
                                                 _os.path.relpath(nsd, _NS), _os.path.relpath(fld, _FL)))
    A("""
**Unelte:** `scripturi/tools/ruleaza_ue.sh` (FLoRa + ns-3), `scripturi/tools/ruleaza_p5.sh`; ns-3 `run_dense1k_redus.sh MOD=ue`,
`run_snr_prag.sh UE=1 METODA=adropt|adrttn`, `run_holdout_nou.sh SET=p3|dc`; FLoRa `gen_redus_inis.py --mod ue`,
`ruleaza_redus.sh MOD=ue SET=eta_complet PARTE=fec|nofec REIA=1`, `gen_snr_prag_ini.py --ue`, `ruleaza_redus_snr_prag.sh UE=1`,
`gen_holdout_nou_inis.py --set p3|dc`, `ruleaza_redus_holdout.sh SET=p3|dc`. Comparațiile:
`simulations/redus/comparatie_ue_*.md`, `comparatie_p2.md`, `comparatie_p3.md`, `comparatie_p5.md`,
`comparatie_snr_prag_adrttn.md`; `python3 -m lora_analysis pasi`, `python3 -m lora_analysis prag`.
""")
    return "\n".join(out)
