#!/bin/bash
# Complete real-distance ADRopt analysis — FLoRa.
# Rebuilds FLoRa, runs examples/adropt_ned_dist.ini via the batch runner
# (sim + export + auto-analyze). The batch runner auto-detects ned scenarios
# and runs `-s ned`, so plots land in analysis_results/<json_dir>/.
#
# Axes: dist 500..5000 @500m x nED {1,2,5,10,20,50,100,200} x gw {1,2,4,8}
#       x {adropt,adrttn} x fec=true x 1 rep  ->  640 runs.
#       Deterministic even-spaced ED timing + fading off => fully reproducible.
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd ~/dev/omnet/flora/simulations

OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
  set +u; source "$OMNETPP_ROOT/setenv"; set -u
fi
export INET_ROOT="${INET_ROOT:-/home/andrei/dev/omnet/inet4.4}"

# NOTE: no explicit make here — the batch runner builds FLoRa once internally.
echo "=== RUN real-distance ADRopt sweep (--sim-jobs ${SIM_JOBS:-12}; builds once inside) ==="
bash ./run_flora_batch_export_and_analyze.sh --sim-jobs "${SIM_JOBS:-12}" \
     examples/adropt_ned_dist.ini

echo "=== ALL DONE (analysis auto-ran via -s ned -> analysis_results/) ==="
