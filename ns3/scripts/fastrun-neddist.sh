#!/bin/bash
# Complete real-distance ADRopt analysis — ns-3.
# Builds ns-3, runs the production distance sweep (run_ned_dist_sweep.sh with the
# full distance set), then analyzes (-s ned) into plots/<run>.
#
# Axes: dist 500..5000 @500m x nED {1,2,5,10,20,50,100,200} x gw {1,2,4,8}
#       x {adropt,adrttn} x fec=true x 1 rep  ->  10*8*4*2 = 640 runs.
#       Deterministic even-spaced ED timing + fading off => fully reproducible.
set -e
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd ~/dev/ns3/ns-3-dev

echo "=== BUILD ns-3 (incremental) ==="
./ns3 build

echo "=== RUN real-distance ADRopt sweep (NUM_JOBS=${NUM_JOBS:-12}) ==="
# SKIP_BUILD=1: built once above; the sweep runner must not rebuild.
DISTANCES="${DISTANCES:-500 1000 1500 2000 2500 3000 3500 4000 4500 5000}" \
NUM_JOBS="${NUM_JOBS:-12}" SKIP_BUILD=1 \
bash scratch/adropt/run_ned_dist_sweep.sh

echo "=== ANALYZE (-s ned -> plots/) ==="
RD=$(ls -dt results/run_neddist_*/ 2>/dev/null | head -1)
if [[ -n "${RD}" ]]; then
  python3 -m lora_analysis -i "${RD%/}" -s ned -o plots
else
  echo "[warn] no results/run_neddist_* dir found — skipping analysis"
fi

echo "=== ALL DONE ==="
