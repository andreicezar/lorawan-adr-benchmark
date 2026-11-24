#!/bin/bash
# Dense urban cell: 1000 EDs, 1 GW, 1 km radius, Rayleigh+shadowing.
# ADRopt vs ADR-TTN × 3 reps = 6 runs.
#
# 1000-ED sims are memory-heavy (~3 GB each); --sim-jobs caps parallelism
# to avoid OOM on machines with ≤8 GB.  Default 2 is safe for 8 GB.
#
# Usage:
#   bash fastrun-dense1k.sh            # sim + export + analyze (default)
#   bash fastrun-dense1k.sh --sim-only # sim + export, skip analysis
#   SIM_JOBS=1 bash fastrun-dense1k.sh # serial (lowest memory)

set -eo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SIM_JOBS="${SIM_JOBS:-2}"
EXTRA_ARGS=()

for arg in "$@"; do
  case "$arg" in
    --sim-only) EXTRA_ARGS+=("--no-analyze") ;;
    *)          EXTRA_ARGS+=("$arg") ;;
  esac
done

exec bash "$SCRIPT_DIR/run_flora_batch_export_and_analyze.sh" \
  --sim-jobs "$SIM_JOBS" \
  "${EXTRA_ARGS[@]}" \
  examples/adropt_dense1k.ini
