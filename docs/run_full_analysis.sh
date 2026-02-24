#!/bin/bash
#
# Full analysis pipeline for LoRaWAN benchmarking
# This script:
# 1. Runs analysis on ns-3 modified results
# 2. Runs analysis on ns-3 original results
# 3. Copies plots to docs folder
# 4. Creates comparison images
#

set -e  # Exit on error

DOCS_DIR="/home/andrei/development/lorawan-benchmarking-docs"
NS3_MODIFIED_DIR="/home/andrei/development/ns3-comparison-clean/ns-3-dev"
NS3_ORIGINAL_DIR="/home/andrei/original/ns-3-dev"
FLORA_DIR="/home/andrei/development/omnet/flora/simulations/analysis_results"

echo "=============================================="
echo "LoRaWAN Benchmarking - Full Analysis Pipeline"
echo "=============================================="

# Find latest run directories
echo ""
echo "Finding latest simulation results..."

# ns-3 Modified
NS3_MOD_BASE=$(ls -td ${NS3_MODIFIED_DIR}/results/run_base_* 2>/dev/null | head -1)
NS3_MOD_COLLISION=$(ls -td ${NS3_MODIFIED_DIR}/results/run_2ed_collision_* 2>/dev/null | head -1)
NS3_MOD_CAPTURE=$(ls -td ${NS3_MODIFIED_DIR}/results/run_capture_full_* 2>/dev/null | head -1)

# ns-3 Original
NS3_ORIG_BASE=$(ls -td ${NS3_ORIGINAL_DIR}/results/run_base_* 2>/dev/null | head -1)
NS3_ORIG_COLLISION=$(ls -td ${NS3_ORIGINAL_DIR}/results/run_2ed_collision_* 2>/dev/null | head -1)
NS3_ORIG_CAPTURE=$(ls -td ${NS3_ORIGINAL_DIR}/results/run_capture_full_* 2>/dev/null | head -1)

echo "ns-3 Modified:"
echo "  BASE: $(basename $NS3_MOD_BASE)"
echo "  COLLISION: $(basename $NS3_MOD_COLLISION)"
echo "  CAPTURE: $(basename $NS3_MOD_CAPTURE)"

echo ""
echo "ns-3 Original:"
echo "  BASE: $(basename $NS3_ORIG_BASE)"
echo "  COLLISION: $(basename $NS3_ORIG_COLLISION)"
echo "  CAPTURE: $(basename $NS3_ORIG_CAPTURE)"

# ============================================
# Step 1: Run analysis on ns-3 modified
# ============================================
echo ""
echo "=============================================="
echo "Step 1: Analyzing ns-3 Modified results"
echo "=============================================="

cd ${NS3_MODIFIED_DIR}

echo "Analyzing BASE scenario..."
python3 analyze.py --input "$NS3_MOD_BASE" --scenario base --profile full --output "${NS3_MODIFIED_DIR}/plots/$(basename $NS3_MOD_BASE)"

echo "Analyzing COLLISION scenario..."
python3 analyze.py --input "$NS3_MOD_COLLISION" --scenario collision --profile full --output "${NS3_MODIFIED_DIR}/plots/$(basename $NS3_MOD_COLLISION)"

echo "Analyzing CAPTURE scenario..."
python3 analyze.py --input "$NS3_MOD_CAPTURE" --scenario capture --profile full --output "${NS3_MODIFIED_DIR}/plots/$(basename $NS3_MOD_CAPTURE)"

# ============================================
# Step 2: Run analysis on ns-3 original
# ============================================
echo ""
echo "=============================================="
echo "Step 2: Analyzing ns-3 Original results"
echo "=============================================="

cd ${NS3_ORIGINAL_DIR}

# Copy the analysis framework if not present
if [ ! -d "lora_analysis" ]; then
    echo "Copying analysis framework to original ns-3..."
    cp -r ${NS3_MODIFIED_DIR}/lora_analysis ${NS3_ORIGINAL_DIR}/
    cp ${NS3_MODIFIED_DIR}/analyze.py ${NS3_ORIGINAL_DIR}/
fi

echo "Analyzing BASE scenario..."
python3 analyze.py --input "$NS3_ORIG_BASE" --scenario base --profile full --output "${NS3_ORIGINAL_DIR}/plots/$(basename $NS3_ORIG_BASE)"

echo "Analyzing COLLISION scenario..."
python3 analyze.py --input "$NS3_ORIG_COLLISION" --scenario collision --profile full --output "${NS3_ORIGINAL_DIR}/plots/$(basename $NS3_ORIG_COLLISION)"

echo "Analyzing CAPTURE scenario..."
python3 analyze.py --input "$NS3_ORIG_CAPTURE" --scenario capture --profile full --output "${NS3_ORIGINAL_DIR}/plots/$(basename $NS3_ORIG_CAPTURE)"

# ============================================
# Step 3: Copy plots to docs folder
# ============================================
echo ""
echo "=============================================="
echo "Step 3: Copying plots to documentation folder"
echo "=============================================="

# Create directories
mkdir -p ${DOCS_DIR}/plots/{base,collision,capture}/{ns3,ns3_original,flora}

# ns-3 Modified plots
echo "Copying ns-3 modified plots..."
cp ${NS3_MODIFIED_DIR}/plots/$(basename $NS3_MOD_BASE)/LogDistance/*.png ${DOCS_DIR}/plots/base/ns3/ 2>/dev/null || true
cp ${NS3_MODIFIED_DIR}/plots/$(basename $NS3_MOD_COLLISION)/LogDistance/*.png ${DOCS_DIR}/plots/collision/ns3/ 2>/dev/null || true
cp ${NS3_MODIFIED_DIR}/plots/$(basename $NS3_MOD_CAPTURE)/LogDistance/*.png ${DOCS_DIR}/plots/capture/ns3/ 2>/dev/null || true

# ns-3 Original plots
echo "Copying ns-3 original plots..."
cp ${NS3_ORIGINAL_DIR}/plots/$(basename $NS3_ORIG_BASE)/LogDistance/*.png ${DOCS_DIR}/plots/base/ns3_original/ 2>/dev/null || true
cp ${NS3_ORIGINAL_DIR}/plots/$(basename $NS3_ORIG_COLLISION)/LogDistance/*.png ${DOCS_DIR}/plots/collision/ns3_original/ 2>/dev/null || true
cp ${NS3_ORIGINAL_DIR}/plots/$(basename $NS3_ORIG_CAPTURE)/LogDistance/*.png ${DOCS_DIR}/plots/capture/ns3_original/ 2>/dev/null || true

# FLoRa plots (if available)
echo "Copying FLoRa plots..."
if [ -d "${FLORA_DIR}" ]; then
    cp ${FLORA_DIR}/base/*.png ${DOCS_DIR}/plots/base/flora/ 2>/dev/null || true
    cp ${FLORA_DIR}/collision/*.png ${DOCS_DIR}/plots/collision/flora/ 2>/dev/null || true
    cp ${FLORA_DIR}/capture/*.png ${DOCS_DIR}/plots/capture/flora/ 2>/dev/null || true
fi

# ============================================
# Step 4: Create comparison images
# ============================================
echo ""
echo "=============================================="
echo "Step 4: Creating comparison images"
echo "=============================================="

cd ${DOCS_DIR}

echo "Creating ns-3 vs FLoRa comparisons..."
python3 create_comparisons.py

echo "Creating ns-3 Original vs Modified comparisons..."
python3 create_ns3_original_vs_modified.py

# ============================================
# Summary
# ============================================
echo ""
echo "=============================================="
echo "Analysis Complete!"
echo "=============================================="

echo ""
echo "Plot counts:"
for scenario in base collision capture; do
    echo "  ${scenario}:"
    echo "    ns3: $(ls -1 ${DOCS_DIR}/plots/${scenario}/ns3/*.png 2>/dev/null | wc -l) plots"
    echo "    ns3_original: $(ls -1 ${DOCS_DIR}/plots/${scenario}/ns3_original/*.png 2>/dev/null | wc -l) plots"
    echo "    flora: $(ls -1 ${DOCS_DIR}/plots/${scenario}/flora/*.png 2>/dev/null | wc -l) plots"
done

echo ""
echo "Comparison images:"
echo "  ns3 vs flora: $(ls -1 ${DOCS_DIR}/plots/comparison/*.png 2>/dev/null | wc -l) images"
echo "  ns3 original vs modified: $(ls -1 ${DOCS_DIR}/plots/comparison_ns3_versions/*.png 2>/dev/null | wc -l) images"

echo ""
echo "Done! Review the plots in: ${DOCS_DIR}/plots/"
