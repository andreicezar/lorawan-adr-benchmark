#!/bin/bash
set -euo pipefail

# Navigate to the FLoRa simulations directory
cd ~/dev/omnet/flora/simulations

echo "=== FLORA FAST RUN ==="

# ----- Source OMNeT++ env once for the build + opp_run calls -----
OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
  set +u
  source "$OMNETPP_ROOT/setenv"
  set -u
fi
INET_ROOT="${INET_ROOT:-/home/andrei/dev/omnet/inet4.4}"
FLORA_SRC="../src"

# ----- Rebuild FLoRa so any local edits to src/ get picked up -----
echo "=== REBUILD FLORA ==="
( cd ~/dev/omnet/flora && make )

# ADRopt SNR sweep (paper Coutaud et al. WiMob 2020, Figs 3 & 4).
# 336 runs: 21 SNR × 4 GW × 2 ADR × 2 FEC. The batch script runs the sim,
# exports JSON, then runs flora_analysis with the adropt profile so plots
# and markdown land in analysis_results/json_<timestamp>_adropt_snr_sweep_*/
# matching the file set produced on the ns-3 side.
BATCH_SCRIPT="./run_flora_batch_export_and_analyze.sh"

# ADRopt SNR sweep — already completed (May 30 with adrOptTrueSnr=true).
# Uncomment to re-run if needed.
# echo "=== RUN ADROPT SNR SWEEP ==="
# bash "$BATCH_SCRIPT" --sim-jobs 8 --profile adropt snr

# ADRopt base/collision/capture — all in one parallel pool for maximum throughput.
echo "=== RUN BASE + COLLISION + CAPTURE (ADROPT) ==="
bash "$BATCH_SCRIPT" --sim-jobs 11 --profile standard base-adropt collision-adropt capture-adropt

# Optional — other scenarios kept handy. Uncomment as needed.
# bash "$BATCH_SCRIPT" --sim-jobs 11 --profile standard base collision capture  # PHY-only (no ADRopt)
# for CASE in CaseA CaseB; do
#   opp_run -r 0 -m -u Cmdenv -n .:"$FLORA_SRC":"$INET_ROOT/src" \
#     -l "$FLORA_SRC/flora" -l "$INET_ROOT/src/INET" \
#     -c "$CASE" examples/fec_check.ini
# done
# for CASE in NoColl Coll Coll3; do
#   opp_run -r 0 -m -u Cmdenv -n .:"$FLORA_SRC":"$INET_ROOT/src" \
#     -l "$FLORA_SRC/flora" -l "$INET_ROOT/src/INET" \
#     -c "$CASE" examples/adropt_compare.ini
# done

echo "=== ALL DONE ==="
