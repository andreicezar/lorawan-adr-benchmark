#!/usr/bin/env bash
set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv

# ============================================================================
# Batch pipeline for OMNeT++/FLoRa
#
# Workflow:
#   - build FLoRa once before a batch run starts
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
RESULTS_DIR="$(readlink -f "$SIM_DIR/results")"   # in ~/dev e o legatura spre ~/dev/rezultate/; readlink -f da calea reala (find nu intra intr-o legatura data ca punct de plecare)
ALT_RESULTS_DIR="$SIM_DIR/examples/results"
JSON_BASE="$(readlink -f "$SIM_DIR/json_exports")"
ANALYSIS_BASE="$(readlink -f "$SIM_DIR/analysis_results")"
LOG_BASE="$(readlink -f "$SIM_DIR/logs")"
EXPORTER="$SIM_DIR/complete_export_all_scenarios.sh"

FLORA_SRC="$PROJ_ROOT/src"

if [[ -n "${INET_ROOT:-}" ]]; then
  if [[ ! -d "$INET_ROOT/src" ]]; then
    echo "Error: INET_ROOT does not contain src/: $INET_ROOT" >&2
    exit 1
  fi
  INET_ROOT="$(cd "$INET_ROOT" && pwd)"
else
  for candidate in "$PROJ_ROOT/../inet4.4" "/home/andrei/dev/omnet/inet4.4" "/home/andrei/development/omnet/inet4.4"; do
    if [[ -d "$candidate/src" ]]; then
      INET_ROOT="$(cd "$candidate" && pwd)"
      break
    fi
  done
fi

if [[ -z "${INET_ROOT:-}" ]]; then
  echo "Error: could not find INET 4.4. Set INET_ROOT=/path/to/inet4.4." >&2
  exit 1
fi

INET_SRC="$INET_ROOT/src"
if [[ ! -f "$INET_SRC/libINET.so" ]]; then
  echo "Error: INET library not found: $INET_SRC/libINET.so" >&2
  echo "Build INET first, or set INET_ROOT to the built INET 4.4 checkout." >&2
  exit 1
fi

NED_PATH=".:..:$FLORA_SRC:$INET_SRC"

# Analyzer package: simulations/lora_analysis, a link to the single analysis package of both
# simulators (~/dev/scripturi/lora_analysis)
FLORA_ANALYSIS_DIR_DEFAULT="$SIM_DIR/lora_analysis"

mkdir -p "$JSON_BASE" "$ANALYSIS_BASE"

usage() {
  cat <<USAGE
Usage:
  $(basename "$0") [options] [scenario|ini ...]

Options:
  -j, --jobs N          Parallel jobs for simulation and analysis (default: 15)
  --sim-jobs N          Parallel jobs for opp_run (default: 15)
  --analysis-jobs N     Parallel jobs for analysis (default: 15)
  --build-jobs N        Parallel jobs for make (default: nproc)
  --profile NAME        Analyzer profile: minimal|standard|full|adropt (default: full)
  --skip-build          Skip the pre-batch build
  --keep-omnet-logs     Keep per-run opp_run stdout/stderr logs
  --no-archive          Delete the previous batch's results instead of moving
                        them to results_archive/<batchId>/ (the default)
  --no-analyze          Only run+export; do not analyze
  --analyze-only FILE   Only analyze a previously created manifest TSV
  --flora-analysis DIR  Path to the lora_analysis package (default: simulations/lora_analysis)
  -h, --help            Show this help

Environment:
  INET_ROOT             INET 4.4 checkout root (auto-detected by default)
  OMNETPP_ROOT          OMNeT++ installation root
  NUM_JOBS              Default for simulation and analysis jobs

Notes:
  - Scenario names may be: base, collision, capture, all.
  - Raw .ini file names/paths are still accepted.
  - If no scenarios or INIs are provided, defaults to:
      omnetpp-scenario-collision.ini omnetpp-scenario-capture.ini
    (if found in examples/)
  - Before a normal batch run, FLoRa is built once.
  - For each selected INI we:
      (a) move results/*.sca/*.vec/*.vci (and examples/results) aside into
          results_archive/<batchId>/, or delete them with --no-archive
      (b) run all run numbers implied by sweeps/repeat
      (c) export JSON into json_exports/json_<timestamp>_<iniStem>/
      (d) copy the INI into that JSON folder as scenario.ini
  - After all exports, analysis runs from json_exports/batch_<batchId>.tsv
USAGE
}

lower(){ tr '[:upper:]' '[:lower:]'; }

scenario_to_ini() {
  case "$(echo "$1" | lower)" in
    snr|snr-sweep|adropt-snr) echo "adropt_snr_sweep.ini";;
    adropt|paper|adropt-paper) echo "adropt_fec_min.ini";;
    adrttn|adr-ttn|ttn) echo "adrttn_paper.ini";;
    base) echo "omnetpp-scenario-base.ini";;
    collision) echo "omnetpp-scenario-collision.ini";;
    capture) echo "omnetpp-scenario-capture.ini";;
    base-adropt) echo "omnetpp-scenario-base-adropt.ini";;
    collision-adropt) echo "omnetpp-scenario-collision-adropt.ini";;
    capture-adropt) echo "omnetpp-scenario-capture-adropt.ini";;
    *) return 1;;
  esac
}

add_default_ini_if_present() {
  local ini="$1"
  [[ -f "$EXAMPLES_DIR/$ini" ]] && INIS+=("$ini")
}

add_ini_arg() {
  local arg="$1"
  local lowered
  lowered="$(echo "$arg" | lower)"

  if [[ "$lowered" == "all" ]]; then
    add_ini_arg "base"
    add_ini_arg "collision"
    add_ini_arg "capture"
    return
  fi

  local mapped=""
  if mapped="$(scenario_to_ini "$arg")"; then
    INIS+=("$mapped")
  else
    INIS+=("$arg")
  fi
}

# --- Sweep parsing + run labeling (for ns-3 like progress lines) ---
ini_get_repeat() {
  local ini_path="$1"
  local repeat
  repeat=$(flatten_ini "$ini_path" | grep -E "^\s*repeat\s*=" | head -1 | sed 's/.*=\s*//' | sed 's/\s*#.*//' | sed 's/\s*$//' || true)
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

# Resolve `include <file>` directives (paths relative to the including ini's
# directory) so the text-parsing helpers below (repeat=, ${var=...} itervars)
# see the FULL effective config. Without this, an ini that keeps its axes in a
# shared include (e.g. adropt_ned_chan_*.ini -> adropt_ned_channel_base.ini.inc)
# is counted as "1 run" and the sweep silently runs only run 0.
flatten_ini() {
  local ini_path="$1" depth="${2:-0}"
  if [[ "$depth" -ge 5 ]]; then cat "$ini_path"; return; fi
  local dir line inc
  dir="$(cd "$(dirname "$ini_path")" && pwd)"
  while IFS= read -r line; do
    if [[ "$line" =~ ^[[:space:]]*include[[:space:]]+([^[:space:]].*[^[:space:]]|[^[:space:]])[[:space:]]*$ ]]; then
      inc="${BASH_REMATCH[1]}"
      [[ "$inc" = /* ]] || inc="$dir/$inc"
      if [[ -f "$inc" ]]; then
        flatten_ini "$inc" $((depth + 1))
      else
        echo "$line"
      fi
    else
      echo "$line"
    fi
  done < "$ini_path"
}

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
  done < <(flatten_ini "$ini_path" | grep -oP '\$\{[A-Za-z_][A-Za-z0-9_]*=[^}]+\}' 2>/dev/null || true)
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
  if [[ -n "${chosen[ngw]:-}" ]]; then parts+=("GW=${chosen[ngw]}"); fi
  if [[ -n "${chosen[simHours]:-}" ]]; then parts+=("H=${chosen[simHours]}"); fi
  if [[ -n "${chosen[perMax]:-}" ]]; then parts+=("PER=${chosen[perMax]}"); fi
  if [[ -n "${chosen[fec]:-}" ]]; then parts+=("FEC=${chosen[fec]}"); fi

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
  repeat=$(flatten_ini "$ini_path" | grep -E "^\s*repeat\s*=" | head -1 | sed 's/.*=\s*//' | sed 's/\s*#.*//' | sed 's/\s*$//' || true)
  if [[ -z "$repeat" ]] || [[ "$repeat" == "0" ]]; then
    repeat=1
  fi

  local total="$repeat"
  parse_ini_sweep_vars "$ini_path"
  local var
  for var in "${SWEEP_VARS[@]}"; do
    total=$(( total * ${SWEEP_COUNTS[$var]:-1} ))
  done

  echo "$total"
}

deduce_analysis_scenario() {
  local stem
  stem=$(echo "$1" | lower)
  if [[ "$stem" == *"collision"* ]]; then
    echo "collision"
  elif [[ "$stem" == *"capture"* ]]; then
    echo "capture"
  elif [[ "$stem" == *"ned"* ]]; then
    # multi-ED scaling scenarios (adropt_ned_*) — must precede the adropt
    # branch since their stem also contains "adropt".
    echo "ned"
  elif [[ "$stem" == *"adropt"* ]]; then
    echo "adropt"
  elif [[ "$stem" == *"adrttn"* ]] || [[ "$stem" == *"adr_ttn"* ]] || [[ "$stem" == *"adr-ttn"* ]]; then
    echo "adrttn"
  else
    echo "base"
  fi
}

# Pick the right analysis profile for a scenario.
# If the user gave --profile explicitly, honour that; otherwise auto-detect
# (adropt/adrttn → "adropt" profile which skips vectors; everything else → "full").
deduce_default_profile() {
  local scenario="$1"
  local cli_profile="$2"
  local explicit="${3:-0}"

  if [[ "$explicit" == "1" ]]; then
    echo "$cli_profile"
    return
  fi

  case "$scenario" in
    adropt|adrttn|ned) echo "adropt";;
    *)                 echo "$cli_profile";;
  esac
}

clean_results() {
  # find-based, NOT `rm -f dir/*.sca`: once a results dir holds >20k files the
  # glob overflows ARG_MAX ("argument list too long") and the rm silently does
  # NOTHING, so results/ never gets cleaned and grows without bound (observed:
  # 131 GB / 20k+ files, which then also broke archiving during a long re-run).
  #
  # Default is to MOVE the previous batch's output into
  # results_archive/<batchId>/ rather than delete it. On the same filesystem
  # that is a rename, so it is instant and costs no extra space -- and it
  # removes the footgun this used to be: starting a new batch silently
  # destroyed results an in-flight comparison depended on. --no-archive
  # restores the old delete-everything behaviour.
  local d dest=""
  if [[ "${ARCHIVE_RESULTS:-1}" == "1" ]]; then
    dest="$(readlink -f "$SIM_DIR/results_archive")/${BATCH_ID:-$(date +%Y%m%d_%H%M%S)}"
  fi
  for d in "$RESULTS_DIR" "$ALT_RESULTS_DIR"; do
    [[ -d "$d" ]] || continue
    if [[ -n "$dest" ]]; then
      # only create the archive directory if there is something to put in it
      if find "$d" -maxdepth 1 -type f \
           \( -name '*.sca' -o -name '*.vec' -o -name '*.vci' \) \
           -print -quit | grep -q .; then
        mkdir -p "$dest"
        find "$d" -maxdepth 1 -type f \
          \( -name '*.sca' -o -name '*.vec' -o -name '*.vci' \) \
          -exec mv -t "$dest" {} + 2>/dev/null || true
      fi
    else
      find "$d" -maxdepth 1 -type f \
        \( -name '*.sca' -o -name '*.vec' -o -name '*.vci' \) -delete 2>/dev/null || true
    fi
  done
  if [[ -n "$dest" && -d "$dest" ]]; then
    echo "Archived previous results to: $dest  ($(find "$dest" -type f | wc -l) files)"
  fi
  return 0
}

# Derive a glob pattern from an INI's output-scalar-file line.
# Replaces ${...} iteration variables with * to produce a find-compatible glob.
# Example: "../results/${pathLossType}-n1-gw1-d${dist}m-sf${sf}-tp${tp}-adropt.sca"
#        → "*-n1-gw1-d*m-sf*-tp*-adropt.sca"
derive_export_pattern() {
  local ini_path="$1"
  local line
  line=$(grep -m1 -E '^\s*output-scalar-file\s*=' "$ini_path" || true)
  if [[ -z "$line" ]]; then
    echo ""
    return 1
  fi
  local path
  path=$(echo "$line" | sed -E 's/^[[:space:]]*output-scalar-file[[:space:]]*=[[:space:]]*//' | sed 's/[[:space:]]*$//')
  local base
  base=$(basename "$path")
  # Replace ${...} with *
  base=$(echo "$base" | sed -E 's/\$\{[^}]+\}/*/g')
  echo "$base"
}

build_flora() {
  local jobs="$1"
  local log_file="$2"

  echo "=== Building FLoRa ==="
  echo "Build jobs   : $jobs"
  echo "Build log    : $log_file"

  if ! (
    cd "$PROJ_ROOT"
    if [[ ! -f "src/Makefile" ]]; then
      echo "Generating src/Makefile..."
      cd src
      opp_makemake -f --deep -O out -s \
        -KINET4_4_PROJ="$INET_ROOT" \
        -DINET_IMPORT \
        -I. '-I$(INET4_4_PROJ)/src' \
        '-L$(INET4_4_PROJ)/src' '-lINET$(D)'
      cd ..
    fi
    make MODE=release -j"$jobs"
  ) >"$log_file" 2>&1; then
    echo "Error: FLoRa build failed. Last 80 log lines:" >&2
    tail -n 80 "$log_file" >&2 || true
    rm -f "$log_file"
    exit 1
  fi

  rm -f "$log_file"
  echo "Build complete."
  echo ""
}

run_one() {
  local run_num="$1"
  local ini_full="$2"
  local log_dir="$3"
  local total_runs="$4"
  local label="$5"
  local global_ordinal="${6:-$((run_num + 1))}"

  local ini_rel
  ini_rel=$(realpath --relative-to="$EXAMPLES_DIR" "$ini_full")

  # Always capture the run log to a temp file. On success it is discarded
  # (unless KEEP_OMNET_LOGS=1); on failure it is preserved under failed_runs/
  # so silent mid-sweep crashes stay diagnosable (runs 2331/2334-style losses).
  mkdir -p "$log_dir"
  local log_file="$log_dir/run_${run_num}.log"

  local ordinal="$global_ordinal"
  local percent=0
  if [[ "${total_runs:-0}" -gt 0 ]]; then
    percent=$(( (100 * ordinal) / total_runs ))
  fi

  local rc=1
  local attempt
  for attempt in 1 2; do
    set +e
    ( cd "$EXAMPLES_DIR" && \
      opp_run -u Cmdenv -c General \
        -r "$run_num" \
        -f "$ini_rel" \
        -n "$NED_PATH" \
        -l "$FLORA_SRC/flora" \
        -l "$INET_SRC/INET" \
        > "$log_file" 2>&1 )
    rc=$?
    set -e
    [[ $rc -eq 0 ]] && break
    # Failed: preserve this attempt's log, then retry once.
    mkdir -p "$EXAMPLES_DIR/../failed_runs"
    cp "$log_file" "$EXAMPLES_DIR/../failed_runs/run_${run_num}_attempt${attempt}.log" 2>/dev/null || true
  done

  local mark="✔"
  if [[ $rc -ne 0 ]]; then
    mark="✘ (rc=$rc, log: failed_runs/run_${run_num}_attempt2.log)"
  fi
  if [[ "${KEEP_OMNET_LOGS:-0}" != "1" ]]; then
    rm -f "$log_file"
  fi

  # ns-3 like status line
  printf "[%d/%d] %3d%% - %s %s
" "$ordinal" "$total_runs" "$percent" "$label" "$mark"

  return 0
}

export -f run_one

export EXAMPLES_DIR NED_PATH FLORA_SRC INET_SRC KEEP_OMNET_LOGS

export_json_for_run() {
  local json_dir="$1"
  local pattern="${2:-}"
  mkdir -p "$json_dir"
  RESULTS_DIR_OVERRIDE="$RESULTS_DIR" \
  ALT_RESULTS_DIR_OVERRIDE="$ALT_RESULTS_DIR" \
  OUTPUT_DIR="$json_dir" \
  EXPORT_PATTERN="$pattern" \
    bash "$EXPORTER" >/dev/null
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

  # the analysis of the scenario: phy (PHY, with the run's ini), snr (SNR sweep) or ned (multi-device)
  local cmd
  case "$scenario" in
    base|collision|capture) cmd=(phy --scenario "$scenario" --ini "$ini_in_dir") ;;
    ned) cmd=(ned) ;;
    *) cmd=(snr --scenario "$scenario") ;;
  esac
  PYTHONPATH="$parent_dir:${PYTHONPATH:-}" python3 -m lora_analysis "${cmd[@]}" --sim flora \
    --input "$json_dir" \
    --output "$out_dir" \
    --profile "$profile" \
    >/dev/null

  echo "ANALYZED|$json_dir"
}

export -f analyze_one

analyze_manifest() {
  local manifest="$1"
  local jobs="$2"
  local default_profile="$3"
  local flora_analysis_root="$4"
  local analysis_base="$5"

  if [[ ! -d "$flora_analysis_root" ]] || [[ ! -f "$flora_analysis_root/__init__.py" ]]; then
    echo "Error: lora_analysis not found at: $flora_analysis_root" >&2
    exit 2
  fi

  # Manifest cols: json_dir(1) scenario(2) ini(3) total(4) [profile(5)]
  # If 5th col is absent (old manifest), fall back to default_profile.
  local tmplist
  tmplist=$(mktemp)
  awk -F'\t' -v dp="$default_profile" '{
    p = (NF >= 5 && $5 != "") ? $5 : dp
    print $1 "\t" $2 "\t" p
  }' "$manifest" > "$tmplist"

  if command -v parallel >/dev/null 2>&1; then
    cat "$tmplist" | parallel --joblog "$(cron_joblog run_flora_batch_export_and_analyze_export)" -j "$jobs" --colsep '\t' \
      'analyze_one "{1}" "{2}" "{3}" "'"$flora_analysis_root"'" "'"$analysis_base"'"'
  else
    while IFS=$'\t' read -r jd sc pr; do
      analyze_one "$jd" "$sc" "$pr" "$flora_analysis_root" "$analysis_base"
    done < "$tmplist"
  fi
  rm -f "$tmplist"
}

loss_breakdown_one() {
  local json_dir="$1"
  local flora_analysis_root="$2"
  local analysis_base="$3"
  local debug="${4:-0}"

  local pb_script="$flora_analysis_root/phy/flora/packet_loss_breakdown.py"
  if [[ ! -f "$pb_script" ]]; then
    echo "LOSS_SKIPPED|missing packet_loss_breakdown.py|$json_dir"
    return 0
  fi

  local loss_out="$analysis_base/loss_breakdown/$(basename "$json_dir")"
  mkdir -p "$loss_out"

  local debug_arg=()
  if [[ "$debug" == "1" ]]; then
    debug_arg=(--debug)
  fi

  if PYTHONPATH="$(dirname "$flora_analysis_root"):${PYTHONPATH:-}" python3 -m lora_analysis pierderi --sim flora \
       "$json_dir" --out "$loss_out" "${debug_arg[@]}" >/dev/null; then
    echo "LOSS_ANALYZED|$json_dir"
  else
    echo "LOSS_FAILED|$json_dir"
    return 1
  fi
}

export -f loss_breakdown_one

loss_breakdown_manifest() {
  local manifest="$1"
  local jobs="$2"
  local flora_analysis_root="$3"
  local analysis_base="$4"
  local debug="${PACKET_LOSS_DEBUG:-0}"

  cut -f1 "$manifest" | \
    xargs -P "$jobs" -n 1 bash -c \
      "loss_breakdown_one \"\$1\" \"$flora_analysis_root\" \"$analysis_base\" \"$debug\"" _
}

# --- CLI parsing ---
SIM_JOBS="${SIM_JOBS:-${NUM_JOBS:-15}}"
ANALYSIS_JOBS="${ANALYSIS_JOBS:-${NUM_JOBS:-15}}"
BUILD_JOBS="${BUILD_JOBS:-$(nproc 2>/dev/null || echo 1)}"
PROFILE="full"
PROFILE_EXPLICIT=0
DO_ANALYZE=1
ANALYZE_ONLY=""
FLORA_ANALYSIS_DIR="$FLORA_ANALYSIS_DIR_DEFAULT"
SKIP_BUILD="${FLORA_SKIP_BUILD:-0}"
KEEP_OMNET_LOGS="${KEEP_OMNET_LOGS:-0}"

# Previous batches' .sca/.vec/.vci are moved aside rather than deleted; see
# clean_results(). Set to 0, or pass --no-archive, to delete them instead.
ARCHIVE_RESULTS=${ARCHIVE_RESULTS:-1}

ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -j|--jobs) SIM_JOBS="${2:-15}"; ANALYSIS_JOBS="${2:-15}"; BUILD_JOBS="${2:-$BUILD_JOBS}"; shift 2;;
    --sim-jobs) SIM_JOBS="${2:-15}"; shift 2;;
    --analysis-jobs) ANALYSIS_JOBS="${2:-15}"; shift 2;;
    --build-jobs) BUILD_JOBS="${2:-$BUILD_JOBS}"; shift 2;;
    --profile) PROFILE="${2:-full}"; PROFILE_EXPLICIT=1; shift 2;;
    --skip-build) SKIP_BUILD=1; shift;;
    --keep-omnet-logs) KEEP_OMNET_LOGS=1; shift;;
    --no-analyze) DO_ANALYZE=0; shift;;
    --no-archive) ARCHIVE_RESULTS=0; shift;;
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
  for arg in "${ARGS[@]}"; do
    add_ini_arg "$arg"
  done
else
  # defaults if present
  add_default_ini_if_present "omnetpp-scenario-collision.ini"
  add_default_ini_if_present "omnetpp-scenario-capture.ini"
fi

if [[ ${#INIS[@]} -eq 0 ]]; then
  echo "Error: no INIs provided and defaults not found in $EXAMPLES_DIR" >&2
  usage
  exit 2
fi

# --- Batch id / preflight ---
BATCH_ID="$(date +"%Y%m%d_%H%M%S")"

if [[ "$SKIP_BUILD" == "1" ]]; then
  echo "Skipping build (FLORA_SKIP_BUILD=1 or --skip-build)."
  echo ""
else
  BUILD_LOG="$(mktemp "${TMPDIR:-/tmp}/flora_build_${BATCH_ID}.XXXXXX.log")"
  build_flora "$BUILD_JOBS" "$BUILD_LOG"
fi

# --- Manifest ---
MANIFEST="$JSON_BASE/batch_${BATCH_ID}.tsv"
: > "$MANIFEST"

echo "SIM_DIR        : $SIM_DIR"
echo "RESULTS_DIR    : $RESULTS_DIR"
echo "JSON_BASE      : $JSON_BASE"
echo "ANALYSIS_BASE  : $ANALYSIS_BASE"
echo "INET_ROOT      : $INET_ROOT"
echo "Exporter       : $EXPORTER"
echo "build jobs     : $BUILD_JOBS"
echo "sim jobs       : $SIM_JOBS"
echo "analysis jobs  : $ANALYSIS_JOBS"
echo "keep logs      : $KEEP_OMNET_LOGS"
echo "profile        : $PROFILE ($(if [[ "$PROFILE_EXPLICIT" == "1" ]]; then echo "explicit"; else echo "auto-detect per scenario"; fi))"
echo "manifest       : $MANIFEST"
echo ""

# --- Prepare all scenarios ---
declare -a INI_FULLS=()
declare -a INI_STEMS=()
declare -a INI_SCENARIOS=()
declare -a INI_JSON_DIRS=()
declare -a INI_PATTERNS=()
declare -a INI_TOTAL_RUNS=()

GRAND_TOTAL=0

for ini in "${INIS[@]}"; do
  ini_full="$ini"
  if [[ ! -f "$ini_full" ]]; then
    ini_full="$EXAMPLES_DIR/$ini"
  fi
  [[ -f "$ini_full" ]] || { echo "Error: INI not found: $ini" >&2; exit 2; }

  stem="$(basename "$ini_full" .ini)"
  scenario="$(deduce_analysis_scenario "$stem")"
  total_runs="$(calc_total_runs_from_ini "$ini_full")"
  pattern="$(derive_export_pattern "$ini_full")"

  rand_suffix=$(printf '%04d' $((RANDOM % 10000)))
  run_id="$(date +"%Y%m%d_%H%M%S")_${stem}_${rand_suffix}"
  json_dir="$JSON_BASE/json_$run_id"
  mkdir -p "$json_dir"
  cp "$ini_full" "$json_dir/scenario.ini"

  INI_FULLS+=("$ini_full")
  INI_STEMS+=("$stem")
  INI_SCENARIOS+=("$scenario")
  INI_JSON_DIRS+=("$json_dir")
  INI_PATTERNS+=("$pattern")
  INI_TOTAL_RUNS+=("$total_runs")
  GRAND_TOTAL=$((GRAND_TOTAL + total_runs))

  auto_prof="$(deduce_default_profile "$scenario" "$PROFILE" "$PROFILE_EXPLICIT")"
  echo "  $stem: $total_runs runs (pattern: $pattern, profile: $auto_prof)"
done

echo "============================================================"
echo "Total runs across all scenarios: $GRAND_TOTAL"
echo "Parallel jobs: $SIM_JOBS"
echo "============================================================"
echo ""

# --- Clean results once, then run ALL scenarios in one parallel pool ---
clean_results

# Build merged job list
if [[ "$KEEP_OMNET_LOGS" == "1" ]]; then
  log_dir="$LOG_BASE/batch_${BATCH_ID}"
else
  log_dir="$(mktemp -d "${TMPDIR:-/tmp}/flora_batch_${BATCH_ID}.XXXXXX")"
fi
mkdir -p "$log_dir"

merged_job_list="$log_dir/jobs_merged.txt"
: > "$merged_job_list"

global_ord=0
for ((i=0; i<${#INI_FULLS[@]}; i++)); do
  ini_full="${INI_FULLS[$i]}"
  total_runs="${INI_TOTAL_RUNS[$i]}"

  repeat_runs="$(ini_get_repeat "$ini_full")"
  parse_ini_sweep_vars "$ini_full"

  for ((r=0; r<total_runs; r++)); do
    global_ord=$((global_ord + 1))
    label="$(label_for_run "$r" "$repeat_runs")"
    printf "%s\t%s\t%s\t%s\t%s\t%s\n" "$r" "$ini_full" "$log_dir" "$GRAND_TOTAL" "$label" "$global_ord" >> "$merged_job_list"
  done
done

start_ts=$(date +%s)
if command -v parallel >/dev/null 2>&1; then
  cat "$merged_job_list" | parallel --joblog "$(cron_joblog run_flora_batch_export_and_analyze)" -j "$SIM_JOBS" --silent --lb --colsep '	' 'run_one "{1}" "{2}" "{3}" "{4}" "{5}" "{6}"'
else
  while IFS=$'\t' read -r r ini_full_j log_dir_j total_runs_j label g_ord; do
    run_one "$r" "$ini_full_j" "$log_dir_j" "$total_runs_j" "$label" "$g_ord"
  done < "$merged_job_list"
fi
end_ts=$(date +%s)
echo ""
echo "Sim time (all scenarios): $((end_ts - start_ts))s"

if [[ "$KEEP_OMNET_LOGS" != "1" ]]; then
  rm -rf "$log_dir"
fi

# --- Export each scenario's results by pattern ---
for ((i=0; i<${#INI_FULLS[@]}; i++)); do
  json_dir="${INI_JSON_DIRS[$i]}"
  pattern="${INI_PATTERNS[$i]}"
  scenario="${INI_SCENARIOS[$i]}"
  ini_full="${INI_FULLS[$i]}"
  total_runs="${INI_TOTAL_RUNS[$i]}"

  echo "Exporting : ${INI_STEMS[$i]} (pattern: $pattern)"
  export_json_for_run "$json_dir" "$pattern"

  json_count=$(find "$json_dir" -maxdepth 1 -type f -name "*.json" 2>/dev/null | wc -l)
  echo "JSON files: $json_count"

  per_profile="$(deduce_default_profile "$scenario" "$PROFILE" "$PROFILE_EXPLICIT")"
  printf "%s\t%s\t%s\t%s\t%s\n" "$json_dir" "$scenario" "$ini_full" "$total_runs" "$per_profile" >> "$MANIFEST"
  echo "  → profile: $per_profile"
  echo ""
done

echo "============================================================"
echo "Batch exports complete. Manifest: $MANIFEST"

# --- Analyze after all exports (optional) ---
if [[ "$DO_ANALYZE" == "1" ]]; then
  echo "Starting analysis (parallel=$ANALYSIS_JOBS)..."
  analyze_manifest "$MANIFEST" "$ANALYSIS_JOBS" "$PROFILE" "$FLORA_ANALYSIS_DIR" "$ANALYSIS_BASE"
  echo "Starting packet loss breakdown (parallel=$ANALYSIS_JOBS)..."
  if ! loss_breakdown_manifest "$MANIFEST" "$ANALYSIS_JOBS" "$FLORA_ANALYSIS_DIR" "$ANALYSIS_BASE"; then
    echo "[WARNING] packet loss breakdown failed for one or more JSON folders."
  fi
  echo "Analysis complete. Outputs in: $ANALYSIS_BASE/"
else
  echo "Analysis skipped (--no-analyze)."
  echo "To analyze later:"
  echo "  $(basename "$0") --analyze-only $MANIFEST --analysis-jobs $ANALYSIS_JOBS --profile $PROFILE"
fi
