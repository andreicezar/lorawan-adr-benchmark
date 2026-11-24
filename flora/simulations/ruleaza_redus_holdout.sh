#!/usr/bin/env bash
# P3 (2026-10-01): topologia de verificare (holdout: 500 de dispozitive, disc de 2 km) in FLoRa,
# cu cadenta noua si corectiile INGHETATE (eta = 8 din P1, t = 0,05). Brate: standard, ADRopt,
# + eta 8, + eta 8 + t 0,05; fara FEC si cu FEC; 3 repetitii = 24 de rulari.
# Ini-urile: ~/dev/scripturi/ned_topology/gen_holdout_nou_inis.py. Iesiri: simulations/redus/holdout_nou/.
# Ciclul de functionare al dispozitivelor e activ in aceste ini-uri, deci la sfarsit se verifica
# repetitiile NbTrans (python3 -m lora_analysis repetitii), ca dupa reparatia din 2026-09-28.
#
# Folosire (din simulations/):
#   JOBS=6 bash ruleaza_redus_holdout.sh 2>&1 | tee -a redus/holdout_nou.log
#   DRY_RUN=1 ...   numara rularile si iese
#   REIA=1 ...      numai rularile neterminate (jurnalul lor nu are "Calling finish()"), ca in
#                   ruleaza.sh; NUMAI dupa ce rularea principala s-a oprit
#   SET=dc ...      P5 (2026-10-02): bratele ADRopt cu limita ciclului de 1% in cautare
#                   (adrOptDutyCycleBudget = 3s): stock_dc, eta8_dc, eta8_t0.05_dc; 18 rulari,
#                   in acelasi folder (etichete diferite)
#   SET=putere ...  (2026-10-05) controlul de putere cu regula articolului, peste eta 8 + t 0,05 cu
#                   limita: eta8_t0.05_pow_dc (fara garda), eta8_t0.05_powguard_dc (garda r = 0,3);
#                   12 rulari, in acelasi folder
#   JOBS            poate fi si un fisier cu numarul de procese: GNU parallel il reciteste dupa
#                   fiecare rulare terminata (asa il schimba tools/ruleaza_putere_permax.sh)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")"               # simulations/
SIM=$PWD
JOBS=${JOBS:-6}
SET=${SET:-p3}
case "$SET" in
  p3) LISTA=holdout_nou.lista; SUF="" ;;
  dc) LISTA=holdout_nou_dc.lista; SUF="_dc" ;;
  putere) LISTA=holdout_nou_putere.lista; SUF="_putere" ;;
  *) echo "SET trebuie sa fie p3, dc sau putere" >&2; exit 1 ;;
esac
OUT=$SIM/redus/holdout_nou
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
FLORA_SRC=/home/andrei/dev/omnet/flora/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
grep -q "Until 2026-09-28 the" "$FLORA_SRC/LoRa/LoRaMac.cc" \
  || { log "EROARE: LoRaMac.cc nu contine reparatia NbTrans x ciclu de functionare"; exit 1; }
[[ "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/LoRa/LoRaMac.cc" ]] \
  || { log "EROARE: libflora.so e mai veche decat LoRaMac.cc — compileaza intai"; exit 1; }
if [[ "$SET" == "dc" ]]; then
  grep -q "adrOptDutyCycleBudget" "$FLORA_SRC/LoRa/NetworkServerApp.ned" \
    || { log "EROARE: NetworkServerApp.ned nu are adrOptDutyCycleBudget"; exit 1; }
  [[ "${DRY_RUN:-0}" == "1" || "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/LoRa/NetworkServerApp.cc" ]] \
    || { log "EROARE: libflora.so e mai veche decat NetworkServerApp.cc — compileaza intai"; exit 1; }
fi
if [[ "$SET" == "putere" ]]; then
  grep -q "adrOptTxPowerPaperRule" "$FLORA_SRC/LoRa/NetworkServerApp.ned" \
    || { log "EROARE: NetworkServerApp.ned nu are adrOptTxPowerPaperRule"; exit 1; }
  [[ "${DRY_RUN:-0}" == "1" || "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/LoRa/NetworkServerApp.cc" ]] \
    || { log "EROARE: libflora.so e mai veche decat NetworkServerApp.cc — compileaza intai"; exit 1; }
fi
python3 /home/andrei/dev/scripturi/ned_topology/gen_holdout_nou_inis.py --set "$SET" || exit 1
mkdir -p "$OUT/logs"

JOBLIST=$OUT/rulari$SUF.txt
[[ "${REIA:-0}" == "1" ]] && JOBLIST=$OUT/rulari${SUF}_reia.txt
: > "$JOBLIST"
cd examples
mapfile -t INIS < "$LISTA"
for ini in "${INIS[@]}"; do
  [[ -z "$ini" ]] && continue
  runs=$(opp_run -s -u Cmdenv -c General -f "$ini" -n "$NED_PATH" -q runnumbers 2>/dev/null | tr -cs '0-9' ' ')
  [[ -z "${runs// /}" ]] && { log "EROARE: nu pot citi rularile din $ini"; exit 1; }
  for r in $runs; do echo "$ini $r" >> "$JOBLIST"; done
done
if [[ "${REIA:-0}" == "1" ]]; then
  while read -r ini r; do
    grep -qs "Calling finish()" "$OUT/logs/${ini%.ini}-run$r.log" || echo "$ini $r"
  done < "$JOBLIST" > "$JOBLIST.tmp"
  mv "$JOBLIST.tmp" "$JOBLIST"
  log "REIA: raman $(wc -l < "$JOBLIST") rulari neterminate"
fi
TOTAL=$(wc -l < "$JOBLIST")
log "$TOTAL rulari din ${#INIS[@]} ini-uri (set $SET), $JOBS in paralel -> redus/holdout_nou/"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  cut -d' ' -f1 "$JOBLIST" | sort | uniq -c
  exit 0
fi

MARK=$OUT/.start$SUF
touch "$MARK"
run_one() {
  local ini=$1 r=$2
  local lf="$OUT/logs/${ini%.ini}-run$r.log"
  for attempt in 1 2; do
    if opp_run -u Cmdenv -c General -r "$r" -f "$ini" -n "$NED_PATH" \
         -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" > "$lf" 2>&1; then
      echo "[$(date '+%H:%M:%S')] ok   $ini run $r"
      return 0
    fi
  done
  echo "[$(date '+%H:%M:%S')] ESEC $ini run $r (jurnal: $lf)"
}
export -f run_one
export OUT NED_PATH FLORA_SRC INET_SRC
CRON_DIR=$(realpath -m "$OUT")   # cronometru: duratele langa rezultate
parallel --joblog "$(cron_joblog ruleaza_redus_holdout)" -j "$JOBS" --no-notice --colsep ' ' run_one {1} {2} :::: "$JOBLIST"

cd "$SIM"
got=$(find "$OUT" -maxdepth 1 -name '*.sca' -newer "$MARK" | wc -l)
if (( got == TOTAL )); then log "gata: $got fisiere .sca noi in redus/holdout_nou/"; else log "ATENTIE: $got din $TOTAL fisiere .sca noi; vezi redus/holdout_nou/logs/"; fi
log "verificare repetitii NbTrans -> redus/holdout_nou/repetitii.txt"
python3 -m lora_analysis repetitii redus/holdout_nou > redus/holdout_nou/repetitii.txt 2>&1
cat redus/holdout_nou/repetitii.txt
