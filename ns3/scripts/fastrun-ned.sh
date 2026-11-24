#!/bin/bash
# Fast run — ns-3 multi-ED scaling sweep (fixed-SNR, co-located EDs).
# Builds ns-3 (incremental, picks up the adropt.cc multi-ED change), then runs
# scratch/adropt/run_ned_sweep.sh with >=12 parallel jobs.
set -e
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd ~/dev/ns3/ns-3-dev

echo "=== BUILD ns-3 (incremental) ==="
./ns3 build

echo "=== RUN multi-ED sweep (NUM_JOBS=${NUM_JOBS:-12}) ==="
# Axes default: nED=1..10 x snr={-16,0} x gw={1,2,4,8} x {adropt,adrttn} x fec=true x 5 reps.
NUM_JOBS="${NUM_JOBS:-12}" bash scratch/adropt/run_ned_sweep.sh

echo "=== ANALYZE (DER vs nED -> plots/) ==="
RD=$(ls -dt results/run_ned_*/ 2>/dev/null | head -1)
if [[ -n "${RD}" ]]; then
  python3 -m lora_analysis ned --input "${RD%/}" --output plots
else
  echo "[warn] no results/run_ned_* dir found — skipping analysis"
fi

echo "=== ALL DONE ==="
