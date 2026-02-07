#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# run_flora_scenario.sh - Run a single OMNeT++/FLoRa scenario
# 
# Usage: ./run_flora_scenario.sh <scenario> [options]
#
# Scenarios: base, collision, capture
# =============================================================================

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

usage() {
    cat <<'EOF'
Usage: ./run_flora_scenario.sh <scenario> [options]

Scenarios:
  base       1 ED -> 1 GW (coverage baseline)
  collision  2 EDs -> 1 GW (same SF/TP, collision study)
  capture    2 EDs -> 1 GW (different SF/TP, capture effect)

Options:
  -j, --jobs N       Parallel simulation jobs (default: 10)
  -o, --output DIR   Output directory (default: results/<scenario>_<timestamp>)
  --skip-analysis    Skip analysis after simulation
  --skip-build       Skip building FLoRa
  -p, --profile PROF Analysis profile: minimal|standard|full (default: full)
  -h, --help         Show this help

Environment variables:
  OMNETPP_ROOT       OMNeT++ installation directory
  FLORA_ROOT         FLoRa project root
  NUM_JOBS           Default parallel jobs

Examples:
  ./run_flora_scenario.sh base
  ./run_flora_scenario.sh collision -j 20
  ./run_flora_scenario.sh capture --profile minimal
  NUM_JOBS=16 ./run_flora_scenario.sh base
EOF
}

# =============================================================================
# PARSE ARGUMENTS
# =============================================================================
SCENARIO=""
NUM_JOBS="${NUM_JOBS:-10}"
OUTPUT_DIR=""
SKIP_ANALYSIS=0
SKIP_BUILD="${FLORA_SKIP_BUILD:-0}"
ANALYSIS_PROFILE="full"

while [[ $# -gt 0 ]]; do
    case $1 in
        base|collision|capture)
            SCENARIO="$1"
            shift
            ;;
        -j|--jobs)
            NUM_JOBS="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --skip-analysis)
            SKIP_ANALYSIS=1
            shift
            ;;
        --skip-build)
            SKIP_BUILD=1
            shift
            ;;
        -p|--profile)
            ANALYSIS_PROFILE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo -e "${RED}Error: Unknown option: $1${NC}"
            usage
            exit 1
            ;;
    esac
done

if [[ -z "$SCENARIO" ]]; then
    echo -e "${RED}Error: No scenario specified${NC}"
    usage
    exit 1
fi

# =============================================================================
# ENVIRONMENT SETUP
# =============================================================================
: "${OMNETPP_ROOT:=/home/andrei/tools/omnetpp-6.2.0}"

if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
    set +u
    source "$OMNETPP_ROOT/setenv" >/dev/null 2>&1
    set -u
else
    echo -e "${RED}Error: OMNeT++ setenv not found at $OMNETPP_ROOT/setenv${NC}"
    exit 1
fi

export PATH="$OMNETPP_ROOT/bin:$PATH"

# Project paths
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FLORA_ROOT="${FLORA_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"
SIM_DIR="$FLORA_ROOT/simulations"
EXAMPLES_DIR="$SIM_DIR/examples"
RESULTS_BASE="$SIM_DIR/results"
JSON_BASE="$SIM_DIR/json_exports"

FLORA_SRC="$FLORA_ROOT/src"

# INET location (override with INET_ROOT env var if needed)
INET_ROOT="${INET_ROOT:-/home/andrei/development/omnet/inet4.4}"
INET_SRC="$INET_ROOT/src"

# Use absolute NED folders so we can safely run opp_run from a timestamped
# working directory (we cannot bake timestamps into the INI).
NED_PATH="$EXAMPLES_DIR:$SIM_DIR:$FLORA_ROOT/src:$INET_SRC"

# Scenario to INI file mapping
declare -A SCENARIO_INI=(
    ["base"]="omnetpp-scenario-base.ini"
    ["collision"]="omnetpp-scenario-collision.ini"
    ["capture"]="omnetpp-scenario-capture.ini"
)

INI_FILE="${SCENARIO_INI[$SCENARIO]}"
INI_PATH="$EXAMPLES_DIR/$INI_FILE"

if [[ ! -f "$INI_PATH" ]]; then
    echo -e "${RED}Error: INI file not found: $INI_PATH${NC}"
    exit 1
fi

# =============================================================================
# DETECT PARAMETER SWEEPS - FIXED VERSION
# =============================================================================
count_sweep_values() {
    local param_line="$1"
    # Extract content between ${ and }
    local sweep=$(echo "$param_line" | grep -oP '\$\{[^}]+\}' | head -1)
    if [[ -z "$sweep" ]]; then
        echo "1"
        return
    fi
    # Remove ${ and }
    sweep="${sweep#\$\{}"
    sweep="${sweep%\}}"
    # Get values after =
    local values="${sweep#*=}"
    # Count comma-separated values
    local count=$(echo "$values" | tr ',' '\n' | grep -v '^$' | wc -l)
    echo "$count"
}

echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}FLoRa Scenario: ${GREEN}${SCENARIO^^}${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo ""
echo "INI file: $INI_FILE"
echo ""

# Get repeat parameter
REPEAT=$(grep -E "^\s*repeat\s*=" "$INI_PATH" 2>/dev/null | head -1 | sed 's/.*=\s*//' | tr -d ' ' || echo "1")
[[ -z "$REPEAT" || "$REPEAT" -eq 0 ]] && REPEAT=1

TOTAL_RUNS=$REPEAT

# Detect sweeps based on scenario
echo "Parameter sweeps detected:"

# Use simpler grep patterns that work with special characters
# The key fix: don't anchor to start of line, just search for the pattern

if [[ "$SCENARIO" == "base" ]]; then
    # BASE: dist, sf, tp sweeps
    DIST_LINE=$(grep 'initialX.*\${dist=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    SF_LINE=$(grep 'initialLoRaSF.*\${sf=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    TP_LINE=$(grep 'initialLoRaTP.*\${tp=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    
elif [[ "$SCENARIO" == "collision" ]]; then
    # COLLISION: dist, sf, tp sweeps (same for both EDs)
    DIST_LINE=$(grep 'initialX.*\${dist=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    SF_LINE=$(grep 'initialLoRaSF.*\${sf=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    TP_LINE=$(grep 'initialLoRaTP.*\${tp=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    
elif [[ "$SCENARIO" == "capture" ]]; then
    # CAPTURE: dist, sf, ed1tp sweeps (ED1 only, ED2 is fixed)
    DIST_LINE=$(grep 'initialX.*\${dist=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    SF_LINE=$(grep 'initialLoRaSF.*\${sf=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
    TP_LINE=$(grep 'initialLoRaTP.*\${ed1tp=' "$INI_PATH" 2>/dev/null | head -1 || echo "")
fi

# Count distance values
if [[ -n "$DIST_LINE" ]]; then
    DIST_COUNT=$(count_sweep_values "$DIST_LINE")
    echo "  distance: $DIST_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * DIST_COUNT))
else
    echo "  distance: 1 value (no sweep)"
fi

# Count SF values
if [[ -n "$SF_LINE" ]]; then
    SF_COUNT=$(count_sweep_values "$SF_LINE")
    echo "  SF: $SF_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * SF_COUNT))
else
    echo "  SF: 1 value (no sweep)"
fi

# Count TP values
if [[ -n "$TP_LINE" ]]; then
    TP_COUNT=$(count_sweep_values "$TP_LINE")
    echo "  TP: $TP_COUNT values"
    TOTAL_RUNS=$((TOTAL_RUNS * TP_COUNT))
else
    echo "  TP: 1 value (no sweep)"
fi

# Path loss model sweep (all scenarios)
PL_LINE=$(grep 'pathLossType.*\${' "$INI_PATH" 2>/dev/null | head -1 || echo "")
if [[ -n "$PL_LINE" ]]; then
    PL_COUNT=$(count_sweep_values "$PL_LINE")
    if [[ $PL_COUNT -gt 1 ]]; then
        echo "  pathLossType: $PL_COUNT values"
        TOTAL_RUNS=$((TOTAL_RUNS * PL_COUNT))
    fi
fi

echo ""
echo -e "Total simulation runs: ${GREEN}$TOTAL_RUNS${NC}"
echo ""

if [[ $TOTAL_RUNS -eq 1 ]]; then
    echo -e "${YELLOW}⚠ WARNING: Only 1 run detected - check INI parameter sweeps${NC}"
    echo ""
fi

# =============================================================================
# SETUP OUTPUT DIRECTORIES
# =============================================================================
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

if [[ -z "$OUTPUT_DIR" ]]; then
    RUN_DIR="$RESULTS_BASE/${SCENARIO}_${TIMESTAMP}"
else
    RUN_DIR="$OUTPUT_DIR"
fi

JSON_DIR="$JSON_BASE/${SCENARIO}_${TIMESTAMP}"
ANALYSIS_DIR="$SIM_DIR/analysis_results/${SCENARIO}_${TIMESTAMP}"

mkdir -p "$RUN_DIR/logs"
mkdir -p "$JSON_DIR"

echo "Output directories:"
echo "  Results:  $RUN_DIR"
echo "  JSON:     $JSON_DIR"
echo "  Analysis: $ANALYSIS_DIR"
echo ""

# =============================================================================
# BUILD (if needed)
# =============================================================================
if [[ "$SKIP_BUILD" != "1" ]]; then
    echo -e "${BLUE}Building FLoRa...${NC}"
    cd "$FLORA_ROOT"

    if [[ ! -f "src/Makefile" ]]; then
        echo "Generating Makefile..."
        cd src
        opp_makemake -f --deep -O out -KINET4_4_PROJ=../../inet4.4
        cd ..
    fi

    BUILD_LOG="$RUN_DIR/logs/build_release.log"
    if ! make MODE=release -j"$(nproc)" >"$BUILD_LOG" 2>&1; then
        echo -e "${RED}✗ Build failed${NC}"
        echo "Last 80 lines from: $BUILD_LOG"
        tail -n 80 "$BUILD_LOG" || true
        exit 1
    fi

    echo -e "${GREEN}✔ Build complete${NC}"
    echo "Build log: $BUILD_LOG"
    echo ""
else
    echo -e "${BLUE}Skipping build (FLORA_SKIP_BUILD=1)${NC}"
    echo ""
fi

# =============================================================================
# RUN SIMULATIONS IN PARALLEL
# =============================================================================
run_single_sim() {
    local RUN_NUM=$1
    local INI_PATH=$2
    local RUN_DIR=$3
    local LOG_DIR=$4
    local FLORA_SRC=$5
    local INET_SRC=$6
    local NED_PATH=$7

    local LOG_FILE="$LOG_DIR/run_${RUN_NUM}.log"

    # Each run gets an isolated working directory. This is the most reliable way
    # to handle INI files that write outputs to relative paths like "results/" or
    # "logs/" when we cannot add timestamps into the INI.
    local WORK_DIR="$RUN_DIR/work/run_${RUN_NUM}"
    mkdir -p "$WORK_DIR"
    cd "$WORK_DIR"

    if opp_run -u Cmdenv -c General \
        -r "$RUN_NUM" \
        -f "$INI_PATH" \
        -n "$NED_PATH" \
        -l "$FLORA_SRC/flora" \
        -l "$INET_SRC/INET" \
        > "$LOG_FILE" 2>&1; then
        echo "SUCCESS|${RUN_NUM}"
    else
        echo "FAILED|${RUN_NUM}"
    fi
}

export -f run_single_sim

# Create job list
JOB_LIST="${RUN_DIR}/jobs.txt"
for ((i=0; i<TOTAL_RUNS; i++)); do
    echo "$i $INI_PATH $RUN_DIR ${RUN_DIR}/logs $FLORA_SRC $INET_SRC $NED_PATH"
done > "${JOB_LIST}"

echo -e "${BLUE}Running $TOTAL_RUNS simulations with $NUM_JOBS parallel jobs...${NC}"
echo ""

# Exported for the parallel/xargs subshells
export INI_PATH
export RUN_DIR

START_TIME=$(date +%s)

# Marker file used to reliably identify newly produced .sca/.vec/.vci artifacts
# even when an INI writes results into a shared global folder (e.g., simulations/results).
SIM_MARKER="$RUN_DIR/logs/.sim_start_marker"
touch "$SIM_MARKER"

SUCCESS_COUNT=0
FAIL_COUNT=0

if command -v parallel &> /dev/null; then
    while IFS='|' read -r STATUS RUN_NUM; do
        if [[ "$STATUS" == "SUCCESS" ]]; then
            ((SUCCESS_COUNT++)) || true
            PERCENT=$((SUCCESS_COUNT * 100 / TOTAL_RUNS))
            printf "\r${GREEN}✔${NC} Progress: %d/%d (%d%%)  " "$SUCCESS_COUNT" "$TOTAL_RUNS" "$PERCENT"
        else
            ((FAIL_COUNT++)) || true
            echo -e "\n${RED}✗ Run $RUN_NUM failed${NC}"
        fi
    done < <(cat "${JOB_LIST}" | parallel -j ${NUM_JOBS} --colsep ' ' \
        'run_single_sim {1} {2} {3} {4} {5} {6} {7}')
else
    while IFS='|' read -r STATUS RUN_NUM; do
        if [[ "$STATUS" == "SUCCESS" ]]; then
            ((SUCCESS_COUNT++)) || true
            printf "\r${GREEN}✔${NC} Progress: %d/%d  " "$SUCCESS_COUNT" "$TOTAL_RUNS"
        else
            ((FAIL_COUNT++)) || true
        fi
    done < <(cat "${JOB_LIST}" | xargs -P ${NUM_JOBS} -n 7 bash -c 'run_single_sim "$@"' _)
fi

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

echo ""
echo ""
echo -e "${GREEN}✔ Simulations complete${NC}"
echo "  Successful: $SUCCESS_COUNT / $TOTAL_RUNS"
echo "  Failed: $FAIL_COUNT"
echo "  Duration: ${ELAPSED}s"
echo ""

rm -f "${JOB_LIST}"

# =============================================================================
# NORMALIZE RESULT FILE PLACEMENT
# =============================================================================
# Some FLoRa example INI files set output-vector-file/output-scalar-file to a
# subfolder like "logs/" or "results/". We cannot inject timestamps into the INI,
# so we keep the INI unchanged and instead normalize artifacts into $RUN_DIR.
# This makes downstream JSON export/analysis deterministic.
normalize_result_files() {
    local run_dir="$1"
    local moved=0
    
    move_one() {
        local f="$1"
        local base="$(basename "$f")"
        local name="${base%.*}"
        local ext="${base##*.}"
        local dest="$run_dir/$base"

        if [[ -e "$dest" ]]; then
            local i=1
            while [[ -e "$run_dir/${name}_dup${i}.${ext}" ]]; do
                ((i++)) || true
            done
            dest="$run_dir/${name}_dup${i}.${ext}"
        fi

        mv "$f" "$dest"
        ((moved++)) || true
    }

    local -a src_dirs=(
        "$run_dir/logs"
        "$run_dir/results"
        "$run_dir/Results"
        "$run_dir/out"
        "$run_dir/work"
    )

    for sd in "${src_dirs[@]}"; do
        [[ -d "$sd" ]] || continue

        # work/... is nested per-run; search recursively
        if [[ "$(basename "$sd")" == "work" ]]; then
            while IFS= read -r -d '' f; do
                move_one "$f"
            done < <(find "$sd" -type f \( -name "*.sca" -o -name "*.vec" -o -name "*.vci" \) -print0 2>/dev/null)
        else
            while IFS= read -r -d '' f; do
                move_one "$f"
            done < <(find "$sd" -maxdepth 1 -type f \( -name "*.sca" -o -name "*.vec" -o -name "*.vci" \) -print0 2>/dev/null)
        fi
    done

    echo "$moved"
}

# Fallback: some example INIs write results to the shared $RESULTS_BASE folder
# (parent of $RUN_DIR). If that happens, pull only the files created since
# SIM_MARKER to avoid mixing older artifacts.
collect_from_global_results() {
    local results_base="$1"
    local run_dir="$2"
    local marker_file="$3"
    local moved=0

    [[ -f "$marker_file" ]] || return 0

    while IFS= read -r -d '' f; do
        local base="$(basename "$f")"
        local name="${base%.*}"
        local ext="${base##*.}"
        local dest="$run_dir/$base"

        if [[ -e "$dest" ]]; then
            local i=1
            while [[ -e "$run_dir/${name}_dup${i}.${ext}" ]]; do
                ((i++)) || true
            done
            dest="$run_dir/${name}_dup${i}.${ext}"
        fi

        mv "$f" "$dest"
        ((moved++)) || true
    done < <(find "$results_base" -maxdepth 1 -type f \( -name "*.sca" -o -name "*.vec" -o -name "*.vci" \) -newer "$marker_file" -print0 2>/dev/null)

    echo "$moved"
}

MOVED_RESULTS=$(normalize_result_files "$RUN_DIR")
if [[ "$MOVED_RESULTS" -gt 0 ]]; then
    echo "  Normalized result files: moved $MOVED_RESULTS (*.sca/*.vec/*.vci) into: $RUN_DIR"
fi

GLOBAL_MOVED=$(collect_from_global_results "$RESULTS_BASE" "$RUN_DIR" "$SIM_MARKER")
if [[ "$GLOBAL_MOVED" -gt 0 ]]; then
    echo "  Collected $GLOBAL_MOVED new result files from shared folder: $RESULTS_BASE"
fi

# Basic sanity check: ensure we actually produced OMNeT++ result files in $RUN_DIR
RESULT_FILES=$(find "$RUN_DIR" -maxdepth 1 -type f \( -name "*.sca" -o -name "*.vec" -o -name "*.vci" \) 2>/dev/null | wc -l)
if [[ $SUCCESS_COUNT -eq 0 || $RESULT_FILES -eq 0 ]]; then
    echo -e "${RED}✗ No simulation result files were generated in: $RUN_DIR${NC}"
    echo "Hint: check logs under $RUN_DIR/logs and verify opp_run is available and the model builds correctly."
    exit 1
fi
echo "  Result files in run dir: $RESULT_FILES"

# =============================================================================
# EXPORT TO JSON
# =============================================================================
echo -e "${BLUE}Exporting results to JSON...${NC}"

EXPORTER="$SIM_DIR/complete_export_all_scenarios.sh"

if [[ -x "$EXPORTER" ]]; then
    export OUTPUT_DIR="$JSON_DIR"
    export RESULTS_DIR="$RUN_DIR"
    export INPUT_DIR="$RUN_DIR"

    EXPORT_LOG="$RUN_DIR/logs/export_json.log"
    if ! "$EXPORTER" >"$EXPORT_LOG" 2>&1; then
        echo -e "${RED}✗ JSON export failed${NC}"
        echo "Last 80 lines from: $EXPORT_LOG"
        tail -n 80 "$EXPORT_LOG" || true
        exit 1
    fi
    
    JSON_COUNT=$(find "$JSON_DIR" -name "*.json" -type f 2>/dev/null | wc -l)
    if [[ $JSON_COUNT -eq 0 ]]; then
        echo -e "${RED}✗ Export produced 0 JSON files${NC}"
        echo "Check exporter log: $EXPORT_LOG"
        exit 1
    fi
    echo -e "${GREEN}✔ Exported $JSON_COUNT JSON files${NC}"
else
    echo -e "${YELLOW}⚠ Exporter not found: $EXPORTER${NC}"
    JSON_COUNT=0
fi

echo ""

# =============================================================================
# RUN ANALYSIS
# =============================================================================
if [[ $SKIP_ANALYSIS -eq 0 && $JSON_COUNT -gt 0 ]]; then
    echo -e "${BLUE}Running analysis...${NC}"
    
    FLORA_ANALYSIS_DIR="${FLORA_ANALYSIS_DIR:-$SIM_DIR/flora_analysis}"
    
    if [[ -d "$FLORA_ANALYSIS_DIR" && -f "$FLORA_ANALYSIS_DIR/__init__.py" ]]; then
        mkdir -p "$ANALYSIS_DIR"
        
        PARENT_DIR="$(dirname "$FLORA_ANALYSIS_DIR")"
        
        ANALYSIS_LOG="$RUN_DIR/logs/analysis.log"
        if PYTHONPATH="$PARENT_DIR:${PYTHONPATH:-}" python3 -m flora_analysis \
            --input "$JSON_DIR" \
            --output "$ANALYSIS_DIR" \
            --scenario "$SCENARIO" \
            --profile "$ANALYSIS_PROFILE" >"$ANALYSIS_LOG" 2>&1; then
            
            PLOT_COUNT=$(find "$ANALYSIS_DIR" -name "*.png" -type f 2>/dev/null | wc -l)
            echo -e "${GREEN}✔ Analysis complete: $PLOT_COUNT plots generated${NC}"
        else
            echo -e "${RED}✗ Analysis failed${NC}"
            echo "Last 80 lines from: $ANALYSIS_LOG"
            tail -n 80 "$ANALYSIS_LOG" || true
            exit 1
        fi
    else
        echo -e "${YELLOW}⚠ flora_analysis not found at: $FLORA_ANALYSIS_DIR${NC}"
    fi
fi

echo ""

# Run loss breakdown
LOSS_OUT="${ANALYSIS_BASE}/loss_breakdown/$(basename "${JSON_DIR}")"
mkdir -p "${LOSS_OUT}"

python3 "${SIM_DIR}/packet_loss_breakdown.py" \
  --input "${JSON_DIR}" \
  --output "${LOSS_OUT}"

echo "Done."
echo "JSON         : ${JSON_DIR}"
echo "Loss outputs : ${LOSS_OUT}"

# =============================================================================
# SUMMARY
# =============================================================================
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✔ SCENARIO COMPLETE: ${SCENARIO^^}${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo "Duration:    ${ELAPSED}s"
echo "Simulations: $SUCCESS_COUNT successful, $FAIL_COUNT failed"
echo ""
echo "Outputs:"
echo "  Results:  $RUN_DIR"
echo "  JSON:     $JSON_DIR"
[[ -d "$ANALYSIS_DIR" ]] && echo "  Analysis: $ANALYSIS_DIR"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"

# Return paths for master script
echo ""
echo "# PATHS_FOR_MASTER_SCRIPT"
echo "RESULTS_DIR=$RUN_DIR"
echo "JSON_DIR=$JSON_DIR"
echo "ANALYSIS_DIR=$ANALYSIS_DIR"