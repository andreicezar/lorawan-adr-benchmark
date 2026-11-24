#!/usr/bin/env bash
# Celula densa REDUSA in FLoRa: aceleasi scenarii ca adropt_dense1k*, cu N dispozitive in loc
# de 1000 (primele N din topologia inghetata). Genereaza ini-urile cu
# ~/dev/scripturi/ned_topology/gen_redus_inis.py si le ruleaza direct cu opp_run, JOBS in paralel.
# Iesiri: simulations/redus/n<N>_<MOD>/ — results/ ramane neatins, deci analizoarele celulei
# complete nu vad aceste rulari.
#
# Variabile:
#   N       numarul de dispozitive (implicit 250)
#   MOD     vechi = cadenta de pana la 2026-09-28; nou = cadenta lucrarii;
#           ue = cadenta lucrarii + limita UE de 1% (dispozitive si ADRopt; 2026-10-03)
#   SET     calibrare = cele 15 ini-uri ale afirmatiilor ADROPT_HISTORY 5.1-5.2 (implicit)
#           eta       = baleiajul eta 8 / 16 / 32, cu si fara FEC (eta 0 si 2 sunt in calibrare)
#           eta_complet = eta 0 / 2 / 8 / 16 / 32, cu si fara FEC, intr-o singura rulare (P1 cu MOD=ue)
#           final     = standard, ADRopt, + eta 8, + eta 8 + t 0,05, cu si fara FEC (P2, N=1000)
#           putere    = ADRopt + putere, + putere cu garda (r = 0,3), + eta 8 + t 0,05 + putere cu
#                       garda, cu FEC (P6, N=1000; cu MOD=ue: regula de putere a articolului)
#           rw        = pornirea flotei (SF12 / 14 dBm, fara FEC, 1 / 2 / 4 porti): standard, ADRopt,
#                       ADRopt + eta 8 + t 0,05 (P6, N=1000; ~2,9 GB pe proces: JOBS=3)
#           garda     = + eta 8 + t 0,05 + putere fara garda, cu FEC (verificarea inertiei garzii)
#           permax    = pragul la PERmax 0,25, fara FEC, cu eta = 8 (2026-10-05; N=1000, ~2,9 GB pe
#                       proces: JOBS=3; perechea la 0,01 vine din SET=final)
#   PARTE   fec / nofec: numai ini-urile cu FEC sau fara FEC din set (implicit toate); fara FEC,
#           la 1000 de dispozitive, incap numai 3 procese odata in memorie
#   JOBS    procese in paralel (implicit 6)
#
# Folosire (din simulations/):
#   N=500 MOD=vechi bash ruleaza_redus.sh 2>&1 | tee -a redus/n500_vechi.log       calibrarea
#   N=500 MOD=nou SET=eta bash ruleaza_redus.sh 2>&1 | tee -a redus/n500_nou_eta.log   P1
#   DRY_RUN=1 ...   numara rularile si iese
#   FILTRU=1 ...    **.LoRaMedium.radioModeFilter = true — NEVALIDAT, implicit oprit
#   REIA=1 ...      numai rularile neterminate (jurnalul lor nu are "Calling finish()"), de ex.
#                   dupa o oprire OOM; NUMAI dupa ce rularea principala s-a oprit (2026-10-02:
#                   fara FEC, la 1000 de dispozitive, un proces ajunge la ~2,9 GB; 6 in paralel nu incap)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")"               # simulations/
SIM=$PWD
N=${N:-250}; MOD=${MOD:-vechi}; SET=${SET:-calibrare}; JOBS=${JOBS:-6}
TAG=n${N}_${MOD}
OUT=$SIM/redus/$TAG
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
FLORA_SRC=/home/andrei/dev/omnet/flora/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$SET" in
  calibrare) INIS_ARG=() ;;
  eta)
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k_eta8.ini,adropt_dense1k_eta16.ini,adropt_dense1k_eta32.ini,adropt_dense1k_nofec_eta8.ini,adropt_dense1k_nofec_eta16.ini,adropt_dense1k_nofec_eta32.ini") ;;
  final)
    # P2: standard, ADRopt, + eta 8, + eta 8 + t 0,05, cu si fara FEC (24 de rulari)
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k.ini,adropt_dense1k_eta8.ini,adropt_dense1k_eta8_t0.05.ini,adropt_dense1k_nofec_adrttn.ini,adropt_dense1k_nofec_stock.ini,adropt_dense1k_nofec_eta8.ini,adropt_dense1k_nofec_eta8_t0.05.ini") ;;
  eta_complet)
    # P1 intreg (eta 0 / 2 / 8 / 16 / 32, cu si fara FEC); adropt_dense1k.ini aduce si ADR standard cu FEC
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k.ini,adropt_dense1k_eta2.ini,adropt_dense1k_eta8.ini,adropt_dense1k_eta16.ini,adropt_dense1k_eta32.ini,adropt_dense1k_nofec_stock.ini,adropt_dense1k_nofec_eta2.ini,adropt_dense1k_nofec_eta8.ini,adropt_dense1k_nofec_eta16.ini,adropt_dense1k_nofec_eta32.ini") ;;
  putere)
    # P6 (2026-10-05): bratele cu control de putere, cu FEC (9 rulari)
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k_pow.ini,adropt_dense1k_powguard_r0.3.ini,adropt_dense1k_eta8_t0.05_powguard.ini") ;;
  rw)
    # P6: pornirea flotei, fara FEC, 1 / 2 / 4 porti (27 de rulari)
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k_rw_adrttn.ini,adropt_dense1k_rw_stock.ini,adropt_dense1k_rw_eta8_t0.05.ini") ;;
  garda)
    # 2026-10-05: + marja + prag + putere fara garda (3 rulari, cu FEC); trebuie sa reproduca
    # bit cu bit bratul cu garda (python3 -m lora_analysis garda)
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k_eta8_t0.05_pow.ini") ;;
  permax)
    # 2026-10-05: pragul la PERmax 0,25, fara FEC, cu eta = 8 (6 rulari)
    python3 /home/andrei/dev/scripturi/ned_topology/gen_eta_inis.py || exit 1
    INIS_ARG=(--inis "adropt_dense1k_nofec_eta8_pm0.25.ini,adropt_dense1k_nofec_eta8_t0.05_pm0.25.ini") ;;
  *) log "EROARE: SET trebuie sa fie calibrare, eta, eta_complet, final, putere, rw, garda sau permax"; exit 1 ;;
esac
PARTE=${PARTE:-toate}
case "$PARTE" in toate|fec|nofec) ;; *) log "EROARE: PARTE trebuie sa fie fec sau nofec"; exit 1 ;; esac
SUFL=$SET; [[ "$PARTE" != "toate" ]] && SUFL=${SET}_$PARTE

command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
python3 /home/andrei/dev/scripturi/ned_topology/gen_redus_inis.py --n "$N" --mod "$MOD" "${INIS_ARG[@]}" || exit 1
mkdir -p "$OUT/logs"

# lista de rulari: fiecare ini generat ACUM (lista scrisa de generator) x numerele de rulare
JOBLIST=$OUT/rulari_${SUFL}.txt
[[ "${REIA:-0}" == "1" ]] && JOBLIST=$OUT/rulari_${SUFL}_reia.txt
: > "$JOBLIST"
cd examples
mapfile -t GENERATED < "redus_${TAG}.lista"
for ini in "${GENERATED[@]}"; do
  [[ -z "$ini" ]] && continue
  [[ "$PARTE" == "fec" && "$ini" == *nofec* ]] && continue
  [[ "$PARTE" == "nofec" && "$ini" != *nofec* ]] && continue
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
log "$TOTAL rulari (set $SET, parte $PARTE), $JOBS in paralel -> redus/$TAG/  (filtru: ${FILTRU:-0})"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  cut -d' ' -f1 "$JOBLIST" | sort | uniq -c
  exit 0
fi

MARK=$OUT/.start_${SUFL}
touch "$MARK"
run_one() {
  local ini=$1 r=$2
  local lf="$OUT/logs/${ini%.ini}-run$r.log"
  local extra=()
  [[ "${FILTRU:-0}" == "1" ]] && extra+=("--**.LoRaMedium.radioModeFilter=true")
  for attempt in 1 2; do
    if opp_run -u Cmdenv -c General -r "$r" -f "$ini" -n "$NED_PATH" \
         -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" "${extra[@]}" > "$lf" 2>&1; then
      echo "[$(date '+%H:%M:%S')] ok   $ini run $r"
      return 0
    fi
  done
  echo "[$(date '+%H:%M:%S')] ESEC $ini run $r (jurnal: $lf)"
}
export -f run_one
export OUT NED_PATH FLORA_SRC INET_SRC FILTRU
CRON_DIR=$(realpath -m "$OUT")   # cronometru: duratele langa rezultate
parallel --joblog "$(cron_joblog ruleaza_redus)" -j "$JOBS" --no-notice --colsep ' ' run_one {1} {2} :::: "$JOBLIST"

cd "$SIM"
got=$(find "$OUT" -maxdepth 1 -name '*.sca' -newer "$MARK" | wc -l)
if (( got == TOTAL )); then log "gata: $got fisiere .sca noi in redus/$TAG/"; else log "ATENTIE: $got din $TOTAL fisiere .sca noi; vezi redus/$TAG/logs/"; fi
