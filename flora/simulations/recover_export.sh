#!/bin/bash
set -euo pipefail

# Source OMNeT++ env for opp_scavetool
OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
set +u
source "$OMNETPP_ROOT/setenv"
set -u

SIM_DIR="/home/andrei/dev/omnet/flora/simulations"
RESULTS_DIR="$(readlink -f "$SIM_DIR/results")"   # in ~/dev e o legatura spre ~/dev/rezultate/; readlink -f da calea reala (find nu intra intr-o legatura data ca punct de plecare)
EXPORTER="$SIM_DIR/complete_export_all_scenarios.sh"

BASE_JSON="$SIM_DIR/json_exports/json_20260607_141146_omnetpp-scenario-base-adropt_3453"
COLL_JSON="$SIM_DIR/json_exports/json_20260607_141146_omnetpp-scenario-collision-adropt_9727"
CAPT_JSON="$SIM_DIR/json_exports/json_20260607_141146_omnetpp-scenario-capture-adropt_5687"

echo "=== Exporting base-adropt ==="
RESULTS_DIR_OVERRIDE="$RESULTS_DIR" \
  OUTPUT_DIR="$BASE_JSON" \
  EXPORT_PATTERN="*-n1-gw1-d*m-sf*-tp*-adropt.sca" \
  bash "$EXPORTER"
echo "JSON files: $(find "$BASE_JSON" -maxdepth 1 -name '*.json' | wc -l)"

echo ""
echo "=== Exporting collision-adropt ==="
RESULTS_DIR_OVERRIDE="$RESULTS_DIR" \
  OUTPUT_DIR="$COLL_JSON" \
  EXPORT_PATTERN="*_collision-adropt.sca" \
  bash "$EXPORTER"
echo "JSON files: $(find "$COLL_JSON" -maxdepth 1 -name '*.json' | wc -l)"

echo ""
echo "=== Exporting capture-adropt ==="
RESULTS_DIR_OVERRIDE="$RESULTS_DIR" \
  OUTPUT_DIR="$CAPT_JSON" \
  EXPORT_PATTERN="*_capture-adropt.sca" \
  bash "$EXPORTER"
echo "JSON files: $(find "$CAPT_JSON" -maxdepth 1 -name '*.json' | wc -l)"

echo ""
echo "=== All exports done ==="

# Build manifest for analysis
MANIFEST="$SIM_DIR/json_exports/batch_recovery.tsv"
: > "$MANIFEST"
printf "%s\t%s\t%s\t%s\n" "$BASE_JSON" "base" "$SIM_DIR/examples/omnetpp-scenario-base-adropt.ini" "2028" >> "$MANIFEST"
printf "%s\t%s\t%s\t%s\n" "$COLL_JSON" "collision" "$SIM_DIR/examples/omnetpp-scenario-collision-adropt.ini" "14" >> "$MANIFEST"
printf "%s\t%s\t%s\t%s\n" "$CAPT_JSON" "capture" "$SIM_DIR/examples/omnetpp-scenario-capture-adropt.ini" "294" >> "$MANIFEST"
echo "Manifest: $MANIFEST"
