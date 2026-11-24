#!/usr/bin/env bash
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
# =============================================================================
# SPREAD (heterogeneous) multi-ED sweep — FROZEN RANDOM topology.
# EDs at random-but-frozen positions (uniform disc R=4000 m, seed=20260705),
# IDENTICAL in both simulators: generated once by
# ~/dev/scripturi/ned_topology/gen_spread_topology.py; ns-3 reads spread_topology.csv,
# FLoRa includes spread_eds/gws.ini.inc. Each ED has its own distance/SNR.
#
# Axes (override via env):
#   N_DEVICES   default "10 50 100 200"   (first N EDs of the frozen 200)
#   N_GATEWAYS  default "1 2 4 8"         (centre / ring per the topology file)
#   ADR_TYPES   default "ns3::AdrOptComponent ns3::AdrComponent"
#   FADING_MODEL default none; SHADOWING_SIGMA default 0; REPEAT default 1
#   (stochastic channel => set REPEAT=3)  RUN_TAG tags the results dir.
#   SKIP_BUILD=1 to skip the build (caller built already).
# =============================================================================
TOPOLOGY_FILE=${TOPOLOGY_FILE:-/home/andrei/dev/scripturi/ned_topology/spread_topology.csv}
read -ra N_DEVICES  <<< "${N_DEVICES:-10 50 100 200}"
read -ra N_GATEWAYS <<< "${N_GATEWAYS:-1 2 4 8}"
read -ra ADR_TYPES  <<< "${ADR_TYPES:-ns3::AdrOptComponent ns3::AdrComponent}"
read -ra FEC_MODES  <<< "${FEC_MODES:-true}"

SIM_TIME=${SIM_TIME:-90300}           # ~300 frames at 300 s (matches FLoRa)
INITIAL_SF=${INITIAL_SF:-12}; INITIAL_TP=${INITIAL_TP:-14}
PKT_INTERVAL=${PKT_INTERVAL:-300}; PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-none}
SHADOWING_SIGMA=${SHADOWING_SIGMA:-0}
ADR_MARGIN_ETA=${ADR_MARGIN_ETA:-0}   # adaptive-margin gain (0 = stock ADRopt)
HISTORY_RANGE=${HISTORY_RANGE:-20}; DEVICE_MARGIN=${DEVICE_MARGIN:-15}
FEC_WINDOW=${FEC_WINDOW:-128}; FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
REPEAT=${REPEAT:-1}
RUN_TAG=${RUN_TAG:-}
NP=$(nproc 2>/dev/null || echo 12); NUM_JOBS=${NUM_JOBS:-$(( NP > 12 ? NP : 12 ))}

RESULTS_DIR="${RESULTS_DIR:-results}"
RUN_DIR="${RESULTS_DIR}/run_nedspread${RUN_TAG:+_${RUN_TAG}}_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

run_single_sim() {
  local NDEV=$1 NGW=$2 ADR=$3 FEC=$4 RUN_DIR=$5 COUNTER=$6 TOTAL=$7 REP=${8:-0}
  local FEC_TAG; FEC_TAG=$([ "${FEC}" == "true" ] && echo fec || echo nofec)
  local ADR_TAG; ADR_TAG=$(echo "${ADR}" | sed 's/ns3:://;s/Component//' | tr '[:upper:]' '[:lower:]')
  local BASE="${ADR_TAG}_ned${NDEV}_gw${NGW}_${FEC_TAG}_r${REP}"
  local OUT="${RUN_DIR}/summaries/${BASE}.csv"; local LOG="${RUN_DIR}/logs/${BASE}.log"
  if "${NS3_BINARY}" \
      --topologyFile=${TOPOLOGY_FILE} --nDevices=${NDEV} --nGateways=${NGW} \
      --simTime=${SIM_TIME} --pktInterval=${PKT_INTERVAL} --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} --shadowingSigmaDb=${SHADOWING_SIGMA} \
      --adrMarginEta=${ADR_MARGIN_ETA} --historyRange=${HISTORY_RANGE} \
      --deviceMargin=${DEVICE_MARGIN} --adrType=${ADR} --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${OUT} --rngRun=$((REP + 1)) > "${LOG}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${ADR_TAG}|ned${NDEV}|gw${NGW}|${FEC_TAG}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${ADR_TAG}|ned${NDEV}|gw${NGW}|${FEC_TAG}"
  fi
}
export -f run_single_sim
export SIM_TIME INITIAL_SF INITIAL_TP PKT_INTERVAL PKT_SIZE FADING_MODEL SHADOWING_SIGMA
export ADR_MARGIN_ETA HISTORY_RANGE DEVICE_MARGIN FEC_WINDOW FEC_REDUNDANCY TOPOLOGY_FILE

TOTAL=$(( ${#N_DEVICES[@]} * ${#N_GATEWAYS[@]} * ${#ADR_TYPES[@]} * ${#FEC_MODES[@]} * REPEAT ))
echo "Spread sweep: nED={${N_DEVICES[*]}} gw={${N_GATEWAYS[*]}} adr={${ADR_TYPES[*]}}"
echo "  channel: fading=${FADING_MODEL} sigma=${SHADOWING_SIGMA} reps=${REPEAT}  ->  ${TOTAL} runs, ${NUM_JOBS} jobs"
echo "  topology: ${TOPOLOGY_FILE}"

JOB_LIST="${RUN_DIR}/jobs.txt"; COUNTER=0
for NDEV in "${N_DEVICES[@]}"; do for NGW in "${N_GATEWAYS[@]}"; do
  for ADR in "${ADR_TYPES[@]}"; do for FEC in "${FEC_MODES[@]}"; do
    for ((REP=0; REP<REPEAT; REP++)); do
      COUNTER=$((COUNTER+1))
      echo "${NDEV} ${NGW} ${ADR} ${FEC} ${RUN_DIR} ${COUNTER} ${TOTAL} ${REP}"
    done; done; done; done; done > "${JOB_LIST}"

[[ -x ./ns3 ]] || { echo "[ERROR] run from ns-3 root"; exit 1; }
if [[ "${SKIP_BUILD:-0}" != "1" ]]; then
  echo "Building ns-3 ..."; ./ns3 build 2>&1 | tail -1
else
  echo "Skipping build (SKIP_BUILD=1)"
fi
NS3_BINARY=$(find "$PWD/build/scratch/adropt" -maxdepth 1 -name 'ns3*-adropt-*' -type f -executable | head -1)
[[ -n "${NS3_BINARY}" ]] || { echo "[ERROR] adropt binary not found"; exit 1; }
export NS3_BINARY
export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"

echo "Running ${TOTAL} sims (${NUM_JOBS} parallel)..."
if command -v parallel &>/dev/null; then
  CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
  cat "${JOB_LIST}" | parallel --joblog "$(cron_joblog run_ned_spread_sweep)" -j "${NUM_JOBS}" --colsep ' ' \
    run_single_sim {1} {2} {3} {4} {5} {6} {7} {8}
else
  cat "${JOB_LIST}" | xargs -P "${NUM_JOBS}" -n 8 bash -c 'run_single_sim "$@"' _
fi | awk -F'|' '{p=int($2*100/$3); printf "[%s/%s] %d%% %s %s %s %s\n",$2,$3,p,$4,$5,$6,$7}'

AGG="${RUN_DIR}/ned_sweep.csv"
first=$(find "${RUN_DIR}/summaries" -name '*.csv' | head -1)
[[ -n "${first}" ]] && head -1 "${first}" > "${AGG}" && \
  for f in "${RUN_DIR}"/summaries/*.csv; do tail -n +2 "$f"; done >> "${AGG}"
echo "Done. Aggregate: ${AGG}  ($(($(wc -l < "${AGG}")-1)) rows)"
