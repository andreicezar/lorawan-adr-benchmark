#!/usr/bin/env bash
# Scenariul de 4 km in FLoRa (P6, 2026-10-05), in conditiile campaniei finale: o poarta,
# 1 / 10 / 50 / 100 / 200 de dispozitive la 4 km, Rayleigh + umbrire, ADRopt si standard cu FEC,
# limita UE de 1%. Genereaza examples/redus_ned4km_ue.ini (~/dev/scripturi/ned_topology/gen_ned4km_ue_ini.py)
# si il ruleaza direct cu opp_run, JOBS in paralel. Iesiri: simulations/redus/ned4km_ue/.
#
# Folosire (din simulations/):
#   JOBS=9 bash ruleaza_redus_ned4km.sh 2>&1 | tee -a redus/ned4km_ue.log
#   DRY_RUN=1 ...   numara rularile si iese
#   REIA=1 ...      numai rularile fara .sca
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")"               # simulations/
SIM=$PWD
JOBS=${JOBS:-9}
OUT=$SIM/redus/ned4km_ue
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
FLORA_SRC=/home/andrei/dev/omnet/flora/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
INI=redus_ned4km_ue.ini
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
python3 /home/andrei/dev/scripturi/ned_topology/gen_ned4km_ue_ini.py || exit 1
mkdir -p "$OUT/logs"
cd examples
runs=$(opp_run -s -u Cmdenv -c General -f "$INI" -n "$NED_PATH" -q runnumbers 2>/dev/null | tr -cs '0-9' ' ')
[[ -z "${runs// /}" ]] && { log "EROARE: nu pot citi rularile din $INI"; exit 1; }
if [[ "${REIA:-0}" == "1" ]]; then
  # o rulare e terminata daca jurnalul ei a fost sters (se sterge numai la succes)
  keep=""
  for r in $runs; do [[ -f "$OUT/logs/run$r.log" ]] && keep="$keep $r"; done
  runs=$keep
fi
TOTAL=$(wc -w <<< "$runs")
log "$TOTAL rulari din $INI, $JOBS in paralel -> redus/ned4km_ue/"
[[ "${DRY_RUN:-0}" == "1" ]] && exit 0
(( TOTAL == 0 )) && { log "nimic de rulat"; exit 0; }

run_one() {
  local r=$1
  local lf="$OUT/logs/run$r.log"
  for attempt in 1 2; do
    if opp_run -u Cmdenv -c General -r "$r" -f "$INI" -n "$NED_PATH" \
         -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" > "$lf" 2>&1; then
      rm -f "$lf"
      echo "[$(date '+%H:%M:%S')] ok   run $r"
      return 0
    fi
  done
  echo "[$(date '+%H:%M:%S')] ESEC run $r (jurnal: $lf)"
}
export -f run_one
export OUT NED_PATH FLORA_SRC INET_SRC INI
# jurnalele se creeaza dinainte: REIA recunoaste dupa ele rularile neterminate
for r in $runs; do : > "$OUT/logs/run$r.log"; done
CRON_DIR=$(realpath -m "$OUT")   # cronometru: duratele langa rezultate
tr ' ' '\n' <<< "$runs" | grep -v '^$' | parallel --joblog "$(cron_joblog ruleaza_redus_ned4km)" -j "$JOBS" --no-notice run_one {}

cd "$SIM"
got=$(ls "$OUT"/*.sca 2>/dev/null | wc -l)
left=$(ls "$OUT"/logs/run*.log 2>/dev/null | wc -l)
if (( left == 0 )); then log "gata: $got fisiere .sca in redus/ned4km_ue/"; else log "ATENTIE: $left rulari neterminate; vezi redus/ned4km_ue/logs/"; fi
