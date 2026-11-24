#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# ADROPT PAPER-REPRODUCTION SWEEP
#
# Reproduces the parameter axes of Coutaud, Heusse, Tourancheau,
# "Adaptive Data Rate for Multiple Gateways LoRaWAN Networks" (WiMob 2020).
#
# Swept axes:
#   - N_GATEWAYS   (paper: 1 / 3 / 8 — multi-GW aggregation stress test)
#   - SIM_HOURS    (paper Fig 4: DER over long horizons; we default 1/6/24)
#   - PER_MAX      (paper §V: fixed 0.3; we sweep 0.1/0.2/0.3 for sensitivity)
#   - FEC_MODES    (paper §VI: FEC on/off side-by-side for DER vs PLR)
#
# Fixed to paper defaults:
#   - nDevices=100, distance=4000m
#   - initialSF=12, initialTP=14 dBm
#   - fading=rayleigh, Jakes Doppler=80 Hz, 20 oscillators
#   - pktInterval=300s (15B every 5 min — paper workload)
#
# Output:
#   results/run_paper_TIMESTAMP/
#     config.txt                   — all fixed + swept parameters
#     paper_sweep.csv              — merged per-run summaries (one row per job)
#     summaries/<job>.csv          — per-job summary CSV
#     logs/<job>.log               — per-job stdout/stderr
#     logs/run_status.log          — parallel progress
#     simulation_config.json       — lora_analysis-compatible metadata
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_paper_sweep.sh [options]

ADROPT PAPER-REPRODUCTION SWEEP.

Environment variables (optional):
  NUM_JOBS=N               Parallel jobs (default: 8)
  N_GATEWAYS="..."         Gateway counts to sweep (default: "1 3 8")
  SIM_HOURS="..."          Simulation horizons in hours (default: "1 6 24")
  PER_MAX="..."            PERmax values to sweep (default: "0.1 0.2 0.3")
  FEC_MODES="..."          FEC on/off (default: "true false")

  N_DEVICES=N              End devices (default: 100)  — fixed axis
  DISTANCE=M               Deployment radius in m (default: 4000) — fixed axis
  INITIAL_SF=N             Initial SF (default: 12)
  INITIAL_TP=dBm           Initial TX power (default: 14)
  PKT_INTERVAL=SEC         Packet interval (default: 300)
  PKT_SIZE=BYTES           Payload bytes (default: 15)
  FADING_MODEL=name        rayleigh | nakagami | none (default: rayleigh)
  RAYLEIGH_DOPPLER_HZ=Hz   Jakes Doppler (default: 80)
  RAYLEIGH_OSCILLATORS=N   Jakes oscillator count (default: 20)
  HISTORY_RANGE=N          ADRopt history window (default: 20)
  FEC_WINDOW=N             FEC sliding-window size (default: 32)
  FEC_REDUNDANCY=N         FEC redundancy ratio (default: 2)

  RUN_ANALYSIS=1|0         Invoke lora_analysis at the end (default: 1)
  ANALYSIS_PROFILE=<name>  minimal|standard|full|adropt (default: standard)
  RESULTS_DIR=path         Output root (default: results)
  PLOTS_DIR=path           Analysis output root (default: plots)

Examples:
  ./run_paper_sweep.sh
  SIM_HOURS="1 6" PER_MAX="0.3" FEC_MODES="true" ./run_paper_sweep.sh
  N_GATEWAYS="1 2 3 4 6 8" NUM_JOBS=16 ./run_paper_sweep.sh
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION
# =============================================================================
read -ra N_GATEWAYS <<< "${N_GATEWAYS:-1 3 8}"
read -ra SIM_HOURS  <<< "${SIM_HOURS:-1 6 24}"
read -ra PER_MAX    <<< "${PER_MAX:-0.1 0.2 0.3}"
read -ra FEC_MODES  <<< "${FEC_MODES:-true false}"
read -ra TX_POWERS  <<< "${TX_POWERS:-14}"
read -ra ADR_TYPES  <<< "${ADR_TYPES:-ns3::AdrOptComponent}"

N_DEVICES=${N_DEVICES:-100}
DISTANCE=${DISTANCE:-4000}
INITIAL_SF=${INITIAL_SF:-12}
INITIAL_TP=${INITIAL_TP:-14}
FRAME_LOG=${FRAME_LOG:-1}
PKT_INTERVAL=${PKT_INTERVAL:-300}
PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ:-80}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS:-20}
HISTORY_RANGE=${HISTORY_RANGE:-20}
FEC_WINDOW=${FEC_WINDOW:-128}       # Paper: "spread over 128 frames"
FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
NUM_JOBS=${NUM_JOBS:-8}

RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_paper_${TIMESTAMP}"
RUN_DIR="${RESULTS_DIR}/${RUN_ID}"
PLOT_DIR="${PLOTS_DIR}/${RUN_ID}"

# =============================================================================
# PER-JOB EXECUTION
# =============================================================================
run_single_sim() {
  local NGW=$1
  local SIM_H=$2
  local PMAX=$3
  local FEC=$4
  local TXP=$5
  local ADR=$6
  local RUN_DIR=$7
  local COUNTER=$8
  local TOTAL=$9

  if [[ -n "${NS3_ROOT:-}" ]]; then cd "${NS3_ROOT}" || exit 1; fi
  if [[ "${EXPORT_LD_LIBRARY_PATH:-1}" == "1" ]]; then
    export LD_LIBRARY_PATH="${PWD}/build/lib:${PWD}/build/lib64:${LD_LIBRARY_PATH:-}"
  fi

  local SIM_TIME_S=$(awk -v h="${SIM_H}" 'BEGIN{printf "%.0f", h*3600}')
  local FEC_TAG
  FEC_TAG=$([ "${FEC}" == "true" ] && echo "fec" || echo "nofec")
  # PMAX uses dots; replace with `p` for filename safety
  local PMAX_TAG="${PMAX//./p}"
  # ADR type short tag for filenames
  local ADR_TAG
  ADR_TAG=$(echo "${ADR}" | sed 's/ns3:://;s/Component//' | tr '[:upper:]' '[:lower:]')
  local BASE="${ADR_TAG}_gw${NGW}_h${SIM_H}_per${PMAX_TAG}_${FEC_TAG}_tp${TXP}"
  local OUTPUT_FILE="${RUN_DIR}/summaries/${BASE}.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"
  local FRAME_LOG_ARG=""
  if [[ "${FRAME_LOG:-1}" == "1" ]]; then
    FRAME_LOG_ARG="--frameLogFile=${RUN_DIR}/frame_logs/${BASE}_frames.csv"
  fi

  if ./ns3 run "scratch/adropt/adropt \
      --nDevices=${N_DEVICES} \
      --nGateways=${NGW} \
      --distanceBetweenNodes=${DISTANCE} \
      --simTime=${SIM_TIME_S} \
      --pktInterval=${PKT_INTERVAL} \
      --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} \
      --initialTP=${TXP} \
      --fadingModel=${FADING_MODEL} \
      --rayleighDopplerHz=${RAYLEIGH_DOPPLER_HZ} \
      --rayleighOscillators=${RAYLEIGH_OSCILLATORS} \
      --historyRange=${HISTORY_RANGE} \
      --perMax=${PMAX} \
      --adrType=${ADR} \
      --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} \
      --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${OUTPUT_FILE} \
      ${FRAME_LOG_ARG}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${ADR_TAG}|gw${NGW}|h${SIM_H}|per${PMAX}|${FEC_TAG}|tp${TXP}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${ADR_TAG}|gw${NGW}|h${SIM_H}|per${PMAX}|${FEC_TAG}|tp${TXP}|${LOG_FILE}"
  fi
}
export -f run_single_sim

# =============================================================================
# SETUP
# =============================================================================
if [[ -d "${RUN_DIR}" ]]; then rm -rf "${RUN_DIR}"; fi
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}/frame_logs"

TOTAL=$((${#N_GATEWAYS[@]} * ${#SIM_HOURS[@]} * ${#PER_MAX[@]} * ${#FEC_MODES[@]} * ${#TX_POWERS[@]} * ${#ADR_TYPES[@]}))

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}ADRopt paper-reproduction sweep (WiMob 2020)                ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""
echo "Sweep axes:"
echo "  ADR types:    ${ADR_TYPES[*]}"
echo "  nGateways:    ${N_GATEWAYS[*]}"
echo "  simHours:     ${SIM_HOURS[*]}"
echo "  PERmax:       ${PER_MAX[*]}"
echo "  FEC modes:    ${FEC_MODES[*]}"
echo "  TX powers:    ${TX_POWERS[*]} dBm"
echo ""
echo "Fixed:"
echo "  nDevices:     ${N_DEVICES}"
echo "  distance:     ${DISTANCE} m"
echo "  initialSF:    ${INITIAL_SF}"
echo "  fading:       ${FADING_MODEL} (fd=${RAYLEIGH_DOPPLER_HZ} Hz, osc=${RAYLEIGH_OSCILLATORS})"
echo "  pktInterval:  ${PKT_INTERVAL} s, payload=${PKT_SIZE} B"
echo "  historyRange: ${HISTORY_RANGE}"
echo "  fecWindow:    ${FEC_WINDOW}, redundancy=${FEC_REDUNDANCY}"
echo "  frameLog:     ${FRAME_LOG}"
echo ""
echo "Total jobs:    ${TOTAL} (parallel ${NUM_JOBS})"
echo "Output:        ${RUN_DIR}"
echo ""

# =============================================================================
# SAVE CONFIG
# =============================================================================
cat > "${RUN_DIR}/config.txt" <<EOF
# ADRopt paper-reproduction sweep
# Generated by run_paper_sweep.sh at $(date)
SCENARIO=adropt-paper
N_GATEWAYS=(${N_GATEWAYS[*]})
SIM_HOURS=(${SIM_HOURS[*]})
PER_MAX=(${PER_MAX[*]})
FEC_MODES=(${FEC_MODES[*]})
TX_POWERS=(${TX_POWERS[*]})
N_DEVICES=${N_DEVICES}
DISTANCE=${DISTANCE}
INITIAL_SF=${INITIAL_SF}
PKT_INTERVAL=${PKT_INTERVAL}
PKT_SIZE=${PKT_SIZE}
FADING_MODEL=${FADING_MODEL}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS}
HISTORY_RANGE=${HISTORY_RANGE}
FEC_WINDOW=${FEC_WINDOW}
FEC_REDUNDANCY=${FEC_REDUNDANCY}
EOF
echo -e "${GREEN}Saved configuration to ${RUN_DIR}/config.txt${NC}"

# =============================================================================
# GENERATE JOB LIST
# =============================================================================
JOB_LIST="${RUN_DIR}/jobs.txt"
COUNTER=0
for NGW in "${N_GATEWAYS[@]}"; do
  for SIM_H in "${SIM_HOURS[@]}"; do
    for PMAX in "${PER_MAX[@]}"; do
      for FEC in "${FEC_MODES[@]}"; do
        for TXP in "${TX_POWERS[@]}"; do
          for ADR in "${ADR_TYPES[@]}"; do
            COUNTER=$((COUNTER + 1))
            echo "${NGW} ${SIM_H} ${PMAX} ${FEC} ${TXP} ${ADR} ${RUN_DIR} ${COUNTER} ${TOTAL}"
          done
        done
      done
    done
  done
done > "${JOB_LIST}"

# =============================================================================
# BUILD + RUN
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
export N_DEVICES DISTANCE INITIAL_SF PKT_INTERVAL PKT_SIZE
export FADING_MODEL RAYLEIGH_DOPPLER_HZ RAYLEIGH_OSCILLATORS HISTORY_RANGE
export FEC_WINDOW FEC_REDUNDANCY FRAME_LOG
export INITIAL_TP

if [[ "${NS3_BUILD_ONCE}" == "1" ]]; then
  echo -e "${BLUE}Building ns-3 (NS3_BUILD_ONCE=1)...${NC}"
  ./ns3 build >/dev/null
fi

if [[ "${EXPORT_LD_LIBRARY_PATH}" == "1" ]]; then
  export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"
fi

echo -e "${BLUE}Starting ${TOTAL} simulations with ${NUM_JOBS} parallel jobs...${NC}"
JOB_NARGS=9

STATUS_LOG="${RUN_DIR}/logs/run_status.log"
: > "${STATUS_LOG}"

run_progress_printer() {
  while IFS='|' read -r STATUS COUNTER TOTAL L1 L2 L3 L4 L5 L6 _REST; do
    local PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${L1} ${L2} ${L3} ${L4} ${L5} ${L6} ${GREEN}✔${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${L1} ${L2} ${L3} ${L4} ${L5} ${L6} ${RED}✗${NC}"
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
  local RETRY_LIST="$2"
  local ERR_FILE="$3"
  : > "${RETRY_LIST}"
  : > "${ERR_FILE}"
  local fail_count=0
  while IFS='|' read -r STATUS COUNTER TOTALX L1 L2 L3 L4 L5 L6 LOG_FILE; do
    [[ -z "${STATUS:-}" ]] && continue
    [[ "${STATUS}" != "FAILED" ]] && continue
    fail_count=$((fail_count + 1))
    echo "=== ${L1} ${L2} ${L3} ${L4} ${L5} ${L6} LOG=${LOG_FILE}" >> "${ERR_FILE}"
    extract_error_snippet "${LOG_FILE}" >> "${ERR_FILE}"
    echo "" >> "${ERR_FILE}"
  done < "${STATUS_FILE}"
  if (( fail_count == 0 )); then return 1; fi
  local c=0
  while IFS='|' read -r STATUS COUNTER TOTALX L1 L2 L3 L4 L5 L6 LOG_FILE; do
    [[ -z "${STATUS:-}" ]] && continue
    [[ "${STATUS}" != "FAILED" ]] && continue
    c=$((c + 1))
    local NGW SIM_H PMAX FEC_VAL TXP_VAL ADR_VAL
    NGW=$(echo "$L2" | sed 's/gw//')
    SIM_H=$(echo "$L3" | sed 's/h//')
    PMAX=$(echo "$L4" | sed 's/per//')
    FEC_VAL=$([ "$L5" == "fec" ] && echo "true" || echo "false")
    TXP_VAL=$(echo "$L6" | sed 's/tp//')
    # Reconstruct ADR type from tag
    ADR_VAL="ns3::AdrOptComponent"
    if [[ "$L1" == "adr" ]]; then ADR_VAL="ns3::AdrComponent"; fi
    echo "${NGW} ${SIM_H} ${PMAX} ${FEC_VAL} ${TXP_VAL} ${ADR_VAL} ${RUN_DIR} ${c} ${fail_count}" >> "${RETRY_LIST}"
  done < "${STATUS_FILE}"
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
    cat "${LIST}" | parallel --joblog "$(cron_joblog run_paper_sweep)" -j "${NUM_JOBS}" --colsep ' ' \
      run_single_sim {1} {2} {3} {4} {5} {6} {7} {8} {9} \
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
  RETRY_LIST="${RUN_DIR}/jobs_retry_attempt$((ATTEMPT + 1)).txt"
  FAILED_ERRS="${RUN_DIR}/failed_errors_attempt${ATTEMPT}.txt"
  if build_retry_list_from_status "${STATUS_FILE}" "${RETRY_LIST}" "${FAILED_ERRS}"; then
    FAILED_COUNT=$(grep -cve '^\s*$' "${RETRY_LIST}" || true)
    echo -e "${YELLOW}Attempt ${ATTEMPT}: ${FAILED_COUNT} job(s) failed. Error excerpts: ${FAILED_ERRS}${NC}"
    if (( ATTEMPT == MAX_RETRIES )); then
      echo -e "${RED}Reached MAX_RETRIES=${MAX_RETRIES}. Not retrying.${NC}"
      break
    fi
    CUR_LIST="${RETRY_LIST}"
    ATTEMPT=$((ATTEMPT + 1))
    sleep "${RETRY_WAIT_SEC}"
  else
    echo -e "${GREEN}All jobs succeeded.${NC}"
    break
  fi
done

# =============================================================================
# MERGE INTO paper_sweep.csv
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/paper_sweep.csv"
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
echo -e "${GREEN}Paper sweep complete${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo "Summary files: ${SUMMARY_COUNT}/${TOTAL}"
echo "Failed:        ${FAILED}"
echo "Elapsed time:  ${ELAPSED} s"
if [[ -f "${COMBINED_SUMMARY}" ]]; then
  echo ""
  echo -e "${GREEN}Preview (first 6 rows):${NC}"
  echo "  $(head -1 "${COMBINED_SUMMARY}")"
  echo "  ---"
  tail -n +2 "${COMBINED_SUMMARY}" | head -6 | while read -r line; do
    echo "  ${line}"
  done
fi

rm -f "${JOB_LIST}"

# =============================================================================
# ANALYSIS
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
echo -e "  Merged CSV:         ${COMBINED_SUMMARY}"
echo -e "  Analysis plots:     ${PLOT_DIR}"
