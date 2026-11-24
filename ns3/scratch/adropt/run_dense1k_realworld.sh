#!/usr/bin/env bash
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
# =============================================================================
# DENSE1K REAL-WORLD — ns-3 counterpart of FLoRa's adropt_dense1k_rw_*.ini.
# Production-like: SF12/14 dBm join defaults (ADR must DESCEND), no FEC,
# ED duty cycle enforced (built into SetRegion(EU)), GW axis {1,2,4}
# (frozen ring at 2000 m for ngw>1, from dense1k_topology.csv).
#
# Arms: stock ADRopt / nbeta (eta2+floor) / all (nbeta+pow+guard) / ADR-TTN.
# 4 arms x 3 GW counts x 3 reps = 36 runs.
#
# 2026-10-05 (P6, campania finala): bratul rw_eta8_t0.05 (ADRopt + marja eta 8 + prag t 0,05) si:
#   ARMS_ONLY="a,b"   numai bratele numite
#   EXTRA_ARGS="..."  argumente adaugate la fiecare rulare (propagarea FLoRa, limita UE in cautare)
#   RUN_TAG           adaugat la numele folderului; DRY_RUN=1 numara rularile si iese
# =============================================================================
TOPOLOGY_FILE=${TOPOLOGY_FILE:-/home/andrei/dev/scripturi/ned_topology/dense1k_topology.csv}
SIM_TIME=${SIM_TIME:-65000}
REPEAT=${REPEAT:-3}
NUM_JOBS=${NUM_JOBS:-3}
read -ra GATEWAYS <<< "${GATEWAYS:-1 2 4}"
EXTRA_ARGS=${EXTRA_ARGS:-}

RESULTS_DIR="${RESULTS_DIR:-results}"
RUN_DIR="${RESULTS_DIR}/run_dense1k_rw${RUN_TAG:+_${RUN_TAG}}_$(date +%Y%m%d_%H%M%S)"

# label|adrType|eta|optTp|perRatio|nbFloor
declare -a ARMS=(
  "rw_stock|ns3::AdrOptComponent|0|false|1.0|1.0"
  "rw_nbeta|ns3::AdrOptComponent|2|false|1.0|0.05"
  "rw_all|ns3::AdrOptComponent|2|true|0.3|0.05"
  "rw_adrttn|ns3::AdrComponent|0|false|1.0|1.0"
  "rw_eta8_t0.05|ns3::AdrOptComponent|8|false|1.0|0.05"
)
if [[ -n "${ARMS_ONLY:-}" ]]; then
  declare -a _sel=()
  IFS=',' read -r -a _want <<< "${ARMS_ONLY//[[:space:]]/}"
  for _w in "${_want[@]}"; do
    _hit=0
    for _a in "${ARMS[@]}"; do [[ "${_a%%|*}" == "$_w" ]] && { _sel+=("$_a"); _hit=1; }; done
    (( _hit )) || { echo "Error: ARMS_ONLY contine bratul necunoscut '$_w'" >&2; exit 1; }
  done
  ARMS=("${_sel[@]}")
fi
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  echo "DRY_RUN: $(( ${#ARMS[@]} * ${#GATEWAYS[@]} * REPEAT )) rulari: ${ARMS[*]%%|*} x gw {${GATEWAYS[*]}} x ${REPEAT}"
  echo "argumente in plus: ${EXTRA_ARGS:-(niciunul)}"
  exit 0
fi
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

if [[ "${SKIP_BUILD:-0}" != "1" ]]; then
  ./ns3 build adropt >/dev/null || { echo "build failed" >&2; exit 1; }
fi
NS3_BINARY=$(find build/scratch/adropt -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -n "${NS3_BINARY}" ]] || { echo "binary not found" >&2; exit 1; }
echo "Using binary: ${NS3_BINARY}"
TOTAL=$(( ${#ARMS[@]} * ${#GATEWAYS[@]} * REPEAT ))
echo "Total runs: ${TOTAL}  Results: ${RUN_DIR}"

run_single() {
  local label="$1" adrType="$2" eta="$3" optTp="$4" perRatio="$5" nbFloor="$6"
  local ngw="$7" rep="$8" counter="$9" total="${10}"
  local out="${RUN_DIR}/summaries/${label}_gw${ngw}_rep${rep}.csv"
  local log="${RUN_DIR}/logs/${label}_gw${ngw}_rep${rep}.log"
  local ea=(); read -r -a ea <<< "${EXTRA_ARGS:-}"
  if "${NS3_BINARY}" \
      --topologyFile=${TOPOLOGY_FILE} --nDevices=1000 --nGateways=${ngw} \
      --simTime=${SIM_TIME} --pktInterval=300 --pktSize=15 \
      --initialSF=12 --initialTP=14 \
      --fadingModel=rayleigh --shadowingSigmaDb=3.57 \
      --adrMarginEta=${eta} --optimizeTxPower=${optTp} \
      --adrTxPowerPerRatio=${perRatio} --adrNbTransFloorPer=${nbFloor} \
      --historyRange=20 --deviceMargin=15 \
      --adrType=${adrType} --fec=false \
      --outputFile=${out} --rngRun=$((rep + 1)) "${ea[@]}" > "${log}" 2>&1; then
    echo "[${counter}/${total}] SUCCESS  ${label}  gw${ngw}  rep${rep}"
  else
    echo "[${counter}/${total}] FAILED   ${label}  gw${ngw}  rep${rep}  (see ${log})"
  fi
}
export -f run_single
export NS3_BINARY TOPOLOGY_FILE SIM_TIME RUN_DIR EXTRA_ARGS
echo "Argumente in plus: ${EXTRA_ARGS:-(niciunul)}"

JOBLIST=$(mktemp); counter=0
for arm in "${ARMS[@]}"; do
  IFS='|' read -r label adrType eta optTp perRatio nbFloor <<< "${arm}"
  for ngw in "${GATEWAYS[@]}"; do
    for ((r = 0; r < REPEAT; r++)); do
      counter=$((counter + 1))
      printf "run_single %q %q %s %s %s %s %s %d %d %d\n" \
        "${label}" "${adrType}" "${eta}" "${optTp}" "${perRatio}" "${nbFloor}" \
        "${ngw}" "${r}" "${counter}" "${TOTAL}" >> "${JOBLIST}"
    done
  done
done
CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
parallel --joblog "$(cron_joblog run_dense1k_realworld)" -j "${NUM_JOBS}" --no-notice < "${JOBLIST}"
rm -f "${JOBLIST}"
echo "Done: ${RUN_DIR}/summaries/"
