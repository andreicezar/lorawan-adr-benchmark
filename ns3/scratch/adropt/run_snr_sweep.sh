#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# A1 – SYNTHETIC RAYLEIGH SNR SWEEP  (Coutaud et al. WiMob 2020, §VI)
#
# Paper description:
#   1 ED, fixed mean SNR per (ED,GW) pair, swept -30 … +10 dB (0.5 dB),
#   1/2/4/8 GWs, 5000 frames × 50 reps, i.i.d. Exp(1) fading per frame,
#   99% CI.  ADRopt vs ADR_TTN.
#
# ns-3 implementation:
#   Uses --meanSnrDb to compute ED-GW distance from the link budget.
#   Jakes fading at fd=80 Hz with pktInterval=300 s gives effectively
#   independent Rayleigh samples per frame.
#
# Swept axes:
#   MEAN_SNR_DB   default: -30 to +10 in 0.5 dB steps (paper-faithful)
#   N_GATEWAYS    default: 1 2 4 8
#   ADR_TYPES     default: ns3::AdrOptComponent ns3::AdrComponent
#   FEC_MODES     default: true false
#
# Fixed:
#   nDevices=1 (forced), initialSF=12, initialTP=14, Rayleigh fading
#   pktInterval=300 s, pktSize=15 B, historyRange=20
#   simTime=1500300 (~17.4 d ≈ 5001 frames, paper §VI: 5000 frames)
#   fecWindow=128 (paper §VI: "computed and spread over 128 frames")
#
# Paper uses 50 repeats for 99% CI; default here is 15.
# Override with REPEAT=50 for full paper reproduction.
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_snr_sweep.sh [options]

A1 – Synthetic Rayleigh SNR sweep (paper §VI).

Environment variables (optional):
  MEAN_SNR_DB="..."        Space-separated SNR values (default: -30 to +10 step 0.5)
  N_GATEWAYS="..."         Gateway counts (default: "1 2 4 8")
  ADR_TYPES="..."          ADR components (default: "ns3::AdrOptComponent ns3::AdrComponent")
  FEC_MODES="..."          FEC on/off (default: "true false")
  SIM_TIME=SEC             Simulation time in seconds (default: 1500300 ≈ 17.4 d)
  REPEAT=N                 Number of repeats per config (default: 15, paper: 50)
  NUM_JOBS=N               Parallel jobs (default: nproc)
  RESULTS_DIR=path         Output root (default: results)
  RUN_ANALYSIS=1|0         Run analysis afterwards (default: 1)
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION
# =============================================================================
# Default SNR range: -30 to +10 in 0.5 dB steps (paper §VI: 81 points)
if [[ -z "${MEAN_SNR_DB:-}" ]]; then
  MEAN_SNR_DB=()
  for snr in $(seq -30 0.5 10); do
    MEAN_SNR_DB+=("$snr")
  done
else
  read -ra MEAN_SNR_DB <<< "${MEAN_SNR_DB}"
fi

read -ra N_GATEWAYS <<< "${N_GATEWAYS:-1 2 4 8}"
read -ra ADR_TYPES  <<< "${ADR_TYPES:-ns3::AdrOptComponent ns3::AdrComponent}"
read -ra FEC_MODES  <<< "${FEC_MODES:-true false}"

SIM_TIME=${SIM_TIME:-1500300}       # ~17.4 d → ~5001 frames at 300 s (paper: 5000)
INITIAL_SF=${INITIAL_SF:-12}
INITIAL_TP=${INITIAL_TP:-14}
PKT_INTERVAL=${PKT_INTERVAL:-300}
PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ:-80}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS:-20}
HISTORY_RANGE=${HISTORY_RANGE:-20}
DEVICE_MARGIN=${DEVICE_MARGIN:-15}
FEC_WINDOW=${FEC_WINDOW:-128}       # Paper §VI: "spread over 128 frames"
FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
FRAME_LOG=${FRAME_LOG:-0}           # Set to 1 for per-frame CSV logs (~4 GB for 15 reps)
NUM_JOBS=${NUM_JOBS:-$(nproc 2>/dev/null || echo 8)}
REPEAT=${REPEAT:-5}                 # Paper uses 50; 5 repeats for practical CI

RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_snr_${TIMESTAMP}"
RUN_DIR="${RESULTS_DIR}/${RUN_ID}"
PLOT_DIR="${PLOTS_DIR}/${RUN_ID}"

# =============================================================================
# PER-JOB EXECUTION
# =============================================================================
run_single_sim() {
  local SNR=$1
  local NGW=$2
  local ADR=$3
  local FEC=$4
  local RUN_DIR=$5
  local COUNTER=$6
  local TOTAL=$7
  local REP=${8:-0}

  local FEC_TAG
  FEC_TAG=$([ "${FEC}" == "true" ] && echo "fec" || echo "nofec")
  local ADR_TAG
  ADR_TAG=$(echo "${ADR}" | sed 's/ns3:://;s/Component//' | tr '[:upper:]' '[:lower:]')
  # SNR tag: replace minus with 'm', dot with 'p'
  local SNR_TAG="${SNR//-/m}"
  SNR_TAG="${SNR_TAG//./p}"
  local BASE="${ADR_TAG}_snr${SNR_TAG}_gw${NGW}_${FEC_TAG}"
  if [[ "${REP}" -gt 0 ]]; then
    BASE="${BASE}_r${REP}"
  fi
  local OUTPUT_FILE="${RUN_DIR}/summaries/${BASE}.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"
  local FRAME_LOG_ARG=""
  if [[ "${FRAME_LOG:-0}" == "1" ]]; then
    FRAME_LOG_ARG="--frameLogFile=${RUN_DIR}/frame_logs/${BASE}_frames.csv"
  fi

  local RNG_RUN=$((REP + 1))
  local RNG_ARG="--rngRun=${RNG_RUN}"
  # EXTRA_ARGS (2026-10-03): argumente adaugate la fiecare rulare, implicit niciunul
  local EA=()
  [[ -n "${EXTRA_ARGS:-}" ]] && read -r -a EA <<< "${EXTRA_ARGS}"

  if "${NS3_BINARY}" \
      --meanSnrDb=${SNR} \
      --nGateways=${NGW} \
      --simTime=${SIM_TIME} \
      --pktInterval=${PKT_INTERVAL} \
      --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} \
      --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} \
      --rayleighDopplerHz=${RAYLEIGH_DOPPLER_HZ} \
      --rayleighOscillators=${RAYLEIGH_OSCILLATORS} \
      --historyRange=${HISTORY_RANGE} \
      --deviceMargin=${DEVICE_MARGIN} \
      --adrType=${ADR} \
      --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} \
      --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${OUTPUT_FILE} \
      ${RNG_ARG} \
      ${FRAME_LOG_ARG} "${EA[@]}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${ADR_TAG}|snr${SNR_TAG}|gw${NGW}|${FEC_TAG}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${ADR_TAG}|snr${SNR_TAG}|gw${NGW}|${FEC_TAG}|${LOG_FILE}"
  fi
}
export -f run_single_sim

# =============================================================================
# SETUP
# =============================================================================
if [[ -d "${RUN_DIR}" ]]; then rm -rf "${RUN_DIR}"; fi
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}/frame_logs"

TOTAL=$((${#MEAN_SNR_DB[@]} * ${#N_GATEWAYS[@]} * ${#ADR_TYPES[@]} * ${#FEC_MODES[@]} * REPEAT))

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}A1 – Synthetic Rayleigh SNR sweep (WiMob 2020 §VI)         ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""
echo "Sweep axes:"
echo "  meanSnrDb:    ${MEAN_SNR_DB[*]}"
echo "  nGateways:    ${N_GATEWAYS[*]}"
echo "  ADR types:    ${ADR_TYPES[*]}"
echo "  FEC modes:    ${FEC_MODES[*]}"
echo ""
echo "Fixed:"
echo "  nDevices:     1 (forced by meanSnrDb mode)"
echo "  simTime:      ${SIM_TIME} s (~$((SIM_TIME / 86400))d, ~$((SIM_TIME / PKT_INTERVAL)) frames)"
echo "  initialSF:    ${INITIAL_SF}"
echo "  initialTP:    ${INITIAL_TP} dBm"
echo "  fading:       ${FADING_MODEL} (fd=${RAYLEIGH_DOPPLER_HZ} Hz, osc=${RAYLEIGH_OSCILLATORS})"
echo "  pktInterval:  ${PKT_INTERVAL} s, payload=${PKT_SIZE} B"
echo "  historyRange: ${HISTORY_RANGE}"
echo "  deviceMargin: ${DEVICE_MARGIN} dB"
echo "  fecWindow:    ${FEC_WINDOW}, redundancy=${FEC_REDUNDANCY}"
echo "  repeats:      ${REPEAT} (paper: 50)"
echo ""
echo "Total jobs:    ${TOTAL} (parallel ${NUM_JOBS})"
echo "Output:        ${RUN_DIR}"
echo ""

# =============================================================================
# SAVE CONFIG
# =============================================================================
cat > "${RUN_DIR}/config.txt" <<EOF
# A1 – Synthetic Rayleigh SNR sweep
# Generated by run_snr_sweep.sh at $(date)
SCENARIO=a1-snr-sweep
MEAN_SNR_DB=(${MEAN_SNR_DB[*]})
N_GATEWAYS=(${N_GATEWAYS[*]})
ADR_TYPES=(${ADR_TYPES[*]})
FEC_MODES=(${FEC_MODES[*]})
SIM_TIME=${SIM_TIME}
INITIAL_SF=${INITIAL_SF}
INITIAL_TP=${INITIAL_TP}
PKT_INTERVAL=${PKT_INTERVAL}
PKT_SIZE=${PKT_SIZE}
FADING_MODEL=${FADING_MODEL}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS}
HISTORY_RANGE=${HISTORY_RANGE}
DEVICE_MARGIN=${DEVICE_MARGIN}
FEC_WINDOW=${FEC_WINDOW}
FEC_REDUNDANCY=${FEC_REDUNDANCY}
REPEAT=${REPEAT}
EXTRA_ARGS=${EXTRA_ARGS:-}
EOF
echo -e "${GREEN}Saved configuration to ${RUN_DIR}/config.txt${NC}"

# =============================================================================
# GENERATE JOB LIST
# =============================================================================
JOB_LIST="${RUN_DIR}/jobs.txt"
COUNTER=0
for SNR in "${MEAN_SNR_DB[@]}"; do
  for NGW in "${N_GATEWAYS[@]}"; do
    for ADR in "${ADR_TYPES[@]}"; do
      for FEC in "${FEC_MODES[@]}"; do
        for ((REP=0; REP<REPEAT; REP++)); do
          COUNTER=$((COUNTER + 1))
          echo "${SNR} ${NGW} ${ADR} ${FEC} ${RUN_DIR} ${COUNTER} ${TOTAL} ${REP}"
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
: "${NS3_BUILD_ONCE:=1}"

if [[ ! -x "./ns3" ]]; then
  echo -e "${RED}[ERROR] ./ns3 not found. Run from the ns-3 root directory.${NC}"
  exit 1
fi

NS3_ROOT="$PWD"
export NS3_ROOT
export SIM_TIME INITIAL_SF INITIAL_TP PKT_INTERVAL PKT_SIZE
export FADING_MODEL RAYLEIGH_DOPPLER_HZ RAYLEIGH_OSCILLATORS HISTORY_RANGE
export FEC_WINDOW FEC_REDUNDANCY FRAME_LOG DEVICE_MARGIN EXTRA_ARGS

# ── Build once, then call the binary directly (skip per-job ninja check) ──
if [[ "${NS3_BUILD_ONCE}" == "1" ]]; then
  echo -e "${BLUE}Building ns-3 ...${NC}"
  ./ns3 build 2>&1 | tail -1
fi

# Locate the compiled binary (avoid ./ns3 run per job → no cmake overhead)
NS3_BINARY=$(find "$PWD/build/scratch/adropt" -maxdepth 1 -name 'ns3*-adropt-*' -type f -executable | head -1)
if [[ -z "${NS3_BINARY}" ]]; then
  echo -e "${RED}[ERROR] Cannot find adropt binary under build/scratch/adropt/.${NC}"
  echo -e "${RED}        Build may have failed. Run: ./ns3 build${NC}"
  exit 1
fi
echo -e "${GREEN}Binary: ${NS3_BINARY}${NC}"
export NS3_BINARY

export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"

echo -e "${BLUE}Starting ${TOTAL} simulations with ${NUM_JOBS} parallel jobs...${NC}"
JOB_NARGS=8

run_progress_printer() {
  while IFS='|' read -r STATUS COUNTER TOTAL L1 L2 L3 L4 _REST; do
    local PERCENT=$((COUNTER * 100 / TOTAL))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${L1} ${L2} ${L3} ${L4} ${GREEN}✔${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL}]${NC} ${PERCENT}% - ${L1} ${L2} ${L3} ${L4} ${RED}✗${NC}"
    fi
  done
}

STATUS_LOG="${RUN_DIR}/logs/run_status.log"
: > "${STATUS_LOG}"

run_job_list() {
  local LIST="$1"
  local ATTEMPT="$2"
  local N
  N=$(grep -cve '^\s*$' "${LIST}" || true)
  if (( N == 0 )); then return 0; fi
  echo -e "${BLUE}Attempt ${ATTEMPT}: running ${N} job(s)...${NC}"
  if command -v parallel &> /dev/null; then
    CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
    cat "${LIST}" | parallel --joblog "$(cron_joblog run_snr_sweep)" -j "${NUM_JOBS}" --colsep ' ' \
      run_single_sim {1} {2} {3} {4} {5} {6} {7} {8} \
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
run_job_list "${JOB_LIST}" "${ATTEMPT}"

# =============================================================================
# MERGE INTO snr_sweep.csv
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/snr_sweep.csv"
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
echo -e "${GREEN}A1 SNR sweep complete${NC}"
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
