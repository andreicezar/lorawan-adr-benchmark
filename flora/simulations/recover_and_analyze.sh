#!/bin/bash
# Recovery for the completed full re-run: the .sca are all in results/ but the
# orchestrator's archive step failed (ARG_MAX: results/ holds >20k files, incl.
# 11,680 stale LoRaLogNormalShadowing files from an old base-rand run).
# This archives every campaign .sca (find-based, ARG_MAX-safe), grouped by
# scenario, and rebuilds the dense1k/holdout/rw arm-comparison plots.
set -uo pipefail
SIM=/home/andrei/dev/omnet/flora/simulations
# in ~/dev e o legatura spre ~/dev/rezultate/; readlink -f da calea reala (find nu intra intr-o legatura data ca punct de plecare)
R="$(readlink -f "$SIM/results")"
ARCHIVE="$(readlink -f "$SIM/full_rerun_archive_clean")"
AN="python3 -m lora_analysis celula --sim flora"   # din $SIM: lora_analysis e o legatura spre ~/dev/scripturi/lora_analysis

# scenario prefix -> archive subdir name
declare -A GROUP=(
  ["a1-"]=snr_sweep
  ["neddist-"]=ned_dist
  ["nedfs-"]=ned_fixedsnr
  ["nedchan-ray-"]=ned_chan_ray
  ["nedchan-shadow-"]=ned_chan_shadow
  ["nedchan-both-"]=ned_chan_both
  ["nedspread-none-"]=ned_spread_none
  ["nedspread-both-"]=ned_spread_both
  ["nedspread-bothvar-"]=ned_spread_bothvar
  ["dlstarv-"]=downlink_starvation
  ["dense1k-"]=dense1k
  ["dense1k_eta2-"]=dense1k_eta2
  ["dense1k_eta2pow-"]=dense1k_eta2pow
  ["dense1k_pow-"]=dense1k_pow
  ["dense1k_powguard-"]=dense1k_powguard
  ["dense1k_nbfloor-"]=dense1k_nbfloor
  ["dense1k_nbeta-"]=dense1k_nbeta
  ["dense1k_all-"]=dense1k_all
  ["dense1k_nofec-"]=dense1k_nofec
  ["dense1k_rw_"]=dense1k_rw
  ["holdout_"]=holdout
)

echo "=== archiving campaign .sca (find-based) -> $ARCHIVE ==="
mkdir -p "$ARCHIVE"
total=0
for pfx in "${!GROUP[@]}"; do
  sub="$ARCHIVE/${GROUP[$pfx]}"
  mkdir -p "$sub"
  # -maxdepth 1 keeps it to top-level results/; -exec ... + batches to avoid ARG_MAX and stay fast
  find "$R" -maxdepth 1 -name "${pfx}*.sca" -exec cp -n -t "$sub" {} +
  n=$(find "$sub" -name '*.sca' | wc -l)
  printf "  %-22s %6d .sca\n" "${GROUP[$pfx]}" "$n"
  total=$((total+n))
done
echo "  TOTAL archived: $total .sca"

echo
echo "=== dense1k / holdout / real-world arm-comparison plots (from results/) ==="
for scen in dense1k holdout rw; do
  if (cd "$SIM" && $AN --results "$R" --scenario "$scen") >/tmp/an_$scen.log 2>&1; then
    echo "  --scenario $scen  OK -> $(tail -1 /tmp/an_$scen.log)"
  else
    echo "  --scenario $scen  FAILED (see /tmp/an_$scen.log)"; tail -3 /tmp/an_$scen.log
  fi
done

echo
echo "=== done. archive: $ARCHIVE ==="
echo "NOTE: 11,680 stale LoRaLogNormalShadowing-* files (~119 GB .vec) from an old"
echo "      base-rand run are still in results/. To reclaim the space, run:"
echo "      find $R -maxdepth 1 -name 'LoRaLogNormalShadowing-*' -delete"
