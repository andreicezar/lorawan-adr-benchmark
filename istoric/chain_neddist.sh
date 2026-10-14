#!/usr/bin/env bash
# Run the complete real-distance ADRopt analysis on BOTH sims, sequentially:
# ns-3 first (faster), then FLoRa. Each step builds, sweeps, and auto-analyzes.
# Launch detached, e.g.:  nohup bash ~/dev/chain_neddist.sh &> ~/dev/neddist_chain.log &
set -uo pipefail
LOG="$HOME/dev/neddist_chain.log"
echo "[$(date '+%F %T')] === ns-3 fastrun-neddist start ===" | tee -a "$LOG"
bash "$HOME/dev/ns3/ns-3-dev/fastrun-neddist.sh" 2>&1 | tee -a "$LOG"
echo "[$(date '+%F %T')] === ns-3 done; FLoRa fastrun-neddist start ===" | tee -a "$LOG"
bash "$HOME/dev/omnet/flora/simulations/fastrun-neddist.sh" 2>&1 | tee -a "$LOG"
echo "[$(date '+%F %T')] === BOTH DONE ===" | tee -a "$LOG"
