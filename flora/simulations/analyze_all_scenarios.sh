#!/bin/bash
# =============================================================================
# analyze_all_scenarios.sh — run the RIGHT analyzer for every scenario of the
# 2026-08-05..07 full FLoRa re-run, choosing the tool + profile by SCENARIO SCOPE.
#
# Why not one profile for everything: the batch runner auto-assigned the
# "adropt" profile (= paper figures only: DER/PLR vs GW + FEC comparisons) to
# all 27 scenarios. That is right for the SNR sweep, but for the 1-GW dense
# arms it emits only meaningless gateway-comparison plots (2 png), and for
# nED x initSF scenarios it emits nothing at all (0 png).
#
# Mapping by scope (python3 -m lora_analysis <analysis> --sim flora, from simulations/,
# where lora_analysis is a link to ~/dev/scripturi/lora_analysis):
#   SCOPE                              ANALYSIS                      -s / -p
#   SNR sweep (1 ED; SNR x GW x FEC)   snr                           adropt / full
#   multi-ED scaling (nED axis)        ned                           full
#   downlink starvation (nED x initSF) downlink                      (dedicated)
#   dense 1-GW arms + held-out         celula (per family)           --scenario
#   real-world (GW axis)               celula --scenario rw + snr    full
#
# Usage:
#   bash analyze_all_scenarios.sh              # everything
#   bash analyze_all_scenarios.sh --families   # only the fast dedicated analyzers
#   bash analyze_all_scenarios.sh --generic    # only the snr / ned re-profiling
# =============================================================================
set -uo pipefail
SIM=/home/andrei/dev/omnet/flora/simulations
# in ~/dev e o legatura spre ~/dev/rezultate/; readlink -f da calea reala (find nu intra intr-o legatura data ca punct de plecare)
JE="$(readlink -f "$SIM/json_exports")"
AR="$(readlink -f "$SIM/analysis_results")"
RES="$(readlink -f "$SIM/results")"
LA="python3 -m lora_analysis"
LOG="$SIM/logs/analyze_all.log"
JOBS="${JOBS:-3}"           # parallel analysis jobs (each is RAM-hungry)
PROFILE="${PROFILE:-full}"  # profile for the generic (light) scenarios

DO_FAM=1; DO_GEN=1
for a in "$@"; do
  case "$a" in
    --families) DO_GEN=0 ;;
    --generic)  DO_FAM=0 ;;
    *) echo "unknown arg: $a" >&2; exit 2 ;;
  esac
done
ts () { date +%H:%M:%S; }
echo "===== analyze_all $(date) (profile=$PROFILE jobs=$JOBS) =====" | tee -a "$LOG"

# --------------------------------------------------------------------------
# 1. FAMILY ANALYZERS (fast, read raw .sca straight from results/)
#    These are the ones that actually carry the campaign's headline figures.
# --------------------------------------------------------------------------
if [[ "$DO_FAM" == "1" ]]; then
  echo "[$(ts)] --- dense1k / holdout / real-world arm-comparison plots ---" | tee -a "$LOG"
  for scen in dense1k holdout rw; do
    if (cd "$SIM" && $LA celula --sim flora --results "$RES" --scenario "$scen") >>"$LOG" 2>&1; then
      echo "[$(ts)]   celula --scenario $scen  OK" | tee -a "$LOG"
    else
      echo "[$(ts)]   celula --scenario $scen  FAILED" | tee -a "$LOG"
    fi
  done

  echo "[$(ts)] --- downlink starvation (dedicated; nED x initSF) ---" | tee -a "$LOG"
  (cd "$SIM" && $LA downlink) > "$AR/downlink_starvation_table.txt" 2>>"$LOG" \
    && echo "[$(ts)]   -> downlink_starvation_table.txt" | tee -a "$LOG" \
    || echo "[$(ts)]   downlink analysis FAILED" | tee -a "$LOG"
fi

# --------------------------------------------------------------------------
# 2. GENERIC ANALYZER re-profiling for the light scenarios.
#    scenario tag chosen by scope: anything with an nED axis -> ned,
#    the SNR sweep -> adropt. (dense/holdout/rw are covered above by the
#    dedicated per-ED analyzer, so they are NOT re-profiled here.)
# --------------------------------------------------------------------------
if [[ "$DO_GEN" == "1" ]]; then
  echo "[$(ts)] --- generic re-analysis (profile=$PROFILE) ---" | tee -a "$LOG"
  # export dir stem : analyzer scenario
  declare -A MAP=(
    [adropt_snr_sweep]=adropt
    [adropt_ned_dist]=ned
    [adropt_ned_fixedsnr]=ned
    [adropt_ned_chan_ray]=ned
    [adropt_ned_chan_shadow]=ned
    [adropt_ned_chan_both]=ned
    [adropt_ned_spread_none]=ned
    [adropt_ned_spread_both]=ned
    [adropt_ned_spread_bothvar]=ned
  )
  run_generic () {
    local stem="$1" scen="$2"
    local jdir
    jdir=$(find "$JE" -maxdepth 1 -type d -name "json_2026080[567]_*_${stem}_*" | sort | tail -1)
    [[ -z "$jdir" ]] && { echo "[$(ts)]   $stem: no export found" | tee -a "$LOG"; return; }
    local out="$AR/$(basename "$jdir")"
    local t0=$(date +%s)
    local cmd=(snr --scenario "$scen"); [[ "$scen" == ned ]] && cmd=(ned)
    ( cd "$SIM" && $LA "${cmd[@]}" --sim flora \
        --input "$jdir" --output "$out" --profile "$PROFILE" >>"$LOG" 2>&1 )
    local n=$(find "$out" -name '*.png' 2>/dev/null | wc -l)
    local t1=$(date +%s)
    printf "[%s]   %-28s -s %-6s -p %-8s %3d png  %dm%ds\n" \
      "$(ts)" "$stem" "$scen" "$PROFILE" "$n" $(( (t1-t0)/60 )) $(( (t1-t0)%60 )) | tee -a "$LOG"
  }
  export -f run_generic 2>/dev/null || true
  for stem in "${!MAP[@]}"; do run_generic "$stem" "${MAP[$stem]}"; done
fi

# --------------------------------------------------------------------------
echo "[$(ts)] ===== SUMMARY: png per analysis dir =====" | tee -a "$LOG"
for d in "$AR"/json_2026080[567]*; do
  printf "  %-46s %3d png\n" \
    "$(basename "$d" | sed 's/json_[0-9_]*_adropt_//; s/_[0-9]*$//')" \
    "$(find "$d" -name '*.png' 2>/dev/null | wc -l)" | tee -a "$LOG"
done
echo "  --- family plot dirs ---" | tee -a "$LOG"
for d in /home/andrei/dev/rezultate/analize/ned_topology/dense1k_plots_flora \
         /home/andrei/dev/rezultate/analize/ned_topology/holdout_plots_flora \
         /home/andrei/dev/rezultate/analize/ned_topology/dense1k_plots_flora_rw; do
  printf "  %-46s %3d png\n" "$(basename "$d")" "$(find "$d" -name '*.png' 2>/dev/null | wc -l)" | tee -a "$LOG"
done
echo "===== done $(date) =====" | tee -a "$LOG"
