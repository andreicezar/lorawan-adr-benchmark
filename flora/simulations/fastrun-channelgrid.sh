#!/bin/bash
# Channel-effects grid — FLoRa side of the "what is ADRopt missing" study.
# Runs the 3 stochastic-channel inis (ray / shadow / both; the deterministic
# `none` baseline already exists: json_20260629_095839_adropt_ned_dist_4928)
# via the batch runner (sim + export + auto `-s ned` analysis).
#
# 360 runs per ini, 1080 total (~2-3 h on 12 cores at 300 frames).
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd ~/dev/omnet/flora/simulations

OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
  set +u; source "$OMNETPP_ROOT/setenv"; set -u
fi
export INET_ROOT="${INET_ROOT:-/home/andrei/dev/omnet/inet4.4}"

# NOTE: no explicit make here — the batch runner builds FLoRa ONCE per
# invocation, and all 3 inis go into a single invocation below.
echo "=== RUN channel grid (--sim-jobs ${SIM_JOBS:-12}; builds once inside) ==="
bash ./run_flora_batch_export_and_analyze.sh --sim-jobs "${SIM_JOBS:-12}" \
     examples/adropt_ned_chan_ray.ini \
     examples/adropt_ned_chan_shadow.ini \
     examples/adropt_ned_chan_both.ini

echo "=== ALL DONE (per-channel ned analyses in analysis_results/) ==="
