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

# ADRopt SNR sweep (paper Coutaud et al. WiMob 2020, Figs 3 & 4).
# 336 runs: 21 SNR × 4 GW × 2 ADR × 2 FEC. The batch script runs the sim,
# exports JSON, then runs python3 -m lora_analysis snr --sim flora (adropt profile) so plots
# and markdown land in analysis_results/json_<timestamp>_adropt_snr_sweep_*/
# matching the file set produced on the ns-3 side.
#
# ANALYSIS PARITY (with the ns-3 fastrun scripts):
#   The batch script already analyzes every scenario it is given — for each one
#   it runs `python3 -m lora_analysis phy|snr|ned --sim flora` (per-scenario profile) AND
#   `python3 -m lora_analysis pierderi --sim flora` (lora_analysis/phy/flora/packet_loss_breakdown.py),
#   base included, into analysis_results/<json_dir>/ and
#   analysis_results/loss_breakdown/<json_dir>/. This happens automatically
#   unless --no-analyze is passed, so — unlike the ns-3 fastruns — there are no
#   separate per-scenario analyzer calls to add here.
BATCH_SCRIPT="./run_flora_batch_export_and_analyze.sh"

# ADRopt SNR sweep (paper Coutaud et al. WiMob 2020, Figs 3 & 4).
# Runs the sim, exports JSON, then lora_analysis snr --sim flora (adropt profile) +
# packet_loss_breakdown — same as the other scenarios below.
echo "=== RUN ADROPT SNR SWEEP ==="
bash "$BATCH_SCRIPT" --sim-jobs 12 --profile adropt snr

# ADRopt base/collision/capture — all in one parallel pool for maximum throughput.
# (Each scenario is analyzed + loss-broken-down by the batch script; see note above.)
# echo "=== RUN BASE + COLLISION + CAPTURE (ADROPT) ==="
# bash "$BATCH_SCRIPT" --sim-jobs 11 --profile standard base-adropt collision-adropt capture-adropt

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
