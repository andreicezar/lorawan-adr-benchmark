#!/bin/bash
set -euo pipefail

# Navigate to the FLoRa simulations directory
cd ~/dev/omnet/flora/simulations

BATCH_SCRIPT="./run_flora_batch_export_and_analyze.sh"

echo "=== FLORA FAST RUN ==="

# SNR sweep — reproduces paper Figures 3 & 4
# (DER vs SNR, ToA vs SNR; 1/2/4/8 GWs, ADRopt vs ADR_TTN, FEC on/off)
bash "$BATCH_SCRIPT" --sim-jobs 8 --profile adropt snr

# Extended sweeps (100-ED deployment, PERmax sensitivity, time horizon)
# Uncomment to run the full campaign beyond the paper figures.
# bash "$BATCH_SCRIPT" --sim-jobs 8 --profile adropt adropt adrttn

echo "=== ALL DONE ==="
