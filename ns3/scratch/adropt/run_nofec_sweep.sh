#!/usr/bin/env bash
# =============================================================================
# run_nofec_sweep.sh — sweep t and eta independently, no FEC, to obtain the
# curves each parameter produces.
#
# The two parameters are swept in isolation so the curves are attributable:
#   set A: t swept, eta = 0
#   set B: eta swept, t = 1.0 (floor disabled)
# with one common baseline (eta = 0, t = 1.0) shared by both.
#
# t is quantised. Measured PER = k/(R+k) with R = historyRange = 20, k = the
# number of missing frame counters in the window, so t only has effect through
# the integer k it selects. The t values below are placed inside the interval
# that selects each k, not spread evenly, because evenly spaced t values would
# repeat the same k and produce duplicate arms.
#
#   k=1 -> PER 0.0476   t in (0.0000, 0.0476]   using 0.03
#   k=2 -> PER 0.0909   t in (0.0476, 0.0909]   using 0.07
#   k=3 -> PER 0.1304   t in (0.0909, 0.1304]   using 0.11
#   k=4 -> PER 0.1667   t in (0.1304, 0.1667]   using 0.15
#   k=5 -> PER 0.2000   t in (0.1667, 0.2000]   using 0.18
#   k=6 -> PER 0.2308   t in (0.2000, 0.2308]   using 0.21
#
# Env overrides: REPEAT (default 3), NUM_JOBS (default 3), SKIP_BUILD=1
# =============================================================================
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd /home/andrei/dev/ns3/ns-3-dev

TOPOLOGY_FILE=${TOPOLOGY_FILE:-/home/andrei/dev/scripturi/ned_topology/dense1k_topology.csv}
[[ -f "${TOPOLOGY_FILE}" ]] || { echo "missing topology: ${TOPOLOGY_FILE}" >&2; exit 1; }

N_DEVICES=1000
N_GATEWAYS=1
SIM_TIME=${SIM_TIME:-65000}
INITIAL_SF=${INITIAL_SF:-7}
INITIAL_TP=${INITIAL_TP:-2}
PKT_INTERVAL=${PKT_INTERVAL:-300}
PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
SHADOWING_SIGMA=${SHADOWING_SIGMA:-3.57}
HISTORY_RANGE=${HISTORY_RANGE:-20}
DEVICE_MARGIN=${DEVICE_MARGIN:-15}
FEC_WINDOW=${FEC_WINDOW:-128}
FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
REPEAT=${REPEAT:-3}
NP=$(nproc 2>/dev/null || echo 8); NUM_JOBS=${NUM_JOBS:-3}
(( NUM_JOBS > NP )) && NUM_JOBS=$NP

RUN_DIR="results/run_nofec_sweep_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

# label|adrType|eta|optimizeTxPower|txPowerPerRatio|nbTransFloorPer|fec
declare -a ARMS=(
  # shared baseline: no margin, no floor
  "base|ns3::AdrOptComponent|0|false|1.0|1.0|false"
  # set A — t swept, eta = 0
  "t_k1|ns3::AdrOptComponent|0|false|1.0|0.03|false"
  "t_k2|ns3::AdrOptComponent|0|false|1.0|0.07|false"
  "t_k3|ns3::AdrOptComponent|0|false|1.0|0.11|false"
  "t_k4|ns3::AdrOptComponent|0|false|1.0|0.15|false"
  "t_k5|ns3::AdrOptComponent|0|false|1.0|0.18|false"
  "t_k6|ns3::AdrOptComponent|0|false|1.0|0.21|false"
  # set B — eta swept, floor disabled
  "eta0.5|ns3::AdrOptComponent|0.5|false|1.0|1.0|false"
  "eta1|ns3::AdrOptComponent|1|false|1.0|1.0|false"
  "eta2|ns3::AdrOptComponent|2|false|1.0|1.0|false"
  "eta4|ns3::AdrOptComponent|4|false|1.0|1.0|false"
  "eta8|ns3::AdrOptComponent|8|false|1.0|1.0|false"
  "eta16|ns3::AdrOptComponent|16|false|1.0|1.0|false"
  # reference line
  "adrttn|ns3::AdrComponent|0|false|1.0|1.0|false"
)

if [[ "${SKIP_BUILD:-0}" != "1" ]]; then
  echo "[build] ./ns3 build adropt"
  ./ns3 build adropt >/dev/null || { echo "build failed" >&2; exit 1; }
fi

NS3_BINARY=$(find build/scratch/adropt -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -n "${NS3_BINARY}" ]] || { echo "cannot locate adropt binary" >&2; exit 1; }
echo "binary: ${NS3_BINARY}"

TOTAL=$(( ${#ARMS[@]} * REPEAT ))
echo "arms: ${#ARMS[@]}  reps: ${REPEAT}  total runs: ${TOTAL}  jobs: ${NUM_JOBS}"
echo "results: ${RUN_DIR}"

run_single() {
  local label="$1" adrType="$2" eta="$3" optTp="$4" perRatio="$5" nbFloor="$6" fec="$7" rep="$8"
  local out="${RUN_DIR}/summaries/${label}_rep${rep}.csv"
  local log="${RUN_DIR}/logs/${label}_rep${rep}.log"
  if "${NS3_BINARY}" \
      --topologyFile=${TOPOLOGY_FILE} \
      --nDevices=${N_DEVICES} --nGateways=${N_GATEWAYS} \
      --simTime=${SIM_TIME} --pktInterval=${PKT_INTERVAL} --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} --shadowingSigmaDb=${SHADOWING_SIGMA} \
      --adrMarginEta=${eta} \
      --optimizeTxPower=${optTp} \
      --adrTxPowerPerRatio=${perRatio} \
      --adrNbTransFloorPer=${nbFloor} \
      --historyRange=${HISTORY_RANGE} \
      --deviceMargin=${DEVICE_MARGIN} \
      --adrType=${adrType} --fec=${fec} \
      --fecWindow=${FEC_WINDOW} --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${out} --rngRun=$((rep + 1)) > "${log}" 2>&1; then
    echo "OK    ${label} rep${rep}"
  else
    echo "FAIL  ${label} rep${rep}  (${log})"
  fi
}
export -f run_single
export NS3_BINARY TOPOLOGY_FILE N_DEVICES N_GATEWAYS SIM_TIME PKT_INTERVAL PKT_SIZE
export INITIAL_SF INITIAL_TP FADING_MODEL SHADOWING_SIGMA HISTORY_RANGE DEVICE_MARGIN
export FEC_WINDOW FEC_REDUNDANCY RUN_DIR

for arm in "${ARMS[@]}"; do
  IFS='|' read -r label adrType eta optTp perRatio nbFloor fec <<< "$arm"
  for ((rep = 0; rep < REPEAT; rep++)); do
    printf '%s\0' "${label}|${adrType}|${eta}|${optTp}|${perRatio}|${nbFloor}|${fec}|${rep}"
  done
done | xargs -0 -P "${NUM_JOBS}" -I{} bash -c '
  IFS="|" read -r l a e o p n f r <<< "{}"
  run_single "$l" "$a" "$e" "$o" "$p" "$n" "$f" "$r"'

echo "done: ${RUN_DIR}"
