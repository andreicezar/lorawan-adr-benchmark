#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

# =============================================================================
# Parallel Parametric Study Script
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# =============================================================================
# CONFIGURATION
# =============================================================================
DISTANCES=(100 250 500 750 1000 1250 1500 2000 2500 3000 3200 3400 3600 3800 4000 5000 6000 7000 8000 9000 10000 12000 14000 16000 18000 20000)
SPREADING_FACTORS=(7 8 9 10 11 12)
TX_POWERS=(2 3 4 5 6 7 8 9 10 11 12 13 14)
PROPAGATION_MODELS=(0)

RESULTS_DIR="results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_DIR="${RESULTS_DIR}/run_${TIMESTAMP}"

# Number of parallel jobs (adjust based on your CPU cores)
NUM_JOBS=10

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

model_name() {
  case "$1" in
    0) echo "LogDistance" ;;
    1) echo "OkumuraHata" ;;
    *) echo "Model$1" ;;
  esac
}

# Single simulation runner (will be called by parallel)
run_single_sim() {
  local MODEL=$1
  local TP=$2
  local SF=$3
  local DIST=$4
  local RUN_DIR=$5
  local COUNTER=$6
  local TOTAL=$7
  
  MODEL_NAME="$(model_name "$MODEL")"
  OUTPUT_FILE="${RUN_DIR}/sim_model_${MODEL_NAME}_sf${SF}_tp${TP}_dist${DIST}.csv"
  LOG_FILE="${RUN_DIR}/logs/sim_${MODEL_NAME}_sf${SF}_tp${TP}_dist${DIST}.log"
  
  # Run simulation
  if ./ns3 run "scratch/identical-scenarios/simulation-file \
      --distanceBetweenNodes=${DIST} \
      --initialSF=${SF} \
      --initialTP=${TP} \
      --propagationModel=${MODEL} \
      --outputFile=${OUTPUT_FILE}" > "${LOG_FILE}" 2>&1; then
    
    echo "SUCCESS|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}"
  fi
}

export -f run_single_sim
export -f model_name

# =============================================================================
# SETUP
# =============================================================================

mkdir -p "${RUN_DIR}/logs"

TOTAL=$((${#DISTANCES[@]} * ${#SPREADING_FACTORS[@]} * ${#TX_POWERS[@]} * ${#PROPAGATION_MODELS[@]}))

echo -e "${BLUE}Parametric Study Starting${NC}"
echo "Results directory: ${RUN_DIR}"
echo "Total simulations: ${TOTAL}"
echo "Parallel jobs: ${NUM_JOBS}"
echo ""

# =============================================================================
# GENERATE JOB LIST
# =============================================================================

JOB_LIST="${RUN_DIR}/jobs.txt"
COUNTER=0

for MODEL in "${PROPAGATION_MODELS[@]}"; do
  for TP in "${TX_POWERS[@]}"; do
    for SF in "${SPREADING_FACTORS[@]}"; do
      for DIST in "${DISTANCES[@]}"; do
        COUNTER=$((COUNTER + 1))
        echo "${MODEL} ${TP} ${SF} ${DIST} ${RUN_DIR} ${COUNTER} ${TOTAL}"
      done
    done
  done
done > "${JOB_LIST}"

# =============================================================================
# RUN PARALLEL SIMULATIONS
# =============================================================================

START_TIME=$(date +%s)

echo -e "${BLUE}Starting ${TOTAL} simulations with ${NUM_JOBS} parallel jobs...${NC}"

# Method 1: Using GNU Parallel (recommended - install with: sudo apt install parallel)
if command -v parallel &> /dev/null; then
  
  cat "${JOB_LIST}" | parallel -j ${NUM_JOBS} --colsep ' ' \
    'run_single_sim {1} {2} {3} {4} {5} {6} {7}' | \
  while IFS='|' read -r STATUS COUNTER TOTAL MODEL SF TP DIST; do
    PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - Model=${MODEL} SF=${SF} TP=${TP} Dist=${DIST}m ${GREEN}✓${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - Model=${MODEL} SF=${SF} TP=${TP} Dist=${DIST}m ${RED}✗${NC}"
    fi
  done

# Method 2: Fallback using xargs (if GNU Parallel not available)
else
  echo -e "${YELLOW}GNU Parallel not found, using xargs (less efficient)${NC}"
  
  cat "${JOB_LIST}" | xargs -P ${NUM_JOBS} -I {} bash -c 'run_single_sim {}' | \
  while IFS='|' read -r STATUS COUNTER TOTAL MODEL SF TP DIST; do
    PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - Model=${MODEL} SF=${SF} TP=${TP} Dist=${DIST}m ${GREEN}✓${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - Model=${MODEL} SF=${SF} TP=${TP} Dist=${DIST}m ${RED}✗${NC}"
    fi
  done
fi

# =============================================================================
# SUMMARY
# =============================================================================

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

# Count results
SUCCESS=$(find "${RUN_DIR}" -name "*.csv" | wc -l)
FAILED=$((TOTAL - SUCCESS))

echo ""
echo -e "${BLUE}Complete! ${SUCCESS}/${TOTAL} successful${NC}"
echo -e "${BLUE}Failed: ${FAILED}${NC}"
echo -e "${BLUE}Elapsed time: ${ELAPSED} seconds${NC}"
echo -e "${BLUE}Average time per simulation: $((ELAPSED / TOTAL)) seconds${NC}"

# Cleanup
rm "${JOB_LIST}"

# =============================================================================
# AUTOMATIC ANALYSIS
# =============================================================================
echo ""
echo -e "${BLUE}Starting automatic analysis...${NC}"

ANALYSIS_SCRIPT="./analyze-ns3-lorawan.py"
PLOT_DIR="${RUN_DIR}/analysis"

if [[ -f "${ANALYSIS_SCRIPT}" ]]; then
  python3 "${ANALYSIS_SCRIPT}" --input "${RUN_DIR}" --out "${PLOT_DIR}" --z 1
  echo -e "${GREEN}Analysis complete! Plots saved to: ${PLOT_DIR}${NC}"
else
  echo -e "${YELLOW}Warning: ${ANALYSIS_SCRIPT} not found in ns-3 root directory.${NC}"
  echo "Place analyze-ns3-lorawan.py in $(pwd) to enable auto-analysis."
fi