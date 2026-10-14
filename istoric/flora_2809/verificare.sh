#!/usr/bin/env bash
# Reluarea FLoRa a topologiei de verificare (holdout) dupa reparatia din 2026-09-28:
# repetitiile NbTrans se pierdeau cand ciclul de functionare al dispozitivelor era activ
# (src/LoRa/LoRaMac.cc, nbTransRetx). Toate cele 5 brate x {fara FEC, cu FEC} x 3 repetitii
# = 30 de rulari, aceleasi inis si seminte ca in arhiva, deci diferenta fata de arhiva este
# numai reparatia. Rezultatele merg in flora_2809/verificare/, SEPARAT de arhiva
# (full_rerun_archive_clean/holdout, flora_2609/putere_garda), care ramane neatinsa.
#
# Folosire (din simulations/):  bash flora_2809/verificare.sh 2>&1 | tee -a flora_2809/verificare.log
#   JOBS=3 ...    rulari in paralel (implicit 6)
#   DRY_RUN=1 ... arata ce s-ar rula
set -uo pipefail
cd "$(dirname "$0")/.."            # simulations/
D=flora_2809/verificare
EX=examples
JOBS="${JOBS:-6}"
NEED=30
INIS="$EX/adropt_holdout_stock.ini $EX/adropt_holdout_adrttn.ini $EX/adropt_holdout_nbeta.ini $EX/adropt_holdout_pow.ini $EX/adropt_holdout_all.ini"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
count() { ls "$1"/*.sca 2>/dev/null | wc -l; }

# biblioteca trebuie sa contina reparatia (compilata dupa 2026-09-28 08:40)
LIB=../src/libflora.so
if [[ ! "$LIB" -nt ../src/LoRa/LoRaMac.cc ]]; then
  log "EROARE: $LIB e mai veche decat LoRaMac.cc — compileaza intai (cd ~/dev/omnet/flora && make)"
  exit 1
fi
if ! grep -q "Until 2026-09-28 the" ../src/LoRa/LoRaMac.cc; then
  log "EROARE: LoRaMac.cc nu contine reparatia NbTrans x ciclu de functionare"
  exit 1
fi

if [[ "${DRY_RUN:-0}" == "1" ]]; then
  log "DRY_RUN: $(count $D) din $NEED fisiere in $D/; JOBS=$JOBS"
  for ini in $INIS; do [[ -f "$ini" ]] && log "DRY_RUN:   $ini" || log "DRY_RUN:   LIPSESTE $ini"; done
  exit 0
fi

if (( $(count "$D") >= NEED )); then
  log "deja complet ($NEED fisiere in $D/), sar peste rulare"
else
  log "pornesc $NEED rulari, $JOBS in paralel"
  # shellcheck disable=SC2086
  bash ./run_flora_batch_export_and_analyze.sh --sim-jobs "$JOBS" --no-analyze --skip-build $INIS
  got=$(count results)
  mkdir -p "$D"
  cp results/holdout_*.sca "$D/" 2>/dev/null
  if (( got == NEED )); then
    log "gata: $got fisiere -> $D/"
  else
    log "EROARE: $got din $NEED fisiere (copiate oricum in $D/); vezi failed_runs/"
  fi
fi

log "verificare repetitii -> flora_2809/verificare_repetitii.txt"
python3 -m flora_analysis.check_nbtrans_tx full_rerun_archive_clean/holdout flora_2609/putere_garda "$D" \
  > flora_2809/verificare_repetitii.txt 2>&1
cat flora_2809/verificare_repetitii.txt
log "analiza -> flora_2809/analiza_verificare.txt"
python3 -m flora_analysis.energy_from_sca --root flora_2809 > flora_2809/analiza_verificare.txt 2>&1 \
  || log "analiza a esuat, vezi flora_2809/analiza_verificare.txt"
log "gata"
