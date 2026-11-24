#!/usr/bin/env bash
# P3 (2026-10-01): topologia de verificare (holdout: 500 de dispozitive, disc de 2 km, alta
# samanta decat celula densa) cu cadenta noua si corectiile INGHETATE: eta = 8 (ales in P1 pe
# celula densa) si t = 0,05. Nu se baleiaza nimic aici.
#
# Brate: standard, ADRopt, + eta 8, + eta 8 + t 0,05; fara FEC si cu FEC; 3 repetitii = 24 de rulari.
# Aceleasi setari ca P2 (run_dense1k_redus.sh SET=final PROPAGARE=flora), alta topologie:
#   - fara FEC: plasa fidela (FALLBACK_KEEP_TP=1); cu FEC: plasa veche;
#   - propagarea FLoRa: 2,08 cu 103,139 dB la 100 m.
# Rezultatele merg in results_redus/, nu in results/.
#
# SET=dc (P5, 2026-10-02): aceleasi setari, bratele cu limita ciclului de 1% in cautarea ADRopt
# (--adrDutyCycleBudget=3): ADRopt, + eta 8, + eta 8 + t 0,05; 18 rulari -> run_holdout_dc_plflora*.
#
# SET=putere (2026-10-05): controlul de putere cu regula articolului (--adrTxPowerPaperRule=true),
# peste eta 8 + t 0,05 cu limita: fara garda (eta8_t0.05_pow_dc) si cu garda r = 0,3
# (eta8_t0.05_powguard_dc); 12 rulari -> run_holdout_putere_plflora*. Fara FEC ramane plasa fidela,
# ca la bratele de baza; cu puterea ca variabila de decizie ea nu schimba nimic (plasa urca oricum
# la puterea maxima, ca in FLoRa si ca in regula articolului).
#
# Folosire (din radacina ns-3):
#   bash scratch/adropt/run_holdout_nou.sh            P3
#   SET=dc bash scratch/adropt/run_holdout_nou.sh     P5
#   SET=putere bash scratch/adropt/run_holdout_nou.sh controlul de putere (2026-10-05)
#   DRY_RUN=1 ...   arata bratele si iese
#   NUM_JOBS=n      procese in paralel (implicit 3)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
NUM_JOBS=${NUM_JOBS:-3}
SET=${SET:-p3}
PL="--pathLossExponent=2.08 --refDistance=100 --refLoss=103.139"
case "$SET" in
  p3) ARMS="adrttn,stock,eta8,eta8_t0.05"; TAG=nou_plflora ;;
  dc) ARMS="stock_dc,eta8_dc,eta8_t0.05_dc"; TAG=dc_plflora ;;
  putere) ARMS="eta8_t0.05_pow_dc,eta8_t0.05_powguard_dc"; TAG=putere_plflora
          PL="$PL --adrTxPowerPaperRule=true" ;;
  *) echo "SET trebuie sa fie p3, dc sau putere" >&2; exit 1 ;;
esac

echo "[$(date '+%d.%m %H:%M:%S')] verificare ns-3 (set $SET): cadenta noua, propagare FLoRa, $NUM_JOBS in paralel"
RESULTS_DIR=results_redus RUN_TAG=${TAG}_plasa FALLBACK_KEEP_TP=1 FEC_MODES=false \
  EXTRA_ARGS="$PL" ARMS_ONLY="$ARMS" NUM_JOBS=$NUM_JOBS \
  bash scratch/adropt/run_holdout.sh || exit 1
RESULTS_DIR=results_redus RUN_TAG=${TAG} FALLBACK_KEEP_TP=0 FEC_MODES=true \
  EXTRA_ARGS="$PL" ARMS_ONLY="$ARMS" NUM_JOBS=$NUM_JOBS SKIP_BUILD=1 \
  bash scratch/adropt/run_holdout.sh || exit 1
echo "[$(date '+%d.%m %H:%M:%S')] gata. Folderele: $(ls -d results_redus/run_holdout_${TAG}_* 2>/dev/null | tr '\n' ' ')"
