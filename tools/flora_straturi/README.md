# flora_straturi

Validarea și folosirea ramurii `flora-1.3.2-straturi` (copia de lucru `~/dev/omnet/flora132`, pe
GitHub în `andreicezar/lorawan-adr-omnetpp-flora-fork`). Ramura are straturile:

1. FLoRa 1.3.2 neschimbat (eticheta `v1.3.2`);
2. AFLoRa portat peste el (`AFLORA.md` din ramură, ultimul commit `61bf7f9`);
3. modificările noastre, de la `783e3ea` (`OURS.md`); deocamdată cele active în scenariile PHY:
   - referința pierderii pe drum ca parametru (`PL_d0_db`);
   - fadingul Rayleigh și modul cu SNR fix;
   - timpul în aer din lungimea reală a cadrului;
   - vectorii `trace_*`.

Fiecare mecanism din straturile 2 și 3 are un parametru a cărui valoare implicită păstrează stratul de
dedesubt. `simulations/aflora.ini` pornește AFLoRa, iar `simulations/ours.ini` pornește modificările
noastre.

| Fișier | Ce face |
|---|---|
| `valideaza_straturi.sh` | Rulează exemplele FLoRa 1.3.2 (`unu`: 1 ED, o zi; `n100`: 100 ED-uri) în trei variante: **baza** (v1.3.2), **aflora0** (ramura cu valorile implicite) și **aflora** (cu `aflora.ini`). Ieșirea: `~/dev/rezultate/flora/validare_straturi/<variantă>/<scenariu>/`. Vectorii sunt opriți. |
| `compara_straturi.py` | Compară baza cu aflora0, scalar cu scalar: trebuie să fie identici, în plus apărând doar statisticile AFLoRa (cele ale cozii INET a NIC-ului diferă în mod așteptat). Pune apoi alături câteva mărimi pentru aflora0 și aflora. Scrie și `comparatie.txt`. |
| `ruleaza_articol1.sh` | Scenariile PHY din articolul 1 (BASE, COLLISION, CAPTURE) pe patru variante (mai jos), cu ini-urile scenariilor din articol (`omnet/flora/simulations/examples/omnetpp-scenario-{base,collision,capture}.ini`) incluse neschimbat. |
| `articol1/retea_inet3.ini` | Pentru AFLoRa original: numele din INET 3 și din AFLoRa (rețeaua, serverul, energia) care înlocuiesc intrările cu nume din INET 4 ale ini-urilor articolului. |
| `analizeaza_articol1.sh` | Exportul JSON, analizorul PHY FLoRa al articolului pe fiecare variantă, apoi comparația (`python3 -m lora_analysis phy_straturi`). Nu pornește nicio simulare. Fiecare fișier JSON se scrie temporar și se mută la loc doar dacă exportul reușește. Un fișier existent contează ca gata doar dacă e întreg, așa că un export întrerupt se poate relua. |
| `ruleaza_adr.sh` | ADR într-un scenariu simplu (`adr/adr_simplu.ini`), pe aceleași patru variante: configurațiile **Aproape** (ED-uri la 20–400 m, 12 h) și **Departe** (1–16 km, 24 h). Compilarea o face `ruleaza_articol1.sh DOAR_COMPILARE=1`. Ieșirea: `~/dev/rezultate/flora/adr_straturi/<variantă>/<Configurație>.sca/.vec`. Analiza: `python3 -m lora_analysis adr_straturi`. |
| `adr/adr_simplu.ini` | Scenariul ADR: 1 GW, 5 ED-uri pe o axă, pornire SF12 / 14 dBm, pierderea pe drum din articolul 1 fără umbrire (determinist), 15 B la 200 s (sub 1 %), emisii decalate (nicio coliziune), ADR pe server (`avg`) și pe ED. |

**Durata rulărilor.** Toate rulatoarele de aici încarcă `scripturi/tools/cronometru.sh`.
- Fiecare variantă × scenariu (sau configurație) se trece cu durata, numărul de rulări și procesele în
  `durate.tsv` din folderul de rezultate.
- Totalul se trece în `~/dev/rezultate/durate_rulari.tsv`.
- Raportul: `bash ~/dev/scripturi/tools/cronometru.sh raport straturi`.

**Variabilele scripturilor** se dau ca argumente `NUME=valoare` după numele scriptului, de exemplu
`bash …/ruleaza_articol1.sh VARIANTE=aflora_original SCENARII=collision`. Forma asta merge și din
PowerShell. Forma bash `NUME=valoare bash …` merge doar dintr-un terminal bash. În liste, virgula ține
locul spațiului (`VARIANTE=flora132,flora132_aflora`).

## Validarea straturilor

```bash
bash ~/dev/scripturi/tools/flora_straturi/valideaza_straturi.sh DRY_RUN=1
bash ~/dev/scripturi/tools/flora_straturi/valideaza_straturi.sh
python3 -I ~/dev/scripturi/tools/flora_straturi/compara_straturi.py
```

Variabile:
- `SCENARII` (implicit `"unu n100"`);
- `REPETARI` (implicit `0`, o singură realizare);
- `VARIANTE` (implicit `"baza aflora0 aflora"`);
- `REF_BAZA` (implicit `v1.3.2`) și `REF_STRAT` (implicit ramura);
- `JOBS` (implicit 8).

Cele două exemple sunt stocastice: trafic exponențial, umbrire cu σ = 3,57 dB, iar `n100` are și poziții
aleatoare. Fiecare repetare e deci altă realizare. Pentru verificarea identității ajunge una, pentru că
același cod cu aceeași sămânță dă aceleași numere. Cu `REPETARI=0..4` se acoperă alte succesiuni de
evenimente.

Ce trebuie să iasă:
- **baza față de aflora0:** „IDENTIC”. Altfel ramura schimbă comportamentul cu valorile implicite și
  trebuie găsit commit-ul vinovat.
- **aflora față de aflora0:** diferențe, venite din:
  - ciclul de lucru pe ED, care rărește cadrele;
  - ferestrele RX scurte și răspunsul la 1,002 s, care schimbă recepția downlink-urilor;
  - formula Semtech, care schimbă timpul în aer.

## Articolul 1 pe straturi

Variantele:

| Variantă | Cod | Presete | Referința pierderii pe drum |
|---|---|---|---|
| `flora132` | FLoRa 1.3.2 (`v1.3.2`) | – | `d0` = 1468,503548 m |
| `aflora_original` | AFLoRa v0.9 original (FLoRa 0.8, INET 3.6, OMNeT++ 5) | – | `d0` = 1468,503548 m |
| `flora132_aflora` | ramura la `61bf7f9` (straturile 1 și 2) | `aflora.ini` | `d0` = 1468,503548 m |
| `flora132_aflora_noi` | ramura (straturile 1, 2 și 3) | `aflora.ini`, `ours.ini` | `d0` = 100 m, `PL_d0_db` = 103,139 dB |

**Pierderea pe drum.** FLoRa și AFLoRa au 127,41 dB scriși în cod la distanța de referință `d0`. Cu
`d0` = 100 · 10^((127,41 − 103,139) / 20,8) = 1468,503548 m, aceeași formulă dă 103,139 dB la 100 m.
E deci exact funcția din articol, PL(d) = 103,139 + 20,8 · log10(d / 100 m): diferența maximă în grilă
e 3·10⁻⁹ dB. Cea mai mică distanță până la un prag (sensibilitate sau prag de captură) e 0,0004 dB, la
20 km, SF12, 14 dBm. Așa că rotunjirea nu poate schimba nicio decizie.

**Determinism.** Toate cele trei scenarii sunt deterministe: σ = 0, poziții fixe, emisii la momente
fixe. Ajunge deci o rulare pe configurație: BASE 2028, COLLISION 14, CAPTURE 294, adică 2336 pe
variantă. Rulările sunt mici (1–2 ED-uri, 9 pachete); `opp_runall` le grupează câte `BATCH` (40) pe
proces, pe `JOBS` (8) procese.

**Ini-ul fiecărei rulări.** E `scenariu.ini`, scris în folderul de rezultate. La sfârșit include,
neschimbat, ini-ul scenariului din articolul 1, cel pe care îl indică și
`scenarios/phy_prevalidation/` din repo. Înaintea lui pune doar ce ține de variantă. OMNeT++ (5.6 și
6.2) ia prima intrare care se potrivește, inclusiv la cheile simple ca `network`. Intrările de deasupra
au deci prioritate:
- fișierele de ieșire, în folderul rulării. Ini-ul articolului scrie în `../results/`, adică peste
  rezultatele vechi ale articolului din `rezultate/flora/results/`;
- `cmdenv-express-mode = true`, fără jurnalul `trace` al articolului (aceleași rezultate, rulare mult
  mai rapidă);
- `cmdenv-output-file`: ieșirea fiecărei rulări, cu erorile ei, în folderul rulării (`*.out`).
  `opp_runall` pornește redirectarea ieșirii, iar ini-ul articolului ar trimite-o în `logs/` din folderul
  lui. Când un scenariu cade, runner-ul scrie în jurnal prima eroare găsită;
- referința pierderii pe drum, unde varianta nu are parametrul `PL_d0_db`;
- fișierele XML ale variantei (ini-ul articolului le ia din `omnet/flora/simulations/`; conținutul e
  același);
- vectorii: ai aplicațiilor, SF/TP din MAC-ul ED și urmele `trace_*`;
- presetele variantei;
- la AFLoRa original, `articol1/retea_inet3.ini`.

Restul vine din articol. Intrările articolului fără parametru în variantă rămân fără efect:
- parametrii ADRopt/FEC, toți opriți în articol, pe care codul de pe ramură nu îi are încă;
- `PL_d0_db` la FLoRa 1.3.2 și AFLoRa;
- numele din INET 4 la AFLoRa original.

```bash
bash ~/dev/scripturi/tools/flora_straturi/ruleaza_articol1.sh DRY_RUN=1    # scrie doar scenariu.ini
bash ~/dev/scripturi/tools/flora_straturi/ruleaza_articol1.sh
bash ~/dev/scripturi/tools/flora_straturi/ruleaza_articol1.sh VARIANTE=aflora_original SCENARII=collision
bash ~/dev/scripturi/tools/flora_straturi/analizeaza_articol1.sh
```

Variabile pentru `ruleaza_articol1.sh`:
- `VARIANTE`, `SCENARII`, `JOBS`, `BATCH`;
- `REIA=1` sare peste scenariile complete. O rulare e completă dacă fiecare ED are `sentPackets` = 9:
  o rulare oprită scrie și ea un `.sca`, dar cu mai puține pachete;
- `DOAR_COMPILARE=1` compilează variantele și iese;
- `REF_BAZA`, `REF_AFLORA`, `REF_STRAT`.

**Compilarea.** La fiecare pornire, runner-ul compilează întâi fiecare variantă cerută și scrie
jurnalul în `rezultate/flora/articol1_straturi/compilare_<variantă>.log`. Nu trebuie compilat separat.
- Variantele FLoRa 1.3.2 sunt worktree-uri ale ramurii: întâi checkout la commit-ul variantei, apoi
  `make MODE=release` cu OMNeT++ 6.2 și INET 4.6.
- AFLoRa original: `make MODE=release` cu OMNeT++ 5.6.2 și INET 3.6.8.

| Variantă | Codul | Biblioteca încărcată | INET, OMNeT++ |
|---|---|---|---|
| `flora132` | `~/dev/omnet/flora132_validare/baza` (`454633f`, eticheta `v1.3.2`) | `…/baza/src/libflora.so` | `~/dev/omnet/inet4.6`, `~/tools/omnetpp-6.2.0` |
| `flora132_aflora` | `~/dev/omnet/flora132_validare/aflora` (`61bf7f9`) | `…/aflora/src/libflora.so` | la fel |
| `flora132_aflora_noi` | `~/dev/omnet/flora132_validare/strat` (vârful ramurii, acum `ccd8ff0`) | `…/strat/src/libflora.so` | la fel |
| `aflora_original` | `~/dev/omnet/aflora_original` (`9b1a049`) | `…/aflora_original/src/libflora.so` | `~/dev/omnet/inet3.6`, `~/tools/omnetpp-5.6.2` |
| (FLoRa din articol) | `~/dev/omnet/flora` (fork-ul vechi, pe FLoRa 1.1.0) | `…/flora/src/libflora.so` | `~/dev/omnet/inet4.4`, `~/tools/omnetpp-6.2.0` |

Copia de lucru a ramurii (cu `git log`, unde se fac modificările) e `~/dev/omnet/flora132`. Cele trei
worktree-uri sunt checkout-uri ale ei. `baza` și `strat` sunt comune cu validarea, deci nu rulați cele
două scripturi în același timp.

Rezultatele:
- rulările: `~/dev/rezultate/flora/articol1_straturi/<variantă>/<scenariu>/` (`.sca`, `.vec`,
  `scenariu.ini`, `rulare.log`, `json/`);
- analizele: `~/dev/rezultate/analize/flora_straturi/articol1/<variantă>/<scenariu>/LogDistance/`
  (`detailed.csv`, figuri, raport), cu aceleași definiții ca în articol;
- comparația: `~/dev/rezultate/analize/flora_straturi/articol1/comparatie/`:
  - `comparatie.txt`;
  - `celule_<scenariu>.csv`;
  - `rezultate_{collision,capture}.png`: ponderea rezultatelor, pe surse;
  - `base_der.png`: DER-ul fiecărei surse pe distanță × SF; în titlu, câte celule diferă de ns-3;
  - `collision_scara.png`: rezultatul COLLISION pe ΔRSSI, pe surse.

Comparația pune alături, celulă cu celulă:
- ns-3 și FLoRa din articol (vechiul nostru fork, rulările din 2026-07-20);
- fiecare variantă.

Apoi numără celulele diferite pe perechi:
- straturi vecine (efectul AFLoRa, efectul corecțiilor noastre);
- AFLoRa original față de portarea lui;
- fork-ul vechi față de baza nouă;
- fiecare sursă față de ns-3.

**AFLoRa original** e instalat din 2026-10-15. Folosește FLoRa 0.8 cu API-ul INET 3 (`RadioFrame`,
`UDPSocket`, semnale cu `long`), deci are nevoie de alt lanț de unelte:
- OMNeT++ 5.6.2 în `~/tools/omnetpp-5.6.2`, compilat fără Qtenv și OSG;
- INET 3.6.8 în `~/dev/omnet/inet3.6`, cu caracteristicile implicite;
- AFLoRa v0.9 (commit `9b1a049`), copiat neschimbat în `~/dev/omnet/aflora_original`. Sursa
  neatinsă rămâne în `/home/andrei/original/AFLoRa`.

Câteva detalii:
- Arhivele și sumele lor SHA256 sunt în `~/dev/omnet/_descarcare_aflora/`. GitHub nu publică sume de
  control pentru aceste versiuni.
- AFLoRa se compila ca executabil (`src/flora`). Aici e compilat ca bibliotecă (`src/libflora.so`), ca
  să ruleze cu aceeași comandă `opp_run -l` ca restul variantelor. Codul e același.
- `opp_runall` din OMNeT++ 5.6.2 cere comanda `python`, care lipsește pe Ubuntu 22.04. Runner-ul îl
  pornește cu `python3`.

Runner-ul îl recompilează la fiecare pornire, ca pe celelalte variante.

`retea_inet3.ini` și cheile scenariilor sunt verificate pe NED-urile AFLoRa și pe ini-ul lui de exemplu
(`simulations/loRaNetworkTest.ini`). Prima verificare reală e însă prima rulare. Variabilele
`AFLORA_DIR`, `AFLORA_LIB`, `INET3_DIR` și `OMNETPP5_ROOT` schimbă căile.

Ce ține de AFLoRa însuși, nu de noi:
- ciclul de lucru pe ED e mereu pornit;
- timpul în aer e calculat din 20 B ficși, cu formula Semtech;
- serverul nu scrie scalarii `numReceivedFromNode`: analiza numără pachetele pe ED din vectorii
  serverului (`Received Sequence number`) și ia momentele de emisie din MAC (`SF node count`).

## ADR într-un scenariu simplu

```bash
bash ~/dev/scripturi/tools/flora_straturi/ruleaza_adr.sh
```

`CONFIGURATII=Aproape` rulează doar o configurație, `VARIANTE=...` doar unele variante, iar `DRY_RUN=1`
scrie doar ini-urile. O rulare durează câteva secunde. Analiza
(`python3 -m lora_analysis adr_straturi`) scrie în `adr_straturi/analiza/`:
- `adr_sf_tp_aproape.png` și `adr_sf_tp_departe.png`: SF-ul, puterea și livrarea fiecărui ED în timp;
- `adr_rezumat.txt`: schimbările, starea finală, SNR-ul serverului față de RSSI pe SF, prima comandă a
  regulii și dacă ED-ul se mai aude după ea.

Ce a ieșit la prima rulare (2026-10-15):
- **ADR acționează în toate variantele**: prima comandă vine la al 20-lea cadru (minutul 67–69).
- **Aproape**: toate ED-urile trec de la SF12 / 14 dBm la SF7 / 2 dBm, cu livrare 100 % în toate
  variantele.
- **Departe**: variantele FLoRa 1.x (1.3.2, + AFLoRa, + corecțiile noastre) dau rezultate identice între
  ele.
  - Peste 1 km, serverul comandă un SF prea mic: ED-ul ajunge sub sensibilitatea noului SF și nu se mai
    aude.
  - ED-ul își crește singur SF-ul după 96 de cadre fără comandă. Livrarea scade la 56 % (2 și 4 km),
    78 % (8 km) și 19 % (16 km, oscilează între SF10 și SF11).
  - AFLoRa original livrează 100 % la toate distanțele (SF7, SF7, SF8, SF11, SF12).
- **Cauza.** În FLoRa 1.x zgomotul de fond al porții este chiar sensibilitatea SF-ului.
  - `LoRaAnalogModel::getBackgroundNoisePower` folosește tabelul SF7 −124 … SF12 −137 dBm.
  - SNR-ul serverului devine astfel RSSI − sensibilitatea, iar regula ADR mai scade o dată SNR-ul cerut
    de SF.
  - În AFLoRa original același tabel există în cod, dar poarta ajunge la valoarea implicită: SNR = RSSI
    + 126,5 dB la orice SF. De ce nu se aplică tabelul acolo nu e încă verificat.

Worktree-urile se pot șterge după folosire:

```bash
git -C ~/dev/omnet/flora132 worktree remove ~/dev/omnet/flora132_validare/baza
```

(și la fel pentru `aflora` și `strat`).
