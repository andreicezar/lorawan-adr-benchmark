#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

# =============================================================================
# ADRopt no-FEC cross-simulator diagnostic.
#
# Runs the adropt_compare scratch for three sub-tests:
#   NoColl  EDs at ±2000 m, staggered TX, 1 channel — PHY baseline.
#   Coll    EDs co-located, synchronised, 3 dB power gap, 1 channel —
#           pure capture-matrix test (every TX collides).
#   Coll3   Same as Coll but 3 channels — only ~1/3 of TXs collide,
#           isolating channel-diversity from the capture-matrix effect.
# Cross-checked by tools/compare_adropt.py against the matching FLoRa
# runs (examples/adropt_compare.ini).
# =============================================================================

RUN_DIR="results/adropt_compare"
mkdir -p "${RUN_DIR}/logs"
OUTPUT_FILE="${RUN_DIR}/summary.csv"
rm -f "${OUTPUT_FILE}"  # fresh run

run_case() {
  local CASE_TAG="$1"
  local LOG_FILE="${RUN_DIR}/logs/${CASE_TAG}.log"
  echo "=== case ${CASE_TAG} ==="
  ./ns3 run "scratch/adropt_compare/adropt_compare \
      --case=${CASE_TAG} \
      --outputFile=${OUTPUT_FILE}" > "${LOG_FILE}" 2>&1
  echo "    log: ${LOG_FILE}"
}

run_case "NoColl"
run_case "Coll"
run_case "Coll3"

echo
echo "=== combined summary ==="
cat "${OUTPUT_FILE}"
