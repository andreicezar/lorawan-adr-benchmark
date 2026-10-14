#!/usr/bin/env bash
# Wait until the ns-3 multi-ED sweep finishes, then launch the FLoRa one.
# Detects completion by the absence of run_ned_sweep.sh (covers build, the
# parallel sim phase, and aggregation). Requires 2 consecutive idle checks so a
# momentary gap can't trigger FLoRa early.
LOG="$HOME/dev/ned_chain.log"
echo "[$(date '+%F %T')] watching ns-3 run_ned_sweep.sh ..." | tee -a "$LOG"

misses=0
while [ "$misses" -lt 2 ]; do
  if pgrep -f 'run_ned_sweep.sh' >/dev/null 2>&1; then
    misses=0
  else
    misses=$((misses + 1))
  fi
  sleep 30
done

echo "[$(date '+%F %T')] ns-3 sweep finished -> launching FLoRa fastrun-ned.sh" | tee -a "$LOG"
bash "$HOME/dev/omnet/flora/simulations/fastrun-ned.sh" 2>&1 | tee -a "$LOG"
echo "[$(date '+%F %T')] FLoRa fastrun-ned.sh done." | tee -a "$LOG"
