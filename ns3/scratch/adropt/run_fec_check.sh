#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# fec_check scenario — ns-3 side.
#
# Cross-checked by tools/verify_fec_correctness.py against FLoRa's
# fec_check.ini output. Same scenario name on both simulators.
#
# Setup (must match examples/fec_check.ini on the FLoRa side):
#   1 ED, 1 GW, ADR fully disabled, no fading, mean SNR = 20 dB,
#   SF7, TP=14 dBm, payload=15 B, pktInterval=60 s, simTime=19200 s.
#   The FEC encoder skips on-air transmission of selected SOURCE seqs
#   (--fecDropPattern) while still pushing them to its sliding window;
#   the decoder must reconstruct every dropped source from later CODED.
#
# Sub-tests (both expect 100% recovery):
#   A:  fecDropPattern=every:4
#   B:  fecDropPattern=every:2
# =============================================================================

MEAN_SNR_DB=20
N_GATEWAYS=1
FADING_MODEL=none
INITIAL_SF=7
INITIAL_TP=14
PKT_INTERVAL=60
PKT_SIZE=15
FEC_REDUNDANCY=2
FEC_WINDOW=32
SIM_TIME=19200

RUN_DIR="results/fec_check"
mkdir -p "${RUN_DIR}/summaries" "${RUN_DIR}/logs"
# Wipe previous runs so the combined summary.csv is fresh.
rm -f "${RUN_DIR}/summaries/"*.csv "${RUN_DIR}/summary.csv"

run_case() {
  local CASE_TAG="$1"
  local DROP_PATTERN="$2"
  local OUTPUT_FILE="${RUN_DIR}/summaries/${CASE_TAG}.csv"
  local LOG_FILE="${RUN_DIR}/logs/${CASE_TAG}.log"

  echo "=== case ${CASE_TAG}: fecDropPattern=${DROP_PATTERN} ==="
  ./ns3 run "scratch/adropt/adropt \
      --meanSnrDb=${MEAN_SNR_DB} \
      --nGateways=${N_GATEWAYS} \
      --simTime=${SIM_TIME} \
      --pktInterval=${PKT_INTERVAL} \
      --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} \
      --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} \
      --enableAdr=false \
      --edAdrBit=false \
      --fec=true \
      --fecWindow=${FEC_WINDOW} \
      --fecRedundancy=${FEC_REDUNDANCY} \
      --fecDropPattern=${DROP_PATTERN} \
      --outputFile=${OUTPUT_FILE}" > "${LOG_FILE}" 2>&1
  echo "    written: ${OUTPUT_FILE}"
}

run_case "A" "every:4"
run_case "B" "every:2"

# Combine the two single-row CSVs into one summary (header from A, rows from both).
SUMMARY="${RUN_DIR}/summary.csv"
{
  head -n 1 "${RUN_DIR}/summaries/A.csv"
  tail -n +2 "${RUN_DIR}/summaries/A.csv"
  tail -n +2 "${RUN_DIR}/summaries/B.csv"
} > "${SUMMARY}"
echo "Combined summary: ${SUMMARY}"
