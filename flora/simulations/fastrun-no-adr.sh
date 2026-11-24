#!/bin/bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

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

BATCH_SCRIPT="./run_flora_batch_export_and_analyze.sh"

echo "=== RUN BASE + COLLISION + CAPTURE (STANDARD) ==="
bash "$BATCH_SCRIPT" --sim-jobs 11 --profile standard base collision capture

echo "=== ALL DONE ==="
