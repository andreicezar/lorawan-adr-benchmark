# ADRopt — istoric complet și inventar: ce avem și ce nu avem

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

## 0. Pe scurt

> **2026-10-19:** cifrele FLoRa cu FEC din această secțiune, la 1000 / 500 de ED, pe topologia de verificare și
> la 4 km, sunt cu decodorul vechi (fereastra 32). Valorile corectate și verdictele schimbate sunt în **S17**:
> cu FEC, FLoRa livrează ~99 % în celula densă, iar efectele corecțiilor noastre sunt în FLoRa de 3–10 ori mai
> mici.

**Campania finală (S13, 2026-10-01 … 10-03), în condițiile UE** — cadența lucrării, aceeași propagare
și ciclul de funcționare de 1% în ambele simulatoare. Toate variantele ADRopt au limita de 1% în
căutare: „ADRopt + limită”, apoi „+ marjă” (η = 8) și „+ prag” (t = 0,05). Valori ns-3 / FLoRa, în
puncte procentuale, cu verdictul:

- **Replicarea:** acord de 1–1,5 dB între simulatoare, 1–4 dB mai conservator decât lucrarea. Cu FEC
  pentru ambii, ADR standard atinge același prag de SNR sau unul mai bun (diferența ADRopt + limită −
  standard: 0–1 dB).
- **Celula densă (1.000 de dispozitive), cu FEC:** ADRopt + limită față de standard −4,07 / −4,38, se reproduce; + marjă: +1,91 / +1,15, se reproduce;
  + prag: +1,70 / +5,35, se reproduce; ADRopt + limită + marjă + prag față de standard −0,46 / +2,11, semne opuse.
- **Celula densă, fără FEC:** ADRopt + limită față de standard +8,71 / +7,27, se reproduce; + marjă: +3,02 / +0,23, numai în ns-3; + prag: −0,06 / +0,04, nesemnificativ în ambele.
- **Topologia de verificare:** cu FEC, marja și pragul față de ADRopt + limită +9,44 / +3,94, se reproduce; fără FEC, + marjă: −3,66 / −4,31, se reproduce
  (coliziuni, nu ciclul de funcționare); ADRopt + limită față de standard fără FEC +9,12 / +6,98, se reproduce.
- **Limita de 1% pe ADRopt** (verificare): cu FEC +0,00 / +0,09, nesemnificativ în ambele; fără FEC −0,15 / −0,03, nesemnificativ în ambele.
- **Marja** (500 de dispozitive): pozitivă și semnificativă în ambele simulatoare, cu și fără FEC,
  numai la η = 8.
- **Puterea** (S14, cu FEC, aceeași regulă în ambele porturi): + putere față de ADRopt + limită −0,75 / −0,96, se reproduce;
  garda față de putere fără gardă +3,21 / +2,27, se reproduce; + putere cu gardă după marjă + prag −2,12 / −1,25, se reproduce.
- **4 km și pornirea flotei** (S14): la 4 km ADRopt + limită e sub standard de la 10 la 100 de
  dispozitive, în ambele; la pornirea flotei FLoRa nu converge, iar în ns-3 ADRopt + limită e peste
  standard.
- **Recomandarea:** cu FEC, ADRopt + limită + marjă + prag (η = 8, t = 0,05), fără control de putere;
  fără FEC, ADRopt + limită.

**Campaniile inițiale (S2–S12)** — cadența inițială; în FLoRa, celula densă și baleiajul SNR fără
ciclul de funcționare:

**Fără codare (FEC), nicio corecție a noastră nu aduce un câștig atribuibil algoritmului.**
Ce avem fără codare, reprodus în ambele simulatoare, este ADRopt însuși: față de ADR standard,
în celula densă, +7,51 pp (+33,0 σ) în ns-3 și +8,77 pp (+254,1 σ) în FLoRa. Peste el:

- marja η = 2: +2,27 pp (+8,2 σ) în ns-3, **−1,88 pp (−19,9 σ)** în FLoRa — semne opuse, deci ține de simulator. Mecanismul este
  acum identificat (secțiunea S8.6): marja scade pierderile sub sensibilitate în ambele, dar
  prelungește timpul în aer, iar în FLoRa (captură ~1 dB) asta triplează coliziunile;
- pragul t = 0,05: +0,14 pp (+0,6 σ) / −0,13 pp (−0,3 σ) — inert, pentru că la ținta 0,01 fereastra în care ar putea acționa
  este goală (demonstrat și direct, S8.4);
- controlul de putere fără marjă și fără prag („pasul 0”, rulat pe 2026-09-27, numai ns-3): −9,52 pp (−33,0 σ), cu gardă
  −5,61 pp (−20,6 σ) — negativ, clar.

**Cu codare, corecțiile aduc un câștig reprodus**, în celula densă: ADRopt + marjă + prag + putere cu gardă față de ADRopt
+1,47 pp (+22,9 σ) în ns-3 și +4,62 pp (+31,7 σ) în FLoRa. Față de ADR standard însă ordinea nu se reproduce (+0,19 pp (+4,0 σ) / −0,49 pp (−4,7 σ)): ADRopt
simplu este sub standard cu codare, iar corecțiile doar recuperează diferența.

**Trei probleme de măsurare, descoperite pe 2026-09-27, schimbă o parte din ce credeam că avem:**

1. `mac_sent` din ns-3 nu numără repetițiile 3…NbTrans — toate cifrele de cadre din ns-3 din
   documente sunt subestimate, diferit pe brațe (3.1). Exemplu: „+22,7% cadre față de standard”
   este de fapt +7,4% fizic.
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

## 1. Cum am ajuns aici — cronologia afirmației „ADRopt fără FEC, mai bun”

| Data | Ce am afirmat | Pe ce se baza | Ce a schimbat-o | Starea acum |
|---|---|---|---|---|
| 2026-07-18/19 | „ADRopt cu corecții bate standardul cu 7–10 pp fără FEC” | brațul η=2+t=0,05 față de ADR standard, în ambele simulatoare | lipsea brațul ADRopt fără FEC, deci tot câștigul era pus pe seama corecțiilor | cifra rămâne adevărată (+9,92 pp (+51,1 σ) / +6,77 pp (+17,8 σ)), dar e aproape toată a lui ADRopt (+7,51 pp (+33,0 σ) / +8,77 pp (+254,1 σ)) |
| 2026-07-23 | „Corecțiile generalizează” — criteriile pre-înregistrate trec în ambele simulatoare pe topologia de verificare | 24 de rulări/simulator | 09-25: plasa de siguranță fidelă (ns-3); 09-27: FLoRa nu transmitea repetițiile pe acea topologie | criteriul (a) pică fără FEC (ns-3 −6,89 pp (−11,5 σ); FLoRa reluat, același semn, S9) |
| 2026-08-27 | „+7,51 pp e ADRopt, +2,35 pp e marja, pragul 0” | baleiaj fără FEC, doar ns-3 | 09-26: FLoRa dă marjei −1,88 pp (−19,9 σ) | marja fără FEC nu se reproduce |
| 2026-09-24 | în sesiune: „corecțiile aduc +2,35 pp (dens) și +3,70 pp (verificare) fără FEC; contribuția solidă e η” | doar ns-3, plasa veche | 09-25 și 09-26 | infirmat în ambele puncte |
| 2026-09-25 | plasa fidelă (putere constantă, ca în lucrarea originală) | ns-3 | — | pe verificare fără FEC, marja+pragul trec de la +3,38 la −6,89 pp (−11,5 σ) |
| 2026-09-26 | campania FLoRa de verificare (36 de rulări) | dens, ambele | — | marja fără FEC: semne opuse; η cu FEC: formă diferită |
| 2026-09-27 | cauza pierderilor, pasul 0, cele trei probleme de măsurare | acest document | — | fără FEC nu avem o corecție care să aducă un plus |
| 2026-09-28 | FLoRa: repetițiile NbTrans reparate, topologia de verificare reluată (30 de rulări) | ambele | — | fără FEC, marja + pragul sub ADRopt în ambele (−6,89 pp (−11,5 σ) / −1,53 pp (−2,7 σ)); ADRopt peste standard în ambele |
| 2026-10-03 | campania finală în condițiile UE (S13): ciclul de 1% în ambele, ADRopt cu limita de 1% | ambele | — | ADRopt + limită fără FEC peste standard (dens +8,71 / +7,27, se reproduce; verificare +9,12 / +6,98, se reproduce); marja (η = 8) fără FEC: dens +3,02 / +0,23, numai în ns-3, verificare −3,66 / −4,31, se reproduce |
| 2026-10-05 | puterea, 4 km și pornirea flotei în condițiile finale (S14), cu regula de putere a lucrării în ambele porturi | ambele | — | fără FEC, concluzia de mai sus nu se schimbă |

## 2. Sursele de date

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
același binar). 57 brațe × 3 repetiții.

Unde același braț există în mai multe campanii ns-3, rezultatele sunt identice bit cu bit
(verificat: BAZA_0718 ≡ ENERGIE_0924 pe 5 brațe comune; HO_0723 ≡ HO_0924 pe 8 brațe), deci
tabelele folosesc campania care are și energia, respectiv plasa fidelă.

**Campania finală (S13):** folderele sunt fixate în `articol_2/date_ue.py` — ns-3 în `results_redus/`,
FLoRa în `simulations/redus/` (`n500_ue`, `n1000_ue`, `holdout_nou`, `snr_prag_ue`, `snr_prag_adrttn_ue`);
lista completă în S13.

## 3. Probleme de măsurare și diferențe de model — ce afectează ce

### 3.1 `mac_sent` din ns-3 subnumără transmisiile (găsit 2026-09-27)

`LoraPacketTracker` reține pachetele după pointer. Repetițiile 2…NbTrans retrimit aceeași copie
(`m_retxParams.packet`), deci `mac_sent` numără cel mult două transmisii per pachet; la fel
`mac_received` și `plr`. Numărul corect este Σ `sentPackets` din `_nodes.csv` — verificat egal,
exact, cu suma celor cinci contoare noi de la poartă în toate cele 15 rulări din CAUZE_0927.
Livrarea și energia **nu** sunt afectate (energia se integrează pe fiecare transmisie).

| Braț | `mac_sent` | transmisii fizice | ne-numărate |
|---|---|---|---|
| ADR standard, dens, FEC | 279.991 | 321.358 | 12,9% |
| ADRopt, dens, FEC | 222.406 | 222.536 | 0,1% |
| ADRopt + marjă + prag + putere cu gardă, dens, FEC | 343.551 | 344.985 | 0,4% |
| ADR standard, dens, fără FEC | 277.918 | 317.379 | 12,4% |
| ADRopt, dens, fără FEC | 347.919 | 378.045 | 8,0% |
| ADRopt + η=2, dens, fără FEC | 359.919 | 445.459 | 19,2% |
| ADRopt, verificare, fără FEC | 167.280 | 210.129 | 20,4% |
| ADR standard, verificare, FEC | 145.497 | 173.771 | 16,3% |

**Impact:** orice cifră de cadre din ns-3 din articol, raport, prezentare și handoff (luată din
`mac_sent`) este greșită, iar eroarea diferă între brațe, deci și comparațiile relative sunt
distorsionate. Cele mai vizibile: „varianta corectată transmite cu 23% mai multe cadre decât
standardul” → **+7,4%**; „fără codare, t 0,05 → 0,49 mută cadrele cu 3,3%” → **−2,0%**. FLoRa numără
fizic, deci comparațiile de cadre ns-3 ↔ FLoRa din documente erau inconsistente. Corectura nu
cere rulări: `_nodes.csv` există în toate campaniile.

### 3.2 FLoRa: repetițiile NbTrans nu se transmit când ciclul de funcționare e activ (găsit 2026-09-27)

În `omnet/flora/src/LoRa/LoRaMac.cc` (cod adăugat de noi pentru ADRopt), repetiția NbTrans se
programează la 10–50 ms după închiderea ferestrei RX2 (`nbTransRetx`). Dacă în acel moment
dispozitivul este încă în pauza ciclului de funcționare (`dcTimeOff`), repetiția este abandonată
și nu mai este reprogramată — handler-ul `endDCTimeOff` repornește doar pachetele din coadă. La 1%
pauza este de 99 de ori durata cadrului (≥ 5,5 s la SF7), întotdeauna mai lungă decât ferestrele
de recepție (~2 s), deci **nicio repetiție nu pleacă**.

Ciclul de funcționare al dispozitivelor este activ numai în `adropt_holdout_*.ini` (topologia de
verificare) și `adropt_dense1k_rw_*.ini` (pornirea din valorile implicite). Dovada, FLoRa,
topologia de verificare, ADRopt fără FEC: NbTrans mediu final **2,88**, dar **100.004** cadre pentru
100.000 de pachete. În celula densă (ciclul oprit) repetițiile se fac: ADRopt fără FEC, NbTrans
2,73, 471.631 cadre pentru 200.000 de pachete. ns-3 transmite repetițiile și cu ciclul activ (le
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
repetițiile — ADRopt fără FEC, NbTrans 2,74, **206.706** cadre pentru 100.000 de pachete (înainte 100.004).
Garda rămâne inertă bit cu bit cu FEC. S9 folosește numai rulările reluate; cele vechi apar doar
în S9.3, pentru comparație. `python3 -m lora_analysis repetitii <folder>` verifică orice folder.

### 3.3 Plasa de siguranță ridica puterea la maxim (ns-3, găsit 2026-09-25)

Când nicio configurație nu atinge ținta, implementarea noastră trecea pe SF12, NbTrans maxim **și
putere maximă**; lucrarea originală definește acea configurație la putere constantă. Cu
controlul de putere oprit, ADRopt nu mai cobora puterea (clichet). În ns-3 se adaugă backoff-ul
LoRaWAN din dispozitiv, care urcă întâi puterea (D8). Opțiunea `FallbackKeepTxPower` (implicit
oprită, rezultate vechi reproductibile) repară asta; tabelele de mai jos folosesc plasa fidelă
pentru brațele fără putere.

| Comparație (ns-3) | Δ livrare pp (σ) | Δ cadre | Δ energie |
|---|---|---|---|
| dens, ADRopt, fără FEC: fidelă − veche | identic | +0,0% | +0,0% |
| dens, + η=2, fără FEC | +0,06 (+0,2 σ) | +0,0% | +10,1% |
| dens, + η=2 + t, fără FEC | +0,01 (+0,1 σ) | +0,1% | +8,5% |
| verificare, ADRopt, fără FEC | −0,04 (−0,1 σ) | −0,1% | +0,4% |
| verificare, + η=2 + t, fără FEC | −10,32 (−21,2 σ) | −16,2% | +84,9% |
| verificare, + η=2 + t, cu FEC | −1,16 (−2,1 σ) | +0,7% | +17,0% |

În celula densă plasa nu contează (livrare identică în limita zgomotului); pe topologia de
verificare fără FEC, câștigul marjei + pragului venea în întregime din clichet. Clichetul este
numai ns-3: plasa FLoRa păstrează puterea când controlul de putere e oprit, cum e în toate brațele
FLoRa fără putere (`adrOptEnablePowerControl = false`), și o urcă la 14 dBm numai cu el pornit,
implicitul NED; puterea medie finală a brațelor ADRopt FLoRa este 2,00 dBm. FLoRa are și el backoff
în dispozitiv, dar acesta urcă SF-ul, nu puterea: ADRACKReq după 64 de uplink-uri fără downlink,
SF + 1 după încă 32 (D8). Corectat 2026-11-18 (`AUDIT_MODIFICARI.md` 1.4); aici scria că FLoRa nu
are backoff în dispozitiv.

### 3.4 Campania pragului: 150.000 s și 123 de rulări, nu 260.000 s și 114

Toate rezumatele din `run_fec_t_sweep_*` au `simTime = 150000` (41 brațe × 3 = 123 rulări; în plus o
probă de 3 rulări cu 200 de dispozitive la 301.000 s). Handoff §9c o descrie corect (linia
„simTime=150000”), dar articolul (VI.A și legenda Fig. 9), handoff E2/§9e și cifra „114 rulări”
o confundă cu campania de 260.000 s din 14.09 (LUNG260k_0914, 12 rulări, 4 brațe), care este cea
cu livrarea brută 78,3% / 83,5%. Corectat în generatoarele articolului pe 2026-09-28 și în handoff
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

## 4. Scenariile, unul câte unul

### S1. Pre-validarea fizică (BASE / COLLISION / CAPTURE) — ambele simulatoare

**Întrebarea:** au cele două simulatoare același nivel fizic? **Configurație:** deterministă
(fără umbrire, fără estompare, o repetiție, semințe fixe). **Rulări:** ns-3
`run_base_20260720_225349`, `run_2ed_collision_20260720_225606`, `run_capture_full_20260720_225615`;
FLoRa `json_20260720_225704_omnetpp-scenario-{base,collision,capture}_*`; grila extinsă 2026-08-18
(ns-3 `run_2ed_collision_ext_20260818_222641`, FLoRa `json_20260818_223655_…collision-ext_1985`).

| Scenariu | Rânduri comparate | Rânduri cu \|Δ livrare\| > 0,05 | Mediana Δ |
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

### S4. Celula densă, cu FEC — ambele simulatoare

**Întrebarea:** ce face fiecare corecție, izolat și cumulat, în regimul lucrării originale (FEC
inter-pachet, PERmax = 0,3)? **Configurație:** 1000 de dispozitive, 1 poartă, 3 repetiții.
**Campanii:** ns-3 ENERGIE_0924 (brațele cu energie) și BAZA_0718 (pragul singur, puterea, garda);
FLoRa arhiva din august + `flora_2609/putere_garda` (`nbeta_pow`).


| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 99,535 ± 0,07 | 321.358 | 1,67 | 2,54 | 88,444 ± 0,11 | 247.154 | 1,17 | 17,39 |
| ADRopt | 98,256 ± 0,10 | 222.536 | 1,06 | 1,59 | 83,330 ± 0,21 | 234.355 | 1,25 | 16,95 |
| ADRopt + η=2 | 99,433 ± 0,06 | 235.580 | 1,15 | 1,78 | 85,612 ± 0,07 | 267.659 | 1,51 | 20,21 |
| ADRopt + t=0,05 | 99,367 ± 0,12 | 342.069 | 1,67 | — | 87,581 ± 0,15 | 321.833 | 1,71 | 23,13 |
| ADRopt + t=0,10 | 99,372 ± 0,04 | 323.572 | 1,59 | — | 86,691 ± 0,20 | 309.758 | 1,66 | 22,17 |
| ADRopt + t=0,20 | 99,271 ± 0,16 | 281.123 | 1,39 | — | 85,122 ± 0,22 | 282.911 | 1,56 | 20,13 |
| ADRopt + η=2 + t=0,05 | 99,626 ± 0,06 | 345.291 | 1,69 | 2,50 | 88,513 ± 0,10 | 331.962 | 1,80 | 24,44 |
| … + putere (r=1) | 99,726 ± 0,05 | 344.985 | 1,72 | 2,50 | 87,954 ± 0,14 | 318.787 | 1,72 | 22,81 |
| … + putere + gardă r=0,3 | 99,726 ± 0,05 | 344.985 | 1,72 | 2,50 | 87,954 ± 0,14 | 318.787 | 1,72 | 22,81 |
| ADRopt + putere (η=0, r=1) | 96,871 ± 0,29 | 216.440 | 1,00 | — | 81,831 ± 0,13 | 200.614 | 1,00 | 14,17 |
| ADRopt + putere + gardă r=0,3 | 98,799 ± 0,12 | 216.373 | 1,00 | — | 85,217 ± 0,11 | 200.456 | 1,00 | 14,37 |
| ADRopt + putere + gardă r=0,5 | 98,771 ± 0,16 | 216.322 | 1,00 | — | 83,916 ± 0,08 | 200.822 | 1,00 | 14,33 |
| ADRopt + putere + gardă r=0,7 | 98,612 ± 0,25 | 216.387 | 1,00 | — | 83,432 ± 0,08 | 200.777 | 1,01 | 14,32 |
| ADRopt + η=2 + putere | 98,196 ± 0,22 | 219.022 | 1,03 | — | 83,153 ± 0,07 | 208.805 | 1,12 | 15,04 |

*Energia ns-3 lipsește la brațele din BAZA_0718, rulate înainte de 2026-09-24.*

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | −1,28 (−18,2 σ) | −30,8% | −37,5% | −5,11 (−37,2 σ) | −5,2% | −2,5% | **se reproduce** |
| + marja η=2 | +1,18 (+17,2 σ) | +5,9% | +12,6% | +2,28 (+18,0 σ) | +14,2% | +19,2% | **se reproduce** |
| + pragul t=0,05 | +0,19 (+3,9 σ) | +46,6% | +39,9% | +2,90 (+41,6 σ) | +24,0% | +20,9% | **se reproduce** |
| + controlul de putere | +0,10 (+2,3 σ) | −0,1% | +0,0% | −0,56 (−5,6 σ) | −4,0% | −6,6% | semnificativ doar în FLoRa |
| + garda r=0,3 | identic | +0,0% | +0,0% | identic | +0,0% | +0,0% | identic bit cu bit în ambele |
| ADRopt + marjă + prag + putere cu gardă față de ADRopt | +1,47 (+22,9 σ) | +55,0% | +57,5% | +4,62 (+31,7 σ) | +36,0% | +34,6% | **se reproduce** |
| ADRopt + marjă + prag + putere cu gardă față de ADR standard | +0,19 (+4,0 σ) | +7,4% | −1,5% | −0,49 (−4,7 σ) | +29,0% | +31,2% | **semne opuse** |
| pragul singur t=0,05 (η=0) | +1,11 (+12,2 σ) | +53,7% | — | +4,25 (+28,7 σ) | +37,3% | +36,5% | **se reproduce** |
| pragul singur t=0,10 | +1,12 (+17,6 σ) | +45,4% | — | +3,36 (+20,2 σ) | +32,2% | +30,8% | **se reproduce** |
| pragul singur t=0,20 | +1,01 (+9,1 σ) | +26,3% | — | +1,79 (+10,3 σ) | +20,7% | +18,7% | **se reproduce** |
| puterea singură (η=0) | −1,38 (−7,9 σ) | −2,7% | — | −1,50 (−10,6 σ) | −14,4% | −16,4% | **se reproduce** |
| garda r=0,3 peste putere | +1,93 (+10,8 σ) | −0,0% | — | +3,39 (+35,8 σ) | −0,1% | +1,4% | **se reproduce** |
| garda r=0,5 peste putere | +1,90 (+10,1 σ) | −0,1% | — | +2,08 (+23,8 σ) | +0,1% | +1,2% | **se reproduce** |
| garda r=0,7 peste putere | +1,74 (+8,0 σ) | −0,0% | — | +1,60 (+18,6 σ) | +0,1% | +1,0% | **se reproduce** |
| r=0,3 față de r=0,5 | +0,03 (+0,2 σ) | +0,0% | — | +1,30 (+16,7 σ) | −0,2% | +0,3% | semnificativ doar în FLoRa |
| r=0,5 față de r=0,7 | +0,16 (+0,9 σ) | −0,0% | — | +0,48 (+7,2 σ) | +0,0% | +0,1% | semnificativ doar în FLoRa |
| puterea cu η=2 | −1,24 (−9,2 σ) | −7,0% | — | −2,46 (−43,2 σ) | −22,0% | −25,6% | **se reproduce** |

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
  de livrarea comenzilor (S11). Energia față de standard: ns-3 −1,5% la +7,4% cadre fizice; FLoRa +31,2%
  la +29,0% cadre. Cadrele nu măsoară energia (3.1 schimbă doar mărimea
  acestei observații, nu direcția ei).

**Avem (algoritm):** marja, pragul și combinația lor cresc livrarea cu FEC; puterea fără gardă
strică, garda repară; garda inertă sub prag. **Depinde de simulator:** poziția față de ADR
standard; efectul pasului de putere peste η+t.

### S5. Marja η cu FEC: baleiaj 0,5…16 — ambele simulatoare

**Întrebarea:** există un η optim? Derivarea (D4) prezicea o limită de stabilitate de câteva ori
mai mare cu FEC decât fără. **Campanii:** ns-3 ETAFEC_0915 + ENERGIE_0924; FLoRa arhiva +
`flora_2609/eta_codare`.


| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| η = 0 | 98,256 ± 0,10 | 222.536 | 1,06 | 1,59 | 83,330 ± 0,21 | 234.355 | 1,25 | 16,95 |
| η = 0,5 | 99,251 ± 0,04 | 225.995 | 1,10 | — | 84,081 ± 0,21 | 244.320 | 1,33 | 17,72 |
| η = 1 | 99,426 ± 0,08 | 231.043 | 1,14 | — | 84,752 ± 0,12 | 253.403 | 1,38 | 18,53 |
| η = 2 | 99,433 ± 0,06 | 235.580 | 1,15 | 1,78 | 85,612 ± 0,07 | 267.659 | 1,51 | 20,21 |
| η = 4 | 99,343 ± 0,13 | 240.688 | 1,19 | — | 87,071 ± 0,15 | 291.038 | 1,70 | 24,00 |
| η = 8 | 99,239 ± 0,07 | 243.606 | 1,18 | — | 88,484 ± 0,04 | 325.146 | 1,95 | 31,59 |
| η = 16 | 99,261 ± 0,13 | 246.269 | 1,22 | — | 88,830 ± 0,10 | 345.894 | 2,08 | 37,09 |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| η = 0,5 față de η = 0 | +1,00 (+15,8 σ) | +1,6% | — | +0,75 (+4,4 σ) | +4,3% | +4,5% | **se reproduce** |
| η = 1 față de η = 0 | +1,17 (+16,0 σ) | +3,8% | — | +1,42 (+10,2 σ) | +8,1% | +9,3% | **se reproduce** |
| η = 2 față de η = 0 | +1,18 (+17,2 σ) | +5,9% | +12,6% | +2,28 (+18,0 σ) | +14,2% | +19,2% | **se reproduce** |
| η = 4 față de η = 0 | +1,09 (+11,4 σ) | +8,2% | — | +3,74 (+25,0 σ) | +24,2% | +41,6% | **se reproduce** |
| η = 8 față de η = 0 | +0,98 (+14,1 σ) | +9,5% | — | +5,15 (+41,8 σ) | +38,7% | +86,3% | **se reproduce** |
| η = 16 față de η = 0 | +1,00 (+10,5 σ) | +10,7% | — | +5,50 (+41,2 σ) | +47,6% | +118,8% | **se reproduce** |

**Analiză.** Orice η > 0 crește livrarea în ambele (se reproduce). Forma diferă: în ns-3 platou
de la η = 1 (câștig ~1 pp, oricât de mare e η), în FLoRa creștere monotonă până la η = 16, cu
energie aproape dublă. Nicio inversare în niciunul (predicția D4 nu se observă în livrare).
**Avem:** η > 0 ajută cu FEC (algoritm). **Nu avem:** un η optim — η = 2 este o alegere, iar
forma curbei ține de simulator.

### S6. Pragul t cu FEC: optimul, durata, transferul — numai ns-3 (în afară de S4)

**Întrebarea:** ce valoare pentru t? Rata măsurată e cuantizată, p̂ = k/(R+k), deci t selectează
un întreg k; pragul acționează numai în fereastra [k_t, k_P) (k_P = 9 la R = 20 cu PERmax 0,3).

**S6.1 Campania pragului** (FECT_*, 150.000 s, FEC, η = 0; R = 20 și R = 40; numai ns-3):

| Braț | R | k | livrare % | cadre fizice | NbTrans |
|---|---|---|---|---|---|
| R20_k1 | 20 | 1 | 99,729 ± 0,08 | 856.780 | 1,728 |
| R20_k2 | 20 | 2 | 99,651 ± 0,18 | 805.298 | 1,637 |
| R20_k3 | 20 | 3 | 99,599 ± 0,01 | 763.506 | 1,558 |
| R20_k4 | 20 | 4 | 99,606 ± 0,11 | 729.937 | 1,489 |
| R20_k5 | 20 | 5 | 99,577 ± 0,13 | 696.723 | 1,441 |
| R20_k6 | 20 | 6 | 99,557 ± 0,02 | 671.796 | 1,401 |
| R20_k7 | 20 | 7 | 99,547 ± 0,18 | 651.082 | 1,357 |
| R20_k8 | 20 | 8 | 99,570 ± 0,17 | 630.066 | 1,319 |
| R20_k9_atkP | 20 | 9 | 99,639 ± 0,11 | 613.211 | 1,290 |
| R20_k10 | 20 | 10 | 99,693 ± 0,06 | 600.513 | 1,278 |
| R20_k12 | 20 | 12 | 99,709 ± 0,10 | 571.290 | 1,200 |
| R20_k15 | 20 | 15 | 99,654 ± 0,08 | 547.749 | 1,136 |
| R20_k20 | 20 | 20 | 99,525 ± 0,13 | 527.064 | 1,089 |
| R20_k25 | 20 | 25 | 99,211 ± 0,07 | 521.857 | 1,069 |
| R20_k30 | 20 | 30 | 99,138 ± 0,06 | 520.287 | 1,064 |
| R20_k40 | 20 | 40 | 99,100 ± 0,17 | 522.409 | 1,065 |
| R20_k60 | 20 | 60 | 98,997 ± 0,02 | 523.357 | 1,074 |
| R20_base | 20 | fără prag | 98,997 ± 0,02 | 523.357 | 1,074 |
| R40_k1 | 40 | 1 | 99,514 ± 0,14 | 876.544 | 1,835 |
| R40_k2 | 40 | 2 | 99,522 ± 0,09 | 842.104 | 1,743 |
| R40_k3 | 40 | 3 | 99,425 ± 0,10 | 814.597 | 1,698 |
| R40_k4 | 40 | 4 | 99,555 ± 0,03 | 790.906 | 1,645 |
| R40_k5 | 40 | 5 | 99,580 ± 0,08 | 763.898 | 1,584 |
| R40_k6 | 40 | 6 | 99,463 ± 0,19 | 744.086 | 1,557 |
| R40_k7 | 40 | 7 | 99,492 ± 0,03 | 720.077 | 1,504 |
| R40_k8 | 40 | 8 | 99,489 ± 0,12 | 704.640 | 1,461 |
| R40_t0.18_k9 | 40 | 9 | 99,499 ± 0,06 | 688.580 | 1,449 |
| R40_t0.21_k11 | 40 | 11 | 99,338 ± 0,05 | 658.165 | 1,368 |
| R40_t0.24_k13 | 40 | 13 | 99,358 ± 0,09 | 635.083 | 1,354 |
| R40_t0.27_k15 | 40 | 15 | 99,361 ± 0,16 | 610.995 | 1,305 |
| R40_k16 | 40 | 16 | 99,472 ± 0,10 | 603.711 | 1,284 |
| R40_k17 | 40 | 17 | 99,395 ± 0,10 | 596.247 | 1,269 |
| R40_k18_outside | 40 | 18 | 99,431 ± 0,03 | 588.368 | 1,254 |
| R40_k20 | 40 | 20 | 99,464 ± 0,12 | 571.840 | 1,216 |
| R40_k24 | 40 | 24 | 99,435 ± 0,27 | 549.530 | 1,157 |
| R40_k30 | 40 | 30 | 99,456 ± 0,20 | 528.802 | 1,089 |
| R40_k32 | 40 | 32 | 99,488 ± 0,14 | 524.491 | 1,082 |
| R40_k35 | 40 | 35 | 99,384 ± 0,07 | 520.507 | 1,069 |
| R40_k37 | 40 | 37 | 99,279 ± 0,15 | 518.228 | 1,064 |
| R40_k40 | 40 | 40 | 99,109 ± 0,08 | 513.950 | 1,048 |
| R40_base | 40 | fără prag | 98,736 ± 0,10 | 510.101 | 1,037 |

Livrarea este statistic constantă pe tot intervalul admisibil (ANOVA din handoff §9c: R = 20
F = 0,67, p ≈ 0,70; R = 40 F = 1,54, p ≈ 0,17), iar cadrele scad monoton cu k. La R = 20, k = 20
(t ≈ 0,49) față de k = 2 (t = 0,05): −0,13 pp (−1,0 σ), cadre −34,6%. Platoul se rupe la p̂ ≈ 0,47…0,50 la ambele
ferestre. *Cifrele de cadre de aici nu sunt afectate de 3.1 (cu FEC, NbTrans ≤ 2 aproape
peste tot).*

**S6.2 Durata de 260.000 s** (LUNG260k_0914, seria de livrare pe intervale):

| Braț | livrare % | cadre | NbTrans |
|---|---|---|---|
| t = 0,05 | 99,708 ± 0,02 | 1.392.183 | 1,61 |
| t = 0,49 | 99,646 ± 0,08 | 931.500 | 1,12 |
| η=2 + t = 0,05 | 99,933 ± 0,01 | 1.435.430 | 1,69 |
| η=2 + t = 0,49 | 99,883 ± 0,01 | 998.060 | 1,21 |

**S6.3 Transferul t = 0,49 la durata scenariilor (65.000 s)** și variantele lui:

| Comparație (ns-3) | Δ livrare pp (σ) | Δ cadre | Δ energie |
|---|---|---|---|
| pragul singur: t 0,49 față de 0,05 (65.000 s) | −0,65 (−6,2 σ) | −34,6% | — |
| η=2 + t: 0,49 față de 0,05 (65.000 s) | −0,20 (−2,9 σ) | −31,6% | — |
| ADRopt + marjă + prag + putere cu gardă: 0,49 față de 0,05 (65.000 s) | −0,29 (−7,9 σ) | −36,6% | — |
| pragul singur, 260.000 s | −0,06 (−1,2 σ) | −33,1% | — |
| η=2 + t, 260.000 s | −0,05 (−5,0 σ) | −30,5% | — |
| η=2 + t, FĂRĂ FEC, 65.000 s | −0,14 (−0,6 σ) | −2,0% | — |
| fereastra FEC 32: t 0,49 față de 0,05 | −0,64 (−5,7 σ) | −34,6% | — |

**Analiză.** p̂ ≈ 0,5 nu se transferă la 65.000 s: livrarea scade semnificativ (pragul singur,
ADRopt + marjă + prag + putere cu gardă), iar ADRopt + marjă + prag nu mai egalează standardul. La 260.000 s diferența se
estompează, dar nu dispare. Fără FEC, t nu schimbă nimic (fereastra goală, S8.4). Fereastra FEC
de 32 nu salvează t = 0,49. **Avem (ns-3):** mecanismul ferestrei, curba de compromis la 150.000 s.
**Nu avem:** o valoare recomandată pentru t care să se transfere; nimic din S6.1–S6.3 în FLoRa.

### S7. Controlul de putere și garda r (cu FEC)

**S7.1 Pasul de putere (derivarea D3: r = 10^(−ΔTP/10), 0,631 la 2 dB, 0,398 la 4 dB)** — ns-3
BAZA_0718 (2 dB) și ETAFEC_0915 (4 dB):

| Braț | livrare % | cadre | NbTrans | comenzi/ED |
|---|---|---|---|---|
| 2 dB, r = 0,3 | 98,799 ± 0,12 | 216.373 | 1,00 | 0,78 |
| 2 dB, r = 0,5 | 98,771 ± 0,16 | 216.322 | 1,00 | 1,02 |
| 2 dB, r = 0,7 | 98,612 ± 0,25 | 216.387 | 1,00 | 1,11 |
| 2 dB, r = 1 (fără gardă) | 96,871 ± 0,29 | 216.440 | 1,00 | 2,40 |
| 4 dB, r = 0,3 | 98,969 ± 0,20 | 216.360 | 1,00 | 0,71 |
| 4 dB, r = 0,4 | 98,921 ± 0,11 | 216.364 | 1,00 | 0,81 |
| 4 dB, r = 0,5 | 98,779 ± 0,16 | 216.357 | 1,00 | 0,90 |
| 4 dB, r = 0,7 | 98,707 ± 0,12 | 216.374 | 1,00 | 1,05 |

În ns-3 cea mai mare scădere e între 0,5 și 0,7 la 2 dB și între 0,4 și 0,5 la 4 dB — deplasare în
direcția prezisă, nerezolvată statistic (1,24 σ și 1,41 σ). În FLoRa (numai 2 dB, S4) livrarea
scade semnificativ la fiecare pas, începând deja între 0,3 și 0,5 (r = 0,3 față de 0,5: +1,30 pp (+16,7 σ)):
marginea e sub 0,631. Cadrele
sunt practic identice la toate r, deci efectul gărzii se vede numai în energie (FLoRa: r = 0,3
costă +1,4% energie față de r = 1).

**S7.2 Inerția gărzii (t < r·PERmax ⇒ garda nu poate schimba nicio decizie).** Prezisă înainte de
rulare:

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| dens, FEC: ADRopt + marjă + prag + putere cu gardă față de η+t+putere | identic | +0,0% | +0,0% | identic | +0,0% | +0,0% | identic bit cu bit în ambele |
| verificare, FEC: idem | identic | +0,0% | +0,0% | identic | +0,0% | +0,0% | identic bit cu bit în ambele |
| verificare, fără FEC (garda activă) | +0,03 (+0,1 σ) | −0,2% | +1,6% | +0,19 (+0,6 σ) | −0,1% | −1,1% | nesemnificativ în ambele |
| dens, fără FEC (garda activă) | +0,31 (+1,3 σ) | +0,3% | −1,7% | — | — | — | doar ns-3 |

**Avem:** inerția, bit cu bit în ambele (proprietate a algoritmului — identitatea rămâne validă și
pe topologia de verificare, pentru că nu depinde de NbTrans). Fără FEC garda e activă, dar efectul
ei e zgomot. **Nu avem:** poziția marginii D3 confirmată (ns-3 nerezolvat, FLoRa sub valoare).

### S8. Celula densă, fără FEC — configurația din rețelele reale

**Întrebarea:** ce aduce fiecare corecție când singurul mecanism de recuperare este retransmisia
(PERmax = 0,01)? **Campanii:** ns-3 PLASA_0925 (brațele fără putere, plasa fidelă), ENERGIE_0924
(brațele cu putere), CAUZE_0927 (pasul 0); FLoRa arhiva (`dense1k_nofec`) + `flora_2609/fara_codare`.

**S8.1 Brațe și lanț**

| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 79,678 ± 0,19 | 317.379 | 1,62 | 2,36 | 81,795 ± 0,05 | 235.698 | 1,15 | 16,18 |
| ADRopt | 87,192 ± 0,34 | 378.045 | 1,91 | 2,41 | 90,565 ± 0,04 | 471.631 | 2,73 | 39,44 |
| ADRopt + η=2 | 89,457 ± 0,33 | 445.459 | 2,48 | 7,03 | 88,688 ± 0,16 | 506.898 | 2,92 | 62,13 |
| ADRopt + η=2 + t=0,05 | 89,600 ± 0,28 | 454.637 | 2,50 | 6,71 | 88,561 ± 0,66 | 508.185 | 2,93 | 62,40 |
| … + putere | 87,198 ± 0,31 | 384.067 | 2,00 | 4,50 | nerulat | — | — | — |
| … + putere + gardă r=0,3 | 87,511 ± 0,30 | 385.365 | 1,98 | 4,43 | nerulat | — | — | — |
| ADRopt + putere (η=0) — pasul 0 | 77,675 ± 0,36 | 237.244 | 1,10 | 3,11 | nerulat | — | — | — |
| ADRopt + putere + gardă (η=0) — pasul 0 | 81,585 ± 0,32 | 236.985 | 1,10 | 2,73 | nerulat | — | — | — |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | +7,51 (+33,0 σ) | +19,1% | +2,2% | +8,77 (+254,1 σ) | +100,1% | +143,7% | **se reproduce** |
| + marja η=2 | +2,27 (+8,2 σ) | +17,8% | +191,3% | −1,88 (−19,9 σ) | +7,5% | +57,5% | **semne opuse** |
| + pragul t=0,05 | +0,14 (+0,6 σ) | +2,1% | −4,6% | −0,13 (−0,3 σ) | +0,3% | +0,4% | nesemnificativ în ambele |
| marja + prag față de ADRopt | +2,41 (+9,5 σ) | +20,3% | +177,9% | −2,00 (−5,3 σ) | +7,8% | +58,2% | **semne opuse** |
| marja + prag față de ADR standard | +9,92 (+51,1 σ) | +43,2% | +184,0% | +6,77 (+17,8 σ) | +115,6% | +285,6% | **se reproduce** |
| + putere (peste η+t) | −2,40 (−10,1 σ) | −15,5% | −32,9% | — | — | — | doar ns-3 |
| + gardă (peste η+t+putere) | +0,31 (+1,3 σ) | +0,3% | −1,7% | — | — | — | doar ns-3 |
| ADRopt + marjă + prag + putere cu gardă față de ADRopt | +0,32 (+1,2 σ) | +1,9% | +83,4% | — | — | — | doar ns-3 |
| pasul 0: puterea singură (η=0) | −9,52 (−33,0 σ) | −37,2% | +29,0% | — | — | — | doar ns-3 |
| pasul 0: putere + gardă față de ADRopt | −5,61 (−20,6 σ) | −37,3% | +13,2% | — | — | — | doar ns-3 |

*Brațul FLoRa „η=2 + t” este cel din arhivă (07-18); plasa FLoRa nu ridică puterea (3.3), deci e
comparabil.*

**S8.2 Marja η fără FEC, baleiaj** (NOFECSW_0827, numai ns-3, plasa veche — irelevantă în celula
densă, 3.3):

| Braț | livrare % | cadre | NbTrans | SF |
|---|---|---|---|---|
| ADRopt (η=0) | 87,192 ± 0,34 | 378.045 | 1,91 | 7,02 |
| η = 0,5 | 89,264 ± 0,12 | 428.924 | 2,34 | 7,61 |
| η = 1 | 89,543 ± 0,15 | 440.791 | 2,42 | 7,86 |
| η = 2 | 89,396 ± 0,30 | 445.436 | 2,46 | 8,08 |
| η = 4 | 89,162 ± 0,16 | 446.860 | 2,50 | 8,24 |
| η = 8 | 88,806 ± 0,26 | 446.441 | 2,54 | 8,40 |
| η = 16 | 88,564 ± 0,48 | 450.377 | 2,56 | 8,40 |

| Comparație (ns-3) | Δ livrare pp (σ) | Δ cadre | Δ energie |
|---|---|---|---|
| η = 0,5 față de η = 0 | +2,07 (+9,8 σ) | +13,5% | — |
| η = 1 față de η = 0 | +2,35 (+10,9 σ) | +16,6% | — |
| η = 2 față de η = 0 | +2,20 (+8,3 σ) | +17,8% | — |
| η = 4 față de η = 0 | +1,97 (+9,0 σ) | +18,2% | — |
| η = 8 față de η = 0 | +1,61 (+6,5 σ) | +18,1% | — |
| η = 16 față de η = 0 | +1,37 (+4,0 σ) | +19,1% | — |

În ns-3 orice η ∈ [0,5; 16] ajută (platou η ≈ 1–2); în FLoRa η = 2 strică (S8.1). Baleiajul nu a
rulat în FLoRa (oglinda din august s-a oprit la 3 din 45 de rulări).

**S8.3 Pragul t fără FEC, baleiaj k = 1…6** (NOFECSW_0827, numai ns-3):

| Comparație (ns-3) | Δ livrare pp (σ) | Δ cadre | Δ energie |
|---|---|---|---|
| k = 1 față de ADRopt | +0,24 (+0,8 σ) | +8,2% | — |
| k = 2 față de ADRopt | −0,20 (−0,7 σ) | +5,1% | — |
| k = 3 față de ADRopt | −0,17 (−0,5 σ) | +3,5% | — |
| k = 4 față de ADRopt | −0,11 (−0,5 σ) | +2,3% | — |
| k = 5 față de ADRopt | +0,05 (+0,2 σ) | +1,6% | — |
| k = 6 față de ADRopt | +0,01 (+0,0 σ) | +0,9% | — |

Niciun k nu schimbă livrarea (ANOVA F = 0,64, p = 0,67); cadrele cresc. Motivul: la PERmax = 0,01,
k_P = 1, deci ținta se strânge la prima pierdere, înaintea pragului.

**S8.4 PERmax: fereastra pragului, verificată direct.** Diferența η2+t − η2 la fiecare țintă
(PLASA_0925; FLoRa numai 0,01 și 0,25):

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| prag la PERmax 0,01 | +0,14 (+0,6 σ) | +2,1% | −4,6% | −0,13 (−0,3 σ) | +0,3% | +0,4% | nesemnificativ în ambele |
| prag la PERmax 0,03 | +0,20 (+1,1 σ) | +2,5% | −2,5% | — | — | — | doar ns-3 |
| prag la PERmax 0,05 | +0,35 (+1,5 σ) | +3,5% | −0,2% | — | — | — | doar ns-3 |
| prag la PERmax 0,10 | +1,36 (+5,2 σ) | +8,3% | +4,8% | — | — | — | doar ns-3 |
| prag la PERmax 0,25 | +5,05 (+23,5 σ) | +37,7% | +29,2% | +3,16 (+20,5 σ) | +13,4% | +10,9% | **se reproduce** |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| η2+t la PERmax 0,01 față de ADRopt la 0,01 | +2,41 (+9,5 σ) | +20,3% | +177,9% | −2,00 (−5,3 σ) | +7,8% | +58,2% | **semne opuse** |
| η2+t la PERmax 0,03 față de ADRopt la 0,01 | +1,16 (+5,3 σ) | +15,5% | +102,0% | — | — | — | doar ns-3 |
| η2+t la PERmax 0,05 față de ADRopt la 0,01 | −0,40 (−1,5 σ) | +10,1% | +65,0% | — | — | — | doar ns-3 |
| η2+t la PERmax 0,10 față de ADRopt la 0,01 | −2,64 (−8,9 σ) | +1,2% | +29,2% | — | — | — | doar ns-3 |
| η2+t la PERmax 0,25 față de ADRopt la 0,01 | −4,12 (−17,5 σ) | −7,8% | +0,9% | −6,29 (−129,7 σ) | −27,1% | −35,1% | **se reproduce** |

**Analiză.** Efectul pragului crește monoton cu lățimea ferestrei, iar la 0,25 se reproduce
puternic — mecanismul ferestrei este al algoritmului. Dar relaxarea țintei ca să deschizi
fereastra costă mai multă livrare decât aduce pragul: la orice PERmax > 0,01, η2+t livrează sub
ADRopt la 0,01 (în ambele la 0,25). Ca soluție fără FEC, calea aceasta nu merge.

**S8.5 Plasa de siguranță:** irelevantă în celula densă (3.3).

**S8.6 Cauza pierderilor, % din transmisiile fizice** (ns-3 CAUZE_0927 — contoare la poartă,
mereu active de la 2026-09-27; FLoRa din contoarele porții, aceleași rulări ca S8.1):

| Braț | ns-3 recepționat | ns-3 coliziune | ns-3 sub sensibilitate | ns-3 poarta emitea | ns-3 comenzi/ED | FLoRa recepționat | FLoRa coliziune | FLoRa sub sensibilitate | FLoRa comenzi/ED |
|---|---|---|---|---|---|---|---|---|---|
| ADR standard | 67,7% | 7,9% | 15,7% | 8,7% | 10,36 | 77,6% | 0,1% | 22,1% | 6,80 |
| ADRopt | 70,7% | 7,9% | 17,5% | 3,9% | 4,69 | 70,6% | 9,2% | 15,6% | 3,49 |
| ADRopt + η=2 | 71,8% | 6,1% | 10,3% | 11,7% | 7,77 | 64,8% | 22,4% | 6,9% | 2,71 |
| ADRopt + putere | 76,1% | 5,7% | 8,2% | 10,1% | 13,34 | nerulat | — | — | — |
| ADRopt + putere + gardă | 79,9% | 6,4% | 6,1% | 7,6% | 9,37 | nerulat | — | — | — |

*„Niciun demodulator liber” este 0,0% în toate brațele ns-3. În FLoRa, restul până la 100% sunt
cadre începute dar pierdute altfel (poarta emitea etc.) — contorul FLoRa nu le separă.*

**Analiză.**
- *Marja repară acoperirea în ambele*: pierderile sub sensibilitate scad (ns-3 17,5% → 10,3%, FLoRa
  15,6% → 6,9%) — se reproduce.
- *Plătește în alt loc, diferit pe simulator*: în FLoRa urcă SF-ul (8,54 → 10,15), timpul în aer
  crește și coliziunile se triplează (9,2% → 22,4%); în ns-3 coliziunile nu cresc (captura de 6 dB),
  dar cresc pierderile cât poarta emite downlink (3,9% → 11,7%). **Acesta este mecanismul semnelor
  opuse ale marjei fără FEC** (ipoteza capturii, confirmată prin contoare).
- *Pasul 0*: cu putere, ADRopt trece dispozitivele pe SF7 și renunță la repetiții (NbTrans 1,91 → 1,10),
  pe baza modelului. Pierderea per transmisie scade (29,3% → 23,9%), dar fără repetiții livrarea per
  pachet scade (−9,52 pp (−33,0 σ)).

**Avem (algoritm):** ADRopt bate standardul fără FEC; pragul inert la ținta 0,01 (și de ce);
mecanismul ferestrei; marja reduce pierderile de acoperire. **Depinde de simulator:** efectul net
al marjei. **Negativ (ns-3):** puterea singură, puterea peste η+t, relaxarea PERmax. **Nu avem:**
nicio corecție care să aducă un plus reprodus fără FEC.

### S9. Topologia de verificare (parametri înghețați) — ambele simulatoare (FLoRa reluat 2026-09-28)

**Întrebarea:** se generalizează corecțiile pe o topologie pe care nu au fost reglate? 500 de
dispozitive, disc de 2 km (legături de ~2 ori mai lungi), sămânță independentă; criterii
pre-înregistrate pe 2026-07-22: (a) η+t ≥ ADRopt în ambele regimuri; (b) fără FEC, η+t > ADR
standard. **Campanii:** ns-3 HO_0924 (standard, putere, set complet) și HOPLASA_0925 (ADRopt,
η+t — plasa fidelă); FLoRa `flora_2809/verificare/` — reluat cu repetițiile NbTrans reparate (3.2).
Plasa de siguranță a FLoRa nu ridică puterea (3.3), deci brațele FLoRa sunt comparabile cu cele
ns-3 cu plasa fidelă.


**S9.1 Cu FEC**

| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 74,307 ± 0,28 | 173.771 | 2,17 | 4,31 | 66,764 ± 0,39 | 135.530 | 1,39 | 19,79 |
| ADRopt | 67,529 ± 0,94 | 154.042 | 1,83 | 2,85 | 61,191 ± 0,85 | 165.166 | 2,17 | 29,35 |
| ADRopt + η=2 + t | 79,629 ± 0,29 | 175.653 | 2,09 | 4,92 | 65,248 ± 0,38 | 175.757 | 2,27 | 39,08 |
| … + putere | 77,679 ± 0,86 | 170.359 | 1,94 | 4,75 | 66,882 ± 0,08 | 162.189 | 2,07 | 36,26 |
| … + putere + gardă | 77,679 ± 0,86 | 170.359 | 1,94 | 4,75 | 66,882 ± 0,08 | 162.189 | 2,07 | 36,26 |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | −6,78 (−11,9 σ) | −11,4% | −34,0% | −5,57 (−10,3 σ) | +21,9% | +48,3% | **se reproduce** |
| + marja + pragul | +12,10 (+21,2 σ) | +14,0% | +73,0% | +4,06 (+7,5 σ) | +6,4% | +33,2% | **se reproduce** |
| + controlul de putere | −1,95 (−3,7 σ) | −3,0% | −3,6% | +1,63 (+7,3 σ) | −7,7% | −7,2% | **semne opuse** |
| + garda | identic | +0,0% | +0,0% | identic | +0,0% | +0,0% | identic bit cu bit în ambele |
| ADRopt + marjă + prag + putere cu gardă față de ADRopt | +10,15 (+13,8 σ) | +10,6% | +66,8% | +5,69 (+11,5 σ) | −1,8% | +23,6% | **se reproduce** |
| ADRopt + marjă + prag + putere cu gardă față de ADR standard | +3,37 (+6,5 σ) | −2,0% | +10,2% | +0,12 (+0,5 σ) | +19,7% | +83,2% | semnificativ doar în ns-3 |
| marja + pragul față de ADR standard | +5,32 (+22,8 σ) | +1,1% | +14,3% | −1,52 (−4,8 σ) | +29,7% | +97,5% | **semne opuse** |

**S9.2 Fără FEC**

| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 56,492 ± 0,05 | 173.834 | 2,15 | 4,07 | 63,841 ± 0,41 | 134.709 | 1,35 | 19,13 |
| ADRopt | 65,635 ± 0,66 | 210.129 | 2,60 | 6,16 | 68,472 ± 0,61 | 206.706 | 2,74 | 43,60 |
| ADRopt + η=2 + t | 58,741 ± 0,80 | 175.261 | 2,81 | 20,30 | 66,947 ± 0,79 | 197.654 | 2,60 | 52,21 |
| … + putere | 69,352 ± 0,40 | 204.440 | 2,70 | 9,87 | 69,458 ± 0,35 | 193.661 | 2,69 | 53,16 |
| … + putere + gardă | 69,381 ± 0,59 | 204.099 | 2,69 | 10,02 | 69,644 ± 0,38 | 193.422 | 2,66 | 52,58 |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | +9,14 (+23,8 σ) | +20,9% | +51,4% | +4,63 (+10,9 σ) | +53,4% | +127,9% | **se reproduce** |
| + marja + pragul | −6,89 (−11,5 σ) | −16,6% | +229,8% | −1,53 (−2,7 σ) | −4,4% | +19,8% | semnificativ doar în ns-3 |
| + controlul de putere | +10,61 (+20,5 σ) | +16,6% | −51,4% | +2,51 (+5,0 σ) | −2,0% | +1,8% | **se reproduce** |
| + garda | +0,03 (+0,1 σ) | −0,2% | +1,6% | +0,19 (+0,6 σ) | −0,1% | −1,1% | nesemnificativ în ambele |
| ADRopt + marjă + prag + putere cu gardă față de ADRopt | +3,75 (+7,3 σ) | −2,9% | +62,8% | +1,17 (+2,8 σ) | −6,4% | +20,6% | semnificativ doar în ns-3 |
| ADRopt + marjă + prag + putere cu gardă față de ADR standard | +12,89 (+37,9 σ) | +17,4% | +146,4% | +5,80 (+17,9 σ) | +43,6% | +174,9% | **se reproduce** |
| marja + pragul față de ADR standard | +2,25 (+4,8 σ) | +0,8% | +399,3% | +3,11 (+6,1 σ) | +46,7% | +172,9% | **se reproduce** |

**S9.3 FLoRa înainte și după reparația repetițiilor** (livrare %, aceleași semințe și configurații):

| Braț | FEC | FLoRa fără repetiții (vechi) | FLoRa cu repetiții (reluat) | Δ | ns-3 |
|---|---|---|---|---|---|
| adrttn | cu | 60,62% | 66,76% | +6,15 | 74,31% |
| adrttn | fără | 57,33% | 63,84% | +6,51 | 56,49% |
| stock | cu | 52,19% | 61,19% | +9,00 | 67,53% |
| stock | fără | 56,84% | 68,47% | +11,63 | 65,64% |
| nbeta | cu | 56,68% | 65,25% | +8,57 | 79,63% |
| nbeta | fără | 61,34% | 66,95% | +5,61 | 58,74% |
| pow | cu | 64,43% | 66,88% | +2,46 | 77,68% |
| pow | fără | 68,63% | 69,46% | +0,83 | 69,35% |
| all | cu | 64,43% | 66,88% | +2,46 | 77,68% |
| all | fără | 68,84% | 69,64% | +0,80 | 69,38% |

**Analiză (ambele simulatoare valide).**
- Criteriul (a): cu FEC ✔ în ambele (+12,10 pp (+21,2 σ) / +4,06 pp (+7,5 σ)); **fără FEC ✘ în ambele** — marja + pragul scad livrarea
  (−6,89 pp (−11,5 σ) / −1,53 pp (−2,7 σ); în FLoRa sub pragul de 3 σ, dar în aceeași direcție). Criteriul (b) ✔ în ambele (+2,25 pp (+4,8 σ) / +3,11 pp (+6,1 σ)).
  Concluzia din 07-23 se reduce la: corecțiile generalizează cu FEC, nu și fără.
- **ADRopt bate standardul fără FEC și pe această topologie**, în ambele — rezultatul din celula densă
  se generalizează. Cu FEC, ADRopt e sub standard în ambele (ca în celula densă).
- Fără FEC, pasul de putere ajută în ambele, iar ADRopt + marjă + prag + putere cu gardă bate standardul în ambele; față de
  ADRopt însă, ADRopt + marjă + prag + putere cu gardă e peste în ambele dar semnificativ numai în ns-3 (+3,75 pp (+7,3 σ) / +1,17 pp (+2,8 σ)), la +62,8% / +20,6%
  energie. În celula densă același set dă +0,32 pp (+1,2 σ) față de ADRopt (ns-3). Nu e un plus atribuibil.
- Cu FEC rămân diferențe între simulatoare: pasul de putere are semne opuse (−1,95 pp (−3,7 σ) / +1,63 pp (+7,3 σ)), iar poziția
  față de standard diferă (marja + prag: +5,32 pp (+22,8 σ) / −1,52 pp (−4,8 σ); ADRopt + marjă + prag + putere cu gardă: +3,37 pp (+6,5 σ) / +0,12 pp (+0,5 σ)). Explicația pentru putere
  (backoff-ul din dispozitiv, numai ns-3) rămâne neverificată.

**Avem (algoritm):** ADRopt peste standard fără FEC și sub el cu FEC; marja + pragul și ADRopt + marjă + prag + putere cu gardă
ridică ADRopt cu FEC; puterea ajută fără FEC pe această topologie; garda inertă cu FEC. **Nu avem:**
un plus al corecțiilor fără FEC; efectul net al puterii cu FEC.

### S10. Pornirea din valorile implicite (SF12 / 14 dBm), fără FEC, 1/2/4 porți

**Întrebarea:** cât de repede coboară flota din configurația de aderare? **Campanii:** ns-3
RW_0720; FLoRa arhiva `dense1k_rw`. Puterea pornește de la maxim, deci plasa de siguranță (3.3) nu
contează; în FLoRa ciclul de funcționare e activ (3.2), dar NbTrans rămâne ~1 oricum.


**1 poartă**

| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 49,734 ± 0,61 | 279.416 | 1,55 | — | 22,358 ± 0,06 | 200.281 | 1,01 | 133,45 |
| ADRopt | 56,434 ± 0,27 | 221.619 | 1,07 | — | 21,514 ± 0,21 | 200.129 | 1,01 | 136,95 |
| ADRopt + marjă + prag | 54,915 ± 0,76 | 289.008 | 1,77 | — | 21,270 ± 0,16 | 200.551 | 1,03 | 130,09 |
| ADRopt + marjă + prag + putere cu gardă | 52,806 ± 0,41 | 283.875 | 1,71 | — | 21,158 ± 0,29 | 200.374 | 1,02 | 133,17 |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | +6,70 (+17,5 σ) | −20,7% | — | −0,84 (−6,8 σ) | −0,1% | +2,6% | **semne opuse** |
| + marja + pragul | −1,52 (−3,3 σ) | +30,4% | — | −0,24 (−1,6 σ) | +0,2% | −5,0% | semnificativ doar în ns-3 |
| + putere + gardă | −2,11 (−4,2 σ) | −1,8% | — | −0,11 (−0,6 σ) | −0,1% | +2,4% | semnificativ doar în ns-3 |

**2 porți**

| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 55,497 ± 0,43 | 340.440 | 2,00 | — | 37,518 ± 0,13 | 200.006 | 1,00 | 143,08 |
| ADRopt | 70,778 ± 0,55 | 283.423 | 1,49 | — | 35,516 ± 0,16 | 200.228 | 1,01 | 139,62 |
| ADRopt + marjă + prag | 70,596 ± 0,39 | 403.145 | 2,64 | — | 37,053 ± 0,10 | 200.053 | 1,01 | 142,21 |
| ADRopt + marjă + prag + putere cu gardă | 70,938 ± 0,54 | 403.715 | 2,65 | — | 37,007 ± 0,12 | 200.053 | 1,01 | 141,67 |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | +15,28 (+37,9 σ) | −16,7% | — | −2,00 (−16,6 σ) | +0,1% | −2,4% | **semne opuse** |
| + marja + pragul | −0,18 (−0,5 σ) | +42,2% | — | +1,54 (+13,9 σ) | −0,1% | +1,9% | semnificativ doar în FLoRa |
| + putere + gardă | +0,34 (+0,9 σ) | +0,1% | — | −0,05 (−0,5 σ) | +0,0% | −0,4% | nesemnificativ în ambele |

**4 porți**

| Braț | ns-3 livrare % | ns-3 cadre | ns-3 NbTrans | ns-3 E J/ED | FLoRa livrare % | FLoRa cadre | FLoRa NbTrans | FLoRa E J/ED |
|---|---|---|---|---|---|---|---|---|
| ADR standard | 68,796 ± 0,22 | 352.493 | 2,11 | — | 59,060 ± 0,12 | 200.010 | 1,00 | 142,52 |
| ADRopt | 87,088 ± 0,31 | 216.180 | 1,00 | — | 55,270 ± 0,06 | 200.321 | 1,01 | 136,60 |
| ADRopt + marjă + prag | 87,399 ± 0,18 | 389.017 | 2,02 | — | 57,232 ± 0,11 | 200.023 | 1,01 | 142,12 |
| ADRopt + marjă + prag + putere cu gardă | 86,614 ± 0,28 | 392.056 | 2,30 | — | 57,117 ± 0,03 | 200.022 | 1,01 | 142,27 |

| Pas | ns-3 Δ livrare pp | ns-3 Δ cadre | ns-3 Δ energie | FLoRa Δ livrare pp | FLoRa Δ cadre | FLoRa Δ energie | Verdict |
|---|---|---|---|---|---|---|---|
| ADRopt față de ADR standard | +18,29 (+83,5 σ) | −38,7% | — | −3,79 (−49,0 σ) | +0,2% | −4,2% | **semne opuse** |
| + marja + pragul | +0,31 (+1,5 σ) | +80,0% | — | +1,96 (+27,8 σ) | −0,1% | +4,0% | semnificativ doar în FLoRa |
| + putere + gardă | −0,78 (−4,1 σ) | +0,8% | — | −0,11 (−1,8 σ) | −0,0% | +0,1% | semnificativ doar în ns-3 |

**Analiză.** În FLoRa dispozitivele nu primesc practic nicio comandă (0,01 comenzi/dispozitiv la 1
poartă) și rămân pe SF12: algoritmii nu ajung să acționeze, diferențele dintre brațe sunt mici și
nu țin de ADR. În ns-3 ADRopt coboară dintr-o singură comandă și bate standardul cu 7–18 pp;
corecțiile nu adaugă nimic (sau scad la 1 poartă). **Avem:** limita de fezabilitate impusă de
downlink (semne opuse = modelul de downlink); avantajul de coborâre al ADRopt, numai ns-3.
**Nu avem:** vreun efect al corecțiilor la aderare.

### S11. Saturarea downlink-ului în FLoRa (2026-06-29, reprodus în `~/dev/scripturi/downlink_starvation/`)

FLoRa trimite comanda ADR pe canalul și SF-ul uplink-ului (RX1), iar poarta are ciclu de
funcționare; ns-3 folosește RX2 dedicat. La nED = 200 cu SF de start ≥ 11, dispozitivele FLoRa
rămân blocate pe SF12 (livrare ~0,75), iar ns-3 rămâne la ~1,0 la orice SF. Diferență de model,
nu eroare (ns-3 e mai aproape de standard). **Avem:** mecanismul care explică de ce, la densitate
mare, FLoRa nu poate arăta câștigul oricărui algoritm ADR care depinde de comenzi.

### S12. Cadența deciziilor și celula redusă (2026-09-28 … 10-01) — ambele simulatoare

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

### S13. Campania finală: condițiile UE (2026-10-01 … 10-03) — ambele simulatoare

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
|---|---|---|
| ADRopt, campania finală | −19 / −21 / −22,5 / −24 | −17,5 / −20 / −21 / −22,5 |
| ADRopt fără limită (FLoRa și fără ciclul dispozitivelor) | −19,5 / −22 / −23 / −24 | −19,5 / −21 / −23 / −23,5 |
| ADR standard, campania finală | −19,5 / −22 / −23,5 / −24,5 | −17,5 / −20,5 / −21 / −23 |
| ADR standard, FLoRa fără ciclul dispozitivelor | — | −17,5 / −19,5 / −22 / −23,5 |
| lucrarea originală (ADRopt) | −21,5 / −22,5 / −24 / −25 | |

Acordul ADRopt între simulatoare: 1–1,5 dB (fără limită 0–1 dB); față de lucrare, 1–4 dB mai conservator
(fără limită 0,5–2 dB). Limita costă ADRopt 0–1 dB în ns-3 și 1–2 dB în FLoRa, unde a fost pornit odată cu ea
și ciclul dispozitivelor. Cu FEC pentru ambii, diferența ADRopt − standard este 0–1 dB: standardul atinge
același prag sau unul mai bun.

**P1 — marja η, celula densă, 500 de dispozitive** (ADRopt + limită + marjă față de ADRopt + limită,
3 repetiții):

| Braț | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| η = 2, cu FEC | +0,39 pp (+1,7 σ) | +0,21 pp (+3,5 σ) | numai în FLoRa |
| η = 8, cu FEC | +0,97 pp (+5,6 σ) | +1,17 pp (+14,5 σ) | se reproduce |
| η = 16, cu FEC | +1,30 pp (+7,6 σ) | +1,79 pp (+14,4 σ) | se reproduce |
| η = 32, cu FEC | +1,62 pp (+10,8 σ) | +3,30 pp (+30,1 σ) | se reproduce |
| η = 2, fără FEC | +1,83 pp (+13,3 σ) | +0,87 pp (+4,6 σ) | se reproduce |
| η = 8, fără FEC | +4,14 pp (+30,7 σ) | +0,91 pp (+3,6 σ) | se reproduce |
| η = 16, fără FEC | +0,54 pp (+1,6 σ) | −0,58 pp (−1,3 σ) | nesemnificativ în ambele |
| η = 32, fără FEC | −6,18 pp (−16,6 σ) | −5,21 pp (−20,8 σ) | se reproduce |

Pozitivă și semnificativă în ambele simulatoare, cu și fără FEC: **η = 8**. Cu FEC livrarea crește monoton
cu η în ambele (în campaniile inițiale curba era plată în ns-3 și crescătoare în FLoRa, S5); fără FEC
câștigul are un maxim și devine pierdere la η = 32. η = 8 este deci o alegere, nu un optim; e valoarea
folosită în P2 și pe topologia de verificare.

**P2 — celula densă, 1.000 de dispozitive** (livrare %, NbTrans mediu, energie J per dispozitiv; ns-3
cu tabelul FLoRa, pe fiecare emisie — rulările de energie din S14):

| Braț | livrare ns-3 | livrare FLoRa | NbTrans ns-3 | NbTrans FLoRa | E ns-3 | E FLoRa |
|---|---|---|---|---|---|---|
| ADR standard, cu FEC (`adrttn`) | 98,58 ± 0,11 | 86,51 ± 0,06 | 2,07 | 1,58 | 2,876 | 19,582 |
| ADRopt + limită, cu FEC (`adropt`) | 94,51 ± 0,28 | 82,13 ± 0,11 | 1,22 | 1,19 | 1,877 | 16,217 |
| ADRopt + limită + marjă, cu FEC (`adropt_eta8`) | 96,42 ± 0,19 | 83,28 ± 0,02 | 1,36 | 1,28 | 2,137 | 17,297 |
| ADRopt + limită + marjă + prag, cu FEC (`adropt_eta8_t0.05`) | 98,12 ± 0,09 | 88,63 ± 0,10 | 1,84 | 1,68 | 2,607 | 22,586 |
| ADR standard, fără FEC (`adrttn_nofec`) | 72,29 ± 0,21 | 80,41 ± 0,01 | 2,04 | 1,49 | 2,692 | 18,446 |
| ADRopt + limită, fără FEC (`adropt_nofec`) | 81,00 ± 0,39 | 87,69 ± 0,25 | 2,53 | 2,47 | 3,544 | 32,633 |
| ADRopt + limită + marjă, fără FEC (`adropt_eta8_nofec`) | 84,01 ± 0,36 | 87,92 ± 0,29 | 2,82 | 2,55 | 10,621 | 41,262 |
| ADRopt + limită + marjă + prag, fără FEC (`adropt_eta8_t0.05_nofec`) | 83,95 ± 0,35 | 87,96 ± 0,36 | 2,82 | 2,56 | 10,720 | 41,567 |

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| ADRopt + limită față de standard, cu FEC | −4,07 pp (−23,4 σ) | −4,38 pp (−60,9 σ) | se reproduce |
| + marjă (η = 8), cu FEC | +1,91 pp (+9,8 σ) | +1,15 pp (+18,3 σ) | se reproduce |
| + prag (t = 0,05), cu FEC | +1,70 pp (+13,9 σ) | +5,35 pp (+88,9 σ) | se reproduce |
| marja și pragul față de ADRopt + limită, cu FEC | +3,61 pp (+21,2 σ) | +6,49 pp (+75,7 σ) | se reproduce |
| ADRopt + limită + marjă + prag față de standard, cu FEC | −0,46 pp (−5,5 σ) | +2,11 pp (+30,4 σ) | semne opuse |
| ADRopt + limită față de standard, fără FEC | +8,71 pp (+34,0 σ) | +7,27 pp (+49,9 σ) | se reproduce |
| + marjă (η = 8), fără FEC | +3,02 pp (+9,9 σ) | +0,23 pp (+1,0 σ) | numai în ns-3 |
| + prag (t = 0,05), fără FEC | −0,06 pp (−0,2 σ) | +0,04 pp (+0,2 σ) | nesemnificativ în ambele |
| marja și pragul față de ADRopt + limită, fără FEC | +2,95 pp (+9,8 σ) | +0,27 pp (+1,1 σ) | numai în ns-3 |
| ADRopt + limită + marjă + prag față de standard, fără FEC | +11,66 pp (+49,5 σ) | +7,54 pp (+35,9 σ) | se reproduce |

**Topologia de verificare** (500 de dispozitive, disc de 2 km, parametri înghețați; ciclul de 1% pornit în
ambele încă din campaniile inițiale; P3 fără limită, P5 cu limită):

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| ADRopt + limită față de standard, cu FEC | −10,58 pp (−16,9 σ) | −2,04 pp (−5,6 σ) | se reproduce |
| + marjă (η = 8), cu FEC | +8,66 pp (+11,7 σ) | +1,85 pp (+4,4 σ) | se reproduce |
| + prag (t = 0,05), cu FEC | +0,78 pp (+1,3 σ) | +2,09 pp (+3,7 σ) | numai în FLoRa |
| marja și pragul față de ADRopt + limită, cu FEC | +9,44 pp (+17,6 σ) | +3,94 pp (+8,2 σ) | se reproduce |
| ADRopt + limită + marjă + prag față de standard, cu FEC | −1,14 pp (−2,6 σ) | +1,90 pp (+3,7 σ) | numai în FLoRa |
| limita pe ADRopt, cu FEC | +0,00 pp (+0,0 σ) | +0,09 pp (+0,4 σ) | nesemnificativ în ambele |
| limita pe ADRopt + marjă, cu FEC | +1,37 pp (+1,8 σ) | +0,68 pp (+1,7 σ) | nesemnificativ în ambele |
| limita pe ADRopt + marjă + prag, cu FEC | +1,22 pp (+5,3 σ) | +0,50 pp (+1,1 σ) | numai în ns-3 |
| ADRopt + limită față de standard, fără FEC | +9,12 pp (+39,9 σ) | +6,98 pp (+16,0 σ) | se reproduce |
| + marjă (η = 8), fără FEC | −3,66 pp (−14,6 σ) | −4,31 pp (−10,1 σ) | se reproduce |
| + prag (t = 0,05), fără FEC | −0,62 pp (−1,8 σ) | +0,49 pp (+2,5 σ) | nesemnificativ în ambele |
| marja și pragul față de ADRopt + limită, fără FEC | −4,28 pp (−11,3 σ) | −3,81 pp (−8,6 σ) | se reproduce |
| ADRopt + limită + marjă + prag față de standard, fără FEC | +4,84 pp (+14,9 σ) | +3,17 pp (+14,5 σ) | se reproduce |
| limita pe ADRopt, fără FEC | −0,15 pp (−0,4 σ) | −0,03 pp (−0,1 σ) | nesemnificativ în ambele |
| limita pe ADRopt + marjă, fără FEC | −0,53 pp (−1,6 σ) | +2,53 pp (+8,2 σ) | numai în FLoRa |
| limita pe ADRopt + marjă + prag, fără FEC | −0,94 pp (−2,7 σ) | +3,02 pp (+15,2 σ) | numai în FLoRa |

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

- P1: ns-3 `results_redus/run_dense1k_n500_ue_plflora_eta_20261003_112523`, `results_redus/run_dense1k_n500_ue_plflora_eta_plasa_20261003_110210`; FLoRa `redus/n500_ue`
- P2: ns-3 `results_redus/run_dense1k_n1000_ue_plflora_final_20261003_125429`, `results_redus/run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746`, `results_redus/run_dense1k_n1000_ue_plflora_putere_20261005_012136`, `results_redus/run_dense1k_n1000_ue_plflora_permax_plasa_20261005_184115`; FLoRa `redus/n1000_ue` (`dense1k-*.sca`, `dense1k_[!r]*.sca`)
- RW: ns-3 `results_redus/run_dense1k_rw_ue_20261005_020440`; FLoRa `redus/n1000_ue` (`dense1k_rw_*.sca`)
- HO: ns-3 `results_redus/run_holdout_nou_plflora_20261002_005034`, `results_redus/run_holdout_nou_plflora_plasa_20261002_003320`, `results_redus/run_holdout_dc_plflora_20261002_195700`, `results_redus/run_holdout_dc_plflora_plasa_20261002_194941`, `results_redus/run_holdout_putere_plflora_20261005_183520`, `results_redus/run_holdout_putere_plflora_plasa_20261005_182658`; FLoRa `redus/holdout_nou`
- P2, energia exactă (numai energia): ns-3 `results_redus/run_dense1k_n1000_ue_energie_20261005_132910`, `results_redus/run_dense1k_n1000_ue_energie_nofec_20261005_133413`
- 4 km: ns-3 `results_redus/run_neddist_ned4km_ue_20261005_020219`; FLoRa `redus/ned4km_ue`
- SNR adropt, campania finală: ns-3 `results_redus/snr_ue/run_snr_20261003_104922`; FLoRa `redus/snr_prag_ue`
- SNR adrttn, campania finală: ns-3 `results_redus/run_snr_20261002_185713`; FLoRa `redus/snr_prag_adrttn_ue`
- SNR adropt, fără limită (FLoRa și fără ciclul dispozitivelor): ns-3 `results_redus/run_snr_20261001_005126`; FLoRa `redus/snr_prag`
- SNR adrttn, FLoRa fără ciclul dispozitivelor: ns-3 `results_redus/run_snr_20261002_185713`; FLoRa `redus/snr_prag_adrttn`

**Unelte:** `scripturi/tools/ruleaza_ue.sh` (FLoRa + ns-3), `scripturi/tools/ruleaza_p5.sh`; ns-3 `run_dense1k_redus.sh MOD=ue`,
`run_snr_prag.sh UE=1 METODA=adropt|adrttn`, `run_holdout_nou.sh SET=p3|dc`; FLoRa `gen_redus_inis.py --mod ue`,
`ruleaza_redus.sh MOD=ue SET=eta_complet PARTE=fec|nofec REIA=1`, `gen_snr_prag_ini.py --ue`, `ruleaza_redus_snr_prag.sh UE=1`,
`gen_holdout_nou_inis.py --set p3|dc`, `ruleaza_redus_holdout.sh SET=p3|dc`. Comparațiile:
`simulations/redus/comparatie_ue_*.md`, `comparatie_p2.md`, `comparatie_p3.md`, `comparatie_p5.md`,
`comparatie_snr_prag_adrttn.md`; `python3 -m lora_analysis pasi`, `python3 -m lora_analysis prag`.

### S14. Figurile rămase, în condițiile finale (P6, 2026-10-05) — ambele simulatoare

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
|---|---|---|
| ADR standard, cu FEC | 3,485 | 2,876 |
| ADR standard, fără FEC | 3,305 | 2,692 |
| ADRopt + limită | 1,877 | 1,877 |
| ADRopt + limită + putere | 2,175 | 1,675 |
| ADRopt + limită + putere cu gardă | 1,765 | 1,709 |
| ADRopt + limită + marjă + prag | 2,607 | 2,607 |
| ADRopt + limită + marjă + prag + putere cu gardă | 8,616 | 2,753 |

**Puterea, celula densă, cu FEC** (regula lucrării în ambele; livrare %, energie J per dispozitiv):

| Braț | livrare ns-3 | livrare FLoRa | E ns-3 | E FLoRa |
|---|---|---|---|---|
| ADR standard (`adrttn`) | 98,58 ± 0,11 | 86,51 ± 0,06 | 2,876 | 19,582 |
| ADRopt + limită (`adropt`) | 94,51 ± 0,28 | 82,13 ± 0,11 | 1,877 | 16,217 |
| + putere (`adropt_pow`) | 93,76 ± 0,26 | 81,17 ± 0,12 | 1,675 | 13,944 |
| + putere cu gardă (r = 0,3) (`adropt_powguard_r0.3`) | 96,97 ± 0,20 | 83,44 ± 0,17 | 1,709 | 13,939 |
| + marjă (`adropt_eta8`) | 96,42 ± 0,19 | 83,28 ± 0,02 | 2,137 | 17,297 |
| + marjă + prag (`adropt_eta8_t0.05`) | 98,12 ± 0,09 | 88,63 ± 0,10 | 2,607 | 22,586 |
| + marjă + prag + putere cu gardă (`adropt_eta8_t0.05_powguard`) | 96,00 ± 0,17 | 87,38 ± 0,25 | 2,753 | 19,477 |

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| + putere, față de ADRopt + limită | −0,75 pp (−3,4 σ) | −0,96 pp (−10,1 σ) | se reproduce |
| + putere cu gardă, față de ADRopt + limită | +2,46 pp (+12,4 σ) | +1,31 pp (+11,4 σ) | se reproduce |
| garda, față de putere fără gardă | +3,21 pp (+16,7 σ) | +2,27 pp (+18,9 σ) | se reproduce |
| + putere cu gardă, după marjă + prag | −2,12 pp (−19,3 σ) | −1,25 pp (−8,1 σ) | se reproduce |
| marjă + prag față de standard | −0,46 pp (−5,5 σ) | +2,11 pp (+30,4 σ) | semne opuse |
| marjă + prag + putere cu gardă față de standard | −2,58 pp (−22,4 σ) | +0,87 pp (+5,9 σ) | semne opuse |

Cu pragul activ garda nu poate acționa (t = 0,05 < r · PER_max = 0,09), deci „+ marjă + prag + putere
cu gardă” ia aceleași decizii ca „+ marjă + prag + putere”: pierderea vine din controlul de putere, pe
care pragul îl lasă să coboare puterea la (SF7, 1).

**4 km, o poartă, cu FEC** (ADRopt + limită / standard, livrare %; între paranteze diferența și pierderea
de pachete înainte de codare a lui ADRopt + limită):

| Dispozitive | ns-3 | FLoRa |
|---|---|---|
| 1 | 98,23 / 98,23 (+0,00, +0,0 σ; pierdere 0,37) | 82,34 / 87,64 (−5,30, −3,4 σ; pierdere 0,30) |
| 10 | 85,03 / 97,55 (−12,52, −3,3 σ; pierdere 0,40) | 74,75 / 85,70 (−10,95, −4,7 σ; pierdere 0,34) |
| 50 | 87,95 / 94,71 (−6,76, −5,0 σ; pierdere 0,41) | 74,43 / 84,60 (−10,17, −7,5 σ; pierdere 0,34) |
| 100 | 87,82 / 95,10 (−7,28, −5,7 σ; pierdere 0,42) | 75,41 / 84,39 (−8,98, −17,6 σ; pierdere 0,32) |
| 200 | 89,71 / 95,16 (−5,45, −4,8 σ; pierdere 0,42) | 80,30 / 75,37 (+4,93, +17,4 σ; pierdere 0,32) |

**Pornirea flotei** (1.000 de dispozitive din SF12 / 14 dBm, fără FEC; livrare %):

| Porți | Braț | ns-3 | FLoRa | comenzi primite / dispozitiv (ns-3 / FLoRa) |
|---|---|---|---|---|
| 1 | ADR standard | 40,66 ± 0,73 | 19,95 ± 0,04 | 4,68 / 0,10 |
| 1 | ADRopt + limită | 43,55 ± 0,45 | 22,39 ± 0,13 | 3,24 / 0,03 |
| 1 | ADRopt + limită + marjă + prag | 45,51 ± 0,88 | 22,22 ± 0,08 | 3,42 / 0,01 |
| 2 | ADR standard | 52,28 ± 0,19 | 33,35 ± 0,09 | 11,62 / 0,02 |
| 2 | ADRopt + limită | 63,14 ± 0,52 | 37,70 ± 0,14 | 4,82 / 0,01 |
| 2 | ADRopt + limită + marjă + prag | 67,08 ± 0,48 | 37,58 ± 0,06 | 5,18 / 0,00 |
| 4 | ADR standard | 67,95 ± 0,49 | 53,16 ± 0,27 | 27,26 / 0,04 |
| 4 | ADRopt + limită | 82,03 ± 0,45 | 59,07 ± 0,02 | 6,03 / 0,01 |
| 4 | ADRopt + limită + marjă + prag | 82,30 ± 0,23 | 59,21 ± 0,06 | 5,92 / 0,01 |

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| ADRopt + limită față de standard, 1 porți | +2,89 pp (+5,8 σ) | +2,45 pp (+31,0 σ) | se reproduce |
| + marjă + prag, 1 porți | +1,96 pp (+3,4 σ) | −0,17 pp (−2,0 σ) | numai în ns-3 |
| ADRopt + limită față de standard, 2 porți | +10,86 pp (+34,2 σ) | +4,35 pp (+46,6 σ) | se reproduce |
| + marjă + prag, 2 porți | +3,94 pp (+9,6 σ) | −0,12 pp (−1,4 σ) | numai în ns-3 |
| ADRopt + limită față de standard, 4 porți | +14,09 pp (+36,5 σ) | +5,91 pp (+37,5 σ) | se reproduce |
| + marjă + prag, 4 porți | +0,26 pp (+0,9 σ) | +0,15 pp (+3,8 σ) | numai în FLoRa |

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

#### S14b. Rezultatele rămase (2026-10-05, seara)

**Baleiajul SNR fără codare** (un dispozitiv, o poartă, −30…+10 dB; Tabelul I):

| Algoritm | ns-3: primul SNR cu DER ≥ 0,99 | ns-3: eroarea la SNR ≥ 0 dB | FLoRa: primul SNR | FLoRa: eroarea |
|---|---|---|---|---|
| ADRopt + limită | 6,0 dB | 0,010 | −11,5 dB | 0,003 |
| ADR standard | neatins | 0,221 | neatins | 0,174 |

În ns-3, ADRopt + limită fără codare stă la ținta lui de 0,01 între −7 și +5 dB, deci primul SNR cu
DER ≥ 0,99 nu e un prag net; eroarea la SNR ≥ 0 dB e măsura folosită în Tabelul I.

**Controlul de putere pe topologia de verificare** (regula lucrării în ambele; livrare %):

| Braț | ns-3 cu FEC | FLoRa cu FEC | ns-3 fără FEC | FLoRa fără FEC |
|---|---|---|---|---|
| ADR standard (`adrttn`) | 75,06 | 64,08 | 54,56 | 60,70 |
| ADRopt + limită (`stock_dc`) | 64,47 | 62,03 | 63,69 | 67,68 |
| + marjă + prag (`eta8_t0.05_dc`) | 73,91 | 65,97 | 59,41 | 63,87 |
| + marjă + prag + putere (`eta8_t0.05_pow_dc`) | 73,07 | 63,89 | 68,17 | 70,03 |
| + marjă + prag + putere cu gardă (`eta8_t0.05_powguard_dc`) | 73,07 | 63,89 | 68,20 | 70,34 |

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| + putere după marjă + prag, cu FEC | −0,84 pp (−1,2 σ) | −2,08 pp (−4,7 σ) | numai în FLoRa |
| garda, cu FEC | +0,00 pp (+0,0 σ) | +0,00 pp (+0,0 σ) | nesemnificativ în ambele |
| marjă + prag + putere față de ADRopt + limită, cu FEC | +8,60 pp (+10,2 σ) | +1,86 pp (+7,3 σ) | se reproduce |
| + putere după marjă + prag, fără FEC | +8,76 pp (+25,8 σ) | +6,17 pp (+30,3 σ) | se reproduce |
| garda, fără FEC | +0,04 pp (+0,1 σ) | +0,31 pp (+0,9 σ) | nesemnificativ în ambele |
| marjă + prag + putere față de ADRopt + limită, fără FEC | +4,48 pp (+18,0 σ) | +2,35 pp (+5,5 σ) | se reproduce |

Fără FEC, câștigul puterii vine din puterea de pornire: fără control de putere, ADRopt păstrează 2 dBm
(SF mediu 10,2 / 10,5), cu regula lucrării 85–90% dintre dispozitive trec la 14 dBm (SF 7,5 / 8,2).
În campaniile inițiale, pasul de putere cu FEC avea semne opuse (−1,95 / +1,63), cu reguli diferite.

**Pragul după ținta de eroare** (celula densă, fără FEC, η = 8; livrare %):

| Pas | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| pragul la PER_max 0,01 | −0,06 pp (−0,2 σ) | +0,04 pp (+0,2 σ) | nesemnificativ în ambele |
| pragul la PER_max 0,25 | +5,58 pp (+64,7 σ) | +4,20 pp (+44,3 σ) | se reproduce |

**Blocarea downlink-ului** (o poartă la 500 m, ADRopt cu FEC; 200 de dispozitive): FLoRa livrează
100,0 / 99,8 / 100,0 / 100,0 / 75,8 / 75,3 % pornind de la SF7…SF12 (comenzi pierdute la poartă: 0, 0, 0, 172, 495, 368); ns-3 99,9 / 99,8 / 99,9 / 99,9 / 99,5 / 98,8 %.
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
(`edcfg/`), numai 32% dintre reduceri sunt de un pas și 15% de 12 dB; cu garda r = 0,3, 98% sunt de
mai mulți pași. Testul la 4 dB (campania 5) nu s-a reluat; r = 0,3 rămâne ales din simulări.

**Unelte:** `scripturi/tools/ruleaza_scurte.sh`, `scripturi/tools/ruleaza_putere_permax.sh` (amândouă se reiau de unde au
rămas), `python3 -m lora_analysis prag_fara_codare`, `python3 -m lora_analysis pasi --set verificare_putere|permax`,
`scripturi/downlink_starvation/reproduce_ue.sh`; Fig. 12 din `articol_2/build_fig_bilant.py`.


### S15. Codarea în FLoRa: fereastra efectivă era 32, nu 128 (corectată 2026-10-12) — și structura cadrelor față de lucrare

Găsită explicând slide-ul 11 al prezentării: cu codare, în celula densă, câștigurile etapelor ieșeau mai
mari în FLoRa decât în ns-3 (pragul +5,35 pp în FLoRa, +1,70 pp în ns-3). **Eroarea era a noastră.** Corectată
pe 2026-10-12 într-o copie a surselor (`~/dev/omnet/flora_fec128/src`); `omnet/flora/src` a rămas
neatins (modificarea pe loc a fost refuzată de verificarea automată), iar sursele și biblioteca vechi
sunt și în `omnet/flora/_vechi_2026-10-12_fereastra_fec/`.

**Codul vechi.** FEC-ul din FLoRa e portat din ns-3 (ambele scrise de noi; FLoRa original nu are codare).
- `FecDecoder.{h,cc}`: `MAX_WINDOW = 32` și o mască de coeficienți pe 32 de biți; `ingestCodedFrame` lua
  în calcul numai primele 32 de surse din fereastra unui cadru codat.
- `SimpleLoRaApp::sendFecCodedFrame`: combina toate cele k ≤ `fecWindowSize` surse, punea biții măștii cu
  `1u << i` și pentru i ≥ 32 și citea `coefs[i]` dincolo de vectorul de 32 (comportament nedefinit).
- ns-3 (`fec-encoder-app.cc`, `FecHeader::MAX_WINDOW = 128`): k coeficienți derivați din (bază, k), toate
  cele k surse combinate. Ini-urile ambelor simulatoare cer 128 (lucrarea, nota 10).
- Codul decodorului nu s-a schimbat din 2026-05-09, deci eroarea e în **toate** rulările FLoRa cu codare.

Baza ferestrei rămâne la sursa 0 până se trimit 128 de surse. Cu mai puțin de 128 de surse per dispozitiv,
decodorul vechi putea reface numai sursele 0–31; după, ultimele 96 rămâneau neacoperite.

**Corecția** este convenția din ns-3: fereastră până la 128, coeficienții unui cadru codat derivați din
(bază, k), toate cele k surse în ecuație, în encoder și în decodor. Serverul verifică în plus fiecare sursă
refăcută față de sarcina utilă deterministă a encoderului (scalarul `FEC_gf256_payload_mismatch`).

**Verificarea.** Lungimea și momentele cadrelor nu se schimbă, corecția nu consumă numere aleatoare,
iar decodarea nu intră în deciziile ADR, deci o rulare reluată trebuie să reproducă bit cu bit toți
scalarii în afară de `FEC_gf256_total_recovered` și `LoRa_NS_DER_after_FEC_gf256`. Biblioteca veche,
rulată din nou pe două configurații de probă (un dispozitiv), reproduce arhiva identic. Rezultat: **2397 din
2437** rulări reluate sunt identice cu arhiva în afara celor doi scalari; celelalte 40, toate cu 100–1000 de dispozitive și contenție mare (`n1000_ue` 7, `n500_ue` 2, `holdout_nou` 21, `ned4km_ue` 8, `dlstarv_ue` 2), diferă în traiectorie. Rularea de control (4 km, 100 de dispozitive, standard, rep1, `omnet/flora_fec128/verifica_repetabilitate.sh`) arată că diferențele vin din FLoRa, nu din corecție: biblioteca **veche**, rulată din nou, diferă de propria ei rulare din arhivă în 2191 valori, iar reluarea corectată în 124 — nerepetabilitatea FLoRa la contenție mare, ca pe 2026-10-06. Surse refăcute cu alt conținut
decât cel trimis: **0**.

**Celula densă cu codare** (campania finală, 3 repetiții; *direct* = cadre logice primite / trimise,
înainte de decodare, sursă și codate; *refăcute* = partea din pachetele pierdute pe care decodarea o reface):

| Braț | ns-3 direct % | ns-3 după decodare % | ns-3 refăcute % | FLoRa direct % | FLoRa după decodare %, vechi → corectat | FLoRa refăcute %, vechi → corectat |
|---|---|---|---|---|---|---|
| standard | 72,1 | 98,6 | 94,9 | 79,4 | 86,5 → **99,4** | 34,4 → **97,1** |
| ADRopt + limită | 63,8 | 94,5 | 84,9 | 74,3 | 82,1 → **99,0** | 30,6 → **96,0** |
| + marjă | 65,4 | 96,4 | 89,6 | 75,4 | 83,3 → **99,2** | 32,1 → **96,6** |
| + marjă + prag | 72,9 | 98,1 | 93,1 | 81,9 | 88,6 → **99,7** | 37,1 → **98,4** |

Cu decodorul vechi FLoRa refăcea în jur de o treime din pierderi, aproape cât partea de surse acoperite
(32 din 101 = 31,7%). Două dintre cele patru brațe o depășesc puțin, pentru că pierderile sunt concentrate
la începutul rulării (dispozitivele pornesc la SF7 / 2 dBm): limita strictă e pe surse, nu pe pierderi.
FLoRa primește direct mai multe pachete decât ns-3; documentat ca diferență de model e captura (~1 dB în
FLoRa, 6 dB în ns-3, 3.5) — poarta FLoRa pierde și ea recepțiile cât emite (`LoRaGWRadio.cc`).

**Pașii cu codare, înainte și după corecție** (Δ livrare în pp, σ ca în convenții):

| Pas | ns-3 | FLoRa vechi | verdict vechi | FLoRa corectat | verdict corectat |
|---|---|---|---|---|---|
| ADRopt + limită față de standard | −4,07 (−23,4 σ) | −4,38 (−60,9 σ) | se reproduce | −0,43 (−9,9 σ) | se reproduce |
| + marjă (η = 8) | +1,91 (+9,8 σ) | +1,15 (+18,3 σ) | se reproduce | +0,19 (+4,1 σ) | se reproduce |
| + prag (t = 0,05) | +1,70 (+13,9 σ) | +5,35 (+88,9 σ) | se reproduce | +0,54 (+10,1 σ) | se reproduce |
| ADRopt + limită + marjă + prag față de standard | −0,46 (−5,5 σ) | +2,11 (+30,4 σ) | semne opuse | +0,30 (+6,0 σ) | semne opuse |

Fără codare, unde decodorul nu intervine, FLoRa livrează mai mult decât ns-3: ADRopt + limită 87,7 față
de 81,0 %, standardul 80,4 față de 72,3 % (FLoRa / ns-3). Și în campaniile inițiale FLoRa ieșea mult sub ns-3
numai cu codare (S4 față de S8).

**Pragul SNR** (primul SNR cu livrare medie ≥ 0,99; 1 / 2 / 4 / 8 porți; dB). În baleiaj fiecare
rulare are 2.501 surse și fereastra alunecă, deci decodorul vechi lăsa neacoperite doar ultimele 96 de
surse (3,8%). Platoul arăta bine (~99,3%), dar pragul cere 99%, iar peste 98% livrare pierderea rămasă
în FLoRa era exact această coadă: de aceea pragul FLoRa ieșea cu 0,5–2 dB prea sus.

| Metoda | ns-3 | FLoRa vechi | FLoRa corectat | lucrarea |
|---|---|---|---|---|
| ADRopt + limită, campania finală | −19 / −21 / −22,5 / −24 | −17,5 / −20 / −21 / −22,5 | −19 / −20,5 / −22 / −23,5 | −21,5 / −22,5 / −24 / −25 |
| ADR standard, campania finală | −19,5 / −22 / −23,5 / −24,5 | −17,5 / −20,5 / −21 / −23 | −19,5 / −20,5 / −22 / −23,5 |  |
| ADRopt fără limită (FLoRa și fără ciclul dispozitivelor) | −19,5 / −22 / −23 / −24 | −19,5 / −21 / −23 / −23,5 | −20,5 / −21 / −23 / −24 |  |
| ADR standard, FLoRa fără ciclul dispozitivelor | −19,5 / −22 / −23,5 / −24,5 | −17,5 / −19,5 / −22 / −23,5 | −19,5 / −20,5 / −22 / −23,5 |  |

Acordul ADRopt între simulatoare, în campania finală: **0–0,5 dB** (înainte de corecție 1–1,5 dB). Față de lucrare:
ns-3 cu 1–2,5 dB mai conservator, FLoRa cu 1,5–2,5 dB.

**Seturile FLoRa cu codare ale campaniei finale** (`enableFEC = true`, fereastra 128; *ore* = suma
duratelor rulărilor originale; *reluate* = rulări corectate terminate în `<set>_fec128/`):

| Set (`rezultate/flora/redus/`) | rulări | cu codare | surse per dispozitiv | surse acoperite de decodorul vechi % | ore | reluate | ore rămase |
|---|---|---|---|---|---|---|---|
| `n1000_ue` | 69 | 24 | 101 | 31,7 | 40,2 | 24 | 0,0 |
| `n500_ue` | 33 | 18 | 101 | 31,7 | 5,5 | 18 | 0,0 |
| `holdout_nou` | 54 | 27 | 101 | 31,7 | 11,4 | 27 | 0,0 |
| `ned4km_ue` | 30 | 30 | 151 | 36,4 | 0,5 | 30 | 0,0 |
| `dlstarv_ue` | 18 | 18 | 151 | 36,4 | 0,6 | 18 | 0,0 |
| `snr_prag_ue` | 580 | 580 | 2501 | 96,2 | 2,4 | 580 | 0,0 |
| `snr_prag_adrttn_ue` | 580 | 580 | 2501 | 96,2 | 2,3 | 580 | 0,0 |
| `snr_prag` | 580 | 580 | 2501 | 96,2 | 3,7 | 580 | 0,0 |
| `snr_prag_adrttn` | 580 | 580 | 2501 | 96,2 | 3,6 | 580 | 0,0 |

Toate seturile campaniei finale cu codare sunt reluate. Seturile FLoRa mai vechi cu codare (campaniile
inițiale) au aceeași eroare și nu se reiau: documentele folosesc campania finală. **Neatinse:** toate
rezultatele fără codare și toate rezultatele ns-3.

**De reexaminat** (cu cifrele corectate de mai sus, unde reluarea e gata):
- câștigurile etapelor cu codare (slide-ul 11) și verdictul „semne opuse” pentru ADRopt + limită + marjă
  + prag față de standard, cu codare (−0,46 / +2,11 pp, ns-3 / FLoRa, înainte de corecție);
- acordul de 1–1,5 dB pe pragul SNR: titlul Fig. 2, articolul RO/EN, rezumatul SIITME; în S13 și
  „limita costă 1–2 dB în FLoRa”;
- curba η crescătoare din FLoRa cu codare (P1, `n500_ue`; reluat, S17: urcă acum mult mai puțin);
- legenda Fig. 8 („în FLoRa livrarea comenzilor pe downlink limitează toate variantele”), decalajul
  blocării downlink-ului din Fig. 12 și atribuirea livrării mai mici din FLoRa, cu codare, downlink-ului
  (handoff, nota despre t = 0,05).

**Structura cadrelor, față de lucrare — abatere în ambele porturi, nedeclarată în documente.** Lucrarea
pune redundanța în fiecare cadru: sarcina utilă crește de la 15 la 1 + (15 + 3) × 2 = 37 B (nota 13), cu
același număr de cadre ca fără codare. Porturile noastre trimit cadre separate, sursă și codat, alternativ
(S, S, C, S, C …), fiecare cu 15 B de date plus antetul FEC: două cadre per unitate de date, deci jumătate
din debitul de date al brațelor fără codare, la aceeași perioadă de 300 s. La pierderi independente,
serverul primește în medie aceeași cantitate de date și de redundanță, dar timpul în aer, energia,
expunerea la coliziuni și consumul din bugetul de 1% per unitate de date diferă de lucrare. Comparațiile
ADRopt–standard cu codare pentru ambii au același factor. Nu explică diferența dintre simulatoare.
Raportul spune „Codarea inter-pachet este evaluată ca în lucrarea originală” (`build_raport_utcn.py`) —
inexact. Recomandare: abaterea se declară în documente, nu se schimbă (ar cere reluarea tuturor brațelor
cu codare, în ambele simulatoare).


### S16. Campania finală cu 100 de dispozitive (2026-10-12) — ambele simulatoare, FLoRa cu fereastra corectată

**De ce.** Ca toată campania finală să fie refăcută cu decodorul FLoRa corectat într-o singură zi: aceleași
scenarii și setări (celula, marja P1, puterea, garda, PERmax, pornirea flotei, topologia de verificare), cu
N = 100 în loc de 1000 (500 la marjă și la verificare). FLoRa: 141 de rulări (`omnet/flora_fec128/ruleaza.sh`
PARTI=n100, ini-uri `scripturi/ned_topology/gen_n100_inis.py`); ns-3: `scripturi/tools/ruleaza_n100.sh`; analiza
`scripturi/tools/ruleaza_analizoarele_n100.sh` → `~/dev/rezultate/analize/campania_n100/`. **Prețul:** încărcarea canalului e de
~10 ori mai mică; la calibrare (S12) 500 de dispozitive păstrau toate cele 13 verdicte ale celulei dense, 250
pierdeau efectele de contenție. Verdictele de aici sunt ale unei celule de 100 de dispozitive.

**Cât contează contenția** (livrarea fără codare, neatinsă de eroare, %):

| Braț | ns-3, 1000 | ns-3, 100 | FLoRa, 1000 | FLoRa, 100 |
|---|---|---|---|---|
| ADR standard | 72,29 ± 0,21 | 77,44 ± 0,66 | 80,41 ± 0,01 | 80,68 ± 0,36 |
| ADRopt + limită | 81,00 ± 0,39 | 87,95 ± 0,27 | 87,69 ± 0,25 | 91,91 ± 0,08 |

**Brațele** (livrare %, 3 repetiții):

| Braț | ns-3 cu codare | FLoRa cu codare | ns-3 fără codare | FLoRa fără codare |
|---|---|---|---|---|
| standard | 99,54 ± 0,07 | 99,55 ± 0,10 | 77,44 ± 0,66 | 80,68 ± 0,36 |
| ADRopt + limită | 97,94 ± 0,47 | 98,84 ± 0,16 | 87,95 ± 0,27 | 91,91 ± 0,08 |
| + marjă | 98,53 ± 0,45 | 99,15 ± 0,19 | 91,34 ± 0,19 | 93,61 ± 0,15 |
| + marjă + prag | 99,54 ± 0,24 | 99,67 ± 0,14 | 91,72 ± 0,39 | 93,53 ± 0,07 |

**Pașii și celelalte efecte** (Δ livrare în pp, σ ca în convenții; *de reluat* = un braț are sub 3 repetiții
valide):

| Efect | ns-3 | FLoRa | Verdict |
|---|---|---|---|
| cu codare: ADRopt + limită față de standard | −1,60 (−5,8 σ) | −0,71 (−6,5 σ) | se reproduce |
| cu codare: + marjă (η = 8) | +0,59 (+1,6 σ) | +0,30 (+2,1 σ) | nesemnificativ în ambele |
| cu codare: + prag (t = 0,05) | +1,01 (+3,4 σ) | +0,52 (+3,8 σ) | se reproduce |
| cu codare: ADRopt + limită + marjă + prag față de standard | −0,00 (−0,0 σ) | +0,12 (+1,2 σ) | nesemnificativ în ambele |
| fără codare: ADRopt + limită față de standard | +10,52 (+25,4 σ) | +11,23 (+52,9 σ) | se reproduce |
| fără codare: + marjă (η = 8) | +3,38 (+17,5 σ) | +1,70 (+17,8 σ) | se reproduce |
| fără codare: + prag (t = 0,05) | +0,38 (+1,5 σ) | −0,08 (−0,9 σ) | nesemnificativ în ambele |
| fără codare: ADRopt + limită + marjă + prag față de standard | +14,28 (+32,3 σ) | +12,85 (+60,8 σ) | se reproduce |
| putere fără gardă, peste ADRopt + limită (cu codare) | +0,02 (+0,0 σ) | −0,01 (−0,1 σ) | nesemnificativ în ambele |
| garda r = 0,3 față de putere fără gardă (cu codare) | +1,36 (+2,5 σ) | +0,44 (+3,3 σ) | numai în FLoRa |
| putere cu gardă peste marjă + prag (cu codare) | −0,89 (−2,3 σ) | −0,37 (−1,9 σ) | nesemnificativ în ambele |
| pragul t la PERmax 0,25 (fără codare) | +6,07 (+20,7 σ) | +5,94 (+49,2 σ) | se reproduce |
| verificare: ADRopt + limită față de standard (cu codare) | −14,82 (−10,2 σ) | −9,75 (−27,6 σ) | se reproduce |
| verificare: + marjă + prag față de standard (cu codare) | −4,83 (−2,3 σ) | +0,16 (+0,3 σ) | nesemnificativ în ambele |
| verificare: ADRopt + limită față de standard (fără codare) | +8,45 (+5,6 σ) | +8,95 (+29,2 σ) | se reproduce |
| pornirea flotei, 1 poartă: ADRopt + limită față de standard | +15,31 (+28,8 σ) | +15,97 (+52,2 σ) | se reproduce |
| pornirea flotei, 2 porți: ADRopt + limită față de standard | +21,83 (+45,9 σ) | +15,24 (+47,8 σ) | se reproduce |
| pornirea flotei, 4 porți: ADRopt + limită față de standard | +20,01 (+64,7 σ) | +14,71 (+59,5 σ) | se reproduce |

Cu codare, simulatoarele sunt de acord (același verdict sau nesemnificativ în ambele) pe 4 din 4 pași. La
1000 de dispozitive, cu decodorul FLoRa greșit, „ADRopt + limită + marjă + prag față de standard” ieșea
„semne opuse”.


### S17. Seturile cu codare de 1000 / 500 și verificarea, cu decodorul FLoRa corectat (2026-10-18 … 19)

**Ce.** Ultimele seturi FLoRa cu codare rulate cu decodorul vechi (fereastra efectivă 32, S15):
- celula densă de 1000 (`n1000_ue`, 24 de rulări cu FEC);
- marja la 500 (`n500_ue`, 18);
- topologia de verificare (`holdout_nou`, 27).

Rulate cu `omnet/flora_fec128/ruleaza.sh PARTI=dense1000 REIA=1` (11 h 02 min, 6 în paralel); ieșirile în
`rezultate/flora/redus/<set>_fec128/`. Payload-uri recuperate greșit (`FEC_gf256_payload_mismatch`, și în baleiajele
„ref”): 0. ns-3 și
rulările fără FEC nu se schimbă.

**Cum se citesc.**
- `articol_2/date_fec128.py` face ca `date_ue.py` să citească rulările FLoRa cu FEC din `<set>_fec128` (HO: 27 din 54 de fișiere, P1: 18 din 33 de fișiere, P2: 24 din 42 de fișiere), iar
  restul din seturile vechi.
- Tot de acolo vin baleiajele SNR „ue”, 4 km și downlink-ul, corectate pe 2026-10-12.
- Baleiajele SNR „ref” (fără limită, fără ciclu în FLoRa): reluate pe 2026-10-19 (2 × 580 de rulări, 39 min), citite tot din `<set>_fec128`.
- Toate cifrele, în ambele variante: `python3 articol_2/date_ue.py` și `python3 articol_2/date_fec128.py`.

**Livrarea FLoRa cu FEC** (%, vechi → corectat; ns-3 între paranteze, neschimbat):

| Braț | celula de 1000 | topologia de verificare |
|---|---|---|
| ADR standard | 86,51 → 99,41 (98,58) | 64,08 → 83,44 (75,06) |
| ADRopt + limită | 82,13 → 98,98 (94,51) | 62,03 → 82,32 (64,47) |
| + marjă (η = 8) | 83,28 → 99,17 (96,42) | 63,88 → 83,52 (73,13) |
| + marjă + prag | 88,63 → 99,71 (98,12) | 65,97 → 84,26 (73,91) |

**Pașii, cu FEC** (Δ livrare pp: ns-3 / FLoRa corectat; între paranteze FLoRa cu decodorul vechi):

| Pas | ns-3 / FLoRa | Verdict acum (înainte) |
|---|---|---|
| 1000: ADRopt + limită față de standard | −4,07 / −0,43 (−4,38) | se reproduce (la fel) |
| 1000: + marjă | +1,91 / +0,19 (+1,15) | se reproduce (la fel) |
| 1000: + prag | +1,70 / +0,54 (+5,35) | se reproduce (la fel) |
| 1000: marjă + prag față de ADRopt + limită | +3,61 / +0,73 (+6,49) | se reproduce (la fel) |
| 1000: ADRopt + limită + marjă + prag față de standard | −0,46 / +0,30 (+2,11) | semne opuse (la fel) |
| 1000: + putere | −0,75 / +0,02 (−0,96) | **numai în ns-3** (se reproduce) |
| 1000: + putere cu gardă | +2,46 / +0,40 (+1,31) | se reproduce (la fel) |
| 1000: garda față de putere fără gardă | +3,21 / +0,38 (+2,27) | se reproduce (la fel) |
| 1000: + putere cu gardă, după marjă + prag | −2,12 / −0,42 (−1,25) | se reproduce (la fel) |
| 1000: marjă + prag + putere cu gardă față de standard | −2,58 / −0,11 (+0,87) | **numai în ns-3** (semne opuse) |
| 1000: scoaterea codării (marjă + prag) | −14,17 / −11,76 (−0,67) | se reproduce (la fel) |
| 500: η = 2 față de η = 0 | +0,39 / +0,09 (+0,21) | **nesemnificativ în ambele** (numai în FLoRa) |
| 500: η = 8 față de η = 0 | +0,97 / +0,26 (+1,17) | se reproduce (la fel) |
| 500: η = 16 față de η = 0 | +1,30 / +0,31 (+1,79) | se reproduce (la fel) |
| 500: η = 32 față de η = 0 | +1,62 / +0,41 (+3,30) | se reproduce (la fel) |
| verificare: ADRopt + limită față de standard | −10,58 / −1,12 (−2,04) | **numai în ns-3** (se reproduce) |
| verificare: + marjă | +8,66 / +1,19 (+1,85) | **numai în ns-3** (se reproduce) |
| verificare: + prag | +0,78 / +0,75 (+2,09) | **nesemnificativ în ambele** (numai în FLoRa) |
| verificare: marjă + prag față de ADRopt + limită | +9,44 / +1,94 (+3,94) | se reproduce (la fel) |
| verificare: ADRopt + limită + marjă + prag față de standard | −1,14 / +0,82 (+1,90) | **nesemnificativ în ambele** (numai în FLoRa) |
| verificare: + putere, după marjă + prag | −0,84 / −1,68 (−2,08) | **nesemnificativ în ambele** (numai în FLoRa) |

**Celelalte seturi corectate pe 2026-10-12**, pe care documentele încă le citeau din seturile vechi:
- **4 km, o poartă:** FLoRa, ADRopt + limită / standard: 99,34 / 99,12; 98,10 / 98,63; 96,32 / 96,44; 96,75 / 96,81; 98,68 / 89,60 la 1 / 10 / 50 / 100 / 200 ED.
  - „ADRopt + limită e sub standard de la 10 la 100 de ED” rămâne numai în ns-3 (−12,52 … −6,76).
  - La 200 ED, FLoRa: +9,08.
- **Pragul SNR, campania finală (ue), 1 / 2 / 4 / 8 GW:**
  - ADRopt + limită: FLoRa −19 / −20,5 / −22 / −23,5 dB, ns-3 −19 / −21 / −22,5 / −24 dB;
  - standard: FLoRa −19,5 / −20,5 / −22 / −23,5 dB, ns-3 −19,5 / −22 / −23,5 / −24,5 dB.
- **Pragul SNR, campania de referință (ref: fără limită, fără ciclu în FLoRa):**
  - ADRopt: FLoRa −20,5 / −21 / −23 / −24 dB, ns-3 −19,5 / −22 / −23 / −24 dB;
  - standard: FLoRa −19,5 / −20,5 / −22 / −23,5 dB, ns-3 −19,5 / −22 / −23,5 / −24,5 dB.
- **Blocarea downlink-ului** (200 ED, SF inițial 11 / 12): FLoRa 75,8 / 75,3 % → 89,3 / 84,1 %; ns-3 ≥ 98,8 %.
  Pragul la SF11 rămâne.

**Ce înseamnă.**
- **Cu FEC, FLoRa livrează acum 99,0–99,7 % în celula de 1000, ca ns-3.** Codarea recuperează în FLoRa aproape
  toate pierderile, deci corecțiile noastre au acolo mult mai puțin de adăugat: +0,73 pp, față de +3,61 în ns-3.
- **Celula densă:** pașii își păstrează semnul în ambele simulatoare, cu excepțiile marcate mai sus. Mărimile diferă
  după cât lasă codarea nerecuperat.
- **Topologia de verificare:** efectele mari din ns-3 (ADRopt sub standard −10,58, marja +8,66) apar în FLoRa de ~8 ori
  mai mici și nesemnificative la 3 repetiții. Se reproduce numai efectul corecțiilor față de ADRopt.
- **Fără FEC nu se schimbă nimic.** Pentru direcția fără FEC, codarea valorează 12–14 pp în celula densă, în
  ambele simulatoare: acesta e golul pe care o corecție fără FEC îl are de acoperit.
- **Documentele.** Pe 2026-10-19 au fost aduse la cifrele corectate generatoarele figurilor (`date_fec128.aplica()`),
  ale articolului 2 RO/EN și ale raportului UTCN (subcapitolul 6.11 nou, rezerva pentru campaniile inițiale);
  documentele se refac cu comenzile din `ADROPT_CHANGELOG.md`. Prezentările și rezumatul SIITME au încă cifrele vechi.


### S18. Verificarea configurației campaniei finale; plasa cu FEC pe verificare (2026-10-24)

**Ce.** Configurația efectivă a tuturor rulărilor campaniei finale, citită din fișierele de rezultate (liniile
`par` din `.sca`, coloanele de configurare din rezumatele ns-3), cu `scripturi/tools/audit_configuratie/ruleaza.sh`
(numai citire, ~3 min); raportul e `documente/VERIFICARE_CONFIGURARE.md`. Scenariul e identic în cele două
simulatoare: pozițiile ED și GW (la 0,000 m), atenuarea, umbrirea, traficul, canalele, parametrii ADRopt și ai ADR
standard, limita de 1 % (aceeași formulă), fereastra FEC 128; niciun parametru nu variază între repetiții.

**Plasa cu FEC.** Runnerele ns-3 dădeau `FALLBACK_KEEP_TP=1` (plasa fidelă, ca FLoRa) numai brațelor fără FEC;
brațele cu FEC fără control de putere aveau plasa veche, care urcă puterea la 14 dBm. ED-uri ns-3 la 14 dBm pe
verificare, cu FEC (plasa veche → fidelă; FLoRa 0 %): ADRopt + limită 0,9 → 0,9 %; + marjă 12,2 → 0,9 %; + marjă + prag 12,0 → 0,6 %. Reluarea cu plasa fidelă există din 2026-10-12
(`run_holdout_plasacod_20261012_222550`), nefolosită până acum; ADRopt + limită iese în ea 64,47 % (campania: 64,47 %), deci
restul configurației e același. De acum documentele o citesc prin `articol_2/date_plasa.aplica()`.

| Pas, cu FEC, verificare | ns-3, plasa veche | ns-3, plasa fidelă | FLoRa | Verdict (cu plasa veche) |
|---|---|---|---|---|
| ADRopt + limită față de standard | −10,58 (−16,9 σ) | −10,58 (−16,9 σ) | −1,12 (−2,3 σ) | numai în ns-3 (la fel) |
| + marjă | +8,66 (11,7 σ) | +7,71 (14,5 σ) | +1,19 (2,9 σ) | numai în ns-3 (la fel) |
| + prag | +0,78 (1,3 σ) | −0,32 (−0,4 σ) | +0,75 (1,4 σ) | nesemnificativ în ambele (la fel) |
| marjă + prag față de ADRopt + limită | +9,44 (17,6 σ) | +7,39 (8,4 σ) | +1,94 (4,0 σ) | se reproduce (la fel) |
| ADRopt + limită + marjă + prag față de standard | −1,14 (−2,6 σ) | −3,19 (−3,9 σ) | +0,82 (1,4 σ) | **numai în ns-3** (nesemnificativ în ambele) |
| limita pe marjă + prag | +1,22 (5,3 σ) | −0,98 (−1,3 σ) | +0,29 (0,6 σ) | **nesemnificativ în ambele** (numai în ns-3) |
| + putere după marjă + prag | −0,84 (−1,2 σ) | +1,21 (1,2 σ) | −1,68 (−1,8 σ) | nesemnificativ în ambele (la fel) |

**Celelalte diferențe**, declarate în articolul 2 și în raport (subcapitolul 6.12):
- cadrele: ns-3 24 B (antet 9 B, fără MIC) / 28 B cu FEC, FLoRa 32 / 40 B (antet MAC 17 B), cu formula proprie a
  timpului în aer: +6…36 %; limita ADRopt presupune în ambele cadrul LoRaWAN de 28 B;
- structura codării: cadre sursă și codate separate în ambele porturi, lucrarea pune redundanța în fiecare cadru;
- pachete per ED: FLoRa 200 (apoi tace până la 65.000 s), ns-3 ~216;
- comenzile emise și neprimite în FLoRa (D9, preluarea receptorului ED): ED-urile primesc 54–85 % din comenzile emise
  în celula densă cu FEC, 30–69 % fără FEC, 31–64 % pe verificare;
- ștergerile din coada MAC-ului FLoRa (D11): 0–0,33 % în seturile ADRopt, 0,5–0,76 % la standard în baleiajul SNR;
- blocarea downlink-ului: ns-3 a rulat cu fereastra FEC 32 (`reproduce_ue.sh` nu dă `--fecWindow`), FLoRa cu 128;
- revenirea ADR din ED (D8): ns-3 urcă puterea, FLoRa SF-ul;
- celula densă: plasa veche rămâne în brațele ns-3 cu FEC (≤ 0,1 % ED la 14 dBm; la alegerea marjei 0,9 % la η = 16,
  9,3 % la η = 32), fără reluare; se declară.

Ciclul de 1 % al ED-urilor se raportează cum îl declară simulatoarele (decizia utilizatorului din 2026-10-24);
ciclul efectiv al FLoRa se măsoară mai târziu.

**Reluările FLoRa care nu reproduc arhiva** (40 din 2.437, S17): pe verificare, divergența urmează data rulării
originale (toate cele 21 din 2026-10-02 diferă, cele 6 din 2026-10-05 nu), iar `NetworkServerApp.cc` s-a schimbat
pe 2026-10-05; mediana 0,09 pp, maximum 1,4 pp înainte de decodare. Testul care lămurește: o rulare din 02.10
reluată de două ori cu biblioteca actuală.

**Documentele.** Pe 2026-10-24 au fost aduse la zi articolul 2 RO/EN, raportul UTCN (subcapitolul 6.12 nou),
rezumatul SIITME (cifrele FLoRa corectate) și prezentările RO/EN (cifrele FLoRa corectate, verificarea cu plasa
fidelă, slide nou „Ce am verificat după campania finală”); se refac cu comenzile din `ADROPT_CHANGELOG.md`.


## 5. Inventarul — ce avem și ce nu avem

Tabelele 5.1–5.4 sunt din campaniile inițiale. Verdictele campaniei finale sunt în S13 și, unde
diferă, au prioritate; documentele de la 2026-10-03 le folosesc pe ele.

### 5.1 Atribuite algoritmului (se reproduc în ambele, scenariu valid în ambele)

| # | Rezultat | ns-3 | FLoRa | Scenariu |
|---|---|---|---|---|
| 1 | ADRopt bate ADR standard fără FEC | +7,51 pp (+33,0 σ) | +8,77 pp (+254,1 σ) | S8, dens |
| 2 | ADRopt e sub ADR standard cu FEC (subestimarea sub umbrire) | −1,28 pp (−18,2 σ) | −5,11 pp (−37,2 σ) | S4, dens |
| 3 | marja η=2 crește livrarea cu FEC | +1,18 pp (+17,2 σ) | +2,28 pp (+18,0 σ) | S4 |
| 4 | orice η ∈ [0,5; 16] crește livrarea cu FEC (η=0,5) | +1,00 pp (+15,8 σ) | +0,75 pp (+4,4 σ) | S5 |
| 5 | pragul t=0,05 (după marjă) crește livrarea cu FEC | +0,19 pp (+3,9 σ) | +2,90 pp (+41,6 σ) | S4 |
| 6 | pragul singur t=0,05 crește livrarea cu FEC | +1,11 pp (+12,2 σ) | +4,25 pp (+28,7 σ) | S4 |
| 7 | ADRopt + marjă + prag + putere cu gardă față de ADRopt, cu FEC | +1,47 pp (+22,9 σ) | +4,62 pp (+31,7 σ) | S4 |
| 8 | puterea fără gardă strică (cu FEC) | −1,38 pp (−7,9 σ) | −1,50 pp (−10,6 σ) | S4 |
| 9 | garda r=0,3 repară puterea (cu FEC) | +1,93 pp (+10,8 σ) | +3,39 pp (+35,8 σ) | S4 |
| 10 | puterea strică și cu η=2 | −1,24 pp (−9,2 σ) | −2,46 pp (−43,2 σ) | S4 |
| 11 | pragul e inert fără FEC la PERmax 0,01 | +0,14 pp (+0,6 σ) | −0,13 pp (−0,3 σ) | S8.4 |
| 12 | pragul acționează când PERmax deschide fereastra (0,25) | +5,05 pp (+23,5 σ) | +3,16 pp (+20,5 σ) | S8.4 |
| 13 | relaxarea PERmax la 0,25 scade livrarea sub ADRopt | −4,12 pp (−17,5 σ) | −6,29 pp (−129,7 σ) | S8.4 |
| 14 | ADRopt bate ADR standard fără FEC — și pe topologia de verificare | +9,14 pp (+23,8 σ) | +4,63 pp (+10,9 σ) | S9 |
| 15 | ADRopt e sub ADR standard cu FEC — și pe topologia de verificare | −6,78 pp (−11,9 σ) | −5,57 pp (−10,3 σ) | S9 |
| 16 | marja + pragul cresc livrarea cu FEC, verificare | +12,10 pp (+21,2 σ) | +4,06 pp (+7,5 σ) | S9 |
| 17 | ADRopt + marjă + prag + putere cu gardă față de ADRopt cu FEC, verificare | +10,15 pp (+13,8 σ) | +5,69 pp (+11,5 σ) | S9 |
| 18 | puterea peste η+t fără FEC, verificare | +10,61 pp (+20,5 σ) | +2,51 pp (+5,0 σ) | S9 |
| 19 | ADRopt + marjă + prag + putere cu gardă bate standardul fără FEC, verificare | +12,89 pp (+37,9 σ) | +5,80 pp (+17,9 σ) | S9 |
| 20 | marja + pragul peste standard fără FEC, verificare (criteriul b) | +2,25 pp (+4,8 σ) | +3,11 pp (+6,1 σ) | S9 |
| 21 | garda e inertă când pragul e activ (t < r·PERmax) | identic | identic | S7.2 |
| 22 | marja scade pierderile sub sensibilitate fără FEC | 17,5% → 10,3% | 15,6% → 6,9% | S8.6 |
| 23 | echivalența la nivel fizic (cu diferența de captură) | — | — | S1 |
| 24 | replicarea ADRopt, acord 0–1 dB între simulatoare (cadența lucrării; 0–2 dB cu cea inițială) | — | — | S2 |
| 25 | subestimarea sub umbrire (motivația marjei) | — | — | S3 |

### 5.2 Depind de simulator (semne opuse sau formă diferită)

| Rezultat | ns-3 | FLoRa | Mecanism |
|---|---|---|---|
| marja η=2 fără FEC | +2,27 pp (+8,2 σ) | −1,88 pp (−19,9 σ) | coliziunile (captura 6 vs ~1 dB), S8.6 |
| marja + prag față de ADRopt, fără FEC | +2,41 pp (+9,5 σ) | −2,00 pp (−5,3 σ) | idem |
| forma curbei η cu FEC | platou de la η=1 | crește până la 16 | neidentificat |
| ADRopt + marjă + prag + putere cu gardă față de ADR standard, cu FEC | +0,19 pp (+4,0 σ) | −0,49 pp (−4,7 σ) | livrarea comenzilor în FLoRa (S11) |
| pasul de putere peste η+t, cu FEC | +0,10 pp (+2,3 σ) | −0,56 pp (−5,6 σ) | neidentificat |
| ordinea r = 0,3 / 0,5 / 0,7 | nerezolvată | semnificativă | — |
| ADRopt față de standard la aderare (1 poartă) | +6,70 pp (+17,5 σ) | −0,84 pp (−6,8 σ) | downlink-ul FLoRa (S10) |
| pasul de putere cu FEC, verificare | −1,95 pp (−3,7 σ) | +1,63 pp (+7,3 σ) | neverificat (backoff-ul din dispozitiv?) |
| marja + pragul față de standard cu FEC, verificare | +5,32 pp (+22,8 σ) | −1,52 pp (−4,8 σ) | neidentificat |

### 5.3 Numai ns-3 (nerulate sau invalide în FLoRa)

- campania pragului (S6.1, 123 de rulări, 150.000 s) și regula „p̂ ≈ 0,5”;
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
| marja fără FEC | −1,88 pp (−19,9 σ) în FLoRa (ns-3 +2,27 pp (+8,2 σ)) | S8.1 |
| marja + pragul fără FEC, verificare (plasa fidelă) | −6,89 pp (−11,5 σ) (FLoRa: același semn, S9) | S9 |
| pragul fără FEC, orice k | nesemnificativ (ANOVA p = 0,67) | S8.3 |
| relaxarea PERmax ca să deschidă fereastra | −4,12 pp (−17,5 σ) față de ADRopt la 0,01 | S8.4 |
| puterea singură fără FEC (pasul 0) | −9,52 pp (−33,0 σ) | S8.1, ns-3 |
| putere + gardă fără FEC (pasul 0) | −5,61 pp (−20,6 σ) | S8.1, ns-3 |
| putere peste η+t fără FEC, dens | −2,40 pp (−10,1 σ) | S8.1, ns-3 |
| t = 0,49 la durata scenariilor | −0,65 pp (−6,2 σ) (pragul singur) | S6.3, ns-3 |
| corecțiile la aderare, 1 poartă | −1,52 pp (−3,3 σ) (η+t), −2,11 pp (−4,2 σ) (putere+gardă) | S10, ns-3 |

### 5.5 Invalid sau de refăcut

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
| articol RO/EN, VI.A + Fig. 8 | „transmite cu 23% mai multe cadre” | `mac_sent` (3.1) | +7,4% fizic |
| articol RO/EN, VI.A | „fără codare … cadrele cu numai 3,3%” | `mac_sent` | −2,0% fizic |
| articol, raport, prezentare, handoff | alte cifre de cadre ns-3 | `mac_sent` | de recalculat |
| articol RO/EN, VI.A + legenda Fig. 9 | campania pragului „a rulat 260 000 s” | durata greșită (3.4) | 150.000 s |
| articol, handoff, catalog | „114 rulări” | numărătoare | 123 pe disc |
| articol RO/EN, V (verificare) + Fig. 7 | cifrele FLoRa: +4,49 (marja+prag, FEC), +3,81 (set/standard, FEC), +11,51 (set/standard, fără FEC), +4,50 „semne opuse” (marja+prag, fără FEC) | FLoRa fără repetiții (3.2) | reluate: +4,06; +0,12 (nesemnificativ); +5,80; −1,53 (același semn cu ns-3) — din S9 |
| articol, Tabelul I | „Control de putere, verificare, cu codare: −1,95 / +7,74” | idem | −1,95 / +1,63 (tot semne opuse) |
| articol, V | explicația prin backoff-ul din dispozitiv | neverificată | de marcat ca ipoteză |
| handoff §8 / changelog 07-23 | „fixes generalise, objection closed” | plasa fidelă + 3.2 | criteriul (a) pică fără FEC, în ambele |

## 6. Ce ar trebui făcut, în ordine

1. ~~Reluarea celor 30 de rulări FLoRa de verificare~~ — făcut 2026-09-28 (S9).
2. ~~Corectura cadrelor (3.1), a duratei (3.4) și a numărătorii în generatoare~~ — făcut 2026-09-28
   (articol, abstract, raport, prezentare).
3. ~~Decizia despre direcția fără FEC~~ — luată 2026-09-28, în documente: fără FEC, ADRopt e deja
   peste standard în ambele simulatoare (S2, S8, S9), iar corecțiile nu adaugă nimic atribuibil algoritmului.
   Rămâne deschisă doar ca direcție de cercetare: unde pierde ADRopt fără FEC în celula densă (ns-3:
   17,5% sub sensibilitate, 7,9% coliziune, 3,9% poarta emitea); orice corecție de până acum repară o cauză
   plătind în alta, iar o corecție care să repare acoperirea fără timp în aer și fără comenzi suplimentare
   nu a fost testată.
4. Rulările FLoRa din lumea reală (`adropt_dense1k_rw_*.ini`, S10) au același ciclu de funcționare (3.2),
   dar **nu trebuie reluate**: dispozitivele nu primesc nicio comandă, deci NbTrans rămâne 1 și eroarea
   de repetiții nu se manifestă.
5. ~~Cadența deciziilor în documente~~ — făcut 2026-10-01: figura 2 cu cadența lucrării, eticheta
   „cadența inițială” la restul, paragraful de verificare (articol RO/EN, abstract, raport, prezentare).
6. ~~Campania finală~~ — făcută 2026-10-01 … 10-03 (S13): propagarea FLoRa în ambele, η reacordat (8),
   ADR standard în baleiajul SNR, ciclul de 1% în ambele și limita în căutare. Regula de putere comună:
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

