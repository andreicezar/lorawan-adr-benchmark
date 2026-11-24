#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# ADR TTN BASELINE SWEEP
#
# Same topology/channel as the ADRopt paper sweep, but uses legacy TTN ADR
# (ns3::AdrComponent) without FEC.  Provides the baseline for comparison.
#
# Swept axes:
#   - N_GATEWAYS   (1 / 3 / 8)
#   - SIM_HOURS    (1 / 6 / 24)
#   - FEC_MODES    (true / false)
#
# Fixed to match adropt sweep:
#   - nDevices=100, distance=4000m
#   - initialSF=12, initialTP=14 dBm
#   - fading=rayleigh (Jakes, fd=80 Hz, 20 oscillators)
#   - pktInterval=300s, payload=15B
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_ttn_sweep.sh [options]

ADR TTN BASELINE SWEEP.

Environment variables (optional):
  NUM_JOBS=N               Parallel jobs (default: 8)
  N_GATEWAYS="..."         Gateway counts (default: "1 3 8")
  SIM_HOURS="..."          Simulation horizons in hours (default: "1 6 24")
  FEC_MODES="..."          FEC on/off sweep (default: "true false")
  DEVICE_MARGIN=N          ADR device margin dB (default: 0)
  N_DEVICES=N              End devices (default: 100)
  DISTANCE=M               Deployment radius in m (default: 4000)
  FADING_MODEL=name        rayleigh | nakagami | none (default: rayleigh)
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION
# =============================================================================
read -ra N_GATEWAYS <<< "${N_GATEWAYS:-1 3 8}"
read -ra SIM_HOURS  <<< "${SIM_HOURS:-1 6 24}"
read -ra FEC_MODES  <<< "${FEC_MODES:-true false}"

N_DEVICES=${N_DEVICES:-100}
DISTANCE=${DISTANCE:-4000}
DEVICE_MARGIN=${DEVICE_MARGIN:-15}
INITIAL_SF=${INITIAL_SF:-12}
INITIAL_TP=${INITIAL_TP:-14}
FRAME_LOG=${FRAME_LOG:-1}
PKT_INTERVAL=${PKT_INTERVAL:-300}
PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ:-80}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS:-20}
HISTORY_RANGE=${HISTORY_RANGE:-20}
NUM_JOBS=${NUM_JOBS:-8}

RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_ttn_${TIMESTAMP}"
RUN_DIR="${RESULTS_DIR}/${RUN_ID}"

# =============================================================================
# PER-JOB EXECUTION
# =============================================================================
run_single_sim() {
  local NGW=$1
  local SIM_H=$2
  local FEC=$3
  local RUN_DIR=$4
  local COUNTER=$5
  local TOTAL=$6

  if [[ -n "${NS3_ROOT:-}" ]]; then cd "${NS3_ROOT}" || exit 1; fi
  if [[ "${EXPORT_LD_LIBRARY_PATH:-1}" == "1" ]]; then
    export LD_LIBRARY_PATH="${PWD}/build/lib:${PWD}/build/lib64:${LD_LIBRARY_PATH:-}"
  fi

  local SIM_TIME_S=$(awk -v h="${SIM_H}" 'BEGIN{printf "%.0f", h*3600}')
  local BASE="ttn_gw${NGW}_h${SIM_H}_fec${FEC}"
  local OUTPUT_FILE="${RUN_DIR}/summaries/${BASE}.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"
  local FRAME_LOG_ARG=""
  if [[ "${FRAME_LOG:-1}" == "1" ]]; then
    FRAME_LOG_ARG="--frameLogFile=${RUN_DIR}/frame_logs/${BASE}_frames.csv"
  fi

  if ./ns3 run "scratch/adr-ttn/adr-ttn \
      --nDevices=${N_DEVICES} \
      --nGateways=${NGW} \
      --distanceBetweenNodes=${DISTANCE} \
      --simTime=${SIM_TIME_S} \
      --pktInterval=${PKT_INTERVAL} \
      --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} \
      --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} \
      --rayleighDopplerHz=${RAYLEIGH_DOPPLER_HZ} \
      --rayleighOscillators=${RAYLEIGH_OSCILLATORS} \
      --historyRange=${HISTORY_RANGE} \
      --deviceMargin=${DEVICE_MARGIN} \
      --fec=${FEC} \
      --outputFile=${OUTPUT_FILE} \
      ${FRAME_LOG_ARG}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|ttn|gw${NGW}|h${SIM_H}|fec${FEC}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|ttn|gw${NGW}|h${SIM_H}|fec${FEC}|${LOG_FILE}"
  fi
}
export -f run_single_sim

# =============================================================================
# SETUP
# =============================================================================
if [[ -d "${RUN_DIR}" ]]; then rm -rf "${RUN_DIR}"; fi
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}/frame_logs"

TOTAL=$((${#N_GATEWAYS[@]} * ${#SIM_HOURS[@]} * ${#FEC_MODES[@]}))

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}ADR TTN baseline sweep                                      ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""
echo "Sweep axes:"
echo "  nGateways:    ${N_GATEWAYS[*]}"
echo "  simHours:     ${SIM_HOURS[*]}"
echo "  fecModes:     ${FEC_MODES[*]}"
echo ""
echo "Fixed:"
echo "  nDevices:     ${N_DEVICES}"
echo "  distance:     ${DISTANCE} m"
echo "  deviceMargin: ${DEVICE_MARGIN} dB"
echo "  initialSF:    ${INITIAL_SF}"
echo "  fading:       ${FADING_MODEL} (fd=${RAYLEIGH_DOPPLER_HZ} Hz, osc=${RAYLEIGH_OSCILLATORS})"
echo "  pktInterval:  ${PKT_INTERVAL} s, payload=${PKT_SIZE} B"
echo "  ADR:          ns3::AdrComponent (legacy TTN)"
echo ""
echo "Total jobs:    ${TOTAL} (parallel ${NUM_JOBS})"
echo "Output:        ${RUN_DIR}"
echo ""

# =============================================================================
# SAVE CONFIG
# =============================================================================
cat > "${RUN_DIR}/config.txt" <<EOF
# ADR TTN baseline sweep
# Generated at $(date)
SCENARIO=adr-ttn
N_GATEWAYS=(${N_GATEWAYS[*]})
SIM_HOURS=(${SIM_HOURS[*]})
FEC_MODES=(${FEC_MODES[*]})
N_DEVICES=${N_DEVICES}
DISTANCE=${DISTANCE}
DEVICE_MARGIN=${DEVICE_MARGIN}
INITIAL_SF=${INITIAL_SF}
INITIAL_TP=${INITIAL_TP}
PKT_INTERVAL=${PKT_INTERVAL}
PKT_SIZE=${PKT_SIZE}
FADING_MODEL=${FADING_MODEL}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ}
RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS}
HISTORY_RANGE=${HISTORY_RANGE}
ADR_TYPE=ns3::AdrComponent
EOF

# =============================================================================
# GENERATE JOB LIST
# =============================================================================
JOB_LIST="${RUN_DIR}/jobs.txt"
COUNTER=0
for NGW in "${N_GATEWAYS[@]}"; do
  for SIM_H in "${SIM_HOURS[@]}"; do
    for FEC in "${FEC_MODES[@]}"; do
      COUNTER=$((COUNTER + 1))
      echo "${NGW} ${SIM_H} ${FEC} ${RUN_DIR} ${COUNTER} ${TOTAL}"
    done
  done
done > "${JOB_LIST}"

# =============================================================================
# BUILD + RUN
# =============================================================================
START_TIME=$(date +%s)
NS3_ROOT="$PWD"
export NS3_ROOT N_DEVICES DISTANCE INITIAL_SF INITIAL_TP
export PKT_INTERVAL PKT_SIZE FADING_MODEL RAYLEIGH_DOPPLER_HZ RAYLEIGH_OSCILLATORS
export HISTORY_RANGE FRAME_LOG DEVICE_MARGIN
export EXPORT_LD_LIBRARY_PATH="${EXPORT_LD_LIBRARY_PATH:-1}"

echo -e "${BLUE}Building ns-3...${NC}"
./ns3 build >/dev/null

export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"

echo -e "${BLUE}Starting ${TOTAL} simulations with ${NUM_JOBS} parallel jobs...${NC}"

run_progress_printer() {
  while IFS='|' read -r STATUS COUNTER TOTAL_V L1 L2 L3 L4 _REST; do
    local PERCENT=$((COUNTER * 100 / TOTAL_V))
    if [[ "$STATUS" == "SUCCESS" ]]; then
      echo -e "${BLUE}[${COUNTER}/${TOTAL_V}]${NC} ${PERCENT}% - ${L1} ${L2} ${L3} ${L4} ${GREEN}✔${NC}"
    else
      echo -e "${BLUE}[${COUNTER}/${TOTAL_V}]${NC} ${PERCENT}% - ${L1} ${L2} ${L3} ${L4} ${RED}✗${NC}"
    fi
  done
}

if command -v parallel >/dev/null 2>&1; then
  CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
  cat "${JOB_LIST}" | parallel --joblog "$(cron_joblog run_ttn_sweep)" -j "${NUM_JOBS}" --lb --colsep ' ' \
    'run_single_sim {1} {2} {3} {4} {5} {6}' | run_progress_printer
else
  while read -r NGW SIM_H FEC RDIR COUNTER TOTAL_V; do
    run_single_sim "$NGW" "$SIM_H" "$FEC" "$RDIR" "$COUNTER" "$TOTAL_V"
  done < "${JOB_LIST}" | run_progress_printer
fi

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

# Merge per-job CSVs
MERGED="${RUN_DIR}/ttn_sweep.csv"
head -1 "$(find "${RUN_DIR}/summaries" -name '*.csv' | head -1)" > "${MERGED}" 2>/dev/null || true
for f in "${RUN_DIR}"/summaries/*.csv; do
  tail -n +2 "$f" >> "${MERGED}" 2>/dev/null || true
done

NSUCCESS=$(grep -c "SUCCESS" "${RUN_DIR}/jobs.txt" 2>/dev/null || echo 0)
echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}ADR TTN sweep complete (${ELAPSED}s)${NC}"
echo -e "  Results: ${RUN_DIR}"
echo -e "  Merged:  ${MERGED}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"

# =============================================================================
# ANALYSIS
# =============================================================================
: "${RUN_ANALYSIS:=1}"
: "${ANALYSIS_PROFILE:=standard}"

PLOT_DIR="${PLOTS_DIR}/${RUN_ID}"

if [[ "${RUN_ANALYSIS}" == "1" ]]; then
  echo ""
  echo -e "${BLUE}Running analysis (scenario=adrttn, profile=${ANALYSIS_PROFILE})...${NC}"
  mkdir -p "${PLOT_DIR}"

  if [[ -d "lora_analysis" ]]; then
    python3 -m lora_analysis \
      --input "${RUN_DIR}" \
      --output "${PLOT_DIR}" \
      --scenario adrttn \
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
