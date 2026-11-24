#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# ADROPT SCENARIO: N EDs -> K GWs (Macrodiversity + Inter-Packet FEC)
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_poc_parallel-adropt.sh [options]

ADROPT SCENARIO (N end-devices, K gateways):
  - ADRopt network-controller selects [SF, NbTrans] to meet PERmax
  - Optional inter-packet FEC layer tracks post-FEC DER
  - Sweeps nDevices x nGateways x fec (on/off)

Environment variables (optional):
  NUM_JOBS=N               Parallel jobs (default: 8)
  N_DEVICES="..."          Space-separated list of device counts (default: "5 10 20 50")
  N_GATEWAYS="..."         Space-separated list of gateway counts (default: "1 2 4 8")
  DISTANCES="..."          Space-separated list of deployment radii in m (default: "4000")
  FEC_MODES="..."          "true false" or "true" or "false" (default: "true false")
  SIM_TIME=N               Simulation time in seconds (default: 21600 = 6 h)
  PKT_INTERVAL=N           Packet interval in seconds (default: 300)
  INITIAL_SF=N             Initial spreading factor 7..12 (default: 12)
  INITIAL_TP=N             Initial TX power in dBm (default: 14)
  FADING_MODEL=name        rayleigh | nakagami | none (default: rayleigh)
  RAYLEIGH_DOPPLER_HZ=N    Jakes Doppler frequency in Hz (default: 80)
  RAYLEIGH_OSCILLATORS=N   Jakes oscillator count (default: 20)
  PER_MAX=X                ADRopt PERmax threshold
                           (default: auto = 0.3 with FEC, 0.01 without FEC)
  HISTORY_RANGE=N          ADRopt history window (default: 20)
  OPTIMIZE_TX_POWER=1|0    Enable non-paper TxPower search extension (default: 0)
  FEC_WINDOW=N             FEC sliding-window size (default: 32)
  FEC_REDUNDANCY=N         FEC redundancy ratio (default: 2)
  RUN_ANALYSIS=1|0         Run Python analysis at end (default: 1)
  ANALYSIS_PROFILE=minimal|standard|full (default: standard)
  RESULTS_DIR=path         Simulation output directory (default: results)
  PLOTS_DIR=path           Analysis output directory (default: plots)

Examples:
  ./run_poc_parallel-adropt.sh
  N_DEVICES="10 20" N_GATEWAYS="2 4" ./run_poc_parallel-adropt.sh
  FEC_MODES="true" SIM_TIME=7200 ./run_poc_parallel-adropt.sh
  NUM_JOBS=4 DISTANCES="2000 4000 6000" ./run_poc_parallel-adropt.sh
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION
# =============================================================================
read -ra N_DEVICES     <<< "${N_DEVICES:-5 10 20 50}"
read -ra N_GATEWAYS    <<< "${N_GATEWAYS:-1 2 4 8}"
read -ra DISTANCES     <<< "${DISTANCES:-4000}"
read -ra FEC_MODES     <<< "${FEC_MODES:-true false}"

SIM_TIME=${SIM_TIME:-21600}
PKT_INTERVAL=${PKT_INTERVAL:-300}
INITIAL_SF=${INITIAL_SF:-12}
INITIAL_TP=${INITIAL_TP:-14}
FADING_MODEL=${FADING_MODEL:-rayleigh}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ:-80}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS:-20}
PER_MAX=${PER_MAX:-}
HISTORY_RANGE=${HISTORY_RANGE:-20}
OPTIMIZE_TX_POWER=${OPTIMIZE_TX_POWER:-0}
FEC_WINDOW=${FEC_WINDOW:-32}
FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
FRAME_LOG=${FRAME_LOG:-1}

RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_adropt_${TIMESTAMP}"
RUN_DIR="${RESULTS_DIR}/${RUN_ID}"
PLOT_DIR="${PLOTS_DIR}/${RUN_ID}"
NUM_JOBS=${NUM_JOBS:-8}

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
run_single_sim() {
  local NDEV=$1
  local NGW=$2
  local DIST=$3
  local FEC=$4
  local RUN_DIR=$5
  local COUNTER=$6
  local TOTAL=$7

  if [[ -n "${NS3_ROOT:-}" ]]; then cd "${NS3_ROOT}" || exit 1; fi
  if [[ "${EXPORT_LD_LIBRARY_PATH:-1}" == "1" ]]; then
    export LD_LIBRARY_PATH="${PWD}/build/lib:${PWD}/build/lib64:${LD_LIBRARY_PATH:-}"
  fi

  local FEC_TAG
  FEC_TAG=$([ "${FEC}" == "true" ] && echo "fec" || echo "nofec")
  local BASE="adropt_dev${NDEV}_gw${NGW}_dist${DIST}_${FEC_TAG}"
  local OUTPUT_FILE="${RUN_DIR}/summaries/${BASE}.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"
  local EXTRA_ARGS=()

  if [[ "${FRAME_LOG:-1}" == "1" ]]; then
    EXTRA_ARGS+=("--frameLogFile=${RUN_DIR}/frame_logs/${BASE}_frames.csv")
  fi

  if [[ -n "${PER_MAX}" ]]; then
    EXTRA_ARGS+=("--perMax=${PER_MAX}")
  fi

  if ./ns3 run "scratch/adropt/adropt \
      --nDevices=${NDEV} \
      --nGateways=${NGW} \
      --distanceBetweenNodes=${DIST} \
      --simTime=${SIM_TIME} \
      --pktInterval=${PKT_INTERVAL} \
      --initialSF=${INITIAL_SF} \
      --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} \
      --rayleighDopplerHz=${RAYLEIGH_DOPPLER_HZ} \
      --rayleighOscillators=${RAYLEIGH_OSCILLATORS} \
      --historyRange=${HISTORY_RANGE} \
      --optimizeTxPower=$([ "${OPTIMIZE_TX_POWER}" == "1" ] && echo true || echo false) \
      --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} \
      --fecRedundancy=${FEC_REDUNDANCY} \
      ${EXTRA_ARGS[*]} \
      --outputFile=${OUTPUT_FILE}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|dev${NDEV}|gw${NGW}|dist${DIST}|${FEC_TAG}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|dev${NDEV}|gw${NGW}|dist${DIST}|${FEC_TAG}|${LOG_FILE}"
  fi
}

export -f run_single_sim

# =============================================================================
# SETUP
# =============================================================================
if [[ -d "${RUN_DIR}" ]]; then
  rm -rf "${RUN_DIR}"
fi
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}/frame_logs"

TOTAL=$((${#N_DEVICES[@]} * ${#N_GATEWAYS[@]} * ${#DISTANCES[@]} * ${#FEC_MODES[@]}))

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}ADRopt Scenario: Multi-Gateway LoRaWAN with FEC             ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""
echo "Sweep:"
echo "  End devices:  ${N_DEVICES[*]}"
echo "  Gateways:     ${N_GATEWAYS[*]}"
echo "  Distances(m): ${DISTANCES[*]}"
echo "  FEC modes:    ${FEC_MODES[*]}"
echo ""
echo "Fixed parameters:"
echo "  simTime:      ${SIM_TIME} s"
echo "  pktInterval:  ${PKT_INTERVAL} s"
echo "  initialSF:    ${INITIAL_SF}"
echo "  initialTP:    ${INITIAL_TP} dBm"
echo "  fadingModel:  ${FADING_MODEL}"
echo "  rayleigh fd:  ${RAYLEIGH_DOPPLER_HZ} Hz"
echo "  jakes osc:    ${RAYLEIGH_OSCILLATORS}"
echo "  PERmax:       ${PER_MAX:-auto}"
echo "  historyRange: ${HISTORY_RANGE}"
echo "  optimizePtx:  ${OPTIMIZE_TX_POWER}"
echo "  fecWindow:    ${FEC_WINDOW}"
echo "  fecRedundancy:${FEC_REDUNDANCY}"
echo ""
echo "Output directories:"
echo "  Simulation results: ${RUN_DIR}"
echo "  Analysis plots:     ${PLOT_DIR}"
echo ""
echo "Total simulations: ${TOTAL}"
echo "Parallel jobs:     ${NUM_JOBS}"
echo ""

# =============================================================================
# SAVE CONFIGURATION
# =============================================================================
cat > "${RUN_DIR}/config.txt" <<EOF
# ADRopt scenario configuration
# Generated by run_poc_parallel-adropt.sh at $(date)
SCENARIO=adropt
N_DEVICES=(${N_DEVICES[*]})
N_GATEWAYS=(${N_GATEWAYS[*]})
DISTANCES=(${DISTANCES[*]})
FEC_MODES=(${FEC_MODES[*]})
SIM_TIME=${SIM_TIME}
PKT_INTERVAL=${PKT_INTERVAL}
INITIAL_SF=${INITIAL_SF}
INITIAL_TP=${INITIAL_TP}
FADING_MODEL=${FADING_MODEL}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS}
PER_MAX=${PER_MAX:-auto}
HISTORY_RANGE=${HISTORY_RANGE}
OPTIMIZE_TX_POWER=${OPTIMIZE_TX_POWER}
FEC_WINDOW=${FEC_WINDOW}
FEC_REDUNDANCY=${FEC_REDUNDANCY}
EOF
echo -e "${GREEN}Saved configuration to ${RUN_DIR}/config.txt${NC}"

# =============================================================================
# GENERATE JOB LIST
# =============================================================================
JOB_LIST="${RUN_DIR}/jobs.txt"
COUNTER=0

for NDEV in "${N_DEVICES[@]}"; do
  for NGW in "${N_GATEWAYS[@]}"; do
    for DIST in "${DISTANCES[@]}"; do
      for FEC in "${FEC_MODES[@]}"; do
        COUNTER=$((COUNTER + 1))
        echo "${NDEV} ${NGW} ${DIST} ${FEC} ${RUN_DIR} ${COUNTER} ${TOTAL}"
      done
    done
  done
done > "${JOB_LIST}"

# =============================================================================
# BUILD AND RUN
# =============================================================================
START_TIME=$(date +%s)

: "${MAX_RETRIES:=3}"
: "${RETRY_WAIT_SEC:=1}"
: "${NS3_BUILD_ONCE:=1}"
: "${EXPORT_LD_LIBRARY_PATH:=1}"

if [[ ! -x "./ns3" ]]; then
  echo -e "${RED}[ERROR] ./ns3 not found. Run from the ns-3 root directory.${NC}"
  exit 1
fi

NS3_ROOT="$PWD"
export NS3_ROOT
export SIM_TIME PKT_INTERVAL INITIAL_SF INITIAL_TP FADING_MODEL RAYLEIGH_DOPPLER_HZ
export RAYLEIGH_OSCILLATORS PER_MAX HISTORY_RANGE FEC_WINDOW FEC_REDUNDANCY FRAME_LOG

if [[ "${NS3_BUILD_ONCE}" == "1" ]]; then
  echo -e "${BLUE}Building ns-3 (NS3_BUILD_ONCE=1)...${NC}"
  ./ns3 build >/dev/null
fi

if [[ "${EXPORT_LD_LIBRARY_PATH}" == "1" ]]; then
  export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"
fi

echo -e "${BLUE}Starting ${TOTAL} simulations with ${NUM_JOBS} parallel jobs...${NC}"

JOB_NARGS=7  # NDEV NGW DIST FEC RUN_DIR COUNTER TOTAL

STATUS_LOG="${RUN_DIR}/logs/run_status.log"
: > "${STATUS_LOG}"

run_progress_printer() {
  while IFS='|' read -r STATUS COUNTER TOTAL LABEL1 LABEL2 LABEL3 LABEL4 _REST; do
    local PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${LABEL1} ${LABEL2} ${LABEL3} ${LABEL4} ${GREEN}✔${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${LABEL1} ${LABEL2} ${LABEL3} ${LABEL4} ${RED}✗${NC}"
    fi
  done
}

extract_error_snippet() {
  local f="$1"
  if [[ ! -f "$f" ]]; then echo "[LOG_MISSING] $f"; return 0; fi
  local hits
  hits=$(grep -Eiin 'error|NS_FATAL|assert|Segmentation fault|Aborted|terminate|core dumped|not found' "$f" | head -n 20 || true)
  if [[ -n "$hits" ]]; then echo "$hits"; else echo "--- last 30 lines ---"; tail -n 30 "$f" || true; fi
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
  while IFS='|' read -r STATUS COUNTER TOTALX L1 L2 L3 L4 LOG_FILE; do
    [[ -z "${STATUS:-}" ]] && continue
    [[ "${STATUS}" != "FAILED" ]] && continue
    fail_count=$((fail_count + 1))
    echo "=== ${L1} ${L2} ${L3} ${L4} LOG=${LOG_FILE}" >> "${ERR_FILE}"
    extract_error_snippet "${LOG_FILE}" >> "${ERR_FILE}"
    echo "" >> "${ERR_FILE}"
  done < "${STATUS_FILE}"

  if (( fail_count == 0 )); then return 1; fi

  # Rebuild retry job list from failed status lines
  local c=0
  while IFS='|' read -r STATUS COUNTER TOTALX L1 L2 L3 L4 LOG_FILE; do
    [[ -z "${STATUS:-}" ]] && continue
    [[ "${STATUS}" != "FAILED" ]] && continue
    c=$((c + 1))
    # Parse labels: dev<N> gw<K> dist<D> fec|nofec
    local NDEV NGW DIST FEC_VAL
    NDEV=$(echo "$L1" | sed 's/dev//')
    NGW=$(echo "$L2" | sed 's/gw//')
    DIST=$(echo "$L3" | sed 's/dist//')
    FEC_VAL=$([ "$L4" == "fec" ] && echo "true" || echo "false")
    echo "${NDEV} ${NGW} ${DIST} ${FEC_VAL} ${RUN_DIR} ${c} ${fail_count}" >> "${RETRY_LIST}"
  done < "${STATUS_FILE}"

  echo "${FAILED_LIST}" > /dev/null
  return 0
}

run_job_list() {
  local LIST="$1"
  local ATTEMPT="$2"
  local N
  N=$(grep -cve '^\s*$' "${LIST}" || true)
  if (( N == 0 )); then return 0; fi

  echo -e "${BLUE}Attempt ${ATTEMPT}: running ${N} job(s)...${NC}"

  if command -v parallel &> /dev/null; then
    CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
    cat "${LIST}" | parallel --joblog "$(cron_joblog run_poc_parallel-adropt)" -j "${NUM_JOBS}" --colsep ' ' \
      run_single_sim {1} {2} {3} {4} {5} {6} {7} \
      | tee "${RUN_DIR}/logs/status_attempt${ATTEMPT}.txt" \
      | tee -a "${STATUS_LOG}" \
      | run_progress_printer
  else
    echo -e "${YELLOW}GNU Parallel not found, using xargs${NC}"
    cat "${LIST}" | xargs -P "${NUM_JOBS}" -n "${JOB_NARGS}" bash -c 'run_single_sim "$@"' _ \
      | tee "${RUN_DIR}/logs/status_attempt${ATTEMPT}.txt" \
      | tee -a "${STATUS_LOG}" \
      | run_progress_printer
  fi
}

ATTEMPT=1
CUR_LIST="${JOB_LIST}"

while (( ATTEMPT <= MAX_RETRIES )); do
  run_job_list "${CUR_LIST}" "${ATTEMPT}"

  STATUS_FILE="${RUN_DIR}/logs/status_attempt${ATTEMPT}.txt"
  FAILED_LIST="${RUN_DIR}/failed_jobs_attempt${ATTEMPT}.txt"
  FAILED_ERRS="${RUN_DIR}/failed_errors_attempt${ATTEMPT}.txt"
  RETRY_LIST="${RUN_DIR}/jobs_retry_attempt$((ATTEMPT + 1)).txt"

  if build_retry_list_from_status "${STATUS_FILE}" "${FAILED_LIST}" "${FAILED_ERRS}" "${RETRY_LIST}"; then
    FAILED_COUNT=$(grep -cve '^\s*$' "${RETRY_LIST}" || true)
    echo -e "${YELLOW}Attempt ${ATTEMPT}: ${FAILED_COUNT} job(s) failed.${NC}"
    echo -e "${YELLOW}Error excerpts: ${FAILED_ERRS}${NC}"

    if (( ATTEMPT == MAX_RETRIES )); then
      echo -e "${RED}Reached MAX_RETRIES=${MAX_RETRIES}. Not retrying.${NC}"
      break
    fi

    echo -e "${BLUE}Retrying ${FAILED_COUNT} failed job(s) after ${RETRY_WAIT_SEC}s...${NC}"
    CUR_LIST="${RETRY_LIST}"
    ATTEMPT=$((ATTEMPT + 1))
    sleep "${RETRY_WAIT_SEC}"
  else
    echo -e "${GREEN}All jobs succeeded.${NC}"
    break
  fi
done

# =============================================================================
# MERGE SUMMARIES
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/adropt_summary.csv"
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
FAILED=$((TOTAL - SUMMARY_COUNT))
if (( FAILED < 0 )); then FAILED=0; fi

echo ""
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Simulation Complete!${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo "Summary files: ${SUMMARY_COUNT}/${TOTAL}"
echo "Failed:        ${FAILED}"
echo "Elapsed time:  ${ELAPSED} seconds"

if [[ -f "${COMBINED_SUMMARY}" ]]; then
  echo ""
  echo -e "${GREEN}Quick preview (first 10 rows):${NC}"
  echo "  $(head -1 "${COMBINED_SUMMARY}")"
  echo "  ---"
  tail -n +2 "${COMBINED_SUMMARY}" | head -10 | while read -r line; do
    echo "  ${line}"
  done
fi

rm -f "${JOB_LIST}"

# =============================================================================
# AUTOMATIC ANALYSIS
# =============================================================================
: "${RUN_ANALYSIS:=1}"
: "${ANALYSIS_PROFILE:=standard}"

if [[ "${RUN_ANALYSIS}" == "1" ]]; then
  echo ""
  echo -e "${BLUE}Running analysis (scenario=adropt, profile=${ANALYSIS_PROFILE})...${NC}"
  mkdir -p "${PLOT_DIR}"

  if [[ -d "lora_analysis" ]]; then
    python3 -m lora_analysis \
      --input "${RUN_DIR}" \
      --output "${PLOT_DIR}" \
      --scenario adropt \
      --profile "${ANALYSIS_PROFILE}" \
      2>&1 | tee "${RUN_DIR}/logs/analysis.log"
    echo -e "${GREEN}Analysis complete! Plots: ${PLOT_DIR}${NC}"
  else
    echo -e "${YELLOW}lora_analysis/ not found; skipping plots.${NC}"
  fi
else
  echo "Skipping analysis (RUN_ANALYSIS=0)"
fi

echo ""
echo -e "${GREEN}Done!${NC}"
echo -e "  Simulation results: ${RUN_DIR}"
echo -e "  Analysis plots:     ${PLOT_DIR}"
