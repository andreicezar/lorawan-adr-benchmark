#!/usr/bin/env bash
# =============================================================================
# BASE + ADROPT SCENARIO: Single ED -> Single GW with ADRopt + FEC
#
# Thin wrapper around run_parallel_base.sh that passes ADRopt + FEC flags
# to the base binary. The base.cc program now supports --enableAdr, --fec,
# --adrType, --fecWindow, --fecRedundancy, --historyRange, --perMax.
#
# Usage:
#   bash scratch/base/run_parallel_base_adropt.sh
#
# Uses the same sweep axes (distance × SF × TP), same analysis pipeline,
# but with ADRopt controlling SF/NbTrans and FEC recovering lost frames.
# Sim time is extended to 24h (86400s) with 300s packet interval (paper).
# =============================================================================
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Override the run ID prefix and sim parameters, then source the original
export RUN_ID_PREFIX="run_base_adropt"
export SIM_TIME=86400
export PKT_INTERVAL=300
export FIRST_PKT=10
export PKT_SIZE=15
export ENABLE_ADR=true
export ADR_TYPE="ns3::AdrOptComponent"
export FEC=true
export FEC_WINDOW=32
export FEC_REDUNDANCY=2
export HISTORY_RANGE=20
export PER_MAX=0.3

# We need to override run_single_sim to pass the extra flags.
# Source the parent script up to function defs, then override.

cd "$(dirname "$0")/../.."

# Reuse all the config from the base script
DISTANCES=(100 250 500 750 1000 1250 1500 2000 2500 3000 3200 3400 3600 3800 4000 5000 6000 7000 8000 9000 10000 12000 14000 16000 18000 20000)
SPREADING_FACTORS=(7 8 9 10 11 12)
TX_POWERS=(2 3 4 5 6 7 8 9 10 11 12 13 14)
PROPAGATION_MODELS=(0)

RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

RESULTS_DIR="${RESULTS_DIR:-results}"
PLOTS_DIR="${PLOTS_DIR:-plots}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_ID="run_base_adropt_${TIMESTAMP}"
RUN_DIR="${RESULTS_DIR}/${RUN_ID}"
PLOT_DIR="${PLOTS_DIR}/${RUN_ID}"
NUM_JOBS=${NUM_JOBS:-10}

model_name() {
  case "$1" in
    0) echo "LogDistance" ;;
    1) echo "OkumuraHata" ;;
    *) echo "Model$1" ;;
  esac
}

run_single_sim() {
  local MODEL=$1 TP=$2 SF=$3 DIST=$4 RUN_DIR=$5 COUNTER=$6 TOTAL=$7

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
      --packetSize=${PKT_SIZE} \
      --pktInterval=${PKT_INTERVAL} \
      --timeToFirstPacket=${FIRST_PKT} \
      --simTime=${SIM_TIME} \
      --enableAdr=${ENABLE_ADR} \
      --adrType=${ADR_TYPE} \
      --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} \
      --fecRedundancy=${FEC_REDUNDANCY} \
      --historyRange=${HISTORY_RANGE} \
      --perMax=${PER_MAX} \
      --outputFile=${SUMMARY_FILE} \
      --rssiSnrFile=${RSSI_SNR_FILE}" > "${LOG_FILE}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}|${MODEL}|${TP}|${SF}|${DIST}|${LOG_FILE}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${MODEL_NAME}|${SF}|${TP}|${DIST}|${MODEL}|${TP}|${SF}|${DIST}|${LOG_FILE}"
  fi
}
export -f run_single_sim model_name
export PKT_SIZE PKT_INTERVAL FIRST_PKT SIM_TIME ENABLE_ADR ADR_TYPE FEC FEC_WINDOW FEC_REDUNDANCY HISTORY_RANGE PER_MAX

mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/rssi_snr" "${RUN_DIR}/summaries"
TOTAL=$((${#DISTANCES[@]} * ${#SPREADING_FACTORS[@]} * ${#TX_POWERS[@]} * ${#PROPAGATION_MODELS[@]}))

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}BASE + ADROPT SCENARIO: Coverage with ADRopt + FEC${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo "  ADR: ${ADR_TYPE}, FEC: ${FEC}, sim: ${SIM_TIME}s, interval: ${PKT_INTERVAL}s"
echo "  Total simulations: ${TOTAL}, parallel jobs: ${NUM_JOBS}"
echo "  Output: ${RUN_DIR}"
echo ""

cat > "${RUN_DIR}/config.txt" <<EOF
SCENARIO=base_adropt
DISTANCES=(${DISTANCES[*]})
SPREADING_FACTORS=(${SPREADING_FACTORS[*]})
TX_POWERS=(${TX_POWERS[*]})
PROPAGATION_MODELS=(${PROPAGATION_MODELS[*]})
ENABLE_ADR=${ENABLE_ADR}
ADR_TYPE=${ADR_TYPE}
FEC=${FEC}
SIM_TIME=${SIM_TIME}
EOF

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

NS3_ROOT="$PWD"
export NS3_ROOT EXPORT_LD_LIBRARY_PATH=1

./ns3 build >/dev/null

echo -e "${BLUE}Starting ${TOTAL} simulations...${NC}"

CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
parallel --joblog "$(cron_joblog run_parallel_base_adropt)" --colsep ' ' -j "${NUM_JOBS}" run_single_sim :::: "${JOB_LIST}" \
  | tee "${RUN_DIR}/logs/run_status.log" \
  | while IFS='|' read -r STATUS COUNTER TOTALX MODEL SF TP DIST _REST; do
      PERCENT=$((COUNTER * 100 / TOTALX))
      if [[ "$STATUS" == "SUCCESS" ]]; then
        echo -e "${BLUE}[${COUNTER}/${TOTALX}]${NC} ${PERCENT}% ${MODEL} SF=${SF} TP=${TP} d=${DIST}m ${GREEN}✔${NC}"
      else
        echo -e "${BLUE}[${COUNTER}/${TOTALX}]${NC} ${PERCENT}% ${MODEL} SF=${SF} TP=${TP} d=${DIST}m ${RED}✗${NC}"
      fi
    done

# Merge summaries
MERGED="${RUN_DIR}/base_summary.csv"
FIRST=1
for f in "${RUN_DIR}"/summaries/*.csv; do
  if [[ $FIRST -eq 1 ]]; then
    cat "$f" > "$MERGED"
    FIRST=0
  else
    tail -n+2 "$f" >> "$MERGED"
  fi
done

echo ""
echo -e "${GREEN}Results merged to: ${MERGED}${NC}"

# Run analysis
RUN_ANALYSIS="${RUN_ANALYSIS:-1}"
ANALYSIS_PROFILE="${ANALYSIS_PROFILE:-standard}"
if [[ "${RUN_ANALYSIS}" == "1" ]]; then
  echo -e "${BLUE}Running analysis (profile: ${ANALYSIS_PROFILE})...${NC}"
  mkdir -p "${PLOT_DIR}"
  python3 -m lora_analysis --scenario base --profile "${ANALYSIS_PROFILE}" \
    --input "${RUN_DIR}" --output "${PLOT_DIR}" 2>&1 || true
  echo -e "${GREEN}Analysis output: ${PLOT_DIR}${NC}"
fi

echo -e "${GREEN}=== DONE ===${NC}"
