#!/usr/bin/env bash
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
# =============================================================================
# Multi-ED scaling sweep (fixed-SNR, co-located EDs).
# Same ADRopt settings as run_snr_sweep.sh; the ONLY new axis is nDevices.
# EDs are co-located at origin (fixed-SNR => every ED equivalent), GWs ring at
# the link-budget distance. Mirrors FLoRa examples/adropt_ned_fixedsnr.ini.
#
# Axes (override via env):
#   N_DEVICES   default "1 2 3 4 5 6 7 8 9 10"
#   MEAN_SNR_DB default "-16 0"      (transition + plateau)
#   N_GATEWAYS  default "1 2 4 8"
#   ADR_TYPES   default "ns3::AdrOptComponent ns3::AdrComponent"
#   FEC_MODES   default "true"
#   REPEAT      default 5      NUM_JOBS default max(nproc,12)
# =============================================================================
read -ra N_DEVICES  <<< "${N_DEVICES:-1 2 3 4 5 6 7 8 9 10}"
read -ra MEAN_SNR_DB<<< "${MEAN_SNR_DB:--16 0}"
read -ra N_GATEWAYS <<< "${N_GATEWAYS:-1 2 4 8}"
read -ra ADR_TYPES  <<< "${ADR_TYPES:-ns3::AdrOptComponent ns3::AdrComponent}"
read -ra FEC_MODES  <<< "${FEC_MODES:-true}"

SIM_TIME=${SIM_TIME:-600300}          # ~2001 frames at 300 s (matches FLoRa)
INITIAL_SF=${INITIAL_SF:-12}; INITIAL_TP=${INITIAL_TP:-14}
PKT_INTERVAL=${PKT_INTERVAL:-300}; PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
RAYLEIGH_DOPPLER_HZ=${RAYLEIGH_DOPPLER_HZ:-80}; RAYLEIGH_OSCILLATORS=${RAYLEIGH_OSCILLATORS:-20}
HISTORY_RANGE=${HISTORY_RANGE:-20}; DEVICE_MARGIN=${DEVICE_MARGIN:-15}
FEC_WINDOW=${FEC_WINDOW:-128}; FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
REPEAT=${REPEAT:-5}
NP=$(nproc 2>/dev/null || echo 12); NUM_JOBS=${NUM_JOBS:-$(( NP > 12 ? NP : 12 ))}

RESULTS_DIR="${RESULTS_DIR:-results}"
RUN_DIR="${RESULTS_DIR}/run_ned_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

run_single_sim() {
  local NDEV=$1 SNR=$2 NGW=$3 ADR=$4 FEC=$5 RUN_DIR=$6 COUNTER=$7 TOTAL=$8 REP=${9:-0}
  local FEC_TAG; FEC_TAG=$([ "${FEC}" == "true" ] && echo fec || echo nofec)
  local ADR_TAG; ADR_TAG=$(echo "${ADR}" | sed 's/ns3:://;s/Component//' | tr '[:upper:]' '[:lower:]')
  local SNR_TAG="${SNR//-/m}"; SNR_TAG="${SNR_TAG//./p}"
  local BASE="${ADR_TAG}_ned${NDEV}_snr${SNR_TAG}_gw${NGW}_${FEC_TAG}_r${REP}"
  local OUT="${RUN_DIR}/summaries/${BASE}.csv"; local LOG="${RUN_DIR}/logs/${BASE}.log"
  if "${NS3_BINARY}" \
      --meanSnrDb=${SNR} --nDevices=${NDEV} --nGateways=${NGW} \
      --simTime=${SIM_TIME} --pktInterval=${PKT_INTERVAL} --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} --rayleighDopplerHz=${RAYLEIGH_DOPPLER_HZ} \
      --rayleighOscillators=${RAYLEIGH_OSCILLATORS} --historyRange=${HISTORY_RANGE} \
      --deviceMargin=${DEVICE_MARGIN} --adrType=${ADR} --fec=${FEC} \
      --fecWindow=${FEC_WINDOW} --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${OUT} --rngRun=$((REP + 1)) > "${LOG}" 2>&1; then
    echo "SUCCESS|${COUNTER}|${TOTAL}|${ADR_TAG}|ned${NDEV}|snr${SNR_TAG}|gw${NGW}|${FEC_TAG}"
  else
    echo "FAILED|${COUNTER}|${TOTAL}|${ADR_TAG}|ned${NDEV}|snr${SNR_TAG}|gw${NGW}|${FEC_TAG}"
  fi
}
export -f run_single_sim
export SIM_TIME INITIAL_SF INITIAL_TP PKT_INTERVAL PKT_SIZE FADING_MODEL
export RAYLEIGH_DOPPLER_HZ RAYLEIGH_OSCILLATORS HISTORY_RANGE DEVICE_MARGIN
export FEC_WINDOW FEC_REDUNDANCY

TOTAL=$(( ${#N_DEVICES[@]} * ${#MEAN_SNR_DB[@]} * ${#N_GATEWAYS[@]} * ${#ADR_TYPES[@]} * ${#FEC_MODES[@]} * REPEAT ))
echo "Multi-ED sweep: nED={${N_DEVICES[*]}} snr={${MEAN_SNR_DB[*]}} gw={${N_GATEWAYS[*]}}"
echo "  adr={${ADR_TYPES[*]}} fec={${FEC_MODES[*]}} reps=${REPEAT}  ->  ${TOTAL} runs, ${NUM_JOBS} jobs"

JOB_LIST="${RUN_DIR}/jobs.txt"; COUNTER=0
for NDEV in "${N_DEVICES[@]}"; do for SNR in "${MEAN_SNR_DB[@]}"; do
  for NGW in "${N_GATEWAYS[@]}"; do for ADR in "${ADR_TYPES[@]}"; do
    for FEC in "${FEC_MODES[@]}"; do for ((REP=0; REP<REPEAT; REP++)); do
      COUNTER=$((COUNTER+1))
      echo "${NDEV} ${SNR} ${NGW} ${ADR} ${FEC} ${RUN_DIR} ${COUNTER} ${TOTAL} ${REP}"
    done; done; done; done; done; done > "${JOB_LIST}"

[[ -x ./ns3 ]] || { echo "[ERROR] run from ns-3 root"; exit 1; }
echo "Building ns-3 ..."; ./ns3 build 2>&1 | tail -1
NS3_BINARY=$(find "$PWD/build/scratch/adropt" -maxdepth 1 -name 'ns3*-adropt-*' -type f -executable | head -1)
[[ -n "${NS3_BINARY}" ]] || { echo "[ERROR] adropt binary not found"; exit 1; }
export NS3_BINARY
export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"

echo "Running ${TOTAL} sims (${NUM_JOBS} parallel)..."
if command -v parallel &>/dev/null; then
  CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
  cat "${JOB_LIST}" | parallel --joblog "$(cron_joblog run_ned_sweep)" -j "${NUM_JOBS}" --colsep ' ' \
    run_single_sim {1} {2} {3} {4} {5} {6} {7} {8} {9}
else
  cat "${JOB_LIST}" | xargs -P "${NUM_JOBS}" -n 9 bash -c 'run_single_sim "$@"' _
fi | awk -F'|' '{p=int($2*100/$3); printf "[%s/%s] %d%% %s %s %s %s %s\n",$2,$3,p,$4,$5,$6,$7,$8}'

# aggregate
AGG="${RUN_DIR}/ned_sweep.csv"
first=$(find "${RUN_DIR}/summaries" -name '*.csv' | head -1)
[[ -n "${first}" ]] && head -1 "${first}" > "${AGG}" && \
  for f in "${RUN_DIR}"/summaries/*.csv; do tail -n +2 "$f"; done >> "${AGG}"
echo "Done. Aggregate: ${AGG}  ($(($(wc -l < "${AGG}")-1)) rows)"
