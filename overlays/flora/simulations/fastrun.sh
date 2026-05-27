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

# Base / collision / capture scenarios — full PHY parametric sweeps,
# parallelised by the batch script.
#   base       1 ED → 1 GW coverage sweep
#   collision  1 GW, 2 EDs same SF/TP/channel, synchronised
#   capture    1 GW, 2 EDs different SF/TP, capture effect
BATCH_SCRIPT="./run_flora_batch_export_and_analyze.sh"
echo "=== RUN BASE / COLLISION / CAPTURE ==="
bash "$BATCH_SCRIPT" --sim-jobs 8 --profile standard base collision capture

# Optional — earlier diagnostics & paper SNR sweep. Uncomment as needed.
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
# bash "$BATCH_SCRIPT" --sim-jobs 8 --profile adropt snr   # paper SNR sweep

echo "=== ALL DONE ==="
