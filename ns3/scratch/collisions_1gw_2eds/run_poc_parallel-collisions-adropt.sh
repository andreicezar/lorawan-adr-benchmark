#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

# Run from ns-3 root even if invoked from scripts folder
cd "$(dirname "$0")/../.."

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
  cat <<'EOF'
Usage: ./run_poc_parallel-collisions-adropt.sh

Collision + ADRopt + FEC parametric study (1 GW, 2 ED):
  - ED2 fixed at (0, 3000, 0)
  - ED1 distances clustered around 3000m to maximize collision probability
  - Same SF/TP/channel and synchronized starts to force overlap
  - ADRopt + FEC enabled

Environment variables (optional):
  RUN_ANALYSIS=1|0         Run Python analysis at end (default: 1)
  ANALYSIS_PROFILE=minimal|standard|full
                           Amount of plots to generate (default: full)
  NUM_JOBS=N               Parallel jobs (default: 10)
  PLOTS_DIR=path           Where to save analysis plots (default: plots)

Examples:
  ./run_poc_parallel-collisions-adropt.sh
  ANALYSIS_PROFILE=minimal ./run_poc_parallel-collisions-adropt.sh
  RUN_ANALYSIS=0 ./run_poc_parallel-collisions-adropt.sh
  NUM_JOBS=20 ./run_poc_parallel-collisions-adropt.sh
EOF
}
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi

# =============================================================================
# CONFIGURATION - Collision-Optimized
# =============================================================================
# ED2 Fixed Position
ED2_X=0
ED2_Y=3000
ED2_Z=0
ED2_DISTANCE=${ED2_Y}  # For config.txt

# For collision scenario, ED2 uses same SF/TP as ED1 (synchronized)
ED2_SF=12
ED2_TP=14

# ADRopt + FEC configuration
SIM_TIME=86400
PKT_INTERVAL=300
FIRST_PKT=10
PKT_SIZE=15
ENABLE_ADR=true
ADR_TYPE="ns3::AdrOptComponent"
FEC=true
FEC_WINDOW=32
FEC_REDUNDANCY=2
HISTORY_RANGE=20
PER_MAX=0.3

# ED1 distances near ED2's 3000m (similar RSSI) -> pure collisions, low capture
DISTANCES=(2000 2500 2800 2900 2950 3000 3050 3100 3200 3500 4000 5000 6000 7000)

# Same SF/TP for both EDs (maximize overlap window, same demod params)
SPREADING_FACTORS=(12)
TX_POWERS=(14)

# Propagation models: 0=LogDistance, 1=OkumuraHata
PROPAGATION_MODELS=(0)

RESULTS_DIR="results"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_DIR="${RESULTS_DIR}/run_2ed_collision_adropt_${TIMESTAMP}"
NUM_JOBS=${NUM_JOBS:-10}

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
  local ED2_X=$8
  local ED2_Y=$9
  local ED2_Z=${10}

  local MODEL_NAME
  MODEL_NAME="$(model_name "$MODEL")"

  local BASE="collisions_effect_sim_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m"
  local RSSI_SNR_FILE="${RUN_DIR}/rssi_snr/${BASE}_rssi_snr.csv"
  local SUMMARY_FILE="${RUN_DIR}/summaries/summary_${MODEL_NAME}_sf${SF}_tp${TP}_ed1_${DIST}m.csv"
  local LOG_FILE="${RUN_DIR}/logs/${BASE}.log"

  if ./ns3 run "scratch/collisions_1gw_2eds/collisions_1gw_2eds \
      --distanceBetweenNodes=${DIST} \
      --ed1X=${DIST} --ed1Y=0 --ed1Z=0 \
      --ed2X=${ED2_X} --ed2Y=${ED2_Y} --ed2Z=${ED2_Z} \
      --initialSF=${SF} \
      --initialTP=${TP} \
      --propagationModel=${MODEL} \
      --rssiSnrFile=${RSSI_SNR_FILE} \
      --outputFile=${SUMMARY_FILE} \
      --simTime=${SIM_TIME} \
      --pktInterval=${PKT_INTERVAL} \
      --packetSize=${PKT_SIZE} \
      --enableAdr=${ENABLE_ADR} \
      --adrType=${ADR_TYPE} \
      --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} \
      --fecRedundancy=${FEC_REDUNDANCY} \
      --historyRange=${HISTORY_RANGE} \
      --perMax=${PER_MAX}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}|${MODEL}|${TP}|${SF}|${DIST}|${ED2_X}|${ED2_Y}|${ED2_Z}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}|${MODEL}|${TP}|${SF}|${DIST}|${ED2_X}|${ED2_Y}|${ED2_Z}|${LOG_FILE}"
  fi
}

export -f run_single_sim
export -f model_name
export SIM_TIME PKT_INTERVAL PKT_SIZE ENABLE_ADR ADR_TYPE FEC FEC_WINDOW FEC_REDUNDANCY HISTORY_RANGE PER_MAX

# =============================================================================
# SETUP
# =============================================================================
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/rssi_snr" "${RUN_DIR}/summaries"

TOTAL=$((${#DISTANCES[@]} * ${#SPREADING_FACTORS[@]} * ${#TX_POWERS[@]} * ${#PROPAGATION_MODELS[@]}))

echo -e "${BLUE}COLLISION + ADROPT SCENARIO: 2 EDs${NC}"
echo "Configuration for maximum collision probability:"
echo "  ED2 fixed at: (${ED2_X}, ${ED2_Y}, ${ED2_Z}) = 3000m from gateway"
echo "  ED1 distances: ${DISTANCES[*]}m (clustered around 3000m)"
echo "  SF: ${SPREADING_FACTORS[*]} (same for both devices)"
echo "  TX Power: ${TX_POWERS[*]} dBm (same for both devices)"
echo "  Synchronized transmission: YES (both start at t=0)"
echo ""
echo "ADRopt + FEC configuration:"
echo "  ADR: ${ENABLE_ADR} (${ADR_TYPE})"
echo "  FEC: ${FEC} (window=${FEC_WINDOW}, redundancy=${FEC_REDUNDANCY})"
echo "  History range: ${HISTORY_RANGE}, PER max: ${PER_MAX}"
echo "  Sim time: ${SIM_TIME}s, Pkt interval: ${PKT_INTERVAL}s"
echo ""
echo "Results: ${RUN_DIR}"
echo "Total simulations: ${TOTAL}"
echo "Parallel jobs: ${NUM_JOBS}"
echo ""

# =============================================================================
# SAVE CONFIGURATION FOR ANALYSIS (config.txt)
# =============================================================================
cat > "${RUN_DIR}/config.txt" <<EOF
# Collision + ADRopt scenario configuration
# Generated by run_poc_parallel-collisions-adropt.sh at $(date)
SCENARIO=collision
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
SIM_TIME=${SIM_TIME}
PKT_INTERVAL=${PKT_INTERVAL}
FIRST_PKT=${FIRST_PKT}
PKT_SIZE=${PKT_SIZE}
ENABLE_ADR=${ENABLE_ADR}
ADR_TYPE=${ADR_TYPE}
FEC=${FEC}
FEC_WINDOW=${FEC_WINDOW}
FEC_REDUNDANCY=${FEC_REDUNDANCY}
HISTORY_RANGE=${HISTORY_RANGE}
PER_MAX=${PER_MAX}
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
        echo "${MODEL} ${TP} ${SF} ${DIST} ${RUN_DIR} ${COUNTER} ${TOTAL} ${ED2_X} ${ED2_Y} ${ED2_Z}"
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
  while IFS='|' read -r STATUS COUNTER TOTALX MODEL_NAME SF TP DIST MODEL_ID TP2 SF2 DIST2 ED2X ED2Y ED2Z LOG_FILE; do
    [[ -z "${STATUS:-}" ]] && continue
    if [[ "${STATUS}" != "FAILED" ]]; then
      continue
    fi

    fail_count=$((fail_count + 1))
    echo "${MODEL_ID} ${TP2} ${SF2} ${DIST2} ${ED2X} ${ED2Y} ${ED2Z}" >> "${FAILED_LIST}"

    echo "=== MODEL=${MODEL_NAME} SF=${SF} TP=${TP} ED1=${DIST}m ED2=(${ED2X},${ED2Y},${ED2Z}) LOG=${LOG_FILE}" >> "${ERR_FILE}"
    extract_error_snippet "${LOG_FILE}" >> "${ERR_FILE}"
    echo "" >> "${ERR_FILE}"
  done < "${STATUS_FILE}"

  if (( fail_count == 0 )); then
    return 1
  fi

  local total_retry="${fail_count}"
  local c=0
  while read -r M TPX SFX DX EX EY EZ; do
    c=$((c + 1))
    echo "${M} ${TPX} ${SFX} ${DX} ${RUN_DIR} ${c} ${total_retry} ${EX} ${EY} ${EZ}" >> "${RETRY_LIST}"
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
    cat "${LIST}" | parallel --joblog "$(cron_joblog run_poc_parallel-collisions-adropt)" -j "${NUM_JOBS}" --colsep ' ' "${PARALLEL_CMD}" \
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
# MERGE SUMMARIES (for quick stats only)
# =============================================================================
COMBINED_SUMMARY="${RUN_DIR}/collision_summary.csv"
FIRST_SUMMARY=$(find "${RUN_DIR}/summaries" -name "summary_*.csv" -type f | sort | head -n 1 || true)
if [[ -n "${FIRST_SUMMARY}" && -f "${FIRST_SUMMARY}" ]]; then
  head -n 1 "${FIRST_SUMMARY}" > "${COMBINED_SUMMARY}"
  find "${RUN_DIR}/summaries" -name "summary_*.csv" -type f | sort | while read -r f; do
    tail -n +2 "${f}" >> "${COMBINED_SUMMARY}" || true
  done
fi

# =============================================================================
# SUMMARY
# =============================================================================
END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

SUMMARY_COUNT=$(find "${RUN_DIR}/summaries" -name "summary_*.csv" -type f | wc -l | tr -d ' ')
RSSI_SNR_COUNT=$(find "${RUN_DIR}/rssi_snr" -name "*.csv" -type f | wc -l | tr -d ' ')
FAILED=$((TOTAL - SUMMARY_COUNT))
if (( FAILED < 0 )); then FAILED=0; fi

echo ""
echo -e "${BLUE}Complete!${NC}"
echo -e "${BLUE}Summary files written: ${SUMMARY_COUNT}/${TOTAL}${NC}"
echo -e "${BLUE}RSSI/SNR files written: ${RSSI_SNR_COUNT}${NC}"
echo -e "${BLUE}Failed: ${FAILED}${NC}"
echo -e "${BLUE}Elapsed time: ${ELAPSED} seconds${NC}"
echo ""

rm -f "${JOB_LIST}"

# =============================================================================
# Quick Collision Statistics
# =============================================================================
if [[ -f "${COMBINED_SUMMARY}" ]]; then
  echo -e "${GREEN}Quick Collision Statistics (from drv_*):${NC}"
  python3 - "${COMBINED_SUMMARY}" <<'PY'
import pandas as pd
import sys
p = sys.argv[1]
df = pd.read_csv(p)

needed = [
    'distance_m',
    'mac_ed_ul_tx_req_total',
    'drv_mac_plr_percent',
    'drv_collision_loss_total',
    'drv_capture_loss_total',
]
missing = [c for c in needed if c not in df.columns]
if missing:
    print('  [warn] Missing columns:', missing)
    print('  Found columns:', df.columns.tolist())
    sys.exit(0)

df = df.sort_values(['distance_m'])
print('  ED1 Distance | CollisionLoss | CaptureLoss | TotalSent | PLR')
print('  ------------+--------------+------------+----------+------')
for _, r in df.iterrows():
    dist = int(r['distance_m'])
    sent = int(r['mac_ed_ul_tx_req_total'])
    coll = int(r['drv_collision_loss_total'])
    cap  = int(r['drv_capture_loss_total'])
    plr  = float(r['drv_mac_plr_percent'])
    print(f"  {dist:10d}m | {coll:12d} | {cap:10d} | {sent:8d} | {plr:5.1f}%")
PY
  echo ""
fi

# =============================================================================
# Optional post-run analysis using lora_analysis module
# =============================================================================
: "${RUN_ANALYSIS:=1}"
: "${ANALYSIS_PROFILE:=full}"

if [[ "${RUN_ANALYSIS}" == "1" ]]; then
  echo -e "${BLUE}Running post-run analysis (scenario=collision, profile=${ANALYSIS_PROFILE})...${NC}"

  PLOT_OUTPUT="${PLOTS_DIR}/${RUN_DIR##*/}"
  mkdir -p "${PLOT_OUTPUT}"
  mkdir -p "${RUN_DIR}/logs"

  # IMPORTANT: Clear Python cache to ensure fresh code is used
  find lora_analysis -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

  if [[ -d "lora_analysis" ]]; then
    # NOTE: ED2 parameters are now auto-extracted from config.txt
    # No need for --ed2-distance, --ed2-sf, --ed2-tp
    python3 -m lora_analysis \
      --input "${RUN_DIR}" \
      --output "${PLOT_OUTPUT}" \
      --scenario collision \
      --profile "${ANALYSIS_PROFILE}" \
      2>&1 | tee "${RUN_DIR}/logs/collisions_effect_analysis.log"

    # Packet loss breakdown visualization
    echo -e "${BLUE}Generating packet loss breakdown plots...${NC}"
    if [[ -f "lora_analysis/phy/packet_loss_breakdown.py" ]]; then
      python3 -m lora_analysis pierderi \
        "${RUN_DIR}/collision_summary.csv" \
        --output "${PLOT_OUTPUT}/loss_breakdown" \
        2>&1 | tee -a "${RUN_DIR}/logs/collisions_effect_analysis.log"
    elif [[ -f "packet_loss_breakdown.py" ]]; then
      python3 packet_loss_breakdown.py \
        "${RUN_DIR}/collision_summary.csv" \
        --output "${PLOT_OUTPUT}/loss_breakdown" \
        2>&1 | tee -a "${RUN_DIR}/logs/collisions_effect_analysis.log"
    else
      echo -e "${RED}[WARN] packet_loss_breakdown.py not found, skipping${NC}"
    fi
    echo ""
    echo -e "${GREEN}Analysis complete!${NC}"
    echo -e "  Plots saved to: ${PLOT_OUTPUT}"
  else
    echo -e "${RED}[ERROR] lora_analysis/ directory not found in $(pwd)${NC}"
    echo "        Place the lora_analysis/ folder here or use RUN_ANALYSIS=0"
    echo ""
    echo "        To install:"
    echo "        1. Extract lora_analysis.zip to your ns-3 root directory"
    echo "        2. Run this script again"
  fi
else
  echo "Skipping post-run analysis (RUN_ANALYSIS=0)."
fi

echo ""
echo -e "${GREEN}Done!${NC}"
echo -e "  Simulation results: ${RUN_DIR}"
echo "=== ALL DONE ==="
