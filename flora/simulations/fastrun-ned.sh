#!/bin/bash
# Fast run — FLoRa multi-ED scaling sweep (fixed-SNR, co-located EDs).
# Rebuilds FLoRa, then runs examples/adropt_ned_fixedsnr.ini via the batch
# runner (sim + export + analyze) with 12 parallel jobs.
set -euo pipefail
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

echo "=== ANALYZE (DER vs nED; + overlay vs latest ns-3) ==="
ED=$(ls -dt json_exports/json_*adropt_ned_fixedsnr*/ 2>/dev/null | head -1)
RD=$(ls -dt ~/dev/ns3/ns-3-dev/results/run_ned_*/ 2>/dev/null | head -1)
ARGS=(); [[ -n "${RD}" ]] && ARGS+=(--ns3 "${RD}"); [[ -n "${ED}" ]] && ARGS+=(--flora "${ED}")
if [[ ${#ARGS[@]} -gt 0 ]]; then
  python3 ~/dev/ned_topology/analyze_ned.py "${ARGS[@]}" -o ~/dev/ned_topology/ned_plots
else
  echo "[warn] no FLoRa export / ns-3 run found — skipping analysis"
fi

echo "=== ALL DONE ==="
