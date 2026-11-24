#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

# Run from ns-3 root even if invoked from scripts folder
cd "$(dirname "$0")/../.."

RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

# =============================================================================
# CONFIGURATION - Set your values here
# =============================================================================
DISTANCES=(1000 3000 20000)
SPREADING_FACTORS=(12)
TX_POWERS=(14)
PROPAGATION_MODELS=(0)

# ED2 Fixed Position
ED2_X=0
ED2_Y=3000
ED2_Z=0

RESULTS_DIR="results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_DIR="${RESULTS_DIR}/run_2ed_${TIMESTAMP}"

model_name() {
  case "$1" in
    0) echo "LogDistance" ;;
    1) echo "OkumuraHata" ;;
    *) echo "Model$1" ;;
  esac
}

# =============================================================================
# SETUP
# =============================================================================
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/rssi_snr" "${RUN_DIR}/summaries"

TOTAL=$((${#DISTANCES[@]} * ${#SPREADING_FACTORS[@]} * ${#TX_POWERS[@]} * ${#PROPAGATION_MODELS[@]}))
COUNTER=0
SUCCESS=0
FAILED=0

START_TIME=$(date +%s)

echo -e "${BLUE}Starting ${TOTAL} simulations (2 EDs)${NC}"
echo "ED2 fixed at: (${ED2_X}, ${ED2_Y}, ${ED2_Z})"
echo "Results: ${RUN_DIR}"
echo ""

# =============================================================================
# RUN SIMULATIONS (SEQUENTIAL)
# =============================================================================
for MODEL in "${PROPAGATION_MODELS[@]}"; do
  MODEL_NAME="$(model_name "$MODEL")"
  for TP in "${TX_POWERS[@]}"; do
    for SF in "${SPREADING_FACTORS[@]}"; do
      for DIST in "${DISTANCES[@]}"; do
        COUNTER=$((COUNTER + 1))
        PERCENT=$((COUNTER * 100 / TOTAL))

        BASE="collisions_effect_sim_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m"
        RSSI_SNR_FILE="${RUN_DIR}/rssi_snr/${BASE}_rssi_snr.csv"
        SUMMARY_FILE="${RUN_DIR}/summaries/collisions_effect_summary_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m.csv"
        LOG_FILE="${RUN_DIR}/logs/${BASE}.log"

        echo -ne "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - "
        echo -ne "Model=${MODEL_NAME} SF=${SF} TP=${TP} ED1=${DIST}m ED2=${ED2_Y}m... "

        if ./ns3 run "scratch/collisions_1gw_2eds/collisions_1gw_2eds \
            --distanceBetweenNodes=${DIST} \
            --ed1X=${DIST} --ed1Y=0 --ed1Z=0 \
            --ed2X=${ED2_X} --ed2Y=${ED2_Y} --ed2Z=${ED2_Z} \
            --initialSF=${SF} \
            --initialTP=${TP} \
            --propagationModel=${MODEL} \
            --rssiSnrFile=${RSSI_SNR_FILE} \
            --outputFile=${SUMMARY_FILE}" > "${LOG_FILE}" 2>&1; then
          echo -e "${GREEN}✓${NC}"
          SUCCESS=$((SUCCESS + 1))
        else
          echo -e "${RED}✗${NC} (see ${LOG_FILE})"
          FAILED=$((FAILED + 1))
        fi
      done
    done
  done
done

# =============================================================================
# MERGE SUMMARIES
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/collisions_effect_summary.csv"
FIRST_SUMMARY=$(find "${RUN_DIR}/summaries" -name "*.csv" -type f | sort | head -n 1 || true)
if [[ -n "${FIRST_SUMMARY}" && -f "${FIRST_SUMMARY}" ]]; then
  head -n 1 "${FIRST_SUMMARY}" > "${COMBINED_SUMMARY}"
  find "${RUN_DIR}/summaries" -name "*.csv" -type f | sort | while read -r f; do
    tail -n +2 "${f}" >> "${COMBINED_SUMMARY}" || true
  done
fi

# =============================================================================
# SUMMARY
# =============================================================================
END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

# Use summaries as the success indicator; RSSI/SNR may be empty if nothing is decoded
SUMMARY_COUNT=$(find "${RUN_DIR}/summaries" -name "*.csv" -type f | wc -l | tr -d ' ')
RSSI_SNR_COUNT=$(find "${RUN_DIR}/rssi_snr" -name "*.csv" -type f | wc -l | tr -d ' ')

echo ""
echo -e "${BLUE}Complete!${NC}"
echo -e "${BLUE}Successful simulations: ${SUCCESS}/${TOTAL}${NC}"
echo -e "${BLUE}Summary files written: ${SUMMARY_COUNT}${NC}"
echo -e "${BLUE}RSSI/SNR files written: ${RSSI_SNR_COUNT}${NC}"
echo -e "${BLUE}Failed: ${FAILED}${NC}"
echo -e "${BLUE}Elapsed time: ${ELAPSED} seconds${NC}"


# -----------------------------
# Optional post-run analysis
# -----------------------------
: "${RUN_ANALYSIS:=1}"
: "${ANALYSIS_PROFILE:=minimal}"

if [[ "${RUN_ANALYSIS}" == "1" ]]; then
    echo "Running post-run analysis (profile=${ANALYSIS_PROFILE})..."
    mkdir -p "${RUN_DIR}/logs"
    python3 analyze-ns3-lorawan.py --input "${RUN_DIR}" --out "plots" --profile "${ANALYSIS_PROFILE}" | tee "${RUN_DIR}/logs/collisions_effect_analysis.log"
else
    echo "Skipping post-run analysis (RUN_ANALYSIS=0)."
fi
