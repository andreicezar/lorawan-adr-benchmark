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

# Deterministic GF(256) FEC correctness check (CaseA: every:4 drops,
# CaseB: every:2 drops). Cross-checked by tools/verify_fec_correctness.py.
echo "=== RUN FEC CORRECTNESS CHECK ==="
for CASE in CaseA CaseB; do
  echo "    $CASE"
  opp_run -r 0 -m -u Cmdenv \
    -n .:"$FLORA_SRC":"$INET_ROOT/src" \
    -l "$FLORA_SRC/flora" -l "$INET_ROOT/src/INET" \
    -c "$CASE" examples/fec_check.ini
done

# ADRopt no-FEC cross-simulator diagnostic (2 EDs).
#   NoColl : EDs at ±2000 m, staggered TX → no overlap
#   Coll   : EDs co-located at 100 m, simultaneous TX, 3 dB power gap
# Pair with tools/compare_adropt.py for the per-ED comparison table.
echo "=== RUN ADROPT COMPARE DIAGNOSTIC ==="
for CASE in NoColl Coll Coll3; do
  echo "    $CASE"
  opp_run -r 0 -m -u Cmdenv \
    -n .:"$FLORA_SRC":"$INET_ROOT/src" \
    -l "$FLORA_SRC/flora" -l "$INET_ROOT/src/INET" \
    -c "$CASE" examples/adropt_compare.ini
done

# Optional — paper SNR sweep (672 runs, ADRopt vs ADR-TTN, paper Figs 3 & 4).
# Uncomment to also reproduce the paper figures alongside the diagnostics.
# BATCH_SCRIPT="./run_flora_batch_export_and_analyze.sh"
# bash "$BATCH_SCRIPT" --sim-jobs 8 --profile adropt snr

echo "=== ALL DONE ==="
