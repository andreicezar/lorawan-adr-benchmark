#!/usr/bin/env bash
# =============================================================================
# run_adropt_snr_fixed.sh
#
# Runs the full 336-run FLoRa ADRopt SNR sweep with the FL-3 SNR-feedback
# calibration fix applied (adrOptTrueSnr=true in adropt_snr_sweep.ini).
#
# What this does:
#   1. Rebuild FLoRa (picks up the adrOptTrueSnr code in NetworkServerApp).
#   2. Run all 336 runs of examples/adropt_snr_sweep.ini (21 SNR × 4 GW ×
#      2 ADR × 2 FEC) via the batch pipeline with 8 parallel jobs.
#   3. Export results to a timestamped JSON folder.
#   4. Run the SNR analysis (python3 -m lora_analysis snr --sim flora) to regenerate
#      the plots and adropt_report.md / adropt_analysis.csv.
#
# Outputs land in:
#   analysis_results/json_<timestamp>_adropt_snr_sweep_*/
#     adropt_analysis.csv
#     adropt_report.md
#     *.png  (12 plots, identical set to ns-3 side)
# =============================================================================
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FLORA_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# --- OMNeT++ env ---
OMNETPP_ROOT="${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}"
if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
  set +u
  source "$OMNETPP_ROOT/setenv"
  set -u
else
  echo "ERROR: OMNeT++ setenv not found at $OMNETPP_ROOT/setenv" >&2
  exit 1
fi

# --- 1. Rebuild FLoRa ---
echo "=== [1/3] Rebuilding FLoRa ==="
( cd "$FLORA_ROOT" && make -j"$(nproc)" )

# --- 2 + 3. Run sweep + export + analyze ---
echo ""
echo "=== [2-3/3] Running 336-run ADRopt SNR sweep + export + analyze ==="
echo "     (21 SNR × 4 GW × 2 ADR × 2 FEC, 8 parallel jobs)"
echo "     Fix: adrOptTrueSnr=true  → SNR fed to ADRopt is calibrated to true"
echo "     thermal-floor SNR, matching ns-3. Expected result: FLoRa DER curves"
echo "     now converge at the same SNR as ns-3 (paper Figs 3 & 4)."
echo ""
cd "$SCRIPT_DIR"
bash run_flora_batch_export_and_analyze.sh \
  --sim-jobs 8 \
  --profile adropt \
  snr

echo ""
echo "=== DONE ==="
echo ""
echo "Results in: analysis_results/json_*_adropt_snr_sweep_*/"
echo "  adropt_analysis.csv  — per-run DER / PLR / FEC table (compare to ns-3)"
echo "  adropt_report.md     — plain-text summary"
echo "  *.png                — 12 plots matching the ns-3 analyzer set"
