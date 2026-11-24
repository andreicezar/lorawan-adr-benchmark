#!/usr/bin/env bash
# Baleiajul SNR RESTRANS in FLoRa (zona pragului DER < 0,01, o singura metoda, numai cu FEC), cu
# cadenta curenta a codului. Genereaza examples/redus_snr_prag[_adrttn].ini
# (~/dev/scripturi/ned_topology/gen_snr_prag_ini.py) si il ruleaza direct cu opp_run, JOBS in paralel.
# Iesiri: simulations/redus/snr_prag/ (ADRopt) sau simulations/redus/snr_prag_adrttn/.
#
# Folosire (din simulations/):
#   JOBS=12 bash ruleaza_redus_snr_prag.sh 2>&1 | tee -a redus/snr_prag.log            ADRopt (2026-10-01)
#   METODA=adrttn JOBS=6 bash ruleaza_redus_snr_prag.sh 2>&1 | tee -a redus/snr_prag_adrttn.log   P4
#   UE=1 ...        limita UE de 1% (dispozitiv si, la ADRopt, cautarea) -> redus/snr_prag[_adrttn]_ue/
#   FARA_FEC=1 ...  fara codare, -30..+10 dB, o poarta (Tabelul I) -> redus/snr_fara_fec[_adrttn][_ue]/
#   DRY_RUN=1 ...   numara rularile si iese
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")"               # simulations/
SIM=$PWD
JOBS=${JOBS:-12}
METODA=${METODA:-adropt}
case "$METODA" in
  adropt) SUF="" ;;
  adrttn) SUF="_adrttn" ;;
  *) echo "METODA trebuie sa fie adropt sau adrttn" >&2; exit 1 ;;
esac
GEN_UE=()
[[ "${UE:-0}" == "1" ]] && { SUF="${SUF}_ue"; GEN_UE=(--ue); }
# FARA_FEC=1 (2026-10-05): fara codare, -30..+10 dB, o poarta -> redus/snr_fara_fec[_adrttn][_ue]/
BAZA=snr_prag
[[ "${FARA_FEC:-0}" == "1" ]] && { BAZA=snr_fara_fec; GEN_UE+=(--fara-fec); }
OUT=$SIM/redus/$BAZA$SUF
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
FLORA_SRC=/home/andrei/dev/omnet/flora/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
INI=redus_$BAZA$SUF.ini
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
python3 /home/andrei/dev/scripturi/ned_topology/gen_snr_prag_ini.py --metoda "$METODA" "${GEN_UE[@]}" || exit 1
mkdir -p "$OUT/logs"
cd examples
runs=$(opp_run -s -u Cmdenv -c General -f "$INI" -n "$NED_PATH" -q runnumbers 2>/dev/null | tr -cs '0-9' ' ')
[[ -z "${runs// /}" ]] && { log "EROARE: nu pot citi rularile din $INI"; exit 1; }
TOTAL=$(wc -w <<< "$runs")
log "$TOTAL rulari din $INI, $JOBS in paralel -> redus/$BAZA$SUF/"
[[ "${DRY_RUN:-0}" == "1" ]] && exit 0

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
CRON_DIR=$(realpath -m "$OUT")   # cronometru: duratele langa rezultate
tr ' ' '\n' <<< "$runs" | grep -v '^$' | parallel --joblog "$(cron_joblog ruleaza_redus_snr_prag)" -j "$JOBS" --no-notice run_one {}

cd "$SIM"
got=$(ls "$OUT"/*.sca 2>/dev/null | wc -l)
if (( got == TOTAL )); then log "gata: $got fisiere .sca in redus/$BAZA$SUF/"; else log "ATENTIE: $got din $TOTAL fisiere .sca; vezi redus/$BAZA$SUF/logs/"; fi
