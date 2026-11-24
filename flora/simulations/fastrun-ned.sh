#!/bin/bash
# Fast run — FLoRa multi-ED scaling sweep (fixed-SNR, co-located EDs).
# Rebuilds FLoRa, then runs examples/adropt_ned_fixedsnr.ini via the batch
# runner (sim + export + analyze) with 12 parallel jobs.
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd ~/dev/omnet/flora/simulations

OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
  set +u; source "$OMNETPP_ROOT/setenv"; set -u
fi
export INET_ROOT="${INET_ROOT:-/home/andrei/dev/omnet/inet4.4}"

echo "=== REBUILD FLoRa ==="
( cd ~/dev/omnet/flora && make )

echo "=== RUN multi-ED fixed-SNR sweep (--sim-jobs ${SIM_JOBS:-12}) ==="
# Axes: snr={-16,0} x nED=1..10 x gw={1,2,4,8} x {adropt,adrttn} x fec=true x 5 reps.
bash ./run_flora_batch_export_and_analyze.sh --sim-jobs "${SIM_JOBS:-12}" \
     examples/adropt_ned_fixedsnr.ini

echo "=== ANALYSIS (DER vs nED) ==="
# The batch runner above already ran python3 -m lora_analysis ned --sim flora on the export, into
# analysis_results/<export>/ (der_*_vs_ned_*.png, ned_summary.csv); the ns-3 side is
# python3 -m lora_analysis ned --input <run_ned_*>. The former ns-3 / FLoRa overlay
# (ned_topology/analyze_ned.py) is in ~/dev/scripturi/istoric/ (2026-10-13).
ED=$(ls -dt json_exports/json_*adropt_ned_fixedsnr*/ 2>/dev/null | head -1)
if [[ -n "${ED}" ]]; then
  echo "FLoRa: analysis_results/$(basename "${ED%/}")/"
else
  echo "[warn] no FLoRa export found"
fi

echo "=== ALL DONE ==="
