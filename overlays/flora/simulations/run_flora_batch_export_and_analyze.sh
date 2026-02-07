#!/usr/bin/env bash
set -euo pipefail

# ============================================================================
# Batch pipeline for OMNeT++/FLoRa
#
# Workflow:
#   - results/ is not timestamped
#   - before each INI batch: delete all results
#   - after each batch: export to a timestamped JSON folder
#   - after all exports: analyze JSON folders in parallel (optional)
# ============================================================================

# --- OMNeT++ environment ---
: "${OMNETPP_ROOT:=/home/andrei/tools/omnetpp-6.2.0}"
if [[ -f "$OMNETPP_ROOT/setenv" ]]; then
  set +u
  source "$OMNETPP_ROOT/setenv"
  set -u
else
  echo "Error: OMNeT++ setenv not found at $OMNETPP_ROOT/setenv" >&2
  exit 1
fi
export PATH="$OMNETPP_ROOT/bin:$PATH"

# --- Paths (script is expected to live in simulations/) ---
SIM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ_ROOT="$(cd "$SIM_DIR/.." && pwd)"
EXAMPLES_DIR="$SIM_DIR/examples"
RESULTS_DIR="$SIM_DIR/results"
ALT_RESULTS_DIR="$SIM_DIR/examples/results"
JSON_BASE="$SIM_DIR/json_exports"
ANALYSIS_BASE="$SIM_DIR/analysis_results"
EXPORTER="$SIM_DIR/complete_export_all_scenarios.sh"

FLORA_SRC="$PROJ_ROOT/src"
INET_SRC="/home/andrei/development/omnet/inet4.4/src"
NED_PATH=".:..:../../src:../../../inet4.4/src"

# Analyzer package (folder containing flora_analysis/)
FLORA_ANALYSIS_DIR_DEFAULT="$SIM_DIR/flora_analysis"

mkdir -p "$JSON_BASE" "$ANALYSIS_BASE"

usage() {
  cat <<USAGE
Usage:
  $(basename "$0") [options] [ini1.ini ini2.ini ...]

Options:
  --sim-jobs N         Parallel jobs for opp_run (default: 10)
  --analysis-jobs N     Parallel jobs for analysis (default: 6)
  --profile NAME        Analyzer profile: minimal|standard|full (default: standard)
  --no-analyze          Only run+export; do not analyze
  --analyze-only FILE   Only analyze a previously created manifest TSV
  --flora-analysis DIR  Path to folder containing flora_analysis/ (default: simulations/flora_analysis)
  -h, --help            Show this help

Notes:
  - If no INIs are provided, defaults to:
      omnetpp-scenario-collision.ini omnetpp-scenario-capture.ini
    (if found in examples/)
  - For each INI we:
      (a) delete results/*.sca/*.vec/*.vci (and examples/results)
      (b) run all run numbers implied by sweeps/repeat
      (c) export JSON into json_exports/json_<timestamp>_<iniStem>/
      (d) copy the INI into that JSON folder as scenario.ini
  - A manifest TSV is produced in json_exports/batch_<batchId>.tsv
USAGE
}

lower(){ tr '[:upper:]' '[:lower:]'; }

# --- Sweep parsing + run labeling (for ns-3 like progress lines) ---
ini_get_repeat() {
  local ini_path="$1"
  local repeat
  repeat=$(grep -E "^\s*repeat\s*=" "$ini_path" | head -1 | sed 's/.*=\s*//' | sed 's/\s*#.*//' | sed 's/\s*$//' || true)
  if [[ -z "${repeat:-}" ]] || [[ "$repeat" == "0" ]]; then
    repeat=1
  fi
  echo "$repeat"
}

# Extract sweep variables in the order they appear in the INI.
# Stores:
#   SWEEP_VARS[] (ordered)
#   SWEEP_VALUES[var] = "v1,v2,v3"
#   SWEEP_COUNTS[var] = N
declare -a SWEEP_VARS=()
declare -A SWEEP_VALUES=()
declare -A SWEEP_COUNTS=()

parse_ini_sweep_vars() {
  local ini_path="$1"
  SWEEP_VARS=()
  SWEEP_VALUES=()
  SWEEP_COUNTS=()

  # Capture tokens like ${sf=7,8,9} in file order.
  while IFS= read -r tok; do
    tok="${tok#\$\{}"; tok="${tok%\}}"
    local var="${tok%%=*}"
    local values="${tok#*=}"

    # Normalize whitespace around commas.
    values="$(echo "$values" | sed 's/[[:space:]]//g')"

    # Keep only first occurrence to preserve order.
    if [[ -z "${SWEEP_VALUES[$var]+x}" ]]; then
      SWEEP_VARS+=("$var")
      SWEEP_VALUES["$var"]="$values"
      local count
      count=$(echo "$values" | tr ',' '\n' | grep -v '^\s*$' | wc -l)
      SWEEP_COUNTS["$var"]="$count"
    fi
  done < <(grep -oP '\$\{[A-Za-z_][A-Za-z0-9_]*=[^}]+\}' "$ini_path" 2>/dev/null || true)
}

sweep_value_at() {
  local var="$1"
  local idx="$2"
  local values="${SWEEP_VALUES[$var]:-}"
  IFS=',' read -r -a arr <<< "$values"
  echo "${arr[$idx]:-}"
}

fmt_meters() {
  local v="$1"
  # If already has a unit suffix, keep it.
  if [[ "$v" =~ [a-zA-Z]$ ]]; then
    echo "$v"
  else
    echo "${v}m"
  fi
}

label_for_run() {
  local run_num="$1"
  local repeat="$2"

  local rep_idx=$(( run_num % repeat ))
  local combo_idx=$(( run_num / repeat ))

  # Map each sweep var -> chosen value for this combo index (last var changes fastest).
  declare -A chosen=()
  local idx="$combo_idx"
  for ((i=${#SWEEP_VARS[@]}-1; i>=0; i--)); do
    local var="${SWEEP_VARS[$i]}"
    local count="${SWEEP_COUNTS[$var]:-1}"
    local v_idx=0
    if [[ "$count" -gt 1 ]]; then
      v_idx=$(( idx % count ))
      idx=$(( idx / count ))
    fi
    chosen["$var"]="$(sweep_value_at "$var" "$v_idx")"
  done

  # Model (path loss) label
  local model="${chosen[pathLossType]:-}"
  if [[ -z "$model" ]]; then
    # Best-effort: any var that looks like it encodes the propagation model.
    for v in "${SWEEP_VARS[@]}"; do
      if [[ "$v" == *"pathLoss"* ]] || [[ "$v" == *"PathLoss"* ]] || [[ "$v" == *"model"* ]] || [[ "$v" == *"Model"* ]]; then
        model="${chosen[$v]}"
        break
      fi
    done
  fi
  [[ -z "$model" ]] && model="General"

  local parts=("$model")

  # SF / TP
  if [[ -n "${chosen[sf]:-}" ]]; then parts+=("SF=${chosen[sf]}"); fi
  if [[ -n "${chosen[tp]:-}" ]]; then parts+=("TP=${chosen[tp]}"); fi

  # Distances (support multiple if present)
  local dist_vars=()
  for v in "${SWEEP_VARS[@]}"; do
    if [[ "$v" == *"dist"* ]] || [[ "$v" == *"Dist"* ]]; then
      dist_vars+=("$v")
    fi
  done
  if [[ ${#dist_vars[@]} -eq 1 ]]; then
    local dv="${dist_vars[0]}"
    parts+=("Dist=$(fmt_meters "${chosen[$dv]}")")
  elif [[ ${#dist_vars[@]} -gt 1 ]]; then
    for dv in "${dist_vars[@]}"; do
      local key="$dv"
      # dist1/dist2 -> D1/D2
      if [[ "$dv" =~ dist([0-9]+)$ ]]; then
        key="D${BASH_REMATCH[1]}"
      fi
      parts+=("${key}=$(fmt_meters "${chosen[$dv]}")")
    done
  fi

  # Optional ADR method if swept
  if [[ -n "${chosen[adrMethod]:-}" ]]; then parts+=("ADR=${chosen[adrMethod]}"); fi

  # Optional repetition index
  if [[ "$repeat" -gt 1 ]]; then
    parts+=("Rep=$((rep_idx+1))/$repeat")
  fi

  echo "${parts[*]}"
}

# Count values in a sweep expression like ${dist=100,200,300}
count_sweep_values() {
  local param_line="$1"
  local sweep
  sweep=$(echo "$param_line" | grep -oP '\$\{[^}]+\}' | head -1 || true)
  if [[ -z "$sweep" ]]; then
    echo "1"; return
  fi
  sweep="${sweep#\$\{}"; sweep="${sweep%\}}"
  local values="${sweep#*=}"
  local count
  count=$(echo "$values" | tr ',' '\n' | grep -v '^#' | grep -v '^\s*$' | wc -l)
  echo "$count"
}

calc_total_runs_from_ini() {
  local ini_path="$1"
  local repeat
  repeat=$(grep -E "^\s*repeat\s*=" "$ini_path" | head -1 | sed 's/.*=\s*//' | sed 's/\s*#.*//' | sed 's/\s*$//' || true)
  if [[ -z "$repeat" ]] || [[ "$repeat" == "0" ]]; then
    repeat=1
  fi

  local total="$repeat"

  local dist_line sf_line tp_line pl_line adr_line
  dist_line=$(grep -E '^\*\*\..*initialX.*=.*\$\{dist=' "$ini_path" || true)
  sf_line=$(grep -E '^\*\*\..*initialLoRaSF.*=.*\$\{sf=' "$ini_path" || true)
  tp_line=$(grep -E '^\*\*\..*initialLoRaTP.*=.*\$\{tp=' "$ini_path" || true)
  pl_line=$(grep -E '^\*\*\..*pathLossType.*=.*\$\{.*=' "$ini_path" || true)
  adr_line=$(grep -E '^\*\*\..*adrMethod.*=.*\$\{.*=' "$ini_path" || true)

  if [[ -n "$dist_line" ]]; then total=$(( total * $(count_sweep_values "$dist_line") )); fi
  if [[ -n "$sf_line" ]]; then total=$(( total * $(count_sweep_values "$sf_line") )); fi
  if [[ -n "$tp_line" ]]; then total=$(( total * $(count_sweep_values "$tp_line") )); fi
  if [[ -n "$pl_line" ]]; then total=$(( total * $(count_sweep_values "$pl_line") )); fi
  if [[ -n "$adr_line" ]]; then total=$(( total * $(count_sweep_values "$adr_line") )); fi

  echo "$total"
}

deduce_analysis_scenario() {
  local stem
  stem=$(echo "$1" | lower)
  if [[ "$stem" == *"collision"* ]]; then
    echo "collision"
  elif [[ "$stem" == *"capture"* ]]; then
    echo "capture"
  else
    echo "base"
  fi
}

clean_results() {
  rm -f "$RESULTS_DIR"/*.sca "$RESULTS_DIR"/*.vec "$RESULTS_DIR"/*.vci 2>/dev/null || true
  rm -f "$ALT_RESULTS_DIR"/*.sca "$ALT_RESULTS_DIR"/*.vec "$ALT_RESULTS_DIR"/*.vci 2>/dev/null || true
}

run_one() {
  local run_num="$1"
  local ini_full="$2"
  local log_dir="$3"
  local total_runs="$4"
  local label="$5"

  local ini_rel
  ini_rel=$(realpath --relative-to="$EXAMPLES_DIR" "$ini_full")

  local log_file="$log_dir/run_${run_num}.log"

  local ordinal=$((run_num + 1))
  local percent=0
  if [[ "${total_runs:-0}" -gt 0 ]]; then
    percent=$(( (100 * ordinal) / total_runs ))
  fi

  set +e
  ( cd "$EXAMPLES_DIR" && \
    opp_run -u Cmdenv -c General \
      -r "$run_num" \
      -f "$ini_rel" \
      -n "$NED_PATH" \
      -l "$FLORA_SRC/flora" \
      -l "$INET_SRC/INET" \
      > "$log_file" 2>&1 )
  local rc=$?
  set -e

  local mark="✔"
  if [[ $rc -ne 0 ]]; then
    mark="✘"
  fi

  # ns-3 like status line
  printf "[%d/%d] %3d%% - %s %s
" "$ordinal" "$total_runs" "$percent" "$label" "$mark"

  return $rc
}

export -f run_one

export EXAMPLES_DIR NED_PATH FLORA_SRC INET_SRC

export_json_for_run() {
  local json_dir="$1"
  mkdir -p "$json_dir"
  RESULTS_DIR_OVERRIDE="$RESULTS_DIR" \
  ALT_RESULTS_DIR_OVERRIDE="$ALT_RESULTS_DIR" \
  OUTPUT_DIR="$json_dir" \
    "$EXPORTER" >/dev/null
}

analyze_one() {
  local json_dir="$1"
  local scenario="$2"
  local profile="$3"
  local flora_analysis_root="$4"
  local analysis_base="$5"

  local ini_in_dir="$json_dir/scenario.ini"
  local out_dir="$analysis_base/$(basename "$json_dir")"
  mkdir -p "$out_dir"

  local parent_dir
  parent_dir="$(dirname "$flora_analysis_root")"

  PYTHONPATH="$parent_dir:${PYTHONPATH:-}" python3 -m flora_analysis \
    --input "$json_dir" \
    --output "$out_dir" \
    --scenario "$scenario" \
    --profile "$profile" \
    --ini "$ini_in_dir" \
    >/dev/null

  echo "ANALYZED|$json_dir"
}

export -f analyze_one

analyze_manifest() {
  local manifest="$1"
  local jobs="$2"
  local profile="$3"
  local flora_analysis_root="$4"
  local analysis_base="$5"

  if [[ ! -d "$flora_analysis_root" ]] || [[ ! -f "$flora_analysis_root/__init__.py" ]]; then
    echo "Error: flora_analysis not found at: $flora_analysis_root" >&2
    exit 2
  fi

  # Extract (json_dir, scenario) pairs and run the analyzer in parallel.
  # Note: we assume json_dir and scenario contain no whitespace.
  cut -f1,2 "$manifest" | tr '\t' ' ' | \
    xargs -P "$jobs" -n 2 bash -c \
      "analyze_one \"\$1\" \"\$2\" \"$profile\" \"$flora_analysis_root\" \"$analysis_base\"" _
}

# --- CLI parsing ---
SIM_JOBS=15
ANALYSIS_JOBS=15
PROFILE="full"
DO_ANALYZE=1
ANALYZE_ONLY=""
FLORA_ANALYSIS_DIR="$FLORA_ANALYSIS_DIR_DEFAULT"

ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sim-jobs) SIM_JOBS="${2:-10}"; shift 2;;
    --analysis-jobs) ANALYSIS_JOBS="${2:-6}"; shift 2;;
    --profile) PROFILE="${2:-standard}"; shift 2;;
    --no-analyze) DO_ANALYZE=0; shift;;
    --analyze-only) ANALYZE_ONLY="${2:-}"; shift 2;;
    --flora-analysis) FLORA_ANALYSIS_DIR="${2:-$FLORA_ANALYSIS_DIR_DEFAULT}"; shift 2;;
    -h|--help) usage; exit 0;;
    *) ARGS+=("$1"); shift;;
  esac
done

# --- Analyze-only mode ---
if [[ -n "$ANALYZE_ONLY" ]]; then
  [[ -f "$ANALYZE_ONLY" ]] || { echo "Error: manifest not found: $ANALYZE_ONLY" >&2; exit 2; }
  echo "Analyzing manifest: $ANALYZE_ONLY"
  analyze_manifest "$ANALYZE_ONLY" "$ANALYSIS_JOBS" "$PROFILE" "$FLORA_ANALYSIS_DIR" "$ANALYSIS_BASE"
  echo "Done."
  exit 0
fi

# --- INI selection ---
INIS=()
if [[ ${#ARGS[@]} -gt 0 ]]; then
  INIS=("${ARGS[@]}")
else
  # defaults if present
  [[ -f "$EXAMPLES_DIR/omnetpp-scenario-collision.ini" ]] && INIS+=("omnetpp-scenario-collision.ini")
  [[ -f "$EXAMPLES_DIR/omnetpp-scenario-capture.ini" ]] && INIS+=("omnetpp-scenario-capture.ini")
fi

if [[ ${#INIS[@]} -eq 0 ]]; then
  echo "Error: no INIs provided and defaults not found in $EXAMPLES_DIR" >&2
  usage
  exit 2
fi

# --- Batch ids / manifest ---
BATCH_ID="$(date +"%Y%m%d_%H%M%S")"
MANIFEST="$JSON_BASE/batch_${BATCH_ID}.tsv"
: > "$MANIFEST"

echo "SIM_DIR        : $SIM_DIR"
echo "RESULTS_DIR    : $RESULTS_DIR"
echo "JSON_BASE      : $JSON_BASE"
echo "ANALYSIS_BASE  : $ANALYSIS_BASE"
echo "Exporter       : $EXPORTER"
echo "sim jobs       : $SIM_JOBS"
echo "analysis jobs  : $ANALYSIS_JOBS"
echo "profile        : $PROFILE"
echo "manifest       : $MANIFEST"
echo ""

# --- Run each INI (sequential), export after each ---
for ini in "${INIS[@]}"; do
  ini_full="$ini"
  if [[ ! -f "$ini_full" ]]; then
    ini_full="$EXAMPLES_DIR/$ini"
  fi
  [[ -f "$ini_full" ]] || { echo "Error: INI not found: $ini" >&2; exit 2; }

  stem="$(basename "$ini_full" .ini)"
  scenario="$(deduce_analysis_scenario "$stem")"

  echo "============================================================"
  echo "INI       : $ini_full"
  echo "Scenario  : $scenario"

  clean_results

  total_runs="$(calc_total_runs_from_ini "$ini_full")"
  echo "Runs      : $total_runs"

  repeat_runs="$(ini_get_repeat "$ini_full")"
  parse_ini_sweep_vars "$ini_full"

  rand_suffix=$(printf '%04d' $((RANDOM % 10000)))
  run_id="$(date +"%Y%m%d_%H%M%S")_${stem}_${rand_suffix}"
  log_dir="$SIM_DIR/logs/$run_id"
  json_dir="$JSON_BASE/json_$run_id"
  mkdir -p "$log_dir" "$json_dir"

  # Copy INI next to JSON so the analyzer can read d0/gamma/sigma/PL_d0_db.
  cp "$ini_full" "$json_dir/scenario.ini"


# Run numbers 0..total_runs-1 (precompute labels so per-run status can show SF/TP/Dist/Model)
job_list="$log_dir/jobs.txt"
: > "$job_list"
for ((r=0; r<total_runs; r++)); do
  label="$(label_for_run "$r" "$repeat_runs")"
  printf "%s	%s	%s	%s	%s
" "$r" "$ini_full" "$log_dir" "$total_runs" "$label" >> "$job_list"
done


start_ts=$(date +%s)
if command -v parallel >/dev/null 2>&1; then
  # Each job prints an ns-3-like status line
  # --silent suppresses parallel's own progress output
  # --lb ensures atomic line output per job
  cat "$job_list" | parallel -j "$SIM_JOBS" --silent --lb --colsep '	' 'run_one {1} {2} {3} {4} {5}'
else
  # Fallback: run sequentially with status lines (keeps labeling intact without GNU parallel)
  while IFS=$'	' read -r r ini_full log_dir total_runs label; do
    run_one "$r" "$ini_full" "$log_dir" "$total_runs" "$label"
  done < "$job_list"
fi
  end_ts=$(date +%s)
  echo "Sim time  : $((end_ts - start_ts))s"

  echo "Exporting : $json_dir"
  export_json_for_run "$json_dir"

  json_count=$(find "$json_dir" -maxdepth 1 -type f -name "*.json" 2>/dev/null | wc -l)
  echo "JSON files: $json_count"

  printf "%s\t%s\t%s\t%s\n" "$json_dir" "$scenario" "$ini_full" "$total_runs" >> "$MANIFEST"
  echo "Manifest+ : $json_dir"

  # ---------------------------------------------
  # Run packet loss breakdown FOR THIS INI
  # ---------------------------------------------
  LOSS_OUT="${ANALYSIS_BASE}/loss_breakdown/$(basename "${json_dir}")"
  mkdir -p "${LOSS_OUT}"

  echo "Running packet loss breakdown for $stem..."
  set +e
  PB_SCRIPT="${FLORA_ANALYSIS_DIR}/tools/packet_loss_breakdown.py"
  PB_DEBUG=""
  if [[ "${PACKET_LOSS_DEBUG:-0}" == "1" ]]; then
    PB_DEBUG="--debug"
  fi
  python3 "${PB_SCRIPT}" "${json_dir}" --out "${LOSS_OUT}" ${PB_DEBUG}
  LOSS_RC=$?
  set -e

  if [[ ${LOSS_RC} -ne 0 ]]; then
    echo "[WARNING] packet_loss_breakdown failed for $stem (rc=${LOSS_RC})."
  else
    echo "Loss breakdown complete: ${LOSS_OUT}"
  fi

  echo ""
done

echo "============================================================"
echo "Batch exports complete. Manifest: $MANIFEST"

# --- Analyze after all exports (optional) ---
if [[ "$DO_ANALYZE" == "1" ]]; then
  echo "Starting analysis (parallel=$ANALYSIS_JOBS)..."
  analyze_manifest "$MANIFEST" "$ANALYSIS_JOBS" "$PROFILE" "$FLORA_ANALYSIS_DIR" "$ANALYSIS_BASE"
  echo "Analysis complete. Outputs in: $ANALYSIS_BASE/"
else
  echo "Analysis skipped (--no-analyze)."
  echo "To analyze later:"
  echo "  $(basename "$0") --analyze-only $MANIFEST --analysis-jobs $ANALYSIS_JOBS --profile $PROFILE"
fi
