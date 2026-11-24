#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# CAPTURE EFFECT SCENARIO: 2 EDs -> 1 GW (Different SF/TP, Capture Analysis)
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_capture.sh

CAPTURE EFFECT SCENARIO (2 EDs, different SF/TP):
  - ED2 fixed at 3000m with SF12/TP14
  - ED1 varies: distance, SF, and/or TP
  - Measures intentional capture exploitation and SF orthogonality

Key questions answered:
  - How can power differences control capture?
  - Do different SFs coexist (orthogonality)?
  - What ΔTP is needed for reliable capture?

Environment variables (optional):
  RUN_ANALYSIS=1|0         Run Python analysis at end (default: 1)
  ANALYSIS_PROFILE=minimal|standard|full
                           Amount of plots to generate (default: standard)
  NUM_JOBS=N               Parallel jobs (default: 10)
  ED2_DISTANCE=N           Fixed ED2 distance in meters (default: 3000)
  ED2_SF=N                 Fixed ED2 spreading factor (default: 12)
  ED2_TP=N                 Fixed ED2 TX power in dBm (default: 14)
  SWEEP_MODE=distance|tp|sf|full
                           What to sweep for ED1 (default: full)
  RESULTS_DIR=path         Simulation output directory (default: results)
  PLOTS_DIR=path           Analysis output directory (default: plots)

Examples:
  ./run_capture.sh
  SWEEP_MODE=tp ./run_capture.sh          # Only sweep ED1 TX power
  SWEEP_MODE=sf ./run_capture.sh          # Only sweep ED1 SF
  ED2_SF=10 ./run_capture.sh              # ED2 uses SF10
  ANALYSIS_PROFILE=full ./run_capture.sh
  PLOTS_DIR=analysis ./run_capture.sh
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION
# =============================================================================
# ED2 fixed configuration (reference device)
ED2_DISTANCE=${ED2_DISTANCE:-3000}
ED2_SF=${ED2_SF:-12}
ED2_TP=${ED2_TP:-14}

ED2_X=0
ED2_Y=${ED2_DISTANCE}
ED2_Z=0

# Sweep mode determines what varies for ED1
SWEEP_MODE=${SWEEP_MODE:-full}

case "${SWEEP_MODE}" in
  distance)
    # Sweep only ED1 distance, keep same SF/TP as ED2
    DISTANCES=(1500 2000 2500 2800 2900 3000 3100 3200 3500 4000 5000 6000)
    SPREADING_FACTORS=(${ED2_SF})
    TX_POWERS=(${ED2_TP})
    ;;
  tp)
    # Sweep ED1 TX power at same distance as ED2
    DISTANCES=(${ED2_DISTANCE})
    SPREADING_FACTORS=(${ED2_SF})
    TX_POWERS=(2 4 6 8 10 12 14)
    ;;
  sf)
    # Sweep ED1 SF at same distance as ED2
    DISTANCES=(${ED2_DISTANCE})
    SPREADING_FACTORS=(7 8 9 10 11 12)
    TX_POWERS=(${ED2_TP})
    ;;
  full|*)
    # Full sweep: distance × SF × TP
    DISTANCES=(1500 2500 2900 3000 3100 3500 6000)
    SPREADING_FACTORS=(7 8 9 10 11 12)
    TX_POWERS=(2 6 10 14)
    ;;
esac

PROPAGATION_MODELS=(0)

# Directories - SEPARATE simulation results from analysis output
RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_capture_${SWEEP_MODE}_${TIMESTAMP}"
RUN_DIR="${RESULTS_DIR}/${RUN_ID}"
PLOT_DIR="${PLOTS_DIR}/${RUN_ID}"
NUM_JOBS=${NUM_JOBS:-10}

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

run_single_sim() {
  local MODEL=$1
  local TP=$2
  local SF=$3
  local DIST=$4
  local RUN_DIR=$5
  local COUNTER=$6
  local TOTAL=$7
  local ED2_X=$8
  local ED2_Y=$9
  local ED2_Z=${10}
  local ED2_SF=${11}
  local ED2_TP=${12}

  local MODEL_NAME
  MODEL_NAME="$(model_name "$MODEL")"

  local BASE="capture_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m"
  local SUMMARY_FILE="${RUN_DIR}/summaries/summary_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m.csv"
  local RSSI_SNR_FILE="${RUN_DIR}/rssi_snr/${BASE}_rssi_snr.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"

  # Note: capture_1gw_2eds may need ed2SF and ed2TP parameters
  # Adjust according to your actual C++ implementation
  if ./ns3 run "scratch/capture_1gw_2eds/capture_1gw_2eds \
      --distanceBetweenNodes=${DIST} \
      --ed1X=${DIST} --ed1Y=0 --ed1Z=0 \
      --ed2X=${ED2_X} --ed2Y=${ED2_Y} --ed2Z=${ED2_Z} \
      --initialSF=${SF} \
      --initialTP=${TP} \
      --propagationModel=${MODEL} \
      --rssiSnrFile=${RSSI_SNR_FILE} \
      --outputFile=${SUMMARY_FILE}" > "${LOG_FILE}" 2>&1; then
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
if [[ -d "${RUN_DIR}" ]]; then
  rm -rf "${RUN_DIR}"
fi
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/rssi_snr" "${RUN_DIR}/summaries"

TOTAL=$((${#DISTANCES[@]} * ${#SPREADING_FACTORS[@]} * ${#TX_POWERS[@]} * ${#PROPAGATION_MODELS[@]}))

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}CAPTURE EFFECT SCENARIO: 2 EDs with Different Configuration${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo "Sweep mode: ${SWEEP_MODE}"
echo ""
echo "ED2 (fixed reference):"
echo "  Position: (${ED2_X}, ${ED2_Y}, ${ED2_Z}) = ${ED2_DISTANCE}m from gateway"
echo "  SF: ${ED2_SF}"
echo "  TX Power: ${ED2_TP} dBm"
echo ""
echo "ED1 (varying):"
echo "  Distances: ${DISTANCES[*]} m"
echo "  SF: ${SPREADING_FACTORS[*]}"
echo "  TX Power: ${TX_POWERS[*]} dBm"
echo ""
echo "Output directories:"
echo "  Simulation results: ${RUN_DIR}"
echo "  Analysis plots:     ${PLOT_DIR}"
echo ""
echo "Total simulations: ${TOTAL}"
echo "Parallel jobs: ${NUM_JOBS}"
echo ""

# =============================================================================
# SAVE CONFIGURATION FOR ANALYSIS (config.txt)
# =============================================================================
cat > "${RUN_DIR}/config.txt" <<EOF
# Collision scenario configuration
# Generated by run_poc_parallel.sh at $(date)
SCENARIO=capture
ED2_DISTANCE=${ED2_DISTANCE}
ED2_SF=${ED2_SF}
ED2_TP=${ED2_TP}
ED2_X=${ED2_X}
ED2_Y=${ED2_Y}
ED2_Z=${ED2_Z}
DISTANCES=(${DISTANCES[*]})
SPREADING_FACTORS=(${SPREADING_FACTORS[*]})
TX_POWERS=(${TX_POWERS[*]})
PROPAGATION_MODELS=(${PROPAGATION_MODELS[*]})
EOF

echo -e "${GREEN}Saved configuration to ${RUN_DIR}/config.txt${NC}"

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
        echo "${MODEL} ${TP} ${SF} ${DIST} ${RUN_DIR} ${COUNTER} ${TOTAL} ${ED2_X} ${ED2_Y} ${ED2_Z} ${ED2_SF} ${ED2_TP}"
      done
    done
  done
done > "${JOB_LIST}"

# =============================================================================
# RUN PARALLEL SIMULATIONS
# =============================================================================
START_TIME=$(date +%s)

echo -e "${BLUE}Starting ${TOTAL} capture simulations with ${NUM_JOBS} parallel jobs...${NC}"

run_progress_printer() {
  while IFS='|' read -r STATUS COUNTER TOTAL MODEL SF TP DIST; do
    local PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${MODEL} SF=${SF} TP=${TP} ED1=${DIST}m ${GREEN}✔${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${MODEL} SF=${SF} TP=${TP} ED1=${DIST}m ${RED}✗${NC}"
    fi
  done
}

if command -v parallel &> /dev/null; then
  CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
  cat "${JOB_LIST}" | parallel --joblog "$(cron_joblog run_poc_parallel)" -j "${NUM_JOBS}" --colsep ' ' \
    'run_single_sim {1} {2} {3} {4} {5} {6} {7} {8} {9} {10} {11} {12}' | run_progress_printer
else
  cat "${JOB_LIST}" | xargs -P "${NUM_JOBS}" -n 12 bash -c 'run_single_sim "$@"' _ | run_progress_printer
fi

# =============================================================================
# MERGE SUMMARIES
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/capture_summary.csv"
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

SUMMARY_COUNT=$(find "${RUN_DIR}/summaries" -name "*.csv" -type f | wc -l | tr -d ' ')
RSSI_SNR_COUNT=$(find "${RUN_DIR}/rssi_snr" -name "*.csv" -type f | wc -l | tr -d ' ')
FAILED=$((TOTAL - SUMMARY_COUNT))
if (( FAILED < 0 )); then FAILED=0; fi

echo ""
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Simulation Complete!${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo "Summary files: ${SUMMARY_COUNT}/${TOTAL}"
echo "RSSI/SNR files: ${RSSI_SNR_COUNT}"
echo "Failed: ${FAILED}"
echo "Elapsed time: ${ELAPSED} seconds"

# Quick capture stats preview
if [[ -f "${COMBINED_SUMMARY}" ]]; then
  echo ""
  echo -e "${GREEN}Quick Capture Preview (first 10 rows):${NC}"
  
  # Show header
  echo "  $(head -1 "${COMBINED_SUMMARY}")"
  echo "  ---"
  
  # Show first 10 data rows
  tail -n +2 "${COMBINED_SUMMARY}" | head -10 | while read -r line; do
    echo "  ${line}"
  done
  echo ""
fi

rm -f "${JOB_LIST}"

# =============================================================================
# AUTOMATIC ANALYSIS
# =============================================================================
: "${RUN_ANALYSIS:=1}"
: "${ANALYSIS_PROFILE:=standard}"

if [[ "${RUN_ANALYSIS}" == "1" ]]; then
  echo ""
  echo -e "${BLUE}Running analysis (scenario=capture, profile=${ANALYSIS_PROFILE})...${NC}"
  
  mkdir -p "${PLOT_DIR}"
  
  # Use the new modular framework
  if [[ -d "lora_analysis" ]]; then
    python3 -m lora_analysis \
      --input "${RUN_DIR}" \
      --output "${PLOT_DIR}" \
      --scenario capture \
      --profile "${ANALYSIS_PROFILE}" \
      2>&1 | tee "${RUN_DIR}/logs/analysis.log"
    
    # Packet loss breakdown visualization
    echo -e "${BLUE}Generating packet loss breakdown plots...${NC}"
    if [[ -f "lora_analysis/phy/packet_loss_breakdown.py" ]]; then
      python3 -m lora_analysis pierderi \
        "${RUN_DIR}/capture_summary.csv" \
        --output "${PLOT_DIR}/loss_breakdown" \
        2>&1 | tee -a "${RUN_DIR}/logs/analysis.log"
    elif [[ -f "packet_loss_breakdown.py" ]]; then
      python3 packet_loss_breakdown.py \
        "${RUN_DIR}/capture_summary.csv" \
        --output "${PLOT_DIR}/loss_breakdown" \
        2>&1 | tee -a "${RUN_DIR}/logs/analysis.log"
    else
      echo -e "${YELLOW}[WARN] packet_loss_breakdown.py not found, skipping${NC}"
    fi
    
    echo -e "${GREEN}Analysis complete!${NC}"
    echo -e "  Plots saved to: ${PLOT_DIR}"
  elif [[ -f "analyze.py" ]]; then
    python3 analyze.py \
      --input "${RUN_DIR}" \
      --output "${PLOT_DIR}" \
      --scenario capture \
      --profile "${ANALYSIS_PROFILE}" \
      2>&1 | tee "${RUN_DIR}/logs/analysis.log"
    
    echo -e "${GREEN}Analysis complete!${NC}"
    echo -e "  Plots saved to: ${PLOT_DIR}"
  else
    echo -e "${YELLOW}Warning: lora_analysis framework not found.${NC}"
    echo "Place lora_analysis/ folder or analyze.py in $(pwd)"
  fi
else
  echo ""
  echo "Skipping analysis (RUN_ANALYSIS=0)"
fi

echo ""
echo -e "${GREEN}Done!${NC}"
echo -e "  Simulation results: ${RUN_DIR}"
echo -e "  Analysis plots:     ${PLOT_DIR}"