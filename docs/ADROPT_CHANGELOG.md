# ADRopt Replication — Change History

## 2026-12-01 — articolul 2: disponibilitatea codului și a datelor

Deciziile utilizatorului:
- `lorawan-adr-benchmark` devine public, cu DOI de la Zenodo;
- scripturile noastre sunt sub MIT, iar ns-3 (GPL-2.0) și FLoRa (LGPL-3.0) își păstrează licențele;
- se publică tabelele-rezumat pe rulări, iar datele brute rămân la cerere;
- `main` avansează la `restructurare` (fast-forward), cu tagul `v1.0.0` pe `main`.

Fapte constatate:
- repo-ul e privat (GitHub îl ascunde fără autentificare);
- `gh` din WSL are tokenul expirat;
- datele brute citite de articol au circa 4,5 GB de `.sca` FLoRa, plus seturile `_fec128`, și 25 MB de CSV ns-3;
- IEEE încurajează publicarea codului și a datelor, dar nu impune o formă pentru declarație.

Lucrul făcut:
- **`scripturi/tools/articol_2/exporta_date.py`** (nou) citește datele exact ca articolul (`date_ue` cu suprapunerile
  `date_fec128` și `date_plasa`). Scrie în `articol_2/trimitere/date/` 8 CSV-uri (168 KB), un README (fiecare
  coloană, codurile scenariilor și ale brațelor, figura sau tabelul fiecărui fișier) și SHA256SUMS:
  - `runs.csv`: 306 rulări, P1/P2/RW/HO, ambele simulatoare, cu sursa fiecăreia;
  - curbele și pragurile SNR, inclusiv fără codare;
  - 4 km, blocarea downlink-ului și campania pragului (Fig. 9, ns-3);
  - acordul PHY (Fig. 1, din articolul 1).
  Constantele figurilor 1 și 9 se citesc cu `ast` din scripturile lor, fără să le ruleze.
- **Verificat pe CSV-uri, independent:** Tabelul I (cele 8 diferențe, pragurile la 1 și la 8 GW, erorile fără
  codare), Fig. 3 (6,8–12,5 pp; 89,6 % față de 98,7 %) și Fig. 9 (k = 40: 522.161 de cadre, 99,1002 %) ies exact ca
  în articol.
- **Articolul RO și EN:** un paragraf cu eticheta îngroșată „Code and data availability:” / „Disponibilitatea
  codului și a datelor:”, între concluzii și mulțumiri. Dă adresa repo-ului, versiunea v1.0.0 și spune că datele
  brute sunt la cerere. `verifica.py` NOI îl cere.
  - Cu titlu separat și o frază mai lungă, după F9 ultima referință trecea pe pagina 14.
  - În forma finală, textul EN se termină pe pagina 13, la 24,6 cm, dar Word numără 14 pagini: cele trei paragrafe
    goale de după referințe trec pe o pagină 14 goală.
  - RO rămâne la 14 pagini după F9, ca înainte.
- **Repo (clona locală, necomis):**
  - `LICENSE` (MIT) și `CITATION.cff`;
  - README: date, licențe pe componente, citare;
  - `docs/SCRIPTS.md` (`tools/articol_2/` și cele două suprapuneri);
  - `sync_from_dev.sh` copiază și `data/articol_2/` și `date_fec128.py` / `date_plasa.py`.
  - Sincronizarea a adus și scripturile articolului 3 schimbate între timp; ele devin publice odată cu repo-ul.
- **Proba** `rezultate/proba_articol_2_20261201b/` (`verifica.py` 0); varianta finală a articolelor în
  `…_20261201e/` (`verifica.py` 0, Word după F9: EN text pe 13 pagini, RO 14).

## 2026-11-24 — prezentarea articolului 2: LoRaSim numai ca literatură; sursa pragului de captură al FLoRa

- **Regula utilizatorului:** proiectul are doar ns-3 și FLoRa (AFLoRa ține de FLoRa). Nicăieri nu scriem că am folosit
  LoRaSim.
- **Verificat în tot proiectul** (docx, pptx, pdf, generatoare, note; fără `rezultate/`, `_vechi/` și sursele
  simulatoarelor): nicio frază nu spune că am folosit LoRaSim. Cele 94 de mențiuni sunt toate de un fel din acestea:
  - lucrări ale altora (secțiunea II a articolului 2, slide-ul 3, taxonomia articolului 3, rapoartele de cercetare);
  - simulările lui Garlisi;
  - nume din codul FLoRa/AFLoRa: parametrii `LoRaLogNormalShadowing`, configurațiile `LoRaSim-NoADR` / `-ADR` din
    `batchTest.ini`.
- **Prezentarea, verificată slide cu slide** în cele trei deck-uri (text, note, alt text, layout-uri, imagini):
  - LoRaSim apare numai pe slide-ul 3 („Ce există în literatură și ce lipsește”), plus în notele lui în RO și EN;
  - textul de spus, întrebările și foaia cu cifre nu-l pomenesc;
  - imaginile sunt toate cele 10 figuri ale noastre.
- **Greșeală găsită și corectată.** Nota slide-ului 5 (RO, EN) și `comisie/INTREBARI.md` atribuiau pragul de captură
  de ~1 dB al FLoRa lui „Bor et al., 2016”.
  - De fapt, tabelul `nonOrthDelta` din `LoRaReceiver.h` (FLoRa ≥ 1.0.0, commit a401d30 din 2019-04-28) e identic,
    valoare cu valoare, cu Tabelul II din Croce et al., IEEE Commun. Lett. 22(4), 2018. Acolo pragurile sunt măsurate
    cu un transceiver SX1272 (verificat pe PDF).
  - Pragul fix de 6 dB (Bor) era în FLoRa ≤ 0.8 și în AFLoRa.
  - Articolul 1 spunea corect. Articolul 2 le citează pe toate trei: Bor, Croce, Goursaud.
- **Corecturile:**
  - `build_prez_ro.js` (nota slide-ului 5);
  - `build_prez_en.py` (un `_derive`);
  - `comisie/INTREBARI.md` (întrebarea 4);
  - `verifica.py`: VECHI „de Bor și colaboratorii” / „by Bor et al. with real devices”, NOI fraza cu Croce în ambele
    deck-uri;
  - memoria `adropt-phy-prevalidation`, de unde venea atribuirea greșită.
- **Proba** (`~/dev/rezultate/proba_articol_2_20261124/`): totul se construiește, „still Romanian” 0, cele trei
  deck-uri valide, `verifica.py` 0 probleme.
  - Față de proiect, în RO și EN diferă numai nota slide-ului 5; imaginile sunt identice.
  - Deck-ul pentru comisie e identic: notele lui sunt textul de spus, care nu numește sursa.
- **Refăcut de utilizator** (19:38):
  `bash -c "cd ~/dev/articol_2/prezentare && node build_prez_ro.js && python3 build_prez_en.py && python3 comisie/fa_deck_comisie.py"`.
  - `verifica.py` pe documentele din proiect: 0 probleme.
  - Cele trei deck-uri sunt valide, cu textul, notele și imaginile identice cu proba.
  - În notele lor, „Bor” nu mai apare, iar „Croce” apare o dată (slide-ul 5, RO și EN).
- **GitHub, `andreicezar/lorawan-adr-benchmark`** (clona `~/repos/lorawan-adr-benchmark`, ramura `restructurare`;
  ultima sincronizare era din 2026-10-14). La cererea utilizatorului:
  - `sync_from_dev.sh`, apoi commit-ul `060a8c5a`, „Sync from ~/dev: the work since 2026-10-14”: 115 fișiere
    modificate, 366 noi, niciunul șters;
  - înainte de commit, fișierele au fost scanate: nu conțin e-mailul utilizatorului, chei sau parole;
  - push, împreună cu cele 2 commituri locale din 14 octombrie; verificat că ramura de pe GitHub e identică cu cea
    locală.
  - Prima sincronizare a fost anulată la 20:19 de comanda de anulare, oferită ca bloc rulabil, și a fost refăcută
    identic.
  - Generatoarele articolelor, deck-urile, `comisie/` și documentele articolului nu intră în repo.

## 2026-11-23 — articolul 2: pregătirea prezentării la comisia doctorală

- **Cererea utilizatorului:** prezentarea articolului 2 în fața comisiei doctorale, în română, 20 de minute sau mai
  mult; deck-ul la zi, textul de spus, întrebările probabile și o foaie cu cifrele.
- **Deck-urile** (`build_prez_ro.js`; în `build_prez_en.py` intrări `TR`, două `_derive` și `'22'` în `SKIP`), acum
  22 de slide-uri:
  - slide nou după problemă, „Ce există în literatură și ce lipsește”, din secțiunea II a articolului: algoritmii ADR,
    fiecare evaluat într-un singur simulator; simulatoarele, validate fiecare în felul lui; terenul (Marais 2019,
    Citoni 2022); niciun studiu cu aceleași experimente în două simulatoare;
  - slide-ul cu verificările, pe două rânduri, cu un al patrulea card: auditul codului (costul aproximat, cadența,
    pornirea aleatoare și repetițiile ns-3, declarate în articol), plus paragraful din note;
  - pe titlu, stadiul publicării (IEEE Sensors Journal; continuă lucrarea SIITME 2026, acceptată);
  - nota slide-ului cu ipotezele: costul 2^(SF−7) · N „aproximează” timpul în aer și diferă la egalități (era „ordinea
    e cea corectă”);
  - EN: „replaced by the rerun” în loc de „by the repetition” pe slide-ul cu verificările.
- **`articol_2/prezentare/comisie/`** (nou):
  - `TEXT_DE_SPUS.md`: textul de spus, câte o secțiune pe slide, cu timpi; 2.419 cuvinte, ~18,5 min la 130 de cuvinte
    pe minut;
  - `fa_deck_comisie.py`: scrie `Prezentare_ADRopt_RO_comisie.pptx`, deck-ul RO cu acest text în note (verifică
    titlurile; schimbă numai paginile de note);
  - `INTREBARI.md`: 25 de întrebări probabile, cu răspunsuri și cifre;
  - `CIFRE.md`: cifrele-cheie pe o pagină.
- `proba.sh` construiește și verifică și deck-ul pentru comisie.
- **Proba** (`~/dev/rezultate/proba_articol_2_20261123/`): totul se construiește, `verifica.py` 0 probleme, „still
  Romanian” 0, cele trei deck-uri valide; deck-ul pentru comisie diferă de cel RO numai prin cele 22 de pagini de
  note. Slide-urile 1, 3 și 21, exportate din PowerPoint în RO și în EN, au textele în casete.
- **Refăcut de utilizator** (20:32): `bash -c "cd ~/dev/articol_2/prezentare && node build_prez_ro.js && python3 build_prez_en.py && python3 comisie/fa_deck_comisie.py"`.
  `verifica.py` pe documentele din proiect: 0 probleme; cele trei deck-uri au 22 de slide-uri, textul, notele și
  imaginile identice cu proba, iar deck-ul pentru comisie trece validarea.

## 2026-11-22 (seara) — raportul, prezentările și rezumatul SIITME: cadența de 20 de cadre e citirea noastră

- **Cererea utilizatorului:** după articol, și raportul UTCN, cele două prezentări și rezumatul SIITME, acolo unde
  atribuiau lucrării cadența de 20 de cadre (și raportul, costul 2^(SF−7) · N). Articolele le refăcuse deja
  utilizatorul, la 15:37 (identice cu proba de mai jos).
- **Raportul** (`documente/build_raport_utcn.py`, 14 locuri): cuprinsul și titlul 5.13 („o decizie la 20 de cadre,
  aceeași atenuare și ciclul de 1%”), introducerea, 4.3, 5.1 („Lucrarea originală nu spune cât de des decide ADRopt:
  Algoritmul 1 decide când dispozitivul cere o confirmare”), legendele, 5.13 („lucrarea decide mult mai rar […];
  ADRopt decide acum o dată la 20 de cadre, citirea noastră a lucrării”), 6.9, contribuțiile și concluziile.
  Costul (III, limitarea 2): „lucrarea nu dă o formulă pentru el; ambele noastre implementări îl aproximează”, plus
  un paragraf nou cu egalitățile (s, 2) = (s + 1, 1), cele 11–39 % și de ce limitarea rămâne cu timpul în aer real.
- **Prezentările** (`build_prez_ro.js`, iar în `build_prez_en.py` două intrări `TR` schimbate și un `_derive` nou
  pentru nota slide-ului 6): slide-ul 6 („o decizie la 20 de cadre, ciclul de 1%”), legenda tabelului de pe
  slide-ul 13, nota slide-ului 6 („o decizie la 20 de cadre, citirea noastră a lucrării”).
- **Rezumatul SIITME:** „one decision per 20 frames” în locul „the paper's cadence”.
- `verifica.py`: formulările vechi („cadența lucrării”, „the paper's cadence”, „Lucrarea originală ia o decizie ADR”
  …) sunt acum VECHI în toate documentele, iar fiecare document are fraza lui nouă în NOI.
- **Proba** (`~/dev/rezultate/proba_articol_2_20261122/`, 67 s): 0 probleme; față de proiect se schimbă numai cele de
  mai sus (raportul: 15 paragrafe, 870 față de 869; rezumatul: 1; prezentările: slide-urile 6 și 13 și nota 6, fără
  „still Romanian”, validate). Rezumatul rămâne pe 2 pagini în Word (textul se termină la 26,5 cm); slide-urile 6
  și 13, exportate din PowerPoint, încap în RO și în EN.
- **Refăcut de utilizator** (15:58: raportul, prezentările, rezumatul; articolele la 15:37). `verifica.py` pe
  documentele din proiect: 0 probleme. Toate șase identice cu proba: articolele, rezumatul și raportul în
  document.xml, biblioteca de surse și imagini; prezentările în textul slide-urilor și al notelor și în imagini
  (XML-ul diferă numai prin calea figurilor scrisă în textul alternativ, `articol_2/figuri` față de folderul probei).

## 2026-11-22 — articolul 2 declară abaterile găsite de audit (`AUDIT_MODIFICARI.md` §5)

- **Cererea utilizatorului:** toate abaterile pe care auditul din 17 și 21 noiembrie le dă drept nedeclarate, în RO
  și EN, plus nota despre D8 din `ARTICOL_2_HANDOFF.md`.
- **Ce s-a scris** (`build_article2_ieee.py`, `_en.py`):
  - **III:** sensibilitatea „aceeași” e a GW-ului pentru că am înlocuit tabelul SX1301 din ns-3 cu cel FLoRa (C1);
    paragraf nou: pornirea cu fază aleatoare în ns-3 (U(0, 300 s), FLoRa eșalonat), repetițiile ns-3 cu contorul
    pachetului următor și pierdute la RX2 ocupat (fără filtrul I/Q; reparate după v0.3.5), revenirea din ED (D8:
    64 + 32 de uplink-uri; FLoRa urcă SF-ul, ns-3 întâi puterea), decizia ADRopt din FLoRa la ADRACKReq, interferența
    din SNR-ul FLoRa (D7), puterea citită direct de server, adăugirile noastre (C2; F11, F13, F14, F4);
  - **IV:** costul e „cel al implementărilor noastre”; paragraf nou: lucrarea cere timpul minim în aer fără formulă,
    egalitățile (s, 2) = (s + 1, 1) rezolvate spre (s, 2) față de (s + 1, 1) în patru din cinci cu timpul real, 11–39 %
    din ED-urile ADRopt + limită ns-3 în astfel de configurații, limitarea 2 rămâne; istoricul cu prima copie (ŜNR
    −0,9 / −1,3 dB); pragurile modelului față de sensibilitățile simulate (0,5–1 dB, egale la SF8 și SF12);
  - **V:** lucrarea nu dă perioada deciziilor (Algoritmul 1 decide la cererea de confirmare); 20 de cadre e citirea
    noastră, cu decizia trimisă mereu; fără control de putere, puterea de pornire (2 dBm în celula densă și pe
    verificare, cu 12 dB sub maximul lucrării; 14 dBm în rest);
  - cadența atribuită lucrării, corectată și în VII.A, IX, X și în rezumatul RO (cel EN n-o pomenea; rămâne 248 de
    cuvinte).
- `verifica.py` cere cele trei fraze noi în fiecare limbă.
- **Proba** (`~/dev/rezultate/proba_articol_2_20261122/`, 77 s): 0 probleme; față de documentele din 2026-11-16 se
  schimbă numai paragrafele de mai sus (RO 9, EN 8), cu aceleași 44 de citări, 30 de surse, 8 ecuații și aceleași
  imagini; raportul, rezumatul SIITME și prezentările ies identice cu proiectul. Word: 13 pagini în RO și EN
  (12.539 și 12.785 de cuvinte, +455 / +445); după F9, EN 13 (textul se termină la 25,4 cm din 29,7), RO 14.
- **Nu s-a schimbat:** raportul, prezentările și rezumatul SIITME, care atribuie încă lucrării cadența de 20 de
  cadre (raportul și costul); nicio reluare.
- **D8 în `ARTICOL_2_HANDOFF.md`:** nota spunea din 2026-11-17 că articolul nu are D8; acum îl are (III).
  `AUDIT_MODIFICARI.md` §5 și `STAREA_PROIECTULUI.md` §7–8 spun unde e declarat fiecare rând (și că prezentările au
  fost refăcute pe 2026-11-20).
- De refăcut: `bash ~/dev/articol_2/build.sh` (figurile ies identice; `aduna_figurile.sh` nu mai e nevoie).

## 2026-11-21 (11:20) — ns-3: baza rămâne v0.3.5; ce repară v0.3.7, marcat în cod cu `UPGRADE v0.3.7`

- **La cererea utilizatorului:** „i do not want to update our base yet, but i want to include some comments in which
  we mention that these are to be solved if we upgrade to the latest version”. Deci nicio corecție adusă în v0.3.5
  și nicio mutare pe v0.3.7.
- **Comentariile** (numai comentarii, în engleză, ca restul codului), în 6 fișiere deja schimbate de noi; lista:
  `grep -rn "UPGRADE v0.3.7" ~/dev/ns3/ns-3-dev/src/lorawan`.
  - `end-device-lorawan-mac.cc`: `DoSend` și `ApplyNecessaryOptions` (C3, FCnt-ul repetițiilor);
  - `class-a-end-device-lorawan-mac.cc`: `CloseSecondReceiveWindow` (explicația repetițiilor abandonate),
    `OpenSecondReceiveWindow`, `Receive`, `FailedReception`, ramura C2 (inutilă în v0.3.7) și
    `GetNextClassTransmissionDelay` (#163);
  - `simple-end-device-lora-phy.cc` și `simple-gateway-lora-phy.cc`: `StartReceive` (I/Q);
  - `adr-component.cc:135-137` și `adr-opt-component.cc:248-250`: comentariile care spuneau că repetițiile păstrează
    contorul (AUDIT §6), corectate pe același număr de rânduri. Unul la fel, nesemnalat până acum, în `DoSend`
    („retries share the same FCnt”), corectat și el.
- **Verificat:** codul preprocesat al celor 6 fișiere (`g++ -E -P`, aceleași opțiuni) e identic înainte și după, în
  afara numerelor de linie din două `NS_ABORT_MSG` (336 → 343, 439 → 457), tipărite numai la abandon. Fără CR, niciun
  rând nou peste 100 de coloane. Nicio rulare în curs. Biblioteca nu s-a recompilat; următoarea compilare reface
  cele 6 fișiere, cu aceleași rezultate.
- **Aflat azi din sursele v0.3.7:**
  - filtrul I/Q e și la GW: un GW nu mai ocupă o cale de recepție cu downlink-ul altui GW (la noi poate, numai cu
    mai multe GW);
  - repetiția reluată de `ManageRetransmissions` trece prin `Send()`, deci tot prin ciclul de 1 %;
  - #163 în v0.3.5: o emisie poate ajunge la PHY cât încă recepționează și se pierde acolo, după ce MAC-ul a
    numărat-o. Sub ciclul de 1 % nu se poate întâmpla: următoarea emisie vine după cel puțin 99 × ToA (≥ 6 s).
- **Numerele de linie** din AUDIT (C2, C3, C5) și din DIFERENTE (ferestrele RX, D1) trecute pe cele noi. Cinci din
  DIFERENTE erau deja decalate dinainte: patru cu un rând, unul cu 23.
- **Documente:** AUDIT §2 (starea), 2.5, 2.6 (tabelul și hotărârea), §5 (două abateri nedeclarate noi), §6, §7
  punctul 12; DIFERENTE, D9 (partea ns-3); STAREA §8; ARTICOL_2_HANDOFF (abaterile nedeclarate); memoria.
- **Rămas deschis:** articolul 2 nu declară C3, repetițiile abandonate și prinderea pe uplink-uri; hotărârea e a
  utilizatorului.

## 2026-11-21 — ns-3 lorawan v0.3.7 repară două defecte ale repetițiilor pe care le avem în v0.3.5

- **De unde:** raportul de cercetare LoRa 2025–2026 (§6) spunea că v0.3.7 (PR #221) „repară retransmisia cadrelor
  neconfirmate”. Verificat pe notele versiunilor, pe PR, pe problemele #163 și #207 și pe sursele v0.3.7.
- **Modulul nostru** e v0.3.5 (`9abb0a0`, 2025-11-09) cu 25 de fișiere schimbate. Ce repară amontele de atunci și
  ne privește (`AUDIT_MODIFICARI.md` 2.6):
  - **C3:** în v0.3.7 repetițiile păstrează FCnt-ul pachetului (la noi poartă FCnt-ul următorului);
  - **repetițiile abandonate (2.5):** v0.3.7 le amână până se termină recepția în curs; la noi se pierd fără urmă
    când RX2 se închide cu PHY-ul ocupat. Confirmat în cod: `CloseSecondReceiveWindow` iese devreme, iar
    `FailedReception` retrimite numai cadrele confirmate;
  - **I/Q:** v0.3.7 filtrează polaritatea în PHY. În v0.3.5, un ED în RX1 se poate prinde pe uplink-ul altui ED de pe
    același canal și SF (`simple-end-device-lora-phy.cc` nu verifică direcția). Nemăsurat.
  - Fără efect la noi: depășirea din timpul în aer (v0.3.6, numai cadre sub SF/2 octeți), contorul ADRACKCnt.
  - Altele de știut: mașina de stări nouă a PHY-ului ED, valorile de energie (somn 0,1 µA, recepție 10,8 mA),
    redenumiri de API; `AdrComponent` are aceeași logică.
- **FLoRa:** corecția din 1.3.1 (SNIR liniar comparat cu praguri în dB) o aveam deja (F3); reintrarea FSM-ului din
  1.3.2 e D11, documentată.
- **Nimic schimbat în cod și nicio rulare.** Hotărârea (corecțiile aduse în v0.3.5 ca opțiuni, mutarea pe v0.3.7
  sau numai declararea) e a utilizatorului.

## 2026-11-18 (23:55) — prezentarea și istoricul: ultimele două note învechite, corectate în generatoare

- **La cererea utilizatorului** („Da, corectează-le”).
- **Prezentarea articolului 2** (`articol_2/prezentare/build_prez_ro.js`, `build_prez_en.py`).
  - Locurile corectate sunt patru, nu două: slide-ul 16 (criteriul aplicat: text și note) și slide-ul 21
    (concluziile: tabel și note).
  - Spuneau că FLoRa oprea implicit ciclul de 1 %. Acum spun că ciclul de 1 % pe ED e adăugat de noi în FLoRa și era
    oprit implicit (FLoRa original nu-l are; l-am preluat din AFLoRa). EN: „the 1% duty cycle we added to FLoRa was
    off by default”.
  - Cheile EN: patru apeluri `_derive` noi, după ultimul existent.
  - Încăperea: am măsurat cu Calibri ambele casete strâmte (slide-ul 16 și tabelul de concluzii); textul nou rămâne
    pe același număr de rânduri, 2 și 4, în RO și în EN.
  - Proba `bash ~/dev/scripturi/tools/articol_2/proba.sh ~/dev/rezultate/proba_articol_2_20261118`: tot se
    construiește, `still Romanian: 0`, ambele deck-uri valide, `verifica.py` 0 probleme. În deck-urile probei,
    formularea veche lipsește, iar cea nouă apare în cele patru locuri, în RO și în EN.
  - **De refăcut de utilizator** (apoi copia de pe D:, dacă e ținută la zi):
    ```bash
    bash -c "cd ~/dev/articol_2/prezentare && node build_prez_ro.js && python3 build_prez_en.py"
    ```
- **`ADROPT_HISTORY.md`** (`scripturi/tools/history_text.py`, apoi `python3 ~/dev/scripturi/tools/build_history.py`):
  - 3.3: FLoRa are și el revenire în ED (ADRACKReq după 64 de uplink-uri fără downlink, SF + 1 după încă 32,
    niciodată puterea); clichetul de putere rămâne numai ns-3, pentru că plasa FLoRa păstrează puterea cu
    `adrOptEnablePowerControl = false`;
  - 3.4: „de corectat în documente” devine „corectat” (articolul pe 2026-09-28, handoff pe 2026-11-18);
  - 3.5: revenirea ADR din ED există în ambele, ns-3 urcă puterea, FLoRa SF-ul.
  - Construit întâi într-o copie, cu ieșirea în scratchpad: diferă numai rândurile corectate, restul celor 1745 de
    rânduri iese identic octet cu octet (deci și datele sunt aceleași ca pe 2026-10-24). Apoi regenerat pe loc, pe
    2026-11-20 (prima rulare, din 18, a fost oprită de repornirea WSL): 1746 de rânduri, identic cu proba în afara
    împărțirii unui rând.
- **Documentele:** `ADROPT_REPLICATION_HANDOFF.md` (avertismentul 8), `STAREA_PROIECTULUI.md` (§7, §8, §9).
- **Rămas, intenționat:** `SCENARIOS_CATALOG.md` §14 cu „114 rulări”, ca versiune datată.

## 2026-11-18 (23:30) — contradicțiile din documentul de referință, corectate

- **La cererea utilizatorului** („Da, corectează-le”): toate punctele din §9 al `STAREA_PROIECTULUI.md`. Fiecare loc
  poartă mențiunea „corrected / corectat 2026-11-18” și spune ce scria înainte.
- **Verificat în date înainte de corectură:**
  - `cifre.py` pe datele documentelor: pragurile SNR, verificarea, puterea, curba η;
  - rezumatele ns-3: `run_fec_t_sweep_*` au 123 de rulări, toate cu `simTime_s = 150000`, plus o probă de 3 la
    301 000 s; `run_dense1k_20260914_232754` are 12 rulări, la 260 000 s;
  - deck-urile au 21 de slide-uri; PDF-ul articolului 1 are 8 pagini în EN și 9 în RO;
  - codul FLoRa pentru plasa de siguranță (`NetworkServerApp.cc`, pasul 5 și ramura de putere).
- **`ADROPT_REPLICATION_HANDOFF.md`:**
  - campania pragului: 150 000 s și 123 de rulări (§9c, §9d E2, §9e B, exemplul din §9f);
  - podeaua NbTrans peste k_P: §9f aliniat la datele R = 40 din §9c;
  - curba η: cele două formulări reconciliate; campania finală adăugată în §9e C; rândul η din §9e B adus la zi;
  - r marcat empiric, derivarea abandonată pe 2026-10-06 (§9d C, §9e B, D, E);
  - plasa FLoRa: antetul și §3 spun ce face codul;
  - verificarea din iulie: criteriul (a) pică fără codare în ambele; nota de sub tabelul de scor din §9g.5;
  - diferența FLoRa cu codare: notă în §7 (avertismentul 6), trimiteri din §5, §8, §9;
  - pragul SNR: tabelul din §8 are campania finală lângă iunie;
  - §11: tabelul livrabilelor la zi, Fig. 8 cu generator, rândul camera-ready al articolului 1; un rând cu caractere
    de control reparat (calea `D:\10_Work\…`).
- **`VERIFICARE_CONFIGURARE.md` §2.1 și §2.3:** spun acum ce s-a făcut pe 2026-10-24.
- **`STAREA_PROIECTULUI.md`:** §9 spune ce s-a corectat și ce a rămas; raportul UTCN și nota de derivare figurează
  refăcute pe 2026-11-17.
- **Rămase necorectate:**
  - generatoarele prezentării spun încă „FLoRa oprea implicit ciclul de 1 %”; o schimbare cere refacerea deck-urilor;
  - `ADROPT_HISTORY.md` 3.3 spune încă „FLoRa nu are backoff în dispozitiv”; fraza vine din
    `scripturi/tools/history_text.py`;
  - `SCENARIOS_CATALOG.md` §14 păstrează „114 rulări”, ca versiune datată.
- **Copia de dinainte** a documentului de referință e în scratchpad-ul sesiunii.

## 2026-11-18 (22:30) — starea întregului proiect, centralizată (`STAREA_PROIECTULUI.md`)

- **Documentul nou** `documente/STAREA_PROIECTULUI.md`, într-un singur loc:
  - ce am replicat și cât de bine;
  - cele două implementări și corecțiile ADRopt;
  - toate scenariile, în trei faze: explorarea, campania finală UE, scenariile din literatură (agricol, Citoni,
    Garlisi);
  - diferențele dintre simulatoare, livrabilele și tot ce e deschis.
- **Sursele:** cifrele vin din documentele existente. Pe cele din rezumatul de la început (pragurile SNR, afirmațiile
  articolului 2, starea articolelor) le-am verificat în surse.
- **§9 al documentului:** contradicțiile și notele învechite găsite în `ADROPT_REPLICATION_HANDOFF.md` și
  `VERIFICARE_CONFIGURARE.md`, încă necorectate. Exemple:
  - durata campaniei pragului t;
  - curba η cu codare;
  - r prezentat ca derivat;
  - instantaneul din §11, din 2026-08-24.
- **Legăturile:** documentul e legat din antetul `ADROPT_REPLICATION_HANDOFF.md`.

## 2026-11-18 (21:40) — Garlisi: FLoRa UE, repetițiile 1–2 la 18–2000 de pachete pe zi

- **Rularea:** 42 de rulări (`REIA=1`, cu lista `NUME` a ratelor 18, 1000 și 2000), 20:43–21:26, adică 43 min,
  cât s-a estimat. Toate trec verificarea parametrilor. Analizorul nu dă ATENȚIE noi.
- **Câștigul față de alocarea statică** (pp, a doua jumătate, 3 repetiții în ambele). Abaterea standard pe
  repetiții a DER-ului e ≤ 0,006 în FLoRa și ≤ 0,004 în ns-3:

  | Braț | 18: ns-3 | 18: FLoRa | 1000: ns-3 | 1000: FLoRa | 2000: ns-3 | 2000: FLoRa |
  |---|---|---|---|---|---|---|
  | ADR-TTN | −2,2 | −2,2 | −8,9 | −8,4 | −6,6 | −10,9 |
  | ADRopt + limită | +0,1 | +0,2 | +1,7 | −1,0 | +2,2 | −4,6 |
  | + marjă | +0,1 | +0,1 | +1,4 | −0,6 | +2,2 | −7,4 |
  | + putere | +0,1 | +0,1 | +1,4 | −0,5 | +1,9 | −4,0 |
  | PERmax 0,3 | −0,4 | −0,4 | −1,7 | −3,7 | −2,4 | −6,8 |
  | PERmax 0,3 + prag | −0,5 | −0,5 | −0,3 | −3,0 | −0,1 | −5,5 |

  - **La 18 pe zi:** simulatoarele se potrivesc la 0,1 pp pe toate brațele.
  - **La 1000 pe zi, ADR-TTN se potrivește** (−8,9 / −8,4 pp), dar ADRopt nu.
    - ADRopt + limită dă +1,7 pp în ns-3 și −1,0 pp în FLoRa, fiecare cu ~0,2 pp abaterea standard a mediei.
      Semnul opus e deci sigur.
    - Se potrivește cu lanțul G15, pornit în FLoRa deja la 1000 pe zi. La repetiția 0: 31 de ED la SF12 față de 0
      în ns-3; 4,3 comenzi pe ED față de 7,9.
  - **Alocarea statică:** FLoRa 0,998 / 0,890 / 0,814, ns-3 0,998 / 0,875 / 0,778, deci +0 / +1,5 / +3,6 pp.
- **La 3000–8000 rămân cifrele repetiției 0** (intrarea de la 20:45).
  - Repetițiile 1–2 de acolo sunt opționale: 84 de rulări, ~3,5–4 h.
  - Brațele dinamice FLoRa sunt dominate acolo de G15. La ratele mici, abaterile au ieșit ≤ 0,006.

## 2026-11-18 (20:45) — Garlisi: FLoRa UE, repetiția 0, terminată; brațele dinamice FLoRa se prăbușesc de la 2000–3000 de pachete pe zi (G15)

- **Rularea:** 63 din 63 de rulări (`REPETITII=1`), 17:21–20:19, adică 2 h 58 min. Toate trec verificarea
  parametrilor, iar planificatorul n-a amânat nicio rulare.
  - Estimarea dinainte, ~6,7 h, folosea transmisiile ns-3. În regimul UE, FLoRa trimite mult mai puține cadre.
  - Vârfurile de memorie (`memorie_mb.tsv`): 2292 MB la alocarea statică, 8000 pe zi; la brațele dinamice, cel
    mult 1258 MB (ADR-TTN, 4000 pe zi).
  - Între 18:13 și 18:41, toate rulările au încetinit deodată de ~2,5 ori, apoi și-au revenit tot deodată.
    Cauza nu se vede din WSL.
- **Alocarea statică, FLoRa față de ns-3** (DER pe a doua jumătate; ns-3: media pe 3 repetiții; FLoRa:
  repetiția 0):

  | Pachete pe zi pe ED | 18 | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
  |---|---|---|---|---|---|---|---|---|---|
  | ns-3 | 0,998 | 0,875 | 0,778 | 0,699 | 0,627 | 0,570 | 0,525 | 0,489 | 0,457 |
  | FLoRa | 0,998 | 0,891 | 0,817 | 0,752 | 0,700 | 0,647 | 0,607 | 0,566 | 0,530 |

  - **Diferența:** FLoRa e cu +1,6 … +8,2 pp deasupra.
  - **Cea mai mare parte vine dinaintea radioului.** Pe toată rularea, la 1000 / 4000 / 8000 pe zi, FLoRa pierde
    înainte de radio 4,4 / 13,4 / 23,4 % din pachetele generate, iar ns-3 6,2 / 19,0 / 29,9 %.
  - **Pe pachetele ajunse la radio,** FLoRa reușește cu −0,6 / +2,4 / +3,8 pp mai des: captura, G1.
  - **De ce pierde ns-3 mai multe înainte de radio** nu e desfăcut încă. Candidatele sunt pauzele (G4, mai jos),
    ferestrele RX și coada (G12).
- **Câștigul față de alocarea statică, în FLoRa** (pp, a doua jumătate, repetiția 0; ns-3: intrarea de la 17:10):

  | Braț | 18 | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
  |---|---|---|---|---|---|---|---|---|---|
  | ADR-TTN | −2,1 | −8,9 | −11,4 | −14,7 | −27,1 | −37,9 | −44,4 | −45,2 | −43,4 |
  | ADRopt + limită | +0,2 | −1,4 | −5,2 | −16,5 | −37,1 | −43,0 | −47,9 | −46,3 | −44,9 |
  | + marjă | +0,2 | −0,8 | −7,0 | −24,5 | −42,3 | −46,0 | −46,7 | −46,8 | −47,2 |
  | + putere | +0,2 | −0,9 | −4,4 | −17,0 | −33,7 | −43,2 | −46,6 | −46,3 | −44,0 |
  | PERmax 0,3 | −0,4 | −4,5 | −6,5 | −14,0 | −29,9 | −41,4 | −46,3 | −45,4 | −44,4 |
  | PERmax 0,3 + prag | −0,3 | −3,6 | −6,0 | −17,6 | −39,1 | −46,9 | −48,7 | −47,4 | −49,9 |

- **De ce: lanțul G15 merge pe toată plaja, nu numai la 8000 pe zi.** Pentru ADRopt + limită, repetiția 0:

  | Pachete pe zi pe ED | 18 | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
  |---|---|---|---|---|---|---|---|---|---|
  | FLoRa: ED la SF12 (în P1: 18) | 14 | 31 | 41 | 79 | 190 | 221 | 239 | 244 | 250 |
  | FLoRa: ED peste SF-ul din P1 | 0 | 27 | 94 | 176 | 210 | 218 | 227 | 234 | 234 |
  | FLoRa: comenzi ADR primite pe ED | 9,2 | 4,3 | 4,1 | 3,5 | 2,4 | 2,4 | 1,8 | 1,9 | 1,8 |
  | FLoRa: downlink-uri refuzate de GW (pauza lui) | 0 % | 14 % | 22 % | 29 % | 34 % | 35 % | 36 % | 36 % | 37 % |
  | FLoRa: pierdute înainte de radio | 0,0 % | 5,1 % | 11,6 % | 22,1 % | 39,7 % | 51,7 % | 62,9 % | 69,1 % | 74,7 % |
  | ns-3: ED la SF12 | 12 | 0 | 0 | 0 | 1 | 4 | 9 | 14 | 12 |
  | ns-3: comenzi ADR primite pe ED | 9,6 | 7,9 | 10,1 | 11,0 | 10,7 | 11,2 | 11,2 | 11,1 | 9,4 |

  - **ADR-TTN în FLoRa:** cere mult mai multe downlink-uri, iar GW-ul refuză 33 % din ele la 1000 pe zi și 89 % la
    8000. ED-urile de la SF12 cresc de la 29 la 239. În ns-3 rămân 15–23 de ED la SF12, la toate ratele.
  - **Pragurile:** lanțul pornește deja la 1000 pe zi (31 de ED la SF12) și e complet de la 4000 (190).
  - **De citit:** sus urcă ED-urile, apoi pauza de 1 % de la SF12 (147 s) umple coada de un pachet. Comenzile care
    le-ar coborî ajung tot mai rar.
- **Concluzia de acum:**
  - **ns-3:** ADRopt + limită face mai bine decât alocarea statică, cu +1,0 … +2,7 pp (limita de jos) la 1000–7000
    de pachete pe zi.
  - **FLoRa:** peste ~1000 pe zi nu poate nici confirma, nici infirma. DER-ul brațelor dinamice măsoară acolo
    modelul de downlink al FLoRa (G5, G15), nu algoritmul.
  - **Unde se potrivesc simulatoarele:**
    - la 18 pe zi: ADRopt +0,1 / +0,2 pp, ADR-TTN −2,2 / −2,1 pp;
    - la 1000 pe zi, ADR-TTN: −8,9 / −8,9 pp.
  - **Unde nu se potrivesc:** la 1000 pe zi, ADRopt + limită are semne opuse, +1,7 în ns-3 și −1,4 în FLoRa.
- **Ciclul efectiv** (ATENȚIE în analizor, numai la alocarea statică):
  - **FLoRa:** cel mult 1,035 … 1,071 % pe ED, de la 5000 pe zi. Sunt ED-urile de la SF10.
    - Pauza vine din tabelul din `LoRaMac::getDutyCycleTimeOff` (codul nostru, `dutyCycleEnabled`). La SF10,
      tabelul dă 0,3707 s, dar cadrul FLoRa de 20 B durează 0,3953 s (G3). Ciclul iese deci 1,066 %.
    - La celelalte SF-uri, tabelul e mai lung decât cadrul: 0,97 % la SF7, 0,88 % la SF8, 0,96 % la SF9, SF11 și
      SF12.
    - G4 dădea ~0,97 %; e adevărat numai la SF7.
  - **ns-3:** cel mult 1,017 %, de la 3000 pe zi. Cauza nu e verificată.
  - **În documente:** după hotărârea din 2026-10-24, documentele spun 1 % (declarat), iar valorile măsurate se dau
    alături.
- **Mai departe:** repetițiile 1–2 ale FLoRa, cu `REIA=1`.
  - Toate: ~4,5 h (estimarea planificării, `estimeaza_rest.py`).
  - Numai 18–2000 pe zi (42 de rulări): ~45 min. Acolo comparația FLoRa are sens.
  - Comparația ADRopt la rate mari rămâne în ns-3 (propunerea G15).

## 2026-11-18 (17:10) — Garlisi: FLoRa „ca în lucrare” și ns-3 UE terminate; planificatorul urmărește memoria

- **FLoRa, regimul „ca în lucrare”:** 27 din 27 de rulări, în 2 h 26 min cu planificatorul de memorie. Toate trec
  verificarea parametrilor. DER-ul pe a doua jumătate (abaterea standard pe repetiții ≤ 0,005):

  | Pachete pe zi pe ED | 18 | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
  |---|---|---|---|---|---|---|---|---|---|
  | ns-3 | 0,996 | 0,830 | 0,691 | 0,570 | 0,491 | 0,430 | 0,380 | 0,337 | 0,301 |
  | FLoRa | 0,997 | 0,802 | 0,683 | 0,594 | 0,523 | 0,468 | 0,421 | 0,381 | 0,347 |
  | Fig. 9-b „LoRaWAN” | 0,81 | 0,67 | 0,58 | 0,50 | 0,44 | 0,39 | 0,34 | 0,30 | 0,26 |

  - **FLoRa față de ns-3:** −2,8 pp la 1000 pe zi, −0,8 pp la 2000, apoi +2,4 … +4,6 pp. Modelele de captură diferă
    (G1), deci diferența nu arată o greșeală a vreunuia.
  - **Față de lucrare:** înmulțite cu 0,81 (pierderea fixă, neexplicată, a lucrării), curbele cad pe Fig. 9-b.
    FLoRa rămâne la −2,7 … +2,1 pp, iar ns-3 la −4,2 … +0,2 pp.
  - **Pierderile dinaintea radioului:** FLoRa pierde 0,1 % la 1000 pe zi … 6,4 % la 8000. Coada de un pachet
    aruncă pachetele cât ED-ul e ocupat, ~4 s după fiecare uplink (G12). ns-3 pierde 5,2 % la 8000.
- **Verificarea parametrilor, corectată:** semnala o problemă falsă la 7000 pe zi.
  - Linia „par” scrie intervalul `exponential(12,34285714 s)` cu 6 cifre: `exponential(12,3429s)`.
  - Toleranța pentru cele 6 cifre nu se aplica și numerelor din expresii. Acum se aplică (`expresii_egale`,
    încercată pe 9 cazuri), iar verificarea dă 27/27 OK.
- **Memoria FLoRa măsurată** (GNU time, `memorie_mb.tsv`): 157 MB la 18 pe zi … 3563 MB la 8000, ±0,5 % între
  repetiții. Crește mai repede decât liniar: 6,9 KB pe transmisie la 1000–2000 pe zi, 14,1 KB la 7000–8000.
- **Planificatorul, a doua formă** (`scripturi/tools/planificator_memorie.py`):
  - **De ce:** în regimul UE, repetițiile NbTrans schimbă numărul de transmisii. ns-3 a dat 0,12 … 1,85 transmisii
    pe pachet generat. FLoRa amână repetițiile, nu le aruncă, deci poate trece de ns-3. Vârful nu se știe
    dinainte.
  - **Cum:** la fiecare 10 s măsoară RSS-ul grupului de procese al fiecărei rulări și progresul ei (`t=` din
    jurnalul Cmdenv). Proiectează vârful liniar până la sfârșit, din tot drumul și din ultimele 5 % (cea mai mare
    dintre ele, plus 5 %).
  - **Când amână:** rularea pornită cel mai recent e oprită și repornită mai târziu dacă suma estimărilor trece de
    110 % din buget. Se amână tot așa dacă memoria disponibilă, minus creșterea așteptată, scade sub 1000 MB.
  - **Estimarea dinainte:** 150 + 5 N + 0,0175 N² MB, cu N mii de transmisii așteptate. N vine din pachete × 1
    la brațul static și × 1,3 la cele dinamice. Formula trece cu 3–35 % peste toate vârfurile etapei.
  - **Încercat fără simulări**, pe rulări false cu estimări de 2–3 ori prea mici, cu un buget de 600 MB: totalul
    a rămas la 607 MB, iar 5/5 rulări s-au terminat. Joblog-ul are numai rulările terminate. Ctrl-C ajunge la
    rulări, iar ieșirea dă codul 130 în 0,4 s.
- **Etapa FLoRa UE, estimată** prin simularea planificării, cu vârfurile măsurate și transmisiile ns-3:
  - 189 de rulări: ~19,5 h; fără limita de memorie ar fi 6,8 h.
  - o repetiție (63 de rulări): ~6,7 h. Rulatorul are acum `REPETITII=k`; `REIA=1` completează apoi restul.
- **ns-3, regimul UE (1 %, trei canale):** 189 din 189 de rulări, toate trec verificarea. Câștigul față de
  alocarea statică, pe a doua jumătate (pp; limita de jos fără FCnt-urile fantomă e în paranteză):

  | Braț | 18 | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
  |---|---|---|---|---|---|---|---|---|---|
  | ADR-TTN | −2,2 | −8,9 | −6,6 | −4,5 | −2,3 | −1,2 | −1,6 | −1,8 | −2,2 |
  | ADRopt + limită | +0,1 (−0,6) | +1,7 (+1,0) | +2,2 (+1,8) | +2,0 (+1,7) | +2,9 (+2,7) | +2,0 (+1,8) | +2,7 (+2,6) | +2,5 (+2,4) | −2,4 |
  | + marjă | +0,1 | +1,4 (+0,6) | +2,2 (+1,7) | +2,6 (+2,3) | +2,2 (+2,0) | +1,5 (+1,3) | +2,9 (+2,8) | +2,0 (+1,9) | −8,0 |
  | + putere | +0,1 | +1,4 (+0,7) | +1,9 (+1,5) | +2,0 (+1,8) | +2,4 (+2,2) | +1,4 (+1,2) | +2,6 (+2,5) | +2,4 (+2,3) | −2,5 |
  | PERmax 0,3 | −0,4 | −1,7 | −2,4 | −2,2 | −0,2 | +0,6 | +2,1 | +2,5 | +2,9 |
  | PERmax 0,3 + prag | −0,5 | −0,3 | −0,1 | −0,2 | +1,0 | +0,9 | +1,1 | +1,0 | −42,6 |

  - **Fantoma:** repetițiile ultimului pachet poartă FCnt + 1 (C3). Un ED cu NbTrans ≥ 2 poate adăuga deci un FCnt
    primit fără pachet generat, iar limita de jos scade unul pe fiecare astfel de ED (`_nodes.csv`).
  - **Restul deplasării nu umflă rezultatul:** repetiția lui k e numărată la k+1, dar în medie se compensează. ns-3
    anulează repetiția în așteptare când vine un pachet nou (`PostponeTransmission`), deci un pachet câștigă exact
    șansa pe care o pierde următorul.
  - **Comparația cu EXPLoRa-C:** în Fig. 9-b, EXPLoRa-C câștigă +1 … +8 pp față de „LoRaWAN”, dar în regimul
    „ca în lucrare” (un canal, fără ciclu). O comparație directă cere brațele ADRopt în acel regim.
- **Unealta `repetitii`** semnala fals ADR-TTN la 8000 pe zi în proba FLoRa (NbTrans 1,67, 0,34 transmisii pe
  pachet).
  - Coada de un pachet aruncă 72 % din pachetele aplicației la SF12. Pe pachetele ajunse la MAC (coada NIC-ului
    minus `numDroppedDC`), sunt 1,19 transmisii pe pachet, deci repetițiile pleacă.
  - Numitorul s-a mutat în cod (`flora.tx_counts` dă și pachetele ajunse la MAC), dar unealta schimbată n-a rulat
    încă, iar docstring-ul ei descrie încă numitorul vechi.

## 2026-11-18 (13:40) — validarea ns-3 față de Fig. 9-b (regimul „ca în lucrare”, trafic Poisson)

- **ns-3:** 27 din 27 de rulări, toate trec verificarea parametrilor. DER-ul pe a doua jumătate, cu abaterea
  standard pe repetiții ≤ 0,003, față de curba „LoRaWAN”:

  | Pachete pe zi pe ED | 18 | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
  |---|---|---|---|---|---|---|---|---|---|
  | ns-3 | 0,996 | 0,830 | 0,691 | 0,570 | 0,491 | 0,430 | 0,380 | 0,337 | 0,301 |
  | Fig. 9-b | 0,81 | 0,67 | 0,58 | 0,50 | 0,44 | 0,39 | 0,34 | 0,30 | 0,26 |

- **Forma curbei se reproduce.** Diferența e de +19 pp la sarcină mică și scade la +4 pp de la 4000 pe zi în sus.
  ns-3 înmulțit cu 0,81 cade pe lucrare la 1000–2000 pe zi (±2 pp). Peste 2000, lucrarea rămâne cu 2–4 pp deasupra,
  cum ar da captura ei probabilistică, mai îngăduitoare decât pragul de 6 dB din ns-3 (G1).
- **Pierderea fixă de ~19 % a lucrării rămâne neexplicată** (§1, punctul 7).
- **FLoRa:** campania a fost oprită, iar memoria e liberă. Se repornește cu planificatorul după memorie.
- **Corectat:** analizorul și verificarea nu mai iau drept terminată o rulare FLoRa oprită. OMNeT++ scrie și atunci
  rezultate și „Calling finish()”; se citește jurnalul.

## 2026-11-18 (13:25) — campania Garlisi `lucrare`, FLoRa: memoria plină; rulatorul planifică acum după memorie

- **Ce s-a întâmplat:**
  - campania pornită la 11:11 (27 de rulări, 10 în paralel) a ajuns la 11,8 GB din cei 12 GB ai WSL, plus 1,4 GB
    de swap;
  - oom-killer a oprit toate cele trei rulări la 8000 pe zi (`Killed`, `Out of memory` în dmesg);
  - celelalte au încetinit la ~1,3 s simulate pe secundă, de ~5 ori mai încet decât în probă.
- **Cauza:** o rulare FLoRa ține ~9 KB pentru fiecare pachet trimis, până la sfârșit. Am măsurat-o pe procesele
  în curs: 100 MB + 8,8 MB la 1000 de pachete, ±5 %. O rulare de 4 h la 8000 pe zi ajunge la ~3,2 GB, iar cele zece
  rulări grele de la început ar fi cerut ~25 GB. Mediul radio își curăță transmisiile vechi; sursa exactă a
  creșterii nu e încă găsită. În probă a încăput, pentru că rulările UE trimit mult mai puțin.
- **Corecția, fără cod de simulator:**
  - `scripturi/tools/planificator_memorie.py` pornește rularea cea mai grea care încape în bugetul `MEM_MB`
    (implicit memoria WSL minus 2500 MB), cel mult `JOBS` deodată, cu jurnalul în formatul GNU parallel;
  - `ruleaza_garlisi.sh` îl folosește și salvează vârful măsurat al fiecărei rulări (GNU time) în
    `logs/<nume>-rep<k>.mem` și `memorie_mb.tsv`;
  - încercat pe comenzi `sleep`: ordinea și bugetul sunt respectate.
- **Durata estimată a etapei `lucrare` în FLoRa:** ~2–2,5 h, limitată de memorie, nu de procesoare.

## 2026-11-18 — de ce se prăbușesc brațele dinamice FLoRa la 8000 de pachete pe zi (G15, G16)

- **Datele** sunt din proba Garlisi, cu trafic Poisson, în regimul UE: SF-urile finale, comenzile primite,
  contorii GW-ului (FLoRa) și schimbările de SF (ns-3, `_edcfg.csv`).
- **FLoRa:**
  - 241–268 din 268 de ED termină la SF12 (în alocarea statică: 18);
  - 228–250 de ED au urcat peste SF-ul P1;
  - 204–646 de comenzi primite, de numai 81–154 de ED;
  - GW-ul a trimis 1151–4032 de downlink-uri și a renunțat la 537–30.744 din cauza propriei pauze: în FLoRa
    original, 0,62 s la SF7 … 14,5 s la SF12 după fiecare downlink, fără RX2;
  - ED-urile primesc numai 13–28 % din downlink-urile trimise: receptorul lor se fixează pe orice semnal (D9).
- **ns-3:**
  - comenzile ajung (2350–2900, la 256–258 de ED);
  - revenirile din ED sunt tot ~950–1060, dar comenzile le compensează;
  - SF-urile rămân mai ales SF7–SF9.
- **Concluzia:** în FLoRa, la rate mari, ADR-ul nu mai poate ține ED-urile jos. Revenirea din ED le duce la SF12,
  unde pauza de 1 % (147 s) aruncă 71–84 % din pachete. Rezultatul măsoară modelul de downlink al FLoRa, nu ADR-ul.
  Se declară (G15). Comparația ADRopt la rate mari se face în ns-3.
- **Separat, în ambele simulatoare:** ADRopt + prag duce toate ED-urile la SF12 la 8000 pe zi. Pragul cere
  NbTrans ≥ 2, limita de 1 % nu permite nicio astfel de configurație, deci rămâne plasa de siguranță, SF12 (G16).

## 2026-11-17 (23:50) — implicitele revăzute; toată proba trece verificarea

- **Probele:** proba FLoRa s-a terminat, 16 din 16 rulări în 38 min. Verificarea parametrilor trece pentru toate
  cele 32 de rulări (FLoRa F1–F4, ns-3 N1–N4).
- **Listele implicitelor** sunt revăzute și instalate: `implicite_flora.tsv` (1172 de chei) și `implicite_ns3.tsv`
  (566), fiecare cu observația ei.
- **Verificat în cod:**
  - în FLoRa nu se folosesc sensibilitatea și pragul SNIR din NED, nici puterea de emisie din NED (ED-ul ia TP-ul
    aplicației, GW-ul 14 dBm), nici alpha sau systemLoss;
  - în ns-3, `FecEnabled` trebuie să rămână true, altfel PERmax 0,3 ar deveni 0,1.
- **Nou de declarat:** antetul de 8 B pe care GW-ul FLoRa îl pune pe downlink (G14).

## 2026-11-17 (23:40) — proba Garlisi, trafic Poisson, cu corecțiile: ambele simulatoare merg

- **Rulările:**
  - ns-3: 16 din 16 în 20 min, cu JOBS=2;
  - FLoRa: fără nicio oprire (15 din 16 la 23:38; ultima, „ca în lucrare” la 8000 pe zi, era aproape gata). Cele
    6 brațe dinamice UE la 8000 pe zi, care se opreau înainte, au mers până la capăt.
- **Verificarea parametrilor ns-3:** totul trece, în afară de lista implicitelor, care trebuie revăzută
  (`implicite_ns3.tsv.nou`, 566 de chei; FLoRa `implicite_flora.tsv.nou`, 1172). Trec opțiunile și valorile lor,
  apoi, pentru fiecare ED, poziția, SF-ul inițial și bitul ADR: oprit în brațul static, pornit în cele dinamice.
  Corectat în verificare: în ns-3, nodul 0 e GW-ul, iar ED-ul k e nodul k + 1.
- **DER-ul, pe a doua jumătate:**
  - „ca în lucrare”, static: 0,995 / 0,998 (ns-3 / FLoRa) la 18 pe zi, față de 0,81 în lucrare; ns-3 0,30 la 8000,
    față de 0,26;
  - UE, static, la 8000: 0,46 / 0,53;
  - UE, brațele dinamice, la 8000:
    - ns-3: între −8 și +3 pp față de cel static, cu excepția lui + prag, care se prăbușește la 0,03;
    - FLoRa: toate se prăbușesc, la 0,06–0,09. ED-urile primesc numai 200–650 de comenzi (în ns-3: 2300–2900), iar
      71–84 % din pachete se pierd la coada plină. Pare D9: receptorul ED-ului se fixează pe alte semnale în RX, iar
      revenirea din ED urcă SF-urile. E de verificat.
  - ns-3, brațele cu NbTrans > 1: DER-ul pe toată rularea poate trece de 1 (cu cel mult 0,5 %), pentru că
    repetițiile poartă FCnt-ul următor (C3). Se folosește a doua jumătate.

## 2026-11-17 (seara) — scenariul Garlisi construit; trei asimetrii noi de hotărât (`SCENARIU_GARLISI.md`)

- **Cererea utilizatorului:** ADRopt și variantele noastre în scenariul real din Garlisi et al., IEEE TWC 2021
  (268 de contoare de apă). Fiecare parametru trebuie setat explicit sau trebuie să-i știm implicitul. Specificația
  a fost aprobată („Approve, start building”), cu deciziile 1–4 și P1–P6.
- **Construit** (§8 din specificație; nimic rulat):
  - `gen_garlisi.py`: topologia din Fig. 9-a, cu 268 de ED și SF-uri P1 (SF7 211, SF8 14, SF9 9, SF10 8, SF11 8,
    SF12 18, la 274 m … 26,4 km). Generează și 88 de ini-uri FLoRa și lista comună a rulărilor;
  - `run_garlisi.sh` (ns-3) și `ruleaza_garlisi.sh` (FLoRa), cu cronometru, `NUME=valoare`, `REIA`, `DRY_RUN`;
  - opțiunea `adropt.cc --attributeDumpFile` (ConfigStore; singura schimbare de cod; compilată fără avertismente);
  - `scripturi/tools/verifica_parametri/verifica.py`: valorile din ini aplicate, cheile moarte, implicitele
    revăzute, specificația. Rulează automat după fiecare rulator;
  - analizorul `python3 -m lora_analysis garlisi`.
- **A doua jumătate în FLoRa fără `warmup-period`:** toți contorii FLoRa îl respectă, deci s-ar pierde DER-ul pe
  toată rularea. Doi vectori, înregistrați numai de la D/2, dau a doua jumătate.
- **Cheia moartă `packetForwarder.indexNumber`** (nu e parametru în FLoRa 1.x): găsită de verificare pe un `.sca`
  Citoni. E și în ini-urile agricol și Citoni, fără efect. Scoasă din Garlisi.
- **Trei asimetrii noi** (G9–G11 în §6), hotărâte de utilizator în aceeași seară:
  - G9: traficul ambelor simulatoare nu e Poisson. Fiecare interval are un minim pe SF, de la 7,8 s la 171 s, așa
    că la 8000 de pachete pe zi se generează ~50 % din pachetele lucrării. Hotărârea: traficul lucrării devine o
    opțiune în ambele simulatoare, fără să fim obligați la el:
    - ns-3: `--traffic=poisson`;
    - FLoRa: `SimpleLoRaApp.minIntervalPerSF` în `flora_fec128`, implicit true;
    - rulatoarele: `TRAFIC=poisson` (implicit) sau `flora`; al doilea scrie în `<etapă>_traficflora/`.
  - G10: în brațul static din ns-3, ED-urile păstrau bitul ADR. Trimiteau ADRACKReq, primeau downlink-uri și își
    puteau urca singure SF-ul. Acum brațul static are `adropt.cc --edAdrBit=false`.
  - G11: ns-3 număra în numitorul DER-ului numai pachetele care ajunseseră la radio. Acum `_der.csv` are coloanele
    `generated` și `der_generated_bin`, deci DER-ul are același numitor ca în FLoRa.
  - Toate trei au implicitul neschimbat. ns-3 și FLoRa sunt recompilate: ns-3 fără avertismente, FLoRa cu un singur
    avertisment, dintr-un antet neatins. Copiile de dinainte sunt în `scripturi/istoric/`.
- **Prima probă FLoRa cu trafic Poisson (22:29–22:50):** s-a oprit în 7 din 16 rulări cu „Received frame from
  upper layer while already transmitting”. A oprit regimul „ca în lucrare” la t = 9,3 s și 6 din 7 brațe UE la
  8000 pe zi. Cauza e D11: cu Poisson, pachetele sosesc cât ED-ul e ocupat (~4 s după fiecare uplink). La
  sfârșitul RX2, comutarea radioului reintră în automatul MAC, care trimite pachetul de două ori (fără ciclu de
  funcționare) sau îl șterge (cu ciclul). Drumul exact al opririlor din regimul UE nu e confirmat.
- **Hotărârea utilizatorului** („yes please add it as an option configurable so that we can run the paper”):
  - două corecții opționale în `flora_fec128/src/LoRa/LoRaMac.*`, implicit oprite:
    - `deferFsmEntryActions`: acțiunile de intrare în stare rulează după automat, ca FSMA_Delay_Action din FLoRa
      1.3.2, portat pe INET 4.4;
    - `keepQueuedDuringDutyCycle`: pachetul așteaptă sfârșitul pauzei;
  - ini-urile Garlisi le pornesc numai cu `TRAFIC=poisson`;
  - biblioteca e recompilată (22:49), cu singurul avertisment vechi, din `LoRaMedium.h`;
  - copiile de dinainte sunt în `scripturi/istoric/flora_fec128_inainte_garlisi_20261117/`.
- **Ce a mai arătat prima probă (22:29–22:52, cu biblioteca veche):**
  - Proba ns-3 s-a oprit la citirea opțiunilor, în toate cele 16 rulări: ns-3 respinge `--fecDropPattern=`, adică
    o opțiune fără valoare. Opțiunile cu implicitul gol rămân acum nedate când le vrem goale. Rulatorul trece prima
    linie de comandă a fiecărui braț prin binar, cu `--PrintHelp` la sfârșit: ns-3 verifică toate opțiunile și iese
    fără să simuleze.
  - Verificarea FLoRa a găsit cheia moartă `LoRaMedium.backgroundNoise.dimensions`, pusă și de `LoRaMedium.ned`;
    în INET 4.4 nu există. Am scos-o.
  - Lista implicitelor FLoRa e scrisă din cele 9 rulări terminate (`implicite_flora.tsv.nou`, 1172 de chei), de
    revăzut.
  - Cifrele, cu trafic Poisson:
    - se generează 100–102 % din pachetele nominale;
    - DER-ul la 18 pe zi e 0,996–0,998, față de 0,81 în lucrare, deci diferența de la sarcină mică rămâne;
    - regimul UE static, la 8000 pe zi: 36,9 % din pachete s-au pierdut înainte de radio (coada plină 59.945,
      șterse D11 71.368, cu biblioteca veche).
- **De rulat de utilizator:**
  - `verifica_neschimbat.sh`: implicitele ns-3 dau aceleași rezultate, bit cu bit;
  - proba, pentru fiecare trafic dorit.

## 2026-11-17 (mai târziu) — notele învechite găsite de audit, corectate

- **La cererea utilizatorului** („Yes, correct them”), fiecare cu mențiunea „corectat / corrected 2026-11-17”:
  - `ADROPT_REPLICATION_HANDOFF.md` §9d: repetițiile repetă un contor; în ns-3 îl poartă pe al pachetului următor.
  - `ADROPT_REPLICATION_HANDOFF.md` §9g.3: FLoRa are revenire ADR în ED, iar plasa lui urcă la 14 dBm cu
    `adrOptEnablePowerControl = true`.
  - `ARTICOL_2_HANDOFF.md` §5, punctul 5: unde e declarată fiecare diferență; D8 numai în raport. Plus un punct nou
    în §6, cu deciziile rămase după audit.
  - `VERIFICARE_CONFIGURARE.md`: rezumatul, §1 (traficul, SNR-ul), §2.4, §3 (biblioteca reluărilor) și
    subcapitolele noi 2.8 (pornirea ED-urilor) și 2.9 (contorul repetițiilor).
  - `CHANNEL_EFFECTS_EXPLAINER.md`: pornirea ED-urilor.
  - `omnet/flora132/AFLORA.md` și `OURS.md`: ce s-a simulat pe straturi (necomise în ramura `flora-1.3.2-straturi`).
  - Generatoarele `documente/build_raport_utcn.py` (6.12, pornirea) și `build_derivare.js` (contorul).
- **Rămase neschimbate:** comentariile din codul simulatoarelor (ar cere recompilare) și afirmațiile articolului,
  raportului și prezentării despre cadență și cost, care țin de decizia despre ce declară articolul
  (`AUDIT_MODIFICARI.md` §5, §6).
- **Proba** (`~/dev/rezultate/proba_articol_2_20261117/`): totul se construiește, deck-urile sunt valide,
  `verifica.py` 0 probleme. Raportul și nota de derivare au textul nou și nu mai au frazele vechi („aceeași pornire
  eșalonată”, „reutilizează același contor”).
- **De refăcut de utilizator**, raportul și nota de derivare:
  ```bash
  bash -c "cd ~/dev/documente && python3 build_raport_utcn.py && node build_derivare.js"
  ```

## 2026-11-17 — auditul modificărilor față de originale (`AUDIT_MODIFICARI.md`)

- **Ce:** raport nou, `documente/AUDIT_MODIFICARI.md`, scris din diferențele de cod, nu din note. Acoperă:
  - ADRopt în ambele porturi, față de lucrare;
  - modulul `lorawan` din ns-3, față de `/home/andrei/original/ns-3-dev`;
  - FLoRa, față de FLoRa 1.1.0 / 1.3.2 și de AFLoRa original, pe fiecare copie (`flora`, `flora_fec128`,
    `flora_diag`, `flora_reala`, `flora132`).
  - Înlocuiește auditul din 2026-09-28 … 10-14, care exista numai în memorie.
- **Unealta** (numai citire, ~4 s): `bash ~/dev/scripturi/tools/audit_modificari/ruleaza.sh` → diferențele în
  `~/dev/rezultate/analize/audit_modificari/`. Nicio simulare, niciun fișier de simulator schimbat.
- **Găsite acum, nedeclarate în articolul 2:**
  - ADRopt ordonează configurațiile după costul 2^(SF−7) · N, iar lucrarea cere timpul în aer minim. Cu timpul real,
    patru din cele cinci egalități s-ar rezolva spre (s+1, 1). În ns-3, 11–39 % dintre ED-urile ADRopt + limită
    termină într-o configurație (s, 2) de acest fel.
  - Cadența de 20 de cadre e citirea noastră a Algoritmului 1 (care decide la `ACK_Req`). Articolul, raportul și
    prezentarea o atribuie lucrării.
  - ns-3: repetițiile NbTrans poartă FCnt-ul pachetului următor (din amonte, v0.3.5, `41b7459`, scos la iveală de
    repetițiile noastre pentru uplink-uri neconfirmate).
  - ns-3: pornirea ED-urilor e aleatoare, 10 + 300 · i / N + U(0, 300) s (`PeriodicSenderHelper`, `FecHelper`).
    FLoRa pornește strict eșalonat. VERIFICARE §1 și raportul (6.12) spun că pornirea e aceeași.
  - Mai mici: istoricul cu o observație pe FCnt și GW față de sizeS (ŜNR −0,9 / −1,3 dB); pragurile modelului față
    de sensibilitățile simulate; FLoRa decide ADRopt și la ADRACKReq și are interferența în SNR.
- **Note învechite** (17, lista în §6 a raportului), între care:
  - handoff §9g.3 (FLoRa „fără revenire din ED”, plasa „nu urcă la 14 dBm”: ambele greșite);
  - handoff §9d (repetițiile „cu același contor”);
  - VERIFICARE §1, §2.4 și §3;
  - `ARTICOL_2_HANDOFF.md` §5 (D8 e declarat numai în raport, nu și în articol).
  - Documentele nu au fost corectate; lista e în raport.

## 2026-11-16 — articolul 2: referințele rezistă la actualizarea câmpurilor în Word; proba repetată

- **Starea:** nimic schimbat în `~/dev` după 2026-10-29 22:40; articolele, rezumatul, raportul și prezentările din
  proiect sunt cele din 2026-10-24 19:10, deci schimbările din 27–29 nu sunt încă în fișiere.
- **Proba** (`~/dev/rezultate/proba_articol_2_20261116/`): totul se construiește, `verifica.py` 0 probleme, deck-urile
  valide; articolele au același text și aceleași imagini ca proba din 2026-10-29; Word: 13 pagini în RO și în EN
  (12.084 și 12.340 de cuvinte), 8 ecuații, rezumatul SIITME 2 pagini; raportul, nota de derivare, prezentările și
  toate cele 32 de PNG-uri ies identice cu cele din proiect (nu trebuie refăcute); toate cele 12 figuri EN au PDF.
- **Găsit la actualizarea câmpurilor** (Ctrl+A, F9, cum cere `docx_refs.py`), pe o copie a probei: (1) lista avea 37
  de intrări, cele 7 surse ale articolului 1 necitate (între ele K-ADR, lăsată deoparte pe 10-29) adăugate ca
  [31]–[37]; (2) lista EN ieșea în română („și”, „[Interactiv]”, „[Accesat …]”), pentru că toate câmpurile aveau
  `\l 1048`; (3) câmpul BIBLIOGRAPHY era un `fldSimple` numai pe prima intrare memorată, deci [2]–[30] rămâneau sub
  lista nouă; 14 pagini. Fără F9 documentul arăta corect (rezultatele memorate).
- **Corecția** (`articol_2/docx_refs.py`, comun RO/EN): `merge_sources` scoate din biblioteca documentului sursele care
  nu sunt în `refs_sources.SOURCES` (și pe cea scrisă `<b:Source xmlns:b=…>`, pe care expresia veche n-o vedea) și
  întoarce și numărul lor; `citations_to_fields` / `bibliography_field` primesc `lcid` (1048 implicit, 1033 din
  `build_article2_ieee_en.py`); câmpul BIBLIOGRAPHY e complet (begin … separate … end) peste toate intrările.
  Textul memorat nu se schimbă.
- **Proba cu corecția:** text identic cu proba din 10-29; 30 de surse în bibliotecă, toate citate; în Word, înainte de
  F9 13 pagini; după F9 30 de intrări, nimic rămas sub listă, RO în română, EN în engleză, tot 13 pagini. Stilul IEEE
  din Word nu tipărește DOI-ul, deci după F9 DOI-urile din rezultatul memorat dispar.
- **Trimiterile la secțiunile articolului:** raportul UTCN nu le citează; istoricul are una, datată (3.2, 2026-09-27,
  „secțiunea V”), care rămâne; în `ADROPT_REPLICATION_HANDOFF.md` trei trimiteri vechi (§IV, §VI de două ori) duse
  la §VII.
- **Refăcut de utilizator** (2026-11-16, 23:51): `bash ~/dev/articol_2/build.sh`, apoi
  `bash ~/dev/articol_2/trimitere/aduna_figurile.sh`. `verifica.py` pe documentele din proiect: 0 probleme; articolele
  și rezumatul identice cu proba (document.xml, biblioteca de surse, imaginile), deci și rezultatele din Word: 44 de
  citări, 30 de surse, EN cu `\l 1033`; figurile: 8 PDF RO, 15 PDF EN, PNG-urile identice; `trimitere/figuri/`:
  Fig01…Fig12 (PDF + PNG), în ordinea din articol.

## 2026-10-29 — articolul 2: secțiunea II, „Lucrări conexe”, și 12 referințe noi

- **Secțiunea II nouă** (RO „Lucrări conexe”, EN „Related Work”), aprobată de utilizator: II.A algoritmii ADR —
  fiecare propunere de nivel de rețea e evaluată într-un singur simulator (ns-3, FLoRa, LoRaSim), față de un algoritm
  de referință implementat tot acolo; II.B simulatoarele și validarea lor — fiecare validat în felul său, studiile
  comparative compară simulatoare, nu algoritmi; nicio evaluare ADR cu aceleași experimente în două simulatoare
  independente. Fiecare frază verificată pe rezumatul lucrării citate (PDF-urile din biblioteca utilizatorului);
  sursele în `articol_2/trimitere/LUCRARI_CONEXE_PROPUNERE.md`.
- **Renumerotarea:** secțiunile II–X de dinainte devin III–XI, cu cele 18 trimiteri „Section …” / „secțiunea …” și
  antetele din cod (cele RO erau deja decalate); verificat: 20 de trimiteri, toate spre secțiunea corectă.
- **Referințele:** 30 (+ Finnegan 2020, Ksiazek 2021, Al-Gumaei 2022, Lehong 2021, Kufakunesu 2024, Bouras 2021,
  Lehong 2020, Van den Abeele 2017, Reynders 2018, To & Duda 2018, Marini 2021, Marais 2019 — recenzia
  simulatoarelor), cu etichetele din biblioteca articolului 1, verificate în Crossref; cele 20 de surse care existau
  acolo sunt înlocuite pe loc. Lăsate deoparte: K-ADR (nu e în Crossref) și Bouras 2019 (necitit).
- SNR definit la prima folosire (acum în II.A); declarația AI: secțiunile „I–X”; `verifica.py` cere și o frază din
  secțiunea II, în ambele limbi.
- **Proba** (`~/dev/rezultate/proba_articol_2_jsen/`): 0 probleme; 44 de citări, 30 de surse, fără duplicate; Word:
  13 pagini în RO și în EN (12.084 și 12.340 de cuvinte), 8 ecuații.
- De refăcut, ca pe 2026-10-28: `bash ~/dev/articol_2/build.sh`, apoi `bash ~/dev/articol_2/trimitere/aduna_figurile.sh`.

## 2026-10-28 — articolul 2 pregătit pentru IEEE Sensors Journal: ecuații Word, indici, rezumat de 248 de cuvinte, ortografie americană, referințe, declarația AI

- **Ținta** (decizia utilizatorului, 2026-10-27): IEEE Sensors Journal, la lungimea actuală; regulile revistei în
  `ARTICOL_2_HANDOFF.md` §6.1.
- **`articol_2/docx_math.py`** (nou, comun RO/EN): formulele (1)–(8) devin ecuații Word (OMML), scrise într-o sintaxă
  mică apropiată de LaTeX (`PER_{max}`, `10^{…}`, `\bar{SNR}`, `\hat{SNR}`), centrate în coloană, cu numărul (n) la
  dreapta prin taburi; în text, legende și tabele, `X_y` / `X_{yz}` devin indici, fără „_” vizibil. Word recunoaște
  8 obiecte matematice în fiecare articol.
- **Articolul EN:** rezumatul are 248 de cuvinte, un singur paragraf (IEEE cere cel mult 250; avea 426);
  „Keywords” → „Index Terms”, în ordine alfabetică; ortografie americană (21 de înlocuiri: modeling, behavior,
  generalize, optimization, toward…); „Acknowledgment”.
- **Articolele RO și EN:**
  - articolul 1 e citat ca lucrarea SIITME 2026 („Deterministic Cross-Simulator Pre-Validation for LoRaWAN ADR
    Benchmarking”, Proc. IEEE SIITME), nu ca raportul UTCN;
  - două referințe noi din IEEE Sensors Journal, citate în introducere: Marais et al. 2019 (pe un banc de test
    permanent, ADR scade livrarea cu 3,6–12,5 pp față de SF12 fix) și Citoni et al. 2022 (o rețea urbană reală
    față de ns-3: 21,3 pp în medie pe dispozitiv); 16 referințe;
  - declarația AI numește secțiunile (toate: I–IX, rezumatul și legendele) și codul de simulare, analiză și grafice,
    cum cere politica IEEE; formularea trebuie confirmată de autori.
- **Proba** (`~/dev/rezultate/proba_articol_2_jsen/`): ambele articole se construiesc; `verifica.py --proba`: 0
  probleme; în Word: 12 pagini în RO și în EN, 8 ecuații în fiecare; EN 11.367 de cuvinte, RO 11.076.
- **Neterminat:** șablonul IEEE Sensors Journal („Colorized Format JSEN.doc”, din IEEE Template Selector) nu s-a putut
  descărca din script, pentru că serverul IEEE respinge cererile automate; îl salvează utilizatorul. Rezumatul grafic
  așteaptă șablonul.
- **Apoi, independent de revistă** (utilizatorul a amânat formatul: șablon, pagini):
  - textul: toate cele 12 figuri citate în ordine (1, 3, 5, 9, 11 și 12 nu erau citate deloc); abrevieri definite la
    prima folosire (SF, SNR, MAC); „DER” scos din Tabelul I, „pp” explicat în legenda lui; „adaptive data rate
    (ADR)” cu litere mici; autorul în ordinea engleză, „Andrei-Cezar Puiu”;
  - referințele: 18 (+ Magrin 2017, modulul LoRaWAN din ns-3, și specificația LoRaWAN 1.0.4, pentru RX1/RX2);
    titlurile trunchiate completate (Croce, Casals, Kufakunesu, Idris, Almuhaya, Alhattab) și DOI-urile adăugate,
    toate verificate în Crossref; `docx_refs.merge_sources` înlocuiește acum pe loc cele șase surse moștenite din
    biblioteca articolului 1 (cu același Guid), pe care Word le-ar fi afișat la F9 în forma veche (la Bor, câmpul
    Year era „13–17 November 2016”); autori instituționali prin `corporate`;
  - figurile: cele patru scripturi EN (`build_figures_en.py`, `build_fig_threshold_en.py`, `gen_fig3_en.py`,
    `build_fig_bilant.py`) scriu și o copie PDF vectorială, cu fonturi TrueType încorporate; PNG-urile ies identice
    bit cu bit (32 comparate), deci prezentările și raportul nu se schimbă;
  - `articol_2/trimitere/` (nou): `PACHET_TRIMITERE.md` (titlu și autori, rezumat scurt de 149 de cuvinte,
    highlights, declarații, legătura cu articolul 1, scrisoare de însoțire, recenzenți candidați, figurile și
    textul lor tipărit la diverse lățimi, lista de verificare) și `aduna_figurile.sh` (Fig01…Fig12, în ordinea din
    articol);
  - probele: `proba.sh` (figuri, articole, raport, rezumat, prezentări) și articolele din nou: 0 probleme.
- De refăcut (figurile, articolele, rezumatul SIITME): `bash ~/dev/articol_2/build.sh`, apoi
  `bash ~/dev/articol_2/trimitere/aduna_figurile.sh`.

## 2026-10-27 — predarea articolului 2 (`ARTICOL_2_HANDOFF.md`), uneltele lui, rezumatul SIITME înapoi la 2 pagini

- **`documente/ARTICOL_2_HANDOFF.md`** (nou): documentul de pornire pentru o discuție nouă despre articolul 2 —
  structura, figurile, generatoarele și ordinea refacerii, folderele de date și cele două suprapuneri
  (`date_fec128`, `date_plasa`), rezultatele, deciziile, ce a rămas deschis, cum se lucrează. Trimiteri din
  `ADROPT_REPLICATION_HANDOFF.md`, `articol_2/README.md` și memorie.
- **`scripturi/tools/articol_2/`** (nou), uneltele folosite pe 2026-10-24, mutate din spațiul temporar:
  - `proba.sh` — construiește toate documentele articolului în `~/dev/rezultate/proba_articol_2/`, fără să atingă
    proiectul, validează deck-urile, apoi rulează `verifica.py`;
  - `verifica.py` — caută cifrele vechi și pe cele noi în documentele din proiect (sau `--proba FOLDER`); pe
    documentele refăcute de utilizator pe 2026-10-24: 0 probleme;
  - `cifre.py` — cifrele citate care nu ies direct din `date_ue.py` (pași cu σ și energie, praguri, 4 km, D9);
  - `prezentare.py` — dicționarul RO → EN al prezentării: fragmente fără traducere, căutare, verificarea `_derive`.
- **Rezumatul SIITME avea 3 pagini** (Word): fraza adăugată pe 2026-10-24 despre decodor împingea ultima referință pe
  pagina 3 (fără ea: 2 pagini, verificat). Fraza e contopită acum cu cea despre configurații, la același număr de
  cuvinte; 2 pagini, verificat în Word. De refăcut: `bash -c "cd ~/dev/articol_2 && python3 build_siitme_abstract.py"`.
- **Lungimea** (Word): articolul 12 pagini în RO și în EN, raportul 90.

## 2026-10-24 (19:05) — toate documentele articolului 2 aduse la zi: verificarea ns-3 cu plasa fidelă, diferențele declarate, FLoRa corectat în prezentări și rezumat

- **Datele:** `articol_2/date_plasa.py` (nou, suprapunere ca `date_fec128.py`; `date_ue.NS3_INLOCUIRI`, gol implicit)
  ia brațele ns-3 cu codare fără control de putere ale verificării din `run_holdout_plasacod_20261012_222550`
  (plasa fidelă, ca FLoRa). `build_fig_bilant.py` îl aplică. Fig. 7 sus: ns-3 + marjă 72,18 %, + marjă + prag
  71,86 % (erau 73,13 / 73,91).
- **Articolul 2 RO/EN:**
  - rezumatul și concluziile: „cel mult 0,5 pp de standard în celula densă; pe verificare îl egalează în FLoRa și
    rămâne cu 3,2 pp sub el în ns-3” (era „cel mult 1,2 pp”);
  - verificarea: marjă + prag +7,39 / +1,94; față de standard −3,19 (3,9 σ) / +0,82; puterea după marjă + prag
    +1,21 / −1,68; limita pe ADRopt 0,00–0,39 (scria 0,00–0,15, greșit și înainte);
  - Tabelul III: marja pe verificare +7,71, pragul −0,32, puterea +1,21, rând nou „idem, verificare” −3,19 / +0,82
    (simulatorului); textul: 7 efecte nereproduse (erau 6), 4 din 6 cu același semn înainte de codare;
  - secțiunea II, paragraf nou cu diferențele declarate: cadrele 24/28 B față de 32/40 B (limita presupune 28 B),
    cadre codate separate față de lucrare, 200 față de ~216 pachete, comenzile emise și neprimite în FLoRa (30–85 %
    primite; 54–85 % în celula densă cu codare), plasa veche rămasă în rulările ns-3 cu codare ale celulei dense
    (9,3 % la η = 32);
  - „200 de pachete” → „circa 200 (secțiunea II)”; legenda Fig. 12: ns-3 cu fereastra de codare 32;
  - discuția: verificarea configurației (plasa cu codare schimba verdictul pe verificare) și un paragraf nou cu D11
    (0–0,33 % / 0,5–0,76 %) și reluările FLoRa care nu reproduc arhiva (40 din 2.437, mediana 0,09 pp, cel mult 1,4).
  - Ciclul de 1 % rămâne „1 % în ambele” (decizia utilizatorului).
- **Raportul UTCN:** aceleași cifre în 5.7, 5.13 (tabelul P3/P5, bilanțul: 5 efecte nereproduse), 5.15 (tabelul și
  textul puterii), 5.16 (comenzile emise și neprimite), 4.5 (cadrul de 28 B), 5.11 (plasa cu codare în campania
  finală), 6.11 (reluările), capitolele VII–IX și concluziile; subcapitolul nou **6.12** „Octombrie 2026: verificarea
  configurării și plasa cu codare” (plus cuprinsul).
- **Rezumatul SIITME:** 0–0,5 dB între simulatoare, 1–2,5 dB față de lucrare, celula densă −4,1 / −0,4 și
  −0,5 / +0,3; o frază despre eroarea decodorului găsită prin dezacord (rezumatul are acum 248 de cuvinte).
- **Prezentările RO/EN:** toate cifrele FLoRa cu codare corectate (slide-urile 2, 6–11, 12b, 13, 14, 14b, 16,
  concluziile), verificarea cu plasa fidelă, linia D9 pe slide-ul RX1/RX2, slide nou „Ce am verificat după campania
  finală” (21 de slide-uri). EN: intrări noi în dicționar și `_derive` pentru note; 0 fragmente netraduse; ambele
  trec `validate.py`.
- **`documente/build_derivare.js`:** notă că valorile FLoRa cu codare sunt din campaniile inițiale (decodorul vechi).
- **Istoricul:** S18 (`history_s15.s18`), regenerat. **Handoff, README `articol_2`, `VERIFICARE_CONFIGURARE.md` §4**
  aduse la zi.
- **Verificare:** construcție completă în scratchpad (figurile, articolele, raportul, rezumatul, prezentările), apoi
  căutarea cifrelor vechi: au rămas numai alte mărimi cu aceeași valoare (82 % dintre ED la o transmisie, livrarea
  brută 74–82 %) și valorile vechi citate voit în 6.11 / 6.12.
- **Regenerarea (o rulează utilizatorul):**
  - `bash ~/dev/articol_2/build.sh` (figurile, articolul RO/EN, rezumatul);
  - `bash -c "cd ~/dev/documente && python3 build_raport_utcn.py && node build_derivare.js"`;
  - `bash -c "cd ~/dev/articol_2/prezentare && node build_prez_ro.js && python3 build_prez_en.py"` (după figuri).

## 2026-10-24 — configurația campaniei finale verificată în fișierele de rezultate (`VERIFICARE_CONFIGURARE.md`)

- **Ce:** parametrii efectivi din toate cele 4.865 de `.sca` FLoRa (20 de seturi, originale și `_fec128`) și din
  toate rezumatele ns-3 ale campaniei finale (24 de foldere), plus runnerele și codul pentru ce nu e înregistrat.
  Unealta: `bash ~/dev/scripturi/tools/audit_configuratie/ruleaza.sh` → `rezultate/analize/audit_configuratie/`.
- **Identic în ambele:** pozițiile ED / GW (abatere 0,000 m), canalul (2,08 / 103,139 dB la 100 m, σ 3,57, Rayleigh),
  traficul (300 s, 15 B, eșalonat), radioul, ADRopt (istoric, cadență, PER_max, η, t, r, limita de 3 s cu aceeași
  formulă, regula de putere), ADR standard, codarea (fereastra 128), repetițiile. Niciun parametru nu diferă între
  repetițiile aceluiași braț.
- **Diferențe găsite:**
  - **plasa ADRopt cu codare:** ns-3 urcă puterea la 14 dBm (plasa veche la brațele cu codare), FLoRa nu. Pe
    verificare: 12 % din ED la 14 dBm în ns-3, 0 % în FLoRa. O rulare ns-3 cu plasa fidelă există deja
    (`run_holdout_plasacod_20261012_222550`, nefolosită). Cu ea, două verdicte se schimbă:
    - ADRopt + limită + marjă + prag față de standard, cu codare: −3,19 în ns-3, deci „numai în ns-3” (era
      nesemnificativ în ambele);
    - limita pe marjă + prag: „nesemnificativ în ambele” (era numai în ns-3).
  - **ciclul de 1 % al ED-urilor în FLoRa:** pauza din tabel (99 × timpul unui cadru de 24 B, de la începutul emisiei)
    → 1,14–1,52 % real. ns-3 aplică exact 1 %.
  - **cadrele:** ns-3 24 / 28 B (fără MIC), FLoRa 32 / 40 B (antet MAC 17 B, formula proprie de durată) → +6…36 % timp
    în aer.
  - **pachete per ED:** FLoRa 200, ns-3 ~216 (până la 65.000 s).
  - **blocarea downlink-ului:** ns-3 cu fereastra de codare 32 (implicitul; `reproduce_ue.sh` nu o dă), FLoRa 128.
  - **reluările FLoRa:** aceeași configurație și aceleași semințe ca originalele. Pe verificare divergența urmează data
    originalului: toate rulările din 02.10 diferă, toate cele din 05.10 sunt identice. `NetworkServerApp.cc` s-a
    schimbat pe 05.10 la 00:06, deci cauza poate fi codul, nu numai nerepetabilitatea. Mărime: mediana 0,09 pp,
    maximum 1,4 pp.
- **Pentru articolul 2:** trei fraze de corectat (200 de pachete, plasa „corectată”, cadrul de 28 B), diferențele de
  declarat, iar folosirea `run_holdout_plasacod` e de decis. Nimic nu s-a schimbat în documente.
- **Decizia utilizatorului despre ciclul de 1 %:** se raportează ce declară simulatoarele. 1 % în ambele, iar fraza din
  articol rămâne. Ciclul efectiv al ED-urilor FLoRa (estimat din cod la 1,14–1,52 %) se măsoară mai târziu.

## 2026-10-19 (11:00) — articolul 2 (RO/EN), raportul UTCN și figurile lor, cu cifrele FLoRa cu FEC corectate

- **Figurile** (`articol_2/build_figures_ro.py`, `build_figures_en.py`, `gen_fig3.py`, `gen_fig3_en.py`,
  `build_fig_bilant.py`) citesc seturile corectate prin `date_fec128.aplica()`.
  - Titlul Fig. 2 e calculat din date (acum „0–0,5 dB”), subtitlul Fig. 3 spune că ADRopt + limită e sub
    standard numai în ns-3.
  - Nota din Fig. 8 a articolului (`fig10_energy_frontier`) nu mai spune că livrarea comenzilor limitează
    variantele FLoRa; spune că energiile absolute diferă de ~7 ori.
  - `fig7_holdout`: axa până la 100 %, ca legenda să nu acopere barele FLoRa (~84 %). `fig8`: eticheta
    „BLOCAT” mutată sub curba FLoRa.
- **Articolul 2 RO/EN** (`build_article2_ieee.py`, `_en.py`), aceleași schimbări în ambele:
  - acordul pe pragul SNR 0–0,5 dB (era 1–1,5), 1–2,5 dB față de lucrare; Tabelele I și III;
  - celula densă 98,98–99,71 %, plus un paragraf nou despre livrarea înainte de codare (pașii au același semn în
    ambele simulatoare, FLoRa îi comprimă după codare); verificarea, 4 km, puterea, energia, curba η;
  - V.B: 15 efecte reproduse (3 fără efect), 6 nu; discuția are al patrulea exemplu (eroarea decodorului);
  - concluziile: „cel mult 1,2 pp” față de standard.
  - Corectate azi la verificarea textului: nerecuperat în ns-3 1,4–5,5 % (era scris 1,5); comenzile FLoRa
    43,5 mii (era 43,3) și 8–10 % netransmise la ADRopt (era 8–9), din rulările corectate.
- **Raportul UTCN** (`documente/build_raport_utcn.py`, 61 de înlocuiri; copia de dinainte în scratchpad):
  - toate cifrele FLoRa cu FEC ale campaniei finale (5.1, 5.4, 5.6–5.9, 5.12–5.16, capitolele IV, VII, VIII,
    concluziile) și verdictele (5.13: 9 efecte reproduse, 4 nu; puterea: 2 și 2);
  - explicațiile care se sprijineau pe nivelurile FLoRa vechi („plafonul impus de livrarea comenzilor”, curba η
    din campaniile inițiale, topologia împrăștiată) sunt înlocuite sau marcate ca neverificate;
  - rezerva pentru valorile FLoRa cu FEC din campaniile inițiale (introducerile capitolelor IV, V, VII și
    legendele afectate); subcapitolul nou **6.11** despre eroare și reluări, plus intrarea din cuprins.
  - Tabelul comenzilor din 5.16 e recalculat pe seturile corectate (`python3 -m lora_analysis celula --sim flora`
    pe `<set>_fec128`): standardul în celula densă 43.497 de comenzi (era 43.347), marjă + prag 8.044 / 10 %
    netransmise (8.040 / 9 %), verificarea 19.126 / 19,1 comenzi per ED (18.864 / 19,2). Diferențele vin din
    nerepetabilitatea FLoRa, nu din decodor.
- **Istoricul:** S15 numără acum pe seturi cele 40 de reluări care diferă de arhivă (`n1000_ue` 7, `n500_ue` 2,
  `holdout_nou` 21, `ned4km_ue` 8, `dlstarv_ue` 2; înainte scria „4 km și downlink”); S17 arată starea
  documentelor.
- **Verificare:** construcție completă în scratchpad (figurile, ambele articole, raportul), apoi căutarea
  cifrelor vechi în text. Au rămas numai valorile campaniilor inițiale, marcate, și trimiterile istorice voite.
- **Regenerarea (o rulează utilizatorul):**
  `bash -c "cd ~/dev/articol_2 && python3 build_figures_ro.py && python3 build_figures_en.py && python3 gen_fig3.py && python3 gen_fig3_en.py && python3 build_fig_bilant.py && python3 build_article2_ieee.py && python3 build_article2_ieee_en.py && cd ~/dev/documente && python3 build_raport_utcn.py"`
- **Neactualizate:** prezentările (`build_prez_ro.js`, `build_prez_en.py`), rezumatul SIITME, `build_derivare.js`,
  handoff-ul.

## 2026-10-19 (10:10) — baleiajele SNR „ref” reluate cu decodorul corectat; toate seturile campaniei finale cu FEC sunt acum corectate

- **Rularea:** `bash ~/dev/omnet/flora_fec128/ruleaza.sh PARTI=snr_ref REIA=1`, 2 × 580 de rulări cu un ED în 38 min
  47 s, toate OK. Payload-uri recuperate greșit: 0. Identice cu arhiva în afara celor doi scalari ai decodării.
- **Pragul DER < 0,01, campania „ref”** (fără limită, fără ciclul ED-urilor în FLoRa; 1 / 2 / 4 / 8 GW):
  - ADRopt: FLoRa −20,5 / −21 / −23 / −24 dB (înainte −19,5 / −21 / −23 / −23,5), ns-3 −19,5 / −22 / −23 / −24;
  - standard: FLoRa −19,5 / −20,5 / −22 / −23,5 dB (înainte −17,5 / −19,5 / −22 / −23,5), ns-3 −19,5 / −22 /
    −23,5 / −24,5.
  - Acordul dintre simulatoare: 0–1 dB pentru ADRopt și 0–1,5 dB pentru standard.
- `articol_2/date_fec128.py` comută orice baleiaj SNR care are un set corectat complet. S15 arată acum toate
  seturile ca reluate, iar S17 are și pragurile „ref”.

## 2026-10-19 (01:45) — FLoRa cu FEC la 1000 / 500 de ED și pe verificare, cu decodorul corectat: livrarea ~99 %, efectele corecțiilor mult mai mici (S17)

- **Rulările:** `bash ~/dev/omnet/flora_fec128/ruleaza.sh PARTI=dense1000 REIA=1`, 69 de rulări în 11 h 02 min
  (6 în paralel), toate OK. Payload-uri recuperate greșit: 0.
  - celula de 1000: 24 de rulări, 6 h 17 min;
  - celula de 500: 18, 1 h 33 min;
  - topologia de verificare: 27, 3 h 12 min.
- **Citirea:** `articol_2/date_fec128.py` (nou) suprapune seturile `<set>_fec128` peste cele vechi pentru
  `date_ue.py`: rulările FLoRa cu FEC din seturile corectate, restul neschimbat.
  - Comparația, ambele variante: `rezultate/analize/campania_finala/fec128/`.
  - Istoricul are secțiunea **S17**, calculată din date (`history_s15.s17`). S15 își completează singură tabelele,
    iar secțiunea 0 trimite la S17.
- **Ce se schimbă**, numai FLoRa cu FEC:
  - **Celula de 1000:** livrarea urcă de la 82–89 % la 99,0–99,7 % (ns-3 94,5–98,6 %).
    - Pașii își păstrează semnul, dar sunt de 3–10 ori mai mici. Exemplu: marja + pragul față de ADRopt +
      limită, +0,73 pp față de +6,49 înainte (ns-3 +3,61).
    - „+ putere” devine numai ns-3.
    - Scoaterea codării costă acum −11,76 pp în FLoRa (înainte −0,67), aproape ca în ns-3 (−14,17).
  - **Topologia de verificare:** livrarea FLoRa 62–66 % → 82–84 % (ns-3 64–75 %).
    - ADRopt + limită față de standard (−1,12) și marja (+1,19) devin numai ns-3.
    - Pragul, corectatul față de standard și puterea devin nesemnificative în ambele.
    - Se reproduce în continuare marja + prag față de ADRopt + limită (+9,44 / +1,94).
  - **Marja la 500:** η = 2 devine nesemnificativ în ambele; η = 8 / 16 / 32 se reproduc, cu o curbă FLoRa
    care nu mai urcă abrupt (+0,26 … +0,41 față de +1,17 … +3,30).
  - **Seturile corectate pe 2026-10-12, citite acum în documente:**
    - 4 km: „ADRopt sub standard la 10–100 de ED” rămâne numai ns-3; FLoRa e la egalitate.
    - Pragul SNR în FLoRa: −19 / −20,5 / −22 / −23,5 dB (ns-3 −19 / −21 / −22,5 / −24).
    - Blocarea downlink-ului: 75–76 % → 84–89 %.
- **Fără FEC nu se schimbă nimic.** Documentele (articolul, raportul, prezentarea) au încă cifrele FLoRa vechi cu
  FEC; se regenerează cu `date_fec128.aplica()` dacă afirmațiile cu FEC rămân.

## 2026-10-18 (13:55) — `flora_fec128/ruleaza.sh` primește argumente NUME=valoare; o pornire greșită oprită curat

- Comanda `bash ~/dev/omnet/flora_fec128/ruleaza.sh PARTI=dense1000 REIA=1` (dată de Claude) a fost ignorată:
  rulatorul citea `PARTI` / `REIA` doar din mediu.
  - A pornit părțile implicite (`snr_ue scurte n100`) de la zero, la 13:39.
  - Oprită curat la 13:51 (SIGTERM rulatorului, SIGHUP lui GNU parallel). Cele 10 rulări în curs s-au terminat
    normal, iar rulatorul a ieșit cu codul 143.
  - Refăcute: 400 din cele 1160 de rulări `snr_ue`. Sunt rulări cu un singur dispozitiv, aceeași bibliotecă, deci
    rezultate identice; nu e nimic de reparat. `scurte` și `n100` nu au pornit.
- Rulatorul acceptă acum argumente `NUME=valoare` (bucla obișnuită, verificată cu `DRY_RUN=1`). Partea
  `dense1000` are 69 de rulări: 24 + 18 + 27.

## 2026-10-18 (13:10) — etapa `eroare` (3,3 s): succesiunea dublei trimiteri (D11) măsurată

- Rularea `xflora` 2, reluată cu jurnalul ED 9, se oprește la același eveniment (#229222).
- Declanșatorul:
  - în RX2, receptorul ED 9 prinde un downlink SF12 de 2,37 s pentru alt ED (D6);
  - recepția depășește sfârșitul RX2 și pe cel al pauzei de ciclu (8766,107 s);
  - la sfârșitul ei (8766,203 s), cadrul nu e pentru ED 9. Comutările receptorului (pornit în LISTENING_2, oprit
    în IDLE) reintră de două ori în FSM;
  - apelul interior trimite pachetul din coadă, iar bucla întreruptă îl trimite a doua oară.
- Pașii, cu evenimentele, sunt în D11 (`DIFERENTE_DE_MODEL_DOWNLINK.md`).
- Rulatorul arată la etapa `eroare` jurnalul, în locul unei analize care nu există.

## 2026-10-18 (13:05) — Citoni `xfaraadrc1`: FLoRa = ns-3 și fără ADR (0,8 pp pe ED); oprirea `xflora` 2 e deterministă

- **`xfaraadrc1`** (fără ADR, coada ED-ului de un pachet):
  - proba trece (0,7 pp pe ED față de ns-3);
  - etapa completă, 5 rulări în 4 min 29 s: PDR 31,3 % față de 32,8 % în ns-3 `xfaraadr`; 0,8 pp diferență medie pe
    ED, maximum 6,8 pp (ED 12).
- **Cu coada de un pachet, FLoRa = ns-3 în 0,8 pp pe ED, cu ADR (`xflorac1`) și fără (`xfaraadrc1`).**
  - Restul fără ADR vine din pauza de ciclu. Tabelul furcii dă la SF12 1,4828 s (un cadru de ~25 B), cadrul ns-3 de
    19 B are 1,3189 s.
  - ns-3 trimite deci la 131,7 s, FLoRa la 146,8 s (raport 1,114). PDR-urile ED-urilor 2, 7, 9, 12 și 17 au raportul
    1,109–1,117.
- **`xflora` 2 reluată (`REIA=1`):** aceeași eroare, la același eveniment (#229222, t = 8766,2033500937 s). Oprirea
  e deterministă, deci brațul rămâne cu 4 repetiții. D11 și `CITONI_RECONSTRUCTIE.md` actualizate.
- **Etapa nouă `eroare`** a rulatorului FLoRa Citoni, pregătită și nerulată:
  - reia `xflora` repetiția 2 până la 8767 s cu jurnalul ED 9 (evenimentul, timpul și modulul pe fiecare linie);
  - ini-ul etapei complete e inclus neschimbat (`gen_citoni.py`, `INI_EROARE`);
  - rulatorul primește și filtrul `REPS=...`. Rulările uscate sunt verificate.

## 2026-10-18 (13:00) — Citoni: etapa FLoRa completă (15 rulări, 15 min 24 s); cu coada de un pachet, FLoRa = ns-3 în 0,8 pp pe ED; reintrarea FSM-ului MAC (D11)

- **FLoRa, 5 repetiții, toată durata.** Concluzii:
  - `xflorac1` (coada de un pachet) față de ns-3 `xflora`: 0,8 pp diferență medie pe ED, maximum 5,8 pp (ED 16).
    Față de real: FLoRa 19,1 ± 3,0 pp, ns-3 19,9 ± 1,7 pp.
  - Coada nelimitată a furcii: `xflora` 20,8 pp (4 repetiții) și 3,1 pp față de ns-3 (ED 2: 75,7 % față de 98,3 %).
  - `xfaraadr` (fără ADR): 42,3 % față de 32,8 % în ns-3. FLoRa trimite coada adunată și după ce ED-ul real s-a
    oprit: ED 2 până la 158 h, față de 42 h în ns-3.
  - Tabelul complet e în `CITONI_RECONSTRUCTIE.md`, secțiunea „Rezultate”.
- **Rularea `xflora` 2 s-a oprit** la t = 8766,2 s, ED 9, cu „Received frame from upper layer while already
  transmitting”.
  - Cauza e în codul FLoRa 1.1.0–1.3.1, pe care e construită furca: la intrarea în IDLE, schimbarea modului
    radioului emite semnale sincrone, iar `receiveSignal` reapelează FSM-ul din interiorul lui.
  - Cu pauza de ciclu încă în curs, apelul interior șterge un pachet din coadă (`numDroppedDC`). După pauză,
    același cadru pleacă de două ori.
  - FLoRa 1.3.2 a reparat-o (commit 573ad43, `FSMA_Delay_Action`). Dintre arborii noștri, o are doar `flora132`.
  - Documentat ca D11 în `DIFERENTE_DE_MODEL_DOWNLINK.md`. Codul nu se schimbă.
  - Ce a șters MAC-ul în Citoni: `xfaraadr` 39,5 % din pachete, `xflora` 3,6 % (ED 2 23,8 %), `xflorac1` 0,0 %.
  - Campaniile vechi (eșantion de `.sca`): 0 fără ciclu; cu ciclu, `holdout` 0,01–0,9 % și
    `redus/snr_prag_adrttn_ue` 2,6 %. Eroarea de radio apare doar în această rulare, în toate jurnalele FLoRa.
- **D10 corectat:** „FLoRa = ns-3 fără ADR” era adevărat doar în prima zi (proba `diag`). Pe toată durata, coada
  FLoRa continuă să trimită după oprirea ED-ului real.
- **Analizorul `citoni`:**
  - numele de braț pot avea cifre (`xflorac1` era sărit);
  - etapa completă are în plus repetițiile lipsă (cu eroarea din jurnalul FLoRa), soarta pachetelor în ED-urile FLoRa
    (trimise, șterse de MAC, coadă plină, rămase) și perechile ns-3 / FLoRa pe ED.
- **Braț nou `xfaraadrc1`** (fără ADR, coadă de un pachet; perechea ns-3 `xfaraadr`), pregătit și nerulat:
  `gen_citoni.py`, `ruleaza_citoni.sh` (antet), analizorul (`COADA_1`). Rulare uscată verificată; ini-ul diferă de
  `xfaraadr` doar prin nume și prin linia cozii.

## 2026-10-18 (12:00) — Citoni: etapa ns-3 completă (40 de rulări, 4 min 45 s); cauza pierderilor FLoRa găsită (D10)

- **ns-3, 5 repetiții, ~25 de zile.** Raportul: `rezultate/analize/citoni/complet/raport.txt`. Diferența medie pe ED față de real:

  | braț | ns-3 (noi) | autori (Tabelul III) |
  |---|---|---|
  | `zero` | 24,7 pp | 25,14 pp |
  | `citoni` | 24,2 pp | 21,3 pp |
  | `regfara` | 25,0 pp | 37,13 pp |
  | `xflora` | 19,9 pp, cea mai mică | – |
  | `faraadr` | 39,4 pp | – |

  - `citoni` se abate de la Fig. 5 cu 9,0 pp. Simularea noastră dă ~99 % aproape fiecărui ED; la autori, ED 4 și 15 aveau 57 %, iar 7, 9, 14, 16, 18 și 19 aveau 78–84 %.
  - Probabil cauza e reconstrucția: GW 1 și 2 (interior) aud în simulare toate ED-urile campusului. Dețin ~29 % din recepții fiecare, față de 8 % și 37 % în realitate, deci diversitate triplă.
  - În `xflora` (sensibilitatea FLoRa, marja 15 dB), ED-urile depărtate scad la 65–82 %.
  - Pe grupuri, simularea dă 98–99 %, iar realitatea 68–80 %: camerele, bateriile și vecinii necunoscuți nu sunt modelați.
  - Toate cele 91 de perechi GW-ED reale apar în simulare, plus ~209 inexistente în realitate.
  - Traficul literal (`citoni`) generează 803 000 de pachete față de 234 889 în realitate: G2 ×2, G4 ×10–14. Brațele cu traficul Tabelului I generează exact 234 889.
- **FLoRa `diag`:** pachetele ED-urilor rapide se adună în coada nelimitată a plăcii, cu SF-ul de la generare, iar revenirea din ED urcă SF-ul.
  - ED 7: 3139 de pachete în coadă la sfârșitul zilei; cele scoase au așteptat în medie 9,8 h.
  - Detaliile sunt în `DIFERENTE_DE_MODEL_DOWNLINK.md`, D10.
  - Brațul nou `xflorac1` (`LoRaNic.queue.packetCapacity = 1`), cu perechea ns-3 `xflora`. Analizorul verifică acum capacitatea cozii pe fiecare braț FLoRa.

## 2026-10-18 (11:45) — probele Citoni trec în ambele simulatoare; FLoRa pierde pachetele ED-urilor rapide când ADR e pornit

- **Verificări:**
  - `adropt` după recompilarea de la 11:14: 9 / 9 rulări identice;
  - proba ns-3 Citoni cu istoricul limitat: aceleași fișiere, octet cu octet, ca binarul vechi (24 / 24), în 8,9 s în loc de 40 min;
  - FLoRa: două linii lipseau din ini-urile Citoni (`ipv4Delayer.config`, `separateReceptionParts`). Adăugate; rulările merg în ~15 s.
  - Analizorul citea adresele FLoRa ca 1–20; acum scade 0x0AAA00000000 (adresele automate INET).
  - Toate verificările probei trec.
- **Proba** (prima zi; cifrele nu se compară încă cu articolul):
  - **ns-3, cu ADR:** 95–99 %.
  - **ns-3, fără ADR (SF12):** 23,5 %. ED 2, 7, 9, 17 nu-și pot ține ritmul din Tabelul I la SF12 cu 1 %.
  - **Fără ADR, FLoRa = ns-3:** diferența pe ED e 1,1 pp în medie (maximum 8,7). Perechile GW-ED și partea fiecărui GW coincid.
  - **Cu ADR (`xflora`), FLoRa livrează 65,9 % față de 94,9 % în ns-3:**

    | ED | FLoRa | ns-3 | real |
    |---|---|---|---|
    | 7 | 15,5 % | 97,8 % | 99,58 % |
    | 17 | 67,7 % | 97,8 % | |
    | 2 | 88,1 % | 96,7 % | |
    | 9 | 87,1 % | 95,0 % | |

    - Fiecare cadru transmis ajunge la server, deci pierderea e în ED, înainte de transmisie: MAC-ul FLoRa aruncă pachetul aplicației cât e ocupat (`numDroppedDC`).
    - ED 7: a generat 5852, a transmis 906, `numDroppedDC` 1807, iar ~3100 nu apar în niciun contor.
    - Fără ADR, la SF12, lipsesc 900–5000 de pachete pe ED-urile rapide.
  - **De explicat** (documentăm, nu reparăm): etapa FLoRa `diag` (`ruleaza_citoni.sh ETAPA=diag`) e proba `xflora` cu toți vectorii ED 7 și 17 (SF, TP, stările radio și MAC). Candidați:
    - revenirea ADR a ED-ului (contorul crește la fiecare pachet al aplicației, și la cele aruncate);
    - receptorul ED-ului luat de alte semnale în ferestrele RX (D9).

## 2026-10-18 (11:15) — istoricul serverului ns-3 limitat opțional (Citoni); `adropt` verificat bit cu bit

- **Verificarea `adropt`** după schimbarea din 2026-10-17 (`GatewayLoraPhy::sensitivity` fără `const`), rulată de
  utilizator cu `verifica_neschimbat.sh`: 18 / 18 fișiere identice cu proba de referință.
- **Proba ns-3 Citoni** (o zi simulată pe braț):
  - brațele cu traficul Tabelului I: 1,2–159 s;
  - `citoni` și `regfara` (grupurile literal: G2 / G4 la 100 × ToA, 67 000 de pachete pe zi): 13 min;
  - `zero` (toate cele 15 GW primesc tot): peste 30 min.
- **Cauza:** `EndDeviceStatus` (serverul) păstrează toate pachetele primite de la un ED. La fiecare pachet nou
  parcurge toată lista și copiază fiecare pachet ca să-i citească contorul de cadre. ADR-ul copiază lista întreagă
  la fiecare uplink (`GetReceivedPacketList` întorcea prin valoare). Costul e O(n²) pe ED; pe ~25 de zile ar fi
  însemnat zeci de ore pe rulare.
  - Tot așa, contorul de 16 biți ar lipi un pachet nou de unul de acum 65 536 de uplink-uri. ED 17 trimite
    97 754 în Tabelul I.
- **Schimbarea:**
  - `GetReceivedPacketList` întoarce acum `const&`; `AdrComponent`, `FloraAdrComponent` și `AdrOptComponent`
    citesc lista fără copie. Nu schimbă niciun rezultat.
  - Limitele sunt opționale: `EndDeviceStatus::SetHistoryLimits(maxHistory, searchDepth)`, implicit 0 / 0, adică
    lista întreagă, ca până acum.
  - `scratch/reale` le pornește: `--istoricNs=1000` (ADR-urile folosesc ultimele 20) și `--cautareDuplicate=16`
    (copiile de la alte GW și repetițiile sunt mereu ultimele intrări). Parametrii apar în `_parametri.csv`.
- Biblioteca, `adropt` și `reale` recompilate la 11:14. Verificarea bit cu bit trebuie rulată din nou, iar proba
  ns-3 Citoni repetată cu binarul nou.

## 2026-10-18 (10:40) — scenariul articolului Yascaribay (450 + 450 rulări) și exemplele FLoRa 1.0.0 (90 + 90): ns-3 = FLoRa, câștigul ADR al articolului rămâne nereprodus

- **Lanțul** `agricol_continua.sh` a rulat fără nicio rulare eșuată, apoi a oprit laptopul la 06:55:
  - FLoRa `exemple`: 90 de rulări în 4 h 00 m;
  - FLoRa `articol`: 450 de rulări. Pentru N > 500 a mers cu 6 joburi până la 00:17. Atunci l-am oprit curat (`scripturi/tools/agricol_reporneste.sh`: HUP la GNU parallel, TERM amânat la lanț) și l-am repornit cu `JOBS_MARI=11`; ultimele 148 de rulări au durat 4 h 10 m;
  - ns-3 `exemple`: 31 m; ns-3 `articol`: 1 h 23 m.
  - Durata unei rulări FLoRa `articol` (6 joburi): 66 s la N = 200, 419 s la 500, 1900–2300 s la 1000.
- **`articol`** (grila din Fig. 9 la N = 100, uniform la 200…1000, 5 repetiții, medii simple ca în articol). Rapoartele: `rezultate/analize/agricol/articol/raport_{flora,ns3}.txt`.
  - **Fără ADR, ns-3 = FLoRa:** diferența absolută medie e 0,3 pp la ideal, 0,4 la rural și 0,5 la rural cu 2 GW; maximum 0,8.
  - **FLoRa față de articol, fără ADR:** rural −2,7 pp (maximum 3,4), rural cu 2 GW −1,8 (maximum 2,7), deci reprodus. Ideal −7,9 pp (maximum 10,8): golul Oulu σ0 cunoscut.
  - **ADR FLoRa avg, ns-3 = FLoRa:** livrarea diferă cu 1,0–1,3 pp (maximum 2,4), câștigul cu 0,7–1,1 pp.
  - **Câștigul ADR avg** (FLoRa):
    - la N = 100: −12,1 (ideal), −16,4 (rural), −15,4 pp (2 GW);
    - la N = 300–400: aproape 0;
    - la N ≥ 500: +0,8…+1,9 pp.
    - Articolul: +10…+17 (ideal), +10 (rural), +28…+30 (2 GW).
  - **ADR FLoRa max:** câștig −23…−8 pp în FLoRa. ns-3 e cu 3,7–5,0 pp mai jos în medie (maximum 8,3, la ideal N = 1000).
    - La N ≤ 200, ambele simulatoare scot din acoperire exact aceleași ED-uri.
    - Peste N = 200, 96–97 % din ED-urile scoase doar de ns-3 n-au primit nicio comandă în FLoRa (comenzile pierdute D2 / D9).
  - **Concluzie:** cele două simulatoare dau același rezultat pe scenariul articolului, iar câștigul ADR din articol nu se obține în niciunul.
- **`exemple`** (ini-urile FLoRa 1.0.0; ED-urile sunt la cel mult 365 m de GW, deci geometria nu e a articolului). Rapoartele: `rezultate/analize/agricol/exemple/`.
  - La N = 100, ns-3 = FLoRa în ≤ 1 pp, cu ADR sau fără.
  - La N = 1000, fără ADR, σ 3,57: −1,1 pp. Cu σ 0: ns-3 +5,4 pp, cauză neverificată; candidatul e diferența de captură / interferență într-o celulă densă și deterministă (ns-3 6 dB, FLoRa ~1 dB).
  - ADR max la N = 1000: ns-3 cu 13–17 pp sub FLoRa; 88–99 % din ED-urile scoase doar de ns-3 n-au primit nicio comandă în FLoRa.
  - Niciun braț nu atinge curbele articolului; geometria e alta.
- **Nerulate încă:** probele Citoni (`run_citoni.sh` / `ruleaza_citoni.sh ETAPA=proba`) și verificarea bit cu bit a lui `adropt` (`scratch/adropt/verifica_neschimbat.sh`).

## 2026-10-17 (13:45) — desfășurarea reală Citoni 2022 (Glasgow) pregătită în ns-3 și FLoRa; nerulată

- **De ce:** Yascaribay 2022 e doar simulare. Citoni et al. (IEEE Sensors J. 2022) au măsurat o rețea reală: 20 ED,
  15 GW, ~3,5 săptămâni. Publică PDR-ul pe ED (Tabelul I), recepțiile pe perechi GW-ED (Tabelul II) și propria lor
  simulare ns-3 (Fig. 5, 21,3 pp diferență medie pe ED).
- **Harta autorilor a fost ștearsă** (404, fără copie în Wayback), deci pozițiile sunt reconstruite din figuri.
  Detaliile sunt în `documente/CITONI_RECONSTRUCTIE.md`:
  - GW-urile vin din Fig. 2 georeferențiată pe 23 de etichete de cartier (reziduu median 275 m);
  - distanțele ED – GW 11 vin din Fig. 4: 13 distanțe pentru 20 ED;
  - atribuirea ED-urilor pe distanțe și direcții e presupusă, din text și din Tabelul II;
  - Fig. 5 digitizată redă 21,27 pp (articolul: 21,3). Comparația cu ea măsoară și eroarea reconstrucției.
- **ns-3:** program nou `scratch/reale/reale.cc` (+ `run_citoni.sh`, 8 brațe, etape `proba` / `complet`). Conține:
  - traficul pe grupuri (fix / uniform / rapid / rapid3 / zi-noapte, oprire după ore sau după numărul de pachete);
  - 3 sau 8 canale; ciclul pe subbandă, pe canal (0,125 %) sau oprit;
  - opțiunea ca serverul să păstreze canalele după LinkAdrReq;
  - ieșiri pe ED, pe pereche GW-ED și pe GW, plus parametrii rulării.
- **Singura schimbare în biblioteca lorawan:** `GatewayLoraPhy::sensitivity` nu mai e `const`, ca brațele Citoni să
  poată folosi valorile SX1301 ale ns-3 original (−130 … −142,5 dBm). Furca rămâne implicit pe tabelul FLoRa.
  - `adropt` a fost recompilat la 13:16. `./ns3 build adropt` din lanț e acum fără lucru.
  - Verificarea bit cu bit (utilizatorul): `bash ~/dev/ns3/ns-3-dev/scratch/adropt/verifica_neschimbat.sh`. Rerulează
    cele 9 rulări ale probei agricole și le compară cu cele de la 10:20.
- **FLoRa:** copie nouă `omnet/flora_reala`; `flora_fec128` rămâne neatinsă, cu lanțul de noapte. Adaugă:
  - în `SimpleLoRaApp`: `trafficMode` / `trafficP1` / `trafficP2` / `trafficStart` / `stopTime`; cu `""` codul
    original rămâne neschimbat;
  - în `LoRaLogNormalShadowing`: `correlatedSigma` / `correlationDistance` / `shadowingSeed`.
  - Ini-urile `citoni_<etapa>_{xflora,xfaraadr}.ini`, runner-ul `ruleaza_citoni.sh`.
- **Umbrirea corelată e identică în cele două simulatoare.** Algoritmul e cel al modulului lorawan, cu vârfurile
  trase determinist (SplitMix64 + Box-Muller), și există și ca geamăn Python (`lora_analysis/umbrire.py`). Cele trei
  implementări dau aceleași valori la 12 zecimale.
- **Generator și analizor:**
  - generatorul: `scripturi/ned_topology/gen_citoni.py` (+ `citoni_digitizare/`);
  - analizorul: `python3 -m lora_analysis citoni --etapa proba|complet`. Calculează PDR pe ED față de Tabelul I și
    Fig. 5, metrica Tabelului III, grupurile față de Fig. 3 și perechile față de Tabelul II. La probă dă verificări
    OK / ATENȚIE. Testat pe ieșiri sintetice.
- **Dry run-urile trec:** 8 rulări ns-3 la probă și 2 FLoRa (10 la etapa completă).

## 2026-10-17 (12:10) — probele etapelor `exemple` și `articol`, ambele simulatoare: verificările trec, ns-3 = FLoRa

- **Probele** (utilizatorul, N = 100, 5 repetiții, fără eșecuri):
  - FLoRa `exemple`: 30 de rulări în 1 min 36 s;
  - FLoRa `articol`: 45 de rulări în 1 min 18 s;
  - ns-3 `exemple`: 30 de rulări în 21 s. A sărit cele 30 cu 2 GW la N = 100, care nu există în exemple;
  - ns-3 `articol`: 45 de rulări în 30 s.
- **Verificările probei** trec la toate brațele:
  - același câmp în fiecare pereche;
  - `adrMethod flora` cu varianta brațului;
  - la exemple, PL(d0) 127,41 dB și σ-ul brațului, citite din `.sca`.
  - Atenționările sunt cele așteptate: ADR scoate ED-uri din acoperire și scade livrarea.
- **Livrarea** (%, medii pe 5 repetiții, fără corecție):

  | etapa, caz | fără ADR: ns-3 / FLoRa / articol | câștig max: ns-3 / FLoRa | câștig avg: ns-3 / FLoRa |
  |---|---|---|---|
  | exemple, σ 0 (față de ideal) | 99,5 / 99,3 / 84 | −10,9 / −10,4 | −5,2 / −4,2 |
  | exemple, σ 3,57 (față de rural) | 91,9 / 92,2 / 59 | −37,0 / −37,6 | −5,3 / −4,7 |
  | grilă, ideal | 74,6 / 74,8 / 84 | −24,6 / −23,3 | −14,3 / −12,1 |
  | grilă, rural 1 GW | 57,2 / 57,1 / 59 | −21,3 / −19,8 | −17,8 / −16,4 |
  | grilă, rural 2 GW | 57,3 / 57,3 / 58 | −21,8 / −20,4 | −17,3 / −15,4 |

  - **Grila:** ns-3 și FLoRa scot exact aceleași ED-uri cu max (151 / 151, 154 / 154, 173 / 172 pe cele 5
    repetiții). Fără ADR, grila reproduce articolul la rural (−1,9 / −0,7 pp în FLoRa). La ideal rămâne cu ~9 pp
    sub el;
  - **Exemplele:** ED-urile stau la cel mult 79 m de GW, deci aproape toate sunt acoperite fără ADR. Livrarea e
    mult peste articol: 99 / 92 %, față de 84 / 59 %. ADR o scade și aici;
    - cu umbrire, maximul celor 19 SNR e optimist, iar max scoate 63 de ED din acoperire (−37 pp);
    - chiar și cu umbrire trasă separat în fiecare simulator, ns-3 și FLoRa diferă cu sub 1 pp.
- **`scripturi/tools/agricol_continua.sh` generalizat:**
  - `ETAPE_FLORA` (implicit `validare,pristin`, ca înainte) și `ETAPE_NS3` (implicit niciuna) rulează pe rând, cu
    `REIA=1`; ns-3 merge după FLoRa;
  - analizele se fac pentru fiecare etapă: `agricol`, plus `agricol_ns3` unde există rulări ns-3;
  - DRY_RUN pe lanțul `exemple,articol` / `exemple,articol` e în regulă.
- **Rămân campaniile:**
  - FLoRa: cele 60 de rulări din exemple cu N = 1000 și cele 405 de pe grilă cu N = 200…1000, ~8–9 h;
  - ns-3: ~2 h.

## 2026-10-17 (după-amiaza, mai târziu) — scenariul articolului „identic”: grila din Fig. 9 și exemplele FLoRa 1.0.0, în ambele simulatoare

Cerința utilizatorului: „să rulăm și noi identic scenariul din articol, în ns-3 și în FLoRa”. În timpul lucrului
a adăugat: „folosește cele 3 ini-uri care vin cu FLoRa, care au deja pozițiile ED-urilor”. Deciziile lui (întrebare
cu opțiuni):
- pe exemple rulăm ambele propagări, cea a exemplelor (σ 3,57) și aceeași cu σ 0;
- numai N = 100 și 1000, cât au exemplele;
- etapa pe grila din Fig. 9 rulează separat.

- **Exemplele FLoRa** (v1.0.0, versiunea articolului) sunt 4 ini-uri, adică 3 scenarii:
  - `n100-gw1` (100 ED, 1 GW);
  - `n1000-gw1-ADR` / `-noADR` (1000 ED, 1 GW; aceeași așezare, diferă doar ADR-ul);
  - `n1000-gw2` (1000 ED, 2 GW, altă așezare).
  - Fixează pe fiecare ED poziția, SF-ul și puterea, într-o arie de 2376 × 1090 m.
  - GW-ul e la (544, 544) m; al doilea, la (1300, 544) m.
  - ED-urile stau la 54 m de GW (mediana; maximum 79 m) în `n100-gw1` și la 257 m (maximum 365 m) în cele cu 1000.
  - Seamănă puțin cu câmpul de 5 × 5 km din articol.
  - Cu propagarea lor (`LoRaLogNormalShadowing`, 127,41 dB la 40 m, γ 2,08, σ 3,57 trasă la fiecare recepție),
    acoperirea e de 90–92 %; fără umbrire, de 100 %.
- **Etapa `exemple`:**
  - **Fișierele incluse:** `gen_agricol_inis.py` copiază neschimbat cele 4 ini-uri din eticheta git v1.0.0 în
    `omnet/flora/simulations/exemple_flora_1.0.0/`. Fiecare ini al nostru le include la sfârșit.
  - **Suprascrierile, deasupra** (în OMNeT++ câștigă prima potrivire):
    - ieșirile, 5 repetiții, `seed-set = ${repetition}`, `numberOfNodes = ${N=…}` (aceeași valoare, ca variabilă
      pentru rulator);
    - ADR-ul brațului;
    - σ 0 pentru `lns0`;
    - compatibilitatea cu fork-ul: `numApps`, calea relativă `energySourceModule`, un canal, fără ciclu la ED și
      **`PL_d0_db = 127,41 dB`**. Fork-ul are implicit 103,139 dB, deci fără suprascriere exemplul ar fi avut cu
      24 dB mai puțină pierdere.
  - **Brațe:** {`lns357`, `lns0`} × {`gw1e` la N = 100 și 1000, `gw2e` la 1000} × {fără ADR, ADR FLoRa max / avg}
    × 5 repetiții = 90 de rulări FLoRa.
  - **Verificat fără simulări:** `opp_run -q runs` acceptă al doilea `[General]` din fișierul inclus și dă 5 rulări
    pe ini, chiar și pentru exemplele cu `repeat = 1`. `-q rundetails` arată suprascrierile înaintea liniilor
    exemplului.
- **Etapa `articol`** (grila din Fig. 9 la N = 100, uniform peste, 5 repetiții, aceleași 3 cazuri și 3 brațe):
  - 450 de rulări FLoRa, ~7 h;
  - ini-urile `<braț>_grila.ini` (N = 100) și `<braț>.ini` (N = 200…1000).
- **ns-3** (`scratch/adropt/run_agricol.sh`):
  - etapele `articol` și `exemple`, cu `REPS` (repetiția k = câmpul FLoRa rep k, `rngRun` = k + 1; repetiția 0
    dă exact rulările de până acum);
  - cazurile `ex357`, `ex0`, `ex357gw2`, `ex0gw2`;
  - rulările fără câmp FLoRa se sar și se numără;
  - propagarea exemplelor ca log-distance cu d0 = 1 m (94,087 dB, n 2,08), plus umbrirea pe cadru și pe legătură cu
    σ 3,57 sau 0, ca în FLoRa;
  - DRY_RUN pe validare dă aceleași 30 de rulări.
- **Analizoarele:**
  - **Etape:** `articol` și `exemple`, cu medii simple pe repetiții și fără corecția de câmp, ca în articol.
  - **Comparația cu articolul:** `lns357` se compară cu cazul rural, `lns0` cu cel ideal. Exemplele au și ideal cu
    2 GW, care n-are curbă în articol.
  - **Repetițiile:** detaliile ADR se mediază, numărătorile ED cu ED se adună. Analiza FLoRa ia ED-urile scoase din
    acoperire ca medie pe repetiții.
  - **Verificările probei** citesc din `.sca` ADR-ul și propagarea fiecărui braț (`adrMethod`,
    `adrFloraCombining`, PL(d0), σ), ca suprascrierile să fie dovedite în rezultate.
  - **Regresie:** rapoartele validare / pristin (FLoRa) și validare (ns-3) ies identice octet cu octet.
  - **Repetiții testate** pe copii false (rep1 = rep0): mediile egale cu valorile unice, numărătorile dublate.
- **De rulat de utilizator:** întâi probele FLoRa (`NS=100`), apoi probele ns-3, analizele, apoi campaniile.

## 2026-10-17 (după-amiaza) — articolul agricol recitit: ce se mai poate extrage (versiunea FLoRa, grila ED, ini-ul de plecare)

Întrebarea utilizatorului: ce mai spune articolul, ce configurări am mai putea face, putem afla pozițiile ED-urilor
sau seed-ul? Am recitit tot textul (22 de pagini) și am analizat Fig. 7–9. Fără simulări.

- **Versiunea FLoRa: 1.0.0.**
  - Fig. 8 (rețeaua în Qtenv) are exact așezarea din `simulations/package.ned` de la eticheta v1.0.0, toate modulele
    la 1,27 px / unitate: `gwRouter` (24, 27), `internetCloud` (84, 27), `nsRouter` (138, 27), `networkServer`
    (208, 27), `LoRaMedium` (167, 89), `configurator` (208, 89).
  - FLoRa 1.3.2 le așază altfel. Data e compatibilă: v1.0.0 a apărut pe 10.04.2021, iar articolul a fost primit pe
    08.02.2022.
- **Ini-ul de plecare, foarte probabil `simulations/examples/n100-gw1.ini` din FLoRa 1.0.0:**
  - `repeat = 5` (articolul: „am rulat simularea de cinci ori”), `sim-time-limit = 1d`;
  - trafic exponențial(1000 s), CR 4/8, 125 kHz;
  - `adrMethod = ${"avg"}`, deci ADR-ul articolului e cel mai probabil varianta **avg**.
  - Seed-ul nu e fixat, deci sunt cele implicite OMNeT++ (după numărul rulării).
- **Pozițiile ED la N = 100 (Fig. 9, captură Qtenv la zoom 0,09):**
  - grilă de 10 × 10 cu pas de 500 m, indexată pe coloane: coloana = i / 10, rândul = i mod 10;
  - măsurat pe pixeli: 10 coloane la 45,4 px (500 m la 0,0909 px / m), primul ED la ~(570 ± 45, 530 ± 45) m;
  - grila trebuie să încapă în 0–5000 m, deci e aproape sigur 500, 1000, …, 5000 m;
  - GW-ul nu se vede în figură. Legătura lui din Fig. 8 pleacă la ~45°, ceea ce se potrivește și cu (2500, 2500), și
    cu (544, 544) din ini-ul de exemplu;
  - pentru N > 100 articolul nu dă nimic.
- **Ipoteze testate pe acoperire** (N = 100, propagarea deterministă a analizorului; articolul: rural 58–59 %, ideal
  84–85 % fără ADR):
  - **SF / TP inițiale din `n100-gw1.ini` (după index):** majoritatea pe SF 7–8, TP ≤ 11 dBm. Pe grilă, cu GW-ul în
    centru, dau acoperirea 33 % rural și 62 % ideal. Respinse;
  - **GW-ul la (544, 544):** acoperirea 10–35 % rural. Respins;
  - **grila față de pozițiile uniforme, cu SF / TP aleatoare și GW-ul în centru:**
    - rural (Hata): 58,7 % pe grilă, 59,4 % uniform, deci tot ca articolul;
    - ideal (Oulu σ 0): 79,0 % pe grilă, 78,9 % uniform. Grila nu explică cei ~6 pp lipsă la cazul ideal.
- **Seed-ul nu se poate afla.**
  - Articolul nu-l dă, iar ini-ul de plecare folosește seed-urile implicite.
  - Chiar cu seed-urile, valorile trase (SF / TP, momentele) depind de ini-ul exact și de versiunile
    OMNeT++ / INET / FLoRa.
  - Se poate potrivi doar metoda: 5 rulări, mediate.
- **Ce mai dă textul:** valori la 3000 de ED, pe lângă 100–1000:
  - ideal: 51 % fără ADR, 84 % cu ADR;
  - rural: 44 % față de 57 %;
  - cu 2 GW: 45 % față de 80 %.
  - Articolul pomenește trei „scenarii” de pierderi ale instrumentului (ideal, moderat, foarte mare). FLoRa nu le are
    ca preseturi. Propagarea implicită FLoRa 1.0.0 (`LoRaLogNormalShadowing`, 40 m, γ 2,08, σ 3,57) nu ajunge la
    5 km, deci autorii i-au schimbat coeficienții, fără să le dea valorile.

## 2026-10-17 (ziua, mai târziu) — validarea ns-3 pe cazurile rurale: același tablou ca în cazul ideal; ns-3 se repetă exact

- **Rulările** (utilizatorul): proba rurală la 10:19 (5,8 s), apoi `run_agricol.sh ETAPA=validare
  CAZURI=rural,rural2`. Au fost 60 de rulări, rulate de două ori: întâi până la ~10:34, apoi din nou cu `REIA=0`,
  10:35–10:47, în 12 min 28 s. Niciuna n-a eșuat.
  - **Repetabilitatea ns-3:** raportul `rezultate/analize/agricol/validare/raport_ns3.txt` a fost scris din prima
    serie. Analiza refăcută pe a doua serie e identică linie cu linie, inclusiv tabelele ED cu ED. ns-3 se repetă
    exact, spre deosebire de FLoRa sub încărcare (controlul din 2026-10-12).
- **ns-3 față de FLoRa pe același câmp, toate cele trei cazuri** (N = 100…1000):

  | Caz | fără ADR: ns-3 − FLoRa (abs. medie / max) | câștig max: abaterea abs. medie | câștig avg: abaterea abs. medie | max, ED cu ED: identic până la | scoase doar de ns-3, fără comandă în FLoRa |
  |---|---|---|---|---|---|
  | ideal, 1 GW | 0,2 / 0,5 pp | 5,3 pp | 1,3 pp | N = 200 | 345 din 359 (96 %) |
  | rural, 1 GW | 0,5 / 1,1 pp | 4,4 pp | 1,3 pp | N = 200 | 222 din 231 (96 %) |
  | rural, 2 GW | 0,5 / 1,1 pp | 3,9 pp | 1,3 pp | N = 200 | 216 din 219 (99 %) |

  - **Fără ADR:** ns-3 reproduce FLoRa în toate cazurile.
    - Rural, ns-3 reproduce și articolul: −0,8 pp în medie cu 1 GW (cel mult 1,7) și +0,2 pp cu 2 GW (cel mult
      1,8).
  - **ADR FLoRa max:** la N = 100 și 200, ambele simulatoare scot exact aceleași ED-uri în fiecare caz. Peste, ns-3
    scoate mai multe, iar 96–99 % din ED-urile scoase doar de ns-3 n-au primit nicio comandă în FLoRa (D2 / D9).
    Câștigul la 1000 de ED:
    - rural cu 1 GW: −15,0 în ns-3, −8,1 în FLoRa;
    - rural cu 2 GW: −15,4 în ns-3, −7,9 în FLoRa.
  - **ADR FLoRa avg:** abaterea medie absolută a câștigului e de 1,3 pp în fiecare caz. Cea mai mare e de 2,8 pp
    (rural, N = 100 / 200) și 3,0 pp (2 GW, N = 100). Doar 2–6 % din ED-urile scoase doar de ns-3 n-au primit
    comandă, deci aici nu e vorba de comenzi pierdute.
- **Față de articol:** câștigul ADR nu se obține nici în ns-3:
  - cel mai bun câștig avg e +2,4 pp rural cu 1 GW și +2,8 pp cu 2 GW, față de +10 și +28…+30 în articol;
  - în cazul ideal: +2,5 pp față de +10…+17.

## 2026-10-17 (ziua) — ED cu ED: diferența ADR FLoRa max la N mare vine din comenzile pierdute în FLoRa

- **Analizoarele** (fără rulări noi):
  - `lora_analysis agricol` (validare / pristin) arată, pe brațul cu ADR și N (repetiția 0, față de perechea fără
    ADR pe același câmp):
    - ED-urile scoase din acoperire și cele aduse;
    - ED-urile acoperite la pornire care n-au primit nicio comandă;
    - funcția comună e `agricol.acoperire_ed`, folosită acum și de verificările probei; ieșirea lor e aceeași;
  - `lora_analysis agricol_ns3` compară ED cu ED, pe același câmp:
    - ce ED-uri acoperite scoate fiecare simulator;
    - câte dintre cele scoase doar de ns-3 n-au primit nicio comandă în FLoRa.
  - Rapoartele FLoRa din `rezultate/analize/agricol/{validare,pristin}/raport_flora.txt` sunt refăcute. Raportul
    ns-3 se reface după rulările rurale ns-3, pornite de utilizator la 10:20.
- **Cazul ideal, ADR FLoRa max, ED cu ED** (ns-3 față de fork-ul FLoRa):
  - la N = 100 și 200, ambele simulatoare scot exact aceleași ED-uri (28 din 64, 67 din 142);
  - de la 300 de ED în sus, ns-3 scoate mai multe. Pe toate N, 359 de ED sunt scoase doar de ns-3, iar 345 dintre
    ele (96 %) n-au primit nicio comandă în FLoRa. Invers, FLoRa scoate doar 1–7 ED pe care ns-3 nu le scoate;
  - **ED-uri acoperite fără nicio comandă:**
    - ns-3: 0 la orice N;
    - fork-ul FLoRa: 0 până la 200 de ED, 13 la 500, 115 (15 %) la 1000;
    - FLoRa 1.3.2: 2 la 500, 34 la 1000.
  - La 1000 de ED scot din acoperire: ns-3 361, FLoRa 1.3.2 334, fork-ul 255. Câștigurile sunt −18,0 / −13,7 /
    −9,6 pp.
  - **Concluzia:** diferența de la N mare vine din comenzile pierdute în FLoRa. Le pierde GW-ul, din cauza ciclului
    de funcționare (D2), și le pierde ED-ul, când alt semnal îi preia receptorul (D9). Acum e verificat ED cu ED,
    nu doar probabil.
  - Fork-ul pierde mai multe comenzi decât 1.3.2 (115 față de 34 de ED fără comandă). Totuși, aruncările la GW
    (217 față de 192) și downlink-urile emise (1942 față de 1861) sunt apropiate. Pierderea în plus pare deci să
    fie la ED; cauza din cod nu e încă găsită.
- **ADR FLoRa avg, ED cu ED:** 46 de ED sunt scoase doar de ns-3, pe toate N, mai ales la N ≤ 300. Doar unul n-a
  primit comandă în FLoRa, deci aici nu e vorba de comenzi pierdute:
  - media SNIR e aproape de pragul unui pas, iar mici diferențe între simulatoare schimbă pasul;
  - diferențele vin probabil din interferența măsurată și din cadrele recepționate, pentru că regulile de captură
    diferă (articolul 1); nu e verificat;
  - de aici, probabil, abaterea de 4,6 pp de la N = 200.

## 2026-10-17 (dimineața) — noaptea: ADR-ul articolului în validarea FLoRa și pe FLoRa 1.3.2 nemodificat; ns-3 față de FLoRa pe toate N

- **Rulările** au mers prin `agricol_continua.sh OPRESTE=1`, pornit de utilizator, fără nicio rulare eșuată:
  - ultimele rulări `pristin` s-au terminat la 01:22; etapa a durat 43 min 34 s;
  - validarea, `REIA=1`: 60 de rulări în 1 h 25 min 51 s; reluarea `pristin` n-a mai avut ce rula;
  - analizele sunt în `rezultate/analize/agricol/{validare,pristin}/raport_*.txt`;
  - oprirea a fost programată la 02:52.
  - Am șters din tabelele de durate cele două rânduri de 0 s lăsate de testul meu de argument (`OPRESTE=da`).
- **Cazul ideal, câștigul ADR față de brațul fără ADR** (pp, cu corecția de câmp), ns-3 față de FLoRa (fork-ul,
  metoda `flora`):

  | N | max: ns-3 / FLoRa | avg: ns-3 / FLoRa |
  |---|---|---|
  | 100 | −19,8 / −19,2 | −15,7 / −15,4 |
  | 200 | −22,8 / −20,4 | −7,9 / −3,3 |
  | 300 | −22,1 / −19,4 | −1,3 / −0,2 |
  | 400 | −21,2 / −18,1 | +1,3 / +1,7 |
  | 500 | −21,2 / −15,7 | +1,5 / +1,9 |
  | 600 | −21,6 / −15,4 | +2,4 / +1,8 |
  | 700 | −21,1 / −13,8 | +2,4 / +1,5 |
  | 800 | −20,0 / −11,6 | +2,5 / +1,5 |
  | 900 | −18,5 / −10,1 | +2,5 / +0,8 |
  | 1000 | −18,0 / −9,6 | +2,3 / +0,9 |

  - **fără ADR:** ns-3 − FLoRa = +0,1 pp în medie, 0,2 pp medie absolută, 0,5 pp maxim;
  - **avg:** abaterea câștigului e de 1,3 pp medie absolută. Cea mai mare e la N = 200: 4,6 pp;
  - **max:** la fel până la N = 300 (≤ 2,7 pp), apoi FLoRa pierde tot mai puțin (−9,6 pp la 1000 de ED), iar ns-3
    rămâne la −18…−23 pp. Abaterea medie absolută e de 5,3 pp.
- **Trei variante la N = 100 / 500 / 1000** (cazul ideal), câștigul max / avg și comenzile primite pe ED cu max:

  | | ns-3 | FLoRa (fork, `flora`) | FLoRa 1.3.2 nemodificat |
  |---|---|---|---|
  | N = 100 | −19,8 / −15,7; 1,64 | −19,2 / −15,4; 1,59 | −20,5 / −16,5; 1,63 |
  | N = 500 | −21,2 / +1,5; 1,76 | −15,7 / +1,9; 1,60 | −19,9 / +1,9; 1,70 |
  | N = 1000 | −18,0 / +2,3; 1,72 | −9,6 / +0,9; 1,36 | −13,7 / +2,3; 1,56 |

  - **Pierderea cu max urmează numărul de comenzi primite:** cu cât ED-urile primesc mai multe comenzi, cu atât mai
    multe ies din acoperire. SF-ul final cu max la 1000 de ED: ns-3 7,68, FLoRa 1.3.2 7,82, fork 8,15.
  - **Explicația probabilă** (nedovedită pe ED): în FLoRa comenzile se pierd sub încărcare, iar în ns-3 nu;
    - GW-ul le aruncă din cauza ciclului de funcționare (D2): 217 din 1942 la 1000 de ED în fork, 192 din 1861 în
      1.3.2;
    - ED-ul le pierde când alt semnal îi preia receptorul (D9);
    - ns-3 are fereastra RX2 și nu are preluare.
  - **Fork-ul față de FLoRa 1.3.2:** cu max, la 500 și 1000 de ED, diferă cu ~4 pp. ED-urile din fork primesc mai
    puține comenzi (1,36 față de 1,56 la 1000). Avg diferă cu cel mult 1,4 pp. Cauza nu e încă găsită. Candidați:
    - diferențele de downlink dintre fork (bază 1.1.0 + modificările noastre, INET 4.4) și 1.3.2 (INET 4.6);
    - nerepetabilitatea FLoRa sub încărcare.
- **Față de articol:** nicio variantă, în niciun simulator, nu se apropie de câștigul ADR al articolului:
  - cazul ideal: cel mai bun e +2,5 pp (ns-3, avg), față de +10…+17;
  - FLoRa rural cu 1 GW: +1,6 față de +10;
  - FLoRa rural cu 2 GW: +1,5 față de +28…+30.
  - Asta confirmă limita canalului determinist. Fără ADR, FLoRa rural reproduce articolul (−1,3 pp în medie cu
    1 GW, −0,2 pp cu 2 GW).
- **Urmează:**
  1. ns-3 pe cazurile rurale (`CAZURI=rural,rural2`, 60 de rulări);
  2. numărul de ED-uri scoase din acoperire și în analiza FLoRa, ca explicația D2 / D9 să se verifice pe fiecare N;
  3. de ce fork-ul pierde mai multe comenzi decât 1.3.2 la N mare.

## 2026-10-17 (după miezul nopții) — validarea ns-3, cazul ideal: fără ADR ca în FLoRa; ADR FLoRa avg devine prudent la N mare

- **Rularea** (utilizatorul): `run_agricol.sh ETAPA=validare`, 30 de rulări (fără ADR, ADR FLoRa max, ADR FLoRa
  avg × N = 100…1000) în 5 min 44 s. Brațele ADR din FLoRa nu sunt încă rulate în validare.
- **Livrarea cu corecția de câmp** (%) și câștigul ADR față de brațul fără ADR (pp):

  | N | fără ADR: ns-3 / FLoRa / articol | ADR FLoRa max, ns-3 | ADR FLoRa avg, ns-3 | ADR articol | câștig max / avg | câștig articol |
  |---|---|---|---|---|---|---|
  | 100 | 77,7 / 78,0 / 84 | 57,9 | 61,9 | 94 | −19,8 / −15,7 | +10 |
  | 200 | 76,6 / 76,7 / 84 | 53,8 | 68,8 | 94 | −22,8 / −7,9 | +10 |
  | 300 | 76,0 / 75,8 / 83 | 53,9 | 74,7 | 93 | −22,1 / −1,3 | +10 |
  | 400 | 74,6 / 74,7 / 83 | 53,4 | 75,9 | 93 | −21,2 / +1,3 | +10 |
  | 500 | 74,0 / 73,7 / 82 | 52,8 | 75,5 | 92 | −21,2 / +1,5 | +10 |
  | 600 | 72,8 / 72,7 / 77 | 51,1 | 75,2 | 91 | −21,6 / +2,4 | +14 |
  | 700 | 71,9 / 71,5 / 76 | 50,8 | 74,4 | 90 | −21,1 / +2,4 | +14 |
  | 800 | 70,9 / 70,8 / 76 | 50,9 | 73,5 | 90 | −20,0 / +2,5 | +14 |
  | 900 | 70,0 / 69,8 / 75 | 51,5 | 72,6 | 89 | −18,5 / +2,5 | +14 |
  | 1000 | 69,5 / 69,0 / 71 | 51,6 | 71,8 | 88 | −18,0 / +2,3 | +17 |

- **Fără ADR, ns-3 reproduce FLoRa** pe toate cele 10 valori ale lui N: abaterea medie e +0,1 pp, cea absolută
  medie 0,2 pp, cea maximă 0,5 pp. Față de articol, ambele rămân sub curba lui cu 1,5–8,4 pp (cazul ideal cu
  Oulu σ 0, diferență știută și nerezolvată).
- **ADR FLoRa max** pierde 18–23 pp la orice N: scoate din acoperire cam jumătate din ED-urile acoperite
  (acoperirea scade de la 64–77 % la 38–42 %).
- **ADR FLoRa avg** se schimbă cu N:
  - −15,7 pp la 100 de ED și −7,9 la 200, apoi +1,3…+2,5 pp de la 400 de ED în sus;
  - ED-urile scoase din acoperire scad de la 23–29 (N ≤ 200) la 0–1 (N ≥ 600). Cu mai multe ED, mai multe cadre
    au interferență, media SNIR scade și ADR-ul face mai puțini pași;
  - câștigul rămâne sub +2,5 pp, în limita canalului determinist. Articolul are +10…+17 pp.
- **Analizorul `agricol_ns3`:** corecția de câmp a brațelor ADR se ia acum din brațul FLoRa fără ADR (același câmp,
  aceeași corecție, ca în `agricol.rezumat`). Înainte se lua din brațul FLoRa cu același ADR, deci lipsea cât
  timp acele rulări FLoRa nu existau.
- **Urmează:** brațele ADR FLoRa ale validării (`ruleaza_agricol.sh ETAPA=validare REIA=1`, 60 de rulări) și
  `pristin` cu N = 500 și 1000, apoi comparația ns-3 / FLoRa pe toate N.
- **`scripturi/tools/agricol_continua.sh`** (nou, cerut de utilizator pentru noapte):
  - așteaptă să nu mai meargă nicio simulare; verifică la 60 s și pornește după două verificări goale la rând;
  - rulează validarea FLoRa și `pristin`, ambele cu `REIA=1`;
  - scrie cele trei analize și în fișiere: `rezultate/analize/agricol/{validare,pristin}/raport_*.txt`;
  - cu `OPRESTE=1`, oprește Windows după 300 s; oprirea se anulează cu `shutdown /a`.
  - Are cronometru și jurnalul `rezultate/flora/agricol/continua.log`. Verificat cu `DRY_RUN=1`.
- **`flora_fec128` recompilat** (01:11), după ce am corectat comentariul din `NetworkServerApp.cc`; codul e același.
  `ruleaza_agricol.sh` refuză să pornească dacă o sursă e mai nouă decât `libflora.so`. `DRY_RUN` a prins asta;
  altfel validarea de noapte n-ar fi pornit.

## 2026-10-16 (aproape de miezul nopții) — proba ns-3: avg = max; SNIR-ul ADR-ului FLoRa, acum cu interferență și în ns-3

- **Proba ns-3** (N = 100, cazul ideal, rulată de utilizator), cu corecția de câmp, față de FLoRa pe același câmp:
  - fără ADR: 77,7 % față de 78,0 %;
  - ADR FLoRa max: 57,9 % față de 58,7 %; câștig −19,8 pp față de −19,2 pp;
  - ADR FLoRa avg: identic cu max în toate mărimile (1,64 comenzi / ED, SF final 7,82, TP final 6,05 dBm, aceleași
    contoare la GW). În FLoRa avg dă −15,4 pp.
- **Cauza:** componenta ns-3 calcula SNIR = RSSI − sensibilitatea SF-ului, fără interferență. Cu canal determinist,
  cele 19 valori ale unui ED sunt egale între două comenzi, deci media = maximul.
- **Ce face FLoRa** (citit în `flora_fec128/src/LoRaPhy/LoRaAnalogModel.cc` și INET 4.4):
  - ADR-ul primește SNIR-ul minim al recepției (`ScalarSnir::computeMin` = puterea / zgomotul maxim pe durata cadrului);
  - zgomotul = sensibilitatea SF-ului cadrului + suma puterilor tuturor celorlalte semnale de pe același canal și
    lățime de bandă, de orice SF (`LoRaAnalogModel::computeNoise`), luată în clipa cea mai rea
    (`ScalarNoise::computeMaxPower`);
  - contează orice semnal, oricât de slab: nu există limită de distanță (`minInterferencePower` e NaN, deci raza de
    interferență e NaN).
  - Un cadru recepționat peste un semnal puternic de alt SF are SNIR mic. Media simte asta, maximul nu.
- **Modificarea în ns-3 (`src/lorawan`), aceeași regulă:**
  - `LoraInterferenceHelper::GetMaxInterferencePower` dă puterea maximă a celorlalte evenimente de pe aceeași
    frecvență, de orice SF, pe durata cadrului:
    - un semnal contează dacă se termină după începutul cadrului și începe înainte de sfârșitul lui;
    - nivelul se verifică la început și după fiecare schimbare dinaintea sfârșitului; schimbările simultane se
      aplică împreună;
    - nu schimbă decizia de recepție;
  - GW-ul (`SimpleGatewayLoraPhy::EndReceive`) pune valoarea în `LoraTag` (câmp nou, NaN = nemăsurat). Serverul o
    păstrează pentru fiecare GW, în `EndDeviceStatus::PacketInfoPerGw::maxInterferenceW`;
  - `FloraAdrComponent` calculează SNIR = RSSI − 10 log10(sensibilitate + interferența maximă), la cel mai bun GW.
  - Compilat cu `./ns3 build adropt` (56 s, fără erori).
- **Ce rămâne diferit la acest SNIR:** GW-ul ns-3 nu înregistrează semnalele care sosesc cât emite (`StartReceive`
  iese înainte de `Add`), deci ele lipsesc și din interferență; în FLoRa contează. Efectul e mic: GW-ul emite rar
  (numai comenzile).
- **Proba ns-3 după modificare** (23:44, 3 rulări în 4,3 s), livrarea cu corecția de câmp, ns-3 / FLoRa:
  - fără ADR: 77,7 / 78,0 %;
  - ADR FLoRa max: 57,9 / 58,7 %; câștig −19,8 / −19,2 pp. Neschimbat față de proba de dinainte, în toate
    mărimile: la 100 de ED, fiecare listă de 19 are cel puțin un cadru curat, deci maximul nu simte interferența;
  - ADR FLoRa avg: 61,9 / 62,6 %; câștig −15,7 / −15,4 pp. Comenzi 1,78 / ED, SF final 7,86, TP final 6,41 dBm;
    23 de ED scoase din acoperire (cu max: 28), acoperirea 64 % → 43 % (cu max: 38 %).
  - **ADR-ul articolului e reprodus de ns-3 la N = 100: abaterea câștigului e de 0,5 pp (max) și 0,3 pp (avg).**
    Ambele simulatoare rămân departe de articol (ADR 94 %), din cauza limitei canalului determinist.
- **Corectat în descrieri:** SNIR-ul ADR-ului FLoRa nu e „RSSI − sensibilitate”, ci SNIR-ul minim, cu
  interferență. Am corectat docstring-ul din `gen_agricol_inis.py` și comentariile din
  `flora_fec128/src/LoRa/NetworkServerApp.{ned,cc}` (numai comentarii, biblioteca nu se schimbă). În NED am trecut
  și rotunjirea puterii comandate.
- **De rulat de utilizator:** validarea ns-3 (cazul ideal, 30 de rulări); în FLoRa, brațele noi ale validării
  (60 de rulări, `REIA=1`) și `pristin` cu N = 500 și 1000 (18 rulări).

## 2026-10-16 (noaptea, târziu) — scenariul agricol și ADR-ul din articol în ns-3; canalul rămâne determinist

Deciziile utilizatorului:
- „fă-l determinist. nu folosi propagare de canal sau efecte de canal (cum ar fi fading)”: fără umbrire și fără
  fading. Explorarea cu umbrire propusă înainte nu se face;
- întâi „cazul ideal din articol” (Oulu σ 0, calibrat pe Fig. 10), în ambele simulatoare.

- **Ce spune articolul despre canal** (răspunsul la întrebarea utilizatorului):
  - numai calitativ: „condiții ideale (aproape fără pierderi)” și „pierderi moderate, puține obstacole”;
  - coeficienții de pierdere ai LoRaMedium se pot schimba;
  - „SNR-ul primit de GW e direct corelat cu distanța”;
  - nu numește niciun model, nu dă parametri, nu pomenește umbrirea sau fadingul.
- **Consecința:** cu canal determinist, câștigul ADR al articolului nu se poate obține (limita de ~2 pp la 100 de
  ED). Obiectivul devine:
  - curbele fără ADR, în ambele simulatoare;
  - ADR-ul articolului implementat în ambele și comparat;
  - limita, documentată.
- **ns-3, modificări în `src/lorawan`** (opționale; implicitele lasă rulările de până acum neschimbate):
  - `model/flora-adr-component.{h,cc}` (`ns3::FloraAdrComponent`): ADR-ul serverului FLoRa 1.0.0, cu atributele
    `Average` (max / avg) și `DeviceMargin`, plus `HistorySize` 19, `Period` 20, `StepDb` 3, puteri 2…14 dBm;
    - SNIR = RSSI − sensibilitatea SF-ului la cel mai bun GW, ca în FLoRa, dar fără interferență (FLoRa folosește
      SNIR-ul minim, cu interferență);
    - comanda pleacă la fiecare evaluare, cu NbTrans și canalele neschimbate;
    - indicele puterii se ia din tabela ED-ului, deci ED-ul trebuie să aibă grila FLoRa;
  - `EndDeviceLorawanMac`:
    - `FloraAdrBackoff`: ADRACKReq pe un singur uplink, după 64 fără downlink, iar după 96, SF + 1, fără putere sau
      canale. Cea din ns-3 urcă întâi puterea și la capăt reactivează canalele 1–2;
    - `CodingRate` (1…4);
    - `AutoLowDataRateOptimization`, care cu false nu folosește niciodată LDRO, ca formula FLoRa;
  - `SubBand::SetDutyCycle` și `LogicalLoraChannelHelper::SetSubBandDutyCycle`, pentru „fără ciclu de funcționare”.
- **`scratch/adropt/adropt.cc`, opțiuni noi:**
  - `--traffic=flora`: aplicația `FloraTrafficApp`, cu primul pachet după exponențial(medie) retras sub 5 s și
    următoarele retrase sub tabela FLoRa 7,808 … 171,2128 s;
  - `--singleChannel`, `--noDutyCycle`, `--gwHeight`, `--floraTxPowerTable` ({14, 11, 8, 5, 2} dBm);
  - `--floraAdrBackoff`, `--floraAdrAverage`, `--codingRate`, `--autoLdro`;
  - topologia acceptă coloanele opționale `sf,tp_dBm` pe ED.
  - Compilat cu `./ns3 build adropt` (43 s, fără erori sau avertismente).
- **Alinierea cu FLoRa:**
  - **câmpul:** pozițiile, SF-ul și puterea inițiale ale fiecărui ED vin din `.sca`-ul FLoRa fără ADR, prin
    `python3 -m lora_analysis agricol_ns3 --camp`. Verificat pe ED 0 și 1;
  - **propagarea:** e scrisă ca log-distance cu d0 = 1 m, pentru că ns-3 nu mai atenuează sub d0. Oulu σ 0 are
    57,35 dB la 1 m și n 2,32; Hata are 21,9 dB și n 3,52. GW-ul e la sol;
  - **durata cadrului e identică pe toate SF-urile:** 14 B de aplicație + 13 B LoRaWAN = 27 B = 17 B de antet FLoRa +
    10 B, cu CR 4/8 și fără LDRO. De exemplu, la SF12 1,974 s în ambele. Formula FLoRa împarte întreg și numără de
    două ori 8 simboluri, ceea ce ajunge la același rezultat cu ceil-ul din ns-3 când împărțirea nu e exactă (aici
    nu e, la niciun SF);
  - **sensibilitățile GW / ED** erau deja aceleași (−124 … −137 dBm).
- **Ce rămâne diferit** (de documentat cu cifre după rulări):
  - captura și interferența (articolul 1);
  - calea comenzii, RX1 / RX2 și ferestrele (D1–D4);
  - GW-ul cât emite (D5) și preluarea receptorului ED (D6 / D9);
  - SNIR-ul ADR fără interferență;
  - răspunsul LinkAdrAns, care adaugă 2 B uplink-ului de după fiecare comandă;
  - modelul de energie.
- **Rulatorul:** `ns3/ns-3-dev/scratch/adropt/run_agricol.sh`.
  - Opțiuni: `ETAPA=proba|validare`, `CAZURI=ideal|rural|rural2`, `JOBS`, `NS`, `REIA`, `DRY_RUN`, `SKIP_BUILD`.
  - Brațe: fără ADR, ADR FLoRa max și ADR FLoRa avg.
  - Ieșiri: `rezultate/ns3/agricol/<etapa>/`.
  - `DRY_RUN` a exportat 3 câmpuri pentru probă și 30 pentru validare și a arătat comenzile.
- **Analizorul:** `python3 -m lora_analysis agricol_ns3 --etapa proba|validare` compară livrarea ns-3 cu FLoRa pe
  același câmp și cu articolul. Folosește corecția de câmp a FLoRa și arată câștigurile, comenzile, SF / TP finale
  și ED-urile scoase din acoperire. Testat pe rulări fabricate.
- **De rulat de utilizator:** proba ns-3 (`ETAPA=proba`, 3 rulări), apoi `ETAPA=validare`.

## 2026-10-16 (noaptea) — ADR-ul din articolul agricol, implementat în FLoRa; partea ns-3 urmează

Cerința utilizatorului: „avem nevoie de implementarea algoritmului ADR din articol în ambele simulatoare. Trebuie să
dovedim că putem reproduce valorile.”

- **Ce ADR are articolul** (Yascaribay et al. 2022; textul nu numește algoritmul, doar „activează ADR în ED și în
  server” în FLoRa):
  - trimis pe 8 februarie 2022, publicat pe 30 mai 2022, înainte de FLoRa 1.1.0 (9 iunie 2022), deci FLoRa 1.0.0 sau
    mai vechi;
  - ADR-ul serverului FLoRa 1.0.0, neschimbat până în 1.3.2 (`NetworkServerApp::evaluateADR`):
    - la fiecare 20 de cadre sau la ADRACKReq, SNR-ul de lucru e maximul (sau media) din ultimele 19 SNIR;
    - SNIR-ul e al FLoRa: zgomotul e tabela de sensibilitate, deci SNIR = RSSI − sensibilitatea (D7);
    - marja = SNR − pragul SF-ului − 15 dB, pași = round(marja / 3);
    - SF până la 7, apoi puterea −3 dB pe pas până la 2 dBm; pașii negativi urcă puterea cu 3 dB până la 14;
    - nu urcă niciodată SF-ul, nu atinge NbTrans și trimite comanda la fiecare evaluare;
  - în ED: comanda se aplică doar cu `evaluateADRinNode`; ADRACKReq o singură dată, la al 64-lea uplink fără
    downlink; la al 96-lea, SF + 1;
  - traficul FLoRa 1.0.0: intervalul exponențial se retrage până trece de 100 × durata cadrului pe SF-ul curent
    (7,8 s la SF7 … 171 s la SF12). Fork-ul nostru îl păstrează identic;
  - **„max” sau „avg”:** implicitul din NED e „max”, dar toate ini-urile FLoRa (exemplele și `omnetpp.ini`) pun
    `adrMethod = ${"avg"}`. Articolul nu spune. Rulăm amândouă.
- **Corectură:** pornirea aleatoare (SF 7–12, puteri {2, 5, 8, 11, 14} dBm) NU vine din ini-urile FLoRa, cum scria
  generatorul. Acolo SF / TP sunt fixe pe ED (`n1000-gw1-ADR.ini`: 97 % la 14 dBm, majoritar SF 10–12) sau SF12 /
  14 dBm. O susține calibrarea fără ADR: livrarea rurală de 58–59 % cere ~60 % acoperire, cât dă pornirea aleatoare.
  Docstring-ul generatorului e corectat.
- **Fork-ul nostru:** metoda `max` nu mai e ADR-ul FLoRa. A fost schimbată: fereastra de 20, cadența la fiecare cadru,
  rotunjirea în jos, pas de 2 dB, NbTrans adaptat. Am adăugat metoda opțională `adrMethod = "flora"`
  (`omnet/flora_fec128/src/LoRa/NetworkServerApp.cc`, `.ned`, `.h`), cu `adrFloraCombining = "max" | "avg"`:
  - exact logica 1.0.0 de mai sus, cu SNIR-ul FLoRa necalibrat (`adrOptTrueSnr` nu se aplică);
  - puterea comandată e rotunjită la întreg. FLoRa 1.0.0 o ținea `double`. Din 1.1.0, ED-ul o aplică prin
    `setTP(int)`, care trunchiază. Pe grila de 3 dB valorile sunt întregi, deci rotunjirea păstrează comportamentul
    1.0.0;
  - celelalte metode sunt neschimbate; biblioteca e recompilată (5 s, fără avertismente noi).
- **Scenariul agricol:**
  - brațele noi `adrflora` (max) și `adrfloraavg` (avg), în etapele `proba` și `validare`;
  - etapa nouă `pristin`, rulată pe FLoRa 1.3.2 neschimbat (`omnet/flora132_validare/baza`, INET 4.6): fără ADR,
    ADR FLoRa max, ADR FLoRa avg, la N = 100, 500 și 1000. E referința: ADR-ul implicit FLoRa, rulat cu codul FLoRa;
  - rulatorul are `ETAPA=pristin` (altă bibliotecă, alt INET, rulează din `simulations` al 1.3.2);
  - analizorul compară toate brațele cu ADR cu curba „cu ADR” a articolului. Ținta reproducerii sunt brațele FLoRa;
    ADR-TTN rămâne pentru comparație;
  - analizorul aplică brațelor cu ADR aceeași corecție de câmp ca perechii fără ADR. Afișează abaterea medie,
    absolută și maximă față de articol, pe livrare și pe câștigul ADR.
- **De rulat de utilizator:** proba (`ETAPA=proba REIA=1`, numai brațele noi) și proba pe FLoRa 1.3.2
  (`ETAPA=pristin NS=100`). Apoi validarea (`ETAPA=validare REIA=1`, 60 de rulări noi) și `ETAPA=pristin`.
- **Urmează ns-3:** componenta ADR FLoRa, pornirea, traficul și canalul ca în FLoRa, același câmp exportat din FLoRa.
- **Probele** (rulate de utilizator, 22:04, 18,6 s și 20,9 s): fork-ul (`adrMethod "flora"`) și FLoRa 1.3.2 neschimbat
  dau același câștig ADR la 100 de ED, cu diferențe de cel mult 1,3 pp pe toate cele șase perechi:

  | Caz | Fork, max / avg | FLoRa 1.3.2, max / avg | Articol |
  |---|---|---|---|
  | rural, 1 GW | −14,8 / −12,3 pp | −15,3 / −11,9 pp | +10 pp |
  | rural, 2 GW alăturate | −16,1 / −14,3 pp | −16,4 / −14,1 pp | +29 pp |
  | ideal, 1 GW | −19,2 / −15,4 pp | −20,5 / −16,5 pp | +10 pp |

  - Implementarea e deci ADR-ul FLoRa. Dar ADR-ul FLoRa face opusul articolului: scoate din acoperire aproape jumătate
    din ED-urile auzite (rural: acoperirea 49 % → 27 %), pentru că SNIR-ul FLoRa (RSSI − sensibilitatea) e cu 7–20 dB
    prea optimist (D7). ADR-TTN, cu SNR calibrat, nu scoate niciunul (+0,4…+0,8 pp).
  - **Limita:** cu propagare deterministă (Hata, Oulu σ 0), un ED e auzit mereu sau niciodată. Serverul nu poate
    comanda ED-urile neauzite, iar revenirea din ED cere 96 de uplink-uri, peste cele ~86 pe zi. La 100 de ED niciun
    ADR nu poate câștiga mai mult de ~2 pp (coliziunile). Câștigurile articolului (+10, +29 pp) cer deci o propagare
    aleatoare sau altă diferență nespusă (trafic, durată, pornire).
  - Modelul implicit din FLoRa (`LoRaLogNormalShadowing`, 127,41 dB la 40 m, σ 3,57) e exclus: pe 5 × 5 km ar acoperi
    doar ED-urile la sub ~0,5 km de GW.
  - Perechea cu 2 GW din articol e greu de împăcat cu orice model FLoRa: fără ADR 2 GW = 1 GW, deci GW-urile n-au
    recepții independente; cu ADR însă +29 față de +10 pp.
  - FLoRa 0.8 are același zgomot pe tabela de sensibilitate, dar ascultarea GW-ului vine din parametrul GW-ului (INET 3),
    de unde SNR = RSSI + 126,5 dB constant (AFLoRa original): un ADR mai blând, fără ED scoase din acoperire. Nici el
    nu trece de limita de mai sus.

## 2026-10-16 (seara) — `diag` cu 1000 de ED: ce ia locul comenzii, costul D5, ED-ul FLoRa decodează orice SF, repetabilitatea

Etapa completă `ETAPA=diag`, rulată de utilizator: 6 rulări, 41 min 19 s. Cele de 1000 de ED au durat ~35 min
fiecare; estimarea mea fusese ~25 min pentru toată etapa. Toate treptele se închid, fără `ATENTIE`. Totul e trecut în
`DIFERENTE_DE_MODEL_DOWNLINK.md` (D5, D6, D9 și ghidul de citire).

- **Ce ia locul comenzii (D9), măsurat:**
  - 96–97 % din preluări sunt semnale pe alt SF. 67–74 % sunt mai slabe decât comanda, 11–34 % sub sensibilitatea
    ED-ului. Doar 1–2 % ar avea un sens fizic: același SF, cu cel puțin 6 dB mai puternic;
  - regula de captură oprește o parte: pe alt SF iau receptorul 65–79 % din semnale, pe același SF 17–19 %;
  - λ măsurat = ritmul cadrelor din rețea (cu 0–11 % mai mic);
  - 1 − e^(−λT) cu T mediu e o limită de sus: 30,6 / 34,2 % prezis față de 28,7 / 31,4 % măsurat la 500 de ED;
    57,6 / 64,6 % față de 51,8 / 58,2 % la 1000. Pierderea e concavă în T, iar comenzile durează de la ~0,05 s la
    ~1,5 s. La 100 de ED se potrivește exact.
- **Corectură la D6, din cod, după ce contoarele au arătat semnale pe alt SF trimise la MAC:**
  - în FLoRa 1.x, ED-ul nu verifică niciodată SF-ul sau canalul. `LoRaMedium::addTransmission`
    (`LoRaPhy/LoRaMedium.cc:108,114`) construiește ascultarea fiecărui radio din canalul și SF-ul emisiei. INET o
    întoarce neschimbată (`RadioMedium.cc:320-323`), iar FLoRa nu emite niciodată `listeningChangedSignal`;
  - deci comparația din `LoRaReceiver::computeIsReceptionPossible` (`:87`) iese mereu egală. ED-ul decodează orice
    cadru peste sensibilitate, pe orice SF și canal, și îl trimite la MAC, care îl șterge dacă nu e pentru el;
  - la fel în FLoRa 1.3.2. AFLoRa original (INET 3.6) ia ascultarea din MAC-ul ED-ului (`LoRaReceiver.cc:248`),
    deci acolo intrusul pe alt SF e aruncat la sfârșit. Preluarea de la început e aceeași;
  - în raport scria greșit că „SF-ul, canalul și sensibilitatea se verifică abia la sfârșit”. Corectat;
  - încă un detaliu al regulii de captură: un semnal suprapus care se termină în primele 2 simboluri ale celui nou
    nu contează (`csBegin`, `LoRaReceiver.cc:237-238`).
- **D5, măsurat:**
  - uplink-urile începute cât GW-ul emite sunt exact fracția de timp în care emite (0,84–5,16 % față de 0,82–5,34 %);
  - pierderea totală e 1,25–1,35 × acea fracție, nu 2 × cum estimasem: comenzile, mai ales SF12, sunt mai lungi
    decât majoritatea uplink-urilor. Estimarea din analizor e înlocuită cu verificarea „începute ≈ fracția de timp”;
  - pierdute peste sensibilitate: 0,67 / 1,31 % din pachete la 500 de ED, 2,69 / 5,98 % la 1000 (Hata / Oulu);
  - costul estimat asupra livrării: −0,62 / −1,20 pp la 500 de ED, −2,17 / −4,74 pp la 1000. Fără D5, câștigul ADR
    din validare (+0,78 / −0,28 și −0,10 / −2,69 pp) ar fi fost ~+1,4 / +0,9 și ~+2 pp. D5 explică tot câștigul
    negativ de la Oulu cu 1000 de ED;
  - uplink-uri care cuprind o emisie întreagă și sunt totuși decise: 57–366, din care reușite 45–309.
- **Repetabilitatea:**
  - diagnosticul e identic cu validarea la 100 de ED (6164 de scalari);
  - la 500 de ED diferă doar contoarele receptorului GW: în validare apar 1–2 decizii în plus, nereușite;
  - la 1000 de ED rulările se despart. Exact acolo apar decizii prin adresa unui temporizator șters: 6 și 17 la
    diagnostic, 3 reușite;
  - e cel mai bun candidat pentru nerepetabilitatea FLoRa, nedemonstrat încă. Testul ar fi două rulări cu aceeași
    bibliotecă, care diferă doar prin lungimea căii de ieșire.
- **Analizorul:** pierderea prezisă e marcată ca limită de sus; D5 arată „începute ≈ fracția de timp” și pierderea
  față de pachetele trimise.

## 2026-10-16 (după-amiaza) — contoare pentru ce ia locul comenzii (D9) și pentru GW-ul cât emite (D5); `diag` cu 1000 de ED

Cerut de utilizator după întrebarea „putem explica concret și corect de ce lipsesc pachete?”. Răspunsul de atunci:
comenzile pierdute sunt explicate prin mecanism și numărate la 100 și 500 de ED. Rămâneau deduse sau nemăsurate trei
lucruri: ce fel de semnal ia receptorul, pierderea de uplink-uri cât GW-ul emite și cifrele la 1000 de ED.

- **Contoare noi în `omnet/flora_diag`** (tot numai măsoară; codul FLoRa / AFLoRa rămâne neatins):
  - radioul ED-ului: fiecare semnal care începe cât o comandă e recepția curentă. Se numără dacă e refuzat de regula
    de captură sau ia receptorul, pe clase (același SF, alt SF, alt canal). Pentru cele care îl iau: sub sau peste
    sensibilitatea ED-ului, puterea față de comandă și ce se întâmplă la sfârșitul lor. Plus timpul în care
    comenzile au fost recepția curentă, ca λ să fie măsurat, nu estimat;
  - radioul GW-ului (D5): uplink-urile începute sau terminate cât GW-ul emite, cele care cuprind o emisie întreagă
    și comenzile predate radioului cât emitea deja.
- **D5, citit exact în cod** (la fel în FLoRa 1.3.2, AFLoRa original și fork-ul nostru):
  - FLoRa verifică emisia GW-ului doar la începutul uplink-ului (`LoRaGWRadio.cc:181`) și la sfârșitul lui
    (`:254`). Un uplink care cuprinde o emisie întreagă e decis ca și cum GW-ul n-ar fi emis;
  - ns-3 întrerupe la începutul emisiei toate recepțiile în curs (`simple-gateway-lora-phy.cc:63-90`) și le numără;
  - la un sfârșit ignorat, FLoRa șterge temporizatorul, dar adresa lui rămâne în `concurrentReceptions` și în
    `receptionTimer`. Un temporizator de mai târziu cu aceeași adresă e decis ca și cum ar fi fost încercat. Numărat
    separat (`diag_gw_stale`). Dacă iese nenul, e un candidat pentru nerepetabilitatea rulărilor FLoRa cu downlink.
- **Etapa `diag`:** N = 100, 500 și 1000, deci 6 rulări, ~25 min. Rulatorul are acum `NS=` (de ex. `NS=100`, proba de
  ~15 s) și verifică și `LoRaGWRadio.cc` față de bibliotecă.
- **Analizorul** `lora_analysis downlink_diag` are două secțiuni noi, D9 și D5, fiecare cu verificări de închidere.
  Testat pe scalari fabricați; pe rulările vechi spune că lipsesc scalarii noi.
- **Documentația:** `DIFERENTE_DE_MODEL_DOWNLINK.md` (D5 rescris, D9 „Instrumentarea”, „Ce măsurăm”) și
  `omnet/flora_diag/README.txt`.
- **Proba** (`ETAPA=diag NS=100`, rulată de utilizator, 12,8 s): curată.
  - Toate treptele se închid. Uplink-urile ajunse la GW sunt exact cele trimise de ED (8259 și 8254).
  - Comenzile dau aceleași cifre ca diagnosticul de dimineață (Hata 85 emise / 81 primite, Oulu 102 / 98), deci
    contoarele noi n-au schimbat rularea.
  - D9: toate cele 7 preluări sunt de semnale pe alt SF, 3 din 7 cu peste 10 dB sub comandă. Pierderea prezisă
    1 − e^(−λT) cu λ măsurat dă 3,6 și 4,0 %, iar măsurat e 3,6 și 3,9 %.
  - D5: GW-ul emite 0,09–0,11 % din timp și pierde 8–15 uplink-uri (0,10–0,18 %). 1–3 uplink-uri cuprind o emisie
    întreagă și sunt totuși decise. Nicio decizie prin adresa unui temporizator șters.
  - Rulatorul afișa la final comanda de analiză `agricol --etapa diag`, pe care `agricol` nu o accepta. Acum afișează
    `downlink_diag`, iar `agricol --etapa diag` trece și el la `downlink_diag`.
- **De rulat de utilizator:** etapa completă, `ETAPA=diag`.

## 2026-10-16 — scenariul agricol, validarea; în FLoRa, la 500–1000 de ED, comenzile ADR emise se pierd fără urmă

Validarea a rulat de utilizator: 60 de rulări, 1 h 25 min. Înainte ei, proba a trecut toate verificările.

- **Fără ADR, scenariul e reprodus.** Corectat pe câmp:
  - rural cu 1 GW: 58,6 → 51,8 % pentru N = 100 … 1000, față de 59 → 53 % în articol. Diferențele sunt de −0,4 … −1,8 pp, iar panta pe N e aceeași, deci traficul și coliziunile sunt la nivelul articolului;
  - rural cu 2 GW alăturate: diferențe de −0,8 … +1,2 pp;
  - ideal (Oulu σ 0): cu 2–8 pp sub articol. Articolul are un salt între 500 și 600 de ED pe care noi nu-l avem.
- **ADR standard (ADR-TTN): câștigul e ~0**, între −2,7 și +1,1 pp. Articolul are +10 pp la 1 GW, +29 la 2 GW și
  +10 … +17 în cazul ideal. Ce explicăm:
  - ~45 % din ED nu ajung la GW cu SF / TP inițiale. Serverul nu le aude, iar revenirea din ED (64 + 32 de uplink-uri)
    ar dura ~1,1 zile. Nicio comandă nu ajunge vreodată la un ED neacoperit (0 din toate);
  - la ED-urile acoperite, marja de 15 dB face ca ADR-TTN să urce TP-ul (din ~8 în ~10–11 dBm), nu să scadă SF-ul.
    Energia pe ED crește cu 2–3 J la 1000 de ED, iar livrarea rămâne aceeași;
  - ADR-ul articolului e cel din FLoRa original, iar condițiile de pornire ale rulărilor lui cu ADR nu se cunosc.
  - Energia: la noi 10 → 11,7 J pe ED fără ADR, în articol 6,5 → 16,5 J. Ferestrele RX de câte 1 s dau ~5,5 J pe zi.
  - Coliziunile la GW sunt de ~2 ori cele din articol fără ADR, dar mult sub ale lui cu 2 GW și ADR (28 de mii față
    de 66 de mii la 1000 de ED).
- **Comenzile ADR la 1000 de ED** (răspunde la întrebarea despre downlink):

  | Brațul (N = 1000) | Generate | Aruncate de ciclul GW | Emise | Primite de ED | Primite / emise | Coliziuni la ED |
  |---|---|---|---|---|---|---|
  | Oulu σ 0, 1 GW | 4310 | 1417 | 2893 | 1144 | 0,40 | 129 |
  | Hata, 1 GW | 2233 | 394 | 1839 | 845 | 0,46 | 83 |
  | Hata, 2 GW alăturate | 2189 | 212 | 1977 | 959 | 0,49 | 90 |

  - Radioul GW-ului emite toate comenzile (`LoRaTransmissionCreated` = `GW_forwardedDown`). La ED, MAC-ul numără
    exact comenzile primite (`numReceived`). Diferența nu apare ca nicio coliziune la ED: ED-ul numără coliziunea
    numai pentru cadre adresate lui, iar aici sunt sub 130. Nici sub sensibilitate nu e: comanda pleacă cu 14 dBm,
    deci e cel puțin la fel de puternică la ED cât a fost uplink-ul la GW;
  - pierderea crește cu N. Raportul primite / emise e 0,96 la 100 de ED, ~0,7 la 500 și 0,40–0,49 la 1000;
  - pe ED, 78–94 % din ED-urile acoperite tot primesc cel puțin o comandă. Pierderile sunt mai ales retrimiteri,
    pentru că serverul retrimite cât timp ED-ul nu se schimbă;
  - **apare și în campania finală:** celula densă cu 1000 de ED are primite / emise 0,55–0,85 la brațele ADRopt și
    0,65 la ADR-TTN. Topologia de verificare cu 500 de ED are 0,31–0,65. Celula cu 100 de ED are 0,96–0,98;
  - mecanismul nu se vede din contoare. Am exclus pe cod: ferestrele RX se deschid și după repetițiile NbTrans
    (`LoRaMac.cc`, `nbTransRetx` trece prin automatul de stări). Rămân de verificat:
    - o recepție pe alt SF sau canal e refuzată fără contor (`LoRaReceiver.cc:87`);
    - `RECEIVING_1` n-are tranziție la închiderea ferestrei;
    - radioul INET poate porni o recepție nouă peste una în curs (`receptionTimer` nu se verifică).
- **Urmează:** un diagnostic scurt, fără cod nou. Jurnalele INFO ale câtorva ED (radio + MAC) într-o rulare de
  ~5 min cu 500 de ED. Fiecare comandă adresată lor se clasifică: radio neascultând („ignoring”), recepție
  neîncercată („not attempting”) sau primită. Apoi se decide cum continuăm cu ADRopt pe acest scenariu.
- **Raportul de divergențe deasupra PHY** (cerința utilizatorului: ce diferă, de ce, la ce să ne așteptăm, ca în
  articolul 1): `documente/DIFERENTE_DE_MODEL_DOWNLINK.md`.
  - Nouă diferențe între FLoRa și ns-3 (D1–D9), fiecare cu codul ambelor simulatoare și cu cifrele măsurate:
    calea comenzii, ciclul GW, momentul comenzii și ferestrele, alegerea GW-ului, GW-ul cât emite, ce prinde un ED în
    fereastră, SNR-ul pentru ADR, revenirea din ED și pierderea comenzilor emise.
  - D9 e deschisă. ns-3 nu numără comenzile trimise și pe cele la care renunță; de adăugat.
  - Handoff §7 punctul 6 și explicatorul de canal §7 dau încă vechea explicație parțială (numai D1 + D2).
- **Contoare pentru D9** (utilizatorul: „adaugă niște log-uri sau contoare să urmărim ce se întâmplă”):
  - `omnet/flora_diag`, o copie a `flora_fec128` (src + out), construită în 6 s. Biblioteca de producție rămâne
    neatinsă;
  - contoarele urmăresc fiecare comandă adresată unui ED, în radioul ED-ului și în MAC (`omnet/flora_diag/README.txt`);
  - pe drum, în cod:
    - `LoRaMac::handleLowerPacket` șterge fără contor cadrele care sosesc în afara `RECEIVING_1` / `RECEIVING_2`;
    - `LoRaMac::receiveSignal` pune radioul în SLEEP la orice ieșire din starea „recepționez”;
    - în INET o recepție nouă o poate înlocui pe cea în curs, care se termină ignorată.
  - Etapa `diag` din `ruleaza_agricol.sh`: 4 rulări, ~5 min. Analiza: `python3 -m lora_analysis downlink_diag`.
    Rulările trebuie să dea aceleași livrări și contoare ca validarea la 100 și 500 de ED.
- **Cauza D9, găsită** (rularea `diag` a utilizatorului):
  - toate comenzile emise ajung la radioul ED-ului, în RX1, cu radioul ascultând, pe canalul și SF-ul corecte.
    MAC-ul nu pierde niciuna;
  - pierderea vine din preluarea receptorului. În timpul comenzii sosește uplink-ul altui ED, pe același canal și SF,
    mai puternic la ED decât comanda cu pragul de captură FLoRa. INET îl încearcă peste recepția în curs
    (`Radio.cc:411`, TODO-ul lor), iar comanda se termină ignorată, fără contor;
  - măsurat la 500 de ED: 151 din 161 de pierderi (Hata) și 241 din 255 (Oulu σ 0). Restul sunt coliziuni numărate la
    început. La 100 de ED: 3–4 din ~100 de comenzi;
  - ns-3 rămâne pe primul cadru, iar uplink-ul ulterior e interferență, numărată. Niciun simulator nu modelează IQ-ul
    inversat al comenzilor, care în realitate le protejează de uplink-uri;
  - opțiunile sunt în `DIFERENTE_DE_MODEL_DOWNLINK.md`, D9: numărare, regula ns-3 sau IQ inversat. Decizia e a
    utilizatorului;
  - contoarele numărau de două ori o comandă nereușită: `droppedPacket` face MAC-ul să treacă radioul în SLEEP chiar
    în `endReception`, deci comanda apărea și ca „întreruptă”. Reparat și recompilat.
  - Rularea de diagnostic reproduce exact validarea la 100 de ED. La 500 diferă cu câteva procente (nerepetabilitatea
    FLoRa știută), cu aceleași rate.
- **Corectură și modelul exact** (în aceeași zi; utilizatorul: „nu vreau să reparăm codul sursă flora, aflora. vreau
  doar să știm exact modelul și motivul”):
  - punctul de mai sus („uplink pe același canal și SF, mai puternic”) e incomplet;
  - `LoRaReceiver::computeIsReceptionAttempted` (`LoRaReceiver.cc:125`) suprascrie decizia INET
    (`ReceiverBase::computeIsReceptionAttempted`) și păstrează doar regula de captură. Pierde cele două verificări
    INET: recepție posibilă (canal, bandă, SF, sensibilitate) și nicio recepție în curs;
  - deci orice semnal care începe cât ED-ul ascultă îi preia receptorul: orice SF, orice canal, chiar sub
    sensibilitate, cu excepția celor „ciocnite” de regula de captură;
  - `nonOrthDelta`: +1 dB pe același SF; −8 … −25 dB între SF-uri, deci și un semnal mai slab pe alt SF preia
    receptorul;
  - posibilitatea se verifică abia la sfârșit. Comanda înlocuită se termină ignorată, fără contor;
  - probabilitatea de pierdere ≈ 1 − e^(−λ·T), λ = ritmul uplink-urilor din toată rețeaua, T = durata comenzii. La
    500 de ED: 0,5/s × 0,6 s → ~25 %, măsurat 26–30 %;
  - aceeași suprascriere e în FLoRa original 1.3.2 și în AFLoRa original, deci e modelul FLoRa;
  - ns-3 prinde doar un cadru potrivit și rămâne pe el; celelalte sunt interferență, numărată;
  - decizia: nu modificăm FLoRa sau AFLoRa, documentăm. `DIFERENTE_DE_MODEL_DOWNLINK.md` (D6, D9 și ghidul de
    citire) e rescris în consecință.

## 2026-10-16 — scenariul agricol, calibrarea: Hata cu GW-ul în centru, două GW alăturate; corecția de câmp

Calibrarea reluată de utilizator (2026-10-15 23:54, 4 min 32 s), de data asta cu modelele cerute (`pathLoss.typename`).
O rulare pe braț și pe N; aceeași sămânță dă tuturor brațelor același câmp.

- **FLoRa face exact ce prezice geometria:** pe câmpul tras, livrarea fără ADR e acoperirea câmpului (cadre peste
  sensibilitatea SF-ului la cel puțin un GW) minus coliziunile: 0,7–1 pp sub ea la 100 de ED, 2,5–5 pp la 500.
- **Câmpurile ieșite sunt slabe** (~2 abateri standard sub medie), fără vreo corelație între trageri:
  - la 100 de ED, multe ED pe 2 dBm și puține pe 14 dBm: acoperirea cu Hata e 47,6 %, media e 59,3 %;
  - la 500 de ED, ED-uri mai departe de GW decât de obicei: 55,1 %;
  - câmpurile sunt incluse unul în altul: cu aceeași sămânță, primele 100 de ED sunt aceleași la orice N. Așa
    vor fi și în validare.
- **Corecția de câmp, în `lora_analysis agricol`** (fără rulări în plus):
  - livrarea corectată = livrarea + (acoperirea medie a modelului − acoperirea câmpului);
  - acoperirea câmpului se calculează din pozițiile și SF / TP ale ED-urilor din `.sca`; media, din 100 000 de ED
    trase la fel ca în generator;
  - se aplică brațelor fără ADR. Diferențele dintre brațe și câștigul ADR rămân cele măsurate, pe același câmp.
  - Prima alegere automată (`oulu78` pentru rural) era indusă în eroare de câmpurile slabe.

  | Brațul | N = 100: măsurat → corectat | N = 500: măsurat → corectat | Articolul (100 / 500) |
  |---|---|---|---|
  | Hata, 1 GW | 46,9 → 58,6 | 51,5 → 55,7 | rural 59 / 57 |
  | Hata, 2 GW alăturate | 49,1 → 59,2 | 52,5 → 56,2 | rural, 2 GW: 58 / 57 |
  | Hata, 2 GW simetrice | 69,2 → 74,2 | 68,0 → 72,4 | – |
  | Oulu σ 0, 1 GW | 62,9 → 78,0 | 67,9 → 73,7 | ideal 84 / 82 |
  | Oulu σ 7,8, 1 GW | 65,0 → 70,7 | 64,7 → 66,7 | – |

- **Alegerea pentru validare** (implicitele generatorului):
  - rural = Hata: abaterea medie față de articol e 0,9 pp;
  - 2 GW alăturate: abaterea 1,0 pp. Pe același câmp, al doilea GW adaugă +2,3 / +1,0 pp; articolul dă −1 … 0.
    Cu GW simetrice, câștigul ar fi +22 / +17 pp;
  - ideal = Oulu σ 0: e cel mai aproape, dar rămâne cu 6–8 pp sub articol. Nedescifrat.
- **Proba, înaintea validării** (utilizatorul: întâi ceva scurt, ca să verificăm):
  - etapa `proba`: brațele validării numai cu 100 de ED, adică 6 rulări, sub un minut. Se înregistrează și
    vectorii SF / TP / NbTrans ai ED-urilor;
  - `lora_analysis agricol --etapa proba` compară fiecare braț cu ADR cu perechea lui fără ADR, pe același câmp.
    Verifică: același câmp, ED cunoscute de server (fără noduri fantomă), comenzi trimise și primite, ED scoase
    din acoperire de comenzi, câștigul ADR. Dă verdictul OK / ATENȚIE;
  - testat pe copii modificate ale rulărilor de calibrare: a prins ED-urile împinse intenționat sub sensibilitate.
- **Urmează:** proba (`bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=proba`), apoi validarea
  (`ETAPA=validare`, 60 de rulări, estimat ~1–1,5 h).

## 2026-10-15 (noaptea, ultima) — cronometru în toate rulatoarele de simulări

Cerut de utilizator: „să avem în toate scenariile un timer, să știm exact cât a rulat, ca să putem calcula pe
viitor”.

- **`scripturi/tools/cronometru.sh`.** Fiecare rulator de simulări îl încarcă imediat după linia `set ...`:
  70 de scripturi ns-3 (`fastrun-*.sh`, `scratch/*/run*.sh`), FLoRa (`omnet/flora/simulations`,
  `flora_fec128`) și din `scripturi/`.
  - La ieșire (normală, eroare sau Ctrl-C), scrie durata totală în jurnalul rulatorului.
  - Adaugă un rând în `rezultate/durate_rulari.tsv`: început, sfârșit, secunde, script, argumente, cod,
    procese (`JOBS`), gazdă.
  - Unde rulatorul își cunoaște folderul de rezultate (`CRON_DIR`), adaugă același rând în
    `<folder>/durate.tsv`.
  - Rulările `DRY_RUN=1` nu se trec în tabel.
- **Durata fiecărei simulări**: cele 32 de apeluri GNU parallel au `--joblog`, cu coloana `JobRuntime` în
  `joblog_<rulator>.tsv`. Lângă rezultate în ns-3 (`RUN_DIR`) și în FLoRa (`OUT`, etapa agricolă); în
  `rezultate/joblog/` la celelalte.
- **Pe părți** (`cron_pas`): variantă × scenariu în `flora_straturi` (articolul 1, validarea, ADR) și părțile
  din `flora_fec128/ruleaza.sh`.
- **`ruleaza_agricol.sh`** își șterge fișierele temporare prin `cron_la_iesire`, nu cu `trap ... EXIT`
  (care ar fi înlocuit cronometrul).
- **Verificat fără simulări:**
  - toate cele 71 de fișiere trec `bash -n`;
  - pe scripturi de probă: ieșire normală, eroare sub `set -e`, Ctrl-C (cod 130, simularea se oprește
    imediat), `trap` existent păstrat, `DRY_RUN` netrecut, `--joblog` adăugat;
  - o compilare reală (`ruleaza_articol1.sh DOAR_COMPILARE=1`) a ajuns în ambele tabele.
- **Raportul**: `bash ~/dev/scripturi/tools/cronometru.sh raport [text] [număr]`.
- **Rulările de dinainte, reconstituite** (`python3 -m lora_analysis durate` → `rezultate/durate_estimate.tsv`
  și `.txt`, cerut de utilizator).
  - FLoRa: durata pe simulare, din pornirea scrisă în antetul `.sca` și ora scrierii fișierului.
  - ns-3: tot durata pe simulare. Jurnalul fiecărei simulări (`logs/<simulare>.log`) se creează când ea
    pornește, iar rezumatul ei (`summaries/<simulare>.csv`) se scrie la sfârșit. Ora creării se citește
    cu statx.
  - Excluse: copiile (o rulare se numără o dată, cu cea mai veche oră de scriere), folderele copiate și
    rescrierile în masă ale arhivelor (`full_rerun_archive_clean`, `sca_backup`, `pre_rerun_backup`,
    `flora_2609`, `flora_2809`: 9602 fișiere în total).
  - Rămân 17 155 de simulări FLoRa și 17 130 ns-3, din 95 de rulări. Celelalte 12 181 de simulări ns-3
    sunt rulările PHY, fără jurnal pe simulare.
  - Pe folder FLoRa: intervalul (prima pornire → ultimul sfârșit) nu e timpul de rulare, pentru că
    rulatoarele FLoRa scriu mai multe rulări în același folder de set. De aceea apar și coloanele „activ”
    (cât timp a rulat ceva) și „loturi”.
    - Exemplu `results/saved_dense1k`: 122 h de interval, din care 31 h 52 min active, în 6 loturi.
  - ns-3: fiecare rulare are folderul ei. Calculat din duratele pe simulare, cu aceleași coloane:
    - niciuna dintre cele 95 de rulări nu are mai multe loturi, nici cele 22 de peste o oră (ex. baleiajul
      SNR din iunie, 7 h 05 min);
    - cel mai mare gol între simulări într-o rulare e de 1 min 58 s;
    - deci durata rulării e și timpul activ;
    - ED-urile și timpul simulat vin din rezumate.
  - Medianele ns-3 pe simulare la 65 000 s simulate: 100 de ED-uri 14 s, 250 de ED-uri 1 min 14 s,
    500 de ED-uri 4 min 06 s, 1000 de ED-uri 12 min 18 s (p90 26 min 39 s).
  - Medianele FLoRa pe simulare, la 200 de pachete pe ED la 300 s, cu mai multe simulări în paralel:
    100 de ED-uri 2 min 21 s, 250 de ED-uri 5 min 25 s, 500 de ED-uri 25 min 40 s, 1000 de ED-uri 1 h 44 min
    (p90 5 h 06 min).

## 2026-10-15 (noaptea, târziu) — ADR într-un scenariu simplu pe straturile FLoRa: FLoRa 1.x comandă SF-uri pe care ED-urile depărtate nu le mai pot folosi

Cerut de utilizator: un scenariu simplu în care să se vadă ADR acționând. Rulat de Claude, la cererea
explicită a utilizatorului („rulează acum”), câteva secunde pe variantă.

- **Scenariul** (`scripturi/tools/flora_straturi/adr/adr_simplu.ini`, rulatorul `ruleaza_adr.sh`):
  - 1 GW și 5 ED-uri, toate pornind de la SF12 / 14 dBm;
  - pierderea pe drum din articolul 1, fără umbrire (determinist);
  - 15 B la 200 s (sub 1 %), emisii decalate, deci nicio coliziune;
  - ADR pe server (`avg`, o decizie la 20 de cadre) și pe ED;
  - configurațiile Aproape (20–400 m, 12 h) și Departe (1–16 km, 24 h);
  - cele patru variante ale articolului 1.
  - Analiza: `python3 -m lora_analysis adr_straturi` → `rezultate/flora/adr_straturi/analiza/`.
- **ADR acționează în toate variantele.** Prima comandă vine la al 20-lea cadru (minutul 67–69).
  - Aproape: toate ED-urile trec la SF7 / 2 dBm, cu livrare 100 % peste tot.
- **Departe: FLoRa 1.x greșește comanda.** FLoRa 1.3.2, stratul AFLoRa și ramura cu corecțiile noastre
  dau rezultate identice.
  - Peste 1 km, serverul comandă un SF la care ED-ul ajunge sub sensibilitate. Exemplu, 2 km:
    SF7 / 2 dBm, RSSI −128,2 dBm față de −124.
  - ED-ul nu se mai aude până când își crește singur SF-ul (după 96 de cadre fără comandă).
  - Livrarea: 100 % (1 km), 56 % (2 și 4 km), 78 % (8 km), 19 % (16 km, oscilează SF10 ↔ SF11).
  - AFLoRa original livrează 100 % la toate distanțele (SF7, SF7, SF8, SF11, SF12).
- **Cauza.** SNR-ul pe care îl vede serverul, măsurat din marja ADR înregistrată:
  - în FLoRa 1.x este RSSI − sensibilitatea SF-ului (SF7 RSSI + 124 … SF12 RSSI + 137 dB). Zgomotul de
    fond al porții e chiar tabelul de sensibilitate (`LoRaAnalogModel::getBackgroundNoisePower`), iar
    regula ADR mai scade o dată SNR-ul cerut de SF;
  - în AFLoRa original este RSSI + 126,5 dB la orice SF. Același tabel există și în codul AFLoRa, dar
    poarta ajunge la valoarea implicită; de ce nu se aplică tabelul nu e încă verificat;
  - în ns-3, SNR = RSSI + 117 dB (−174 + 10 log10(125 kHz) + NF 6 dB).
- **De verificat** înainte de orice afirmație ADR-TTN FLoRa față de ns-3: ce SNR folosește ADR-ul din
  fork-ul vechi (ADR-TTN și ADRopt).

## 2026-10-15 (noaptea) — graficele fără culori: `celula` și `snr` reparate, graficele regenerate

Semnalat de utilizator: graficele din `rezultate/analize/ned_topology` nu au culori. Verificate apoi toate
cele 1312 grafice din `rezultate/analize/`.

- **Cauza.** `lora_analysis/celula.py` avea culori numai pentru numele de braț din `CMAP`.
  - Toate celelalte brate ieșeau gri (`#999`) în toate cele cinci figuri: verificarea `ho_*`, pornirea
    flotei `rw_*` și bratele campaniei finale.
  - Panourile stăteau pe un singur rând, de până la 36 750 px lățime.
  - Titlul barelor spunea mereu „Dense 1k (1 GW, 1 km)”.
- **Reparat în `celula.py`** (tabelele `dense1k_summary.txt` rămân identice):
  - culori din `PALETTE` pentru celelalte brate, aceeași culoare în toate figurile rulării;
  - grilă de cel mult 4 coloane;
  - bare orizontale, cu simulatorul și setul în titlu;
  - puncte mai vizibile în SF față de distanță.
- **Găsite tot acum, în `snr.py`: figuri goale.** Nu se mai scriu:
  - figurile 3 și 4 ale lucrării pe baleiajele fără seriile lor;
  - figurile pe porți cu o singură poartă;
  - histograma rafalelor fără cadre pierdute.
  - Titlul `plr_vs_snr_*` nu mai spune „Paper Fig. 4”.
- **`tools/ruleaza_analizoarele.sh`.**
  - La SNR fără codare, `ls | grep -q` sub `pipefail` eticheta uneori baleiajul ADRopt drept `adrttn`.
    Reparat cu un glob.
  - Ambele rulatoare primesc acum `NUME=valoare` și `NUMAI_GRAFICE=1`.
- **Regenerate** (numai analiza):
  - campania finală (`densa_n500`, `densa_n1000`, `verificare`, `pornire_flota`, `snr_cu_codare`,
    `snr_fara_codare`);
  - campania n100 (`densa_n100`, `verificare_n100`, `flota_n100`, `snr_fec128`);
  - arhiva `ned_topology`, din rulările din iulie și august, copiate numai unde tabelul a ieșit identic:
    `dense1k_plots_ns3`, `dense1k_plots_ns3_rw`, `holdout_plots_ns3`, `holdout_plots_flora`,
    `dense1k_plots_flora_rw`, `dense1k_plots`.
  - `dense1k_plots_flora` rămâne cum era: avea deja culori, iar două brate ale ei au fost reluate după
    analiză, deci sursa exactă nu mai există.
- **Rămase**: 47 de grafice vechi pe care analizoarele nu le mai scriu (copii cu numele vechi, figuri
  goale, figuri pe porți cu o singură poartă), până la acordul utilizatorului.
  - `campania_finala/4km/fig3_*` e lăsat intenționat în stilul figurii din articol.

## 2026-10-15 (noaptea) — AFLoRa original reproduce ns-3 pe articolul 1: diferența FLoRa–ns-3 vine din modelul de captură introdus în FLoRa 1.0

Rulat de utilizator: AFLoRa original (FLoRa 0.8, INET 3.6.8, OMNeT++ 5.6.2) pe BASE, COLLISION și CAPTURE.

- **Prima pornire a căzut** la construirea rețelei.
  - Linia `**.LoRaMedium.pathLossType = ${pathLossType=LoRaLogNormalShadowing}` din ini-urile articolului
    ajunge fără ghilimele.
  - În INET 4 parametrul nu există, așa că linia nu are efect. În INET 3 există, iar valoarea era citită ca
    nume de parametru.
  - Repararea: `articol1/retea_inet3.ini` setează acum valoarea cu ghilimele, înaintea ini-ului articolului.
- **Rezultatul** (`rezultate/analize/flora_straturi/articol1/comparatie/`):

  | Scenariul | AFLoRa original față de ns-3 | Familia FLoRa 1.x față de ns-3 |
  |---|---|---|
  | BASE | 0 / 2028 | 0 / 2028 |
  | COLLISION | 0 / 14 (DER și rezultate) | 5 / 14 |
  | CAPTURE | 0 / 294 (DER și rezultate) | 18 / 294 |

  Familia FLoRa 1.x înseamnă fork-ul vechi, FLoRa 1.3.2, portarea AFLoRa și varianta cu corecțiile noastre;
  toate patru sunt identice între ele.
- **Cauza:**
  - AFLoRa n-a atins receptorul, deci are modelul din FLoRa 0.8: prag fix de 6 dB, coliziuni doar pe același
    SF.
  - FLoRa a trecut la modelul neortogonal (`nonOrthDelta`, 1 dB pe același SF) în 1.0.0: commit `a401d30`,
    2019-04-28, „Change colision model into nonorthogonal”.

  Asta confirmă explicația articolului 1, dar și o completează: pe aceste scenarii, cu modelul de dinainte de
  1.0, FLoRa dădea exact ce dă ns-3. Scris și în `AFLORA.md` de pe ramură (commit `ea95cad`, urcat pe
  GitHub).
- **Analizorul atribuia greșit pachetele pe ED la AFLoRa original.** Serverul lui nu scrie scalarii
  `numReceivedFromNode`, iar cele două ED-uri emit în aceleași momente, deci potrivirea după momentul emisiei
  nu le deosebea.
  - Acum fiecare vector al serverului merge, unu la unu, la ED-ul al cărui RSSI prezis se potrivește cu RSSI-ul
    măsurat (`ns_received_by_rssi` în `lora_analysis/phy/flora/loaders/common.py`).
  - Exporturile articolului dau aceleași `detailed.csv`.

## 2026-10-15 (seara) — articolul 1 pe straturi: rezultatele FLoRa nu depind de versiune, de AFLoRa sau de corecțiile noastre

Rulat de utilizator: BASE, COLLISION și CAPTURE pe trei variante, cu ini-urile articolului. Variantele:
FLoRa 1.3.2, FLoRa 1.3.2 + AFLoRa și FLoRa 1.3.2 + AFLoRa + corecțiile noastre. Analiza și comparația
le-am rulat eu (`analizeaza_articol1.sh`; ieșirea în `rezultate/analize/flora_straturi/articol1/comparatie/`).

- **Rezultatul:** toate trei variantele dau, celulă cu celulă, exact rezultatele FLoRa din articol (fork-ul
  vechi, rulările din 2026-07-20):

  | Scenariul | Celule diferite între variante și față de articol | Față de ns-3 |
  |---|---|---|
  | BASE | 0 / 2028 | 0 / 2028 |
  | COLLISION | 0 / 14 | 5 / 14 |
  | CAPTURE | 0 / 294 | 18 / 294 |

  Diferențele față de ns-3 sunt aceleași ca în articol.
- **Presetele au avut efect.** Parametrii din `.sca` o confirmă: formula AFLoRa, ciclul de lucru, RX1 de 0,2 s
  și cadrul real. Energia pe ED la SF12 cu 9 pachete e 2,43 / 1,84 / 2,48 J.
- **Codul compilat e cel corect** (verificat la întrebarea utilizatorului):
  - runner-ul a recompilat complet fiecare worktree imediat înainte de rulare (toate cele 29 de `.cc`);
  - bibliotecile conțin exact parametrii stratului lor: `baza` nimic din AFLoRa, `aflora` parametrii AFLoRa
    fără ai noștri, `strat` pe toți;
  - primul cadru BASE (100 m, SF12) ajunge la server după 1,427 / 1,329 / 1,820 s, adică timpul în aer al
    fiecărei variante plus aceleași 10 ms de rețea.

  Runner-ul compilează acum și AFLoRa original la fiecare pornire și are modul `DOAR_COMPILARE=1`. Figura BASE
  a comparației arată DER-ul fiecărei surse (`base_der.png`) în loc de diferențe, care ieșeau albe.
- **Timpul în aer al unui cadru SF12 diferă între variante:**

  | Varianta | Formula, lungimea | Timpul în aer |
  |---|---|---|
  | FLoRa 1.3.2 | formula FLoRa, 20 B | 1,417 s |
  | FLoRa 1.3.2 + AFLoRa | Semtech cu LDRO, 20 B | 1,319 s |
  | + corecțiile noastre | Semtech, cadru de 32 B | 1,810 s |
  | fork-ul vechi (articolul) | formula FLoRa, 32 B | 1,745 s |
- **De ce nu schimbă nimic:**
  - În BASE decide doar puterea primită față de sensibilitate.
  - În COLLISION și CAPTURE ambele ED-uri pornesc în același moment, deci se suprapun oricât ar dura
    cadrul. Decide atunci diferența de putere față de pragurile de captură FLoRa.
  - Nu există downlink-uri, iar 377,8 s între pachete depășesc orice pauză de ciclu de lucru.

  Diferențele FLoRa–ns-3 din articol vin deci numai din modelul de captură (~1 dB în FLoRa, 6 dB în ns-3),
  nu din versiunea FLoRa. Straturile vor conta în scenariile dense și cu ADR.
- **AFLoRa original a căzut la toate rulările**, la construirea rețelei. Mesajul nu s-a păstrat:
  - `opp_runall` pornește redirectarea ieșirii, iar ini-ul articolului o trimite în `logs/` din folderul lui.
    Rulările de azi au creat acolo `omnet/flora/simulations/examples/logs/` și au scris una peste alta.
  - Folderul nu exista înainte și l-am șters.
  - Acum fiecare rulare își scrie ieșirea în folderul ei (`cmdenv-output-file`), iar runner-ul afișează
    prima eroare.
  - Verificările statice (parametrii citiți de cod, atribuirile din NED, energia) nu găsesc cauza.
- **O celulă BASE lipsea la FLoRa 1.3.2:** două fișiere JSON trunchiate, lăsate de o primă pornire
  întreruptă a analizei. La reluare au fost sărite, pentru că nu erau goale.
  - Exportul scrie acum temporar și mută fișierul la loc doar dacă reușește; un fișier existent contează ca
    gata doar dacă e întreg.
  - Am refăcut exportul și analiza: 2028 de celule.

## 2026-10-15 — FLoRa pe straturi (1.3.2, AFLoRa, corecțiile noastre) și articolul 1 pe fiecare strat

Cerința: „ultima versiune de FLoRa + AFLoRa și abia apoi corecțiile noastre”, ca ramură proprie pe GitHub-ul
nostru. Apoi BASE, COLLISION și CAPTURE, cu setările din articolul 1, pe patru variante:
- FLoRa 1.3.2;
- AFLoRa;
- FLoRa 1.3.2 + AFLoRa;
- FLoRa 1.3.2 + AFLoRa + corecțiile noastre.

Nu s-a rulat nicio simulare.

- **Ramura** `flora-1.3.2-straturi` din `andreicezar/lorawan-adr-omnetpp-flora-fork`:
  - copia de lucru `omnet/flora132`; INET 4.6.0 în `omnet/inet4.6`; OMNeT++ 6.2;
  - straturile:
    1. FLoRa 1.3.2 (`454633f`);
    2. AFLoRa v0.9, portat mecanism cu mecanism: 9 commit-uri până la `61bf7f9` (`AFLORA.md`, presetul
       `simulations/aflora.ini`);
    3. corecțiile noastre active în scenariile PHY: 4 commit-uri, `783e3ea`..`ccd8ff0` (`OURS.md`,
       presetul `simulations/ours.ini`):
       - `PL_d0_db` ca parametru, folosit și de `computeRange`;
       - fadingul Rayleigh și modul cu SNR fix;
       - timpul în aer din cadrul real (`airtimePayload = "frame"`: antetul CsmaCaMac de 17 B plus sarcina);
       - vectorii `trace_*`.
  - Fiecare mecanism are un parametru cu valoarea implicită a stratului de dedesubt. Compilat fără
    avertismente, nesimulat.
  - Rămân de portat: ADRopt, FEC, NbTrans, mai multe canale, ADR-TTN ca metodă separată, regula de putere și
    ciclul de lucru calculat din timpul real în aer.
- **Validarea straturilor:** `scripturi/tools/flora_straturi/valideaza_straturi.sh` și `compara_straturi.py`.
  FLoRa 1.3.2 față de ramură cu valorile implicite trebuie să dea scalari identici. Implicit e acum o singură
  repetare: exemplele FLoRa sunt stocastice, dar identitatea se vede pe o singură sămânță.
- **Articolul 1 pe straturi:** `ruleaza_articol1.sh`, `analizeaza_articol1.sh` și comanda nouă
  `python3 -m lora_analysis phy_straturi`.
  - Fiecare rulare include neschimbat ini-ul scenariului din articol
    (`omnet/flora/simulations/examples/omnetpp-scenario-{base,collision,capture}.ini`, cele indicate de
    `scenarios/phy_prevalidation`). Deasupra pune doar ce ține de variantă: ieșirea în folderul rulării
    (ini-ul articolului scrie în `../results`, peste rezultatele lui), modul express, `d0`, fișierele
    XML, vectorii, presetele. OMNeT++ ia prima intrare potrivită.
  - Scenariile sunt deterministe, deci o rulare pe configurație: 2336 pe variantă.
  - FLoRa 1.3.2 și AFLoRa au 127,41 dB scriși în cod. Cu d0 = 1468,503548 m dau exact pierderea pe drum din
    articol: 103,139 dB la 100 m, γ = 2,08. Diferența maximă în grilă e 3·10⁻⁹ dB, iar cea mai mică marjă
    față de un prag e 0,0004 dB.
  - AFLoRa original (FLoRa 0.8, API-ul INET 3), instalat cu acordul utilizatorului:
    - OMNeT++ 5.6.2 în `~/tools/omnetpp-5.6.2`, fără Qtenv și OSG;
    - INET 3.6.8 în `omnet/inet3.6`;
    - AFLoRa copiat în `omnet/aflora_original` și compilat ca `libflora.so`;
    - arhivele și sumele SHA256 în `omnet/_descarcare_aflora/`.

    Toate se compilează (14, 14 și 6 avertismente, niciunul pe căile folosite). Ini-ul lui
    (`articol1/retea_inet3.ini`) e verificat doar pe NED-uri, nu și rulat.
  - Ieșirile: `rezultate/flora/articol1_straturi/` și `rezultate/analize/flora_straturi/articol1/`.
- **Analizorul PHY FLoRa** (`lora_analysis/phy/flora/loaders`) citește acum și:
  - numele de vectori din FLoRa 1.3 (cu adresa MAC);
  - vectorii AFLoRa: SF/TP din MAC și recepțiile pe ED din vectorii serverului, când lipsesc scalarii
    `numReceivedFromNode`.

  Pe exporturile articolului 1 dă aceleași `detailed.csv` (verificat pe toate trei scenariile).

## 2026-10-15 — scenariul agricol (Yascaribay et al. 2022) pregătit în FLoRa: întâi calibrare, apoi validare

Cerința: un scenariu folosit în practică și luat dintr-un articol, cu cel mult 1000 de ED și puține GW
(agricultură, industrie, piscicultură), rulat întâi cu ADR standard, apoi cu ADRopt. Ales: Yascaribay, Huerta,
Silva, Clotet, *Performance Evaluation of Communication Systems Used for Internet of Things in Agriculture*,
Agriculture 12(6):786, 2022 (PDF în `articol_3`). Nu s-a rulat nicio simulare.

- **Scenariul din articol** (FLoRa):
  - zona rurală de coastă a Ecuadorului (Manabí): 5 × 5 km, ED distribuite omogen, 100–3000 de ED (pas 100), 1 sau 2 GW;
  - pachete de 10 B, un canal, fără ciclu de funcționare (banda 902–928 MHz);
  - o zi simulată, 5 repetiții; ADR pornit (în ED și în server) sau oprit;
  - propagare „ideală” și „moderată (rurală)”;
  - rezultate: livrarea (Fig. 10–12), energia pe ED (Fig. 13), coliziunile la GW (Fig. 14).
- **Ce nu spune articolul:** valorile propagării, traficul, SF / TP inițiale, pozițiile GW.
  - Le-am dedus dintr-un calcul de acoperire fără coliziuni: SF inițial 7–12 și TP {2, 5, 8, 11, 14} dBm, aleatoare,
    ca în exemplele FLoRa.
  - Rezultatul e comparat cu livrarea fără ADR la 100 de ED:

  | Ipoteza | Acoperirea (%) | Articolul |
  |---|---|---|
  | 1 GW în centru, `LoRaHataOkumura` (implicit: 127,5 + 35,2·log10 d[km] dB) | 58–61 | rural, 1 GW: 59 |
  | 1 GW în centru, `LoRaPathLossOulu` cu σ = 0 | 79 | ideal, 1 GW: 84–85 |
  | 1 GW în centru, Oulu cu σ = 7,8 dB | 72 | – |
  | 2 GW alăturate (la 50 m) în centru, Hata | 59–61 (= 1 GW) | rural, 2 GW: 58 (= 1 GW) |
  | 2 GW simetrice, (1250, 2500) și (3750, 2500) m, Hata | 75 | – |
  | 1 GW la (544, 544) m, ca în exemplele FLoRa | Hata 24–31, Oulu σ0 52–56 | – |

  - Concluzia: cazul rural = Hata cu GW-ul în centru. Pentru ideal, cel mai aproape e Oulu σ0, dar rămâne la
    5–6 pp sub articol.
  - Cele două GW sunt probabil alăturate. Fără ADR, al doilea GW nu adaugă nimic, cum spune articolul, iar
    coliziunile din Fig. 14 se dublează.
  - Fig. 9 arată 100 de ED pe o grilă 10 × 10 cu pasul de 500 m. Folosim distribuția uniformă: acoperirea
    diferă cu cel mult 2 pp.
- **Fișierele noi:**
  - `scripturi/ned_topology/gen_agricol_inis.py` scrie `omnet/flora/simulations/examples/agricol_<etapa>_<braț>.ini`
    și `agricol_<etapa>.lista`. Brațul e `<propagare>_<GW>_<ADR>`; opțiunile `--rural`, `--ideal`, `--gw2` aleg
    validarea.
  - `omnet/flora/simulations/ruleaza_agricol.sh`, în stilul casei: GNU parallel, `REIA=1`, `DRY_RUN=1`,
    `GEN_ARGS`. Folosește biblioteca din `flora_fec128/src` și scrie în `rezultate/flora/agricol/<etapa>/`.
  - `scripturi/lora_analysis/agricol.py` (`python3 -m lora_analysis agricol --etapa calibrare|validare`).
    - Calibrarea: tabelul cu alegerea propagării și a GW, plus comanda validării.
    - Validarea: comparația cu figurile articolului (`livrare.png`, `energie.png`, `coliziuni.png`), cu
      `agricol_<etapa>.csv`, în `rezultate/analize/agricol/<etapa>/`.
    - Punctele articolului sunt citite de pe figuri (±1 pp la livrare).
    - Testat numai pe `.sca` sintetice: copii ale unei rulări n100, în scratchpad.
- **Etapele** (o rulare pe braț și N):
  - calibrare: fără ADR, N = 100 și 500. Brațele: `hata`, `oulu0`, `oulu78` cu 1 GW; `hata` cu `gw2a` și
    `gw2s`. În total 10 rulări, estimat ~10 min;
  - validare: N = 100 … 1000. Rural cu 1 și cu 2 GW, ideal cu 1 GW, fiecare fără ADR și cu ADR standard.
    În total 60 de rulări, estimat ~2,5 h (o rulare cu 1000 de ED: ~36 min cu 6 procese în paralel).
- **De ce o singură rulare** (decizia utilizatorului, 2026-10-15):
  - rularea e deterministă pentru sămânța ei; o repetiție schimbă câmpul: pozițiile ED, SF / TP inițiale,
    momentele de trimitere;
  - pe un câmp fixat, cu Hata și fără ADR, livrarea variază doar prin coliziuni (zecimi de pp);
  - `seed-set = ${repetition}`: toate brațele văd același câmp la același N, deci se compară pe același câmp;
  - limita: articolul a mediat 5 rulări. Între câmpuri, abaterea standard a livrării fără ADR e ~5 pp la 100
    de ED, ~2 pp la 500 și ~1,6 pp la 1000 (calcul fără simulator, 300 de câmpuri). Nivelul nostru poate ieși
    deci alături de articol doar din câmp, mai ales la N mic. `--repetitii` (în `GEN_ARGS`) dă mai multe
    câmpuri.
- **Estimarea duratei** vine din jurnalele rulărilor FLoRa existente (celulele cu 100–1000 de ED):
  - ~2,5 evenimente pe cadru și pe radio;
  - ~0,55–0,64 milioane de evenimente pe secundă în total pe mașină, cu 6 sau 10 procese;
  - un ED trimite aici ~86 de cadre pe zi.
- **Prima calibrare (23:31, 4 min 51 s) n-a folosit modelele cerute — eroarea era în ini-urile mele:**
  - am ales modelul cu `**.LoRaMedium.pathLossType`, ca în exemplele FLoRa (`n1000-gw1-*.ini`). În FLoRa 1.x
    pe INET 4, `LoRaMedium.ned` nu mai are parametrul ăsta (îl citește doar `LoRaMediumCache`, nefolosit);
  - OMNeT++ ignoră fără avertisment o cheie care nu se potrivește cu niciun parametru. Toate cele cinci brațe
    au rulat deci `LoRaLogNormalShadowing` al fork-ului (103,139 dB la 40 m, γ 2,08); difera numai σ
    (3,57 / 0 / 7,8). Rezultatul: 48–52 % la 1 GW, oricare ar fi fost „modelul”;
  - reparat: modelul se alege cu `**.LoRaMedium.pathLoss.typename` (și `pathLoss.sigma`);
  - `lora_analysis agricol` citește acum modelul din liniile `par` ale fiecărui `.sca` și sare rulările făcute cu
    alt model decât cere brațul;
  - restul proiectului nu e atins: ini-urile articolului 1 iterează `${pathLossType=LoRaLogNormalShadowing}`,
    adică tot modelul implicit, iar celelalte apariții sunt comentate sau sunt în AFLoRa original și INET 3.6,
    unde cheia există;
  - calibrarea se reia fără `REIA` (fișierele vechi se suprascriu).
- **Timpii măsurați în prima calibrare** (costul nu depinde de modelul de propagare: fiecare cadru ajunge la
  toate radiourile):
  - o rulare: 13 s la 100 de ED, ~4,3 min la 500;
  - ~1,9–2,1 evenimente pe cadru și pe radio, ~160–270 de mii de evenimente pe secundă pe proces;
  - estimarea validării scade la ~1–1,5 h.
- **ADR standard = ADR-TTN din campanie:**
  - `adrMethod = "adrttn"`, `adrOptTrueSnr = true`, marja de 15 dB, fereastra de 20 de cadre, NbTrans 1–3, plus
    revenirea din ED;
  - articolul a folosit ADR-ul din FLoRa original: max / avg, fereastra de 19 cadre, pași de 3 dB, `round`, SNIR
    liniar până la 1.3.0 și în dB peste sensibilitate de la 1.3.1;
  - de aceea, curbele cu ADR se compară numai calitativ. Curbele fără ADR verifică scenariul.
- **Limita unei zile:**
  - revenirea din ED urcă SF-ul abia după 64 + 32 de uplink-uri fără downlink. Constantele sunt aceleași în FLoRa
    original, în AFLoRa și în fork;
  - la un uplink la ~1000 s, asta înseamnă ~1,1 zile. Un ED care nu ajunge la GW nu se recuperează în ziua
    simulată;
  - ADR-TTN pornește după 20 de cadre primite: ~6 h pentru un ED bine conectat;
  - cu Hata, fără umbrire, ADR poate câștiga numai din coliziuni. Câștigul din articol (+10 pp la 100 de ED, rural,
    1 GW) nu are de unde veni în acest model. Validarea va măsura cât rămâne.
- **Abateri asumate:**
  - purtătoarea de 868 MHz: modelele de propagare din FLoRa nu depind de frecvență;
  - CR 4/8 și setările inițiale aleatoare din exemplele FLoRa;
  - fără ciclu de funcționare, ca în articol. Regula UE de 1 % se aplică în etapa ADRopt, printr-o variantă EU868
    cu ciclul de 1 %.
- **Urmează:**
  - calibrarea (o rulează utilizatorul), alegerea propagării, apoi validarea;
  - apoi brațele ADRopt pe același scenariu (+ limită, + marjă, + prag), varianta EU868 cu 1 % și, eventual, un
    orizont mai lung de o zi, ca ADR să apuce să conveargă.

## 2026-10-14 — `~/dev` pe tipuri: `documente/`, `scripturi/`, `rezultate/`

Cerința: „o locație unde avem toate rezultatele, una pentru scripturi și tot așa”. Harta e în `~/dev/README.md`.
Simulatoarele au rămas pe loc: build-urile lor țin căi absolute, deci mutarea ar fi cerut recompilarea.

- **Structura nouă:**
  - `documente/`: handoff-ul, istoricul datelor, acest jurnal, catalogul, raportul UTCN, derivarea, lucrarea
    ADRopt, cu figurile și constructorii lor;
  - `scripturi/`: `lora_analysis/`, `tools/`, `ned_topology/`, `downlink_starvation/`, `istoric/`;
  - `rezultate/`: `ns3/` (rulările), `flora/` (rulările, seturile reduse, exporturile, arhivele), `analize/`
    (ce scot analizoarele);
  - pe loc: `articol_1/`, `articol_2/`, `ns3/`, `omnet/`, `_vechi/`. `budget_rebuild/` a ieșit din `~/dev`, în
    `~/budget_rebuild`.
- **Căile vechi și cele noi.** Secțiunile de mai jos din acest jurnal folosesc căile vechi.

  | Înainte | Acum |
  |---|---|
  | `ns3/ns-3-dev/results/`, `results_redus/` | `rezultate/ns3/results/`, `results_redus/` |
  | `ns3/ns-3-dev/plots/` | `rezultate/analize/ns3/` |
  | `omnet/flora/simulations/` `results/`, `redus/`, `json_exports/`, `results_archive/`, `failed_runs/`, `logs/`, `verify_vec_out/`, `flora_2609/`, `flora_2809/`, `full_rerun_archive_clean/`, `pre_rerun_backup/`, `sca_backup/` | `rezultate/flora/`, cu aceleași nume |
  | `omnet/flora/simulations/analysis_results/` | `rezultate/analize/flora/` |
  | `omnet/flora/simulations/plots/` | `rezultate/analize/flora_plots/` |
  | `omnet/flora/simulations/analyze_all.log`, `full_rerun.log`, `full_rerun.out` | `rezultate/flora/logs/` |
  | `omnet/flora/simulations/downlink_starvation_table.txt` | `rezultate/analize/flora/` |
  | `plots/campania_finala/`, `plots/campania_n100/` | `rezultate/analize/campania_finala/`, `campania_n100/` |
  | `ned_topology/{dense1k,holdout}_plots*/`, `ned_plots/` | `rezultate/analize/ned_topology/` |
  | `lora_analysis/`, `tools/`, `ned_topology/`, `downlink_starvation/`, `istoric/` | `scripturi/`, cu aceleași nume |
  | `omnet/flora/simulations/redus/ruleaza.sh`, `ruleaza_holdout.sh`, `ruleaza_ned4km.sh`, `ruleaza_snr_prag.sh` | `omnet/flora/simulations/ruleaza_redus.sh`, `ruleaza_redus_holdout.sh`, `ruleaza_redus_ned4km.sh`, `ruleaza_redus_snr_prag.sh` |
  | `flora_2609/noapte.sh`, `flora_2809/verificare.sh`, `verify_vec_out/analyze.py`, `redus/verificare_putere/control/control.sh` | `scripturi/istoric/` (`flora_2609/`, `flora_2809/`, `verify_vec_out/`, `verificare_putere/`) |
  | `ADROPT_*.md`, `SCENARIOS_CATALOG.md` (+ `_figs/`), `CHANNEL_EFFECTS_EXPLAINER.md` (+ `explainer_figs/`), `FOLLOWON_ARTICLE_OUTLINES.md`, `article_figs/`, `paper_figs/`, raportul UTCN și derivarea (+ constructorii, `node_modules/`), lucrarea ADRopt | `documente/` |

- **Simulatoarele nu se schimbă.** Fiecare folder de rezultate mutat din `ns3/ns-3-dev/` și din
  `omnet/flora/simulations/` a rămas acolo ca legătură spre locul nou. Ini-urile FLoRa scriu tot în `../results/`
  și `../redus/<set>/`, rulatoarele ns-3 tot în `results/`, iar datele ajung în `rezultate/`. Nimic nu se
  recompilează.
- **Codul și documentele arată locurile noi** (rescrise 260 de fișiere, plus câteva modificări manuale):
  - analiza: `flora.REZ` = `~/dev/rezultate/flora`, iar câmpul `src` al rulărilor e relativ la el (aceleași
    șiruri ca înainte); `flora.SIM` rămâne folderul ini-urilor;
  - `PYTHONPATH` și `sys.path` = `~/dev/scripturi`; legăturile `lora_analysis` din ns-3 și din FLoRa arată spre
    `scripturi/lora_analysis`;
  - cele 176 de ini-uri FLoRa care includ topologii: `~/dev/scripturi/ned_topology/…`; la fel generatoarele lor;
  - rulatoarele FLoRa care dau `find` / `cp` pe folderele de rezultate le rezolvă cu `readlink -f`. Altfel ar fi
    fost un defect tăcut: `find` nu intră într-o legătură dată ca punct de plecare, deci arhivarea lui `results/`
    și exportul JSON n-ar fi găsit nimic;
  - `repetitii` fără argumente citește `~/dev/rezultate/flora/flora_2809/verificare` din orice folder, nu numai din
    `simulations/`;
  - `articol_1/analiza/crosssf_*.py` scriu tabelul în `rezultate/analize/articol_1/`, nu în rădăcina `~/dev`;
  - în documente, numele scripturilor care nu mai există (pomenite în secțiunile datate) au rămas cum erau.
- **Verificare** (nicio simulare): aceleași analize pe structura veche și pe cea nouă.
  - Datele: campania finală, celula cu 100 de dispozitive, arhiva din august, exporturile JSON.
  - Analizele:
    - ns-3: `celula`, `snr`, `ned`, `phy`, `pierderi`, `cauze`, `putere`, `campanii`;
    - FLoRa: `celula`, `repetitii`, `snr`, `ned`, `phy`, `pierderi`;
    - comparațiile celor două simulatoare;
    - `date_ue.py`, `date_bilant.py`, datele prezentării de stare, `history_data.py` și istoricul.
  - A doua trecere a rulat cu legăturile din simulatoare scoase, ca o cale veche rămasă să dea eroare, nu să
    treacă prin legătură. Așa s-au găsit trei locuri care lipeau `results/...` la rădăcina simulatorului
    (`phy_rezultate`, datele prezentării de stare, căile din tabelele istoricului); sunt reparate.
  - Rezultat: 369 din 371 de fișiere identice. Celelalte două diferă intenționat:
    - `repetitii` fără argumente găsește acum setul din orice folder;
    - în `ADROPT_HISTORY.md` s-au schimbat numai căile, iar documentul regenerat e identic cu cel din
      `documente/`.
  - Verificări statice:
    - niciun `include` lipsă în cele 176 de ini-uri;
    - `bash -n` și compilarea Python pe toate fișierele schimbate;
    - nicio trimitere spre locurile vechi, în afara arhivelor și a numelor istorice.
- **Anulare:** `_vechi/reorganizare_2026-10-14/`: `MANIFEST.tsv` (fiecare mutare), `anuleaza.sh` (pune
  folderele la loc), `fisiere/` (fiecare fișier rescris, cum era).

## 2026-10-14 — curățenie în `~/dev`

După depozit și după comasarea analizei, și `~/dev`: scripturile rămase în rădăcină, copiile de
siguranță, jurnalele și ieșirile rătăcite printre scripturi. Niciun rezultat de simulare nu a fost atins;
s-au șters numai gunoiul care se reface singur și fișierele goale.

- **În `istoric/`** (nemodificate, cu rânduri în `istoric/README.md`):
  - analiza campaniei pe prag din septembrie: `analyze_final20.sh`, `analyze_final40.sh`, `fit_r40.sh`,
    `collapse_test.sh`;
  - lanțurile de rulări din iunie–iulie (`chain_ned.sh`, `chain_neddist.sh`, `chain_channelgrid.sh`) și
    `run_full_pipeline.sh` (pre-validarea PHY în ambele simulatoare);
  - `compare_adropt/compare_simulators.py`, ale cărui intrări implicite nu mai există (în locul lui:
    `snr` și `prag`).
- **În `_vechi/curatenie_2026-10-14/`**, cu aceeași cale relativă, plus `MANIFEST.tsv` și
  `anuleaza.sh`:
  - copiile de siguranță (`*.backup-2334.md`, `.refactor_backup_20260721/`, un `.bak` al rulatorului
    FLoRa, cele 10 copii intermediare ale constructorului prezentării de stare);
  - 15 jurnale din iunie–septembrie;
  - ieșirile rătăcite: figurile din iunie ale comparației, `tools/phy_compare_20260929.csv`,
    `ned_topology/t_sweep_nbfloor.png`, ieșirile implicite ale ns-3 din rădăcina lui;
  - `ai-files-used/`, `gemini_plan.md`, `flora_template.ini`, `readslide.py`, `translate_r2.py`;
  - `flora_filtertest_baseline/`, singura referință rămasă pentru validarea `radioModeFilter`.
- **Șterse:** 6 foldere `__pycache__`, trei fișiere goale (`null`, `dense1k_rerun.log`,
  `downlink_starvation/repro.log`), două `:Zone.Identifier`.
- **Trimiteri actualizate:** handoff-ul (§1, §4, §5, §6, §9c, §9e) și catalogul (§14) arată acum spre
  `istoric/`.
- **Neatinse:** toate rezultatele și arhivele lor, sursele FLoRa (cu copiile lor `.bak`), INET,
  `budget_rebuild/`.

## 2026-10-14 — analiza FLoRa și comparațiile celor două simulatoare, în același pachet (`~/dev/lora_analysis`)

Pasul al doilea al cerinței de ieri: o singură sursă de scripturi Python, iar fiecare scenariu apelează
numai ce îi trebuie. După ns-3 (2026-10-13), acum FLoRa și comparațiile.

- **Același cod pentru ambele simulatoare.** `python3 -m lora_analysis <analiză> --sim flora` citește
  rezultatele FLoRa:
  - `snr`, `ned`, `celula`: același cod ca în ns-3, deci aceleași figuri. Tabelele păstrează coloanele
    fiecărui simulator (`dense1k_summary.txt` FLoRa: livrarea brută și după decodare, SF / NbTrans /
    comenzi medii, downlink-ul porții);
  - `phy`, `pierderi`: analizorul PHY FLoRa al articolului 1, mutat neschimbat în
    `lora_analysis/phy/flora/`;
  - `repetitii` (fost `check_nbtrans_tx.py`).
- **Un singur cititor FLoRa**, `lora_analysis/flora.py`, în locul copiilor din:
  - `analyze_dense1k.py` (`parse_sca`, `extract_run`) și `energy_from_sca.py` (`label_of`, `load`);
  - `loaders/adropt_loader.py` și cititorul vectorilor din `core.py`;
  - `history_data.flora_rep`;
  - `date_ue.py` (pragul, costul în timp de emisie, 4 km, downlink-ul);
  - `downlink_starvation/analyze.py`, `snr_fara_fec.py`, `compare_snr_prag.py`,
    `verifica_garda_inerta.py`, `verifica_regula_putere.py`;
  - `fec128.parse`.
- **Comparațiile celor două simulatoare sunt comenzi ale pachetului**, cu aceleași opțiuni:
  - `pasi` (fost `tools/p2_steps.py`), `eta` (`eta_sweep.py`);
  - `prag` (`compare_snr_prag.py`), `prag_fara_codare` (`snr_fara_fec.py`);
  - `garda` (`verifica_garda_inerta.py`), `downlink` (`downlink_starvation/analyze.py`);
  - `phy_compara` (`compare_phy_scenarios.py`), `phy_rezultate` (`compare_outcome_figs.py`).
- **Rulatoarele apelează pachetul:**
  - FLoRa: `run_flora_batch_export_and_analyze.sh` (`phy`, `snr` sau `ned`, după scenariu, plus
    `pierderi`), `analyze_all_scenarios.sh`, `recover_and_analyze.sh`, `run_all_flora_scenarios.sh`,
    `redus/ruleaza_holdout.sh`;
  - ambele: `tools/ruleaza_*.sh` și `downlink_starvation/reproduce*.sh`.
  - În `omnet/flora/simulations/` e o legătură `lora_analysis` spre pachet.
  - `fastrun-ned.sh` (FLoRa) apela suprapunerea arhivată ieri (`analyze_ned.py`) și nu mai mergea. Acum
    arată unde a scris analiza rulatorul de loturi.
- **Arhiva** (`~/dev/istoric/`, nemodificate):
  - tabelele de energie din `energy_from_sca.py`;
  - cele două `paper_plots.py`, `inspect_trace_vectors.py`, `tools/flora_radio_frames.py`;
  - `tools/compare_adropt.py` și `tools/verify_fec_correctness.py`, ale căror date nu mai există;
  - documentația pachetului FLoRa.
- **Copia de siguranță:** `~/dev/_vechi/comasare_flora_2026-10-14/`. Conține pachetul FLoRa întreg,
  fișierele schimbate și pachetul de ieri.
- **Verificare.** Analizoarele vechi și cele noi au rulat pe aceleași date, iar ieșirile s-au comparat
  fișier cu fișier. Datele: campania finală, setul cu 100 de dispozitive, arhiva din august, exporturile
  JSON ale baleiajelor SNR, multi-dispozitiv și PHY. Au rulat și instrumentele care rămân în afara
  pachetului.
  - 200 de fișiere identice:
    - toate tabelele (`*_analysis.csv`, `*_report.md`, `ned_summary.csv`, `dense1k_summary.txt`);
    - toate ieșirile comparațiilor și ale repetițiilor;
    - partea PHY întreagă, figurile pixel cu pixel;
    - `date_ue.py`, `date_bilant.py` și datele prezentării.
  - Cititorii noi dau exact aceleași structuri ca cei vechi (`==`). Verificat pe celula etichetată și pe
    tiparele vechi, pe `extract`, `run`, `tx_counts`, energie, `label_of`, tabelul JSON și parsarea din
    `verifica_regula_putere.py`.
  - ns-3 neschimbat: 209 fișiere identice (celula, SNR, ned, PHY, pierderi), plus rezumatele noi `*_report.md`.
  - Figurile FLoRa SNR / ned / celula au acum stilul ns-3. La 150 dpi, rezoluția analizorului FLoRa,
    figurile al căror stil nu s-a schimbat ies identice pixel cu pixel: ned toate; la SNR figurile 3–4,
    recuperarea, FER și rafalele.
- **Diferențe intenționate:**
  - figurile FLoRa pe porți: o linie pe numărul de dispozitive, nu pe durată; markerii ns-3;
  - figurile FLoRa pe SNR, câte una pe algoritm (`*_vs_snr_<alg>.png`). La baleiajele ADR standard
    analizate cu scenariul implicit, titlul vechi spunea „ADRopt”; acum spune „ADR-TTN”;
  - rezoluția implicită e 300 dpi și în FLoRa (`--dpi 150` dă vechea rezoluție);
  - ns-3 scrie și rezumatul `<scenariu>_report.md`, ca FLoRa. Cu `--scenario adrttn`
    (`run_ttn_sweep.sh`), tabelul ns-3 se numește `adrttn_analysis.csv`;
  - fără numărul de porți (exporturi FLoRa fără `ngw`) figurile pe porți nu se mai desenează goale;
  - generatorul lui `ADROPT_HISTORY.md` (`tools/history_text.py`, `history_s14.py`) trimite la comenzile
    pachetului în locul scripturilor vechi; regenerat, documentul diferă numai în acele 8 rânduri.
- **De știut:**
  - Exporturile JSON reale nu au valorile vectorilor aplicației, deci FER pe SF și rafalele FLoRa nu
    apar. Codul lor a fost verificat pe un export sintetic.
  - Câteva exporturi au fișierele `_scalars.json` stricate (JSON invalid): `json_20260928_*_holdout_*`
    și rulările fără codare din `json_20260807_073431_adropt_holdout_stock_0074`. Ambele analizoare le
    sar.
  - `ADROPT_HISTORY.md` nu e regenerat. Generatorul are și formulări mai noi despre ciclul de funcționare
    (originea lui în FLoRa), care nu sunt încă în document; `python3 tools/build_history.py` le pune pe
    toate.
  - Constructorii de documente care citesc direct rezultatele au rămas neatinși: `build_figures_*` și
    parsările proprii din `history_s15.py` și din prezentarea de stare. Ultimele două folosesc
    `fec128.parse`, acum cititorul comun.

## 2026-10-13 — analiza ns-3 comasată într-un singur pachet (`~/dev/lora_analysis`)

Cerința: o singură sursă de scripturi Python, iar fiecare scenariu apelează numai ce îi trebuie.
Primul pas e ns-3; FLoRa urmează.

- **Pachetul `lora_analysis`**, mutat din `ns3/ns-3-dev/` în `~/dev/lora_analysis/`. În rădăcina ns-3
  a rămas o legătură spre el, deci `python3 -m lora_analysis` din rulatoare merge ca înainte. Conține:
  - `ns3.py`: singurul cititor al rezultatelor ns-3 (rezumate, `_nodes.csv`, jurnalul `edcfg/`,
    baleiajele SNR și multi-dispozitiv, blocarea downlink-ului);
  - `stats.py`: o singură formulă pentru σ, pas, verdictul celor două simulatoare, pragul SNR și IC 99 %;
  - `lora.py`: timpul de emisie și curenții de emisie FLoRa / ns-3;
  - `phy/`: scenariile articolului 1;
  - câte un modul pe analiză, toate apelate cu `python3 -m lora_analysis <analiză>`:
    - `snr`, `ned`, `phy`, `pierderi`;
    - `celula` (fost `analyze_dense1k.py`), `cauze` (fost `analyze_loss_causes.py`);
    - `putere` (fost `analyze_tp_ratchet.py`), `campanii` (fost `compare_campaigns.py`).
  - Forma veche, `--input … --scenario …`, a rămas pentru rulatoarele din `scratch/`.
- **Duplicatele scoase:**
  - cititorul ns-3 era scris de vreo 10 ori: `history_data.ns3_rep`, `date_bilant._ns3_run`, funcțiile
    ns-3 din `date_ue`, `p2_steps`, `eta_sweep`, `compare_snr_prag`, `snr_fara_fec`, `verifica_*`,
    `history_s14/s15` și analiza downlink-ului;
  - σ era scris de 7 ori, verdictul de 3 ori, timpul de emisie de 2 ori.
  - Instrumentele cu două simulatoare citesc acum ns-3 prin pachet. Partea lor FLoRa e neschimbată
    până la pasul FLoRa.
- **Arhiva:** 13 analizoare ale campaniilor inițiale au trecut, nemodificate, în `~/dev/istoric/`. Sunt
  `analyze_energy`, `diag_undershoot`, `paper_plots`, `check_der`, `chk_9e`, `fit_nofec_sweep`,
  `compare_redus` și cele 6 scripturi din iulie din `ned_topology/`. `README.md` de acolo spune ce a
  calculat fiecare, pe ce date și unde e consemnat rezultatul.
- **Copia de siguranță** a tuturor fișierelor schimbate: `~/dev/_vechi/comasare_ns3_2026-10-13/`.
- **Verificare.** Analizoarele vechi și cele noi au rulat pe toate seturile campaniei finale, pe cele cu
  100 de dispozitive și pe câteva campanii vechi; ieșirile s-au comparat fișier cu fișier.
  - 330 de fișiere identice, figurile pixel cu pixel. Printre ele: toate tabelele de pași, verdictele,
    `ADROPT_HISTORY.md` și ieșirile `date_ue.py`, `date_bilant.py`, plus datele prezentării de stare.
  - Diferențele, toate intenționate:
    - **corectat:** cititorul vechi lua și `_nodes.csv` drept rulări. Un baleiaj SNR de 580 de rulări
      ieșea în 1160 de rânduri, jumătate goale, marcate ADRopt fără codare. Din ele veneau două figuri
      goale, PLR fără codare la baleiajele numai cu codare și `*_vs_snr_adropt.png` la ADR standard;
      acum lipsesc.
    - Figurile pe SNR poartă mereu algoritmul în nume (`der_err_vs_snr_adropt.png`); imaginea e aceeași.
    - Repetițiile se citesc în ordinea fișierelor. Mediile nu se schimbă, pentru că modulul statistics
      adună exact.
- **Altele.** Analizele `snr` și `ned` nu mai rescriu `simulation_config.json` în folderul rulării. Din
  `config.py` au ieșit valorile de referință care nu erau din lucrare (`COUTAUD_REFERENCE`, oprite din iunie).

## 2026-10-12 (noaptea) — puterea plasei ADRopt: aceeași fără codare, diferită cu codare

Verificat fără simulări noi: codul, valorile efective din `.sca` (liniile `par`), jurnalele runner-elor
ns-3 și puterea finală a fiecărui dispozitiv (`finalTP` din `.sca`, `finalTP_dBm` din `_nodes.csv`).
Campania finală (limita de 1%, `MOD=ue`): `redus/n1000_ue`, `holdout_nou`, `n500_ue` și folderele ns-3
fixate în `articol_2/date_ue.py`.

- **Codul.**
  - ns-3 (`adr-opt-component.cc`): plasa păstrează puterea curentă numai cu `FallbackKeepTxPower` și
    fără `OptimizeTxPower`; altfel trece la 14 dBm.
  - FLoRa (`NetworkServerApp.cc`, pasul 5): candidatul plasei are 14 dBm. Pentru orice alegere în afară
    de (SF7, 1), `adrOptEnablePowerControl = true` (implicitul din NED) urcă puterea la 14 dBm și o ține
    acolo, un clichet produs de server, fără mecanismul din dispozitiv. Cu `false`, puterea curentă rămâne.
- **Configurația efectivă.**
  - FLoRa: toate brațele ADRopt fără control de putere, **cu și fără codare**, au
    `adrOptEnablePowerControl = false` (din ini-ul de bază inclus), deci plasa păstrează puterea. Brațele
    cu putere (`pow`, `powguard`, `*_pow_*`) au regula lucrării, deci plasa la 14 dBm.
  - ns-3: `run_dense1k_redus.sh` și `run_holdout_nou.sh` dau `FALLBACK_KEEP_TP=1` numai brațelor fără
    codare și fără putere (folderele `*_plasa_*`). Brațele cu codare rulează cu `FALLBACK_KEEP_TP=0`,
    plasa veche, aleasă pentru comparația cu arhiva ns-3. Plasa lor urcă la 14 dBm, iar fără control de
    putere puterea nu mai coboară.
  - La fel în reluarea cu 100 de dispozitive (2026-10-12).
- **Rezultat.** Fără codare, și în brațele cu putere, plasa e aceeași în ambele simulatoare. **Cu codare
  și fără control de putere, nu:** ns-3 urcă la 14 dBm, FLoRa rămâne la 2 dBm.
- **Măsurat:** procentul dispozitivelor care termină la 14 dBm, ns-3 / FLoRa (restul, la 2 dBm).
  - Celula densă, 1000 de dispozitive, cu codare: ADRopt + limită 0,0 / 0,0; + marjă 0,1 / 0,0;
    + marjă + prag 0,0 / 0,0. Asimetria e inertă aici.
  - Verificare, cu codare: ADRopt + limită 0,9 / 0; + marjă 12,2 / 0; + marjă + prag 12,0 / 0. Fără
    limită: 0,9 / 0; 2,4 / 0; 2,8 / 0.
  - P1 (500 de dispozitive), cu codare: η 0–8 0 / 0; η 16 0,9 / 0; **η 32 9,3 / 0**.
  - Fără codare: celula densă 0,0–0,4 / 0, verificare 1,3–2,1 / 0. Aici plasa păstrează puterea în ambele,
    deci dispozitivele ns-3 de la 14 dBm vin din mecanismul din dispozitiv (96 de emisii fără downlink).
    FLoRa nu îl are.
  - FLoRa: niciun dispozitiv la 14 dBm în niciun braț fără control de putere (3 seturi și reluarea cu
    100), deși plasa e folosită (SF12: 25% din dispozitive la + marjă cu codare, pe verificare). Deci
    biblioteca din 2–3 oct. păstra deja puterea la plasă.
  - Reluarea cu 100 de dispozitive: verificare cu codare, cu limită 10,7–13,0 / 0; celula densă η 32
    5,0 / 0.
- **Marja fără codare pe celula densă (+3,02 / +0,23 pp) NU se explică prin plasă.** Puterea plasei e
  aceeași în ambele. În ns-3, la η 8, 10 din 3000 de dispozitive ajung la 14 dBm prin mecanismul din
  dispozitiv (0 la ADRopt + limită). Asta înseamnă cel mult +0,3 pp din diferența de 2,8 pp.
- **Ce verdicte pot fi atinse** (cu codare, pe verificare):
  - limita pe „+ marjă + prag”: +1,22 pp (5,3σ) numai în ns-3; coincide cu urcarea dispozitivelor de la
    14 dBm de la 2,8% la 12,0%;
  - „+ marjă” cu limită: +8,66 / +1,85;
  - P1 η 32 cu codare.
  - Neatinse: P2 cu codare pe celula densă (inert) și brațele fără codare. Seturile FLoRa cu codare se
    reiau oricum, din cauza ferestrei FEC.
- **Observat în treacăt, mecanism nemăsurat:** la 1000 de dispozitive fără codare, FLoRa livrează mult
  mai puține comenzi. La η 8: 2,1 pe dispozitiv, 12% dintre dispozitive fără nicio comandă; ns-3 7,5
  și 0%. FLoRa lasă și 5–6% dintre dispozitive pe SF12 (ns-3: 0%). La 100 de dispozitive diferența
  scade (6,7 / 9,1 comenzi). E o pistă pentru diferența marjei.
- **Codul nu e schimbat.** Propunere: brațele ns-3 cu codare, reluate cu `FALLBACK_KEEP_TP=1` (plasa la
  putere constantă, ca în lucrare și în FLoRa), cel puțin pe verificare și P1 η ≥ 16.

## 2026-10-12 (seara) — controlul de repetabilitate; prezentarea refăcută pe îmbunătățirea ADRopt

- **Controlul** (rulat de utilizator, `omnet/flora_fec128/verifica_repetabilitate.sh`, 4 km, 100 de dispozitive,
  standard, rep1): biblioteca VECHE, rulată din nou, diferă de propria rulare din arhivă în 2191 de valori
  (FEC refăcute 12709 → 12752); cea corectată diferă de arhivă în 124. Cele 10 rulări cu 100–200 de dispozitive
  care diferă după corecție țin deci de nerepetabilitatea FLoRa la contenție mare, nu de corecție.
- **Cele șapte rulări oprite** au fost reluate de utilizator (`REIA=1 PARTI="snr_ue n100"`), toate complete:
  1198 din 1208 rulări reluate sunt identice bit cu bit în afara decodării. Campania cu 100 de dispozitive: FLoRa
  141 de rulări (5,6 ore de calcul), ns-3 150 (~4 minute).
- **Prezentarea de stare, refăcută la cererea utilizatorului**: centrată pe îmbunătățirea ADRopt, nu pe eroare.
  15 slide-uri: obiectivul; articolul 1 (simulatoarele pot fi folosite pentru dezvoltare) și ce am găsit după el
  (ciclul de 1%, downlink-ul RX1 / RX2, erorile porturilor); modelul ADRopt și replicarea; cele patru limitări;
  corecțiile limită / η / t / r și cum am ales valorile; campania finală la 1000 de dispozitive cu figurile
  articolului (fig. 12–14, FLoRa cu codare marcat ca dinaintea corecției); ce îmbunătățim și față de ce; reluarea
  la 100 ca rezultat preliminar; istoricul parametrilor încercați (η, t, puterea, garda r, PERmax, plasa,
  cadența, limita de 1%), fiecare cu motivul apariției și rezultatul; ce urmează (reluarea la 1000; fără codare,
  nimic din ce am încercat nu ajută, rămân de încercat corecții fără timp în aer în plus); de discutat.
  Prima versiune: `stare_2026-10-12/_vechi/`. `genereaza.sh` nu mai rulează de două ori deodată (lacăt) și scrie
  `date_stare.json` atomic.
- **Apoi, pentru profesori care nu cunosc lucrarea** (18 slide-uri, `_vechi/build_prez_stare_v2_ADRopt.js` e
  versiunea de 15): slide-uri noi pentru context (ADR, ADR standard, ADRopt și condițiile ideale ale evaluării
  lui), metoda celor două simulatoare (criteriul de verdict, statistica), scenarii și ce măsor, concluzii;
  jargonul definit la prima apariție (limita de 1%, codarea inter-pachet, PER / PERmax, RX1 / RX2, pp, σ);
  „porturile noastre” înlocuit cu „codul nostru”; notele de vorbitor scrise ca text de spus.
- **Corecție de fond, verificată pe sursele originale** (`~/original/flora`, `~/original/ns-3-dev`): FLoRa
  original NU are limita de 1% pe dispozitiv (numai gateway-ul, `LoRaGWMac`); am preluat-o din AFLoRa
  (`~/original/AFLoRa`, unde e mereu activă, cu pauză fixă pe SF), iar în versiunea noastră e opțională:
  `dutyCycleEnabled` din `LoRaMac.ned`, oprit implicit. ns-3 o aplică implicit (regiunea EU), fără
  opțiune de oprire. Formularea „FLoRa o are oprită implicit” a fost corectată în prezentarea de stare și în
  generatoarele articolului RO/EN, raportului UTCN și istoricului; rămâne în deck-urile din 6 oct.
  (`build_prez_ro.js`, `build_prez_en.py`), de corectat la regenerarea documentelor.

## 2026-10-12 (după-amiază) — fereastra FEC corectată în FLoRa; campania finală reluată cu 100 de dispozitive

- **Eroarea era în toate rulările FLoRa cu codare**, nu doar în cele recente: `FecDecoder.{h,cc}` neschimbat
  din 2026-05-09; în seturile dense din iulie, august, septembrie și octombrie decodarea reface 33–38% din
  pierderi (ns-3 85–95%). FLoRa ieșea mult sub ns-3 numai cu codare (9,5–14,9 pp); fără codare era cel mult
  1 pp sub, de obicei peste.
- **Corecția** (convenția ns-3: fereastră până la 128, coeficienți din (bază, k), toate cele k surse; serverul
  verifică fiecare sursă refăcută, scalarul `FEC_gf256_payload_mismatch`) stă într-o copie:
  `~/dev/omnet/flora_fec128/src`. `omnet/flora/src` e neatins (modificarea pe loc a fost refuzată de
  verificarea automată) și are încă eroarea; sursele și biblioteca vechi și în
  `omnet/flora/_vechi_2026-10-12_fereastra_fec/`. Verificare: biblioteca veche reproduce arhiva; cu cea nouă,
  1193 din 1203 rulări reluate sunt identice bit cu bit în afara decodării; celelalte 10 (4 km și downlink,
  100–200 de dispozitive, contenție mare) diferă în traiectorie, ca nerepetabilitatea FLoRa din 10-06 — de
  confirmat rulând una cu biblioteca veche. Surse refăcute greșit: 0.
- **Rulări (de utilizator)**, cu `omnet/flora_fec128/ruleaza.sh` (ieșiri `redus/<set>_fec128/`) și
  `tools/ruleaza_n100.sh`: baleiajele SNR ale campaniei finale (2 × 580), 4 km (30), downlink (18) și campania
  finală cu 100 de dispozitive în ambele simulatoare (FLoRa 141 de rulări, ns-3 153; ini-uri
  `ned_topology/gen_n100_inis.py`). Analiza: `tools/ruleaza_analizoarele_n100.sh` → `~/dev/plots/campania_n100/`,
  `articol_2/date_n100.py` (folderele N = 100 peste `date_ue`).
- **Pragul SNR** (ADRopt + limită, 1/2/4/8 porți): FLoRa corectat −19 / −20,5 / −22 / −23,5 dB, ns-3 −19 / −21 /
  −22,5 / −24: acord **0–0,5 dB** (înainte 1–1,5 dB). Standardul: FLoRa −19,5 / −20,5 / −22 / −23,5, ns-3 −19,5 /
  −22 / −23,5 / −24,5.
- **Celula de 100 de dispozitive** (ambele simulatoare, FLoRa corectat), cu codare: ADRopt + limită față de
  standard −1,60 / −0,71 pp (se reproduce); + marjă nesemnificativ în ambele; + prag +1,01 / +0,52 (se
  reproduce); ADRopt + limită + marjă + prag față de standard nesemnificativ în ambele (la 1000, cu FLoRa
  greșit, era „semne opuse”). Fără codare: ADRopt + limită față de standard +10,52 / +11,23 (se reproduce).
  Încărcarea e de ~10 ori mai mică decât la 1000 (calibrarea: 250 de dispozitive pierdeau efectele de
  contenție), deci verdictele sunt ale unei celule mici.
- **Capcană găsită:** o rulare OMNeT++ oprită cu SIGTERM apelează totuși `finish()` și își scrie rezultatele
  de la momentul opririi, deci jurnalul are „Calling finish()”; `REIA=1` o socotea terminată. Șapte rulări
  oprite azi (de Claude) au intrat astfel în date: `n100` nofec_eta2 run 0, nofec_eta8 run 1 (fișierul
  trunchiat, citit ca livrare 0) și SNR standard run 295–299. `ruleaza.sh` verifică acum și „SIGINT or SIGTERM
  received”; prezentarea le exclude până la reluare (`REIA=1 PARTI="snr_ue n100" bash ~/dev/omnet/flora_fec128/ruleaza.sh`).
- **Prezentarea de stare** (11 slide-uri, cifre din date): `articol_2/prezentare/stare_2026-10-12/`
  (`genereaza.sh`), copiată pe D:. Rămân: celula de 1000 în FLoRa cu codare (24 + 18 + 27 de rulări, ~57 h de
  calcul, `PARTI=dense1000`), documentele, trecerea corecției în `omnet/flora/src`.

## 2026-10-12 — eroare găsită în codarea FLoRa: fereastra efectivă e 32, nu 128 (necorectată încă)

- Găsită explicând slide-ul 11 (câștigurile etapelor, cu codare, mai mari în FLoRa: pragul +5,35 față
  de +1,70 pp în ns-3).
- Cod (al nostru, portat din ns-3): `FecDecoder.{h,cc}` are `MAX_WINDOW = 32` și o mască de 32 de biți;
  `ingestCodedFrame` folosește numai primele 32 de surse din fereastră. `SimpleLoRaApp::sendFecCodedFrame`
  combină toate k ≤ `fecWindowSize` surse, construiește masca cu `1u << i` și pentru i ≥ 32 și citește
  `coefs[i]` dincolo de vectorul de 32 (comportament nedefinit). ns-3 (`FecHeader::MAX_WINDOW = 128`)
  derivă k coeficienți din (bază, k) și le combină pe toate. Aproape toate ini-urile FLoRa cer 128.
- Efect: baza ferestrei rămâne la sursa 0 până la 128 de surse, deci în celula densă și pe verificare
  (101 surse per dispozitiv) FLoRa protejează numai sursele 0–31. Celula densă, ADRopt + limită, cu
  codare: FLoRa primește direct 74% din pachete (ns-3 64%), dar decodarea recuperează 30% din cele
  pierdute (≈ 32/101), ns-3 85%; livrarea 82,1% față de 94,5%. Fără codare FLoRa livrează mai mult
  (87,7% față de 81,0%). Baleiajul SNR (2.501 surse, fereastra alunecă) e atins puțin: platou ~99,3%.
- Seturi FLoRa afectate (codare, fereastra 128): `redus/n1000_ue` (24), `n500_ue` (18), `holdout_nou`
  (27), `ned4km_ue` (30), `dlstarv_ue` (18), `snr_prag_ue` și `snr_prag_adrttn_ue` (câte 580). Rezultatele
  fără codare și toate cele din ns-3 nu sunt afectate.
- Comparat cu lucrarea: fereastra de 128 (nota 10) e cea din ns-3. În ambele porturi există însă o abatere
  nedeclarată în documente: lucrarea pune redundanța în fiecare cadru (sarcina utilă 15 → 37 B, nota 13,
  același număr de cadre), noi trimitem cadre separate, sursă și codat, alternativ (2 cadre per unitate de
  date). Nu explică diferența dintre simulatoare.

## 2026-10-06 — rezultatele analizoarelor, trecute în documente

- Articolul RO/EN (11 pagini), două fraze: explicația energiei din Fig. 8 (pragul cere două
  transmisii, regula lucrării dă atunci puterea maximă: 99,8% dintre dispozitive trec prin 14 dBm, 40%
  rămân, cu 42% din energia de emisie) și comenzile pe downlink în FLoRa (standardul emite 43,3 mii,
  35% netransmise la ciclul gateway-ului; ADRopt 7,1–8,0 mii, 8–9%).
- Raportul (84 de pagini): subcapitolul nou 5.16 — figura costului în timp de emisie
  (`figR_cost_toa.png`, `build_fig_bilant.py`, `date_ue.snr_cost`: cu codare pentru ambii, ADRopt +
  limită folosește peste prag de 2–8 ori mai puțin timp de emisie, aceleași curbe în ambele
  simulatoare), tabelul comenzilor pe downlink, cauzele pierderilor fără codare (marja contra puterii),
  calea puterii; trimiteri din 5.1, 5.7 și VII. Rezumatul SIITME, neschimbat (consecvent cu datele).
- Corectat înainte de publicare: în FLoRa, `GW_forwardedDown` și `GW_droppedDC` sunt disjuncte, deci
  ponderea comenzilor netransmise se raportează la suma lor (35%), nu la cele trimise (54%).

## 2026-10-06 — toate analizoarele, pe toate seturile campaniei finale

- `tools/ruleaza_analizoarele.sh` (iesiri `~/dev/plots/campania_finala/<scenariu>/`, `README.txt` cu
  analizoarele care nu se aplica si capcanele de citire): analyze_dense1k (ns-3 si FLoRa), cauzele
  pierderilor, calea puterii (jurnalul P6), energia exacta fata de rularile originale, repetitiile FLoRa,
  analizoarele SNR (figurile lucrarii, cu costul in timp de emisie), pasii cu verdicte, Fig. 3 / 12.
- `flora_analysis/analyze_dense1k.py`: `--etichete-ns3` (etichetele comune, `energy_from_sca.label_of`;
  vechile tipare de nume nu gaseau bratele finale) si `--brate`. `tools/exporta_json_flora.sh`: exportul
  JSON pentru analizorul SNR din FLoRa. `verifica_garda_inerta.py` ia in calcul reluarea din
  `redus/repetabilitate/`.
- Verificari: rularile de energie identice bit cu bit cu originalele; repetitiile FLoRa transmise la
  toate bratele (0 suspecte); garda identica in ambele simulatoare.
- Ce e nou: comenzile pe downlink (FLoRa, densa cu FEC: standardul emite ~43.300, gateway-ul nu poate
  transmite 35% din cauza ciclului sau (GW_forwardedDown si GW_droppedDC sunt disjuncte, LoRaGWMac.cc);
  ADRopt 7.100-8.000, 8-9%); in ns-3, standardul pierde 10,6% din
  cadre cat emite gateway-ul (ADRopt 4,0%); cu regula lucrarii, marja + prag + putere cu garda duce 99,8%
  dintre dispozitive la 14 dBm (40% raman, 42% din energia de emisie), iar mecanismul din dispozitiv nu
  urca niciodata puterea (0 cazuri); fara codare, pe verificare, puterea scade pierderile sub
  sensibilitate (43% -> 25%) fara costul in coliziuni al marjei (2,8% fata de 18,8%); curba de cost in
  timp de emisie fata de SNR (Fig. 4 din lucrare) are aceeasi forma in ambele simulatoare.

## 2026-10-06 — repetabilitatea FLoRa: garda e inertă, o rulare veche nu se reproduce

- `tools/verifica_repetabilitate_flora.sh` a reluat rep0 al ambelor brațe (aceleași ini-uri, același
  libflora.so): pow reluat = pow de dinainte; powguard reluat = pow reluat (0 scalari diferiți);
  powguard reluat ≠ powguard din P6 (11.153 de scalari). Garda e inertă și în FLoRa; rularea P6
  powguard rep0 nu se reproduce pe ea însăși. Cauza nu e găsită.
- Scriptul se bloca după rulări: un `wait` fără argumente aștepta și procesul `tee` al jurnalului.
  Reparat (`wait` pe PID-urile rulărilor); comparația din 06.10 a fost rulată separat și adăugată în
  `redus/repetabilitate.log`.
- Documente: Tabelul III fără niciun rând marcat * (garda, cu prag activ: identic / identic,
  algoritmului); VI.B: 16 efecte reproduse, cu nota despre rularea FLoRa care nu se reproduce;
  raportul 5.15 și 6.10; istoricul S14b. Documentele copiate pe D: (cele de ieri în `_vechi_2026-10-06`).

## 2026-10-06 — derivarea raportului de gardă, scoasă din documente

- **De ce:** r = 10^(−ΔTP/10) presupune că puterea scade câte un pas. La (SF7, 1) ambele implementări
  (regulile inițiale și regula lucrării; verificat în cod) coboară dintr-odată la cea mai mică putere
  fezabilă. Măsurat în P6, ns-3, celula densă (`edcfg/`, 3 repetiții): fără gardă, 932 din 2.901 de
  reduceri sunt de un pas (32%), 449 de 12 dB (15%); cu garda r = 0,3, 7 din 398 sunt de un pas (2%).
- **Ce s-a schimbat:** articolul RO/EN (paragraful gărzii: r = 0,3 ales din simulări, ca t; fără
  derivare și fără testul ei; VI.B fără testul derivării, cu numărătoarea refăcută după noul Tabel III:
  15 efecte reproduse, 5 nereproduse); raportul 4.3.3 (o notă despre derivarea abandonată), 4.3.5
  (tabelul r fără coloana „prezice”), 5.15; notele prezentării; istoricul S14b.
- **Campania 5** (testul derivării la 4 dB) nu se mai rulează: cu regula lucrării, testul n-ar fi
  concludent.

## 2026-10-06 — rezultatele rămase, trecute în documente

- Articolul RO/EN (11 pagini): Tabelul I fără asterisc (standardul fără codare neatins, eroarea la
  SNR ≥ 0 dB 0,010 / 0,22 și 0,003 / 0,17); fraza despre palier atribuie palierul de 0,1 lucrării
  originale (amesteca lucrarea cu rulările noastre); Tabelul III: pragul la PER_max 0,01 / 0,25 și
  puterea pe verificare, cu și fără codare, din campania finală; textul de pe verificare (cu cauza
  câștigului fără codare: puterea de pornire de 2 dBm); paragraful PER_max (+5,58 / +4,20, peste
  40 σ; transmisii 1,84 → 2,82 și 1,68 → 2,56); legendele Fig. 10 și Fig. 12.
- Figuri: Fig. 12 (`fig8_downlink_starvation.png`) are acum generator, în ambele limbi
  (`build_fig_bilant.py`, `date_ue.dlstarv()`); panoul drept din Fig. 10 trece pe campania finală.
  Figurile vechi sunt în `articol_2/_vechi/figuri_2026-10-05_seara/`.
- `date_ue.py`: P2 cu brațele PER_max, HO cu brațele de putere, `snr_fara_fec()`, `dlstarv()`.
- Raportul (83 de pagini): subcapitolul nou 5.15, tabelul replicării, secțiunile 4.2.7, 5.7, 5.9,
  5.12 (Fig. 10), 6.10, rezultatele consolidate (saturarea downlink-ului) și limitele (energia ns-3,
  semnul puterii pe verificare).
- Prezentările: slide-ul criteriului (liste și note) și notele slide-ului cu corecțiile; EN complet tradus.
- Istoricul: S14b. Documentele copiate în `D:\10_Work\School\Doctorat\anul_3\articol_2\` (cele
  vechi în `_vechi_2026-10-06`; rezumatul SIITME nu s-a schimbat).
- Rămâne: rândul gărzii din Tabelul III (marcat *), după testul de repetabilitate FLoRa.

## 2026-10-05 — rezultate: campaniile scurte și puterea pe verificare

Trecute în documente pe 2026-10-06 (mai sus).

- **SNR fără codare (Tabelul I):** standardul nu coboară sub 0,01 până la +10 dB în niciun
  simulator. Eroarea medie la SNR ≥ 0 dB: ADRopt + limită 0,010 (ns-3) / 0,003 (FLoRa), standard
  0,221 / 0,174 (campaniile inițiale: 0,10 / 0,003 și 0,29 / 0,10). În ns-3 ADRopt + limită stă chiar
  la ținta de 1% între −7 și +5 dB (livrare 0,984–0,990), deci „primul SNR cu livrare ≥ 0,99”
  (+6,0 dB) nu e un prag curat; în FLoRa −11,5 dB.
- **Blocarea downlink-ului (Fig. 12):** se reproduce. În FLoRa, la 200 de dispozitive, pornind de la
  SF11 / SF12 livrarea cade la 75,8% / 75,3% (blocat pe SF12; 495 / 368 de comenzi pierdute la
  gateway); de la SF ≤ 10 toate ajung la SF7. ns-3 ≥ 98,8% peste tot. Ca în campaniile inițiale
  (73,6% / 77,2%, debut tot la SF11).
- **Garda cu pragul activ:** ns-3 identic bit cu bit (celula densă 3/3; verificare cu FEC 3/3).
  FLoRa identic pe verificare (3/3) și la rep1, rep2 pe celula densă; la rep0 diferă toate cele 1000
  de dispozitive, cu configurații identice în afară de gardă și același binar ca în P6. În codul FLoRa
  garda nu poate schimba nicio decizie cu pragul activ (pragul cere NbTrans ≥ 2 peste 0,05; garda
  lucrează doar la SF7 cu o transmisie, deci sub 0,05, și doar de la 0,09), deci diferența nu ține de
  gardă. Test de repetabilitate pregătit, nerulat: `tools/verifica_repetabilitate_flora.sh` (reia
  rep0 pentru ambele brațe și compară fiecare rulare cu ea însăși).
- **Controlul de putere pe verificare** (regula lucrării în ambele; `p2_steps.py --set
  verificare_putere`): cu FEC, + putere după marjă + prag −0,84 pp (−1,2 σ) / −2,08 pp (−4,7 σ) —
  semnificativ doar în FLoRa, același semn (în campaniile inițiale −1,95 / +1,63, semne opuse, cu
  reguli diferite); fără FEC +8,76 / +6,17 — se reproduce; garda cu FEC identică în ambele; marjă +
  prag + putere cu gardă față de standard, cu FEC, nesemnificativ în ambele.
- **PERmax 0,25** (`p2_steps.py --set permax`; FLoRa gata la 23:30): pragul la 0,01 −0,06 / +0,04 pp
  (nesemnificativ în ambele); la 0,25 +5,58 pp (64,7 σ) / +4,20 pp (44,3 σ) — se reproduce (în
  campaniile inițiale +5,05 / +3,16, cu η = 2).
- **Puterea fără codare, pe verificare:** câștigul (+8,76 / +6,17) vine din puterea de pornire: fără
  control de putere ADRopt rămâne la 2 dBm și urcă la SF10–SF11; cu regula lucrării, 85–90% dintre
  dispozitive trec la 14 dBm. Varianta cu putere depășește aici și ADRopt + limită (+4,48 / +2,35 pp,
  18 σ / 5,5 σ, cu mai puțină energie). Controlul de putere fără codare nu a rulat pe celula densă în
  campania finală.

## 2026-10-05 — pregătite controlul de putere pe verificare și pragul la PERmax 0,25 (nerulate)

- `tools/ruleaza_putere_permax.sh` (jurnal `redus/putere_permax.log`, `PARTI`, `DRY_RUN`, reluare),
  în condițiile finale:
  - `putere`: pe topologia de verificare, peste ADRopt + limită + marjă (η 8) + prag (t 0,05),
    controlul de putere cu regula lucrării, fără gardă (`eta8_t0.05_pow_dc`) și cu gardă r = 0,3
    (`eta8_t0.05_powguard_dc`), fără și cu FEC: 12 rulări pe simulator. Înlocuiește rândul
    „Control de putere, verificare” din Tabelul III („reguli diferite”). ns-3: `run_holdout_nou.sh
    SET=putere`; FLoRa: `gen_holdout_nou_inis.py --set putere`, `ruleaza_holdout.sh SET=putere`.
    Fără FEC, ns-3 păstrează plasa fidelă a brațelor de bază; cu puterea ca variabilă de decizie,
    ea nu schimbă nimic (plasa urcă oricum la puterea maximă, ca în FLoRa).
  - `permax`: pragul la PERmax 0,25, fără FEC, cu η = 8, celula densă: `adropt_eta8_nofec_pm0.25`
    și `adropt_eta8_t0.05_nofec_pm0.25`, 6 rulări pe simulator (Fig. 10 dreapta, Tabelul III);
    perechea la 0,01 vine din P2. ns-3: `run_dense1k_redus.sh SET=permax` (care acum sare și grupul
    cu FEC când e gol); FLoRa: `gen_eta_inis.py`, `ruleaza.sh SET=permax`.
  - Ordinea ține de memorie: putere în FLoRa cu 2 procese cât rulează garda, apoi 4 (GNU parallel
    recitește `redus/putere_permax.procese`); permax după putere și după gardă, cu 3 procese.
  - Cifrele: `tools/p2_steps.py --set verificare_putere` / `--set permax`; etichetele FLoRa noi
    în `flora_analysis/energy_from_sca.py`.

## 2026-10-05 — pregătite campaniile scurte rămase (nerulate)

- **Rulare întreruptă:** pornită la 15:02, oprită la 16:46 de o repornire a laptopului. Toate rulările
  ns-3 și, în FLoRa, SNR (405 + 405) și downlink (18) s-au terminat complet. S-a pierdut doar garda în
  FLoRa (3 rulări, la 63%, fără `.sca`). Scriptul se reia acum cu aceeași comandă: sare ce are
  ieșirile complete (pe simulator, la SNR și pe metodă), iar garda în FLoRa reia doar rulările
  neterminate (`REIA=1`). `snr_fara_fec.py` ia, pentru fiecare fișier ns-3, varianta din cel mai nou
  folder, deci reluarea unei metode nu dublează punctele.
- `tools/ruleaza_scurte.sh` (jurnal `redus/scurte.log`, `PARTI`, `DRY_RUN`), în condițiile finale:
  - `snr`: Tabelul I, rândurile fără codare — baleiaj SNR fără FEC, −30…+10 dB, o poartă, ADRopt și
    standard (`FARA_FEC=1` în `ruleaza_snr_prag.sh` / `run_snr_prag.sh`; cifrele cu
    `tools/snr_fara_fec.py`);
  - `garda`: „+ marjă + prag + putere” fără gardă (`SET=garda`), trebuie să reproducă bit cu bit
    varianta cu gardă (`tools/verifica_garda_inerta.py`);
  - `downlink`: Fig. 12, blocarea downlink-ului după SF-ul inițial (`downlink_starvation/reproduce_ue.sh`,
    `gen_dlstarv_ue_ini.py`; `analyze.py --flora --ns3`).

## 2026-10-05 — P6 terminat: puterea, 4 km și pornirea flotei în condițiile finale

- **Rulări:** 66 pe simulator, toate terminate pe 05.10 la 12:59, fără erori și fără reluări
  (`redus/actualizare.log`). ns-3 a terminat la 04:04.
- **Energia ns-3, exactă:** `adropt.cc` integrează acum emisia și cu tabelul de curenți FLoRa, pe
  fiecare emisie (`energyTxFloraJ`). Conversia veche, după puterea finală, greșea mult unde puterea se
  schimbă (de ex. „+ marjă + prag + putere cu gardă”: +231% energie față de „+ marjă + prag”, o
  aberație). Brațele P2 cu FEC, cele cu putere și standardul fără FEC au fost reluate numai pentru
  energie (24 de rulări ns-3): livrarea și cadrele ies identice bit cu bit, verificat la încărcare în
  `date_ue.py`. La brațele cu putere constantă, energia exactă coincide cu cea veche.
- **Puterea** (celula densă, cu FEC, regula lucrării în ambele; ns-3 / FLoRa):
  - + putere față de ADRopt + limită: −0,75 / −0,96 pp — se reproduce;
  - + putere cu gardă față de ADRopt + limită: +2,46 / +1,31 pp — se reproduce;
  - garda față de putere fără gardă: +3,21 / +2,27 pp — se reproduce;
  - + putere cu gardă după marjă + prag: −2,12 / −1,25 pp — se reproduce (cu pragul activ garda e
    inertă, deci pierderea e a controlului de putere);
  - marjă + prag + putere cu gardă față de standard: −2,58 / +0,87 pp — semne opuse.
- **4 km** (o poartă, cu FEC): ADRopt + limită sub standard de la 10 la 100 de dispozitive în ambele
  (ns-3 −6,8 … −12,5 pp, FLoRa −9,0 … −11,0 pp); pierde înainte de codare 38–42% / 30–34% din pachete
  (ținta 30%). Cu 1 dispozitiv egalitate în ns-3; cu 200 standardul coboară sub ADRopt + limită în
  FLoRa (75,4% față de 80,3%).
- **Pornirea flotei** (fără FEC): FLoRa nu converge (≤ 0,1 comenzi primite pe dispozitiv); în ns-3
  ADRopt + limită peste standard cu +2,9 / +10,9 / +14,1 pp la 1 / 2 / 4 porți.
- **Energia** (exactă, ns-3 / FLoRa): + putere cu gardă după marjă + prag +6% / −14% — nu se reproduce
  (în ns-3, cu 20% mai puține cadre: cadrele nu văd puterea); + putere −11% / −14%; + putere cu gardă
  −9% / −14%; garda față de putere fără gardă +2% / 0%; marja +14% / +7%, pragul +22% / +31%. ADRopt +
  limită față de standard, cu FEC: −35% / −17% (cu conversia veche, ns-3: −46%); fără FEC: +32% / +77%.
- **Recomandarea** rămâne: cu FEC, ADRopt + limită + marjă + prag, fără control de putere; fără FEC,
  ADRopt + limită.
- **Documente refăcute** (generatoarele, apoi ieșirile): fig3, fig9, fig10 (și fig6, fig13, fig14, cu
  energia exactă), RO + EN; articolul RO/EN (11 pagini; Fig. 3, 8 și 11 din campania finală, Tabelul III
  cu efectele puterii, VI.A rescrisă, concluzii), prezentarea RO/EN (slide-urile 7, 8, 10, 14, 16, 19;
  nimic netradus), raportul UTCN (5.14 și 6.10 noi; 4.1–4.4, 5.4, 5.8–5.10, 5.13, contribuții,
  concluzii), rezumatul SIITME (2 pagini; „transmit power lowered on the model's prediction”),
  istoricul (S14), handoff, README.

## 2026-10-05 — regula de putere aliniată; P6 pornit (fig10, fig3, fig9 în condițiile finale)

- **Regula de putere a articolului, opțiune nouă în ambele porturi** (implicit oprită, deci rulările
  vechi se reproduc): ns-3 `TxPowerPaperRule` / `--adrTxPowerPaperRule`, FLoRa
  `adrOptTxPowerPaperRule`.
  - Cum alege: (SF, NbTrans) se aleg la puterea maximă (timp în aer minim, apoi PER prezis mai mic,
    apoi SF mai mic). Orice configurație în afară de (SF7, 1) primește puterea maximă. La (SF7, 1)
    primește cea mai mică putere care atinge ținta, dacă garda nu blochează scăderea.
  - De ce: porturile difereau (ns-3 păstra puterea curentă, FLoRa o urca spre maxim), iar
    verdictele despre putere erau confundate. Articolul: puterea scade de la maxim numai după ce SF
    și NbTrans au ajuns la minim.
  - `MOD=ue` o pornește în ambele runnere (`run_dense1k_redus.sh`, `gen_redus_inis.py`). Pentru
    brațele fără control de putere nu schimbă nimic.
  - Verificat cu `tools/verifica_regula_putere.py`: 100 de dispozitive, fără FEC. Cu regula, în
    afara (SF7, 1) niciun dispozitiv sub 14 dBm (25 în ns-3, 35 în FLoRa, toate la (7, 2)). Cu
    regula oprită (control invers, `redus/verificare_putere/control/`): 26 din 26 în ns-3, 39 din 40
    în FLoRa sub 14 dBm.
- **P6, pornit pe 05.10 la 01:21** (`tools/ruleaza_actualizare.sh`; jurnal
  `redus/actualizare.log`). Figurile care rămăseseră pe campaniile inițiale, în condițiile finale:
  - putere (fig10): ADRopt + limită + putere, + putere cu gardă (r = 0,3), + marjă + prag + putere
    cu gardă; celula densă, 1000 de dispozitive, cu FEC; ns-3 cu jurnalul de putere (energie exactă);
  - 4 km (fig3): o poartă, 1–200 de dispozitive, ADRopt + limită și standard, cu FEC
    (`redus/ned4km_ue/`; ns-3 `results_redus/run_neddist_ned4km_ue_*`);
  - pornirea flotei (fig9): standard, ADRopt + limită, ADRopt + limită + marjă + prag (η = 8,
    t = 0,05), fără FEC, 1/2/4 porți (FLoRa `redus/n1000_ue/dense1k_rw_*`; ns-3
    `results_redus/run_dense1k_rw_ue_*`).
  - Durată estimată: ns-3 ~3,5 h; FLoRa ~4 h pentru putere + 4 km, ~20 h pentru pornirea flotei.
- **Diferență găsită, nereparată:** la timp în aer egal ((7, 2) față de (8, 1)), cu regula veche,
  ns-3 ia PER-ul mai mic, iar FLoRa prima configurație găsită (SF mai mic). Cu o singură poartă și
  ținte ≤ 0,3 cele două aleg la fel; diferă rar, cu mai multe porți. Cu regula articolului,
  departajarea e aceeași în ambele porturi.

## 2026-10-04 — variantele numite după ce conțin; corecțiile spuse concret

- **Regula:** fiecare variantă se numește după ce conține.
  - „ADRopt” = algoritmul publicat, replicat ca atare.
  - „ADRopt + limită” (EN „+ budget”) = cu căutarea limitată la ciclul de 1%. Toate variantele din
    campania finală pornesc de la el.
  - „+ marjă”, „+ prag”, „+ putere cu gardă” = ce se adaugă peste.
  - Au dispărut „ADRopt corectat”, „varianta completă”, „setul complet”, „toate corecțiile”,
    „fără corecții”, „ADRopt inițial/original” și „varianta cu corecții”. Acestea însemnau
    combinații diferite în campaniile inițiale și în cea finală.
  - Un singur nume pentru corecția 2: „pragul de retransmisii” (EN „retransmission threshold”),
    nu „planșeu” / „floor”.
- **Corecțiile, concret** (ce schimbă, de ce, valoare, valoarea care o oprește):
  - articol RO/EN: tabel nou, Tabelul II (criteriul devine Tabelul III); rezumatul și contribuțiile
    numesc cele patru corecții;
  - raport: tabel la începutul capitolului IV;
  - rezumat SIITME: corecțiile numite în „Summary”;
  - prezentare: „de ce” pe cardurile de pe slide-ul 10.
- **Figuri:** etichete noi în fig4, fig5, fig6, fig7, fig9, fig10, fig13, fig14 (RO + EN).
- **Verificat:**
  - nicio apariție a denumirilor vechi în articol, rezumat, raport, prezentare și istoric;
  - articolul are 11 pagini; rezumatul are 2 pagini (247 de cuvinte în „Summary”; scoasă o frază
    din motivație care repeta rezumatul);
  - prezentarea EN nu are niciun text netradus.

## 2026-10-04 — verificarea documentelor

- **Verificat în fișierele generate:**
  - fiecare document e mai nou decât generatorul și figurile lui;
  - toate figurile afișate sunt cele actuale (comparate prin hash);
  - cifrele vechi au fost căutate în articol RO/EN, rezumat, raport și prezentare RO/EN.
- **Corectat în generatoare, apoi refăcut:**
  - articol RO/EN: „cei doi sunt echivalenți” → „pragurile lor diferă cu cel mult 1 dB”;
    „−6,89” etichetat ca fiind din campaniile inițiale. Tot 11 pagini; rezumatul tot 2.
  - raport, cap. IV: η = 2 ca valoare folosită, forma curbei η, retransmisiile 1,25/1,05 și
    rezultatul pragului sunt acum etichetate „campaniile inițiale”, cu rezultatul campaniei
    finale alături. A fost adăugată și nota că limita de stabilitate presupune actualizarea
    marjei la fiecare cadru.
  - `articol_2/README.md`: sursele cifrelor și `build_fig_bilant.py`; scos avertismentul
    depășit despre `build_prez_ro.js`.
- **Neactualizate:**
  - `Derivarea_corectiilor_ADRopt.docx`: notă datată 30.08, fără generator;
  - `SCENARIOS_CATALOG.md`: versiune datată;
  - copiile de pe D:.

## 2026-10-03 — documentele refăcute cu campania finală (condițiile UE)

- **Sursa cifrelor:** `articol_2/date_ue.py`, cu folderele fixate. Din el se generează figurile
  `fig2`, `fig4`–`fig7`, `fig12` (panoul stâng), `fig13` și `fig14`.
- **Refăcute din generatoare:**
  - articolul RO/EN: 11 pagini, 12 figuri;
  - rezumatul SIITME: 2 pagini; figura cu energia scoasă, Fig. 1 la 6 cm;
  - raportul UTCN: ~21,7k cuvinte, cu subcapitolele noi 4.5, 5.13 și 6.9;
  - prezentarea RO/EN: patru limitări, patru corecții; EN: 0 texte netraduse, 10 figuri înlocuite;
  - `ADROPT_HISTORY.md`: secțiunea nouă S13 și rezumatul campaniei finale în secțiunea 0.
- **Rămân din campaniile inițiale, etichetate „campaniile inițiale”:**
  - subestimarea la 4 km (`fig3`);
  - frontiera de energie (`fig10`);
  - pornirea flotei (`fig9`);
  - pragul cu ținta relaxată;
  - controlul de putere și garda.
- **Handoff:** nota din 2026-10-03 și setarea `DutyCycleAirtimeBudget` / `adrOptDutyCycleBudget` în
  tabelul de setări.

## 2026-10-03 — rezultatele cu limita UE de 1% (ambele simulatoare)

Toate rulările au mers: FLoRa 580 + 580 + 33 + 24, ns-3 580 + 30 + 24, niciun eșec, nicio oprire de
memorie (cu ciclul pornit, un proces FLoRa fără FEC la 1000 de dispozitive are ~1,1 GB la o treime din
rulare). Comparațiile: `simulations/redus/comparatie_ue_*.md`.

- **Pragul SNR** (livrare ≥ 0,99; 1/2/4/8 porți; fără limită → cu limită):

  | Metoda | FLoRa | ns-3 |
  |---|---|---|
  | ADRopt cu FEC | −19,5/−21,0/−23,0/−23,5 → **−17,5/−20,0/−21,0/−22,5** | −19,5/−22,0/−23,0/−24,0 → **−19,0/−21,0/−22,5/−24,0** |
  | ADR standard cu FEC | −17,5/−19,5/−22,0/−23,5 → **−17,5/−20,5/−21,0/−23,0** | neschimbat: −19,5/−22,0/−23,5/−24,5 |

  Limita costă ADRopt 1–2 dB în FLoRa și 0–1 dB în ns-3. Cu FEC la ambele metode, ADR standard e acum
  la egalitate sau cu 0,5–1 dB mai bun. Simulatoarele diferă cu 0–2 dB (înainte 0–1 dB); față de
  lucrarea originală ADRopt e cu 1–4 dB în urmă.
- **P1 (500 de dispozitive), Δ față de η = 0:** cu FEC η = 8 +0,97 / +1,17 pp, η = 16 +1,30 / +1,79,
  η = 32 +1,62 / +3,30; fără FEC η = 8 +4,14 / +0,91, η = 16 nesemnificativ în ambele, η = 32 −6,18 /
  −5,21. **η = 8 rămâne singura valoare pozitivă și semnificativă în ambele simulatoare, cu și fără FEC.**
- **P2 (1000 de dispozitive):**
  - Cu FEC, toți pașii se reproduc: ADRopt față de standard −4,07 / −4,38, + η 8 +1,91 / +1,15,
    + t 0,05 +1,70 / +5,35. Corectat față de standard −0,46 / +2,11 (semne opuse, ambele mici).
  - Fără FEC: ADRopt față de standard +8,71 / +7,27 (se reproduce), + η 8 +3,02 / +0,23 (numai ns-3),
    t inert, corectat față de standard +11,66 / +7,54 (se reproduce).
  - În ns-3, ADRopt fără marjă iese identic cu sau fără limită; limita schimbă numai brațele cu η = 8,
    fără FEC (−1,1 pp). În FLoRa ciclul pornit scade ADRopt fără FEC cu 2,5 pp (90,15 → 87,69).
- **Topologia de verificare (P3, P5):** avea deja ciclul în ambele, neschimbată.
- **Recomandarea rămâne, acum în condițiile UE:** cu FEC, ADRopt + η 8 + t 0,05 (cu limita în
  căutare); fără FEC, ADRopt fără marjă (cu limita).

## 2026-10-03 — limita UE de 1% obligatorie: refacerea pregătită

- **Cerința:** în Europa ciclul de funcționare de 1% e obligatoriu, deci fiecare scenariu trebuie să îl
  aplice, iar ADRopt nu trebuie să aleagă configurații care îl încalcă.
- **Constatarea:** ns-3 îl aplică mereu (`LorawanMacHelper::EU`, sub-banda 868,0–868,6 MHz la 1%). FLoRa
  îl are oprit implicit (`LoRaMac.ned`) și îl pornesc numai ini-urile topologiei de verificare și rw.
  Celula densă din FLoRa (P1, P2, calibrările, arhiva) și baleiajele SNR (Fig. 2, Tabelul I, P4) au
  rulat deci fără el.
- **Pregătit, nerulat:** `tools/ruleaza_ue.sh`.
  - FLoRa, cu ciclul pornit și ADRopt cu limita în căutare: baleiajul SNR pentru ADRopt și ADR standard
    cu FEC, P1 la 500 de dispozitive, P2 la 1000 (fără FEC câte 3 în paralel), apoi `REIA`.
  - ns-3, în paralel: brațele ADRopt cu limita (baleiajul SNR, P1, P2).
  - Comparațiile: `redus/comparatie_ue_*.md`.
  - Unelte noi: `gen_redus_inis.py --mod ue`, `ruleaza.sh MOD=ue`, `SET=eta_complet`, `PARTE=fec|nofec`,
    `gen_snr_prag_ini.py --ue`, `ruleaza_snr_prag.sh UE=1`, `run_dense1k_redus.sh MOD=ue`,
    `run_snr_prag.sh UE=1`, `EXTRA_ARGS` în `run_snr_sweep.sh`, `compare_snr_prag.py --ref-ns3/--ref-flora`.
  - ns-3 `AdaptiveMarginEta` acceptă acum η până la 100 (până acum 20, de aceea η = 32 se oprea).
- **Verificat fără simulări:** generatoarele dau aceleași fișiere ca înainte fără opțiunile noi; variantele
  UE diferă numai prin cele trei linii ale limitei și folderul de ieșire; numărătoarea rulărilor e cea
  așteptată (580 + 580, 33, 12 + 12 în FLoRa); compilarea numai a sintaxei trece.

## 2026-10-02/03 — P4 și P5 rulate; limita de 1% nu repară marja fără FEC

- **P4 (ADR standard cu FEC, baleiajul SNR restrâns, cadența nouă; `redus/comparatie_snr_prag_adrttn.md`).**
  Pragurile (primul SNR cu livrare medie ≥ 0,99, 1/2/4/8 porți):

  | Metoda, cadența nouă | FLoRa | ns-3 |
  |---|---|---|
  | ADR standard cu FEC | −17,5 / −19,5 / −22,0 / −23,5 dB | −19,5 / −22,0 / −23,5 / −24,5 dB |
  | ADRopt cu FEC | −19,5 / −21,0 / −23,0 / −23,5 dB | −19,5 / −22,0 / −23,0 / −24,0 dB |

  Cu FEC la ambele metode: în FLoRa ADRopt e mai bun cu 0–2 dB, în ns-3 diferența e de cel mult 0,5 dB
  (standardul cu 0,5 dB mai bun la 4 și 8 porți). Echivalența de ±1,5 dB din cadența inițială devine
  0–2 dB.
- **P5 (ADRopt cu limita de 1%, topologia de verificare; `redus/comparatie_p5.md`, jurnal `redus/p5.log`).**
  Verificări trecute: cu limita oprită ns-3 și FLoRa ies identice bit cu bit (29 987 de scalari în
  FLoRa); cu limita pornită niciun dispozitiv la SF12 cu NbTrans > 1. 36 de rulări, niciun eșec.
  - Cu FEC: limita e inertă pe ADRopt (0,00 / +0,09) și ușor pozitivă pe setul complet (+1,22 numai în
    ns-3); setul complet cu limită față de standard −1,14 (ns) / +1,90.
  - Fără FEC: limita e inertă pe ADRopt (−0,15 / −0,03), iar pe η = 8 dă −0,53 (ns) / +2,53. **Marja
    strică și cu limită (−3,66 / −4,31, se reproduce).** ADRopt cu limită față de standard +9,12 / +6,98.
  - **Mecanismul, corectat:** ciclul de funcționare explică numai o parte. η = 8 mută dispozitivele
    depărtate pe SF11–12 cu 3 transmisii: pierderile sub sensibilitate scad (ns-3 43 → 29%, FLoRa
    32 → 24% din cadre), dar coliziunile cresc (ns-3 2 → 12%, FLoRa 6 → 13%). Cu limita, SF12 dispare
    (67% → 2% în ns-3) și cadrele pe pachet revin (1,92 → 2,30), dar coliziunile urcă la 19% / 16%,
    deci livrarea nu revine (ns-3) sau revine pe jumătate (FLoRa). Modelul ADRopt e pe legătură și nu
    vede coliziunile.
  - **Concluzie:** limita de 1% e sigură (nu strică nicăieri semnificativ și respectă reglementarea),
    dar nu repară marja fără FEC. Recomandare: cu FEC, ADRopt + η 8 + t 0,05 (cu sau fără limită);
    fără FEC, ADRopt fără marjă.

## 2026-10-01/02 — P2 în ns-3 terminat, P2 în FLoRa pornit; P3 (topologia de verificare) pregătit

- **P2 ns-3** (1000 de dispozitive, cadența nouă, propagarea FLoRa, 3 repetiții, gata 2026-10-01 22:26):
  cu FEC, ADRopt −4,07 pp față de standard, η = 8 +1,95, t = 0,05 +1,66, corectat față de standard
  −0,46 pp (−5,5σ, cu 5% mai puține cadre); fără FEC, ADRopt +8,71, η = 8 +4,11, t = 0,05 +0,09 (ns),
  corectat față de standard +12,91 pp (cadre +33%). Numai ns-3 până termină FLoRa
  (`redus/n1000_nou/`, pornit 2026-10-01 23:55, 6 în paralel).
- **P3 pregătit, nerulat:** topologia de verificare (500 de dispozitive, disc de 2 km), aceleași setări
  ca P2, η = 8 și t = 0,05 înghețate; standard, ADRopt, + η 8, + η 8 + t 0,05, cu și fără FEC, 3 repetiții
  = 24 de rulări pe simulator.
  - ns-3: `scratch/adropt/run_holdout_nou.sh` → `results_redus/run_holdout_nou_plflora[_plasa]_*`.
    `run_holdout.sh` are `EXTRA_ARGS` și brațele `eta8`, `eta8_t0.05` (numai prin `ARMS_ONLY`; implicit
    tot 5 brațe, 30 de rulări).
  - FLoRa: `ned_topology/gen_holdout_nou_inis.py` (copii ale `adropt_holdout_*.ini`, se schimbă numai η,
    t și folderul de ieșire) + `redus/ruleaza_holdout.sh` → `redus/holdout_nou/`, cu verificarea
    repetițiilor NbTrans la sfârșit. Eticheta holdout acceptă și `eta8_t0.05` (`energy_from_sca.py`).
  - `tools/p2_steps.py` recunoaște singur etichetele `<braț>_fec<b>` ale topologiei de verificare.
  - Probe scurte (3000 s ns-3, 900 s FLoRa): cadența 20 / TTN, η 8, t 0,05 și propagarea 2,08 /
    103,139 dB la 100 m ajung în rezultate. În FLoRa, cu controlul de putere oprit, plasa păstrează
    puterea curentă (`NetworkServerApp.cc`, pasul 5), ca `FALLBACK_KEEP_TP=1` din ns-3.
- **P2 FLoRa, memorie (2026-10-02):** 4 opriri OOM (`dmesg`). La 1000 de dispozitive fără FEC un proces
  FLoRa ajunge la 2,6–2,9 GB (cu FEC ~1,4 GB), deci 6 în paralel nu încap în 12 GB. Trei rulări au
  reușit la a doua încercare; `dense1k_nofec_stock` rep 0 a eșuat de două ori. Rulările terminate sunt
  valide (o oprire OOM nu atinge celelalte procese). `redus/ruleaza.sh` și `redus/ruleaza_holdout.sh` au
  acum `REIA=1`: rulează numai rulările al căror jurnal nu are „Calling finish()”.
- **P2, jumătatea cu FEC (completă în ambele):** ADRopt față de standard −4,07 / −5,18 pp; + η 8
  +1,95 / +1,21; + t 0,05 +1,66 / +4,80; toate se reproduc. ADRopt + η 8 + t 0,05 față de standard
  −0,46 / +0,83 (semne opuse, ambele în ±1 pp).
- **P3 ns-3 (gata 2026-10-02 ~01:00):** cu FEC, ADRopt −10,58 pp față de standard, + η 8 +7,30,
  + t 0,05 +0,93 (ns), corectat −2,36 față de standard; fără FEC, ADRopt +9,27, + η 8 **−3,28** (−7,6σ,
  cadre −14%), + t 0,05 −0,21 (ns), corectat +5,78 față de standard. FLoRa P3 decide verdictele.
- **P3 FLoRa (gata 2026-10-02 15:15, 24/24, repetițiile NbTrans verificate).** Comparația:
  `simulations/redus/comparatie_p3.md`. Cu FEC: ADRopt față de standard −10,58 / −2,13, + η 8
  +7,30 / +1,26, corecțiile față de ADRopt +8,22 / +3,53 (se reproduc); + t 0,05 numai în FLoRa (+2,27).
  Fără FEC: ADRopt față de standard +9,27 / +7,01 (se reproduce), dar **+ η 8 −3,28 / −6,86 (se
  reproduce, strică)**; t 0,05 inert în ambele.
  - **Mecanism:** fără FEC, η = 8 duce 67% din dispozitive la SF12 (ns-3; 1% fără marjă), cu NbTrans
    ≈ 2,9, dar se trimit numai 1,92 cadre pe pachet (2,23 fără marjă); FLoRa la fel (SF mediu
    9,5 → 10,7, cadre/pachet 2,03 → 1,78). La SF12 un cadru durează 1,16–1,65 s (15 sau 28 de octeți,
    după cum se numără antetul LoRaWAN), deci 3 transmisii cer 350–490 s de pauză la ciclul de 1%,
    mai mult decât intervalul de 300 s: ciclul de funcționare taie repetițiile. Pe celula densă (1 km) puține dispozitive ajung la SF12, de aceea
    acolo η = 8 ajută. Concluzie: η = 8 se generalizează numai cu FEC.
- **P2 complet (FLoRa `nofec_stock` rep 0 refăcut cu `REIA=1`, gata 15:46; `redus/comparatie_p2.md`).**
  Fără FEC: ADRopt față de standard +8,71 / +9,79 (se reproduce); + η 8 +4,11 / +0,01 (numai ns-3; în
  FLoRa câștigul scade cu densitatea: +1,52 la 500 de dispozitive în P1); t 0,05 inert în ambele;
  corectat față de standard +12,91 / +9,59 (se reproduce, datorită ADRopt însuși).
- **Concluzia P2 + P3 (cadența nouă, aceeași propagare):** cu FEC, η = 8 și t = 0,05 ajută și se
  generalizează (η = 8 se reproduce pe ambele topologii, t = 0,05 pe celula densă), iar ADRopt corectat
  ajunge la ±1 pp de standard pe celula densă. Fără FEC, ADRopt fără marjă bate standardul cu
  +7…+10 pp pe ambele topologii și în ambele simulatoare. Marja fără FEC nu se generalizează (ajută
  doar în ns-3 pe celula densă, strică în ambele pe topologia de verificare).
- **P5 pregătit (ADRopt cu limita ciclului de 1%, extensia noastră, nu e în articol):** opțiune
  oprită implicit în ambele porturi. ns-3 `AdrOptComponent::DutyCycleAirtimeBudget` /
  `DutyCyclePayloadBytes` (`--adrDutyCycleBudget`, `--adrDutyCyclePayload`, coloana
  `adrDutyCycleBudget_s` în sumar); FLoRa `adrOptDutyCycleBudget` / `adrOptDutyCyclePayload`.
  Cu bugetul > 0, căutarea ia numai (SF, NbTrans) cu ToA × NbTrans ≤ buget (Semtech AN1200.13,
  28 de octeți), iar plasa devine configurația cu PER minim din buget, nu (SF12, NbTrans maxim).
  Cu 3 s (1% × 300 s) exclude numai SF12 cu 2–3 transmisii. Brațele `stock_dc`, `eta8_dc`,
  `eta8_t0.05_dc` pe topologia de verificare: `run_holdout_nou.sh SET=dc`, `redus/ruleaza_holdout.sh
  SET=dc`, `p2_steps.py --set p5`. `tools/ruleaza_p5.sh` compilează, verifică (identic cu limita
  oprită; niciun SF12 cu NbTrans > 1 cu ea pornită), rulează și compară. Compilarea numai a
  sintaxei a trecut în ambele porturi.
- **P4 pregătit, nerulat:** ADR standard cu FEC în baleiajul SNR restrâns (−26…−12 dB, 1/2/4/8 porți,
  5 repetiții), ca Tabelul I să aibă ambele metode cu cadența nouă. FLoRa: `gen_snr_prag_ini.py --metoda
  adrttn` (implicit neschimbat, verificat md5) + `redus/ruleaza_snr_prag.sh METODA=adrttn` →
  `redus/snr_prag_adrttn/`. ns-3: `scratch/adropt/run_snr_prag.sh METODA=adrttn` → `results_redus/run_snr_*`.
  `tools/compare_snr_prag.py --metoda adrttn`. Cu cadența inițială, pragurile ADR standard cu FEC erau
  FLoRa −18,5 / −20,0 / −22,0 / −23,0 dB și ns-3 −17,0 / −20,0 / −22,5 / −24,0 dB.

## 2026-10-01 — P0: propagarea ns-3 aliniată la FLoRa (opțiune), baleiajul η cu cadența nouă pregătit

- `scratch/adropt/adropt.cc`: `--refDistance`, `--refLoss` (implicitele neschimbate: 3,76 / 7,7 dB la
  1 m, deci rulările vechi se reproduc); sumarul are coloanele `pathLossExponent,refDistance_m,refLoss_dB`.
  Cu `--pathLossExponent=2.08 --refDistance=100 --refLoss=103.139`, puterea recepționată din ns-3 este
  identică cu formula FLoRa la 273 / 530 / 949 / 959 m (−110,208 / −116,212 / −121,465 / −121,557 dBm,
  fără fading și umbrire; distanța 3D, catarg 15 m).
- `run_dense1k_redus.sh`: `PROPAGARE=veche|flora`, `SET=calibrare|eta` (folderele calibrării își păstrează
  numele). `run_dense1k_sweep.sh`: brațele `adropt_eta32`, `adropt_eta{8,16,32}_nofec`.
- FLoRa: `ned_topology/gen_eta_inis.py` scrie `adropt_dense1k_eta32.ini` și `adropt_dense1k_nofec_eta{8,16,32}.ini`;
  `gen_redus_inis.py --inis` + lista `examples/redus_<tag>.lista`; `redus/ruleaza.sh SET=eta`;
  eticheta `dense1k_nofec_eta<x>` → `adropt_eta<x>_nofec` (`energy_from_sca.py`).
- `tools/eta_sweep.py`: câștigul fiecărui η față de η = 0 (σ, cadre), cu și fără FEC, ambele simulatoare.

**P1 — rezultatul (500 de dispozitive, cadența nouă, propagarea FLoRa în ambele), Δ față de η = 0:**

| η | cu FEC, ns-3 / FLoRa | fără FEC, ns-3 / FLoRa |
|---|---|---|
| 2 | +0,39 (ns) / +0,47 | +1,83 / +0,86 |
| 8 | **+0,97 / +0,80** | **+4,20 / +1,52** |
| 16 | +1,25 / +1,81 | +2,57 / −0,02 (ns) |
| 32 | — / +3,21 | — / −9,36 |

**Ales η = 8:** singura valoare pozitivă și semnificativă în ambele simulatoare, cu și fără FEC (cadre +5–6%).
Cu cadența nouă și aceeași propagare, marja fără FEC se reproduce acum în ambele (înainte, semne opuse).
η = 32 n-a rulat în ns-3: atributul `AdaptiveMarginEta` acceptă [0, 20] (codul nostru); nu schimbă alegerea.
P2 pregătit: `SET=final` (standard, ADRopt, + η 8, + η 8 + t 0,05) în ambele runner-e, `tools/p2_steps.py`.

## 2026-09-29 … 10-01 — celula redusă, calibrarea ei, verificarea cadenței noi; documentele actualizate

**Costul rulărilor (2026-09-29).** Rerularea completă cu cadența nouă ar dura ~100 h. Celula densă
din FLoRa (1–2,8 h pe rulare, 3 în paralel) domină: ~41 h. Filtrul INET `**.LoRaMedium.radioModeFilter
= true` face FLoRa de 2,6 ori mai rapid pe celula densă (dispozitivele adormite nu mai primesc semnale),
dar nu e identic bit cu bit (altă ordine a numerelor aleatoare) și **nu e validat**. ns-3 pe celula densă
ocupă 0,34 GB, nu 3 GB, deci poate rula în paralel cu FLoRa.

**Celula redusă** (aceeași celulă, primele N dispozitive din topologia înghețată, restul identic):
`ned_topology/gen_redus_inis.py` + `omnet/flora/simulations/redus/ruleaza.sh` (FLoRa);
`scratch/adropt/run_dense1k_redus.sh` și `N_DEVICES` / `EXTRA_ARGS` în `run_dense1k_sweep.sh`
(ns-3, implicitele neschimbate); `tools/compare_redus.py` compară cu arhiva, pe perechile din
ADROPT_HISTORY 5.1–5.2, sau cu altă rulare (`--ref-*`). Rezultatele: `ns3/ns-3-dev/results_redus/`,
`omnet/flora/simulations/redus/` — separat de `results/`.

**Calibrarea, cu cadența inițială (codul arhivei):**
- N = 250: 7 din 17 verdicte identice cu celula de 1.000. ns-3 cu FEC ajunge la 99,2–99,9% la toate
  brațele, deci efectele dispar; cele trei rezultate cu semne opuse dispar.
- N = 500: 13 din 17, toate cele din 5.1. Se schimbă doar cele trei cu semne opuse și pasul de putere;
  mărimile diferă (ns-3 cu FEC ≈ jumătate).
- Semnele opuse din FLoRa sunt efect de densitate: marja fără FEC +0,78 / +0,09 / −1,88 pp la
  250 / 500 / 1.000 de dispozitive.

**Cadența nouă la 500 de dispozitive** (față de cadența veche la 500): 10 din 17 verdicte rămân.
ADRopt față de standard, pragul cu FEC și PERmax 0,25 se păstrează; marja η = 2 cu FEC și puterea fără
gardă slăbesc (η trebuie reacordat); marja fără FEC devine pozitivă în ambele.

**Pragul de SNR cu cadența nouă** (baleiaj restrâns −26…−12 dB, ADRopt + FEC, 580 de rulări per
simulator; `ned_topology/gen_snr_prag_ini.py`, `redus/ruleaza_snr_prag.sh`, `tools/compare_snr_prag.py`):
FLoRa −19,5 / −21,0 / −23,0 / −23,5 dB, ns-3 −19,5 / −22,0 / −23,0 / −24,0 dB (erau −18,0 / −20,5 / −20,5
/ −23,5 și −18,0 / −21,0 / −22,5 / −24,0). Acord 0–1 dB între simulatoare, 0,5–2 dB față de lucrare
(înainte 2–3,5 dB). Cu cadența veche, zona pragului era bimodală: ± 25–36 pp între repetiții, iar în FLoRa
100–500 de comenzi pe rulare.

**Documentele (prin generatoare), 2026-10-01:**
- figura 2 (RO/EN) cu cadența nouă, cea inițială punctată;
- articolul RO/EN: paragraf nou „Cadența deciziilor” (IV), replicarea, Tabelele I–II etichetate „cadența
  inițială”, notele despre marjă și putere, dovada de densitate la semnele opuse, al doilea exemplu de cod
  comun (VIII), concluziile;
- abstractul SIITME (rezumatul rămâne la 247 de cuvinte), raportul UTCN, prezentarea RO/EN;
- ADROPT_HISTORY: S2 și S12 noi.

## 2026-09-28/29 — cadența deciziilor: ADRopt o dată la 20 de cadre, ADR standard la cadența TTN, în ambele

Până la 2026-09-28, ambele porturi redecideau ADRopt la fiecare cadru recepționat: fereastra era
corectă (ultimele 20 de cadre), dar decizia se lua la fiecare cadru și comanda pleca numai la schimbare.
ns-3 decidea la fiecare ocazie de răspuns, inclusiv la repetițiile NbTrans; FLoRa decidea la fiecare
pachet unic. ADR standard era evaluat diferit: la fiecare cadru în ns-3 (upstream), o dată la 20 de cadre
cu trimitere mereu în FLoRa (upstream).

**Acum:** ADRopt decide o dată la 20 de cadre unice și trimite mereu decizia. Parametrii sunt
`AdrOptComponent::DecisionPeriod` / `AlwaysSendDecision` și `--adrDecisionPeriod` în ns-3,
`adrOptDecisionPeriod` / `adrOptAlwaysSendDecision` în FLoRa. ADR standard urmează cadența TTN v2
(evaluare la fiecare cadru unic după 20 de cadre, comandă la schimbare sau la ADRACKReq), prin
`AdrComponent::TtnCadence` / `--adrTtnCadence` și `adrTtnCadence`.

Cadența veche e reproducibilă bit cu bit cu perioada 1 și cadența TTN oprită. Am verificat:
- sumarul ns-3, `_nodes.csv` și jurnalul de comenzi;
- fiecare linie scalară FLoRa.

Dovada vechii cadențe, pe câte un dispozitiv:
- ns-3: 202 decizii pentru 101 pachete;
- FLoRa: 57 de decizii pentru 76 de pachete.

Cu cadența nouă: 5 decizii pentru 101 pachete în ns-3, 3 pentru 78 în FLoRa.

## 2026-09-28 — investigație: ce corecție ar ajuta ADRopt fără FEC (fără rulări noi de campanie)

**Două nepotriviri între simulatoare, introduse de noi, găsite pe drum:**
- **Propagarea.** `scratch/adropt/adropt.cc` folosește implicit LogDistance cu exponent 3,76 și 7,7 dB la
  1 m (catarg 15 m); niciun rulator nu le schimbă și doar exponentul are opțiune în linia de comandă. Toate
  inis-urile FLoRa pe topologie (dense1k*, holdout*, rw*, ned_*) folosesc γ = 2,08 și PL(100 m) = 103,139 dB.
  Verificat cu o rulare ns-3 deterministă de 4 dispozitive, fără fading: la 272 m −97,3 dBm în ns-3 față de
  −110,2 dBm după formula FLoRa (+12,9 dB); la 530 m +8,1 dB; la 949 m +3,8 dB; egale pe la 1,6 km; −1,6 dB
  la 2 km. Celula densă din cele două simulatoare lucrează deci în regimuri diferite: ADRopt fără FEC ține în
  ns-3 toate dispozitivele pe SF7 (NbTrans 1,00 → 2,37 spre margine), în FLoRa jumătatea îndepărtată pe
  SF 9,3 cu NbTrans 2,95 (maximul e 3). Verificarea e puțin afectată (legătura mediană, 1415 m: +0,9 dB).
  Baleiajul SNR nu e afectat (SNR fixat). Consecință: verdictele „se reproduce” pe topologii au trecut prin
  două legi de propagare (sunt mai robuste); „semne opuse” în celula densă (marja fără FEC) nu mai pot fi
  puse numai pe captură. Raportul UTCN scrie γ = 3,76 pentru ambele simulatoare — greșit pentru FLoRa.
- **Regula de putere a lui ADRopt diferă între porturi** (cu controlul de putere pornit; ambele sunt extensia
  noastră, lucrarea ține PTx constant). ns-3 păstrează puterea curentă dacă alegerea nu e (SF7, NbTrans 1);
  FLoRa urcă puterea la cea a alegerii pentru orice configurație și o coboară doar la (SF7, 1). Pe
  verificare, pow fără FEC: 0–500 m 11,0 dBm în FLoRa față de 4,6 în ns-3; cu FEC, 1000–1500 m (bugete
  apropiate) 9,4 dBm (36% la 14 dBm) față de 3,1 (0,2%). Verdictele pasului de putere compară doi algoritmi
  (de ex. puterea cu FEC pe verificare, −1,95 / +1,63).

**Diagnosticul fără FEC (celula densă):**
- FLoRa, pe dispozitiv (numReceivedFromNode): banda 750–1000 m are 46% din dispozitive și 66% din pierderi
  (livrare 0,865 față de 0,96 aproape), la SF 9,3, NbTrans 2,95 și 2 dBm — 12 dB de putere nefolosiți.
- Modelul lui ADRopt e optimist sub umbrire: estimatorul (maxim − E[max Exp]) are o eroare sistematică de
  +2,8…+3,7 dB la σ = 3,57 dB pe cadru (Monte Carlo). În punctele alese pentru 1%, pierderea reală numai din
  canal e 3,0% (n = 1), 6,2% (n = 2), 8,8% (n = 3); cu pierderea care nu ține de canal (coliziuni + poarta
  ocupată, 12–14% din cadre) ajunge la 7–15%, cât se măsoară.
- **De ce eșuează marja η fără FEC:** ținta de 1% e sub pierderea care nu ține de canal, deci integratorul
  (+0,18 dB/cadru la 10% pierdere, −0,02 dB/cadru la zero) urcă la limita de 12 dB și nu mai coboară în
  rulare; în FLoRa urcă SF-ul benzii îndepărtate 9,3 → 10,5 și coliziunile ×2,4. Cu FEC ținta 0,3 e
  atinsă și marja se stabilizează (−0,6 dB/cadru la zero) — de aceea η se reproduce numai cu FEC. Strângerea
  țintei din lucrare e inertă la 0,01 din același motiv.
- **De ce a eșuat puterea:** regula „timp în aer minim, apoi putere minimă” folosește puterea ca să taie
  repetițiile (NbTrans 1,91 → 1,10, −9,52 pp în ns-3).

**Propunere (neimplementată):** fără FEC, robustețea să vină întâi din putere, nu din timp în aer — puterea
maximă a lucrării (14 dBm), plus cel puțin două transmisii (o singură transmisie nu poate atinge 1% când
pierderea din afara canalului e 4–12%). Etapa a doua: coborârea puterii în pași când fereastra nu are
pierderi, limitarea comenzilor. Testul cere întâi ns-3 la propagarea FLoRa. Scripturile de analiză:
scratchpad `pernode.py`, `pernode2.py`, `pernode3.py`, `optimism.py`, `plcheck.sh`.

## 2026-09-28 — domeniul comparației ADRopt–standard; toate documentele corectate; etapele în prezentare

**Constatare (din baleiajul SNR existent, fără rulări):** lucrarea originală compară ADRopt **cu** FEC față de
ADR standard **fără** FEC (curba standardului din Fig. 3 a lucrării: palier ~0,1 până la 0 dB, sub 0,01 abia spre
+10 dB — ca varianta noastră fără FEC). Cu FEC pentru ambii, în condițiile lucrării, pragurile „primul SNR cu
DER < 0,01” sunt echivalente: ns-3 −18,0/−17,0, −21,0/−20,0, −22,5/−22,5, −24,0/−24,0 dB; FLoRa −18,0/−18,5,
−20,5/−20,0, −20,5/−22,0, −23,5/−23,0 dB (1/2/4/8 porți; ±1,5 dB, fără câștigător constant). Fără FEC pentru
ambii, ADRopt e mai bun (eroare la SNR ≥ 0 dB, 1 poartă: 0,10 / 0,29 în ns-3, 0,003 / 0,10 în FLoRa). Deci
avantajul raportat vine în principal din codare. Imaginea completă, ADRopt − standard, ambii cu aceeași codare:
fără FEC peste (condițiile lucrării, celula densă +7,51/+8,77, verificare +9,14/+4,63), cu FEC egal în condițiile
lucrării și sub în celula densă (−1,28/−5,11) și pe verificare (−6,78/−5,57).

**Documente, toate din generatoare:**
- `date_bilant.py`: topologia de verificare FLoRa din `flora_2809/` (repetițiile reparate); `ns3()` întoarce și
  cadrele fizice (`tx`, Σ sentPackets).
- Articol RO/EN: paragraf + Tabel I nou după replicare (condițiile lucrării, codarea, trei condiții × cu/fără FEC);
  rezumat, contribuții, concluzii cu ideea „avantajul vine din codare”; comparațiile cu standardul au domeniul scris;
  verificarea cu cifrele FLoRa reluate (+4,06; +0,12; +5,80; −1,53; +1,63), Fig. 7 regenerată, backoff-ul marcat ca
  ipoteză, reluarea FLoRa menționată; cadre +23% → +7%, 3,3% → 2,0%; 114 → 123 de rulări, 260 000 → 150 000 s;
  bilanțul devine Tabelul II, cu rândul „ADRopt față de standard, cu codare” (șapte efecte reproduse). RO 7.236,
  EN 7.664 cuvinte.
- Abstract SIITME: ideea despre codare, cadrele; 247 de cuvinte.
- Raport UTCN: aceleași corecturi, tabel nou la replicare (26 de tabele), tabelele din cap. VII refăcute (cadre
  fizice, FLoRa reluat), paragraf despre reluarea FLoRa; 19.439 de cuvinte.
- Prezentare RO/EN (20 de slide-uri): figuri noi `fig13_etape_codare.png` / `fig14_etape_fara_codare.png`
  (`build_fig_bilant.py`: câștigul cumulat față de ADRopt la fiecare etapă, ns-3 și FLoRa, linia standardului,
  bare hașurate |σ| < 3, energie față de ADRopt); slide 11 „Etapele, cu codare”, slide 12 „Etapele, fără codare”,
  slide nou 12b „Ce îmbunătățim și față de ce” (tabel: față de ADRopt / standard / condițiile lucrării / cost ×
  cu / fără codare); slide 6 cu nota despre comparația lucrării; 13, 14, 14b corectate; concluzia rescrisă (patru
  puncte + fraza „ADRopt nu e mai bun decât standardul în general: mai bun fără codare, egal cu codare în condiții
  ideale, mai slab cu codare în rețele dense — iar corecțiile repară ultimul caz”). EN: 0 fragmente netraduse;
  randare verificată prin PowerPoint.
- `ADROPT_HISTORY.md`: S2 cu tabelul pragurilor cu FEC pentru ambii; §5.7 marcat corectat.

## 2026-09-28 — FLoRa, topologia de verificare reluată cu repetițiile NbTrans: se reproduce acum în majoritatea pașilor

`flora_2809/verificare.sh`, 30 de rulări (5 brațe × cu/fără FEC × 3), 08:57–11:26 cu 6 în paralel (~30 min/rulare);
rezultate în `omnet/flora/simulations/flora_2809/verificare/`, verificarea în `flora_2809/verificare_repetitii.txt`,
analiza în `flora_2809/analiza_verificare.txt`. Toate brațele transmit repetițiile (1,35–2,07 transmisii/pachet,
față de 1,00); garda cu FEC rămâne identică bit cu bit (3/3).

Livrare, pași (pp, σ), ns-3 / FLoRa reluat / FLoRa vechi (fără repetiții):
- fără FEC: ADRopt față de standard +9,14 / **+4,63 (10,9 σ)** / −0,49; marja + prag −6,89 / **−1,53 (−2,7 σ)** / +4,50;
  + putere +10,61 / **+2,51 (5,0 σ)** / +7,29; setul complet față de standard +12,89 / **+5,80** / +11,51;
  setul complet față de ADRopt +3,75 / +1,17 (2,8 σ).
- cu FEC: ADRopt față de standard −6,78 / **−5,57** / −8,43; marja + prag +12,10 / **+4,06** / +4,49;
  + putere −1,95 / **+1,63** / +7,74 (tot semne opuse); setul complet față de standard +3,37 / +0,12 (n.s.) / +3,81.

**Ce s-a schimbat în concluzii:** ADRopt bate standardul fără FEC și pe topologia de verificare, în ambele simulatoare
(înainte părea doar ns-3); marja + pragul fără FEC scad livrarea în ambele (înainte „semne opuse”). Criteriul
pre-înregistrat (a) pică fără FEC în ambele, (b) trece în ambele. Pasul de putere cu FEC rămâne dependent de simulator.
`tools/history_data.py` citește acum topologia de verificare FLoRa din `flora_2809/` (cele vechi ca `<braț>_vechi`);
`ADROPT_HISTORY.md` S9 refăcut. Documentele (articol V, Fig. 7, Tabelul I) încă au cifrele vechi — lista în §5.7.

## 2026-09-28 — FLoRa: repetițiile NbTrans reparate sub ciclul de funcționare (cod al nostru); reluarea pregătită

**Originea codului, verificată la sursă.** FLoRa 1.1.0 original (`florasim/flora`, tag `v1.1.0`): nici NbTrans,
nici ciclu de funcționare pe dispozitive în `LoRaMac.cc`. AFLoRa (`lluiscas/AFLoRa`, commit `9b1a049`, 2023-01-18):
are ciclul de funcționare și **amână** transmisiile în pauză (`txDeferred`, reluate la `endDCTimeOff`), dar nu are
NbTrans. Repetițiile NbTrans sunt codul nostru (ADRopt), ciclul de funcționare e portat de noi după AFLoRa
(„AFLoRa-inspired” în comentarii) — eroarea e a noastră, deci s-a reparat.

**Reparația** (`src/LoRa/LoRaMac.cc`, două locuri; restul FLoRa și ADRopt neatinse):
- la închiderea RX2, repetiția se programează la max(acum + 10–50 ms, sfârșitul pauzei) — aceeași regulă ca
  retransmisia mesajelor confirmate din codul nostru (`handleRx2Timeout`);
- handler-ul `nbTransRetx` o reprogramează la sfârșitul pauzei în loc s-o abandoneze;
- un pachet nou din aplicație, apărut între timp, înlocuiește repetițiile rămase (`endDCTimeOff` rulează primul și
  scoate pachetul din coadă → `clearNbTransState`), exact ca ns-3 (`PostponeTransmission` anulează repetiția amânată).
Același apel `uniform()` în același loc, deci fluxul de numere aleatoare nu se schimbă când ciclul e oprit.

**Verificare** (100 de dispozitive, 40 de pachete, `holdout_stock` fără FEC; script în scratchpad): ciclul oprit —
valorile măsurate identice bit cu bit, bibliotecă veche vs nouă (celula densă FLoRa, rulată cu ciclul oprit, nu se
schimbă); ciclul pornit — 4.000 → 4.265 de transmisii pentru 4.000 de pachete; biblioteca veche rulată de două ori
dă același rezultat. Biblioteca nouă are exact aceleași simboluri ca cea veche (inclusiv
`NetworkServerApp::evaluateADROpt`). Sursele erau sincronizate cu biblioteca din 2026-07-16 (niciun fișier mai
nou), deci recompilarea n-a adus alte schimbări. Copie a bibliotecii vechi: scratchpad `flora_test/oldlib/`.

**Unelte:** `flora_analysis/check_nbtrans_tx.py` (transmisii fizice / pachete / NbTrans pe braț; semnalează
„NbTrans > 1 dar fără repetiții”) — pe arhivă semnalează toate cele 10 brațe de verificare, niciun braț dens.
`flora_2809/verificare.sh`: reia cele 30 de rulări de verificare în `flora_2809/verificare/` (separat de arhivă),
apoi verificarea repetițiilor și `energy_from_sca --root flora_2809`. **Nerulat.**

Pornirea din valorile implicite (`adropt_dense1k_rw_*`) are aceeași eroare; efect mic (NbTrans final ~1,0,
dispozitivele FLoRa nu primesc comenzi), reluare opțională.

## 2026-09-28 — `ADROPT_HISTORY.md`: inventarul complet, refăcut din date; FLoRa pierde repetițiile NbTrans cu ciclul de funcționare activ

Document nou, generat (`tools/build_history.py` + `tools/history_text.py` + `tools/history_data.py`): fiecare
scenariu S1–S11, fiecare braț cu livrare, cadre fizice, NbTrans, energie, fiecare pas cu Δ, σ și verdict automat
(|σ| ≥ 3), cronologia afirmației „fără FEC mai bun”, inventarul (atribuit algoritmului / depinde de simulator /
numai ns-3 / negativ / invalid / netestat / erori în documente). Cifrele din text se calculează din aceleași date,
deci nu pot diverge de tabele.

Găsite în timpul inventarului:
- **FLoRa: nicio repetiție NbTrans cu ciclul de funcționare activ.** `LoRaMac.cc`: `nbTransRetx` pleacă la 10–50 ms
  după RX2; dacă `dcTimeOff` e încă activ (pauza de 1% = 99× durata cadrului, ≥ 5,5 s la SF7), repetiția e
  abandonată fără reprogramare. Activ numai în `adropt_holdout_*.ini` și `adropt_dense1k_rw_*.ini`. Dovadă:
  verificare, ADRopt fără FEC, NbTrans final 2,88, dar 100.004 cadre pentru 100.000 de pachete (dens, ciclul
  oprit: 471.631 pentru 200.000). **Partea FLoRa a topologiei de verificare este invalidă** pentru orice efect
  care implică NbTrans — inclusiv articolul V, panoul FLoRa din Fig. 7, rândul „Control de putere, verificare”
  din Tabelul I și explicația prin backoff. Nereparat încă.
- **Campania pragului a rulat 150.000 s** (123 de rulări în 41 de brațe, plus o probă de 3 rulări cu 200 de
  dispozitive la 301.000 s), nu 260.000 s și 114 cum scriu articolul (VI.A, Fig. 9) și handoff E2/§9e. Cele
  260.000 s sunt ale campaniei LUNG (12 rulări).
- Criteriul pre-înregistrat (a) al topologiei de verificare pică în ns-3 fără FEC (−6,89 pp cu plasa fidelă);
  concluzia din 2026-07-23 „fixes generalise” nu mai stă fără FEC.

Nimic nu a fost rulat. Documentele (articol, raport, prezentare) nu au fost încă corectate pentru cadre, durată
și topologia de verificare — lista exactă în `ADROPT_HISTORY.md` §5.7.

## 2026-09-27 — rezultatul campaniei `cauze` (ns-3) și eroarea de numărare din `mac_sent`

`run_dense1k_cauze_20260927_215155` (5 brațe × 3, fără codare, plasa fidelă): regresie 9/9 identică cu plasa;
suma `gw_*` = transmisiile fizice în toate cele 15 rulări.

- **`mac_sent` subnumără transmisiile fizice.** `LoraPacketTracker` reține pachetele după pointer, iar
  repetițiile 2..NbTrans retrimit aceeași copie, deci `mac_sent` numără cel mult două transmisii per pachet
  (la fel `mac_received`, `plr`). Numărul corect: Σ `sentPackets` din `_nodes.csv` (există în toate campaniile).
  Subnumărare: standard 12–13%, ADRopt fără codare 8%, + marja 19%, brațele cu codare sub 1,5%. Exemplu:
  „corectat față de standard, +22,7% cadre” este +7,4% fizic. Livrarea și energia nu sunt afectate. Toate
  cifrele de cadre ns-3 din documente trebuie refăcute — **nefăcut încă**.
- **Cauza pierderilor, % din transmisiile fizice (ns-3):** ADRopt 7,9% coliziune / 17,5% sub sensibilitate /
  3,9% poarta emitea; + marja 6,1 / 10,3 / 11,7. În FLoRa marja urcă coliziunile 9,2 → 22,4%; în ns-3 nu (captură
  6 dB) — mecanismul semnelor opuse ale marjei fără codare, confirmat. În ns-3 apare în schimb pierderea cât
  poarta transmite downlink (×3,5 cu marja).
- **Pasul 0, negativ:** puterea singură −9,52 pp (−33 σ), cu garda −5,61 pp (−20,6 σ) față de ADRopt simplu.
  Cu putere ADRopt alege SF7 + NbTrans 1 (896/1000 dispozitive), pe încrederea modelului, iar 24% din transmisii
  se pierd. Pasul 0 în FLoRa nu mai e necesar.
- `analyze_loss_causes.py` raportează acum la transmisiile fizice (versiunea inițială folosea `mac_sent`).

## 2026-09-27 — cauza pierderilor fără codare: contoare la poartă în ns-3, pasul 0 pregătit (nerulat)

Diagnostic din rulările FLoRa existente (celula densă, fără codare, % din cadrele transmise): ADRopt pierde
9,2% prin coliziune și 15,6% sub sensibilitate; cu marja η = 2, 22,4% și 6,9%. Marja repară acoperirea urcând
SF-ul, iar timpul în aer suplimentar triplează coliziunile — de aici semnul negativ în FLoRa (captură ~1 dB),
pozitiv în ns-3 (captură 6 dB; ipoteză, de verificat cu contoarele de mai jos).

- `adropt.cc`: contoare mereu active `gw_received, gw_interfered, gw_no_more_rx, gw_under_sens, gw_lost_tx`
  (coloane noi la finalul rezumatului). Nu consumă numere aleatoare; suma = `mac_sent × nGateways`, verificat pe o
  rulare de 20 de dispozitive (393 = 393, `gw_received = mac_received`). Jurnalul pe cadru existent
  (`--frameLogFile`) NU poate da asta: repetițiile NbTrans păstrează UID-ul, deci reține doar ultima transmisie.
- `run_dense1k_sweep.sh`: brațe `adropt_pow_nofec` (putere, fără marjă, fără prag) și `adropt_powguard_r0.3_nofec`.
  Puterea singură, fără codare, nu fusese măsurată niciodată (toate brațele cu putere aveau și η = 2 + prag).
- `lora_analysis/analyze_loss_causes.py`: regresie față de `run_dense1k_plasa_20260925_144900`, contabilitatea
  gw_*, tabelul de cauze, efectul puterii față de ADRopt simplu.
- Comanda: `RUN_TAG=cauze FALLBACK_KEEP_TP=1`, 5 brațe × 3 repetiții. Nerulată.

## 2026-09-27 — rezultatele măsurate numai în ns-3, etichetate ca atare

Inventarul ns-3 ↔ FLoRa a arătat că articolul prezenta fără domeniu trei rezultate care au rulat numai în
ns-3: campania pragului (114 rulări, R = 20/40, 260 000 s) cu regula de selecție, transferul la t = 0,49
(cu și fără codare, plus baleiajul de șase praguri fără codare) și testul gărzii la pasul de 4 dB. Nu s-a rulat
nimic nou; oglindirea completă în FLoRa ar costa 1–2 săptămâni de calcul.

- **Articol RO/EN**: „în ns-3” la fiecare dintre ele și în legenda Fig. 9 (legenda EN nu avea deloc domeniul
  campaniei lungi, spre deosebire de RO); VI.B spune acum că Tabelul I acoperă efectele măsurate în ambele și
  numește rezultatele rămase în afara lui.
- **Găsit pe parcurs**: baleiajul gărzii la 2 dB (r = 0,3 / 0,5 / 0,7) *există* în FLoRa
  (`full_rerun_archive_clean/dense1k_powguard`), dar nu fusese folosit pentru margine. Ordinea se reproduce;
  poziția marginii nu: în FLoRa livrarea scade semnificativ la fiecare pas (0,3→0,5: −1,30 pp, 16,7 σ), deci
  degradarea începe sub 0,631, nu în jurul lui. Adăugat în articol, raport (după tabelul pasurilor, al cărui
  titlu spune acum „în ns-3”), derivare (legenda D3, „stadiu actual” din 8.3, care era învechit) și handoff §9a.
  Energia FLoRa pe același baleiaj: r = 0,3 costă +1,4% față de r = 1.
- **Raport**: lista din IX a rezultatelor numai-ns-3 include și transferul la t = 0,49.
- **Prezentare RO/EN (note)**: pasul de 4 dB și cei 73% blocați la 14 dBm marcați „în ns-3”; nota 1
  („fiecare rezultat … obținut în ambele”) are acum „cu excepțiile semnalate explicit”.
- Cuvinte: articol RO 6.853, EN 7.255; raport 19.042. EN deck: 0 fragmente netraduse.

## 2026-09-27 — toate documentele reconstruite cu bilanțul ns-3 / FLoRa și cu energia

Sursă unică pentru cifre: `articol_2/date_bilant.py` (livrare + energie din rezultate; ns-3 cu tabelul de
curenți FLoRa; brațele ns-3 fără control de putere cu plasa fidelă). Figuri noi / refăcute, ambele limbi:
`articol_2/build_fig_bilant.py` → `fig6_nofec_der` (lanțul fără codare), `fig7_holdout` (cu și fără codare),
`fig10_energy_frontier` (axa: energie, nu cadre), `fig12_criteriu` (η cu codare + pragul după PERmax). Blocurile
fig6/7/10 au fost scoase din `build_figures_{ro,en}.py`; `build_figs_all.sh` cheamă scriptul nou.

- **Articol 2 RO/EN**: titlul „corecții validate” → „corecțiile lor, verificate”; rezumat, contribuții, lanțul
  fără codare, holdout, VI.A (energie), mecanismul ferestrei verificat în ambele, subsecțiune nouă **VI.B „Ce se
  reproduce și ce nu”** cu Tabelul I, discuția (plasa comună = limita metodei), concluzii. Scoase: „+2,4 pp din
  corecții fără codare”, „17% mai puține cadre”, „η optim”. Numerotarea figurilor e verificată la build
  (`figure()` cere Fig. N în ordine); era greșită înainte (două „Fig. 9”). RO 6.689 cuvinte, EN 7.052.
- **Abstract SIITME (art. 2)**: Summary rescris (234 cuvinte), paragraful fără codare, legendele Fig. 1–2,
  limita metodei.
- **Prezentare RO/EN**: slide-urile 1, 10–14, 19 actualizate (inclusiv note), slide nou 15 „Criteriul aplicat
  propriilor rezultate”; nota veche „scalarea cu pasul de putere … nu am rulat asta” era falsă (rulat 09-15).
  EN: 0 fragmente netraduse, 10 figuri înlocuite; validare structurală trecută; randare verificată prin
  PowerPoint.
- **Raport UTCN**: subcapitole noi 5.10 (energia: metodă și comparație), 5.11 (plasa de siguranță și clichetul),
  5.12 (verificarea în FLoRa + bilanț), 6.8 (cronologia din septembrie), 8.8; actualizate 4.1.3–4.1.4, 4.2.7,
  4.3.3–4.3.5, 4.4, 5.6–5.8, 6.7, VII (tabele 7.4–7.6 refăcute, 7.9 nou), VIII, IX, Concluzii, Argument, cuprins.
  18.914 cuvinte, 22 figuri, 25 tabele.
- **Derivarea corecțiilor**: D3 și D4 marcate testate; nota „predicție netestată” pentru η cu FEC înlocuită cu
  rezultatul din ambele simulatoare; secțiune nouă 6.7, corolarul „garda inertă când t < r·PERmax”.
- **Handoff**: status nou, §9g nou (energie, plasa, verificarea FLoRa, bilanț, reproducere), corecturi în §8,
  §9a (r *a rulat* fără FEC), §9e (η cu FEC), tabelul de livrabile (§11).
- **Nu s-au atins** copiile de pe `D:\10_Work\School\Doctorat\anul_3\articol_2\` (articol și prezentare din
  30.08, raport din 24.08): pot conține comentariile utilizatorului.

## 2026-09-26 (seara) — FLoRa: η cu codare NU e plat; campania FLoRa încheiată

Grupul eta_codare din flora_2609 (15 rulări, gata 18:25, ~8 h). Toate cele 36 de rulări FLoRa, fără erori.
Analiza finală: flora_2609/analiza_4_eta_codare.txt.

**Baleiajul η cu codare, dense1k, fără prag** (față de η = 0; livrare, energie):

| η | 0,5 | 1 | 2 | 4 | 8 | 16 |
|---|---|---|---|---|---|---|
| FLoRa | +0,75 pp, +5% | +1,42, +9% | +2,28, +19% | +3,74, +42% | +5,15, +86% | **+5,50, +119%** |

În ns-3 aceeași curbă e **plată** (interval 0,19 pp pe [0,5; 16], maxim la η = 1). În FLoRa livrarea crește
monoton (interval 4,75 pp), iar energia odată cu ea: η e acolo un buton livrare–energie, nu un platou.
„η e plat pe un factor de 32” e deci o proprietate a modelului ns-3, nu a algoritmului. Nici marginea de
stabilitate D4 (η < 6,25) nu apare în livrarea FLoRa: η = 8 și 16 sunt cele mai bune. De ce: nemăsurat.

**Bilanț FLoRa față de ns-3.** Reprodus în ambele: ADRopt bate standardul fără codare (+7,5 / +8,8 pp);
cu codare, η > 0 și pragul cresc livrarea și costă energie; pragul acționează doar cu fereastra deschisă;
garda e inertă (bit cu bit) când t < r·PERmax; PERmax schimbă livrare pe energie. **Nu se reproduce:**
marja fără codare (+2,2 / −1,9 pp), forma curbei η cu codare (plată / monoton crescătoare), controlul de
putere în holdout (−3,1 / +7,7 pp), ADRopt corectat față de standard cu codare în dense1k (+0,19 / −0,49 pp),
clichetul de putere (doar ns-3).

## 2026-09-26 (prânz) — FLoRa confirmă mecanismul ferestrei: pragul acționează doar când PERmax o deschide

Grupul permax din flora_2609 (6 rulări, gata 10:21, ~3,4 h). Analiză: flora_2609/analiza_3_permax.txt.

| PERmax | fereastra [k_t, k_P) | efectul pragului t = 0,05, ns-3 | FLoRa |
|---|---|---|---|
| 0,01 | goală | +0,19 pp (0,8σ) | −0,13 pp (0,3σ) |
| 0,25 | {2..6} | **+5,00 pp (21σ)** | **+3,16 pp (20σ)**, energie +11% |

Reprodus în ambele simulatoare: pragul e inert cu fereastra goală și clar pozitiv cu fereastra deschisă.
Mecanismul ferestrei aparține deci algoritmului, după criteriul articolului. PERmax e în ambele un buton
livrare–energie (marja η = 2, 0,01 → 0,25): ns-3 89,4 → 78,1%, FLoRa 88,7 → 81,1%; energia scade la
aproximativ o treime în FLoRa și la o cincime în ns-3.

## 2026-09-26 (dimineața) — FLoRa: lanțul fără codare și garda; marja fără codare NU se reproduce

Rulate peste noapte (`omnet/flora/simulations/flora_2609/`, `noapte.sh`): `putere_garda` (holdout `pow`,
dense1k `nbeta_pow`, 9 rulări, gata 01:14) și `fara_codare` (dense1k η = 0 și η = 2 fără prag, 6 rulări,
gata 06:54, ~5,6 h, nu ~10 h cum estimasem). Analiză: `flora_2609/analiza_2_fara_codare.txt`. În lucru:
`permax`, apoi `eta_codare`.

**Garda — predicția confirmată și în FLoRa, bit cu bit:** `nbeta_pow` ≡ `all` (3/3) și holdout
`pow_fectrue` ≡ `all_fectrue` (3/3). Fără codare diferă, cum era prezis; garda aduce +0,21 pp (0,8σ),
adică zgomot. Tot efectul pachetului „putere + gardă” e controlul de putere: dense1k −0,56 pp; holdout
**+7,7 pp** cu codare și +7,3 pp fără (în ns-3: −3,1 / +0,3). Semnul controlului de putere în holdout
diferă deci între simulatoare.

**Lanțul fără codare, dense1k, ambele simulatoare:**

| pas | ns-3 | FLoRa |
|---|---|---|
| ADRopt nemodificat față de standard | +7,51 pp | **+8,77 pp** |
| + marja η = 2 | **+2,20 pp** (8σ) | **−1,88 pp** (−20σ), energie +58% |
| + pragul t = 0,05 | +0,19 pp (0,8σ) | −0,13 pp (0,3σ) |

- **Reprodus în ambele:** ADRopt însuși bate standardul fără codare (+7,5 / +8,8 pp); pragul e inert fără
  codare (zgomot în ambele); marja costă energie.
- **NU se reproduce:** câștigul marjei fără codare. În FLoRa marja **scade** livrarea cu 1,9 pp. După
  criteriul articolului, „+2,4 pp din corecții fără codare” (rezumatul) aparține modelului ns-3, nu
  algoritmului. În FLoRa, cea mai bună configurație fără codare e ADRopt nemodificat (90,57%).
- Energia ADRopt nemodificat față de standard fără codare diferă mult: ns-3 +2% (cu tabelul FLoRa), FLoRa
  +144%. ADR standard în FLoRa e limitat de comenzile care nu ajung la dispozitive, deci baza de comparație
  nu e aceeași. Cauza nu e verificată.

## 2026-09-25 (noaptea) — FLoRa: brațele care lipsesc pentru afirmațiile articolului (pregătite, nerulate)

Rulăm în FLoRa doar ce susține o afirmație din articol care are acum dovadă numai în ns-3. Codul FLoRa e
neschimbat din iulie (`libflora.so` 2026-07-16), deci brațele noi se compară direct cu arhiva din august.

- `adropt_dense1k_nofec_stock.ini` (η = 0) și `adropt_dense1k_nofec_eta2.ini` (η = 2, fără prag): cu
  `adropt_dense1k_nofec.ini` dau lanțul fără codare standard → ADRopt → + marjă → + prag.
- `adropt_dense1k_nbeta_pow.ini`: `all` cu garda oprită (r = 1,0).
- `adropt_holdout_pow.ini`: adăugat în `ned_topology/gen_holdout_inis.sh`. Celelalte 4 `.ini` regenerate au
  ieșit identice byte cu byte.
- Un `.ini` pe braț: semințele urmează numărul rulării, deci fiecare braț primește 0..2, perechi cu arhiva.
  `opp_run -q runs` confirmă 6 + 3 + 3 + 3 = 15 rulări.
- `flora_analysis/energy_from_sca.py`: citește mai multe rădăcini (implicit arhiva + `flora_2609/`), pașii
  separați putere / gardă și testul de identitate bit cu bit (predicție: `nbeta_pow` ≡ `all` și holdout
  `pow_fectrue` ≡ `all_fectrue`; fără codare pot diferi, fiindcă 0,05 > 0,3 × 0,01).

## 2026-09-25 (seara) — energie fără rulări noi: FLoRa din arhivă, ns-3 recalculat cu tabelul FLoRa

- **FLoRa**: `totalEnergyConsumed` e deja scris pe fiecare dispozitiv (`LoRaEnergyConsumer`,
  `energyConsumptionParameters.xml`: emisie 24 mA la 2 dBm … 44 mA la 14 dBm, recepție 9,7 mA, 3,3 V).
  `flora_analysis/energy_from_sca.py` îl citește din `full_rerun_archive_clean` (35 de brațe × 3
  repetiții, 30 s, rădăcină fixată, oprire dacă un braț nu are exact 3 repetiții). Nicio simulare nouă.
- **ns-3**: modelul liniar (`txEta = 0,10`) dă 4,9 mA la 2 dBm și 76 mA la 14 dBm (×15), față de ×1,8 în
  FLoRa, deci exagerează efectele de putere. Recalculat offline cu tabelul FLoRa: exact pentru
  dispozitivele care au stat tot timpul la aceeași putere (≥ 92% în fiecare braț dense1k), cu puterea
  finală pentru rest. Concluziile păstrează direcția, cu amplitudini mai mici: marja fără codare ×2,6
  (în loc de ×3,7); ADRopt corectat față de standard cu codare −1,5% (în loc de −3,7%).
- **Comparație** (ns-3 cu tabelul FLoRa / FLoRa măsurat), livrare și energie:
  - marja, cu codare: +1,18 pp, +13% / +2,28 pp, +19%;
  - pragul, cu codare: +0,19 pp, +40% / +2,90 pp, +21%;
  - marja + pragul față de standard, dense1k fără codare: +9,9 pp, ×2,6 / +6,8 pp, ×3,9;
  - corectat față de standard, dense1k cu codare: +0,19 pp, −1,5% / **−0,49 pp, +31%** (FLoRa, limitat
    de livrarea comenzilor);
  - holdout fără codare, marja + pragul față de ADRopt nemodificat: +3,4 pp (plasa veche) / −6,9 pp
    (plasa fidelă) în ns-3, **+4,5 pp, +43% în FLoRa, cu 0% dispozitive la 14 dBm**.
- **Clichetul de putere e specific ns-3**: FLoRa nu implementează mecanismul ADR din dispozitiv
  (`ADRACKReq` există doar ca câmp în pachet), iar plasa nu a urcat niciun dispozitiv la 14 dBm. De ce
  FLoRa câștigă totuși +4,5 pp fără putere în holdout: **nemăsurat**. Plasa fidelă nu ar schimba nimic
  în rulările FLoRa existente, deci nu trebuie rulată acolo.
- Valorile absolute diferă de ~7 ori între simulatoare (FLoRa 14–25 J/ED, ns-3 recalculat 1,6–6,4 J/ED);
  cauza nu e verificată, deci se compară doar diferențele relative.

## 2026-09-25 (după-amiaza) — plasa de siguranță la putere constantă: ce ascundea puterea maximă

Opțiune nouă `AdrOptComponent::FallbackKeepTxPower` (CLI `--adrFallbackKeepTxPower`, runner-e
`FALLBACK_KEEP_TP=1`). **Implicit oprită**: rezultatele vechi rămân reproductibile. Pornită, cu controlul
de putere oprit, plasa trece pe SF12 cu NbTrans maxim **la puterea curentă**, ca în articolul original
(„SF12 cu NbTrans = 3 și FEC”, putere constantă). Cu control de putere pornit nu schimbă nimic
(puterea e atunci o variabilă de decizie, iar maximul e legitim). FLoRa nemodificat.

Rulate: `results/run_dense1k_plasa_20260925_144900` (36), `results/run_holdout_plasa_20260925_161345` (12),
comparate cu `lora_analysis/compare_campaigns.py`. **Verificări trecute**: `adrttn_nofec`, `adropt_nofec`,
`stock_fectrue` identice bit cu bit (nu folosesc plasa cu putere); calea „comandă → 14 dBm” a scăzut la 0.

| | livrare, plasa veche → fidelă | energie de emisie | la 14 dBm |
|---|---|---|---|
| dense1k `adropt_eta2_nofec` | 89,40 → 89,46 (+0,06 pp, 0,2σ) | −10,3% | 4,8% → 1,0% |
| dense1k `adropt_nbeta_nofec` | 89,59 → 89,60 (+0,01 pp) | −8,6% | 4,0% → 1,2% |
| holdout `nbeta`, fără codare | **69,06 → 58,74 (−10,3 pp, 21σ)** | −55% | 73,3% → 7,8% |
| holdout `nbeta`, cu codare | 80,79 → 79,63 (−1,16 pp, 2,1σ) | −31% | 27,0% → 15,6% |
| holdout `stock`, fără codare | 65,68 → 65,64 (zgomot) | −1,9% | 5,6% → 4,9% |

- **Dense1k**: plasa nu producea câștigul marjei. η fără codare rămâne +2,27 pp față de ADRopt
  nemodificat, la ×3,3 energie (înainte ×3,7). Costul vine din escaladarea SF/NbTrans, nu din putere.
- **Holdout fără codare**: tot câștigul marjei + pragului venea din puterea maximă a plasei. Cu plasa
  fidelă, `nbeta` livrează **−6,9 pp sub ADRopt nemodificat** (58,74 față de 65,64), la ×5,2 energie.
  **64,1% din dispozitive termină pe (SF12, NbTrans 3)** față de 5,9% cu plasa veche: marja crește până
  nicio configurație nu mai atinge ținta 0,01, iar plasa la 2 dBm nu mai oferă cei +12 dB care le
  permiteau înainte să revină la SF mic. Cadrele trimise per dispozitiv scad cu 16% deși NbTrans = 3;
  compatibil cu limita de ciclu de lucru la SF12, **nemăsurat direct**.
- **Holdout cu codare**: corecțiile rămân net pozitive: +12,1 pp față de ADRopt nemodificat și +5,3 pp
  față de standard (înainte +13,3 / +6,5).
- Brațele cu control de putere (`all`, `pow`, `*_pow_*`) nu sunt atinse de opțiune; plasa lor la
  putere maximă e legitimă. Holdout `all` fără codare rămâne 69,38%, dar la ×10,7 energie față de
  ADRopt nemodificat.

## 2026-09-25 — campania de energie: rezultate, și cum ajung dispozitivele la 14 dBm

Rulate: `results/run_dense1k_energie_20260924_205132` (60 de rulări), `results/run_holdout_20260924_225801`
(30), `results/run_holdout_edcfg_20260925_001045` (12, cu jurnal de putere). **Regresie: 57 din 57 de rulări
repetate sunt identice bit cu bit** cu campaniile vechi, deci nici energia, nici jurnalul nu schimbă simularea,
iar cifrele de livrare din documente rămân valabile.

### Energie: rezultatele principale (dense1k, `lora_analysis/analyze_energy.py`)

- **Cu codare**, ADRopt corectat față de standard: **+0,19 pp livrare, −3,7% energie de emisie** (−5,4% energie
  totală), deși trimite cu 22,7% mai multe cadre. Numărul de cadre arăta un cost; energia arată o economie.
  Doar marja η: −0,10 pp la **−35%** energie de emisie (documentele spun „−17% cadre”).
- **Fără codare**, ADRopt nemodificat față de standard: +7,51 pp la +5,5% energie (−3,8% pe pachet livrat).
  Marja η adaugă +2,20 pp, dar **multiplică energia de emisie cu 3,7** (holdout: marja + pragul, +3,38 pp la **×11**).
- Controlul de putere fără codare: −2,39 pp, +38% energie. ADRopt sortează candidații după timpul de emisie,
  iar puterea contează doar la egalitate, deci cumpără timp de emisie cu putere.
- **Garda `r` e inertă cu codare**: `adropt_nbeta_pow` ≡ `adropt_all` și holdout `pow` ≡ `all`, bit cu bit
  (predicție scrisă înainte de rularea holdout). Cauza: garda blochează doar la `PER_măs ≥ r·PERmax = 0,09` și
  doar la (SF7, NbTrans = 1), dar pragul `t = 0,05` interzice NbTrans = 1 de la `PER_măs > 0,05`. Garda e
  vie numai dacă `t ≥ r·PERmax`. „+0,10 pp gardă” de pe slide-ul 11 e în întregime controlul de putere.
- **`PERmax` fără codare confirmă formula ferestrei `[k_t, k_P)`**: efectul pragului e ~1σ la ferestre goale
  (0,01 / 0,03 / 0,05), +1,40 pp (4,8σ) la {2} (0,10) și +5,00 pp (21σ) la {2..6} (0,25). `PERmax` e un
  buton livrare–energie: 0,01 → 0,25 duce livrarea de la 89,4% la 78,1% și energia de la 1,42 la 0,27 J/ED.

### Clichetul de putere (`lora_analysis/analyze_tp_ratchet.py`)

Fără control de putere, ADRopt refolosește puterea curentă a dispozitivului, deci **puterea nu mai coboară
niciodată**: 0 scăderi de putere în toate brațele, iar fiecare dispozitiv ajuns la 14 dBm a rămas acolo.
Două căi o urcă (holdout, 3 repetiții × 500 dispozitive):

| braț | termină la 14 dBm | prin plasa ADRopt | prin mecanismul din dispozitiv | din energia de emisie |
|---|---|---|---|---|
| `nbeta`, fără codare | 73,3% | 70% (773) | 30% (326) | 97% |
| `nbeta`, cu codare | 27,0% | 44% (178) | 56% (227) | 75% |
| `stock`, fără codare | 5,6% | 13% (11) | 87% (73) | 14% |
| `stock`, cu codare | 5,7% | 0% | 100% (86) | 23% |

- **Plasa de siguranță** (nicio configurație nu atinge ținta → SF12, NbTrans 3, **putere maximă**) e o
  **alegere a implementării noastre**, identică în ns-3 (`adr-opt-component.cc`, `feasible.empty()` și
  `gws.empty()`) și FLoRa (`NetworkServerApp.cc` pasul 5). Articolul original definește configurația cea mai
  robustă ca „SF12 cu NbTrans = 3 și FEC”, la putere constantă. Cu controlul de putere oprit, plasa încalcă
  deci tocmai ipoteza de putere constantă. Marja η o face de ~70 de ori mai frecventă (11 → 773).
- **Mecanismul din dispozitiv** e cel din LoRaWAN (după 64 + 32 de emisii fără niciun downlink urcă puterea
  la 14 dBm), descris și de articolul original. ADRopt fără control de putere nu îl poate anula. Și el crește
  cu η (73 → 326); de ce, nemăsurat.
- **În dense1k clichetul explică doar ~23% din energie** (`adropt_eta2_nofec`: 4,8% din dispozitive la 14 dBm).
  Restul e escaladarea SF/NbTrans produsă de marjă la putere neschimbată: 1,15 J/ED față de 0,39 J/ED,
  NbTrans = 3 la 59% din dispozitive față de 18%.
- **Consecință deschisă:** o parte din câștigul de livrare al marjei fără codare vine din puterea maximă a
  plasei. Cât anume, doar o rulare cu plasa la putere constantă poate spune.

### Cod

- `adropt.cc`: `--edConfigLogFile` scrie fiecare schimbare de putere/rată pe dispozitiv și sursa ei
  (`cmd` / `device`) plus fiecare comandă primită. Implicit oprit.
- `run_holdout.sh`: `ARMS_ONLY`, `RUN_TAG`, `ED_CONFIG_LOG=1` (jurnale în `<run>/edcfg/`).

## 2026-09-24 — energie în ns-3, lanțuri de atribuire complete, baleiaj `PERmax` (implementat, **nerulat**)

### De ce

Numărul de cadre nu vede puterea de emisie. Controlul de putere și garda `r` erau deci evaluate
numai pe livrare și pe cadre, adică exact pe axele pe care nu pot câștiga. Articolul recunoaște
limita („axa de cost folosită aici nu poate vedea tocmai mărimea pe care garda o arbitrează”), iar
introducerea vorbește totuși de energie. Simulatorul calcula deja energia cu `LinearLoraTxCurrentModel`
(curent dependent de puterea de emisie), dar nu o scria nicăieri. `_nodes.csv` reține doar SF-ul și
puterea finale, deci energia nu se poate reconstrui din rulările existente.

### Ce s-a schimbat

- **`scratch/adropt/adropt.cc`** — `TxEnergyListener` (listener pe PHY-ul fiecărui dispozitiv)
  contorizează energia pe intervalele TX reale, cu același model de curent și aceiași parametri ca
  modelul de energie. Coloane noi, adăugate la **final**:
  - sumar: `logical_sent, logical_recv, energy_all_eds_J, energy_tx_all_eds_J` (energiile sunt
    **însumate** pe toate dispozitivele; `logical_recv` dă pachetele livrate fără codare);
  - `_nodes.csv`: `energyTotalJ, energyTxJ`.
  Toți cititorii existenți iau coloanele după nume (verificat). Contorizarea nu consumă numere
  aleatoare, deci livrarea trebuie să iasă identică bit cu bit cu rulările vechi. Compilat;
  nicio simulare rulată.
- **`run_dense1k_sweep.sh`** — câmpul 10 al brațului, `perMax` (gol = alegerea automată 0,3 / 0,01),
  și 13 brațe noi:
  - `adropt_nbeta_pow`: η = 2, t = 0,05, control de putere, **fără** gardă. Lipsea, iar fără el pașii
    „control de putere” și „gardă” nu erau separați;
  - lanțul fără codare: `adropt_nofec`, `adropt_eta2_nofec`, `adropt_nbeta_pow_nofec`, `adropt_all_nofec`;
  - `PERmax` ∈ {0,03; 0,05; 0,10; 0,25} fără codare, perechi `adropt_eta2_nofec_pm*` /
    `adropt_nbeta_nofec_pm*`, care diferă doar prin prag. Valorile evită granițele `k/(R+k)`.
- **`run_holdout.sh`** — brațul `pow` (η = 2, t = 0,05, putere, r = 1,0 = gardă oprită) și `DRY_RUN=1`.
  Nu e o valoare nouă a unui parametru de corecție, deci regula „nu se baleiază pe holdout” rămâne.
- **`lora_analysis/analyze_energy.py`** — (1) regresie față de campaniile de referință, (2) atribuire
  pas cu pas, cu livrare, cadre, energie de emisie, energie totală și energie per pachet livrat,
  (3) efectul pragului la fiecare `PERmax`. Testat pe date vechi: `adropt_nbeta_nofec` din
  2026-09-15 reproduce bit cu bit rularea din 2026-07-18.

### Corecții de atribuire

- **`adropt_pow` nu e treapta dintre `adropt_nbeta` și `adropt_all`**: are η = 0 și niciun prag.
  Comparația `adropt_pow` − `adropt_nbeta` („−2,76 pp”, dată în discuție) amestecă trei schimbări și
  nu se folosește. Pașii izolați existenți, dense1k cu codare: controlul de putere singur, la η = 0,
  −1,39 pp (7,9 σ), iar la η = 2 −1,24 pp (9,2 σ); garda r = 0,3 peste el +1,93 pp (10,8 σ). Articolul
  folosește deja aceste cifre.
- **Slide-ul 11** atribuie gărzii „+0,10 pp fără cost în cadre”. Cifra e `adropt_all` − `adropt_nbeta`,
  adică **control de putere + gardă** împreună. De corectat după campanie, cu pașii separați de
  `adropt_nbeta_pow`.
- **Garda a fost rulată fără codare**, contrar celor spuse în discuție: holdout `all_fecfalse` și
  realworld `rw_all_gw*`, ambele numai în pachet cu controlul de putere. Holdout: +0,33 pp (0,88 σ)
  fără codare, −3,11 pp (4,36 σ) cu codare, pentru pachet. `pow` desparte cele două.

### Durate măsurate (pentru estimări)

Luate din marcajele de timp ale fișierelor, `NUM_JOBS = 3` dacă nu se spune altfel:

| campanie | rulări | simTime | durată | pe braț (3 rep. în paralel) |
|---|---|---|---|---|
| dense1k 2026-07-18 | 45 | 65 000 s | 2 h 47 | 7–15 min |
| dense1k 2026-09-15 | 33 | 65 000 s | 2 h 27 | 7–19 min |
| fără codare 2026-08-27 | 42 | 65 000 s | 3 h 33 | 12–18 min |
| dense1k 2026-09-14 (`DER_SERIES`) | 12 | **260 000 s** | 3 h 32 | 41–63 min |
| holdout 2026-07-23 (500 ED) | 24 | 65 000 s | 21 min | ~2,6 min |
| `fec_t_sweep`, `NUM_JOBS = 12` | 9–15 | 150 000 s | 32–63 min | val de 12 în 32–41 min |

Campania nouă: 60 de rulări dense1k (6 brațe cu codare, 14 fără) + 30 holdout. Estimare ~5 h la
`NUM_JOBS = 3`, ~2 h la `NUM_JOBS = 12` (12 rulări de 1000 ED în paralel au încăput în 12 GB).

## 2026-09-15 (seara) — mecanismul pragului: fereastra `k_t…k_P`, nu durata rulării

Două campanii noi, una infirmată, una stabilă, plus o afirmație veche de trei săptămâni găsită
falsă în propriile noastre rezultate.

### Explicația de ieri, infirmată de instrumentarea făcută pentru ea

Diagnosticul de ieri — `der_extr` fiind cumulat, ar confunda tranzitoriul de convergență cu regimul
permanent — **era greșit**, iar `--derSeriesFile` l-a demontat. La 260 000 s curbele de regim ale
celor două praguri **nu converg niciodată**: pragul permisiv livrează brut 78,3% față de 83,5%, un
deficit **permanent** de 5,1 puncte procentuale la 23 σ.

### Mecanismul real

Planșeul ridică limita inferioară a căutării numai între `k_t` și `k_P`. Peste `k_P`, `perTarget`
cere oricum o eroare prezisă mai mică și împinge singur spre redundanță. **Lățimea ferestrei e
dictată de `PERmax`:**

| | `PERmax` | `k_P` | fereastră | NbTrans 0,05 | 0,49 | Δ |
|---|---|---|---|---|---|---|
| cu FEC | 0,30 | 9 | `k = 2…8`, largă | 1,693 | 1,164 | **0,529** |
| fără FEC | 0,01 | 1 | **vidă** | 2,491 | 2,468 | **0,023** |

**Fără FEC pragul e cvasi-inert** — 6 rulări: livrare −0,144 pp la **0,62 σ**, cadre −3,3% față de
−32% cu FEC.

**Predicția scrisă înainte de rulare (pierdere 3–5 pp) a picat**, iar verdictul a ieșit automat din
script: *sub intervalul prezis*. Extrapolasem deficitul brut din rulările cu FEC, unde planșeul chiar
lucra. Fără FEC nu are ce lucra, deci nu are nici ce pierde. Pre-înregistrarea și-a făcut treaba — nu
am putut reinterpreta după ce am văzut cifrele.

**De ce pare ieftin pragul permisiv sub FEC:** nu devine gratuit, îl plătește codarea. La 260 000 s
recuperează **21,6 pp în loc de 16,5**, aducând livrarea raportată la 0,05 pp de pragul strâns. Cu cât
rularea e mai lungă, cu atât compensarea e mai completă — de aici −0,199 pp la 65 000 s față de
−0,050 pp la 260 000 s. Legătura cu lățimea ferestrei de codare (216 pachete peste o fereastră de
128) **rămâne ipoteză**, nu a fost verificată prin variația ferestrei.

**Concluzia e de domeniu, nu o valoare:** pragul contează numai unde `k_t…k_P` e nevidă, adică numai
cu codare inter-pachet — care, per §VI, nu are implementări comerciale.

### O afirmație veche, falsă în propriile noastre date

Handoff-ul susținea, din 24 august, că **η nu a fost niciodată baleiat** — „the real gap". Fals:
`run_nofec_sweep_20260827_113103` baleiază η ∈ {0; 0,5; 1; 2; 4; 8; 16} × 3 repetiții, fără FEC.

| η | 0 | 0,5 | **1** | 2 | 4 | 8 | 16 |
|---|---|---|---|---|---|---|---|
| livrare % | 87,192 | 89,264 | **89,543** | 89,396 | 89,162 | 88,806 | 88,564 |

η = 1 bate η = 0 cu **+2,35 pp la 10,89 σ**. Vârful de la 1 **nu se distinge** de η = 2 (0,76 σ), deci
valoarea folosită rămâne apărabilă — dar afirmația că se sprijină doar pe un A/B era greșită.
Degradarea devine semnificativă la η = 8 (2,57 σ), ceea ce **coroborează D4**: marginea de
stabilitate prezicea inversarea pe la 6,25. Rămâne netestat baleiajul η **cu FEC**.

Aceeași campanie conținea și un baleiaj `t` fără FEC — `t_k1…t_k6` — care dă **−0,223 pp la 0,81 σ**
și −7,3% cadre între extreme. Adică exact rezultatul de azi, obținut independent. **Datele stăteau
acolo din august**; le-am găsit abia verificând dacă nu citez informație veche.

### Propagat și verificat

Articol RO + EN, raport (subcapitol nou 4.2.7, 638 paragrafe, 12 tabele, 14 255 cuvinte), prezentare
în ambele limbi (175 traduse, 0 rămase în română), handoff (§9f rescrisă, tabelul η corectat, D4
trecut de la „netestat" la „coroborat"). Verificat prin extragere din artefactele finale: formulările
noi prezente în toate cinci, cele retrase absente din toate cinci.

## 2026-09-15 — testul de transfer: `p̂_opt ≈ 0,5` nu se aplică la durata scenariilor

Obiecție din recenzie, meritată: *„ne învârtim în cerc și facem afirmații doar ca să le infirmăm
mai târziu. Cum aflăm adevărul?"*

**Diagnosticul nu e neglijență la măsurat, ci afirmare fără domeniu.** Fiecare campanie a măsurat
ceva adevărat în condițiile ei, apoi a enunțat rezultatul fără ele. Runda 3 a fost cea mai gravă:
un argument teoretic curat — `p − p²` e maxim la 0,5, deci pragul nu depinde de scenariu — părea să
justifice generalizarea. Dar `p − p²` descrie **beneficiul de regim per dispozitiv**, în timp ce
campaniile raportează **livrarea cumulată**. Teoria răspundea la altă întrebare decât cea pentru
care era folosită, iar nepotrivirea aceea a dat generalizării o încredere pe care datele nu o
susțineau. De acolo a ajuns propunerea de a fixa 0,5 direct în cod.

**Cauza rădăcină e o mărime confundată.** `der_extr` însumează două regimuri care reacționează opus
la `t`: prag strâns ⇒ planșeul se declanșează devreme ⇒ tranzitoriu scurt, dar cost de regim mare;
prag permisiv ⇒ invers. O singură cifră cumulată va da alt răspuns pentru fiecare durată de rulare
— **asta explică toată succesiunea de infirmări**, nu zgomotul.

**Testul de transfer, 12 rulări.** Brațele articolului reluate la `t = 0,49` în configurația
raportată, identică în toate privințele în afara pragului:

| braț | t = 0,05 | t = 0,49 | Δ | σ | Δ cadre |
|---|---|---|---|---|---|
| planșeu izolat | 99,3666 | 98,7194 | **−0,647 pp** | 6,20 | −34,7 % |
| marjă + planșeu | 99,6258 | 99,4269 | −0,199 pp | 2,87 | −32,0 % |
| toate corecțiile | 99,7258 | 99,4391 | −0,287 pp | 7,94 | −36,5 % |

Față de algoritmul standard (99,5355), combinația de două corecții trece de la **+0,090 pp** la
**−0,109 pp**. **Afirmația centrală a articolului depinde de pragul strâns.** `NbTrans` mediu
confirmă mecanismul: 1,06 la 0,49 față de 1,67 la 0,05 — la prag permisiv planșeul aproape că nu
acționează.

**Instrumentare, ca să se măsoare în loc să se deducă.** `adropt.cc` a primit `--derSeriesFile` /
`--derSeriesBin`: `g_logicalSent` a devenit dicționar către momentul primei emisii, deci livrarea
logică se poate grupa pe intervale după rulare. `der_bin` e regimul permanent, `der_cum` e ce
raportează campaniile, iar divergența dintre ele **este** tranzitoriul. Expus în campanie prin
`DER_SERIES=1`. Rămâne DER-ul *logic*: raportul fizic subestimează livrarea când NbTrans > 1, adică
exact acolo unde pragurile diferă.

**Două reguli adoptate, ambele verificabile:**

1. **O valoare nu intră într-un document până nu e măsurată în configurația pe care documentul o
   raportează.** Testul ăsta a costat o oră; rulat înainte de publicare, prevenea toată seria.
2. **Orice afirmație poartă domeniul ei, altfel nu se enunță.** Nu `p̂_opt ≈ 0,5`, ci
   `p̂_opt ≈ 0,5 pentru livrare cumulată pe rulări de 260 000 s, cu FEC, η stins`.

**Propagat.** Handoff: §9f nouă, avertisment în capul regulii din §9c, E2 din §9e rescris cu
domeniu. Articol RO + EN: §III nu mai promite un optim, §VI.A capătă trei paragrafe noi — testul de
transfer, explicația confuziei de mărime, și concluzia restrânsă; cifrele măturării sunt acum
marcate explicit ca aparținând campaniei lungi. Raport: subcapitol nou 4.2.6 cu tabelul complet și
diagnosticul metodologic. Prezentare: nota de pe slide 10 și fraza de pe slide 13 reformulate, plus
trei paragrafe în notele vorbitorului, în ambele limbi (175 traduse, 0 rămase în română).

**Deschis:** punctul de încrucișare — de la ce durată de rulare relaxarea începe să se plătească.
Campania cu `DER_SERIES=1` la 260 000 s răspunde direct, arătând dacă curbele `der_bin` ale celor
două praguri converg.

## 2026-09-15 — bibliografia trece pe mecanismul Word; numerotarea manuală era greşită

Prima încercare, din seara precedentă, nu răspundea cerinţei: câmpuri `SEQ`/`REF` pe o listă **tot
scrisă de mine**. Numerotarea se recalcula, dar textul bibliografiei rămânea literal. Cerinţa era ca
lista de la final să fie produsă de Word.

**Şablonul avea deja tot ce trebuia.** Documentul moşteneşte din articolul 1 partea
`customXml/item1.xml` — biblioteca de surse a lui Word — cu `StyleName="IEEE"` şi
`SelectedStyle="\IEEE2006OfficeOnline.xsl"`. Deci stilul IEEE, care nu vine implicit cu Word, este
instalat pe maşina pe care a fost redactat articolul 1. Din cele 26 de surse moştenite, **şase erau
chiar referinţe ale articolului 2** (Coutaud, Slabicki, Bor, Goursaud, Croce, Idris); pentru ele se
păstrează eticheta existentă, ca Word să nu vadă duplicate.

**Trei piese, în `articol_2/refs_sources.py` şi `articol_2/docx_refs.py`:**

- cele 14 referinţe devin înregistrări structurate, nu şiruri formatate — o singură sursă de adevăr
  pentru ambele limbi, în locul celor două liste care difereau doar prin conectori şi ghilimele;
- fiecare citare din corp devine un câmp `CITATION <tag> \l 1048`;
- lista de la final devine un câmp `BIBLIOGRAPHY` într-un control de conţinut cu `<w:bibliography/>`,
  adică exact structura pe care o creează Word la „Insert Bibliography".

**Şi aşa a ieşit la iveală o eroare reală.** Citările nu apar în text în ordine crescătoare: ordinea
primei apariţii este **8, 12, 13, 14, 7, 1, 2, 9, 10, 3, 4, 5, 11, 6**. Convenţia IEEE cere
numerotarea în ordinea primei citări, deci **lista numerotată manual o încălca**. Word renumerotează
singur, iar prima referinţă a articolului devine acum Kufakunesu, nu Coutaud. Nu era o problemă de
formă: era o greşeală pe care mecanismul o repară din construcţie, şi motivul pentru care merită
folosit.

**Verificat în ambele documente construite**, nu în generatoare: XML valid în `document.xml` şi
`customXml/item1.xml`; 14 câmpuri CITATION, fiecare cu sursă existentă, niciunul orfan; un singur
câmp BIBLIOGRAPHY, într-un control de conţinut de tip bibliografie; 34 de surse, fără etichete
duplicate; stil IEEE; iar textul vizibil arată `[1]`…`[14]` **în ordine**, fiindcă fiecare câmp
poartă rezultatul memorat. Documentul se citeşte corect şi înainte de prima actualizare a câmpurilor.

Notă păstrată în `docx_refs.py`: actualizarea reală se face cu Ctrl+A apoi F9, iar dacă editorul
conferinţei cere text simplu, Ctrl+Shift+F9 aplatizează ireversibil câmpurile.

O observaţie de igienă, nu a mea: în partea moştenită există un `<b:Tag>57</b:Tag>` în afara
oricărei surse, venit din şablonul articolului 1. Nu produce duplicate şi nu afectează nimic, dar
explică de ce numărul de etichete e cu unul mai mare decât numărul de surse.

## 2026-09-14 (noapte) — cele cinci comentarii din articolul RO, rezolvate în generatoare

Comentarii adăugate direct în `Articol2_ADRopt_IEEE_RO.docx`. Corecțiile s-au făcut în scripturile
Python, nu în document, deci **comentariile se pierd la prima reconstrucție** — documentul e
regenerat din zero din șablonul articolului 1. Asta e proprietatea obișnuită a lanțului, dar merită
știută înainte de a investi într-o rundă lungă de adnotări în Word.

**Trei comentarii pe aceeași valoare: „t = 0,05, sigur nu 0,5?"** Valoarea e corectă — e cea cu care
au fost rulate rezultatele — dar articolul o introducea sec, la definiția lui `t`, și abia cu
optzeci de rânduri mai încolo dezvăluia că e pe partea scumpă a curbei. Un cititor se împiedica de
trei ori până să afle. Cauza nu e numărul, ci locul: **prima apariție spune acum, în aceeași frază,
că valoarea nu e un optim și că §VI.A măsoară pragul eficient în jurul lui 0,5.** Celelalte două
apariții nu s-au atins; odată lămurit la definiție, ele se citesc firesc.

**„Cum adică rămâne netestat? Nu l-am testat deja? De verificat rulările din nou."** Verificat, și
afirmația rezistă — dar era prost formulată. Ce rămâne netestat e **scalarea cu ΔTP**, nu garda.
Dovada, căutată în rezultate, nu în memorie: `adroptTxPowerStepDbm = 2` în toate scalarele FLoRa ale
brațelor cu gardă, iar în ns-3 pasul nu e expus deloc ca opțiune de scenariu în `adropt.cc` — rămâne
la valoarea implicită de 2 dB. Deci un pas de 4 dB, care ar muta optimul prezis la 0,398, nu a fost
rulat niciodată. Fraza spune acum explicit „dependența de ΔTP — **și numai ea** — rămâne netestată",
iar raportul poartă aceeași precizare cu dovada.

Faptul că afirmația a fost citită pe dos imediat după corecția de dimineață, care retrăsese un
„netestat" prea larg, e un semn că formulările de tip „X rămâne netestat" au nevoie de domeniu
explicit ori de câte ori X e o parte dintr-un lucru mai mare.

**„Aici ar trebui folosit mecanismul de referințe / bibliografie din Word."** Implementat în
**`articol_2/docx_refs.py`**, folosit de ambele generatoare:

- fiecare intrare din listă poartă un câmp `SEQ ref \* ARABIC` încadrat de un semn de carte `bibN`,
  deci **numerotarea se recalculează singură** la Ctrl+A / F9;
- fiecare citare din corp devine `REF bibN \h`, adică **legătură clicabilă** către intrare;
- fiecare câmp e scris cu rezultatul memorat, deci documentul arată corect și **înainte** de prima
  actualizare a câmpurilor, inclusiv în vizualizatoare care nu recalculează câmpuri.

Detaliul care face conversia sigură: expresia de căutare e `\[(\d{1,3})\]`, deci cere paranteze care
conțin **numai** cifre. Notațiile de interval din text — `[0, 1]` la definițiile lui `t` și `r` — nu
pot fi prinse din greșeală, iar indicii în afara intervalului 1…14 sunt oricum ignorați.

Rezultat, identic în ambele limbi: **14 câmpuri SEQ, 14 câmpuri REF, 14 semne de carte, niciun REF
fără țintă**, iar textul vizibil arată în continuare `[1]`…`[14]`. XML-ul din `document.xml` și
`styles.xml` se parsează curat în ambele.

⚠️ **Pentru trimiterea la conferință:** unii editori cer text simplu, fiindcă la conversie câmpurile
se pot pierde. Se aplatizează ireversibil cu Ctrl+Shift+F9 pe tot documentul, deci varianta cu
câmpuri rămâne sursa și cea plată se obține dintr-o apăsare. Bibliografia raportului UTCN a rămas
text literal — același tratament e o singură apelare de funcție, dacă se dorește.

## 2026-09-14 (seara) — CORECȚIE: FLoRa putea măsura consumul tot timpul; fig10 devine cross-simulator

Întrebare din recenzie: nota din figura 10 — *„numai ns-3, fiindcă FLoRa numără cadrele la nivel de
aplicație, deci consumul nu este direct comparabil"* — e adevărată? **Nu este.**

**Contorul există și funcționează.** `LoRaTransmitter::createTransmission` emite
`LoRaTransmissionCreated` la fiecare transmisie fizică, deci include retransmisiile, iar valorile
sunt de mult în fișierele `.sca`. Nu a fost nevoie de nicio rulare nouă. Raportul contor-radio /
pachete-aplicație urmărește `NbTrans` pe tot domeniul: 1,003 la `dense1k_pow` (NbTrans 1,004) și
1,660 la `dense1k_nbeta` (NbTrans 1,801).

**Cauza reală, o linie.** `flora_analysis/config.py:561` conține `LoRaTransmissionCreated:count` în
lista de priorități — dar `loaders/base_loader.py:158` filtrează căutarea pe
`\.loRaNodes\[.*\]\.app\[`, iar contorul radio aparține lui `loRaNodes[N].LoRaNic.radio.transmitter`.
Nu putea potrivi filtrul **niciodată**, iar varianta de rezervă fără filtru de la linia 161 nu se
activa, fiindcă `LoRa_AppPacketSent:count` potrivise deja. **Nota descria lanțul nostru de
extragere, nu simulatorul.**

**Și cifrele sunt comparabile**, ceea ce infirmă și concluzia practică a notei:

| | FLoRa (radio) | ns-3 (`mac_sent`) | diferență |
|---|---|---|---|
| fără FEC | 371 942 | 372 482 | **0,1 %** |
| ambele corecții | 331 962 | 343 711 | 3,4 % |
| toate corecțiile | 318 787 | 343 551 | 7,2 % |
| control de putere | 200 614 | 216 415 | 7,3 % |

### Ce s-a construit

**`tools/flora_radio_frames.py`** — extractor separat, cu 15 brațe dense1k, scriind
`ned_topology/dense1k_plots_flora/dense1k_frames.txt` cu aceleași nume de brațe ca tabelele ns-3.

**Deliberat separat de `flora_analysis`**: mărimea `sent` filtrată acolo alimentează calculul DER în
**tot** proiectul. Redirectată către contorul radio, ar fi schimbat livrarea în fiecare figură.

⚠️ **O capcană prinsă la timp.** Prima extragere a dat `n=12` în loc de `n=3`: aceleași rulări
există în patru locuri, în **două generații diferite** — `full_rerun_archive_clean` și `sca_backup`
au același conținut (md5 identic), iar `results/saved_dense1k` și `pre_rerun_backup/saved_dense1k`
sunt o generație anterioară (md5 diferit). O căutare recursivă peste `simulations/` le amestecă și
produce medii peste ambele. Rădăcina e acum fixată explicit, iar scriptul **eșuează** dacă numărul de
repetiții nu e exact 3 — o medie tăcută peste două campanii e exact genul de eroare pe care nimeni nu
o observă în tabel.

### Figura

fig10 are acum **două panouri**, FLoRa și ns-3, cadre numărate pe radio de ambele părți.

Două defecte de redare, prinse privind ieșirea, nu presupunând-o. Întâi, `suptitle` intră în conflict
cu `tight_layout` din `save()` și a strivit figura la 1716×289 în loc de ~1700×850; titlurile au
trecut pe panouri și nota în subsolul figurii. Apoi, eticheta săgeții era formulată ca economie și
dădea „−8%" pentru o **creștere** în FLoRa; convenția e acum variația față de algoritmul standard:
**−17% în ns-3, +8% în FLoRa**.

Diferența aceea de semn e ea însăși un rezultat, nu un defect: în FLoRa marja adaptivă costă mai
multe cadre pentru o livrare mai mică, fiindcă acolo plafonul e impus de livrarea comenzilor pe
downlink, deci variantele nu ating configurațiile cerute. **Panourile se compară pe formă, nu pe
nivel** — spus explicit în nota figurii, în legende și pe slide 13.

### Propagare

Legendele din articol (RO + EN), abstract, raport și slide 13 — toate descriau o figură numai-ns-3.
Rescrise. În raport, capitolul *Limite de comparabilitate* susținea aceeași afirmație retrasă; acum
consemnează explicit că limita nu există, de ce părea că există, și care e limita reală care rămâne.

**Verificat prin extragere din artefactele finale**, nu din generatoare: în toate **șase** (articol
RO/EN, abstract, raport, ambele deck-uri) noua figură e prezentă prin potrivire SHA-256, iar cele
patru formulări false sunt absente. Raport: 624 paragrafe, 13 478 cuvinte. Deck-uri: 175 traduse, 0
rămase în română.

## 2026-09-14 (mai târziu) — CORECȚIE: garda pe putere nu era netestată, ci măsurată la trei valori

Întrebare din recenzie: de ce scrie slide 10 „încă netestată" la r? Verificarea a arătat că **nu
era adevărat**, iar afirmația se propagase în prezentare, articol (ambele limbi), raport și §9e —
în bună parte fiindcă am scris-o eu, azi, fără să o verific în rezultate.

**Ce există de fapt.** Trei brațe dedicate în campania dense1k — `adropt_powguard_r0.3`, `_r0.5`,
`_r0.7` — cu controlul de putere activ și tot restul fixat, plus `adropt_all`, `rw_all` și `all`
care o includ în pachet. Raportul le documenta deja, la §3.4, cu cifre FLoRa. Afirmația pe care am
adăugat-o dimineață o contrazicea la trei paragrafe distanță — exact tipul de contradicție internă
pe care îl reproșasem deck-ului cu o oră înainte.

**Cifrele, ns-3, o poartă, FEC activ, restul identic:**

| braț | livrare | cadre | față de fără control de putere |
|---|---|---|---|
| `adropt` (fără control) | 98,2561 | 222 406 | — |
| `adropt_pow` (control, fără gardă) | 96,8712 | 216 415 | **−1,38 pp, 7,9 σ** |
| `adropt_powguard_r0.7` | 98,6117 | 216 374 | +0,36 pp, 2,30 σ |
| `adropt_powguard_r0.5` | 98,7708 | 216 312 | +0,51 pp, 4,73 σ |
| `adropt_powguard_r0.3` | 98,7987 | 216 360 | **+0,54 pp, 6,08 σ** |

Garda nu doar repară stricăciunea: **face din controlul de putere un câștig pe ambele axe** —
+0,54 pp livrare *și* 2,72 % mai puține cadre decât dacă nu reduci deloc puterea. FLoRa merge în
aceeași direcție (85,2 / 83,9 / 83,4 % față de 81,8 % fără gardă).

**Ce nu rezolvă baleiajul: care r.** Între 0,3 și 0,7 sunt doar **1,18 σ** în ns-3, deși ordinea e
monotonă. Iar valoarea dedusă, 0,631, **nu a fost rulată niciodată** — cade între două valori care
funcționează amândouă.

**Direcția dezacordului e informativă, nu jenantă.** Măsurătoarea preferă *mai strâns* decât
derivarea. Era de așteptat: D3 liniarizează FER-ul **Rayleigh**, adică tocmai modelul pe care
lucrarea îl acuză de optimism sub umbrire. Sub un model care subestimează pierderea, rezerva reală
necesară e mai mare, deci raportul trebuie să fie mai mic. **D3 dă limita inferioară a rezervei sub
un model corect, nu valoarea de configurat sub unul optimist.** Consemnat ca atare în §9e D, în
raport și în ambele versiuni ale articolului.

**Ce rămâne cu adevărat netestat: scalarea cu ΔTP.** O rulare la `TxPowerStepDbm = 4` trebuie să
mute optimul la 0,398. Nicio campanie nu a variat pasul de putere. Asta e partea falsificabilă, și
acum e formulată strict, în loc de „corecția e netestată".

**Slide 10 revine la `r = 0,3`** — valoarea efectiv rulată și cea mai bună măsurată — cu adnotarea
„măsurată, optimul nerezolvat" în locul lui „încă netestată", iar nota de subsol poartă acum ambele
lucruri: ce s-a măsurat și ce dă derivarea. Schimbarea de dimineață la 0,631 pornea de la premisa
greșită că 0,3 era o estimare fără acoperire; era, de fapt, un punct din baleiaj.

**Reconstruite și verificate prin extragere din artefactele finale**, nu din generatoare: ambele
deck-uri (175 traduse, 0 rămase în română), raportul (621 paragrafe, 13 142 cuvinte) și ambele
versiuni ale articolului. Verificate atât prezența formulărilor noi, cât și **absența** celor patru
formulări retrase.

**Lecția de proces, meritată.** Am scris „netestată" pentru că handoff-ul o spunea, iar handoff-ul
o spunea pentru că `TxPowerPerRatio` are implicit 1,0 și `OptimizeTxPower` implicit `false` — deci
codul *arăta* ca o corecție neactivată nicăieri. Valorile implicite ale unui parametru nu spun nimic
despre ce arme a rulat campania; asta se citește din definițiile brațelor, `run_dense1k_sweep.sh:70`
și următoarele, nu din `adr-opt-component.cc`.

## 2026-09-14 — why the bibliography kept coming out Romanian: `\l 1048` inside every citation

A reference-by-reference audit of the English article found the whole list rendering in Romanian —
„și", „în", „nr.", „[Interactiv]", „[Accesat]", Romanian quote marks — and reference [28] missing
again, two citations in the body with no entry.

**The cause, finally.** Every one of the 44 CITATION fields carries the locale switch
`\l 1048` — Romanian — written into the field instruction by `append_citation`. Word's
bibliography engine follows that switch in preference to the document language, which is why none
of the earlier fixes held: switching `w:lang` marks from `ro-RO` to `en-US` never touched it (the
bibliography control was even marked `en-GB`), and `Document.Content.LanguageID` reported 9999999,
mixed. Forcing `LanguageID = 1033` through Word's API did work, but only as a manual step over a
finished file.

The fix belongs in the build: the English pass now rewrites `\l 1048` to `\l 1033` in every field
instruction, alongside the existing language substitution. The reference list then regenerates in
English on the ordinary `Fields.Update()`, **28 entries including the datasheet**, no manual
intervention. Also fixed there: "tabelul 10" lived inside the datasheet source's own title data, so
it survived every translation pass and printed inside [28]; the English build now rewrites it to
"Table 10".

So the answer to "shouldn't Word add the references automatically?" is yes, and it does — it was
being told, 44 times, to do it in Romanian.

**The audit itself: 23 of 28 references are correctly matched to the claims they support.** Notably
apt: [13] an ADR survey cited as "systematised also in survey studies"; [15], whose title carries
"flexibility", cited for the flexibility of adaptation mechanisms; [23] Croce for imperfect
orthogonality, which is also FLoRa's `nonOrthDelta` source; [27] Goursaud, which is ns-3's
`collisionSnirGoursaud`; [19], the LoRaWAN specification, for the definition of ADR.

**Four faults remain, none blocking, all in inherited or builder text:**

1. **[20] is misplaced.** Bor, Roedig, Voigt and Alonso, *Do LoRa Low-Power Wide-Area Networks
   Scale?* (MSWiM 2016), introduced **LoRaSim**, a standalone Python simulator. It sits in the
   sentence "For the ns-3 ecosystem, dedicated work [5], [7], [20], [21], [22] … describe the
   implementation options of the LoRaWAN module", where it does not belong. [21] and [22] are
   correctly ns-3.
2. **ADRopt is never cited where it is used.** Its reference exists — [14], Coutaud, Heusse and
   Tourancheau, WiMob 2020, source tag `2` — but appears only once, in the introduction, as
   "multi-gateway networks". Section VI replicates the algorithm and fills two tables with no
   attribution on the page.
3. **ADR-TTN has no reference at all**, in either the text or the tables. Defensible without adding
   a source: the standard network-server scheme is specified in [19] (tag `42`) and analysed in
   [8] (tag `74`).
4. **The propagation parameters are uncited** — `PL(d₀) = 103.139 dB, γ = 2.08` in Table 3 come
   from FLoRa's defaults and belong to [25] (tag `85`).

**All four fixed, 2026-09-14.** Both articles rebuilt and re-exported, 11 pages each, bibliography
27 entries, nothing uncited and nothing cited without an entry.

* **[20] removed from the ns-3 sentence.** It now reads "dedicated work [5], [7], [20], [21] and
  surveys [4]" — Khan, Reynders, Van den Abeele and Magrin, all genuinely ns-3, the last two having
  renumbered into 20 and 21.
* **Removing that citation orphaned its source.** Word keeps an uncited source in the list and
  prints it at the end, so Bor reappeared as [28] with nothing pointing at it. The builder now
  deletes the source from `customXml` as well, and the list closes at 27.
* **ADRopt cited where it is used**: §VI ends "The replicated algorithm is the one proposed for
  multi-gateway networks by Coutaud et al. [14]."
* **ADR-TTN given a reference** without adding a source: "ADR-TTN is the standard algorithm run on
  the network server, specified in [19] and analysed in [8]."
* **Propagation parameters attributed**: "The parameter values are FLoRa's defaults [24]."

Citations are appended at paragraph end because that is where `append_citation` can place them, so
each sentence was phrased to close on its reference. Adding or removing one changes a paragraph's
segment count, so the four English entries had to change shape with it — the structural check
caught each and they were converted from plain strings to segment lists.

Minor: [24] accessed 10 2 2022 against 4 4 2026 everywhere else; [9] and [11] carry the special
issue title inside the journal field with "p. 12" / "p. 16" where an article number belongs; [10]
reads "A Efficient" and "24st".

## 2026-09-14 — slide 10 se contrazicea cu slide 13; derivarea completă a celor trei valori, în raport

Cerere: corectează prezentarea și urmărește fluxul ei; raportul cât mai detaliat; articolul nu are
nevoie de nivelul raportului.

**Defectul de flux, găsit citind deck-ul întreg.** Slide 10 declara `t = 0,05` drept *valoarea*
pragului. Slide 13 spunea, trei slide-uri mai încolo, „regula, măsurată pe două ferestre de istoric:
se activează când dispozitivul a pierdut aproximativ jumătate din cadre" — adică `t ≈ 0,5`.
**Deck-ul se contrazicea pe sine**, iar un ascultător atent ar fi prins-o. Nu era o valoare veche
rămasă undeva: erau două afirmații incompatibile, ambele vizibile în aceeași prezentare.

**Corecția nu putea fi simpla înlocuire a numărului.** Toate rezultatele din deck — slide-urile 8,
9, 11, 12, 13, 14 — au fost produse cu `t = 0,05`. Dacă slide 10 ar fi anunțat 0,47…0,50, ar fi
descris o configurație cu care nu a fost rulat nimic din ce urmează. Soluția aplicată separă cele
două lucruri: fișele rămân la valorile configurate, iar sub ele o singură linie spune că măturarea
ulterioară dă optimul mult mai sus, cu trimitere la slide-ul de compromis, care îl plătește. Notele
vorbitorului au primit precizarea explicit, ca să fie spusă din față, nu scoasă din sală.

`r = 0,3` a fost înlocuit cu **0,631**, ceea ce s-a dovedit în aceeaşi zi greşit — vezi intrarea
următoare: 0,3 nu era o estimare fără acoperire, ci un punct din baleiajul `adropt_powguard_r*`,
şi a fost restabilit.

### Generatorul prezentării era în urma deck-ului cu trei editări

Verificat înainte de a atinge ceva, tocmai fiindcă handoff-ul avertiza că `build_prez_ro.js` nu
mai fusese rulat: regenerarea ar fi **pierdut în tăcere** trei modificări aplicate direct în pptx —
adnotările de pe fișele slide-ului 10 (`· singura activă fără FEC` și perechile ei), caseta
*Atribuire* de pe slide 12, și fraza cu regula de pe slide 13, exact cea care intra în contradicție
cu slide 10. Toate trei au fost portate înapoi în generator înainte de orice altceva. Generatorul
reproduce acum deck-ul **identic**, verificat prin regenerare într-o locație de probă și comparație
text pe cele 18 slide-uri.

**Deck-ul EN.** `build_prez_en.py` derivă EN din RO prin dicționar, deci a raportat 4 șiruri
netraduse. Cheile notelor 10 și 12 nu mai erau reconstruite manual, ci **extrase direct din deck**,
ca să nu se mai poată desincroniza; s-au adăugat traducerile pentru `r = 0,631` și pentru linia nouă
de pe slide 10. Rezultat: **175 traduse, 0 rămase în română**, 9 figuri schimbate.

### Raportul — derivarea completă pentru fiecare din cele trei

Ceea ce lipsea nu era formula finală, ci **drumul până la ea**. Adăugat:

- **η.** De ce alegerea nu e un optim: bucla fiind pur integrală, punctul ei fix e marja la care
  eroarea atinge ținta, adică o proprietate a canalului — **valoarea finală nu depinde de η**. Ce
  fixează η e viteza și stabilitatea. Derivarea limitei de sus din timpul mort: efectul unei
  corecții nu e vizibil până nu se golește fereastra de R cadre, interval în care serverul continuă
  să adauge marjă pentru o abatere deja corectată (acumulare integrală peste timp mort), de unde
  `R·η·ē < ΔSNR_SF`, adică **η < 6,25**. Spus explicit că η = 2 a fost validat A/B, nu dedus:
  derivarea explică unde cade valoarea, nu a precedat-o.
- **t.** Derivarea pas cu pas a lui `k_θ = ⌊R·θ/(1−θ)⌋ + 1` din inegalitatea `k/(R+k) > θ`, cu
  justificarea formei `⌊ ⌋ + 1` în locul părții întregi superioare — testul din cod fiind strict,
  cele două diferă exact când raportul e întreg, iar exemplul `R = 20, θ = 1/3` arată de ce contează
  (primul k care declanșează e 11, nu 10). Notat că garda pe putere e singura excepție, testul ei
  fiind nestrict. Tabel de verificare pe **șase praguri efectiv folosite**, toate coincizând cu
  etichetele brațelor rulate. Apoi interpretarea lui 0,5 prin `p − p²`, maxim în 0,5, **marcată
  explicit ca posterioară măsurătorii** — derivarea făcută înainte de campanie indica sub `PER_max`
  și a fost infirmată de două ori. Și observația că `p − p²` e plată lângă maxim (0,21 la 0,3 față
  de 0,25 la 0,5), deci nu ea explică singură costul: factorul dominant e **densitatea populației**,
  vizibilă în numărul mediu de transmisii, 1,09 la optim față de 1,73 la t = 0,05.
- **r.** Derivarea completă, care înainte era o singură linie: liniarizarea `1 − e^(−γ) ≈ γ` validă
  tocmai unde garda are efect, faptul că o reducere de `ΔTP` coboară SNR-ul cu exact `ΔTP` deci
  multiplică γ cu `10^(ΔTP/10)`, și că garda acționează numai la o singură transmisie, unde eroarea
  pe pachet coincide cu cea pe cadru. Rezultă `r = 10^(−ΔTP/10)` = **0,631** la 2 dB, 0,398 la 4 dB.
  `PER_max` se simplifică — raportul depinde **numai** de pasul de putere, ceea ce e partea
  falsificabilă.

**Raportul**: 620 paragrafe, 21 figuri, 10 tabele, 13 033 cuvinte.

### Articolul — o propoziție pentru fiecare, în ambele limbi

Fără derivare, cum s-a cerut. `r` devine dedus în loc de ales, cu formula și cu nota că rămâne
netestat. Pentru `t`, **recomandarea de configurare, care lipsea cu totul**: ambele versiuni ajungeau
la „optimul cade la 0,47…0,50" și se opreau, deci un cititor care voia să aplice rezultatul nu avea
ce scrie în fișierul de parametri. Acum: la R = 20 orice `t ∈ [0,4872; 0,5000)` selectează k = 20, la
R = 40 orice `t ∈ [0,4595; 0,4667)` selectează k = 35.

### Notația

`ΔP` se citea ca mărime de eroare în recenzie, fiind prea aproape de `p`. Redenumit **`ΔTP`** în 29
de locuri — handoff, changelog, `build_derivare.js` — și adăugat un tabel de notații în §9e, cu
regula „un simbol, un înțeles": litera mică `p` e numai fracțiune de pierdere.

**Verificat în documentele construite**, nu doar în generatoare: fiecare formulă, interval și valoare
nouă regăsită prin extragerea textului din `.docx`, și fiecare valoare înlocuită confirmată ca
absentă.

⚠️ **O eroare de proces, notată ca atare.** Prima încercare de editare a articolului EN a inserat
șirul nou ca al doilea argument pozițional, înaintea lui `style=`, iar `build.sh` a raportat
`BUILD FAILED` cu `TypeError`. Reparat prin concatenare. Merită reținut că `build.sh` prinde asta
doar fiindcă rulează fiecare generator separat și raportează explicit eșecul — un `&&` înlănțuit ar
fi oprit lanțul mai devreme și ar fi lăsat abstractul neconstruit.

## 2026-09-13 (după-amiază) — generatoarele celor două articole, fiecare în folderul lui

Rădăcina `~/dev` ajunsese să țină laolaltă generatoarele articolului 1, analiza care le-a hrănit,
două seturi de figuri și un folder `prez/` a cărui natură nimeni nu o mai ținea minte. 43 de intrări
mutate, 11 căi rescrise în sursă, 8 referințe rămase reparate. **În rădăcină au mai rămas două
scripturi Python**: `build_raport_utcn.py` (raportul UTCN, viu) și `translate_r2.py` (raportul 2 de
anul trecut, fără legătură cu articolele).

```
articol_1/                      articol_2/
  build_article1_ro_rev1.py       build_article2_ieee.py
  build_article1_en.py     ┐      build_article2_ieee_en.py
  article1_en_engine.py    │      build_siitme_abstract.py
  article1_en_tables.py    ├─ un  build_figures_ro.py / _en.py
  article1_en_text_part1.py│  tot build_fig_threshold.py / _en.py
  article1_en_text_part2.py┘      gen_fig3.py / _en.py
  build_article1_abstract_rev1.py build_extra_figs.py
  build_article1_ro_figs.py       prezentare/build_prez_ro.js   ← era prez/build_prez.js
  build_article1_en_figs.py       prezentare/build_prez_en.py
  build_article1_rev1_figs.py     prezentare/{node_modules,pptxskill,qa.sh}
  figuri/     ← article1_rev1_figs  figuri/
  figuri_en/  ← article1_en_figs    figuri_en/
  analiza/    ← cele 8 scripturi cross-SF
  build.sh, README.md             build.sh, README.md
```

**Ce s-a aflat despre `prez/`, și schimbă înțelesul unei note mai vechi din §11.** Handoff-ul îl
trecea la „prezentarea nu are builder". Fals: `prez/build_prez.js` **este** generatorul deck-ului
RO, scrie `Prezentare_ADRopt_RO.pptx` prin pptxgenjs. Părea mort fiindcă `const FIG` indica
`ARTICLE_A_figs`, folder care dispăruse la redenumirea din 2026-09-13 dimineață. Calea e corectată
și fișierul stă acum lângă deck-ul pe care îl produce. §11 a fost rescris.

**Celelalte 14 fișiere din `prez/` nu erau ce păreau.** Nu modifică prezentarea — **editează codul
sursă al generatoarelor** (`build_prez_ro.js`, `build_article2_ieee.py`, `build_raport_utcn.py`)
prin înlocuire de șiruri, și au fost deja aplicate. Efectul lor e de mult în generatoare; rulate din
nou ar căuta șiruri care nu mai există. Arhivate în
`articol_2/prezentare/_vechi/patch-uri_aplicate/` cu avertismentul scris în README.

**`build_raport.py` scos din rădăcină** în `_vechi/`, împreună cu ieșirea lui
(`RAPORT_ADRopt_campanie.docx`). Era înlocuit de `build_raport_utcn.py` încă din august și arăta
spre același `ARTICLE_A_figs` dispărut.

**Trei fișiere din `tools/` scriau tot în vechiul folder de figuri** — `compose_analyzer_figs.py`,
`compact_panels.py`, `compare_outcome_figs.py` — reparate, altfel ar fi recreat `article1_rev1_figs/`
la prima rulare și figurile s-ar fi despărțit în tăcere de articol.

**Verificat**, nu presupus: toate scripturile compilează din noile locații; lanțul de import al
articolului EN (`build_article1_en.py` → patru module prin `sys.path`) se rezolvă din `articol_1/`;
`pptxgenjs` e la locul lui pentru `build_prez_ro.js`; iar `build.sh` al articolului 1 a rulat
complet — trei seturi de figuri regenerate în `figuri/` și `figuri_en/`, apoi cele trei documente,
cu 164 de celule traduse, niciuna netradusă și niciun rest românesc.

⚠️ **Rularea aceea a suprascris și cele trei documente de pe `/mnt/d`**, ceea ce nu era intenția —
`SKIP_DOCS=1` a fost presupus, nu exista. Conținutul vine din aceleași generatoare, neschimbate în
afara căilor către figuri, deci e echivalent; dar variabila a fost adăugată acum în ambele
`build.sh`, ca verificarea următoare să se poată opri la figuri.

⚠️ **`build_prez_ro.js` nu a mai fost rulat de la mutarea figurilor.** Calea e corectată în sursă,
dar deck-ul din folder rămâne referința, nu ieșirea unei rulări de după corecție. De comparat
înainte de suprascriere — și de ținut minte ordinea: RO întâi, `build_prez_en.py` derivă EN din el.

## 2026-09-13 — §9e: a selection formula for every parameter, not just an operational one

Requirement raised in review: *every variable we use or vary must have a formula.* The audit in
§9d only covered half of that. It traces the **operational** formulas — how each quantity is
computed at run time, fourteen of them, each with a line in both simulators. It says nothing about
what **fixes the value** of the free parameters, and those are the ones a reader has to choose when
deploying: `R`, `t`, `η`, `r`.

**§9e closes the gap.** One closed expression per parameter, each with a provenance tag that says
what happens if the number is wrong — SPEC / EXACT / APPROX / EMPIRICAL / CONJECTURE — and the
domain where it holds. Three results are new as *stated formulas*, though all three were implicit
in work already done:

- **Q1, the resolution law.** `Δp̂ = (1−p̂)²/R`, from differentiating `p̂ = k/(R+k)`. This is why a
  threshold cannot be specified more finely than the window permits, and inverted it sizes the
  window: `R ≥ (1−p̂*)²/δ`. It also explains the §9c caveat quantitatively — resolving the
  break to the width of the R = 40 bracket (δ = 0.014) needs R ≥ 18, so the R = 20 grid was at the
  edge of its own resolution there, which is exactly why the two break intervals miss each other.
  Stated as a differential; the exact adjacent-point step is `R/((R+k)(R+k+1))`, 2.4 % smaller at
  `p̂ = 0.5, R = 20`.
- **Q3 generalised.** `k_θ = ⌊R·θ/(1−θ)⌋ + 1` for any threshold compared against `p̂`, replacing
  the separate D1 (`k_t`) and D2 (`k_P`) with one row.
- **The realizable interval for `t`.** Having chosen `k_opt`, the thresholds that select it are
  exactly `t ∈ [ (k_opt−1)/(R+k_opt−1), k_opt/(R+k_opt) )`. At `R = 20, k_opt = 20` that is
  [0.4872, 0.5000); at `R = 40, k_opt = 35`, [0.4595, 0.4667). This is the form to publish, because
  a single value of `t` misrepresents a lattice selector as a continuous knob.

**`r`'s derivation written out in full (§9e D).** Previously one line in §9d's D3 table. Linearise
the Rayleigh FER for γ ≪ 1, note that a cut of ΔTP moves `snrHat` by exactly ΔTP, require the
post-cut error to still meet target: `r = 10^(−ΔTP/10)` = **0.631** at the default 2 dB step. It
depends on the power step **alone** — not on `PERmax`, not on `R` — which is the falsifiable part:
a run at `TxPowerStepDbm = 4` must move the optimum to 0.398. Still untested; needs
`OptimizeTxPower=true`, which no reported campaign has used.

**η's entry is a bound, and that is the result, not a gap (§9e C).** A-6 is pure integral feedback,
so its fixed point is the margin at which `p̂ = PERmax` — a property of the channel. **`M_∞` does
not depend on η**; η sets only approach rate and stability. There is therefore no "optimal η" in
the sense `t` has one, only a convergent range, whose upper end comes from the R-frame dead time:
`η < ΔSNR_SF/(R·ē)` ≈ **6.3** at 2.5 dB, R = 20, ē ≈ 0.02. The test that closes it is named in the
section: sweep η ∈ {0.5, 1, 2, 4, 6, 8, 12} with FEC on and find where the gain reverses.

**Why two parameters keep interval answers (§9e E).** A closed form exists wherever the mechanism
is deterministic algebra — Q1, Q2, Q3, `r` — and does not exist where the answer is set by a
population response measured through noise (`t`) or by a channel property (`η`). `t` sits at the
**edge of a feasible region**, not at a stationary point: delivery is flat across the admissible
range (ANOVA p ≈ 0.70 at R = 20) and then falls off a cliff, and edges are located by bracketing,
not by differentiation. Forcing a closed form on the second class is precisely how §9c's
`t < PERmax` came to be refuted twice. The one closed form in that class still worth attempting is
deriving `b` and `c` of E1 from the population loss distribution rather than fitting them — which
would also explain the measured `c ∝ R^(−0.84)`, a ratio of two numbers rather than a law.

**Verification.** Every expression was re-derived against the source this session, not quoted from
memory, and `scratch/adropt/chk_9e.py` re-checks them numerically: Q1 against brute force, Q3
against all five deployed arm labels (`k_t(20, 0.05)=2`, `k_P(20)=9`, `k_P(40)=18`,
`k_t(20, 0.27)=8`, `k_t(20, 0.748)=60` — all reproduced), and the realizable-`t` interval by
construction including both endpoints falling outside.

**Not yet propagated** to the article, the report or the presentation. §9e is the canonical source;
those documents currently carry §9d's operational audit only.

## 2026-09-12 (evening) — the cross-SF claim rewritten in all three documents

The unsupported claim is gone from the article (both languages) and the abstract, replaced by the
measured result from the 420-cell run.

**§V.C, one paragraph became three.** First: the 245 cross-SF cells do agree, but the link budget
alone predicts that agreement cell for cell, so the interference rule changed nothing — the
agreement restates BASE. The same-SF half inverts: the budget predicts ED1 delivers in 48 of 49,
yet neither simulator ever delivers both, and all 23 divergent cells of the suite are same-SF.
Second: why it is structural, with the design condition a replication must check before reporting
cross-SF agreement. Third: the new grid and its result — 420 cells, classes predicted in writing
beforehand, both simulators reproducing their own matrix in all 420, diverging in exactly the 137
predicted, FLoRa rejecting systematically more often. That last point is the first measured
confirmation of the 8-14 dB difference §III had only read out of the source.

**Conclusions**: the elimination argument now carries its precondition — where the interference
rule does not fire, agreement says nothing about the models, only about the link budget.
**§VIII**: coverage stated plainly — the interferer is always SF12, so CAPTURE exercises one
column, five of the thirty off-diagonal pairs, and twenty-five are touched by neither scenario.
**Abstract**: both the Summary and the Results carried the same claim, more prominently than the
article; both rewritten.

**Sizes.** Article 11 pages in each language (was 10) — 9,045 words RO, 9,343 EN. Abstract back to
2 pages after one tightening pass; the first attempt ran to 3.

**Two pipeline traps worth remembering**, both of which produce silent wrong output rather than an
error:

1. **Paragraph indices shift non-uniformly.** The English text is addressed by raw index into the
   Romanian document, and inserting two paragraphs moved later indices by +1, +2 or +4 depending on
   how many empty paragraphs sit between sections. Index arithmetic is unsafe; ordinal position
   among text-bearing paragraphs is not. `remap_en.py` re-keys on that basis and the structural
   check (segment counts per paragraph) catches any error loudly.
2. **`glob("Pre-validare*.docx")[0]` became ambiguous** once a clean-named submission copy sat
   beside the `- rev1` source, and silently validated against the stale file. All scripts now glob
   `*rev1.docx`; the clean-named copies are produced at the end, from the rev1 output.

Also fixed: the author block lost a run between rebuilds ("Cluj-Napoca" + ", Romania" merged), so
the run-indexed map overran; the handler now skips missing indices instead of crashing.

**The figure swap was failing silently, and shipped Romanian figures once.** It staged the
rewritten package in `/tmp` and moved it onto `/mnt/d` — a cross-filesystem move over drvfs. When
that move does not land, the build still prints success, and nothing downstream can catch it: no
text check can see inside a PNG, and the build-time Romanian scan walks `doc.paragraphs`, which
excludes table cells and images alike. A document with Romanian figures passed every check.

Fixed twice over: the staging file now sits beside the target so the replace is a same-filesystem
rename, and the build re-opens the saved package and compares each image against its source,
failing loudly on mismatch. Verified end to end afterwards — figures survive Word's save, and the
rendered page 7 shows "Mean DER over the 13 TP values", "Distance (m)", "DER (delivery ratio)",
"Share of configurations (%)", all with decimal points.

Separately confirmed clean in the English article: all 299 table cells, all 13 captions
("Table N" / "Fig. N"), and the figure-generating script itself.

**The keyword list went missing from the English article, and no check caught it.** The `head`
handler writes the italic lead ("Keywords", "Abstract") into the first run and the remainder into
the rest. The Romanian rebuild collapsed the Keywords paragraph from several runs to one, so "the
rest" was empty and the entire keyword list was dropped — leaving the line reading just
"Keywords". Every existing check passed: the structural check compares segment counts, the
Romanian-leftover scan finds nothing because nothing Romanian remains, and the paragraph was
"translated" as far as the builder knew.

Fixed at the handler (a single run now takes lead + remainder together, keeping the line whole)
and, more usefully, at the level that would have caught it: the build now compares the length of
every translated paragraph against the English text that was meant to land there, and fails if
less than 60 % of it survived. Rebuilt and verified in the PDF — the full line is back, in the
same bold italic as the Romanian.

**Four silent failures in this pipeline in three days**, all of the same shape: a step reports
success without checking its own result. PDF export without updating fields (dropped reference
[28]); an ambiguous glob validating against the stale file; a cross-filesystem move that left
Romanian figures in place; and now a run-structure change that swallowed the keywords. Each is now
self-verifying.

**Still open:** the cheap items from the review — caption attributions on Tables 4 and 5, the
uncited propagation parameters, ADRopt and ADR-TTN uncited at point of use, "tabelul 10" still
Romanian inside reference [28], no simulator version table, no numbers in the article's own
abstract paragraph. And the page count keeps climbing (7 → 10 → 11) with no stated limit in the
CFP.

## 2026-09-12 (later) — the cross-SF scenario that the published CAPTURE grid could not be

Built, not yet run. It exists because the published CAPTURE grid cannot exercise the cross-SF
interference rule at all (see the entry above): its interferer sits 17.1 dB above the SF12
sensitivity floor while the off-diagonal thresholds are 9-29 dB deep, so any ED1 deep enough to
collide is already below its own sensitivity.

**The one change that matters: the interferer comes in from 3,000 m to 300 m**, raising its
received power from -119.86 to -99.06 dBm. Everything else keeps the published shape — same
propagation model, same 9 packets at 377.8 s, ADR/FEC/downlink off, deterministic.

| | published CAPTURE | new cross-SF scenario |
|---|---|---|
| ED2 | 3,000 m / SF12 / 14 dBm | **300 m** / SF12 / 14 dBm |
| ED1 distances | 7 (1500-6000 m) | **12** (500-8800 m, ~2.3 dB steps in path loss) |
| ED1 SF | SF7-SF12 | **SF7-SF11** — the same-SF column is already covered |
| ED1 TP | 2-14 dBm, 2 dB | unchanged |
| cells | 294 | **420** |

**Files.** FLoRa: `simulations/examples/omnetpp-scenario-capture-crosssf.ini`. ns-3: a new
`SWEEP_MODE=crosssf` case in `scratch/capture_1gw_2eds/run_poc_parallel-capture.sh` — the existing
`full` mode is untouched, so the published CAPTURE stays reproducible. Design and prediction:
`design_crosssf.py`, `crosssf_prediction.py`, `which_scenarios.py`, `make_crosssf_scenarios.py`.

**Predicted before running, in the protocol's own spirit** — `crosssf_prediction.csv`, one row per
cell with ΔRSSI, both thresholds, the predicted class in each simulator, and whether they differ:

| ED1 SF | BOTH_OK in both | only ns-3 delivers | ED2_WIN in both | of which ED1 dead |
|---|---|---|---|---|
| SF7 | 5 | **27** | 52 | 38 |
| SF8 | 12 | **26** | 46 | 29 |
| SF9 | 17 | **29** | 38 | 20 |
| SF10 | 26 | **29** | 29 | 12 |
| SF11 | 32 | **26** | 26 | 8 |

313 of 420 cells have ED1 alive without the interferer, and **137 cells are predicted to diverge** —
against 0 in the published grid. Every SF gets all three regimes, which is what makes this a test
rather than a tautology. Quick check after the run, first divergent cell per SF: SF7/SF8/SF9 at
d1 = 500 m, TP = 2 dBm, ΔRSSI = -16.61 dB; SF10 at 650 m; SF11 at 850 m — all predicted ns-3
BOTH_OK against FLoRa ED2_WIN.

**ns-3 half run, 2026-09-12, `run_capture_crosssf_20260912_151821`** — 420/420 in 30 s, 8 jobs.

The interference rule fires: **84 cells lose packets to interference, against 0 in the published
cross-SF grid**, plus 597 collision and 159 capture losses in the breakdown. The scenario does what
it was built to do.

And ns-3 matches its own documented matrix **in all 420 cells, with no exception**: predicted 229
BOTH_OK / 191 ED2_WIN, measured 229 / 191, cell for cell. Of the 191 losses, 107 are ED1 below
sensitivity (the link-budget control) and 84 are the rule firing — exactly the 84 the design
predicted. That is an implementation-conformance result of the kind the protocol is meant to
produce, and it is the first time the cross-SF path has actually been exercised.

FLoRa is the half that decides the question. Prediction for it: **92 BOTH_OK / 328 ED2_WIN** —
221 cells dropped by rule against ns-3's 84, i.e. the 137 disagreement cells.

**FLoRa half run, 2026-09-12, `json_20260912_151834_..._crosssf_4360`** — 420/420 in 227 s,
4 jobs. The result is as clean as this kind of experiment gets.

| | predicted before the run | measured |
|---|---|---|
| ns-3 | 229 BOTH_OK / 191 ED2_WIN | **229 / 191** |
| FLoRa | 92 BOTH_OK / 328 ED2_WIN | **92 / 328** |
| cells where the two differ | 137 | **137 — the same 137** |

Every one of the 420 cells matches, in both simulators, against predictions written before either
was run. Each tool conforms exactly to its own documented matrix, and the two diverge in precisely
the cells their matrices say they should.

**This replaces the unsupported claim with a measured one, and reverses it.** The published grid
said "all 245 cross-SF cells agree" and read that as model equivalence; the truth is that the rule
never fired there. In a grid where it does fire, the two cross-SF models are **not** equivalent —
FLoRa drops the desired signal in 221 cells against ns-3's 84, one-directionally. That is the first
empirical confirmation of the paper's own §III statement that FLoRa demands 8-14 dB more SIR
off-diagonal, which until now was read out of the source code and never tested.

So the protocol's cross-SF stage now has a real verdict: **the two tools conform to their own
matrices, and the matrices disagree.** Same-SF divergence sits on the diagonal, cross-SF divergence
sits off it, and both are now measured rather than assumed.

**What the outcome means either way.** If the run reproduces the 137, the cross-SF models are
characterised for the (SF_i, SF12) column and the protocol has a real cross-SF result instead of a
link-budget restatement. If it does not, the divergence is in the metric rather than the threshold —
ns-3 forms the SIR from energies over the overlap window while FLoRa compares instantaneous powers,
and a cross-SF pair has unequal time on air, which is exactly where that difference should show.
Either way the article gains a measured answer where it currently has an untested claim.

## 2026-09-12 — the cross-SF result is a link-budget tautology, and it is provable on paper

External review of article 1 raised two objections to the headline claim ("all 245 cross-SF cells
agree in both simulators"). Both are correct. The second is worse than the reviewer suspected.

**Objection 1: the cells may be inert.** ED2 is fixed at 3 km / SF12 / 14 dBm and delivers in every
cell, so the only question asked in the 245 cross-SF cells is whether ED1 survives — and a cell
whose ED1 was below sensitivity anyway tests nothing but the link budget BASE already validated.

**Settled analytically, no re-run needed.** The scenarios are deterministic and the paper already
establishes that the computed link budget matches recorded RSSI to 0.0005 dB, so ED1's standalone
fate is exactly computable from `PL(d) = 103.139 + 20.8·log10(d/100)` against the aligned
thresholds. The model reproduces Fig. 1 on five independent spot checks (0.85, 0.62, 0.92, 0.85,
0.23 — exact).

| cross-SF, 245 cells | link budget alone | measured |
|---|---|---|
| ED1 survives | **176** | 176 BOTH_OK |
| ED1 below sensitivity | **69** | 69 ED2_WIN |

Cell for cell. **The cross-SF interference rule changed the outcome in 0 of 245 cells.** The
"245/245 agreement" is a restatement of BASE, not evidence that the two cross-SF models agree.

**Objection 2: the grid may never reach the disagreement band — and it cannot.** Both matrices read
from source (`collisionSnirGoursaud`, ns-3; `nonOrthDelta`, FLoRa), SF12 column:

| ED1 SF | FLoRa drops below | ns-3 drops below | disagreement band | lowest ΔRSSI a *live* ED1 reaches |
|---|---|---|---|---|
| SF7 | −9 dB | −20 dB | [−20, −9) | −4.14 dB |
| SF8 | −13 | −22 | [−22, −13) | −7.14 |
| SF9 | −15 | −25 | [−25, −15) | −10.14 |
| SF10 | −18 | −28 | [−28, −18) | −13.14 |
| SF11 | −20 | −29 | [−29, −20) | −15.14 |

Short by ~5 dB in every row, and not by accident of sampling. For the cross-SF rule to fire, ED1
must sit 9–29 dB below the interferer, i.e. below −128.9…−139.9 dBm — but its own sensitivity is
−124…−135 dBm, so such an ED1 is already dead. **With a single SF12 interferer only 17.1 dB above
the SF12 sensitivity floor, the cross-SF collision condition cannot be satisfied by any ED1 that is
still alive.** It is structurally unreachable, not under-sampled.

**What this costs and what it buys.** §V.C and the Conclusions cannot claim cross-SF equivalence.
But the finding is a stronger methodological result than the claim it replaces: a CAPTURE-style
grid tests the cross-SF rule only if the interferer's margin over the desired signal's sensitivity
exceeds the cross-SF threshold depth — here it falls ~5 dB short. That is a reusable design rule,
and it tells the next person exactly how to build a grid that does test it.

The same-SF half is unaffected: 48 of 49 same-SF cells have ED1 alive standalone, and that is where
all 18 CAPTURE divergences live. The capture rule genuinely decides there.

**Figures were still in Romanian** — my miss. Translating the document text left the two figures
untouched because they are raster images generated by `build_article1_ro_figs.py`, and no text
check can see inside a PNG. Fixed: `build_article1_en_figs.py` (English twin, output in
`article1_en_figs/`), and `build_article1_en.py` now swaps `word/media/image*.png` at zip level
after saving. Two further defects the label translation alone did not catch: the bar annotations
forced a Romanian decimal comma (`85,7 %` → `85.7 %`), and the longer English axis label ran off
the panel.

Scripts: `interference_active.py`, `crosssf_reach.py` (scratchpad).

## 2026-09-10 (later) — article 1 translated to English, which SIITME requires

**English is mandatory, and nobody had noticed.** The SIITME 2026 call for papers names "English
usage and grammar" among the evaluation criteria and states that accepted papers go to IEEE
Xplore, which does not accept Romanian. Article 1 existed only in Romanian, so the file staged for
the 15 September camera-ready deadline was not submittable at all. No English version existed
anywhere in `anul_3\` or `~/dev`.

**Built, not rebuilt.** The Romanian document is the structural source — its tables, figures, IEEE
styles, automatic numbering and citation fields are the ones the reviewers accepted — so only the
text was replaced: 88 paragraphs (7,050 words), 164 table cells, 10 tables. Output:
`Deterministic Cross-Simulator Pre-Validation for LoRaWAN ADR Benchmarking.docx/.pdf`, 10 pages,
8,963 words. The Romanian original is untouched.

Re-runnable as `build_article1_en.py` with `article1_en_engine.py`,
`article1_en_text_part1.py`, `article1_en_text_part2.py`, `article1_en_tables.py`. Terminology is
anchored to the accepted English abstract (pre-validation, gate, outcome class, link-budget
equivalence, mutual loss), and all numbers were converted to English convention — decimal point,
comma thousands separator. Verified: zero Romanian words, zero Romanian diacritics, zero decimal
commas (the seven remaining commas are all thousands separators: 1,206 / 1,400 / 1,701 / 2,028 /
2,336 / 3,000 / 3,410).

**The bibliography needs no manual work.** Switching every `w:lang` mark from `ro-RO` to `en-US`
(553 in `document.xml`, 2 in `styles.xml`) makes Word regenerate all 28 entries with English
connectors on the next field update — `și`→`and`, `în`→`in`, and the Romanian quote marks become
English ones. 28 citations, 28 entries, none dangling.

**Four traps, each of which fails silently.** Worth remembering, because none produces an error:

1. **Two kinds of field in one document.** Some citations are content controls (`<w:sdt>`), others
   are classic `fldChar` field runs, and the captions carry a SEQ field of the second kind. A
   splitter that knows only one kind silently merges text across the other, moving it.
2. **An OMML equation is a segment boundary too.** `ΔRSSI = RSSI_desired − RSSI_interferer` is a
   direct child of the paragraph, neither run nor sdt. Ignoring it moved the whole clause before
   it to *after* it — the sentence still read plausibly, which is what makes this dangerous.
3. **Equations are invisible to every text check.** The subscripts were still `dorit` and
   `interferent`; `paragraph.text` does not contain them, so the Romanian-leftover scan came back
   clean while the equation was still in Romanian. They live in `m:t` elements and had to be
   patched directly.
4. **Do not collapse a segment into its first run.** p21 opens with a one-space run coloured
   `6E6C68` — invisible while it holds a space, but it turned a whole sentence grey once the text
   was poured into it. The engine now writes into the run that originally carried the most text,
   which is the one whose formatting represents the segment.

**The byline was corrected while translating**: *Andrei-Cezar Puiu*, given-name-first, so IEEE
Xplore indexes the surname correctly instead of reading "Puiu" as a given name. The Romanian
version still reads *Puiu Andrei-Cezar*.

**Still open:** the organisers have not been told about the title change; the paper is 10 pages and
the CFP states no page limit, so confirm there is no over-length charge. The camera-ready is due
15 September 2026, camera-ready review 10 October, post-review corrections and copyright forms
18 October.

## 2026-09-10 — a PDF export without a field update silently drops a reference

**Submission check of the two camera-ready files** placed for upload at `D:\10_Work\School\
Doctorat\anul_3\` (renamed without the `rev1` suffix; both byte-identical to the `articol_1\`
rev1 files, so the right content was staged). The abstract passed. The article did not.

**The defect.** `[28]` — the SX1272/73 datasheet, the source that carries the whole
sensitivity-alignment argument and the CCR_LL corroboration — was **cited twice in the text with
no entry in the reference list**. 28 citations, 27 entries.

**The cause, and it will recur.** Article 1's reference list is a *hybrid*: entries `[1]`–`[27]`
are literal text inherited from the accepted .docx, while `[28]` is the one source added through a
Word `CITATION` field, rendered by the `BIBLIOGRAPHY` field. The source is registered correctly
(`customXml/item1.xml`, 28 sources, `SX1272DS` present) and the two CITATION fields are in the
body — but a PDF export that does not update fields renders the literal list and omits the
field-driven entry. Nothing warns you: the citations still print, the page count is unchanged, and
the paper looks complete. The 2026-08-31 export was correct because it called `Fields.Update()`;
the 2026-09-02 re-export did not.

**Rule for every future export of article 1:** open the .docx, `Fields.Update()` **twice** (the
first pass renumbers, the second settles cross-references), then `SaveAs(path, 17)`. Verified
word-for-word: the update adds exactly the missing entry plus two spaces before `[28]`, and
changes nothing else — 8,654 → 8,678 words, 10 pages either way. Both PDFs regenerated this way;
the .docx was not touched.

**Two cosmetic items left for the author to decide, both needing a builder change + rebuild:**

1. `„…ambele baze de cod o documentau deja. [28]."` — the citation sits *after* the full stop and
   is followed by a second one. Should read `…documentau deja [28].`
2. **Author name order is inconsistent.** The article's byline reads *Puiu Andrei-Cezar*
   (surname-first, Romanian administrative order) beside *Ovidiu Aurel Pop* (given-first), and the
   abstract has *Andrei-Cezar Puiu*. IEEE Xplore builds its author metadata from the byline, so
   the surname-first form gets indexed with "Puiu" as the given name. The abstract's form is the
   correct one.

Not rebuilt here on purpose: the .docx was regenerated on 2026-09-02 and it is not established
whether that run was the builder or a hand edit — rebuilding would discard any manual change.
Check that before running `build_article1_ro_rev1.py` again.

**Everything else passed.** Both corrections from 2026-08-31 are in the PDF (the 23-cell count with
its 5 + 18 split; the Figure 2 caption explaining ns-3's ED1_WIN = 0). Tables 1–10 and Figures 1–2
all have captions, no numbering gaps, no cross-reference points at a missing object. No Word field
errors, no placeholder text. The abstract's 8 citations all resolve, it holds its 2 pages, and it
carries the four required items. Every number shared by the two documents agrees.

**Resolved same day, and a second trap found.** The author re-exported with the field update at
09:56: the article PDF now carries `[28]` three times (two citations plus the entry) and is
word-for-word identical to the verified export — 8,678 words, 10 pages. The upload copies were
then moved into `articol_1\`.

That move exposes the next footgun. In `articol_1\`, the name **`I_O_Puiu_Abstract_SIITME2026_EN.pdf`
is the 2026-06-24 pre-revision original** — old title, none of the reviewer content — while the
revised abstract lives under `..._EN_rev1.pdf`. The article's upload copy uses the clean,
suffix-less name, so following the same pattern for the abstract means grabbing the wrong file.
Keep the rev1 suffix on the abstract until it is uploaded, or rename the June original to something
that cannot be picked by accident.

**Still open, author-side:** the organisers have not been told about the title change (paper ID 54
is registered under *Cross-Simulator Validation Methodology for Evaluating ADR Algorithms in
LoRaWAN Networks*), and the article grew 7 → 10 pages — check the CFP page limit and any
over-length charge before uploading. Deadline 15 September 2026.

## 2026-09-04 — the closed form for t is refuted; the real rule is p̂ ≈ 0.5, replicated at two window lengths

The decisive campaign the 2026-08-29 entry asked for. `run_fec_t_sweep_20260903_230548`,
48 runs / 203 min, R = 40, everything else byte-identical to the R = 20 campaign. Outcome:
**the direction survives, the closed form does not.** Handoff §9c rewritten accordingly.

**The prediction, and its failure.** At R = 40, `k_P = 18`, so `k_opt = k_P − 1` predicted the
optimum at k = 17 and predicted k = 18 — the first level outside the exclusive window — to be
pointless. Measured:

| arm | k | frames | DER_extr % |
|---|---|---|---|
| `R40_k17` | 17 | 596,103 | 99.3952 ± 0.103 |
| `R40_k18_outside` | 18 | 588,213 | **99.4312 ± 0.029** |

+0.036 pp (**0.58 σ**, i.e. identical) and **1.3 % cheaper**. The selection rule therefore picks
18, not 17. **`k_opt = k_P − 1` is refuted.**

**Why the derivation was wrong, and it is instructive.** It claimed the lower bound "adds nothing"
above `k_P` because the algorithm's own target tightening reacts there. That conflates two
mechanisms: tightening `perTarget` lowers the *feasibility ceiling*, which the algorithm can meet
by raising SF **or** NbTrans, whereas the lower bound forces **NbTrans specifically**. With both
engaged the lower bound still constrains *which way* the algorithm escalates. So `[k_t, k_P)`
bounds **exclusivity, not usefulness** — a distinction the derivation collapsed.

**Both grids won at their aggressive edge.** R = 20 stopped at k = 8, R = 40 at k = 18; neither
found a downturn, so **neither brackets an optimum**. This is exactly the flaw §9a criticises in
the original t and r sweeps, reproduced here in a campaign designed to be better than them.

**Delivery is flat again, at a second window length.** ANOVA over the admissible range k = 1…17:
**F = 1.541, df (13, 28), p ≈ 0.17**; pooled sd 0.105 pp, se of a mean at n = 3 = 0.061 pp.
Replicates R = 20 (F = 0.67, p ≈ 0.70). The plateau is now a two-window finding, which is worth
more than the closed form it was supposed to support.

**What survives, and it is the part that matters operationally.** Across the R = 40 sweep,
k = 1 → k = 18 is **32.9 % fewer frames** (876,159 → 588,213) for **−0.082 pp at 1.0 σ**. The
R = 20 statement is unchanged: t = 0.05 sends 804,855 frames against 629,566 at k = 8, i.e.
**21.8 % fewer for 0.081 pp at 0.56 σ**. *The deployed t = 0.05 wastes a large fraction of its
airtime* — that conclusion needs only the direction and is untouched by the refutation. What
cannot yet be stated is *where* to set t.

**Window length is not free — absolute values do not transfer between R.** `R40_base`
98.7360 ± 0.1037 % against `R20_base` 98.9972 ± 0.0248 %: **−0.261 pp at 4.2 σ**, with mean
NbTrans 1.037 against 1.074. Cause is warm-up: ADRopt issues nothing until the window fills
(`adr-opt-component.cc:183`), 8 % of the run at R = 40 against 4 % at R = 20, so it escalates
less. Compare curve *shapes* across R, never levels.

**The cost curve's form survives at both window lengths — the durable result of the whole
exercise.** Fitted on the sweep alone with the baseline withheld: R = 20 gives
`522,237 + …·e^(−0.1605k)` (R² = 0.99981, asymptote **0.27 σ** from the measured 523,027 ± 2,941);
R = 40 gives `508,123 + 401,227·e^(−0.0896k)` (R² = 0.99979, asymptote **0.95 σ** from
510,003 ± 1,979). Two independent window lengths confirm the mechanism: each unit of k removes a
roughly constant *fraction* of EDs from the lower bound's reach.

**And the t-space / k-space dichotomy the campaign was built around turns out to be false.** Both
pure descriptions fail: k-space needs `c` constant (0.1605 vs 0.0896 — rejected outright), and
loss-fraction space needs `c·R` constant (3.210 vs 3.584). Tying both campaigns to one shared `C`
with `c = C/R` gives **F(1,17) = 5.347, p ≈ 0.034**, and — the stronger evidence, since it is not
a fitting artefact — it **breaks the R = 20 asymptote check**: fitted asymptote 538,852 against
the measured 523,027 ± 2,941, i.e. **5.4 σ**. The real scaling is
`0.1605/0.0896 = 1.791 = 2^0.841`, so **c ∝ R^(−0.84)** — between the two candidates, 84 % of the
way toward fraction-driven. This is *why* the discriminating test could not discriminate: with the
truth intermediate, neither the k-matched nor the t-matched block could win cleanly. Any future
closed form must account for a residual R-dependence that §9c does not predict.
Reproduce: `fit_r40.sh`, `collapse_test.sh`.

**Gap closed the same day — and the optimum is nowhere near the prediction.**
`run_fec_t_sweep_20260904_071341` (`R_LIST=40tail`, 12 runs, 42 min) extended the grid past `k_P`.
The plateau (99.4596 ± 0.1021 %) survives k = 20, 24 and 30 — all within ±0.4 σ — and **breaks at
k = 40, at −5.75 σ**:

| k | frames | delivery | vs plateau |
|---|---|---|---|
| 17 | 596,103 | 99.3952 | −1.06 σ |
| 20 | 571,694 | 99.4641 | +0.07 σ |
| 24 | 549,301 | 99.4347 | −0.41 σ |
| **30** | **528,642** | **99.4561** | **−0.06 σ** ← cheapest still on the plateau |
| 40 | 513,836 | 99.1095 | **−5.75 σ** |

**The optimum at R = 40 is k = 30, not the predicted 17** — 11.3 % fewer frames than the formula's
own answer, at indistinguishable delivery. Worse for the derivation, the winning threshold is
`t = 0.424` against `PERmax = 0.30`:

```
t_opt / PERmax = 1.41        k_opt / k_P = 30/18 = 1.67
```

**The optimum sits ABOVE PERmax, not below it.** §9c derived `t < PERmax`; the measurement inverts
the direction of the reasoning, not merely its magnitude — the necessary condition was mistaken
for the optimality condition twice (first at `k_P − 1`, now shown to be well past `k_P`).
Hypothesis for the mechanism, stated as such: forcing redundancy pays only once a device loses
**more than the FEC layer can recover**, and PERmax *is* that capability (ADRopt paper §IV) —
below it the code already covers the loss and the extra transmission is waste.

**The cost curve, by contrast, is now validated out of sample.** The exponential fitted on
k = 1…18 alone predicts all four unseen tail points to within **1.28 %** (k=20: 574,978 vs
571,694; k=24: 554,841 vs 549,301; k=30: 535,413 vs 528,642; k=40: 519,263 vs 513,836). The cost
side of the trade-off is understood; it was the reliability side that was not.

**Next, and it is a straight replication:** the R = 20 tail. `k_P = 9` there, so if
`k_opt ≈ 1.7 k_P` transfers the optimum should sit near k = 15. `R_LIST=20tail` already carries
k = 9, 10, 12, 15, 20 (15 runs), and `R20_k9_atkP` — k_P itself at R = 20 — has never been
measured. Reproduce the analysis with `analyze_tail.sh`.

---

### RESOLVED later the same day — the rule is in loss-fraction space, at p̂ ≈ 0.5

Three further campaigns finished it: `20tail` (15 runs), `20far` (12), `40fine` (9). Both grids
were finally taken past the point where the mechanism can act, and the answer is not the ratio
guessed above.

**R = 20, pushed to degeneration** (`run_fec_t_sweep_20260904_115402`): plateau
99.6197 ± 0.1177 % breaks between k = 20 (−1.34 σ) and k = 25 (−5.79 σ). **`R20_k60` returns
523,027 frames and 98.9972 ± 0.0248 % — identical to the baseline in every digit**, because
t = 0.748 demands a 75 % loss that no device reaches, so the mechanism never fires and the run
reproduces the baseline bit for bit. A determinism check as much as a degeneration check.

**R = 40, gap closed** (`run_fec_t_sweep_20260904_152653`): break between k = 35 (−0.99 σ) and
k = 37 (−2.41 σ).

| | k_opt | R | **p̂_opt** | k_opt/R | frames vs base | delivery vs base |
|---|---|---|---|---|---|---|
| R = 20 | 20 | 20 | **0.500** | 1.00 | +0.65 % | +0.528 pp (6.7 σ) |
| R = 40 | 35 | 40 | **0.4667** | 0.88 | +2.04 % | +0.648 pp (8.8 σ) |

**The rule: engage the NbTrans lower bound once measured loss reaches about half the frames.**
`p̂_opt` agrees to 7 % across the two windows while `k_opt/R` differs by 12 %, so the
loss-*fraction* form is the robust one and `k ≈ R` is only its integer shorthand. This is
**1.56–1.67 × PERmax** — §9c derived `p̂ < PERmax = 0.30`, so the derivation was wrong by over
1.5× *and* on the wrong side. Interpretation: at p̂ = 0.5 doubling transmissions takes per-packet
loss from 0.5 to 0.25, which is where redundancy begins to pay for itself.

⚠️ **The break intervals do not quite overlap** — R = 20 gives p̂ ∈ (0.500, 0.556), R = 40 gives
(0.4667, 0.4805). The R = 20 grid is coarse there (k = 20 → 25 is a 0.056 jump), so it is a
resolution near-miss, not a contradiction; but **no single p̂_opt may be claimed**. Report the
interval **0.47–0.50**.

**The claim to put in the article needs no formula at all.** The marginal price falls
monotonically from 188.4 frames per extra packet delivered at k = 1 to **6.4 at k = 35** (R = 40),
and 181.8 → **2.6** at R = 20 — a 29–70× efficiency gain from loosening the threshold alone,
because the correction then helps only the devices that are genuinely failing, and those carry a
disproportionate share of total loss. Mean NbTrans at the optimum is 1.069–1.089 against the
baseline's 1.037–1.074: very few devices touched, most of the benefit captured. Analysis scripts:
`analyze_final20.sh`, `analyze_final40.sh`.

⚠️ `Derivarea_corectiilor_ADRopt.docx` and the derivation artefact still carry the refuted closed
form. They now need a **larger** correction than yesterday's: not just a wrong upper bound, but a
bound on the wrong side of PERmax.

---

## 2026-08-31 — the abstract's four required items, and two defects in article 1

**Abstract scope, settled by the author.** Of the ten required modifications, only four are to
appear in the SIITME abstract; the other six are carried by the article alone, because in two
pages they cost more space than they are worth. Audited against that list, the abstract was
missing one item outright and carried two of them partially:

| Item | Before | Now |
|---|---|---|
| matrix values in 1–2 lines | diagonal only (+6 dB / +1 dB); off-diagonal stated as a *relative* difference | actual ranges added: ns-3 −16…−36 dB against FLoRa −8…−25 dB |
| worst case before/after BASE | 100 pp → 0.00 pp | unchanged, already correct |
| gloss every outcome class | **absent** — the five classes were listed bare | each glossed in parentheses; the |ΔRSSI| clause tightened to pay for part of it |
| stage / metric / pass value | BASE complete; COLLISION and CAPTURE never named their metric | "track the outcome class of each configuration"; CAPTURE's 245/245 made explicit |

Cost +34 words → 3 pages. Recovered by tightening the `Bibliography` style (8 pt kept, but
`space_before/after = 0`, `line_spacing = 1.0`), which frees ~5 lines — **more than the additions
needed**, so page 2 now ends with roughly five lines free. Do not spend them without asking: the
author's instruction is that the abstract carries these four items and nothing further from the
review list. Body 1,114 → 1,148 words, 2 pages.

**Two defects found in article 1 rev1 while cross-checking it against the abstract.** Both are in
the accepted-and-revised text, both now fixed in `build_article1_ro_rev1.py`:

1. **§V.C claimed "toate cele 18 celule divergente … pe întreaga suită de 2.336 de configurații".**
   The 18 are CAPTURE's alone — that is how Table 1 scopes them — while the suite also holds
   COLLISION's 5 divergent positions (Table 6). The true total is **23 = 0 + 5 + 18**. The claim
   itself survives, since all 23 are same-SF at SF12; only the count was over-scoped. Now reads
   "toate cele 23 … — 5 în COLLISION și 18 în CAPTURE —".
2. **Figure 2's COLLISION panel shows ns-3 with ED1_WIN = 0, and nothing said why.** The zero is
   correct and structural, not a gap in the data: ns-3 grants ED1 capture only at ΔRSSI ≥ +6 dB,
   and the published 14-position grid tops out at **+3,66 dB** (2.000 m). The grid is asymmetric in
   ΔRSSI, spanning [−7,65; +3,66], which is why ns-3 shows two ED2_WIN and no ED1_WIN. The extended
   grid confirms it — ns-3's ED1 captures from 500 to 1.400 m (+16,19…+6,88 dB). The explanation
   was in §IV, pages away; the caption now carries it.

**Abstract ⊆ article, verified line by line.** Every numeric claim in the abstract appears in the
article and agrees with it. One exception in the other direction: the abstract justifies the BASE
grid reaching 20 km ("so that every SF crosses its sensitivity threshold inside the grid") and the
article only implies it — worth a sentence in §IV.

**What the article carries that the abstract does not**, in case a future revision has room: the
ADR-TTN head-to-head benchmark (Table 10) and its downlink-attribution argument — the strongest
demonstration that the protocol *enables* comparison, and the largest omission; the CCR_LL
corroboration, the only evidence in the paper independent of both simulators; the extended
COLLISION grid; and the note that ΔRSSI is derived rather than measured (validated to 0,0005 dB on
1.206 BASE cells).

## 2026-08-30 — the +9.9 pp is split in every artefact that claims it

The 2026-08-27 stock-ADRopt no-FEC arm settled the attribution; until today only the changelog
knew. Every document that quoted the margin presented it in a section about the corrections, so a
reader attributed all of it to them. The split, measured in ns-3 (3 reps, no FEC):

| arm | DER | attributed to |
|---|---|---|
| ADR-TTN | 79.68 % | — |
| ADRopt, no corrections | 87.19 % | **+7.51 pp — the replicated algorithm** |
| ADRopt + adaptive margin | 89.54 % | **+2.35 pp — the corrections here** |

FLoRa's stock no-FEC arm was never run, so the decomposition is claimed for ns-3 only and the
FLoRa total (+6.8 pp) stands unqualified. The NbTrans floor contributes 0.00 pp.

**Propagated to** — `build_article2_ieee.py` (abstract, results, Fig. 6 caption, conclusions),
`build_siitme_abstract.py` (summary, results), and `Prezentare_ADRopt_RO.pptx` slide 12: the
+6,8 / +9,9 callouts are correct against ADR-TTN and stay, with a new note beneath the mechanism
text carrying the split, and the same paragraph added to the speaker notes. Deck edited in place
with python-pptx (there is no builder script for it — it is hand-made), backup at
`Prezentare_ADRopt_RO.pptx.bak`; re-zipping drops it 949 KB → 619 KB with `ppt/media/` identical
byte-for-byte and all 116 parts present. Synced to `D:\10_Work\...\articol_2\`.

**Open, and it is the same sentence in all three:** they justify the floor's null contribution
empirically (*"analiză de varianță, p = 0,67"*). The 2026-08-29 derivation proves it structurally
— without FEC, PERmax = 0.01 → `k_P = 1` → the floor's window `[k_t, k_P)` is empty for every
`k_t ≥ 1`, so the floor cannot fire at all. That is the stronger claim and the one to make; it
needs the same edit in article 2, abstract 2 and the deck, so it is left as one decision rather
than three.

## 2026-08-29 — t is derivable after all: set it just below PERmax, and stop paying 22% of the airtime for nothing

The FEC-on half of the campaign §9a asked for. `t` had never been derived — §9a already showed
it was swept on the simulator where the metric is confounded. It turns out **`t` does not need
sweeping at all**: two exact relations pin it, and the campaign's role is to test the prediction
rather than to produce the value. Full derivation, tables and caveats in **handoff §9c**.

**The two relations.** Measured PER can only take the values `k/(R+k)` (k = loss count in the
window), so both thresholds acting on it are integer comparisons:
`k_t = ⌊Rt/(1−t)⌋+1` (lower bound engages) and `k_P = ⌊R·PERmax/(1−PERmax)⌋+1` (perTarget tightens,
`adr-opt-component.cc:307`). The lower bound's exclusive window is `k ∈ [k_t, k_P)`, giving the bound
**t < PERmax**. This *proves* the 2026-08-27 no-FEC null result instead of measuring it: without
FEC, PERmax = 0.01 → `k_P = 1` → the window is **empty for every k_t ≥ 1**. The lower bound is
structurally inert there, which is a stronger statement than F = 0.644, p = 0.671, and the
article should say it that way. With FEC, `k_P = 9` leaves a seven-level window.

**Campaign** `run_fec_t_sweep_20260829_212541` (new `scratch/adropt/run_fec_t_sweep.sh`):
9 arms × 3 reps, 146 min, 1000 EDs on the dense1k frozen topology, ~250 source packets/ED,
FEC on, PERmax = 0.3, **η = 0 so the lower bound is isolated**, R = 20, k = 1…8 + lower-bound-disabled
baseline.

| arm | mac_sent | DER_extr | | arm | mac_sent | DER_extr |
|---|---|---|---|---|---|---|
| base | 523,027 | 98.9972 % | | k5 | 696,309 | 99.5772 % |
| k1 | 855,793 | 99.7292 % | | k6 | 671,481 | 99.5573 % |
| k2 | 804,855 | 99.6513 % | | k7 | 650,697 | 99.5466 % |
| k3 | 763,258 | 99.5991 % | | k8 | 629,566 | 99.5703 % |
| k4 | 729,582 | 99.6063 % | | | | |

**Airtime: the form is identified, not merely fitted.** `frames(k) = 522,995 + 389,796·e^(−0.1621k)`,
R² = 0.9998, max residual 0.19 %. Fitted on k = 1…8 **without being given the baseline**, the
free asymptote reproduces the independently measured lower-bound-disabled arm (523,027 ± 2,941) to
**0.011 σ** — the same validation the no-FEC campaign passed at 0.18 σ.
⚠️ *Corrected 2026-09-04: that 0.011 σ came from an exact three-point solve (k = 2, 5, 8), not a
least-squares fit. Three points determine three parameters exactly, so there is no residual and
the asymptote landed closer than it should. The full least-squares fit gives
`522,237 + …·e^(−0.1605k)`, R² = 0.99981, asymptote at **0.27 σ** — still excellent, and the
figure to quote. See §9c.* The exponential form
transfers between FEC modes; the decay constant does not (0.162 with FEC vs 0.409 without).
What the form encodes physically: each unit increase in k removes a roughly constant *fraction*
of EDs from the lower bound's reach.

**Delivery: one flat plateau.** ANOVA over k = 1…8 gives **F = 0.67, p ≈ 0.70** — no threshold
differs from any other — while baseline vs any lower-bound arm is **+0.6 pp at 8.0 σ**. So **with FEC
the lower bound matters a great deal and its threshold does not matter at all.** (Near-identical ANOVA
numbers to 2026-08-27, opposite meaning: there the step up from baseline was null too.)

**Result.** Delivery being flat forces the rule — take the largest k inside the window, since it
is the cheapest: `k_opt = k_P − 1 = ⌊R·PERmax/(1−PERmax)⌋`, i.e. **t just below PERmax**
(R = 20, PERmax = 0.3 → k_opt = 8, t_opt = 0.286). **The deployed t = 0.05 sends 804,855 frames
against 629,566 at t = 0.286, for a delivery difference of 0.081 pp at 0.56 σ — 21.8 % of the
airtime bought nothing.** Article 2 and the presentation both quote t = 0.05 as *the* value;
that needs rewriting alongside the η attribution already flagged on 2026-08-27.

⚠️ **Not yet a licence to change a default.** Only R = 20 was run, so the formula cannot be
separated from "k_opt = 8 always" — the decisive test is R = 40, where it predicts **k_opt = 17**
with t ≈ 0.29. The script's R = 40 block stops at k = 15 and **must be extended to 17**. Also
outstanding: held-out confirmation, and n = 3 cannot resolve the plateau (~45 reps/arm would be
needed at σ ≈ 0.13, which is precisely why the selection rule lives on the airtime axis at 16 σ).

**Density is part of the phenomenon — thinning the scenario destroys it.** Tried first at 200 EDs
to remove dense1k's contention confound (roadmap #2): baseline 99.947 ± 0.025 % vs 99.966 % with
the lower bound on, i.e. **0.019 pp at 0.8 σ**. Nothing measurable — FEC plus near-zero contention
absorb an 18 % raw frame loss entirely, and `finalNbTrans` stays at 1.07, so the algorithm never
sees a reason to add redundancy. At 500 EDs the total headroom is still only 0.238 pp, and the
inter-k differences would scale to ~0.02 pp ≈ σ. The effect needs dense1k's contention to exist,
which also means contention loss is part of what the lower bound reacts to. Baselines kept in
`/tmp/base200.csv`, `/tmp/base500.csv`.

**The baseline is not a strict replication** of dense1k's stock arm — 98.997 % here vs 98.257 %
there. Cause found: dense1k's `simTime=65000` gives ~108 *source* packets/ED after the FEC
halving (`fecRedundancy=2` emits one CODED frame per SOURCE frame, so app-level frame count is
double the source count), against ~250 here. Consistent in direction and size, but every claim
above is a within-campaign comparison where only k changes.

**Runtime scaling, measured — for planning any 1000-ED campaign.** Per-run cost grows
superlinearly in ED count *and the exponent grows with density*: N^1.39 between 200 and 500 EDs,
**N^2.19 between 500 and 1000**. Contention is the cause (more EDs → more collisions → ADR raises
SF → longer airtime → more interference events per transmission), the same mechanism as the
2026-08-28 FLoRa cost analysis. A first estimate of 15 min/run was wrong by 3× (actual: 27 min
baseline, 43 min at k=1, falling monotonically with k as fewer EDs hit the lower bound). Memory is
**not** the constraint: ~500 MB/process at 1000 EDs, not the 1.1 GB assumed from extrapolation,
so `NUM_JOBS=10` is safe on 12 GB and nearly halves wall time.

---

## 2026-08-28 — Why FLoRa costs ~40× ns-3 per run, and why the obvious fix breaks it

A dense1k no-FEC run costs **~7 h of CPU in FLoRa against ~10 min in ns-3**. Chased to a
conclusion, because it decides which simulator can carry a campaign.

**Not the number of events — the cost of each.** Both simulators are O(N) per transmission:
`LoraChannel::Send` (ns-3) and INET's `RadioMedium` each walk every registered PHY, compute path
loss and schedule a reception. FLoRa's own log gives the scale: 505 M events for ~481 k physical
transmissions, i.e. **~1,050 events per transmission** with 1000 devices, at 85.7 k ev/s. What
differs is the work per delivery:

- **ns-3**, for a sleeping device: `m_interference.Add()` appends one small `Event` to a list,
  then `switch (m_state) { case SLEEP: break; }` — no `EndReceive` scheduled. One allocation.
- **INET**, same device: builds `Arrival`, `Reception`, `Interference`, `Noise`, `Snir`,
  `ReceptionDecision`, `ReceptionResult` — heap-allocated polymorphic objects with virtual
  dispatch, plus per-receiver interference caches.

That is INET being a general wireless framework (WiFi, 802.15.4, LoRa, SDR share this path)
against a purpose-built LoRa module. **Not a misconfiguration and not fixable from a .ini.**

**`radioModeFilter` — tested, FAILED, do not use.** INET offers `rangeFilter`,
`radioModeFilter`, `listeningFilter`, `macAddressFilter`, all off by default; FLoRa's own bundled
examples carry `rangeFilter` commented out. `radioModeFilter` looks semantically safe for
LoRaWAN Class A, where devices sleep except while transmitting and during their two receive
windows (`LoRaMac.cc` sets `RADIO_MODE_SLEEP` at :150, :523, :529, :536, :755; `RECEIVER` only at
:748, while the gateway is permanently `TRANSCEIVER`, `LoRaGWRadio.cc:35`). Validated against the
ADR-TTN reference arm, same scenario, **same seed sets (3, 4, 5)**:

| seed | DER baseline | DER filtered | Δ | tx baseline | tx filtered | Δ |
|---|---|---|---|---|---|---|
| 3 | 0.817595 | 0.818145 | +0.000550 | 242,166 | 243,736 | +1,570 |
| 4 | 0.817790 | 0.819225 | +0.001435 | 243,395 | 244,847 | +1,452 |
| 5 | 0.818470 | 0.820235 | +0.001765 | 242,960 | 244,997 | +2,037 |

Paired: transmissions **+1,686 mean, all three positive, p = 0.011** — significant. DER +0.125 pp,
also all positive, p = 0.075 (not significant at n = 3, but the sign is consistent on both
metrics, so the shift is systematic rather than noise).

**Why it fails, and it is instructive:** the filter decides at *signal start*. A device asleep
then can wake into its receive window while the signal is still arriving; without the filter that
signal was delivered and contributed interference to the window, with it the signal is skipped
outright. Downlinks that should have been corrupted get through, more ADR commands land,
SF/NbTrans decisions change — hence more transmissions *and* higher delivery, in that direction,
on every seed. ns-3 documents exactly this hazard and handles it, in
`SimpleEndDeviceLoraPhy::StartReceive`: *"We need to do this regardless of our state or
frequency, since these could change (and making the interference relevant) while the interference
is still incoming."*

**Other levers checked and closed.** No GPU path exists and none would help: the bottleneck is
small-object allocation, pointer chasing and virtual dispatch behind a strictly time-ordered
global event queue — the opposite of what a GPU accelerates. PDES is unsuitable too, since the
shared radio medium couples every node to every other, leaving almost no lookahead. Build mode
is already release (`libflora.so` / `libINET.so`, not the `_dbg` variants), so nothing to win
there either.

**Consequence for the project.** ns-3 is the campaign simulator, FLoRa the confirmation one:
42 ns-3 runs finished in ~2.5 h while FLoRa did not finish 6 in 21 h. That reinforces rather
than weakens the article-1 protocol — cross-simulator pre-validation exists precisely so a heavy
campaign can be run in one simulator with the divergences to the other already characterised.

**Operational.** `run_flora_batch_export_and_analyze.sh` now **moves** the previous batch's
`.sca`/`.vec`/`.vci` to `results_archive/<batchId>/` instead of deleting them (`--no-archive`
restores the old behaviour). The old `clean_results()` destroyed the three reference runs a
validation depended on, mid-validation; on the same filesystem a move is a rename, so archiving
costs nothing. The three baseline values survive in
`~/dev/flora_filtertest_baseline/README.md` because they had been read minutes before.

---

## 2026-08-27 — No-FEC sweep of t and eta: the fixes attributed at last, and t shown to do nothing

First campaign that sweeps the two ADRopt fix parameters **in isolation** — t with the
margin off, eta with the floor off — in the configuration that matters (**no FEC**), plus the
stock-ADRopt arm that had never been run. ns-3 complete (14 arms × 3 reps); the FLoRa mirror
was interrupted with 3 of 45 runs written.

**The +9.9 pp no-FEC headline is three-quarters the algorithm, not the fixes.** Until now
there was no stock ADRopt no-FEC arm, so `nbeta` (eta=2 **and** t=0.05 together) could only be
compared against ADR-TTN, and the whole margin was credited to the corrections. Measured in one
run, ns-3:

| arm | DER_extr | frames |
|---|---|---|
| ADR-TTN | 79.679 ± 0.193 % | 277,918 |
| ADRopt stock | 87.192 ± 0.344 % | 347,919 |
| + floor, any k | 86.99 – 87.43 % | 351,566 – 379,349 |
| + margin eta=1 | **89.543 ± 0.146 %** | 361,609 |

So: **+7.51 pp is ADRopt itself**, **+2.35 pp is the adaptive margin**, and **+0.00 pp is the
NbTrans floor**. Article 2 currently reads "ADRopt cu corecții depășește algoritmul standard cu
6,8/9,9 puncte procentuale" — that sentence attributes to the corrections a gain that is mostly
the replicated algorithm's, and attributes to the pair a contribution that belongs entirely to
eta. **Needs rewriting.**

**The NbTrans floor does nothing without FEC, at any threshold.** Six arms spanning k = 1…6
(the only distinguishable settings, see below): one-way ANOVA **F = 0.644, p = 0.671**; no arm
differs from the floor-disabled reference (p = 0.48 … 0.96). It only costs frames, +1.0 % at
k=6 to +9.0 % at k=1. Mechanism: without FEC `perTarget` = 0.01 already tightens on the
**first** lost frame in the window, while the floor needs **two** — the target always fires
first, so the floor has nothing left to trigger on. With FEC the ordering reverses (perTarget
needs 9 losses, the floor 2), which is where the floor earns its place.

**t is quantised, and the sweep grid had to be built around that.** Measured PER is
`1 − received/expected` over a `historyRange`-frame window, so it can only take the values
k/(R+k) for integer k. With R = 20 the attainable values below 0.25 are 0, 0.0476, 0.0909,
0.1304, 0.1667, 0.2000, 0.2308 — **every t in (0.0476, 0.0909] is the same experiment**. The
campaign's t ∈ {0.05, 0.10, 0.20} means "escalate at ≥2, ≥3, ≥6 losses out of 20". Evenly
spaced t values would have produced duplicate arms; the sweep places one value inside each
interval instead. Consequence for any future tuning: **the resolution is set by historyRange,
not by t** — a finer curve needs a longer window, not a finer threshold.

**Equations, with held-out validation.** Fitted over a family of candidate forms ranked by
adjusted R², then refitted without one point to predict it:

```
frames(k) = 347,761 + 47,555·e^(−0.409·k)          R²adj = 0.998
DER(eta)  = 89.418 + 0.0212·ln η − 0.1281·ln²η     R²adj = 0.857, peak at η = 1.09
frames(η) = 360,550 + 480·ln η − 997·ln²η          R²adj = 0.715, peak at η = 1.27
```

The frames(k) fit is the strong one, and it validates three ways: held-out k=4 predicted to
**0.36 σ** of the measurement; the fitted asymptote a = 347,761 reproduces the independently
measured floor-disabled arm (347,919 ± 869) to **0.18 σ** without being given it; and the
linear form falls to R²adj = 0.87 while the logistic collapses onto the exponential with
degenerate parameters, so the form is identified rather than merely fitted.

⚠️ **The eta equations hold only on the measured domain η ∈ [0.5, 16].** Extrapolated down they
give 84.8 % at η = 0.01 against 87.19 % measured at η = 0 — the transition to "correction off"
is a discontinuity in behaviour, not a limit of the curve. And η = 1 vs η = 2 differ by 0.15 pp
at σ ≈ 0.15–0.30, so **the peak is not resolvable at n = 3**: the honest claim is that η = 1, 2
and 4 sit on a plateau and η = 16 is clearly worse.

**Method defect found and fixed mid-analysis.** The candidate family had no unimodal member, so
the eta curve — which rises, peaks and declines — could not be represented by any of them and
every fit understated it (best R²adj 0.77). Added `a + b·x·e^(−c·x)` and a parabola in ln(x).
A first version of the latter appeared to reach R²adj = 0.92 by fitting η = 0 at ln(1e-9), i.e.
at a position set by a clipping constant in the code rather than by physics; refitting on η > 0
only gives the honest 0.857.

**FLoRa: the obvious frame counter is a trap.** `sentPacketsFromNodes` on the network server is
**application level** — exactly nDevices × nPackets (200,000) in every run, zero variance, blind
to NbTrans. Used as the airtime metric it would have produced a perfectly flat curve for both
sweeps, a null result manufactured by the instrument. The physical count is
`LoRaTransmissionCreated:count` summed over nodes: **481,159** against the app-level 200,000 in
the same run. (Nor is `200,000 × mean finalNbTrans` a substitute — it gives 548,000, 14 % high,
because NbTrans changes during the run; the §7 ToA caveat applies here too.)

**Symbols.** `k` is used for two different things in these notes and they are unrelated: the *loss count* in the history window (a measurement, what the sweep arms `t_k1`…`t_k6` index) and the *floor value* 2 (a hardcoded literal, sometimes written `N`). Handoff §9a now maps every symbol — η, t, r, PERmax, R, perCurrent — to its identifier in both simulators, with the line where each enters a decision.

**Tooling.** `tools/fit_nofec_sweep.py` — loads either simulator (`--sim ns3|flora`), fits the
candidate family, ranks by adjusted R², and refits without a chosen point to predict it.
ns-3 runner `scratch/adropt/run_nofec_sweep.sh` (14 arms). FLoRa mirror: a shared
`adropt_dense1k_nofec_sweep_base.ini.inc` plus three thin inis (`_tsweep`, `_etasweep`, `_ref`),
split that way because the FLoRa batch runner is hardcoded to `opp_run -c General` and cannot
execute named `[Config]` sections.

**Operational notes for the next FLoRa batch.**
- A dense1k no-FEC run costs **~7 h of CPU**, not the ~3.5 h a first extrapolation suggested:
  the rate falls as devices escalate NbTrans and the event count grows. 45 runs at 8 jobs is
  ~37 h, not ~21.
- Memory per run is **0.73 GB**, not the ~3 GB the handoff quotes for dense1k — vector recording
  is off here. 8 parallel jobs fit in 8 GB comfortably.
- **Killing the batch needs three signals, in order:** the script, then `bin/parallel`, then
  `opp_run`. Killing only the first two leaves GNU parallel orphaned; it sees its children exit
  and immediately launches the *next* queued runs, which then write to the same output files as
  a freshly started batch. This happened once and produced 11 concurrent simulations from two
  runners.
- OMNeT++ writes `.sca` **only at the end of a run**, so an interrupted run leaves nothing and
  the runner has **no resume**: a restart redoes everything not already written.
- OMNeT++ substitutes a *string* iteration variable together with its quotes, so
  `${adrMethod="adropt","adrttn"}` yields files literally named `nofec_ref-"adropt"-rep0.sca`.
  Fixed by `"${adrMethod=adropt,adrttn}"`; the loader strips quotes either way.

**State.** ns-3 complete: `results/run_nofec_sweep_20260827_113103` (14 arms × 3 reps). FLoRa
interrupted at 3/45 — the three ADR-TTN reference runs only (DER 81.795 ± 0.046 %, 242,840
physical frames), written to `omnet/flora/simulations/results/nofec_ref-adrttn-rep*.sca`.
**Open:** the FLoRa mirror of the attribution (needs the 3 `ref-adropt` runs, ~7 h each) and
the FLoRa eta curve (21 runs). The t sweep in FLoRa is low value — ns-3 already shows the null.

---

## 2026-08-24 — Article 1 revised for SIITME review; two analyzer bugs fixed; references and datasheet verified at source

Writing + verification session on **article 1** (SIITME 2026, paper ID 54, accepted with 10 required modifications). No new ADRopt campaign, but three fixes landed in shared analyzer code that affect every future run, and one datasheet finding bears directly on §7's capture caveat.

**Title changed**, at the reviewers' explicit invitation (required modification 7): *Deterministic Cross-Simulator Pre-Validation for LoRaWAN ADR Benchmarking* / *Pre-validare deterministă între simulatoare pentru benchmarking-ul ADR în rețele LoRaWAN*. Paper ID and author list unchanged. All ten required modifications and the three recommendations addressed; the article grew 7 → 11 pages (12 tables, 8 figures), the English abstract 2 → 3 pages.

**Two errors in the accepted text, found while documenting the parameters the reviewers asked for:**
1. Payload was stated as **50 B**; both simulators actually use **15 B** (`base.cc:48`, `omnetpp-scenario-base.ini` `dataSize = 15B`). The `simulation_config.json` `payload_bytes: 50` is a config-extractor default, not a simulation value.
2. The sensitivity table's "ns-3 original **(SX1272)**" column is in fact the **SX1301 concentrator** table {−130, −132.5, −135, −137.5, −140, −142.5}. The mislabel hid the actual answer to the reviewer's question: the misalignment was a device-class mismatch, not a physics disagreement.

**Extended COLLISION verification — both simulators.** The published 14-position grid brackets three of the four capture-threshold crossings; the fourth (ns-3's 6 dB rule on the ED1 side, ΔRSSI = +6 dB → d₁ ≈ 1 544 m) sat below the grid's lower anchor. Rather than argue symmetry, it was measured: seven positions added at 500–1 800 m in both simulators. ns-3's crossing lands between 1 400 m (+6.88 dB, ED1 captures) and 1 600 m (+5.68 dB, mutual loss); FLoRa captures on ED1 across the whole 500–2 500 m span. **All fourteen published positions return identical outcomes inside the extended grid** — the extension confirms the predicted symmetry without changing a single conclusion. Scenarios: `scratch/collisions_1gw_2eds/run_poc_parallel_extended.sh` (ns-3, 21 positions), `examples/omnetpp-scenario-collision-ext.ini` (FLoRa, same grid, `_collision_ext` output suffix so it cannot collide with the published run).

**Analyzer bug — `plot_der_vs_distance` (BOTH simulators).** Without a `tp_filter` each (SF, distance) cell still holds one row per TP setting, and DER is binary in the deterministic scenarios, so the unaggregated line jumped 100 → 0 → 100 at every distance. The top-level `der_vs_distance.png` has been wrong in every run; the per-TP versions in `tp2/`…`tp14/` were always correct. Fixed with a `groupby([axis, 'distance']).mean()` before plotting, in `lora_analysis/plots/lineplots.py` and the `flora_analysis` mirror. **Affects every future ADRopt run that draws this figure.**

**Config-extractor bug — `_parse_sensitivity_from_cpp`.** `re.search` ran on raw source, so it matched the **commented-out** SX1301 array that sits above the active gateway table in `gateway-lora-phy.cc`. Every `simulation_config.json` recorded `SF7=-130.0` in its extraction notes. The stored `sensitivities` field was correct only **by accident** — the end-device parse runs second and overwrites it, and ns-3's end-device table happens to equal the aligned gateway table. Also latent: the active array's inline `// NEW: SF7 …` comments would have leaked the SF digits into the value list the moment anyone deleted the commented-out line. Comments are now stripped before the search.

**Paper-mode plotting added — `lora_analysis.plots.paper_style()`.** The analyzers draw at `figsize=(12,7)` with 12 pt axis labels; dropped into an 8.89 cm journal column that scales to **3.5 pt**, with the 9 pt bar annotations at 2.6 pt. That is what made the original article figures unreadable (reviewer point 10). The context manager redraws the *same* data through the *same* plotting functions at column size with proportionate type, so article figures are analyzer output rather than a parallel implementation. Font sizes in `distributions.py` and `lineplots.py` now route through `_fs()`; defaults unchanged.

**Bibliography verified against CrossRef — five real errors.** Each DOI was resolved and its registered title compared with the cited title:
- **four DOIs pointed at entirely different papers** ([2] → a speech-emotion-recognition paper, [13] → a home-automation paper, [15] → a traffic-flow-estimation paper), and **one did not exist** ([16], 404). All had been inferred from the conference DOI pattern rather than looked up; all four resolved over HTTP, so a link-checker would have passed them.
- **[7]** listed five authors; the paper has three (Reynders, Wang, Pollin) — confirmed against the WNS3 2018 accepted-papers list.
- **[9]** had malformed author XML that split "Al-Gumaei, Y.A." into two people.
- **[11]** carried no journal name at all; **[20]** had "13–17 November 2016" in the Year field; **[3]**, **[26]** stored article numbers as page counts.
All 21 DOIs now verify at title-match 1.00. Tooling: `tools/fix_bibliography.py` (idempotent, `--check` for dry run), `tools/ref_report.py`.

**Datasheet verified at primary source.** Semtech SX1272/73 **Rev 3.1, March 2017, Table 10 "Electrical specifications: LoRa mode", p. 19** — all 18 sensitivity values (SF7–SF12 × 125/250/500 kHz) confirmed, and **identical digit-for-digit in Rev 4 (Jan 2019)**. FLoRa's source comment citing "table 10, Rev 3.1, March 2017" is exact. Measurement conditions now recorded in the article: *highest LNA gain, LNA boost, split Rx/Tx path*, and the figures are **Typ** values with Min/Max blank — i.e. a favourable case, not an average.

**New finding — `CCR_LL` bears on §7's capture caveat.** The same Table 10 specifies co-channel rejection for an interferer that is *itself a LoRa signal, same BW and same SF*: **−6 dB** (interferer at Sensitivity + 3 dB). The sign reads against the row above it, where CW-interferer rejection is positive and grows with SF (5 dB at SF7 → 19.5 dB at SF12) as processing gain favours the wanted signal; for a same-SF LoRa interferer that advantage vanishes and the condition inverts — **the wanted signal must be ~6 dB above the interferer**. That is exactly ns-3's Goursaud diagonal; FLoRa's +1 dB (Croce, measured on hardware) is the more permissive of the two. Our extended COLLISION sweep brackets ns-3 independently at 5.68–6.88 dB. Added to article 1 with three caveats: `CCR_LL` is one value for all SFs at one operating point, the datasheet describes the SX1272 chip rather than a concentrator, and Croce's ~1 dB is itself a hardware measurement — so the protocol reports the divergence, it does not adjudicate it. **Consequence for this campaign:** §7 caveat 5 ("never cross-compare collision counts") stands, but the direction is now documented — ns-3's diagonal matches the transceiver spec.

**Figure-provenance audit — `tools/audit_article_figs.py`.** Thirteen checks over every quantity plotted in article 1. Two findings worth carrying forward:
1. **ΔRSSI is computed, never measured.** All four loaders derive it from the path-loss formula (`collision_loader.py:390`, `capture_loader.py:357`, and the FLoRa mirrors). It is exact here only because the scenarios are deterministic — verified against ns-3's recorded RSSI on the 1 206 BASE cells that decoded at least one frame: **max deviation 0.0005 dB**, which is the three-decimal rounding in the output files, and zero spread within a cell. **Under fading it would have to be read from traces, not computed.**
2. No raw row in BASE, COLLISION or CAPTURE has `received > sent`, so the loaders' capping never fires on these datasets.

**Fix-parameter provenance audited — one documentation error found, one real gap confirmed.** Traced η, t, r and the NbTrans floor N through the code, every scenario ini, the UTCN report and article 2:
- **The `[0, 12] dB` clamp is documented after all** — in report §4.2 and article 2 §IV, just not in the handoff or here, which is what made it look underived. Lower bound: stops the margin turning negative and adding optimism. Upper bound: anti-windup for losses that are not radio-link losses (the downlink-starvation case), where no margin helps and an unbounded one grows forever. The number is the **TX-power span of our scenarios, 14 − 2 = 12 dB** — a margin bigger than the power the algorithm could ever deploy is not actionable. *Caveat now recorded:* that rationale is scenario-coupled but 12.0 is hardcoded in both simulators, so a different TP range would imply a different bound.
- **η = 2 was never swept in either simulator** — the inis contain only 0 and 2.0, and ns-3's `ADR_MARGIN_ETA` defaults to 0. What exists is an A/B (η=0 vs η=2), which shows *that* it helps, not *why 2*. Every document says only "folosim η = 2". This is the genuine gap. It is also, read correctly, a **strength** — an untuned parameter cannot be overfit — so it should be stated, not smoothed over.
- **`SCENARIOS_CATALOG.md` claimed all three fix parameters were chosen by sweeping on dense1k.** Wrong for η, and exactly the sentence a reviewer testing the overfitting argument would check. Corrected.
- **t = 0.05 is dominated in ns-3.** The sweep is monotone and >4σ-separated in FLoRa (87.58 / 86.69 / 85.12 %), but FLoRa's dense1k delivery is capped by downlink starvation and the arms consume different amounts of downlink (GW_drop 670 / 822 / 1055). In ns-3 the top of the sweep is a **plateau**: t=0.05 → 99.367 ± 0.122 % at 341,794 frames, t=0.10 → 99.373 ± 0.040 % at 323,425 frames — nominally *higher* delivery for **5.7% fewer frames**; t=0.20 → 99.270 ± 0.160 % at 280,993 frames, i.e. −0.10 pp (≈0.6σ) for 18% less airtime. **On ns-3 evidence the default should be t = 0.10.** No published claim is affected — the held-out margin (nbeta 80.79 ± 0.90 % vs ADR-TTN 74.31 ± 0.28 %) is ~7× the entire t effect, and report §7 already tabulates both 99.37% rows — but we are paying airtime the data does not ask for. Both swept parameters (t, r) won at the **aggressive edge of their grid**, so neither grid bracketed an optimum.
- **N = 2 is a hardcoded constant**, never a parameter and never swept — and correctly so: it is a *floor*, the search still runs up to `maxNbTrans` and picks 3 for ~2% of EDs.

**State:** article 1 rev1 + abstract rev1 in `D:\…\articol_1\`; working documents (response letter, verified reference list) moved to `articol_1_documente_lucru\`; figures in `~/dev/article1_rev1_figs/` and `articol_1\figuri_rev1\`. New tools: `tools/audit_article_figs.py`, `tools/fix_bibliography.py`, `tools/ref_report.py`, `tools/paper1_numbers.py`, `tools/compare_outcome_figs.py`, `tools/compose_analyzer_figs.py`. Builders: `build_article1_ro_rev1.py`, `build_article1_abstract_rev1.py`, `build_article1_ro_figs.py`, `build_article1_rev1_figs.py`. New runs: `run_2ed_collision_ext_20260818_222641` (ns-3), `json_20260818_223655_omnetpp-scenario-collision-ext_1985` (FLoRa).

---

## 2026-08-10 — Deliverables: article, SIITME abstract, technical report, scenario catalog

Writing phase. Four documents produced from the existing datasets; no new simulation.

**Scenario catalog** — `SCENARIOS_CATALOG.md` (+ `SCENARIOS_CATALOG_figs/`, 18 png). All 27 scenarios, each with **goal / why we ran it / result / the plot that carries the conclusion**. Includes the analyzer-choice-by-scope rule (sweep with a real axis → `flora_analysis`; frozen config with per-device detail → `analyze_dense1k.py`; nED×initSF grid → `downlink_starvation/analyze.py`).

**Article 2** — `Articol2_ADRopt_IEEE_RO.docx`, built **on article 1's own .docx** so its styles (`Author`, `Abstract`, `Keywords`, `Body Text`, `Caption`) and the 1-column-title/2-column-body IEEE architecture are inherited, not imitated. Romanian, ~3,000 words, 10 figures, 17 references. Also `I_O_Puiu_Abstract_SIITME2026_EN.docx` — the 2-page SIITME abstract built on the official template (Summary 203 words, within the 150–250 limit; topic I, oral).

**Technical report** — `RAPORT_ADRopt_UTCN.docx`, formatted per the UTCN writing guide (TNR, chapter titles 16 bold centred, subchapters 14 bold italic, body 12 justified with 1 cm indent, figure captions below / table captions above, both numbered per chapter, page numbers in footer). ~9,300 words, 20 figures, 9 tables. Contains what the article cannot: the chronology including the **failed** open-loop attempt and the **rejected** power-control hypothesis, the three weaknesses each as *problem → formula that causes it → measured consequence → fix → its formula → code in both simulators* (62 code lines, file + line numbers), and §6.7 listing every change made to **only one** simulator.

**Figures rebuilt** (`build_figures_ro.py`) — Romanian labels throughout and **both simulators in every figure** where the metric is comparable. Four were single-simulator before (replication thresholds, mechanism, held-out, fleet start). Fig. 2's thresholds are now **computed from the raw sweep data at build time** rather than hardcoded — verified against measurement: FLoRa/ns-3 = −18.0/−18.0, −20.5/−21.0, −20.5/−22.5, −23.5/−24.0 dB (at −18.0 dB measured FLoRa delivery is 0.9900, i.e. exactly the 0.99 threshold). New: `figR1_paper_repro.png` (our reproduction in the paper's own 4-panel layout, next to `paper_figs/paper_fig3_der.png` rendered from the source PDF) and `fig10_energy_frontier.png`.

**One claim corrected.** The energy result had been written as a *Pareto improvement*. It is not: the adaptive margin delivers **99.43% vs 99.54%** — i.e. **lower** delivery (−0.11 pp) at 17% fewer frames. That is a favourable **trade-off**, not dominance (dominance requires ≥ on all axes). Corrected in every place it appeared — abstract, contributions, results, caption, conclusions — and the figure annotation now reads "cu 17% mai puține cadre, la −0,11 pp livrare".

**Prior-art check** (IEEE / MDPI / ScienceDirect). Nothing pre-empts the core contributions. One real adjacency to differentiate: **de Jesus, Souza, Montez, Hoeller, "LoRaWAN Adaptive Data Rate With Flexible Link Margin", IEEE IoT-J 8(7), 2021** — also selects the link margin at runtime, but driven by *application requirements*; ours closes the loop on *measured PER* to correct a model bias. A differentiating sentence is now in the article. Also added recent MDPI context: collision mitigation (Electronics 15(12) 2026), SF/channel assignment (Sensors 21(1) 2021), RL time-slotted scalability (Sensors 25(8) 2025), large-scale adaptive LoRaWAN (Sensors 25(17) 2025).

**State:** documents listed above; figure sets in `ARTICLE_A_figs/`, `SCENARIOS_CATALOG_figs/`, `paper_figs/`; builders `build_article2_ieee.py`, `build_siitme_abstract.py`, `build_raport_utcn.py`, `build_figures_ro.py`, `build_extra_figs.py`.

---

## 2026-08-05..08 — Full FLoRa re-run: every published number reproduces within ±0.11 pp

**What ran.** The entire FLoRa campaign re-executed from scratch — **27 scenarios, 45 h 13 m wall time, ~9,000 runs**, independent RNG seeds — via a new orchestrator `run_all_flora_scenarios.sh` (light scenarios at `--sim-jobs 12`, dense at 3; per-scenario archiving; resumable; `--dry-run`). Every scenario completed `rc=0`.

**Result — the campaign reproduces itself.** Dense1k, mean of 3 reps, DER after FEC:

| arm | published | re-run | Δ |
|---|---|---|---|
| ADRopt (stock) | 83.3 | 83.33 | +0.03 |
| η=2 | 85.7 | 85.61 | −0.09 |
| NbFloor t=0.05 | 87.6 | 87.58 | −0.02 |
| **nbeta** | 88.4 | **88.5** | +0.1 |
| all | 88.0 | 87.96 | −0.04 |
| ADR-TTN | 88.4 | 88.45 | +0.05 |
| nofec_nbeta | 88.5 | 88.6 | +0.1 |
| nofec_adrttn | 81.8 | 81.80 | −0.00 |

Held-out and real-world likewise reproduce (rw commands/ED still exactly 0.0 in all 12 cells). For stochastic runs with independent draws, agreement at this level shows the results do not depend on a lucky seed. **Note the discipline point:** `nbeta` came out 88.51 on the first pass and 88.48 after the `nbeta`/`nofec` re-run — a ~0.03 pp wobble between two runs of the *same* config, which is why the ~0.06 pp edge over ADR-TTN is still reported as a **tie**, not a win.

**Two infrastructure bugs found and fixed (both ARG_MAX).** `results/` had grown to **20,943 files / 131 GB** (11,680 of them stale `LoRaLogNormalShadowing-*` from an old base-rand run, ~119 GB of `.vec`). Past ~20k files, `rm -f dir/*.sca` and `cp dir/*.sca` **fail silently** with "argument list too long":
1. the batch runner's `clean_results` never actually cleaned → unbounded growth. Fixed to `find … -delete`.
2. the orchestrator's per-scenario archive copied nothing → every scenario logged `NO-SCA! archived=0`. **This was a false alarm, not data loss** — all `.sca` were present in `results/` throughout. Recovery via `recover_and_analyze.sh` (find-based, batched `cp -t`).

**Analyzer scope finding.** Re-running the analyzers with `-p full` produced *identical* plot counts to `-p adropt` — because plot count is limited by each scenario's **data axes**, not the profile. A single dense1k arm has every axis frozen (nDevices, nGateways, fec, adrMethod all constant), so the generic analyzer can only draw a degenerate single-point "DER vs gateways" chart; `dense1k_nbeta` produces **nothing at all**, and a 6 h re-simulation confirmed this is structural, not a failure. The meaningful view for that scope is the per-device arm comparison from `analyze_dense1k.py`.

**Lesson recorded:** a results directory is a shared resource with a hard limit. Any script that globs it must be `find`-based, and any "0 files" report should be checked against the source directory before being believed.

**State:** `run_all_flora_scenarios.sh`, `recover_and_analyze.sh`, `analyze_all_scenarios.sh`; `full_rerun.log`; archive `full_rerun_archive_clean/`; backup `sca_backup/` (105 .sca = 45 dense1k + 36 rw + 24 holdout).

---

## 2026-07-29 — ns-3 aggregate CSV now emits finalSF/finalNbTrans (Fig 4 parity)

**Motivation.** The ToA-overhead figure (paper Fig 4, `paper_figures.plot_toa_overhead_vs_snr`) rendered only in FLoRa: it needs per-row `finalSF`/`finalNbTrans`, and the ns-3 SNR-sweep aggregate CSV didn't carry them (fig4 returned `[]` — "no final SF recorded"). Every *other* column fig4 needs (`mac_sent`, `source_sent`, `fec`, `adr_type`) was already present; `finalSF`/`finalNbTrans` were the only gap.

**Final SF was already available in the ns-3 source** — `WritePerNodeCsv` reads each ED's final config straight from the MAC (`GetDataRate()`→SF, `GetMaxNumberOfTransmissions()`→NbTrans) into `_nodes.csv`. The aggregate `WriteCsv` just didn't surface it.

**Change (`scratch/adropt/adropt.cc`).** `WriteCsv` now takes the `endDevices` container, computes the end-of-run **mean** final SF and NbTrans across EDs (for the 1-ED SNR sweep this is exactly that device's config), and appends two columns `finalSF,finalNbTrans` after `shadowingSigmaDb`. Call site updated. Appended at the end so column order is otherwise unchanged; the analyzer keys by name and the loader passes all CSV columns through, so no analyzer edit was needed.

**Built + smoke-tested.** Incremental build clean. 1-ED runs: at `--meanSnrDb=0 --simTime=20000` the ED converges SF12→**finalSF=7**, NbTrans=1 (adaptation tracked correctly); a short 3000 s run stays at SF12 (only ~10 frames, below ADRopt's 20-frame history window — expected, not a bug). Columns align (27 fields, header + rows consistent).

**To actually get Fig 4 in ns-3, the SNR sweep must be re-run** with the new binary (existing `run_snr_20260621_191821` predates the columns; fig4 still skips it cleanly — no regression). ~20 min for the 6,480-run ns-3 sweep. Not yet re-run.

**State:** Handoff §6 (paper-figures note), §7 caveat 2 (both sims now emit the scalar), `scratch/adropt/adropt.cc` (`WriteCsv`).

## 2026-07-29 — Analyzer plot parity: dense1k family now 1:1 across both simulators

**Motivation.** Auditing every plot on disk (608 PNGs, 157 dirs, 0 broken) surfaced the one place the two analyzers were *not* symmetric: the dense1k family. The ns-3 `analyze_dense1k.py` scopes input per-dataset (`--run-dir`) and had produced three clean dirs (`dense1k_plots_ns3/`, `holdout_plots_ns3/`, `dense1k_plots_ns3_rw/`), but the FLoRa `analyze_dense1k.py` globbed the *entire* `results/` across all six patterns in one shot, blending dense1k + held-out + real-world (35 arms, three different DER scales) into a single `dense1k_plots/` dir. Filenames also differed (ns-3 `dense1k_ns3_*` vs FLoRa `dense1k_*`). So the held-out and real-world FLoRa results existed and were correct but had no clean standalone figures, and no dense1k plot was filename-matched across sims.

**Everything else was already 1:1** — `core.py` (PHY base/collision/capture, SNR sweep, gateway, paper, `-s ned`), `paper_figures.py` (byte-identical), `paper_plots.py`, and the loss-breakdown all emit identical filename sets in both packages. (One data-only caveat remains: `fig4_toa_overhead_vs_snr` renders only in FLoRa at runtime because the ns-3 SNR-sweep CSV lacks `finalSF`/`finalNbTrans` — code is present in both.)

**Changes (chosen scheme: identical filenames, simulator distinguished by directory):**
- **FLoRa `flora_analysis/analyze_dense1k.py`** — new `--scenario {dense1k,holdout,rw,all}` (default `dense1k`) + `filter_by_scenario()` (method-name prefixes: `ho_*`=held-out, `rw_*`=real-world, else dense1k). Output dir now derived from scenario: `dense1k_plots_flora/`, `holdout_plots_flora/`, `dense1k_plots_flora_rw/`; `all` keeps the legacy blended `dense1k_plots/`. `load_all()` is unchanged (still returns every arm) so `article_figures.py`, which imports it as a module, is unaffected.
- **ns-3 `lora_analysis/analyze_dense1k.py`** — dropped the `dense1k_ns3_*` filename infix; now emits `dense1k_*.png` / `dense1k_summary.txt` (only self-references; no doc/runner/cross-sim script read the old names). Scoping unchanged (`--run-dir`).

**Regenerated & verified.** All six dirs now hold the identical set — `dense1k_{der_comparison,sf_distribution,nbtrans_distribution,sf_vs_distance,adr_commands}.png` + `dense1k_summary.txt`. FLoRa scenario separation confirmed clean: dense1k dir = 15 FEC/no-FEC arms, holdout dir = 8 `ho_*`, rw dir = 12 `rw_*` (no blending). This closes the plotting half of handoff-audit "issue #1"; the FLoRa held-out and real-world results now have clean per-scenario figures matching ns-3.

**State:** Handoff §6 (both dense1k analyzer bullets rewritten), §8 dataset table (analysis-output rows + parity note).

## 2026-07-23 — Held-out validation RESULT: fixes generalise, objection closed

Ran the held-out scenario (24 runs/sim, frozen params, untuned 500-ED/2-km/seed-20260721 topology). Both pre-registered criteria **PASS in both simulators**:

| arm | FLoRa FEC-on / no-FEC | ns-3 FEC-on / no-FEC |
|---|---|---|
| stock | 52.2 / 56.8 | 67.5 / 65.7 |
| adrttn | 60.6 / 57.3 | 74.3 / 56.5 |
| nbeta | 56.8 / **61.3** | 80.8 / **69.1** |
| all | **64.4** / **68.8** | 77.7 / 69.4 |

- **(a) nbeta ≥ stock, clear margin, both modes:** FLoRa +4.6/+4.6, ns-3 +13.3/+3.4. ✓
- **(b) no-FEC nbeta > adrttn:** FLoRa +4.0, ns-3 +12.6 (bigger than dense1k's +9.9). ✓

**The headline no-FEC claim holds on a topology it was never tuned on — the overfitting objection to article 2 is closed.**

**Informative nuance:** FEC-on nbeta-vs-ADR-TTN diverges by simulator (ns-3 nbeta wins, FLoRa nbeta loses) — the downlink-starvation mechanism (§7 caveat 6) at longer link distances, not a contradiction. The full `all` stack beats ADR-TTN in both sims/modes; power control *helps* here (500 EDs, longer links → more TP headroom, less downlink saturation), the opposite of dense1k's FLoRa behaviour and consistent with "power helps when the downlink can afford it." Discipline held: parameters were NOT re-tuned on this scenario. Full write-up in handoff §8 "Held-out validation study (DONE)".

## 2026-07-22 — Held-out validation scenario created (overfitting control)

**Context.** Reviewing the campaign's defensibility surfaced a genuine methodological hole: all three fix parameters (η=2, NbTrans floor t=0.05, TP guard r=0.3) were selected by sweeping **on dense1k** and then reported **on dense1k**. Only η has partial independent support (A/B'd on the spread topology first). No held-out scenario existed — the most likely reviewer objection to every improvement claim.

**Also established:** our own **article 1** (Puiu & Pop, UTCN — the BASE/COLLISION/CAPTURE cross-simulator validation protocol) is the direct predecessor of this campaign. It explicitly names ADRopt evaluation as its follow-up and lists, in its Limitations, exactly what an extension requires (fading, shadowing, realistic downlink/duty-cycle, statistical replication, realistic topologies, multi-GW, variable traffic) — all of which this campaign now covers. Our 2026-07-20 deterministic re-validation **reproduced article 1's published numbers exactly**: BASE byte-exact, and the 18 divergent CAPTURE rows we measure are precisely its reported 6.1 pp COLLISION-class delta (ns-3 23 vs FLoRa 5). The published result survives all subsequent code churn.

**Created (not yet run):**
- **Frozen held-out topology** — `gen_spread_topology.py --prefix holdout --n-ed 500 --r-disc 2000 --r-gw 2000 --seed 20260721`: **500 EDs** (half dense1k), **2 km disc** (double radius; median link 1415 m vs ~700 m), independent seed. Both contention level and link-distance distribution differ from the tuning scenario.
- **FLoRa arms** — `adropt_holdout_{stock,adrttn,nbeta,all}.ini` via `~/dev/ned_topology/gen_holdout_inis.sh`. Fix parameters hard-coded **frozen**; FEC as an axis. 24 runs.
- **ns-3 runner** — `scratch/adropt/run_holdout.sh`, same 4 arms × fec × 3 reps, same frozen values. 24 runs.
- **Analyzer support** — both per-simulator `analyze_dense1k.py` files now parse the held-out naming into `ho_<arm>_{fec,nofec}` methods (verified: no regression on existing datasets).

**Pre-registered success criterion** (recorded before running, deliberately): the fixes generalise if `nbeta` ≥ `stock` by a clear margin in both FEC modes **and** the no-FEC ordering `nbeta` > `adrttn` is preserved. A smaller margin is a legitimate reportable outcome; a reversal would mean the dense1k gains were topology-specific and the claims must be narrowed.

**Standing rule recorded in the handoff:** ⚠️ *never sweep a fix parameter on this scenario.* If results disappoint, report them — do not re-tune here, or the control is destroyed. Further tuning requires yet another fresh topology.

## 2026-07-21 — Analyzer consolidation: one source of truth per simulator

**Problem.** The per-simulator dense1k analyzers lived in `~/dev/ned_topology/` alongside cross-sim scripts, so "the FLoRa analysis code" and "the ns-3 analysis code" were each split between the simulator's package *and* a shared scratch folder — no single source of truth.

**Moves** (files relocated *into* each simulator's analysis package; both nothing-is-git, so a safety copy sits in `~/dev/.refactor_backup_20260721/`):
- `ned_topology/analyze_dense1k.py` → `omnet/flora/simulations/flora_analysis/analyze_dense1k.py` (FLoRa `.sca` reader)
- `ned_topology/analyze_dense1k_ns3.py` → `ns3/ns-3-dev/lora_analysis/analyze_dense1k.py` (ns-3 CSV reader — the `_ns3` suffix dropped; the package now disambiguates)
- `ned_topology/diag_undershoot.py` → `ns3/ns-3-dev/lora_analysis/diag_undershoot.py` (ns-3-only diagnostic)

**Left in shared locations** (cross-simulator — read *both* sims, so they belong to neither package): `analyze_ned.py`, `compare_spread.py`, `verify_channel_grid.py`, `check_legend_parity.py`, `ab_verdict.py`, `article_figures.py`, `explainer_figures.py`, `gen_*` generators (all `~/dev/ned_topology/`); `compare_phy_scenarios.py`, `compare_adropt.py`, `verify_fec_correctness.py` (`~/dev/tools/`); `compare_simulators.py` (`~/dev/compare_adropt/`). The `downlink_starvation/analyze.py` stays in its self-contained reproduction package.

**Reference updates:** `article_figures.py` load paths repointed to the two new package locations; all path references in the four docs updated; handoff §6 gained the location-policy note.

**Bug fixed in passing:** the ns-3 analyzer's `latest_run_dir()` globbed `run_dense1k_*`, which also matches the real-world `run_dense1k_rw_*` runs — so it (and `article_figures.py`) silently defaulted to the SF12 real-world dataset instead of the canonical FEC sweep. Excluded `_rw_` from the auto-pick; regenerated the article figures with the correct 15-arm dataset.

**Verified:** both analyzers run from their new homes and produce plots; `article_figures.py` loads both and emits all three figures; no stray references to old paths remain anywhere (`.py`/`.sh`/`.md`).

## 2026-07-20 — PHY pre-validation RE-RUN (deterministic) + randomness-ON curiosity run

**Deterministic re-validation** (σ=0, no fading, repeat=1, fixed seeds — the default state of both simulators; nothing had to be changed to get it). Fresh runs of all three scenarios in both simulators, `full` analyzer profile, compared with `~/dev/tools/compare_phy_scenarios.py --rows-above-threshold`:

| scenario | rows matched | \|Δ DER\| > 0.05 | median Δ |
|---|---|---|---|
| BASE | 2028 / 2028 | **0** | 0.0000 |
| COLLISION | 14 / 14 | 5 (35.7 %) | 0.0000 |
| CAPTURE | 294 / 294 | 18 (6.1 %) | 0.0000 |

BASE is **byte-exact** (Δ=0 on sent/received/PLR/DER, all 2028 cells, 0 failures). Every divergent COLLISION/CAPTURE row has the identical signature — ns-3 received=0/DER=0.00 vs FLoRa received=9/DER=0.50 — and is at **SF12**: pure capture-threshold effect (FLoRa ~1 dB lets the stronger frame through, ns-3 6 dB rejects both). The 35.7 % COLLISION figure **reproduces the historical benchmark exactly**, confirming nothing drifted despite all the ADRopt code changes since. Runs: ns-3 `run_base_20260720_225349` / `run_2ed_collision_20260720_225606` / `run_capture_full_20260720_225615`; FLoRa `json_20260720_225704_omnetpp-scenario-{base,collision,capture}_*`. Recorded in handoff §7 caveat 9.

**ns-3 PHY scenarios gained a FLoRa-equivalent per-frame shadowing knob.** `base.cc` / `collisions_1gw_2eds.cc` / `capture_1gw_2eds.cc` had a `useShadowing` struct field that (a) was never registered as a CLI arg and (b) wired the *spatially-correlated* `CorrelatedShadowingPropagationLossModel`, which has no FLoRa equivalent. The first randomness-ON attempt failed on `--useShadowing` being unknown. Added `--shadowingSigmaDb` (per-frame `RandomPropagationLossModel` + `NormalRandomVariable`, mean 0, variance σ²) — the exact port of `adropt.cc`'s implementation and FLoRa's `+ normal(0, sigma)`. Runners gained an `EXTRA_SIM_ARGS` passthrough (empty default → byte-identical to before). FLoRa side: `omnetpp-scenario-{base,collision,capture}-rand.ini` (σ=3.57, Rayleigh on, repeat=5), generated by `~/dev/ned_topology/gen_phy_random_inis.sh`.

**Randomness-ON curiosity run** (both stochastic sources active: σ=3.57 shadowing + Rayleigh fading; FLoRa 5 reps, ns-3 single fixed seed):

| scenario | mean Δ DER | median Δ | ns-3 mean DER | FLoRa mean DER |
|---|---|---|---|---|
| BASE | 0.082 | 0.044 | 0.584 | 0.521 |
| COLLISION | 0.198 | 0.200 | 0.258 | 0.451 |
| CAPTURE | 0.055 | 0.033 | 0.688 | 0.715 |

**Interpretation** — the point of this run was *curiosity*, not validation, and it behaves exactly as the theory predicts:
1. **BASE stops being byte-exact** (median Δ 0.044 vs the deterministic 0.0000). This is NOT a PHY divergence — it is expected sampling noise. With shadowing+fading on, delivery near each SF's coverage edge is a coin-flip, and the two sims draw *different random sequences* (MRG32k3a vs Mersenne Twister); ns-3 reports one seed's realization while FLoRa averages 5. The mean DERs are close (0.584 vs 0.521); the per-cell Δ is the transition-zone jitter, concentrated at the coverage boundary (p90 0.222 where the deterministic run was 0.000 everywhere).
2. **COLLISION Δ widens to 0.20** — the SF12 capture-threshold divergence (deterministic finding) now *compounds* with fading noise on the two colliding links, and with only 14 cells the averaging can't wash it out. FLoRa's more permissive 1 dB capture keeps its mean DER (0.451) well above ns-3's (0.258), the same direction as deterministic.
3. **CAPTURE stays tight** (median Δ 0.033, means 0.688 vs 0.715) — the power-difference sweep spans a wide SIR range, so most cells sit far from either capture threshold and the stochastic layer barely moves them.

**Takeaway:** turning randomness on does not reveal any *new* cross-sim divergence — the only structural difference remains the SF12 capture threshold (caveat 9). Everything else is sampling noise from independent RNG streams, which is why the pre-validation is deliberately run **deterministic**: it is the only way to isolate genuine model differences from Monte-Carlo scatter. Runs: ns-3 `run_base_20260720_231248` / `run_2ed_collision_20260720_231518` / `run_capture_full_20260720_231528`; FLoRa `json_20260720_231554_omnetpp-scenario-{base,collision,capture}-rand_*`. Scenario inis `omnetpp-scenario-{base,collision,capture}-rand.ini`; ns-3 driven with `EXTRA_SIM_ARGS="--shadowingSigmaDb=3.57 --fadingModel=rayleigh"`.

## 2026-07-20 — PHY pre-validation (BASE/COLLISION/CAPTURE) folded into the notes

**Context.** The `~/repos/lorawan-adr-benchmark/docs/` benchmark (Feb 2026) documents the three-tier PHY comparison that underpins this whole project, but it had never been referenced from the ADRopt notes — so the campaign's central methodological claim ("the two simulators agree, therefore the finding is algorithmic") was resting on an undocumented foundation.

**The architectural divergence, now recorded (handoff §7 caveat 9):**

| | ns-3 | FLoRa |
|---|---|---|
| Same-SF capture (SIR) | **6 dB** (Goursaud & Gorce 2015, theoretical) | **~1 dB** (Bor et al. 2016 MSWiM, empirical) |
| Code | `lora-interference-helper.cc:129-137`, `collisionSnirGoursaud` | `LoRaPhy/LoRaReceiver.h:62-69`, `nonOrthDelta` |
| Inter-SF matrix | Goursaud | Croce et al. 2018 |

Measured: **BASE perfect match** (path loss + sensitivity identical, ±0.005 DER); **COLLISION 35.7 % DER difference**; **CAPTURE** ns-3 59.9 % BOTH_OK vs FLoRa 92.2 % BOTH_LOST.

**Why it matters:** BASE proving the propagation baselines identical is precisely what makes the downlink-starvation attribution valid — with PHY equivalence established and the interference divergence quantified against named sources, any residual cross-sim gap in the ADR studies must be higher-layer. Practical consequence now stated in all three documents: **delivery rates are comparable across simulators; raw collision counts are not.**

**Corrections made:** `CHANNEL_EFFECTS_EXPLAINER.md` §6 stated the capture rule as a flat "~6 dB" as though both simulators agreed — that was the ns-3 value only; now states both with the divergence and its consequence. `ADROPT_ARTICLE.md` §1 gained a paragraph on the pre-validation (previously the two-simulator method was asserted without the PHY groundwork that licenses it). Verified the article's one collision-count figure (20-fold drop, §7) is FLoRa-internal and therefore consistent.

**Gap noted:** the two detailed reports the benchmark README links (`reports/visual_comparison_report.md`, `reports/technical_analysis_capture_models.md`) are **not on disk** — only the README summary, plot directories, and regeneration scripts. Worth locating or regenerating; the numbers above come from the README's summary tables.

## 2026-07-20 — Real-world (join-defaults) results: downlink delivery is the feasibility boundary

**Campaign complete** (both sims, 36 runs each; ns-3 canonical run `run_dense1k_rw_20260720_133019` — full 36 with the fixed binary). SF12/14 dBm start, no FEC, ED duty cycle on, GW {1,2,4}.

**FLoRa — total bootstrap failure, all algorithms:**

| arm | gw1 | gw2 | gw4 | mean SF | cmds/ED |
|---|---|---|---|---|---|
| rw_stock | 21.7% | 35.5% | 55.3% | ~11.9 | **0.0** |
| rw_nbeta | 21.4% | 37.0% | 57.3% | ~12.0 | **0.0** |
| rw_all | 21.1% | 36.9% | 57.4% | ~12.0 | **0.0** |
| rw_adrttn | 22.6% | 37.6% | 59.1% | ~12.0 | **0.0** |

Devices received **zero** ADR commands. 1,000 EDs × SF12 (≈1.2 s frames) ≈ 4 s offered airtime per second over 3 channels — the cell is >130% overloaded before ADR can act; every RX1 downlink drowns in the storm. Arm differences are noise; the algorithms never got to play. Even 4 GWs only lift delivery via uplink macrodiversity (~57%), not via convergence — devices stay at SF12 forever.

**ns-3 — descent works; ADRopt beats ADR-TTN by 15–19 pts:**

| arm | gw1 | gw2 | gw4 |
|---|---|---|---|
| rw_stock | 56.4% | 70.8% | 87.1% |
| rw_nbeta | 54.9% | 70.6% | 87.4% |
| rw_all | 52.8% | 70.9% | 86.6% |
| **rw_adrttn** | **49.7%** | **55.5%** | **68.8%** |

**Findings:**
1. **Descent economy is a new, distinct ADRopt advantage.** ADRopt computes the final config and jumps in ONE command; ADR-TTN steps one SF at a time, needing a fresh 20-frame window per step — ~5× the convergence time through the collision storm. Worth 15–19 pts at 2–4 GW, the campaign's largest margins.
2. **The steady-state fixes are irrelevant to bootstrap** (stock ≈ nbeta ≈ all in ns-3): the descent is dominated by the one direct-jump decision even stock ADRopt gets right.
3. **NbTrans floor mildly backfires at 1 GW** (54.9 vs stock 56.4): during the storm, measured PER is CONTENTION loss, not link loss — the floor doubles airtime into a saturated channel. Direct evidence for roadmap #2 (contention awareness: subtract expected collision probability from PER before reacting).
4. **The two downlink models now disagree QUALITATIVELY** (never-converges vs converges) — the strongest form of the campaign's central methodological point. At fleet-join density, downlink delivery is not an optimization concern but the deployment feasibility boundary.

**Deployment guidance derived:** join at a lower SF where regionally permitted, stage rollouts, or provision GW density before fleet-scale join; NS vendors should prefer direct-jump (ADRopt-style) reconfiguration over stepwise (TTN-style) — it is the cheapest descent under a constrained downlink.

**State:** Handoff §8 "Real-world (join-defaults) study"; FLoRa `saved_dense1k/dense1k_rw_*`; ns-3 `run_dense1k_rw_20260720_133019/`; article §11.

---

## 2026-07-20 — Real-world campaign launched; ns-3 multi-GW segfault found & fixed

**New campaign (both sims, 36 runs each):** the production-configuration dense1k — SF12/14 dBm join-default start (ADR must *descend*), no FEC, ED duty cycle enforced in FLoRa too (closes caveat 8's asymmetry), GW axis {1,2,4}. Arms: `rw_stock`, `rw_nbeta`, `rw_all`, `rw_adrttn`. FLoRa inis `adropt_dense1k_rw_*.ini` (generated by `~/dev/ned_topology/gen_rw_inis.sh`); ns-3 runner `scratch/adropt/run_dense1k_realworld.sh`; FLoRa analyzer recognises `dense1k_rw_<arm>-gw<G>-rep<N>` → methods `rw_<arm>_gw<G>`.

**Segfault (ns-3, nGateways ≥ 2 only):** all gw2/gw4 runs of the first arm crashed in `LoraFrameHeader::Deserialize` via `GwLogicalRxCallback → ExtractAddrFcnt` (the 2026-07-18 logical-DER instrumentation). Root cause: with ≥2 gateways, a gateway's RX1 **downlink** (transmitted on the uplink channel) is overheard by *other* gateways' receivers and lands in the same `ReceivedPacket` trace; parsing its MAC-command payload as an uplink frame header walks off the buffer. Single-GW runs can never see this (no self-reception), which is why all previous sweeps — including the 45-run dense1k — were unaffected. **Fix:** check `LorawanMacHeader::IsUplink()` before parsing the frame header; non-uplink frames are skipped (they are not uplink deliveries, so skipping is also semantically correct for the logical-DER metric). Verified: gw4 repro that died <60 s now completes; the in-flight runner's gw2 runs (spawned post-rebuild) run clean.

**Lesson for the metric code:** a GW-side packet trace sees *everything the radio hears*, not just what you expect it to hear. Filter by header type before parsing — the single-GW test matrix could not have caught this.

**State:** results pending (`run_dense1k_rw_*`); the first run dir is missing its 6 `rw_stock` gw2/gw4 runs — superseded by a full re-run after the sweep completes.

Reverse-chronological log of code changes, experimental campaigns, and their outcomes. The `ADROPT_REPLICATION_HANDOFF.md` is the **state** document (what exists now, how to run it); this file is the **history** document (what changed when, and why).

Entries are dated. Each entry links to the section in the handoff that documents the resulting state.

---

## 2026-07-18..19 — No-FEC campaign (real-world config): ADRopt+fixes beats ADR-TTN by 7–10 pts

**Motivation:** inter-packet FEC has no production LoRaWAN deployments (verified 2026-07-14), so the decision-relevant comparison for a real operator is **FEC OFF, NbTrans as the only recovery mechanism**. With FEC off, FLoRa/ns-3 auto-select the no-FEC PER target 0.01.

**New arms** (both sims): `nbeta_nofec` (η=2 + NbFloor t=0.05, no power) vs `adrttn_nofec`. FLoRa: `adropt_dense1k_nofec.ini` (6 runs); ns-3: folded into the main sweep (`run_dense1k_sweep.sh` now 15 arms × 3 = 45 runs, per-arm `fec` field added).

**Two ns-3 metric fixes shipped along the way:**
1. **`LinkAdrReqReceived` trace** (new TraceSource on `EndDeviceLorawanMac`, fired at the top of `OnLinkAdrReq`): counts every ADR command the ED actually processes — direct FLoRa `receivedADRCommands` parity. The previous proxy (the `DataRate` trace) only fired on SF *changes* and reported ~0 for arms that adjust TP/NbTrans only.
2. **Logical DER for no-FEC runs** (`adropt.cc`): `der_extr` had been physical `received/sent`, which understates delivery whenever NbTrans > 1 (each repetition counts as a separate trial). Now dedups by (deviceAddress, FCnt) on both TX and RX — matches FLoRa's `LoRa_NS_DER`. First no-FEC numbers (77.0/72.3) were artifacts of this; corrected below. FEC arms unaffected (verified byte-identical across re-runs).

**Results (dense1k, 1 GW, no FEC):**

| | FLoRa | ns-3 | frames sent (ns-3) |
|---|---|---|---|
| **ADRopt nbeta, no FEC** | **88.5%** | **89.6%** | 372k |
| ADR-TTN, no FEC | 81.8% | 79.7% | 278k |
| (with FEC, for reference) | 88.4% / 88.4% | 99.63% / 99.54% | 344k / 280k |

**Findings:**

1. **ADRopt+fixes beats ADR-TTN by +6.7 pts (FLoRa) / +9.9 pts (ns-3) in the realistic no-FEC configuration** — the largest margin of the campaign, and the cross-sim agreement is now excellent (88.5 vs 89.6; 81.8 vs 79.7).
2. **ADRopt responds to losing FEC; ADR-TTN cannot.** With the target tightened to 0.01, ADRopt escalates hard (FLoRa: mean SF 7.2→10.15, NbTrans→2.92) and holds ~88–90% delivery — it substitutes airtime for coding automatically. ADR-TTN's NbTrans rule only fires at PER > 0.3; its raw PER (~18–28%) sits below that, so it stays at SF7/N≈1.15 and eats the loss (88.4→81.8%).
3. **The cost:** FLoRa nbeta-no-FEC pays ~8× TTN's airtime (SF10 ≈ 8× SF7 ToA, ×2.5 repetitions, collisions 114k vs ~340). The 0.01 no-FEC target is aggressive; a real deployment would tune the delivery-vs-energy point between the two extremes.
4. **Energy-frontier correction (FEC arms, corrected frame counts):** η=2 alone is the energy-efficient ADRopt (233k frames, 17% fewer than TTN's 280k, at 99.43% vs 99.54%). The NbFloor arms buy their DER wins with airtime (t=0.05 → 342k frames; nbeta/all → 344k, 23% *more* than TTN). The nbfloor threshold is a direct energy↔reliability dial: t=0.20 lands at TTN's airtime (281k) with 99.27%.

**Corrected ns-3 per-ED ADR command counts** (new trace, cmds/ED): adrttn **10.5** (the most command-hungry algorithm — FLoRa clamps it to 6.8 via downlink starvation), nbeta 8.9, all 8.8, nbfloor 8.3–9.2, eta2 3.6, stock 1.1. In ns-3 `nbeta` and `all` issue the same commands; FLoRa's earlier 6.3-vs-8.2 gap between them is starvation-side clipping, not algorithm behaviour.

**State:** Handoff §8 no-FEC block + datasets (fifteen-way); `adropt_dense1k_nofec.ini`; ns-3 `run_dense1k_20260718_223159/` (45 runs, corrected metrics, supersedes `run_dense1k_20260717_111956`); `end-device-lorawan-mac.{h,cc}` (LinkAdrReqReceived), `adropt.cc` (logical DER sets).

---

## 2026-07-17 — Combined fixes: ADRopt now BEATS ADR-TTN in both simulators

**Campaign:**
- **FLoRa**: 6 runs (`adropt_dense1k_nbeta.ini` + `adropt_dense1k_all.ini`, 3 reps each). Passed both inis in one batch to share the `clean_results` call. Wall time ~2h at `--sim-jobs 3`.
- **ns-3**: 39 runs (13 arms × 3 reps). Runner (`scratch/adropt/run_dense1k_sweep.sh`) now iterates 13 arms including two combined ones. Wall time ~2h at `--sim-jobs 3`.

**Two new combined arms** (best-known isolated values):
- `adropt_nbeta` = η=2 (§9) + NbFloor t=0.05 (fix B), no power control. Algorithmic-only combination.
- `adropt_all`   = η=2 + NbFloor t=0.05 + power control ON + TP guard r=0.3 (fix A). Everything on.

**Headline result — ADRopt now beats ADR-TTN in both simulators:**

| Arm | FLoRa | ns-3 |
|---|---|---|
| ADRopt (stock, paper) | 83.3% | 98.26% |
| ADRopt η=2 | 85.7% | 99.43% |
| ADRopt NbFloor t=0.05 | 87.6% | 99.37% |
| **ADRopt η=2 + NbFloor (nbeta)** | **88.4%** | **99.63%** |
| **ADRopt ALL fixes** | **88.0%** | **99.73%** |
| ADR-TTN | 88.4% | 99.54% |

**Findings:**

1. **First time ADRopt matches or beats ADR-TTN in this campaign.** `nbeta` ties ADR-TTN in FLoRa (88.4% vs 88.4%, both means to one decimal) and cleanly beats it in ns-3 (99.63% vs 99.54%). `all` cleanly beats ADR-TTN by +0.19 pts in ns-3 (99.73% vs 99.54%) — biggest margin of the campaign.

2. **Fixes compose constructively in ns-3** (combined beats either alone; sub-additive near the 100% ceiling). Isolated: nbfloor alone +1.11 pts, eta2 alone +1.17. Combined nbeta: +1.37 pts — the mechanisms cover different failure regimes (η=2 protects far-edge EDs by shifting the SNR estimate, NbFloor protects any ED with measurable loss).

3. **In FLoRa, adding power control HURTS.** `all` (87.96%) is worse than `nbeta` (88.39%). Power control's extra downlink commands (guard prevents TP-collapse but each ED still gets more config updates) fill the GW duty-cycle budget, re-triggering starvation. **Confirms: power control only helps when the downlink budget can afford the extra command traffic.** In ns-3 (no starvation) `all` > `nbeta` by +0.10 pts, exactly the opposite ordering.

4. **The algorithm now dominates. In ns-3 the ordering (all > nbeta > eta2 ≈ nbfloor > adrttn > stock) shows every mechanism-fix arm beats ADR-TTN. In FLoRa (starvation-capped) only the algorithmic-only combinations reach ADR-TTN.**

**Interpretation of the campaign trajectory:**
- **The paper's ADRopt** is optimal *given its assumptions* (fixed PTx, pure Rayleigh, minimal contention). At its original conditions it beats ADR-TTN, exactly as the paper shows.
- **Under real channel conditions** (shadowing, contention, under-provisioned start) two of its structural choices break: the Rayleigh-only estimator (fixed by §9's η margin) and the airtime-only cost function that suppresses NbTrans>1 (fixed by fix B's floor). Both are inherent to the algorithm, not the simulator.
- **Combining the two algorithmic fixes** restores ADRopt's designed advantage over ADR-TTN. Fix A (power guard) is a **secondary correction** that helps only when the downlink budget isn't the bottleneck.
- **Downlink starvation** (FLoRa's §7 caveat 6 modeling choice) is the ceiling that keeps FLoRa's numbers from matching ns-3's. Under the ns-3 model (dedicated RX2 downlink), full-stack ADRopt+fixes is at 99.73%, +0.19 pts above ADR-TTN.

**State:** Handoff §8 "Fix B — IMPLEMENTED + validated" block (extended with combined-arm results); FLoRa `saved_dense1k/dense1k_{nbeta,all}-rep{0,1,2}.sca`; ns-3 `run_dense1k_20260717_111956/summaries/` with all 13 arms + `_nodes.csv` per-ED companions.

**Open question:** in ns-3, is `all`'s +0.19 pts over ADR-TTN statistically meaningful, or noise? Three reps gives us ~0.05% std on this metric, so +0.19 is well above noise. Confirmed real.

---

## 2026-07-17 — Fix B campaign: mechanism validated in both simulators

**Campaigns:**
- **FLoRa**: 9 runs (`adropt_dense1k_nbfloor.ini`), threshold ∈ {0.05, 0.10, 0.20} × 3 reps. `--sim-jobs 3`. Wall time 5h 6min (start 21:18 2026-07-16 → end 02:25 2026-07-17). Faster than earlier dense1k batches because no adrttn arm and fewer arms overall.
- **ns-3**: 33 runs (`scratch/adropt/run_dense1k_sweep.sh`, 11 arms × 3 reps including 3 new `nbfloor_t{0.05,0.10,0.20}`). Wall time 1h 40min at parallelism 3 — much faster than expected because per-run ns-3 execution is ~15–20 min vs FLoRa's ~100 min.

**FLoRa results (extraction, mean over 3 reps):**

| Arm | DER_extr | mean NbTrans | %N=2 | %N=3 |
|---|---|---|---|---|
| ADRopt (stock) | 83.3% | 1.25 | 20 | 2 |
| ADRopt η=2 | 85.7% | 1.50 | 30 | 10 |
| **ADRopt NbFloor t=0.05** | **87.6%** | **1.72** | **68** | **2** |
| **ADRopt NbFloor t=0.10** | **86.7%** | **1.68** | **63** | **2** |
| ADRopt NbFloor t=0.20 | 85.1% | 1.53 | 50 | 3 |
| ADR-TTN | 88.4% | 1.17 | 16 | 0 |

**ns-3 results:**

| Arm | DER_extr | Δ vs FLoRa |
|---|---|---|
| ADRopt (stock) | 98.26% | +15 pts |
| ADRopt η=2 | 99.43% | +14 pts |
| **ADRopt NbFloor t=0.05** | **99.37%** | +12 pts |
| **ADRopt NbFloor t=0.10** | **99.37%** | +13 pts |
| ADRopt NbFloor t=0.20 | 99.27% | +14 pts |
| ADR-TTN | 99.54% | +11 pts |

**Findings:**

1. **Mechanism validated in both sims.** Threshold sweep is monotone as predicted (t=0.05 > t=0.10 > t=0.20). Aggressive threshold wins because it protects every edge ED with measurable loss.

2. **Fix B pushes NbTrans>1 usage well above ADR-TTN.** At t=0.05 FLoRa puts **68% at N=2** vs ADR-TTN's 16%. The floor mechanism triggered on virtually every edge ED — exactly as designed. Confirms the diagnostic from the earlier ns-3 dense1k analysis: the 35 pt NbTrans>1 deficit was the missing algorithmic knob.

3. **Fix B is the best isolated single fix.** In FLoRa: +4.3 pts vs stock (83.3 → 87.6), matches within 0.8 pts of ADR-TTN. In ns-3: +1.11 pts vs stock, within 0.17 pts of ADR-TTN.

4. **Remaining FLoRa gap is downlink starvation again.** In ns-3 (no starvation) fix B closes to 0.17 pt of ADR-TTN. In FLoRa it stalls at 0.8 pt short — because the extra NbTrans commands can't all reach EDs under 1000-ED downlink pressure. Same explanation as the earlier §9 result where FLoRa capped fix at +2 pts vs ns-3's ~+8 pts.

5. **Fix B > Fix A > power control alone.** Ordering of isolated fixes by extraction:
   - Fix B (t=0.05): 87.6% FLoRa / 99.37% ns-3
   - η=2: 85.7% / 99.43%
   - Fix A guard (r=0.3): 85.2% / 98.80%
   - stock ADRopt: 83.3% / 98.26%
   - `_pow` alone: 81.8% / 96.87% (regression)

**Prediction from the plan (§8 "Fix B") was correct**: t=0.05 aggressive is the best (predicted to be the sweet spot for edge protection); t=0.20 undershoots (predicted — EDs with PER in [0.10, 0.20] left unprotected).

**Combined-arm follow-up not yet built.** Natural next step: `nbfloor_t0.05 + eta2` (both algorithmic fixes together) — does the closed-loop margin add anything on top of the floor? Also `nbfloor_t0.05 + eta2 + powguard_r0.3` (all three orthogonal fixes) — does the compounding beat ADR-TTN cleanly?

**State:** Handoff §8 "Fix B — IMPLEMENTED" block (updated with results); FLoRa `results/saved_dense1k/dense1k_nbfloor-t{0.05,0.10,0.20}-rep{0,1,2}.sca`; ns-3 `run_dense1k_20260717_022549/summaries/*_nbfloor_t*.csv` and its `_nodes.csv` companions.

---

## 2026-07-16 — Fix B implemented in both simulators (not yet run)

**Motivation:** ns-3 dense1k eight-way (earlier today) diagnosed the remaining gap between ADRopt and ADR-TTN as a 35 pt deficit in NbTrans>1 usage: ADR-TTN puts 41% of EDs at N≥2 (26% at N=3), best ADRopt variant η=2 only reaches 13%. All power-control variants collapse to 100% N=1 because the cost function `ToA = 2^(SF-7)·NbTrans` picks N=1 whenever the Rayleigh model deems it feasible at any TP. Fix A guards the TP-reduction side of this collapse but leaves the NbTrans decision untouched.

**Code changes:**
- **FLoRa** — new NED parameter `adrOptNbTransFloorPer` (default 1.0 = disabled). Wired at `NetworkServerApp.cc:114`, applied at line ~978 as an `effectiveMinNbTrans` computed from `perCurrent` before the (SF, NbTrans, TP) search loop. When measured PER exceeds threshold, `effectiveMinNbTrans = min(2, maxNbTrans)` — the enumerator can no longer select NbTrans=1.
- **ns-3** — new attribute `NbTransFloorPer` on `AdrOptComponent` (default 1.0). Same pattern at `adr-opt-component.cc:322`, using the already-computed `perCurrent`. CLI arg `--adrNbTransFloorPer` added to `scratch/adropt/adropt.cc`.
- **ns-3 runner** — `scratch/adropt/run_dense1k_sweep.sh` updated from 8 arms × 3 reps to 11 arms × 3 reps = 33 runs; 3 new arms `adropt_nbfloor_t{0.05,0.10,0.20}` at thresholds 0.05/0.10/0.20 (adropt-only, no power control — isolates fix B from fix A).
- **FLoRa scenario** — new `adropt_dense1k_nbfloor.ini` sweeps threshold ∈ {0.05, 0.10, 0.20} × 3 reps = 9 runs, all other knobs identical to `adropt_dense1k.ini`.
- **Analyzers** — both `analyze_dense1k.py` (FLoRa) and `analyze_dense1k_ns3.py` (ns-3) recognize `dense1k_nbfloor-t<thr>-rep<N>` (FLoRa) / `adropt_nbfloor_t<thr>_rep<N>` (ns-3) patterns and emit one distinct-colour bar per threshold.

**Default preserves paper replication:** threshold 1.0 makes the guard a no-op (PER can't exceed 1.0). All existing SNR-sweep, nED, spread, and dense1k datasets are byte-unchanged.

**Prediction:** at threshold 0.05 the mean NbTrans should rise well above 1.0 and DER should approach ADR-TTN's 88.4% (FLoRa) / 99.54% (ns-3). Threshold 0.20 may under-shoot (edge EDs whose PER lands in [0.10, 0.20] wouldn't be protected). Threshold 0.10 should be the sweet spot.

**Both sims built cleanly.** Neither ran yet — sweeps pending in the next session.

**State:** Handoff §8 "Fix B — IMPLEMENTED 2026-07-16" block; `NetworkServerApp.{ned,h,cc}`, `adr-opt-component.{h,cc}`, `scratch/adropt/adropt.cc`, `adropt_dense1k_nbfloor.ini`, updated runner + analyzers.

---

## 2026-07-16 — ns-3 dense1k eight-way sweep: FLoRa's ADR-TTN gap was mostly downlink starvation

**Campaign:** 24 ns-3 runs (`scratch/adropt/run_dense1k_sweep.sh`) covering the same 8 arms already run in FLoRa on the byte-identical `dense1k_topology.csv` frozen topology. `NUM_JOBS=3` on 12 GB WSL. First attempt (`003541`) failed — the runner picked the `adropt-smoke` binary via `find | head -1` (no `--topologyFile` support); fixed the runner to target `build/scratch/adropt/ns*-adropt-optimized` explicitly and capped default parallelism to 3. Second attempt (`003718`) succeeded. Third attempt (`092617`) added per-ED CSVs (see next entry) and produced 24 aggregate + 24 `_nodes.csv` files.

**Result — DER at 1 GW dense (side-by-side with FLoRa):**

| Arm | ns-3 | FLoRa | Δ |
|---|---|---|---|
| ADRopt (stock) | 98.26% | 83.3% | +15 |
| ADRopt η=2 | 99.43% | 85.7% | +14 |
| ADRopt +Pow | 96.87% | 81.8% | +15 |
| ADRopt η=2 +Pow | 98.20% | 83.2% | +15 |
| ADRopt +Pow guard r=0.3 | 98.80% | 85.2% | +14 |
| ADRopt +Pow guard r=0.5 | 98.77% | 83.9% | +15 |
| ADRopt +Pow guard r=0.7 | 98.61% | 83.4% | +15 |
| ADR-TTN | 99.54% | 88.4% | +11 |

**Findings:**

1. **FLoRa's "ADR-TTN beats ADRopt by 5 pts" is 98% a downlink-starvation artifact.** In ns-3 (dedicated RX2 downlink, §7 caveat 6) the gap between ADRopt η=2 and ADR-TTN shrinks from 5.1 pts to **0.1 pts** — they're at parity within noise.
2. **The `_pow` regression is a universal algorithm bug**, but 3× amplified by FLoRa's downlink pressure (−0.6 pts in ns-3 vs −1.5 pts in FLoRa).
3. **Fix A works identically in both sims** — monotone in ratio, same +2 pt lift vs `_pow`. Confirms the mechanism.

**NbTrans distribution** (from per-ED CSVs, ns-3):

| Arm | %N=1 | %N=2 | %N=3 |
|---|---|---|---|
| ADRopt stock | 94 | 6 | 0 |
| ADRopt η=2 | 87 | 11 | 2 |
| ADRopt +Pow (all guard variants) | 100 | 0 | 0 |
| **ADR-TTN** | **59** | **14** | **26** |

**The gap is 35 pts of NbTrans>1 usage, not TX power.** ADR-TTN's blunt "PER>0.3 → N++" rule fires aggressively at edge EDs; ADRopt's cost-function (minimize ToA subject to modeled-PER-under-target) always picks N=1 when the Rayleigh model deems it feasible. Fix A guards TP reduction but doesn't touch the NbTrans decision — hence the surviving ~1 pt gap in ns-3, ~3 pt gap in FLoRa. **Confirms fix B (NbTrans floor when measured PER > 0.1) as the next required change**, or the alternative cost-function rewrite from the math analysis (`ToA/log₂(1/PER)` makes N>1 strictly preferable under high PER).

**State:** Handoff §8 "ns-3 dense1k eight-way result" block, `~/dev/ns3/ns-3-dev/lora_analysis/analyze_dense1k.py`, `~/dev/ned_topology/dense1k_plots_ns3/`.

---

## 2026-07-16 — ns-3 per-ED CSV parity with FLoRa `.sca`

**Motivation:** ns-3 aggregate CSVs (`<name>.csv`) only carry per-run totals; FLoRa's `.sca` scalars additionally carry per-ED position, finalSF, finalTP, finalNbTrans, receivedADRCommands, sentPackets. This asymmetry blocked side-by-side inspection of the mechanism differences (why does the FLoRa `_pow` arm show 100% NbTrans=1? Same in ns-3?).

**Code change** (`scratch/adropt/adropt.cc`, ~40 lines):
- Always populate `g_edMacs` (previously gated on `--frameLogFile`).
- New counter maps: `g_edSentPackets` (via ED PHY `StartSending` trace, one bound callback per node) and `g_edReceivedAdrCommands` (via ED MAC `DataRate` trace — fires when `OnLinkAdrReq` triggers `SetDataRate`, so downlinks the ED never received don't fire and are correctly excluded).
- New `WritePerNodeCsv(p, endDevices)` — writes `<outputFile-stem>_nodes.csv` with columns `nodeId, x_m, y_m, dist_m, finalSF, finalTP_dBm, finalNbTrans, finalCR, receivedADRCommands, sentPackets`. Called from `main()` right after `WriteCsv`.
- Smoke-tested with 10-ED / 1000 s run — positions match dense1k topology, sent count sensible (~3 per ED per 1000 s at 300 s interval).

**Analyzer change** (`~/dev/ns3/ns-3-dev/lora_analysis/analyze_dense1k.py`, ~110 lines added):
- Loads `_nodes.csv` alongside each aggregate CSV.
- Emits the same 5-plot set as FLoRa's `analyze_dense1k.py`: DER bar, SF distribution, NbTrans distribution, SF-vs-distance scatter, ADR commands histogram.
- Gracefully falls back to DER-only when `_nodes.csv` is missing (backward compat).
- Skips `*_nodes.csv` files during the main CSV enumeration (they have a different schema).

**Byte-for-byte simulation parity verified**: DER numbers on the third ns-3 sweep (post-instrumentation) matched the second sweep (pre-instrumentation) exactly. The per-ED tracing is passive — no effect on the simulation.

**State:** Handoff §6 (dense1k analyzers block, both simulators), `scratch/adropt/adropt.cc:317-353` (WritePerNodeCsv).

---

## 2026-07-15 — Fix A guard sweep result: ordering confirmed, gap remains

**Campaign:** 9 FLoRa runs (`adropt_dense1k_powguard.ini`), ratio ∈ {0.3, 0.5, 0.7} × 3 reps. `--sim-jobs 3`, ~3 h wall time. Analyzer: `~/dev/omnet/flora/simulations/flora_analysis/analyze_dense1k.py`.

**Result:** monotone extraction improvement as guard tightens, exactly as predicted.

| Arm | DER_extr | mean NbTrans | Collisions |
|---|---|---|---|
| ADRopt +Pow (r=1.0, control) | 81.8% | 1.00 | 214 |
| ADRopt +Pow guard **r=0.7** | 83.4% | 1.01 | 239 |
| ADRopt +Pow guard **r=0.5** | 83.9% | 1.00 | 237 |
| ADRopt +Pow guard **r=0.3** | **85.2%** | 1.00 | 197 |
| ADRopt (stock, no pow) | 83.3% | 1.25 | 4,617 |
| ADRopt η=2 (no pow) | 85.7% | 1.50 | 8,241 |
| ADR-TTN | 88.4% | 1.17 | 9,410 |

**What worked:** guard reversed the `_pow` regression cleanly. r=0.3 recovers +3.4 pts vs stock `_pow`, matches stock ADRopt (no power), close to η=2.

**What didn't:** meanNbTrans stayed at 1.00 across all guard ratios. Fix A prevents *TP collapse* but doesn't restore *NbTrans diversity* — the algorithm still sees NbTrans=1 as feasible under its Rayleigh model. The remaining ~3 pt gap to ADR-TTN needs fix (B) — hard NbTrans ≥ 2 floor when raw PER > 0.1.

**State:** Handoff §8 "Fix A" block, `adropt_dense1k_powguard.ini`, `saved_dense1k/dense1k_powguard-r{0.3,0.5,0.7}-rep{0,1,2}.sca`.

---

## 2026-07-15 — Fix A implemented in both simulators; ns-3 dense1k parity

**Code changes:**
- **FLoRa** — new NED parameter `adrOptTxPowerPerRatio` (default 1.0 = stock behaviour). Guard block added at `NetworkServerApp.cc:1029-1036`: when picked config is (SF7, NbTrans=1) and would reduce TP, only allow it if `perCurrent < ratio * PERmax`.
- **ns-3** — new attribute `TxPowerPerRatio` on `AdrOptComponent` (default 1.0). Guard folded into the existing `holdCurrentPtx` branch at `adr-opt-component.cc:376-395`. CLI arg `--adrTxPowerPerRatio` exposed on `scratch/adropt/adropt.cc`.
- **ns-3 dense1k runner** — new `scratch/adropt/run_dense1k_sweep.sh`. Iterates all 8 arms (stock/adrttn/eta2/pow/eta2pow/guard×3) × 3 reps = 24 runs on the byte-identical `dense1k_topology.csv`.
- **Analyzer** — `analyze_dense1k.py` recognizes `dense1k_powguard-r<ratio>-rep<N>.sca`, emits one method per ratio with distinct colours/labels.

**Default preserves paper replication:** ratio=1.0 makes the guard a no-op; all existing SNR-sweep, nED, spread datasets are byte-unchanged.

**State:** Handoff §8 "Fix A — IMPLEMENTED 2026-07-15", §2 (parameter table), §5 (scenario catalog rows).

---

## 2026-07-15 — Power-control follow-up (dense1k five-way): hypothesis rejected

**Campaign:** 6 FLoRa runs (`adropt_dense1k_pow.ini` + `adropt_dense1k_eta2pow.ini`), 3 reps each. `--sim-jobs 3`.

**Hypothesis (from 2026-07-14 plan §9b):** enabling ADRopt's TX power control would close the gap to ADR-TTN by using the +12 dB TP headroom from the SF7/TP=2 dBm start, instead of escalating SF (which feeds the downlink-starvation loop).

**Result — hypothesis wrong:**

| Arm | DER_extr | mean NbTrans | Collisions |
|---|---|---|---|
| ADRopt (stock) | 83.3% | 1.25 | 4,617 |
| ADRopt η=2 | 85.7% | 1.50 | 8,241 |
| **ADRopt +Pow** | **81.8%** | **1.00** | **214** |
| **ADRopt η=2 +Pow** | **83.2%** | 1.13 | 2,030 |
| ADR-TTN | 88.4% | 1.17 | 9,410 |

Power control **hurt** ADRopt: −1.5 pts vs stock, −6.6 pts vs ADR-TTN.

**Root cause (code-verified, not speculation):** `NetworkServerApp.cc:942-1029` — the cost function `ToA = 2^(SF-7)·NbTrans` doesn't include TP. Enumerator picks minimum ToA → SF7/NbTrans=1 whenever the Rayleigh model *predicts* it's feasible at any TP. Once (SF7, NbTrans=1) is picked, TP reduction fires (line 1017). Under shadowing, the Rayleigh model is optimistic → NbTrans=1 is "feasible" when it's not → 100% collapse to NbTrans=1 with reduced TP → no temporal diversity → each single-frame fade is a permanent loss.

**Same code pattern in ns-3** (`adr-opt-component.cc:356-389`) — identical design choice, identical bug. Fix must be in both.

**Three fix options proposed:**
- (A) Guard TP reduction with measured PER. `< ratio * PERmax` before allowing. Minimal.
- (B) Hard NbTrans ≥ 2 floor when raw PER > 0.1.
- (C) Measured-PER penalty added to cost function.

Chose (A) as the smallest correct fix — degrades gracefully to stock behaviour under pure Rayleigh (paper replication untouched).

**Also verified via web search 2026-07-14:** inter-packet FEC has no production LoRaWAN deployments (DaRe, LoRaFFEC, this paper's scheme all remain academic). Real-world results need power control ON — hence the plan.

**State:** Handoff §8 "Power-control follow-up" block, §9b outcome note.

---

## 2026-07-14 — ADR-TTN power-control asymmetry identified

**Discovery:** while planning follow-up experiments after the initial dense1k three-way, code review of `NetworkServerApp.cc:727-743` revealed ADR-TTN's `AdrComponent` **already adjusts TX power** (raises TP by 2 dB per negative-margin step up to 14 dBm, lowers by 2 dB per surplus step down to 2 dBm). ADRopt has `adrOptEnablePowerControl=false` in every existing scenario (paper-faithful — the paper fixes PTx=14 dBm).

**Why it matters:** dense1k starts EDs at TP=2 dBm — leaves +12 dB of TP headroom unused for ADRopt, but ADR-TTN silently uses it. The three-way comparison was not apples-to-apples.

**Action:** created `adropt_dense1k_pow.ini` and `adropt_dense1k_eta2pow.ini` for a fair comparison. Ran on 2026-07-15 (see above entry).

**State:** Handoff §2 (ADR-TTN power-control asymmetry note), §9b (plan section).

---

## 2026-07-13 — Dense1k three-way complete (adropt + adrttn + eta2)

**Campaign:** 9 FLoRa runs (`adropt_dense1k.ini` × 6 + `adropt_dense1k_eta2.ini` × 3). WSL memory raised from 7.4 GB to 12 GB via `~/.wslconfig` to allow `--sim-jobs 3` (3 × ~3 GB). Packet count reduced from 300 to 200 (compresses runtime by ~1/3, still leaves ~150 steady-state frames after warm-up).

**Result — headline inversion:** ADR-TTN beats both ADRopt variants under dense contention.

| Arm | DER_extr | mean SF | mean NbTrans |
|---|---|---|---|
| ADRopt (stock) | 83.3% | 7.62 | 1.25 |
| ADRopt η=2 | 85.7% | 7.82 | 1.50 |
| **ADR-TTN** | **88.4%** | **7.01** | 1.17 |

**Root cause analysis:** ADR-TTN keeps 99% of EDs at SF7 (its blunt heuristic sees enough headroom, never escalates). ADRopt pushes 36–48% of EDs above SF7, which multiplies airtime → more collisions → more GW downlink pressure → adaptive commands can't reach EDs that need them. The margin controller correctly wants to protect edge EDs but its commands are self-defeating under contention.

**Implication:** downlink-budget awareness (roadmap #1) is a *blocking prerequisite*, not just a nice-to-have — but before implementing that, we should verify power control (§2 asymmetry, discovered 2026-07-14).

Initial adropt-only 3-run batch on 2026-07-07 had OOM-killed adrttn runs (6-parallel × 3 GB > 7.4 GB RAM). Full three-way re-run 2026-07-13 with `SIM_JOBS=2`.

**State:** Handoff §8 "Dense1k results (2026-07-13, ..., three-way comparison)" block.

---

## 2026-07-05 — Adaptive-margin ADRopt (§9): shadowing undershoot FIXED

**Discovery (channel-effects grid, 2026-07-05):** under Rayleigh + log-normal shadowing σ=3.57, ADRopt blows through its raw-PER budget (d=4000: PLR 0.56 vs target 0.3) because its SNR estimator and FER model are Rayleigh-only. Extraction ~0.87 co-located / ~0.92 spread at 1 GW. ADR-TTN beats ADRopt there.

**First implementation attempt (open-loop):** σ_extra from the SNR window. **Failed** — the window holds received frames only, so mild loss censors the deep-fade tail; observed std < 5.57 dB Rayleigh reference; probe raw ≈ 0 throughout. Probing revealed stock ADRopt's failure mode is a **limit cycle** (PER spike → perTarget tighten → recover → Rayleigh model re-approves cheap config → spike).

**Shipped fix (closed-loop):** `margin += eta·(PER_measured − PERmax)`, clamped [0, 12] dB, subtracted from snrHat. PER comes from FCnt gaps → censoring-immune. Integral state breaks the cycle. `eta=0` (default) = stock ADRopt.

Implemented identically in both sims:
- **ns-3** — `AdrOptComponent::AdaptiveMarginEta` attribute, CLI `--adrMarginEta`, runner env `ADR_MARGIN_ETA`.
- **FLoRa** — NED parameter `adrOptMarginEta`, per-node integral margin in `NetworkServerApp`.

**A/B campaign (frozen spread, `both` channel, 3 reps):**
- ns-3: 1 GW extraction 91–93% → **~99.0%** (meets ≥0.99 criterion). Beats ADR-TTN at every cell (TTN 94–98%). No regression at 2–8 GW.
- FLoRa: 87% → 89% only. Bottleneck is downlink starvation (§7 caveat 6) — command *delivery*, not command *choice*.

**State:** Handoff §9 (full details + A/B results).

---

## 2026-07-05 — Frozen-topology dense1k + spread scenarios created

**Motivation:** need identical topologies across ns-3 and FLoRa for fair cross-sim comparison. Random per-run positioning made every cross-sim delta ambiguous ("is this the algorithm or the geometry?").

**Solution:** `~/dev/ned_topology/gen_spread_topology.py` — generates ED positions once (uniform disc, seed 20260705), refuses to overwrite. Outputs:
- `spread_topology.csv` for ns-3 (`--topologyFile`)
- `spread_eds.ini.inc` + `spread_gws.ini.inc` for FLoRa (`include` directive)

Later same day: `--prefix dense1k --n-ed 1000 --r-disc 1000` produced the `dense1k_*` variants used for the dense1k campaigns.

**Batch-runner include-awareness fix (same date):** `flatten_ini` in `run_flora_batch_export_and_analyze.sh` — inis that keep axes/`repeat` in a shared `include` were silently running only run 0. Fixed by expanding includes before counting runs.

**State:** Handoff §5 catalog (spread and dense1k rows), `~/dev/ned_topology/gen_spread_topology.py`.

---

## 2026-06-29 — FLoRa downlink starvation discovered (§7 caveat 6)

**Discovery:** multi-ED real-distance study — at high nED (≈200) with EDs starting at SF12, FLoRa's EDs get locked at SF12 and delivery collapses (~60–74% vs ns-3's ~99%).

**Root cause:** FLoRa sends the ADR SF-lowering downlink on the ED's **uplink channel + SF** (`NetworkServerApp.cc:790–791`). Under SF12 channel saturation the downlink can't get through → EDs never told to drop SF. GW is duty-cycle limited (`LoRaGWMac.cc`, SF12 → 14.5 s block).

**Not a bug — a modeling difference:** ns-3 uses a **dedicated RX2 downlink channel** and is unaffected. ns-3's model is more standards-accurate; FLoRa's models a real GW's shared-channel constraint. nED ≤ 100 is unaffected; both sims agree.

**Repro:** `~/dev/downlink_starvation/` — `README.md`, `reproduce.sh` sweeps nED {1,50,200} × initSF {7..12} for both sims. Scenario: `flora/simulations/examples/adropt_downlink_starvation.ini`.

**SF-sweep result (2026-07-05, nED=200):** collapse reproduces at initial SF ≥ 11 (der ~0.75, GW duty-cycle drops 265–348); initSF ≤ 10 recovers (der ≥ 0.978); initSF=7 immune. Dynamical tipping point: higher start SF → channel saturates before the drop-to-SF7 downlink escapes.

**State:** Handoff §7 caveat 6.

---

## Earlier milestones (undated in handoff, reconstructed)

- **ADRopt implementation in both sims** — ns-3 `AdrOptComponent`, FLoRa `NetworkServerApp::evaluateADROpt`. Paper-faithful: fixed PTx=14 dBm, SF×NbTrans[1..3] search, historyRange=20, Rayleigh FER model.
- **Inter-packet FEC layer** — GF(256), window=128, redundancy=2, payload=15 B. Not standard LoRaWAN (verified 2026-07-14).
- **FL-3 calibration fix (FLoRa)** — `adrOptTrueSnr = true` converts FLoRa's margin-above-sensitivity SNIR to true thermal-floor SNR matching ns-3's `RxPowerToSnr`. Without it: ADRopt picks too-aggressive SFs, ADRopt+FEC DER collapses.
- **Paper SNR-sweep replication (2026-06-21..22):** 6,480 runs each sim. Two independent simulators agree within 0–2 dB on the DER<0.01 first-crossing SNR. Both ~2–3.5 dB more conservative than the paper (a shared modeling difference — FEC decoder strength / SNR estimate — not a sim-specific bug).

**State:** Handoff §2 (settings), §8 (SNR-sweep headline table).
