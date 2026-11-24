#!/usr/bin/env bash
# 2026-10-12: campania finala a celulei dense in ns-3 cu 100 de dispozitive. Aceleasi rulari ca in
# campania finala (MOD=ue, propagarea FLoRa), numai N schimbat; perechea FLoRa:
# omnet/flora_fec128/ruleaza.sh PARTI=n100. ns-3 nu are eroarea ferestrei FEC.
#
# Parti (PARTI="..."; implicit toate):
#   celula      run_dense1k_redus.sh N=100: SET final (P2), eta (P1), putere, garda, permax
#   flota       pornirea flotei (1 / 2 / 4 porti), run_dense1k_realworld.sh
#   verificare  topologia de verificare: seturile p3, dc, putere (run_holdout.sh, ca run_holdout_nou.sh)
# Pornirea flotei si verificarea au --nDevices fixat in runner (1000 / 500): il suprascriem prin
# EXTRA_ARGS, care vine ultimul pe linia de comanda (ns-3 pastreaza ultima valoare).
# Iesiri: rezultate/ns3/results_redus/run_*n100*_<data>/ (folder nou la fiecare rulare; analiza ia
# cel mai nou, articol_2/date_n100.py).
#
# Folosire (oriunde):
#   J=10 bash ~/dev/scripturi/tools/ruleaza_n100.sh 2>&1 | tee -a ~/dev/rezultate/ns3/results_redus/n100.log
#   DRY_RUN=1 bash ~/dev/scripturi/tools/ruleaza_n100.sh        # numara rularile
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd /home/andrei/dev/ns3/ns-3-dev
J=${J:-10}
PARTI=" ${PARTI:-celula flota verificare} "
export DRY_RUN=${DRY_RUN:-0}
PL="--pathLossExponent=2.08 --refDistance=100 --refLoss=103.139"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }
NS3_BINARY=$(find build/scratch/adropt -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -n "$NS3_BINARY" ]] || { log "EROARE: lipseste binarul adropt (./ns3 build adropt)"; exit 1; }
log "ns-3, 100 de dispozitive: parti {${PARTI# }}, $J in paralel, DRY_RUN=$DRY_RUN"

if are celula; then
  for S in final eta putere garda permax; do
    log "celula, set $S"
    N=100 MOD=ue SET=$S PROPAGARE=flora NUM_JOBS=$J SKIP_BUILD=1 bash scratch/adropt/run_dense1k_redus.sh | grep -v SUCCESS
  done
fi
if are flota; then
  log "pornirea flotei"
  ARMS_ONLY="rw_adrttn,rw_stock,rw_eta8_t0.05" RESULTS_DIR=results_redus RUN_TAG=n100_ue NUM_JOBS=$J SKIP_BUILD=1 \
    EXTRA_ARGS="$PL --adrDutyCycleBudget=3 --nDevices=100" bash scratch/adropt/run_dense1k_realworld.sh | grep -v SUCCESS
fi
if are verificare; then
  for S in p3 dc putere; do
    case $S in
      p3) ARMS="adrttn,stock,eta8,eta8_t0.05"; TAG=n100_nou_plflora; P="$PL" ;;
      dc) ARMS="stock_dc,eta8_dc,eta8_t0.05_dc"; TAG=n100_dc_plflora; P="$PL" ;;
      putere) ARMS="eta8_t0.05_pow_dc,eta8_t0.05_powguard_dc"; TAG=n100_putere_plflora; P="$PL --adrTxPowerPaperRule=true" ;;
    esac
    log "verificare, set $S"
    RESULTS_DIR=results_redus RUN_TAG=${TAG}_plasa FALLBACK_KEEP_TP=1 FEC_MODES=false \
      EXTRA_ARGS="$P --nDevices=100" ARMS_ONLY="$ARMS" NUM_JOBS=$J SKIP_BUILD=1 \
      bash scratch/adropt/run_holdout.sh | grep -v SUCCESS
    RESULTS_DIR=results_redus RUN_TAG=${TAG} FALLBACK_KEEP_TP=0 FEC_MODES=true \
      EXTRA_ARGS="$P --nDevices=100" ARMS_ONLY="$ARMS" NUM_JOBS=$J SKIP_BUILD=1 \
      bash scratch/adropt/run_holdout.sh | grep -v SUCCESS
  done
fi
log "gata: $(ls -d results_redus/*n100* 2>/dev/null | tr '\n' ' ')"
