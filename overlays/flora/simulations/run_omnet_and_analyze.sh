#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# OMNeT++/FLoRa Simulation Runner with Parameter Sweep Detection
# Updated to use flora_analysis modular framework
# =============================================================================

# OMNeT++ environment
: "${OMNETPP_ROOT:=/home/andrei/tools/omnetpp-6.2.0}"

if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
    set +u
    source "$OMNETPP_ROOT/setenv"
    set -u
else
    echo "Error: OMNeT++ setenv not found at $OMNETPP_ROOT/setenv"
    exit 1
fi

export PATH="$OMNETPP_ROOT/bin:$PATH"

# Project paths
PROJ_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLORA_ROOT="$PROJ_ROOT"

# =============================================================================
# BUILD
# =============================================================================
echo "=== Building FLoRa ==="
cd "$PROJ_ROOT"

if [[ ! -f "src/Makefile" ]]; then
    echo "Generating Makefile..."
    cd src
    opp_makemake -f --deep -O out -KINET4_4_PROJ=../../inet4.4
    cd ..
fi

make MODE=release -j$(nproc) 2>&1 | grep -E "(Compiling|Creating|error|warning)" || true
echo "✓ Build complete"
echo ""

# Paths
SIM_DIR="$FLORA_ROOT/simulations"
EXAMPLES_DIR="$SIM_DIR/examples"
RESULTS_BASE="$SIM_DIR/results"
JSON_BASE="$SIM_DIR/json_exports"
EXPORTER="$SIM_DIR/complete_export_all_scenarios.sh"

# Flora analysis framework location
# Can be set via environment variable or defaults to simulations/flora_analysis
FLORA_ANALYSIS_DIR="${FLORA_ANALYSIS_DIR:-$SIM_DIR/flora_analysis}"

FLORA_SRC="$FLORA_ROOT/src"
INET_SRC="/home/andrei/development/omnet/inet4.4/src"
NED_PATH=".:..:../../src:../../../inet4.4/src"

# Configuration - default to omnetpp-scenario-base.ini
INI_FILE="${1:-omnetpp-scenario-base.ini}"
NUM_JOBS="${NUM_JOBS:-10}"

# Analysis configuration
ANALYSIS_SCENARIO="${ANALYSIS_SCENARIO:-base}"
ANALYSIS_PROFILE="${ANALYSIS_PROFILE:-full}"

# =============================================================================
# DETECT PARAMETER SWEEPS FROM INI FILE
# =============================================================================
INI_PATH="$EXAMPLES_DIR/$INI_FILE"

if [[ ! -f "$INI_PATH" ]]; then
    echo "Error: INI file not found: $INI_PATH"
    echo "Available INI files in $EXAMPLES_DIR:"
    ls -1 "$EXAMPLES_DIR"/*.ini 2>/dev/null | head -10 || echo "  (none found)"
    exit 1
fi

echo "=== Configuration Detection ==="
echo "INI file     : $INI_FILE"
echo ""

# Function to count values in a parameter sweep
count_sweep_values() {
    local param_line="$1"
    # Extract the ${...} part
    local sweep=$(echo "$param_line" | grep -oP '\$\{[^}]+\}' | head -1)
    if [[ -z "$sweep" ]]; then
        echo "1"
        return
    fi
    
    # Remove ${ and }
    sweep="${sweep#\$\{}"
    sweep="${sweep%\}}"
    
    # Extract just the values part (after =)
    local values="${sweep#*=}"
    
    # Count comma-separated values
    local count=$(echo "$values" | tr ',' '\n' | grep -v '^#' | grep -v '^\s*$' | wc -l)
    echo "$count"
}

# Get repeat parameter
REPEAT=$(grep -E "^\s*repeat\s*=" "$INI_PATH" | head -1 | sed 's/.*=\s*//' | sed 's/\s*#.*//' | sed 's/\s*$//' || echo "1")
if [[ -z "$REPEAT" ]] || [[ "$REPEAT" -eq 0 ]]; then
    REPEAT=1
fi

echo "Parameter sweep analysis:"
echo "  repeat = $REPEAT"

# Detect parameter sweeps
TOTAL_RUNS=$REPEAT

# Check for dist sweep
DIST_LINE=$(grep -E '^\*\*\..*initialX.*=.*\$\{dist=' "$INI_PATH" || echo "")
if [[ -n "$DIST_LINE" ]]; then
    DIST_COUNT=$(count_sweep_values "$DIST_LINE")
    echo "  dist sweep: $DIST_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * DIST_COUNT))
else
    echo "  dist: no sweep (1 value)"
fi

# Check for SF sweep
SF_LINE=$(grep -E '^\*\*\..*initialLoRaSF.*=.*\$\{sf=' "$INI_PATH" || echo "")
if [[ -n "$SF_LINE" ]]; then
    SF_COUNT=$(count_sweep_values "$SF_LINE")
    echo "  sf sweep: $SF_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * SF_COUNT))
else
    echo "  sf: no sweep (1 value)"
fi

# Check for TP sweep
TP_LINE=$(grep -E '^\*\*\..*initialLoRaTP.*=.*\$\{tp=' "$INI_PATH" || echo "")
if [[ -n "$TP_LINE" ]]; then
    TP_COUNT=$(count_sweep_values "$TP_LINE")
    echo "  tp sweep: $TP_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * TP_COUNT))
else
    echo "  tp: no sweep (1 value)"
fi

# Check for pathLossType sweep
PL_LINE=$(grep -E '^\*\*\..*pathLossType.*=.*\$\{.*=' "$INI_PATH" || echo "")
if [[ -n "$PL_LINE" ]]; then
    PL_COUNT=$(count_sweep_values "$PL_LINE")
    echo "  pathLossType sweep: $PL_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * PL_COUNT))
else
    echo "  pathLossType: no sweep (1 value)"
fi

# Check for adrMethod sweep
ADR_LINE=$(grep -E '^\*\*\..*adrMethod.*=.*\$\{.*=' "$INI_PATH" || echo "")
if [[ -n "$ADR_LINE" ]]; then
    ADR_COUNT=$(count_sweep_values "$ADR_LINE")
    echo "  adrMethod sweep: $ADR_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * ADR_COUNT))
else
    echo "  adrMethod: no sweep (1 value)"
fi

echo ""
echo "Total runs calculated: $TOTAL_RUNS"
echo ""

if [[ $TOTAL_RUNS -eq 1 ]]; then
    echo "⚠️  WARNING: Only 1 run detected!"
    echo "   Check your .ini file - parameter sweeps might not be configured correctly"
    echo ""
fi

# Generate run numbers array
RUN_NUMBERS=()
for ((i=0; i<TOTAL_RUNS; i++)); do
    RUN_NUMBERS+=($i)
done

# =============================================================================
# CLEANUP OLD RESULTS AND JSON
# =============================================================================
echo "=== Cleaning Old Results and JSON Exports ==="

# Clean results subdirectories
if [[ -d "$RESULTS_BASE" ]]; then
    OLD_COUNT=$(find "$RESULTS_BASE" -maxdepth 1 -type d -name "run_*" 2>/dev/null | wc -l)
    if [[ $OLD_COUNT -gt 0 ]]; then
        echo "Deleting $OLD_COUNT old result folders..."
        find "$RESULTS_BASE" -maxdepth 1 -type d -name "run_*" -exec rm -rf {} +
    fi
    
    # Clean loose result files
    OLD_FILE_COUNT=$(find "$RESULTS_BASE" -maxdepth 1 -type f \( -name "*.vec" -o -name "*.sca" -o -name "*.vci" \) 2>/dev/null | wc -l)
    if [[ $OLD_FILE_COUNT -gt 0 ]]; then
        echo "Deleting $OLD_FILE_COUNT loose result files..."
        rm -f "$RESULTS_BASE"/*.vec "$RESULTS_BASE"/*.sca "$RESULTS_BASE"/*.vci 2>/dev/null || true
    fi
fi

# Clean json exports
if [[ -d "$JSON_BASE" ]]; then
    OLD_COUNT=$(find "$JSON_BASE" -maxdepth 1 -type d -name "json_*" 2>/dev/null | wc -l)
    if [[ $OLD_COUNT -gt 0 ]]; then
        echo "Deleting $OLD_COUNT old JSON export folders..."
        find "$JSON_BASE" -maxdepth 1 -type d -name "json_*" -exec rm -rf {} +
    fi
fi

echo "✓ Cleanup complete"

# =============================================================================
# CREATE TIMESTAMPED DIRECTORIES
# =============================================================================
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_DIR="$RESULTS_BASE/run_${TIMESTAMP}"
JSON_DIR="$JSON_BASE/json_${TIMESTAMP}"

mkdir -p "$RUN_DIR/logs"
mkdir -p "$JSON_DIR"

echo "=== Simulation Configuration ==="
echo "Timestamp    : $TIMESTAMP"
echo "Results dir  : $RUN_DIR"
echo "JSON dir     : $JSON_DIR"
echo "Parallel jobs: $NUM_JOBS"
echo "Runs to exec : ${RUN_NUMBERS[@]}"
echo ""

# =============================================================================
# RUN SIMULATIONS
# =============================================================================
run_single_sim() {
    local RUN_NUM=$1
    local INI_FILE=$2
    local LOG_DIR=$3
    
    LOG_FILE="$LOG_DIR/run_${RUN_NUM}.log"
    cd "$EXAMPLES_DIR"
    
    if opp_run -u Cmdenv -c General \
        -r "$RUN_NUM" \
        -f "$INI_FILE" \
        -n "$NED_PATH" \
        -l "$FLORA_SRC/flora" \
        -l "$INET_SRC/INET" > "$LOG_FILE" 2>&1; then
        echo "SUCCESS|${RUN_NUM}"
    else
        echo "FAILED|${RUN_NUM}"
    fi
}

export -f run_single_sim
export EXAMPLES_DIR FLORA_SRC INET_SRC NED_PATH

# Create job list
JOB_LIST="${RUN_DIR}/jobs.txt"
for RUN_NUM in "${RUN_NUMBERS[@]}"; do
    echo "${RUN_NUM} ${INI_FILE} ${RUN_DIR}/logs"
done > "${JOB_LIST}"

# Execute
START_TIME=$(date +%s)
echo "Starting ${#RUN_NUMBERS[@]} simulations..."
echo ""

if command -v parallel &> /dev/null; then
    cat "${JOB_LIST}" | parallel -j ${NUM_JOBS} --colsep ' ' \
        'run_single_sim {1} {2} {3}' | \
    while IFS='|' read -r STATUS RUN_NUM; do
        [[ "$STATUS" == "SUCCESS" ]] && echo "✓ Run ${RUN_NUM}" || echo "✗ Run ${RUN_NUM}"
    done
else
    cat "${JOB_LIST}" | xargs -P ${NUM_JOBS} -n 3 bash -c 'run_single_sim "$@"' _ | \
    while IFS='|' read -r STATUS RUN_NUM; do
        [[ "$STATUS" == "SUCCESS" ]] && echo "✓ Run ${RUN_NUM}" || echo "✗ Run ${RUN_NUM}"
    done
fi

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))
rm "${JOB_LIST}"

echo ""
echo "✓ Simulations complete in ${ELAPSED}s"
echo ""

# =============================================================================
# EXPORT TO TIMESTAMPED JSON DIRECTORY
# =============================================================================
echo "=== Exporting to JSON ==="

if [[ -x "$EXPORTER" ]]; then
    export OUTPUT_DIR="$JSON_DIR"
    
    echo "Running exporter with OUTPUT_DIR=$OUTPUT_DIR"
    "$EXPORTER"
    
    # Verify files were created in correct location
    JSON_COUNT=$(find "$JSON_DIR" -name "*.json" -type f 2>/dev/null | wc -l)
    if [[ $JSON_COUNT -gt 0 ]]; then
        echo "✓ Exported $JSON_COUNT JSON files to: $JSON_DIR"
        echo ""
        echo "Files created:"
        ls -lh "$JSON_DIR"/*.json 2>/dev/null | awk '{print "  " $9 " (" $5 ")"}' | head -20
        [[ $JSON_COUNT -gt 20 ]] && echo "  ... and $((JSON_COUNT - 20)) more"
    else
        echo "⚠ Warning: No JSON files found in $JSON_DIR"
    fi
else
    echo "⚠ Exporter not found: $EXPORTER"
fi

echo ""

# =============================================================================
# ANALYZE WITH FLORA_ANALYSIS FRAMEWORK
# =============================================================================
echo "=== Analyzing Results with flora_analysis ==="

# Count JSON files in timestamped directory
JSON_COUNT=$(find "$JSON_DIR" -name "*_scalars.json" -type f 2>/dev/null | wc -l)

if [[ $JSON_COUNT -eq 0 ]]; then
    echo "⚠ No scalars JSON files to analyze in: $JSON_DIR"
else
    # Check if flora_analysis framework exists
    if [[ -d "$FLORA_ANALYSIS_DIR" && -f "$FLORA_ANALYSIS_DIR/__init__.py" ]]; then
        ANALYSIS_DIR="$SIM_DIR/analysis_results/analysis_${TIMESTAMP}"
        mkdir -p "$ANALYSIS_DIR"
        
        echo "Analyzing $JSON_COUNT scalar files from: $JSON_DIR"
        echo "Using flora_analysis from: $FLORA_ANALYSIS_DIR"
        echo "Scenario: $ANALYSIS_SCENARIO"
        echo "Profile:  $ANALYSIS_PROFILE"
        echo ""
        
        # Run analysis using python -m flora_analysis
        # Add the parent directory to PYTHONPATH so flora_analysis can be imported
        PARENT_DIR="$(dirname "$FLORA_ANALYSIS_DIR")"
        
        if PYTHONPATH="$PARENT_DIR:${PYTHONPATH:-}" python3 -m flora_analysis \
            --input "$JSON_DIR" \
            --output "$ANALYSIS_DIR" \
            --scenario "$ANALYSIS_SCENARIO" \
            --profile "$ANALYSIS_PROFILE"; then
            
            echo ""
            echo "✓ Analysis saved to: $ANALYSIS_DIR"
            
            # List generated files
            ANALYSIS_FILE_COUNT=$(find "$ANALYSIS_DIR" -type f 2>/dev/null | wc -l)
            if [[ $ANALYSIS_FILE_COUNT -gt 0 ]]; then
                echo ""
                echo "Generated files:"
                find "$ANALYSIS_DIR" -type f -name "*.png" -o -name "*.csv" -o -name "*.md" 2>/dev/null | \
                    while read -r f; do
                        echo "  $(basename "$f")"
                    done | head -20
                [[ $ANALYSIS_FILE_COUNT -gt 20 ]] && echo "  ... and more"
            fi
        else
            echo "✗ Analysis failed (check errors above)"
        fi
    else
        echo "⚠ flora_analysis framework not found at: $FLORA_ANALYSIS_DIR"
        echo ""
        echo "To install flora_analysis:"
        echo "  1. Copy the flora_analysis folder to: $SIM_DIR/"
        echo "  2. Or set FLORA_ANALYSIS_DIR environment variable"
        echo ""
        echo "Alternative: Run analysis manually:"
        echo "  cd $SIM_DIR"
        echo "  python3 -m flora_analysis -i $JSON_DIR -o analysis_results/ -s $ANALYSIS_SCENARIO"
    fi
fi

# =============================================================================
# SUMMARY
# =============================================================================
echo ""
echo "=========================================="
echo "✓ COMPLETE"
echo "=========================================="
echo "Timestamp : $TIMESTAMP"
echo "Duration  : ${ELAPSED}s"
echo "Runs exec : ${#RUN_NUMBERS[@]}"
echo "INI file  : $INI_FILE"
echo ""
echo "Outputs:"
echo "  Results : $RUN_DIR"
if [[ -d "$JSON_DIR" ]]; then
    JSON_FILE_COUNT=$(find "$JSON_DIR" -name "*.json" -type f 2>/dev/null | wc -l)
    echo "  JSON    : $JSON_DIR ($JSON_FILE_COUNT files)"
fi
[[ -d "${ANALYSIS_DIR:-}" ]] && echo "  Analysis: $ANALYSIS_DIR"
echo "=========================================="
echo ""
echo "Quick commands:"
echo "  View JSON:     ls -la $JSON_DIR/"
echo "  View Analysis: ls -la ${ANALYSIS_DIR:-$SIM_DIR/analysis_results/}/"
echo "  Re-analyze:    python3 -m flora_analysis -i $JSON_DIR -o <output_dir> -s $ANALYSIS_SCENARIO"
echo "=========================================="
