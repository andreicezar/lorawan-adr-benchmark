#!/bin/bash
# Channel-effects grid — ns-3 side of the "what is ADRopt missing" study.
# Runs the real-distance multi-ED sweep under three stochastic channels
# (the deterministic `none` baseline already exists: run_neddist_20260629_090252):
#   ray    : i.i.d. Rayleigh fading          (FADING_MODEL=rayleigh)
#   shadow : per-frame log-normal sigma=3.57 (SHADOWING_SIGMA=3.57)
#   both   : rayleigh + shadowing            (realistic urban channel)
#
# Common axes: d {1000,2500,4000} x nED {1,10,50,100,200} x GW {1,2,4,8}
#              x {adropt,adrttn} x fec=true x REPEAT=3  ->  360 runs/channel,
#              1080 total (~30-45 min on 12 cores at 300 frames).
# Each channel gets its own run dir (RUN_TAG) + `-s ned` analysis into plots/.
set -e
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd ~/dev/ns3/ns-3-dev

echo "=== BUILD ns-3 (incremental) ==="
./ns3 build

COMMON_DISTS="1000 2500 4000"
COMMON_NEDS="1 10 50 100 200"

run_one() { # $1=tag $2=fading $3=sigma
  echo "=== SWEEP channel=$1 (fading=$2 sigma=$3) ==="
  # SKIP_BUILD=1: built ONCE at the top of this script; sweeps must not rebuild.
  DISTANCES="$COMMON_DISTS" N_DEVICES="$COMMON_NEDS" REPEAT=3 SKIP_BUILD=1 \
  FADING_MODEL="$2" SHADOWING_SIGMA="$3" RUN_TAG="$1" \
  NUM_JOBS="${NUM_JOBS:-12}" bash scratch/adropt/run_ned_dist_sweep.sh
  RD=$(ls -dt results/run_neddist_"$1"_*/ 2>/dev/null | head -1)
  if [[ -n "${RD}" ]]; then
    echo "=== ANALYZE $1 -> plots/ ==="
    python3 -m lora_analysis -i "${RD%/}" -s ned -o plots
  fi
}

run_one ray    rayleigh 0
run_one shadow none     3.57
run_one both   rayleigh 3.57

echo "=== ALL CHANNELS DONE ==="
