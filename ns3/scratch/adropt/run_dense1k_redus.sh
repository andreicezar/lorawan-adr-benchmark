#!/usr/bin/env bash
# Celula densa REDUSA in ns-3: aceeasi celula ca run_dense1k_sweep.sh, cu N dispozitive in loc
# de 1000 (primele N din dense1k_topology.csv, esantion aleator prin constructie).
#
# Doua grupuri, exact ca arhiva cu care se compara:
#   - bratele fara FEC si fara putere: plasa fidela (FALLBACK_KEEP_TP=1), ca PLASA_0925;
#   - restul: plasa veche, ca ENERGIE_0924 / BAZA_0718 / ETAFEC_0915.
# Rezultatele merg in results_redus/, nu in results/ (python3 -m lora_analysis celula ia
# implicit ultimul results/run_dense1k_* si le-ar amesteca).
#
# Variabile:
#   N          numarul de dispozitive (implicit 250)
#   MOD        vechi = cadenta de pana la 2026-09-28 (--adrDecisionPeriod=1 --adrTtnCadence=false)
#              nou   = cadenta lucrarii (implicitele codului)
#              ue    = cadenta lucrarii + ADRopt cu limita de 1% in cautare (--adrDutyCycleBudget=3)
#                      + regula de putere a articolului (--adrTxPowerPaperRule=true, 2026-10-05;
#                      conteaza numai la bratele cu control de putere, celelalte nu se schimba)
#   SET        calibrare = cele 17 brate ale afirmatiilor ADROPT_HISTORY 5.1-5.2 (implicit)
#              eta       = baleiajul eta 0 / 2 / 8 / 16 / 32, cu si fara FEC (2026-10-01)
#              final     = standard, ADRopt, + eta 8, + eta 8 + t 0,05, cu si fara FEC (P2)
#              putere    = ADRopt + putere, + putere cu garda, + eta 8 + t 0,05 + putere cu garda,
#                          cu FEC (P6, 2026-10-05; cu jurnalul de putere, pentru energie)
#              garda     = + eta 8 + t 0,05 + putere fara garda, cu FEC (verificarea inertiei garzii)
#              permax    = pragul la PERmax 0,25, fara FEC, cu eta = 8 (2026-10-05; perechea la
#                          0,01 vine din SET=final)
#   PROPAGARE  veche = 3,76 cu 7,7 dB la 1 m (implicitele adropt.cc, ca arhiva; implicit)
#              flora = 2,08 cu 103,139 dB la 100 m, ca toate ini-urile FLoRa pe topologie
#   NUM_JOBS   procese in paralel (implicit 6)
#
# Folosire (din radacina ns-3):
#   N=500 MOD=vechi bash scratch/adropt/run_dense1k_redus.sh                 calibrarea (2026-09-29)
#   N=500 MOD=nou SET=eta PROPAGARE=flora bash scratch/adropt/run_dense1k_redus.sh   P1 (2026-10-01)
#   DRY_RUN=1 ...   arata bratele si iese
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
N=${N:-250}; MOD=${MOD:-vechi}; SET=${SET:-calibrare}; PROPAGARE=${PROPAGARE:-veche}
NUM_JOBS=${NUM_JOBS:-6}
case "$MOD" in
  vechi) EXTRA="--adrDecisionPeriod=1 --adrTtnCadence=false" ;;
  nou)   EXTRA="" ;;
  # 2026-10-03: limita UE de 1% si in cautarea ADRopt (dispozitivele o aplica deja in ns-3);
  # 2026-10-05: si regula de putere a articolului, ca FLoRa (gen_redus_inis.py --mod ue)
  ue)    EXTRA="--adrDutyCycleBudget=3 --adrTxPowerPaperRule=true" ;;
  *) echo "MOD trebuie sa fie vechi, nou sau ue" >&2; exit 1 ;;
esac
case "$PROPAGARE" in
  veche) ;;
  flora) EXTRA="$EXTRA --pathLossExponent=2.08 --refDistance=100 --refLoss=103.139" ;;
  *) echo "PROPAGARE trebuie sa fie veche sau flora" >&2; exit 1 ;;
esac
case "$SET" in
  calibrare)
    PL_ARMS="adrttn_nofec,adropt_nofec,adropt_eta2_nofec,adropt_nbeta_nofec,adropt_eta2_nofec_pm0.25,adropt_nbeta_nofec_pm0.25"
    E_ARMS="adropt,adrttn,adropt_eta2,adropt_eta0.5,adropt_nbfloor_t0.05,adropt_nbeta,adropt_all,adropt_nbeta_pow,adropt_pow,adropt_powguard_r0.3,adropt_eta2pow" ;;
  eta)
    PL_ARMS="adropt_nofec,adropt_eta2_nofec,adropt_eta8_nofec,adropt_eta16_nofec,adropt_eta32_nofec"
    E_ARMS="adropt,adropt_eta2,adropt_eta8,adropt_eta16,adropt_eta32" ;;
  final)
    # P2/P3: standard, ADRopt, ADRopt + eta 8, ADRopt + eta 8 + t 0,05 (eta 8 ales din P1)
    PL_ARMS="adrttn_nofec,adropt_nofec,adropt_eta8_nofec,adropt_eta8_t0.05_nofec"
    E_ARMS="adrttn,adropt,adropt_eta8,adropt_eta8_t0.05" ;;
  putere)
    # P6 (2026-10-05): bratele cu control de putere, cu FEC: ADRopt + putere, + putere cu garda
    # (r = 0,3), ADRopt + marja + prag + putere cu garda. Regula de putere vine din MOD=ue.
    # Jurnalul de putere da energia exacta (puterea se schimba in timpul rularii).
    PL_ARMS=""
    E_ARMS="adropt_pow,adropt_powguard_r0.3,adropt_eta8_t0.05_powguard"
    export ED_CONFIG_LOG=1 ;;
  garda)
    # 2026-10-05: + marja + prag + putere FARA garda; cu pragul activ garda e inerta, deci
    # trebuie sa reproduca bit cu bit adropt_eta8_t0.05_powguard (tools/verifica_garda_inerta.py)
    PL_ARMS=""
    E_ARMS="adropt_eta8_t0.05_pow" ;;
  permax)
    # 2026-10-05: pragul la PERmax 0,25, fara FEC, cu eta = 8 (Fig. 10 dreapta, Tabelul III)
    PL_ARMS="adropt_eta8_nofec_pm0.25,adropt_eta8_t0.05_nofec_pm0.25"
    E_ARMS="" ;;
  *) echo "SET trebuie sa fie calibrare, eta, final, putere, garda sau permax" >&2; exit 1 ;;
esac
# numele folderelor: aceleasi ca inainte pentru calibrare cu propagarea veche
TAG=n${N}_${MOD}
[[ "$PROPAGARE" == "flora" ]] && TAG="${TAG}_plflora"
[[ "$SET" != "calibrare" ]] && TAG="${TAG}_${SET}"

echo "[$(date '+%d.%m %H:%M:%S')] celula redusa ns-3: N=$N, cadenta $MOD, set $SET, propagare $PROPAGARE, $NUM_JOBS in paralel"
# un grup gol se sare: cu ARMS_ONLY gol, run_dense1k_sweep.sh ar rula TOATE bratele
BUILT=${SKIP_BUILD:-0}
if [[ -n "$PL_ARMS" ]]; then
  N_DEVICES=$N RESULTS_DIR=results_redus RUN_TAG=${TAG}_plasa FALLBACK_KEEP_TP=1 \
    EXTRA_ARGS="$EXTRA" ARMS_ONLY="$PL_ARMS" NUM_JOBS=$NUM_JOBS SKIP_BUILD=$BUILT \
    bash scratch/adropt/run_dense1k_sweep.sh || exit 1
  BUILT=1
fi
if [[ -n "$E_ARMS" ]]; then
  N_DEVICES=$N RESULTS_DIR=results_redus RUN_TAG=${TAG} FALLBACK_KEEP_TP=0 \
    EXTRA_ARGS="$EXTRA" ARMS_ONLY="$E_ARMS" NUM_JOBS=$NUM_JOBS SKIP_BUILD=$BUILT \
    bash scratch/adropt/run_dense1k_sweep.sh || exit 1
fi
echo "[$(date '+%d.%m %H:%M:%S')] gata. Folderele: $(ls -d results_redus/run_dense1k_${TAG}_* 2>/dev/null | tr '\n' ' ')"
