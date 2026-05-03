#!/usr/bin/env bash
set -euo pipefail
cd /home/andrei/dev/omnet/flora/simulations/examples
source /home/andrei/tools/omnetpp-6.2.0/setenv 2>/dev/null

NED_PATH=".:..:../src:../../inet4.4/src"
opp_run -u Cmdenv -c General -r 6 \
  -f adropt_fec_min.ini \
  -n "$NED_PATH" \
  -l /home/andrei/dev/omnet/flora/src/flora \
  -l /home/andrei/dev/omnet/inet4.4/src/INET \
  > /tmp/flora_debug_run6.log 2>&1 || true

echo "EXIT_CODE=$?"
echo "--- Last 50 lines ---"
tail -50 /tmp/flora_debug_run6.log
