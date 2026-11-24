#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# BASE SCENARIO: Single ED -> Single GW (Coverage Analysis)
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_base.sh

BASE SCENARIO (1 ED -> 1 GW):
  - Single end device transmitting to single gateway
  - Measures coverage and link quality without interference
  - Full parametric sweep: distance × SF × TP

Environment variables (optional):
  RUN_ANALYSIS=1|0         Run Python analysis at end (default: 1)
  ANALYSIS_PROFILE=minimal|standard|full
                           Amount of plots to generate (default: standard)
  NUM_JOBS=N               Parallel jobs (default: 10)
  RESULTS_DIR=path         Simulation output directory (default: results)
  PLOTS_DIR=path           Analysis output directory (default: plots)

Examples:
  ./run_base.sh
  ANALYSIS_PROFILE=full ./run_base.sh
  RUN_ANALYSIS=0 NUM_JOBS=20 ./run_base.sh
  PLOTS_DIR=analysis ./run_base.sh
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION
# =============================================================================
DISTANCES=(100 250 500 750 1000 1250 1500 2000 2500 3000 3200 3400 3600 3800 4000 5000 6000 7000 8000 9000 10000 12000 14000 16000 18000 20000)
SPREADING_FACTORS=(7 8 9 10 11 12)
TX_POWERS=(2 3 4 5 6 7 8 9 10 11 12 13 14)
PROPAGATION_MODELS=(0)

# Directories - SEPARATE simulation results from analysis output
RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_base_${TIMESTAMP}"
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

  # Ensure consistent cwd + runtime linker path under GNU parallel
  if [[ -n "${NS3_ROOT:-}" ]]; then cd "${NS3_ROOT}" || exit 1; fi
  if [[ "${EXPORT_LD_LIBRARY_PATH:-1}" == "1" ]]; then
    export LD_LIBRARY_PATH="${PWD}/build/lib:${PWD}/build/lib64:${LD_LIBRARY_PATH:-}"
  fi
  
  local MODEL_NAME
  MODEL_NAME="$(model_name "$MODEL")"
  
  local BASE="sim_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m"
  local SUMMARY_FILE="${RUN_DIR}/summaries/summary_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m.csv"
  local RSSI_SNR_FILE="${RUN_DIR}/rssi_snr/${BASE}_rssi_snr.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"
  
  if ./ns3 run "scratch/base/base \
      --distanceBetweenNodes=${DIST} \
      --initialSF=${SF} \
      --initialTP=${TP} \
      --propagationModel=${MODEL} \
      --packetSize=${PKT_SIZE:-15} \
      --outputFile=${SUMMARY_FILE} \
      --rssiSnrFile=${RSSI_SNR_FILE} ${EXTRA_SIM_ARGS:-}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}|${MODEL}|${TP}|${SF}|${DIST}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}|${MODEL}|${TP}|${SF}|${DIST}|${LOG_FILE}"
  fi
}

export -f run_single_sim
export -f model_name
export PKT_SIZE="${PKT_SIZE:-15}"
# Optional passthrough of extra scenario flags (e.g. randomness-ON validation:
# EXTRA_SIM_ARGS="--useShadowing=true --fadingModel=rayleigh"). Empty by
# default => byte-identical to the deterministic pre-validation behaviour.
export EXTRA_SIM_ARGS="${EXTRA_SIM_ARGS:-}"

# =============================================================================
# SETUP
# =============================================================================
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/rssi_snr" "${RUN_DIR}/summaries"

TOTAL=$((${#DISTANCES[@]} * ${#SPREADING_FACTORS[@]} * ${#TX_POWERS[@]} * ${#PROPAGATION_MODELS[@]}))

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}BASE SCENARIO: Single ED Coverage Analysis${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo "Configuration:"
echo "  Distances: ${#DISTANCES[@]} values (${DISTANCES[0]}m - ${DISTANCES[-1]}m)"
echo "  SF: ${SPREADING_FACTORS[*]}"
echo "  TX Power: ${TX_POWERS[0]} - ${TX_POWERS[-1]} dBm"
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
# Base scenario configuration
# Generated by run_base.sh at $(date)
SCENARIO=base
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
        echo "${MODEL} ${TP} ${SF} ${DIST} ${RUN_DIR} ${COUNTER} ${TOTAL}"
      done
    done
  done
done > "${JOB_LIST}"

# =============================================================================
# RUN PARALLEL SIMULATIONS (with automatic retries)
# =============================================================================
START_TIME=$(date +%s)

: "${MAX_RETRIES:=3}"         # how many total attempts (1 = no retry)
: "${RETRY_WAIT_SEC:=1}"      # sleep between attempts
: "${NS3_BUILD_ONCE:=1}"      # build once before running (recommended under GNU parallel)
: "${EXPORT_LD_LIBRARY_PATH:=1}"  # export LD_LIBRARY_PATH to find ns-3 shared libs

if [[ ! -x "./ns3" ]]; then
  echo -e "${RED}[ERROR] ./ns3 not found or not executable in $(pwd). Run this script from the ns-3 root (or fix the cd at the top).${NC}"
  exit 1
fi

# Anchor ns-3 root for GNU parallel subshells
NS3_ROOT="$PWD"
export NS3_ROOT


if [[ "${NS3_BUILD_ONCE}" == "1" ]]; then
  echo -e "${BLUE}Building ns-3 once before running jobs (NS3_BUILD_ONCE=1)...${NC}"
  ./ns3 build >/dev/null
fi

if [[ "${EXPORT_LD_LIBRARY_PATH}" == "1" ]]; then
  export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"
fi

echo -e "${BLUE}Starting ${TOTAL} simulations with ${NUM_JOBS} parallel jobs...${NC}"
echo -e "${BLUE}Retry policy: MAX_RETRIES=${MAX_RETRIES}, RETRY_WAIT_SEC=${RETRY_WAIT_SEC}s${NC}"

# Determine number of fields per job line dynamically (base=7, collision=10, capture=12, etc.)
JOB_NARGS=$(awk 'NF{print NF; exit}' "${JOB_LIST}")
PARALLEL_CMD="run_single_sim"
for ((i=1; i<=JOB_NARGS; i++)); do
  PARALLEL_CMD+=" {${i}}"
done

STATUS_LOG="${RUN_DIR}/logs/run_status.log"
: > "${STATUS_LOG}"

run_progress_printer() {
  while IFS='|' read -r STATUS COUNTER TOTAL MODEL SF TP DIST _REST; do
    local PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${MODEL} SF=${SF} TP=${TP} Dist=${DIST}m ${GREEN}✔${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${MODEL} SF=${SF} TP=${TP} Dist=${DIST}m ${RED}✗${NC}"
    fi
  done
}

extract_error_snippet() {
  local f="$1"
  if [[ ! -f "$f" ]]; then
    echo "[LOG_MISSING] $f"
    return 0
  fi
  # Prefer high-signal error lines; fallback to tail
  local hits
  hits=$(grep -Eiin 'error while loading shared libraries|cannot open shared object file|NS_FATAL|assert|Assertion|Segmentation fault|Aborted|terminate called|core dumped|not found|exit status|Command exited with non-zero status' "$f" | head -n 20 || true)
  if [[ -n "$hits" ]]; then
    echo "$hits"
  else
    echo "--- last 30 lines ---"
    tail -n 30 "$f" || true
  fi
}

build_retry_list_from_status() {
  local STATUS_FILE="$1"
  local FAILED_LIST="$2"
  local ERR_FILE="$3"
  local RETRY_LIST="$4"

  : > "${FAILED_LIST}"
  : > "${ERR_FILE}"
  : > "${RETRY_LIST}"

  local fail_count=0
  while IFS='|' read -r STATUS COUNTER TOTALX MODEL_NAME SF TP DIST MODEL_ID TP2 SF2 DIST2 LOG_FILE; do
    [[ -z "${STATUS:-}" ]] && continue
    if [[ "${STATUS}" != "FAILED" ]]; then
      continue
    fi

    fail_count=$((fail_count + 1))

    # Store compact job key
    echo "${MODEL_ID} ${TP2} ${SF2} ${DIST2}" >> "${FAILED_LIST}"

    # Record error snippet from the corresponding log
    echo "=== MODEL=${MODEL_NAME} SF=${SF} TP=${TP} DIST=${DIST} LOG=${LOG_FILE}" >> "${ERR_FILE}"
    extract_error_snippet "${LOG_FILE}" >> "${ERR_FILE}"
    echo "" >> "${ERR_FILE}"
  done < "${STATUS_FILE}"

  if (( fail_count == 0 )); then
    return 1
  fi

  # Build a clean retry list with fresh counters/total for progress reporting
  local total_retry="${fail_count}"
  local c=0
  while read -r M TPX SFX DX; do
    c=$((c + 1))
    echo "${M} ${TPX} ${SFX} ${DX} ${RUN_DIR} ${c} ${total_retry}" >> "${RETRY_LIST}"
  done < "${FAILED_LIST}"

  return 0
}

run_job_list() {
  local LIST="$1"
  local ATTEMPT="$2"
  local N
  N=$(grep -cve '^\s*$' "${LIST}" || true)
  if (( N == 0 )); then
    return 0
  fi

  echo -e "${BLUE}Attempt ${ATTEMPT}: running ${N} job(s)...${NC}"

  if command -v parallel &> /dev/null; then
    CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
    cat "${LIST}" | parallel --joblog "$(cron_joblog run_parallel_base)" -j "${NUM_JOBS}" --colsep ' ' "${PARALLEL_CMD}" \
      | tee "${RUN_DIR}/logs/status_attempt${ATTEMPT}.txt" | tee -a "${STATUS_LOG}" | run_progress_printer
  else
    echo -e "${YELLOW}GNU Parallel not found, using xargs${NC}"
    cat "${LIST}" | xargs -P "${NUM_JOBS}" -n "${JOB_NARGS}" bash -c 'run_single_sim "$@"' _ \
      | tee "${RUN_DIR}/logs/status_attempt${ATTEMPT}.txt" | tee -a "${STATUS_LOG}" | run_progress_printer
  fi
}

# First attempt: run everything. Subsequent attempts: run only the remaining failed configs.
ATTEMPT=1
CUR_LIST="${JOB_LIST}"

while (( ATTEMPT <= MAX_RETRIES )); do
  run_job_list "${CUR_LIST}" "${ATTEMPT}"


STATUS_FILE="${RUN_DIR}/logs/status_attempt${ATTEMPT}.txt"
FAILED_LIST="${RUN_DIR}/failed_jobs_attempt${ATTEMPT}.txt"
FAILED_ERRS="${RUN_DIR}/failed_errors_attempt${ATTEMPT}.txt"
RETRY_LIST="${RUN_DIR}/jobs_retry_attempt$((ATTEMPT + 1)).txt"

if build_retry_list_from_status "${STATUS_FILE}" "${FAILED_LIST}" "${FAILED_ERRS}" "${RETRY_LIST}"; then
  FAILED_COUNT=$(grep -cve '^\s*$' "${FAILED_LIST}" || true)

  echo -e "${YELLOW}Attempt ${ATTEMPT} complete: ${FAILED_COUNT} job(s) failed (see logs).${NC}"
  echo -e "${YELLOW}Failed job keys:   ${FAILED_LIST}${NC}"
  echo -e "${YELLOW}Error excerpts:    ${FAILED_ERRS}${NC}"

  if (( ATTEMPT == MAX_RETRIES )); then
    echo -e "${RED}Reached MAX_RETRIES=${MAX_RETRIES}. Not retrying further.${NC}"
    break
  fi

  echo -e "${BLUE}Retrying ${FAILED_COUNT} failed job(s) after ${RETRY_WAIT_SEC}s...${NC}"
  CUR_LIST="${RETRY_LIST}"
  ATTEMPT=$((ATTEMPT + 1))
  sleep "${RETRY_WAIT_SEC}"
  continue
else
  echo -e "${GREEN}All jobs in this attempt succeeded.${NC}"
  break
fi
done

# =============================================================================
# MERGE SUMMARIES
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/base_summary.csv"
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
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Simulation Complete!${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo "Summary files: ${SUMMARY_COUNT}/${TOTAL}"
echo "RSSI/SNR files: ${RSSI_SNR_COUNT}"
echo "Failed: ${FAILED}"
echo "Elapsed time: ${ELAPSED} seconds"
if (( TOTAL > 0 )); then
  echo "Average time per simulation: $((ELAPSED / TOTAL)) seconds"
fi

rm -f "${JOB_LIST}"

# =============================================================================
# AUTOMATIC ANALYSIS
# =============================================================================
: "${RUN_ANALYSIS:=1}"
: "${ANALYSIS_PROFILE:=standard}"

if [[ "${RUN_ANALYSIS}" == "1" ]]; then
  echo ""
  echo -e "${BLUE}Running analysis (scenario=base, profile=${ANALYSIS_PROFILE})...${NC}"
  
  mkdir -p "${PLOT_DIR}"
  
  # Use the new modular framework
  if [[ -d "lora_analysis" ]]; then
    python3 -m lora_analysis \
      --input "${RUN_DIR}" \
      --output "${PLOT_DIR}" \
      --scenario base \
      --profile "${ANALYSIS_PROFILE}" \
      2>&1 | tee "${RUN_DIR}/logs/analysis.log"
    
    # Packet loss breakdown visualization
    echo -e "${BLUE}Generating packet loss breakdown plots...${NC}"
    if [[ -f "lora_analysis/phy/packet_loss_breakdown.py" ]]; then
      python3 -m lora_analysis pierderi \
        "${RUN_DIR}/base_summary.csv" \
        --output "${PLOT_DIR}/loss_breakdown" \
        2>&1 | tee -a "${RUN_DIR}/logs/analysis.log"
    elif [[ -f "packet_loss_breakdown.py" ]]; then
      python3 packet_loss_breakdown.py \
        "${RUN_DIR}/base_summary.csv" \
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
      --scenario base \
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
