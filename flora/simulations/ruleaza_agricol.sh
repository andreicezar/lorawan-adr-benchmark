#!/usr/bin/env bash
# Scenariul agricol din Yascaribay et al., Agriculture 12(6):786, 2022 (5 x 5 km, 100-1000 ED, 1 sau 2 GW):
# rularile FLoRa fara ADR si cu ADR (cel din articol: ADR-ul FLoRa; si ADR-TTN), ca sa reproducem curbele
# articolului inainte de ADRopt.
# Ini-urile: scripturi/ned_topology/gen_agricol_inis.py (rulat aici, la fiecare pornire); biblioteca din
# ~/dev/omnet/flora_fec128/src (cea a campaniei); iesirile in ~/dev/rezultate/flora/agricol/<etapa>/;
# analiza: cd ~/dev/scripturi && python3 -m lora_analysis agricol --etapa <etapa>
#
# Etape (ETAPA=...; implicit calibrare):
#   calibrare  5 brate fara ADR (hata / oulu0 / oulu78 cu 1 GW; hata cu 2 GW alaturate / simetrice)
#              x N = 100, 500 = 10 rulari (masurat 2026-10-15: 4 min 51 s; o rulare: 13 s / 4,3 min)
#   proba      bratele validarii numai cu N = 100 = 12 rulari (sub un minut), cu vectorii SF / TP / NbTrans:
#              verificarea ADR-ului inaintea validarii (lora_analysis agricol --etapa proba)
#   diag       oulu0 si hata, 1 GW, ADR standard, N = 100, 500 si 1000 = 6 rulari (masurat 41 min; NS=100:
#              13 s), cu biblioteca de diagnostic ~/dev/omnet/flora_diag/src: ce se intampla cu fiecare
#              comanda adresata unui ED si ce semnal ii ia locul (D9), uplink-urile ajunse la GW cat emite (D5)
#              (lora_analysis downlink_diag); acelasi model ca flora_fec128, plus scalarii diag_*
#   validare   12 brate (rural cu 1 GW si cu 2 GW, ideal cu 1 GW; fara ADR / ADR FLoRa max / ADR FLoRa avg /
#              ADR-TTN) x N = 100 ... 1000 = 120 de rulari (masurat 2026-10-16: 60 de rulari in 1 h 25 min;
#              cu REIA=1 raman doar cele noi); intai cele cu N <= 500 (JOBS), apoi cele mari (JOBS_MARI); in
#              fiecare grup, N descrescator
#   pristin    rural 1 GW / 2 GW, ideal 1 GW, fara ADR / ADR FLoRa max / avg, N = 100, 500, 1000 = 27 de
#              rulari pe FLoRa 1.3.2 NESCHIMBAT (omnet/flora132_validare/baza, INET 4.6): referinta pentru
#              ADR-ul articolului implementat in fork (adrMethod "flora")
#   articol    scenariul articolului cat se poate de identic (2026-10-17): rural 1 GW / 2 GW, ideal 1 GW, fara
#              ADR / ADR FLoRa max / avg (avg = cel din ini-ul de la care au pornit autorii), N = 100 ... 1000,
#              5 repetitii (ca in articol) = 450 de rulari, ~7 h (din validare: 113 s pe rulare cu N <= 500,
#              604 s peste); la N = 100 ED-urile
#              stau pe grila din Fig. 9. Proba: NS=100 (45 de rulari, ~2 min), care ramane si in campanie
#              (apoi REIA=1). Dupa ea, ns-3: scratch/adropt/run_agricol.sh ETAPA=articol (cere campurile FLoRa)
#   exemple    ini-urile de exemplu ale FLoRa 1.0.0 incluse neschimbate (n100-gw1 la N = 100, n1000-gw1 si
#              n1000-gw2 la N = 1000; pozitiile, SF / TP si GW-urile lor), cu umbrirea lor (sigma 3,57) si fara
#              (sigma 0), fara ADR / ADR FLoRa max / avg, 5 repetitii = 90 de rulari (30 cu N = 100), ~2-4 h.
#              Proba: NS=100. Ini-urile: scripturi/ned_topology/gen_agricol_inis.py (scrie_exemple)
#   O rulare pe brat si N = un camp (pozitiile ED, SF / TP initiale), acelasi pentru toate bratele;
#   GEN_ARGS=--repetitii,5 da 5 campuri (de 5 ori mai mult) in celelalte etape; articol are mereu 5.
#
# Variabile:
#   JOBS       procese in paralel pentru N <= 500 (implicit 10)
#   JOBS_MARI  procese in paralel pentru N > 500 (implicit 6)
#   GEN_ARGS   optiunile generatorului, alese dupa calibrare, cu virgule in loc de spatii:
#              de ex. GEN_ARGS=--ideal,oulu78,--gw2,gw2s
#   NS         numai rularile cu aceste N, cu virgule (de ex. NS=100: proba de cateva secunde)
#   REIA=1     sare peste rularile terminate (jurnalul are "Calling finish()" si nu are
#              "SIGINT or SIGTERM received": o rulare oprita isi scrie totusi rezultatele partiale)
#   DRY_RUN=1  scrie ini-urile, numara rularile pe ini si iese
# Variabilele se dau ca argumente NUME=valoare (merge si din PowerShell) sau din mediu.
#
# Folosire (si din PowerShell):
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=calibrare DRY_RUN=1
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=calibrare
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=proba
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=diag NS=100           # proba diag
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=diag
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=validare REIA=1      # continua ce a ramas
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=pristin NS=100        # proba pe FLoRa 1.3.2
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=articol NS=100        # proba scenariului identic
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=articol REIA=1        # campania
#   bash ~/dev/omnet/flora/simulations/ruleaza_agricol.sh ETAPA=exemple NS=100        # proba exemplelor FLoRa
# Fiecare rulare are jurnalul ei in rezultate/flora/agricol/<etapa>/logs/; durata etapei si a fiecarei
# rulari: <etapa>/durate.tsv si joblog_*.tsv (cronometru.sh).
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
[[ -n ${GEN_ARGS:-} ]] && GEN_ARGS=${GEN_ARGS//,/ }
SIM=/home/andrei/dev/omnet/flora/simulations
FLORA_SRC=/home/andrei/dev/omnet/flora_fec128/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
REZ=/home/andrei/dev/rezultate/flora/agricol
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
ETAPA=${ETAPA:-calibrare}
JOBS=${JOBS:-10}; JOBS_MARI=${JOBS_MARI:-6}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$ETAPA" in calibrare|proba|diag|validare|pristin|articol|exemple) ;;
  *) log "EROARE: ETAPA=$ETAPA (calibrare, proba, diag, validare, pristin, articol sau exemple)"; exit 1 ;; esac
INI_DIR=$SIM/examples   # ini-urile generate
RUN_DIR=$SIM/examples   # folderul din care porneste opp_run (NED_PATH relativ la el)
if [[ "$ETAPA" == "diag" ]]; then   # biblioteca cu contoarele D9 (omnet/flora_diag/README.txt)
  FLORA_SRC=/home/andrei/dev/omnet/flora_diag/src
  NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
elif [[ "$ETAPA" == "pristin" ]]; then   # FLoRa 1.3.2 neschimbat (stratul de baza din flora132), INET 4.6
  RUN_DIR=/home/andrei/dev/omnet/flora132_validare/baza/simulations
  FLORA_SRC=/home/andrei/dev/omnet/flora132_validare/baza/src
  INET_SRC=/home/andrei/dev/omnet/inet4.6/src
  NED_PATH="$RUN_DIR:$FLORA_SRC:$INET_SRC"
  export LD_LIBRARY_PATH=$INET_SRC:$LD_LIBRARY_PATH
fi
command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
[[ -f "$FLORA_SRC/libflora.so" ]] || { log "EROARE: lipseste $FLORA_SRC/libflora.so (cd $FLORA_SRC && make MODE=release -j12)"; exit 1; }
for f in LoRa/NetworkServerApp.cc LoRa/LoRaMac.cc LoRa/LoRaGWMac.cc LoRa/LoRaRadio.cc LoRa/LoRaGWRadio.cc LoRaApp/SimpleLoRaApp.cc; do
  [[ "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/$f" ]] || { log "EROARE: $f e mai nou decat libflora.so; reconstruiti biblioteca"; exit 1; }
done

# shellcheck disable=SC2086
python3 /home/andrei/dev/scripturi/ned_topology/gen_agricol_inis.py ${GEN_ARGS:-} || exit 1
mapfile -t INIS < <(grep -v '^$' "$SIM/examples/agricol_$ETAPA.lista")

# o rulare: iesirile sunt cele din ini (rezultate/flora/agricol/<etapa>/), jurnalul in logs/
run_one() {
  local ini=$1 r=$2 lf
  lf="$REZ/$ETAPA/logs/${ini%.ini}-run$r.log"
  if [[ "${REIA:-0}" == "1" ]] && grep -qs "Calling finish()" "$lf" && ! grep -qs "SIGINT or SIGTERM received" "$lf"; then
    return 0
  fi
  for attempt in 1 2; do
    if opp_run -u Cmdenv -c General -r "$r" -f "$INI_DIR/$ini" -n "$NED_PATH" \
         -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" > "$lf" 2>&1; then
      echo "[$(date '+%H:%M:%S')] ok   $ini run $r"
      return 0
    fi
  done
  echo "[$(date '+%H:%M:%S')] ESEC $ini run $r (jurnal: $lf)"
}
export -f run_one
export SIM FLORA_SRC INET_SRC NED_PATH REZ ETAPA REIA INI_DIR

mkdir -p "$REZ/$ETAPA/logs"
CRON_DIR=$REZ/$ETAPA    # durata etapei si a fiecarei rulari (joblog_*.tsv) langa rezultate
cd "$RUN_DIR" || exit 1
mici=$(mktemp); mari=$(mktemp)
cron_la_iesire 'rm -f "$mici" "$mari"'
for ini in "${INIS[@]}"; do
  [[ -f "$INI_DIR/$ini" ]] || { log "EROARE: lipseste examples/$ini"; exit 1; }
  # "Run 12: $N=300, $repetition=2" -> "<ini> 12 300", in lista rularilor mici (N <= 500) sau mari
  opp_run -s -u Cmdenv -c General -f "$INI_DIR/$ini" -n "$NED_PATH" -q runs 2>/dev/null \
    | sed -nE 's/^Run ([0-9]+):.*[$]N=([0-9]+).*/\1 \2/p' | sed "s|^|$ini |" > "$mici.tmp"
  [[ -s "$mici.tmp" ]] || { log "EROARE: opp_run -q runs nu da nicio rulare pentru $ini"; rm -f "$mici.tmp"; exit 1; }
  awk '$3 <= 500' "$mici.tmp" >> "$mici"
  awk '$3 > 500' "$mici.tmp" >> "$mari"
  rm -f "$mici.tmp"
done
sort -k3,3nr -o "$mici" "$mici"
sort -k3,3nr -o "$mari" "$mari"
if [[ -n ${NS:-} ]]; then   # numai rularile cu N din lista (proba: NS=100)
  for f in "$mici" "$mari"; do
    awk -v ns="$NS" 'BEGIN { n = split(ns, a, ","); for (i = 1; i <= n; i++) k[a[i]] = 1 } ($3 in k)' "$f" > "$f.ns" \
      && mv "$f.ns" "$f"
  done
fi

log "agricol $ETAPA: $(wc -l < "$mici") rulari cu N <= 500 ($JOBS in paralel), $(wc -l < "$mari") cu N > 500" \
    "($JOBS_MARI in paralel), REIA=${REIA:-0}${NS:+, NS=$NS}"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  cat "$mici" "$mari" | awk '{print $1, "N=" $3}' | sort | uniq -c
  exit 0
fi
[[ -s "$mici" ]] && parallel -j "$JOBS" --no-notice --joblog "$(cron_joblog mici)" --colsep ' ' \
  run_one {1} {2} :::: "$mici"
[[ -s "$mari" ]] && parallel -j "$JOBS_MARI" --no-notice --joblog "$(cron_joblog mari)" --colsep ' ' \
  run_one {1} {2} :::: "$mari"
log "terminat (rularile esuate apar mai sus cu ESEC)"
if [[ "$ETAPA" == "diag" ]]; then
  log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis downlink_diag\""
else
  log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis agricol --etapa $ETAPA\""
fi
