#!/usr/bin/env bash
# Channel-effects grid on BOTH sims, sequentially: ns-3 (3 sweeps + analyses),
# then FLoRa (3 inis + analyses). Launch fully detached (parallel inside uses
# GNU parallel, which aborts on SIGHUP — setsid is REQUIRED):
#   setsid bash ~/dev/chain_channelgrid.sh </dev/null >~/dev/channelgrid.log 2>&1 &
set -uo pipefail
LOG="$HOME/dev/channelgrid.log"
echo "[$(date '+%F %T')] === ns-3 fastrun-channelgrid start ===" | tee -a "$LOG"
bash "$HOME/dev/ns3/ns-3-dev/fastrun-channelgrid.sh" 2>&1 | tee -a "$LOG"
echo "[$(date '+%F %T')] === ns-3 done; FLoRa fastrun-channelgrid start ===" | tee -a "$LOG"
bash "$HOME/dev/omnet/flora/simulations/fastrun-channelgrid.sh" 2>&1 | tee -a "$LOG"
echo "[$(date '+%F %T')] === BOTH DONE ===" | tee -a "$LOG"
