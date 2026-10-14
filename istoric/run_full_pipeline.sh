#!/usr/bin/env bash
#==============================================================================
# Full ADRopt-replication pipeline — build ONCE, then run four phases in order:
#
#   1) ns-3  no-ADR     (base, collision, capture           — PHY only)
#   2) FLoRa no-ADR     (base, collision, capture           — PHY only)
#   3) ns-3  ADRopt     (base-adropt, collision-adropt, capture-adropt + FEC)
#   4) FLoRa ADRopt     (base-adropt, collision-adropt, capture-adropt + FEC)
#
# A single ns-3 clean build and a single FLoRa `make` are done up front; the
# four phases reuse those binaries (ADR mode is chosen at run time, not build
# time). Every phase is timed and a summary table prints at the end.
#
# Tip: run inside tmux so a WSL hiccup doesn't kill a multi-hour job:
#        tmux new -s pipe 'bash ~/dev/run_full_pipeline.sh'
#==============================================================================

NS3=/home/andrei/dev/ns3/ns-3-dev
FLORA=/home/andrei/dev/omnet/flora
FLORASIM=$FLORA/simulations
OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
INET_ROOT="${INET_ROOT:-/home/andrei/dev/omnet/inet4.4}"
export INET_ROOT
SIM_JOBS="${SIM_JOBS:-12}"          # FLoRa parallel sim jobs (12 logical cores)

LOG="$HOME/dev/pipeline_$(date +%Y%m%d_%H%M%S).log"
declare -a PH_NAME PH_ELAPSED PH_RC

# Mirror EVERYTHING (this script + every sub-process it launches) to the console
# and the log file at the same time. Done once here, so individual commands need
# no per-line `tee` and nothing can slip past the log.
exec > >(tee -a "$LOG") 2>&1

log(){ echo "$@"; }

# Source the OMNeT++ environment once (needed for FLoRa make + opp_run).
source_omnet(){
  if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
    # setenv references unset vars; relax nounset just for the source.
    set +u
    source "$OMNETPP_ROOT/setenv" >/dev/null 2>&1
    set +u
  else
    log "[WARN] OMNeT++ setenv not found at $OMNETPP_ROOT/setenv — FLoRa steps may fail."
  fi
}

# run_phase <label> <function-name> [args...]
run_phase(){
  local label="$1"; shift
  log ""
  log "############################################################"
  log "### PHASE: $label"
  log "### start: $(date '+%F %T')"
  log "############################################################"
  local s e rc mins secs
  s=$(date +%s)
  # Run each phase in a SUBSHELL so environment changes never leak between
  # phases. This is the real fix for the earlier crash: the FLoRa phases source
  # the OMNeT++ setenv (alters PATH / include paths / compiler env), and in the
  # old single-shell version that leaked into the next ns-3 phase, invalidating
  # ns-3's precompiled header -> forced rebuild -> parallel PCH race / cc1plus
  # segfault. Isolating each phase makes the ns-3 phases see the same clean env
  # as running the runner scripts standalone (where it never failed).
  ( "$@" )       # output already mirrored to console+log by the exec above
  rc=$?
  e=$(date +%s)
  mins=$(( (e - s) / 60 )); secs=$(( (e - s) % 60 ))
  PH_NAME+=("$label"); PH_ELAPSED+=("$(printf '%3dm%02ds' "$mins" "$secs")"); PH_RC+=("$rc")
  log "### END $label  rc=$rc  elapsed=${mins}m${secs}s"
  return "$rc"
}

#------------------------------------------------------------------ build phases
build_ns3(){
  cd "$NS3" || return 1
  echo "=== CLEAN ==="
  rm -rf build cmake-cache
  echo "=== CONFIGURE ==="
  ./ns3 configure --build-profile=optimized --enable-examples --enable-tests || return 1
  echo "=== BUILD ==="
  ./ns3 build
}

build_flora(){
  source_omnet
  cd "$FLORA" || return 1
  echo "=== make (incremental; picks up src/ edits) ==="
  make
}

#------------------------------------------------------------------ ns-3 sims
ns3_noadr(){
  cd "$NS3" || return 1
  bash scratch/base/run_parallel_base.sh                              ; echo "[rc base=$?]"
  bash scratch/collisions_1gw_2eds/run_poc_parallel-collisions.sh     ; echo "[rc collision=$?]"
  bash scratch/capture_1gw_2eds/run_poc_parallel-capture.sh           ; echo "[rc capture=$?]"
}

ns3_adropt(){
  cd "$NS3" || return 1
  bash scratch/base/run_parallel_base_adropt.sh                          ; echo "[rc base-adropt=$?]"
  bash scratch/collisions_1gw_2eds/run_poc_parallel-collisions-adropt.sh ; echo "[rc collision-adropt=$?]"
  bash scratch/capture_1gw_2eds/run_poc_parallel-capture-adropt.sh       ; echo "[rc capture-adropt=$?]"
}

#------------------------------------------------------------------ FLoRa sims
flora_noadr(){
  source_omnet
  cd "$FLORASIM" || return 1
  bash ./run_flora_batch_export_and_analyze.sh --sim-jobs "$SIM_JOBS" --profile standard \
       base collision capture
}

flora_adropt(){
  source_omnet
  cd "$FLORASIM" || return 1
  bash ./run_flora_batch_export_and_analyze.sh --sim-jobs "$SIM_JOBS" --profile standard \
       base-adropt collision-adropt capture-adropt
}

# Settle the ns-3 build SERIALLY before any parallel `./ns3 run`. The previous
# run died here: ~11 parallel `./ns3 run` workers each re-triggered the build,
# raced on the shared precompiled header (cmake_pch.hxx.gch) and spiked memory
# -> cc1plus segfaults / PCH corruption / OOM kill. Running a single `./ns3
# build` first leaves zero pending work, so every per-job build check becomes a
# no-op (exactly why the no-ADR phase succeeded). MUST be launched only AFTER
# your manual clean build has finished (otherwise two ninja runs collide again).
settle_ns3(){
  cd "$NS3" || return 1
  echo "=== ns-3 build settle (serial, incremental) ==="
  ./ns3 build
}

#====================================================================== main
log "=============================================================="
log " ADRopt replication — full pipeline"
log " host : $(uname -n)   cores: $(nproc) logical   sim-jobs(FLoRa): $SIM_JOBS"
log " start: $(date '+%F %T')"
log " log  : $LOG"
log "=============================================================="

total_start=$(date +%s)

# ---- RESUME FROM PHASE 3 ----
# Phases 1 (ns-3 no-ADR) and 2 (FLoRa no-ADR) already completed successfully in
# pipeline_20260617_234353.log, so they are skipped. ns-3 and FLoRa are already
# built, so NO build steps are run here.
#
# ORDER MATTERS: ns-3 runs FIRST, before the FLoRa phase sources the OMNeT++
# setenv. That setenv mutates PATH/include/compiler env and previously leaked
# into the ns-3 build (invalidating its precompiled header -> parallel rebuild
# race / cc1plus segfault). Running all ns-3 work first means the ns-3 phase
# sees the same pristine env as a standalone runner — where it never failed.

# --- ns-3 ADRopt FIRST (pristine env, no OMNeT sourced yet) ---
run_phase "3. ns-3  ADRopt"  ns3_adropt

# --- FLoRa ADRopt SECOND (flora_adropt sources OMNeT setenv itself) ---
run_phase "4. FLoRa ADRopt"  flora_adropt

total_end=$(date +%s)
tot=$(( total_end - total_start ))

log ""
log "=============================================================="
log " TIMING SUMMARY"
log "=============================================================="
for i in "${!PH_NAME[@]}"; do
  log "$(printf '  %-22s %s   (rc=%s)' "${PH_NAME[$i]}" "${PH_ELAPSED[$i]}" "${PH_RC[$i]}")"
done
log "  --------------------------------------------"
log "$(printf '  %-22s %3dh%02dm%02ds' 'TOTAL' $(( tot/3600 )) $(( (tot%3600)/60 )) $(( tot%60 )))"
log " end: $(date '+%F %T')"
log "=============================================================="
