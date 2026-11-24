#!/bin/bash
# =============================================================================
# run_all_flora_scenarios.sh
#
# Re-run ALL FLoRa ADRopt campaign scenarios (EXCEPT the PHY base/collision/
# capture ones) and preserve the raw .sca of EVERY run — including every repeat.
#
# Why the archiving matters: run_flora_batch_export_and_analyze.sh calls
# clean_results() at the start of each batch, which `rm -f results/*.sca`.
# So after each scenario we copy its .sca into a separate archive dir that
# clean_results never touches. Every scenario's .sca name already contains
# ${repetition}, so each repeat is a distinct file and all reps are kept.
#
# Usage:
#   bash run_all_flora_scenarios.sh              # run everything (resumes)
#   bash run_all_flora_scenarios.sh --dry-run    # list scenarios + plan, no run
#   bash run_all_flora_scenarios.sh --fresh      # wipe archive and start over
#   LIGHT_JOBS=12 HEAVY_JOBS=3 bash run_all_flora_scenarios.sh   # override jobs
#
# Resume: a scenario whose archive subdir already holds .sca is skipped, so
# re-invoking after a crash continues where it left off (use --fresh to redo).
# =============================================================================
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

SIM_DIR="/home/andrei/dev/omnet/flora/simulations"
RUNNER="$SIM_DIR/run_flora_batch_export_and_analyze.sh"
RES="$(readlink -f "$SIM_DIR/results")"   # in ~/dev e o legatura spre ~/dev/rezultate/; readlink -f da calea reala (find nu intra intr-o legatura data ca punct de plecare)
EX="$SIM_DIR/examples"

ARCHIVE="${ARCHIVE:-$SIM_DIR/full_rerun_archive}"   # NOT under results/ -> safe from clean_results
LOG="$SIM_DIR/logs/full_rerun.log"
LIGHT_JOBS="${LIGHT_JOBS:-$(nproc 2>/dev/null || echo 8)}"   # few-ED runs: parallelize freely
HEAVY_JOBS="${HEAVY_JOBS:-3}"                                # 1000-ED runs: ~3 GB each on 12 GB

DRY_RUN=0; FRESH=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY_RUN=1 ;;
    --fresh)   FRESH=1 ;;
    *) echo "unknown arg: $a" >&2; exit 2 ;;
  esac
done

# --- scenario lists (base/collision/capture deliberately excluded) -----------
# Light: 1-to-few-ED sweeps -> LIGHT_JOBS
LIGHT=(
  adropt_snr_sweep
  adropt_ned_dist
  adropt_ned_fixedsnr
  adropt_ned_chan_ray
  adropt_ned_chan_shadow
  adropt_ned_chan_both
  adropt_ned_spread_none
  adropt_ned_spread_both
  adropt_ned_spread_bothvar
  adropt_downlink_starvation
)
# Heavy: 500-1000-ED dense/real-world -> HEAVY_JOBS
HEAVY=(
  adropt_dense1k
  adropt_dense1k_eta2
  adropt_dense1k_pow
  adropt_dense1k_eta2pow
  adropt_dense1k_powguard
  adropt_dense1k_nbfloor
  adropt_dense1k_nbeta
  adropt_dense1k_all
  adropt_dense1k_nofec
  adropt_holdout_stock
  adropt_holdout_adrttn
  adropt_holdout_nbeta
  adropt_holdout_all
  adropt_dense1k_rw_stock
  adropt_dense1k_rw_adrttn
  adropt_dense1k_rw_nbeta
  adropt_dense1k_rw_all
)
# Deliberately NOT run: omnetpp-scenario-{base,collision,capture}*.ini (PHY,
# excluded per request), adropt_compare / adropt_fec_min (diagnostics whose
# .sca names lack ${repetition}), adropt_ned_sweep (superseded by dist/fixedsnr).

ts () { date +%H:%M:%S; }

if [[ "$FRESH" == "1" && -d "$ARCHIVE" ]]; then
  echo "--fresh: removing $ARCHIVE"; rm -rf "$ARCHIVE"
fi
mkdir -p "$ARCHIVE"

# --- one-time safety backup of the canonical data the article depends on -----
BACKUP="$(readlink -f "$SIM_DIR/pre_rerun_backup")"
if [[ "$DRY_RUN" == "0" && ! -d "$BACKUP" ]]; then
  echo "[$(ts)] backing up saved_dense1k/ + analysis_results/ -> $BACKUP"
  mkdir -p "$BACKUP"
  cp -r "$RES/saved_dense1k"     "$BACKUP/" 2>/dev/null || true
  cp -rL "$SIM_DIR/analysis_results" "$BACKUP/" 2>/dev/null || true
fi

# NOTE: must be find-based, never `ls dir/*.sca`. results/ can hold >20k files,
# and a glob there overflows ARG_MAX ("argument list too long"), which silently
# breaks both counting and copying (this bit us on the 45 h full re-run).
archive_count () { find "$ARCHIVE/$1" -maxdepth 1 -name '*.sca' 2>/dev/null | wc -l; }

run_scenario () {
  local sc="$1" jobs="$2" extra="${3:-}"     # extra="" -> run+export+analyze; "--no-analyze" -> run+export only
  local ini="$EX/$sc.ini"
  if [[ ! -f "$ini" ]]; then
    echo "[$(ts)] SKIP  $sc (ini not found)" | tee -a "$LOG"; return
  fi
  if [[ "$(archive_count "$sc")" -gt 0 ]]; then
    echo "[$(ts)] SKIP  $sc (already archived $(archive_count "$sc") .sca; --fresh to redo)" | tee -a "$LOG"
    return
  fi
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "  would run  $sc  (--sim-jobs $jobs ${extra:-+analyze})"; return
  fi
  echo "[$(ts)] START $sc  (--sim-jobs $jobs ${extra:-+analyze})" | tee -a "$LOG"
  local t0 t1 rc
  t0=$(date +%s)
  bash "$RUNNER" $extra --sim-jobs "$jobs" "$ini" >> "$LOG" 2>&1
  rc=$?
  t1=$(date +%s)
  # Preserve EVERY run's .sca (all reps) before the next batch's clean_results wipes results/.
  # find + `-exec ... +` batches the args: ARG_MAX-safe AND fast (a plain
  # `cp "$RES"/*.sca` glob fails outright once results/ holds >20k files).
  mkdir -p "$ARCHIVE/$sc"
  find "$RES" -maxdepth 1 -name '*.sca' -exec cp -n -t "$ARCHIVE/$sc" {} + 2>/dev/null
  local n; n=$(archive_count "$sc")
  local mark="OK"; [[ $rc -ne 0 ]] && mark="RC=$rc(check $LOG)"
  [[ $n -eq 0 ]] && mark="$mark NO-SCA!"
  echo "[$(ts)] DONE  $sc  $mark  archived=$n  elapsed=$(( (t1-t0)/60 ))m$(( (t1-t0)%60 ))s" | tee -a "$LOG"
}

# Build the dense1k / holdout / real-world arm-comparison plots. These are
# cross-arm charts, so they need every arm's .sca together in one dir — which
# only the archive has (clean_results keeps only the last arm in results/).
# Stages all heavy .sca into one dir and runs the scenario-scoped analyzer,
# writing to the 1:1 output dirs (dense1k_plots_flora / holdout_plots_flora /
# dense1k_plots_flora_rw). Idempotent: safe to re-run.
analyze_dense_families () {
  local stage="$ARCHIVE/_dense_staging"
  rm -rf "$stage"; mkdir -p "$stage"
  cp "$ARCHIVE"/adropt_dense1k*/*.sca  "$stage/" 2>/dev/null   # dense1k + nofec + rw arms
  cp "$ARCHIVE"/adropt_holdout_*/*.sca "$stage/" 2>/dev/null   # held-out arms
  local n; n=$(ls "$stage"/*.sca 2>/dev/null | wc -l)
  echo "[$(ts)] dense-family analysis: $n staged .sca" | tee -a "$LOG"
  if [[ $n -eq 0 ]]; then echo "  nothing to analyze" | tee -a "$LOG"; return; fi
  local scen
  for scen in dense1k holdout rw; do
    # python3 -m lora_analysis celula --sim flora, din simulations/ (legatura spre ~/dev/scripturi/lora_analysis)
    if (cd "$SIM_DIR" && python3 -m lora_analysis celula --sim flora --results "$stage" --scenario "$scen") >> "$LOG" 2>&1; then
      echo "[$(ts)]   analyze --scenario $scen  OK" | tee -a "$LOG"
    else
      echo "[$(ts)]   analyze --scenario $scen  FAILED (see $LOG)" | tee -a "$LOG"
    fi
  done
}

echo "================================================================" | tee -a "$LOG"
echo "FULL FLoRa RE-RUN  $(date)  (light jobs=$LIGHT_JOBS, heavy jobs=$HEAVY_JOBS)" | tee -a "$LOG"
echo "archive: $ARCHIVE   log: $LOG" | tee -a "$LOG"
echo "scenarios: ${#LIGHT[@]} light + ${#HEAVY[@]} heavy = $(( ${#LIGHT[@]} + ${#HEAVY[@]} ))" | tee -a "$LOG"
echo "================================================================" | tee -a "$LOG"

RUN_T0=$(date +%s)
echo "--- LIGHT scenarios (--sim-jobs $LIGHT_JOBS, analyze inline) ---"
for sc in "${LIGHT[@]}"; do run_scenario "$sc" "$LIGHT_JOBS" ""; done
echo "--- HEAVY scenarios (--sim-jobs $HEAVY_JOBS, analyze inline) ---"
for sc in "${HEAVY[@]}"; do run_scenario "$sc" "$HEAVY_JOBS" ""; done

# --- dense1k/holdout/rw ARM-COMPARISON plots (cross-arm -> need all arms together) ---
# Every scenario above is already analyzed individually by the runner; this adds
# the cross-arm comparison charts, which can only be built once every arm exists.
if [[ "$DRY_RUN" == "0" ]]; then analyze_dense_families; fi
RUN_T1=$(date +%s)

TOTAL=$(find "$ARCHIVE" -name '*.sca' 2>/dev/null | wc -l)
echo "================================================================" | tee -a "$LOG"
if [[ "$DRY_RUN" == "1" ]]; then
  echo "DRY RUN complete — nothing executed." | tee -a "$LOG"
else
  echo "COMPLETE. total .sca archived: $TOTAL   in $ARCHIVE" | tee -a "$LOG"
  echo "wall time: $(( (RUN_T1-RUN_T0)/3600 ))h $(( ((RUN_T1-RUN_T0)%3600)/60 ))m" | tee -a "$LOG"
  echo "per-scenario counts:" | tee -a "$LOG"
  for sc in "${LIGHT[@]}" "${HEAVY[@]}"; do
    printf "  %-28s %s\n" "$sc" "$(archive_count "$sc")" | tee -a "$LOG"
  done
fi
echo "================================================================" | tee -a "$LOG"
# ---------------------------------------------------------------------------
# Analysis is automatic for ALL scenarios:
#   * EVERY scenario is analyzed inline by the runner as it finishes -> per-scenario
#     plots in analysis_results/ and JSON in json_exports/ (both timestamped, kept).
#   * PLUS the dense1k / holdout / real-world ARM-COMPARISON plots are built at the
#     end by analyze_dense_families() from the staged archive, into
#     dense1k_plots_flora/, holdout_plots_flora/, dense1k_plots_flora_rw/
#     (these are cross-arm charts, so they need every arm present at once).
# The raw .sca archive under full_rerun_archive/ remains the guaranteed source
# of truth for every run (all repeats). To rebuild any plot later, re-point the
# analyzer at that archive; nothing needs re-simulating.
# ---------------------------------------------------------------------------
