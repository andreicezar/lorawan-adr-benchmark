#!/usr/bin/env bash
# Export JSON for OMNeT++ results.
# Modes:
#   1) No args            => export ALL .sca/.vec found recursively
#   2) <path/to/file.ini> => export results for that INI (auto-detect from results dir)
#   3) <prefix>           => export ONLY newest .sca/.vec for that prefix
#
# Environment:
#   OUTPUT_DIR  (optional)  Target directory for JSON files.
#                           Default: "$SIM_DIR/json_exports"
set -euo pipefail

# --- locations ---
SIM_DIR="$(cd "$(dirname "$0")" && pwd)"       # .../flora/simulations
RESULTS_DIR="$(readlink -f "$SIM_DIR/results")"   # in ~/dev e o legatura spre ~/dev/rezultate/; readlink -f da calea reala (find nu intra intr-o legatura data ca punct de plecare)
if [[ -n "${RESULTS_DIR_OVERRIDE:-}" ]]; then RESULTS_DIR="${RESULTS_DIR_OVERRIDE}"; fi
ALT_RESULTS_DIR="$SIM_DIR/examples/results"
if [[ -n "${ALT_RESULTS_DIR_OVERRIDE:-}" ]]; then ALT_RESULTS_DIR="${ALT_RESULTS_DIR_OVERRIDE}"; fi
OUTPUT_DIR="${OUTPUT_DIR:-$(readlink -f "$SIM_DIR/json_exports")}"
mkdir -p "$OUTPUT_DIR"
EXPORT_JOBS="${EXPORT_JOBS:-$(nproc 2>/dev/null || echo 4)}"

echo "=== JSON Export ==="
echo "SIM_DIR     : $SIM_DIR"
echo "RESULTS_DIR : $RESULTS_DIR"
echo "ALT_RESULTS : $ALT_RESULTS_DIR"
echo "OUTPUT_DIR  : $OUTPUT_DIR"
echo ""

command -v opp_scavetool >/dev/null 2>&1 || { echo "❌ opp_scavetool not in PATH"; exit 1; }

# -------- helpers --------

# Try to extract a static prefix from INI file (handles variable patterns)
detect_result_prefix_from_ini() {
  local ini="$1" line path base
  [[ -f "$ini" ]] || { echo ""; return 1; }

  # Prefer vector, else scalar
  line="$(grep -m1 -E '^[[:space:]]*output-vector-file[[:space:]]*=' "$ini" || true)"
  if [[ -z "$line" ]]; then
    line="$(grep -m1 -E '^[[:space:]]*output-scalar-file[[:space:]]*=' "$ini" || true)"
  fi
  [[ -z "$line" ]] && { echo ""; return 1; }

  # Strip key, quotes, trailing spaces; normalize slashes
  path="$(echo "$line" | sed -E \
          -e 's/^[[:space:]]*output-(vector|scalar)-file[[:space:]]*=[[:space:]]*//' \
          -e 's/[[:space:]]*$//' \
          -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")"
  path="${path//\\//}"

  # File basename without extension
  base="$(basename "$path")"
  base="${base%.vec}"
  base="${base%.sca}"

  # If the base contains ${...} variables, we can't use it as a direct prefix
  # Return empty to trigger fallback to "export all recent"
  if [[ "$base" == *'${'* ]]; then
    echo ""
    return 1
  fi

  # Cut at the first "-s${" (drop runnumber var and suffixes)
  if [[ "$base" == *"-s\${"* ]]; then
    base="${base%%-s\$\{*}"
  fi
  # Or explicit numeric "-s42"
  if [[ "$base" =~ ^(.+)-s[0-9]+.*$ ]]; then
    base="${BASH_REMATCH[1]}"
  fi

  echo "$base"
}

# Find all result files modified in the last N minutes (default: 60)
find_recent_results() {
  local root="$1"
  local minutes="${2:-60}"
  [[ -d "$root" ]] || return 0
  find "$root" -type f \( -iname '*.sca' -o -iname '*.vec' \) -mmin -"$minutes" 2>/dev/null
}

latest_result_base_in_root() {
  local prefix="$1" ext="$2" root="$3" newest=""
  [[ -d "$root" ]] || { echo ""; return 0; }
  newest=$(find "$root" -type f -name "${prefix}-s*.${ext}" -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -1 | awk '{sub(/^[0-9.]+ /,"");print}' || true)
  [[ -z "$newest" ]] && newest=$(find "$root" -type f -name "${prefix}.${ext}"     -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -1 | awk '{sub(/^[0-9.]+ /,"");print}' || true)
  [[ -z "$newest" ]] && newest=$(find "$root" -type f -name "${prefix}*.${ext}"    -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -1 | awk '{sub(/^[0-9.]+ /,"");print}' || true)
  [[ -n "$newest" ]] && { newest="${newest%.*}"; echo "$newest"; } || echo ""
}

latest_result_base_any() {
  local prefix="$1" ext="$2" base=""
  base="$(latest_result_base_in_root "$prefix" "$ext" "$RESULTS_DIR")"
  [[ -z "$base" ]] && base="$(latest_result_base_in_root "$prefix" "$ext" "$ALT_RESULTS_DIR")"
  echo "$base"
}

export_one() {
  local src="$1" filter="$2" out="$3" label="$4"
  [[ -f "$src" ]] || { echo "  .. $label: missing"; return; }
  if opp_scavetool export -F JSON -o "$out" -f "$filter" "$src"; then
    local sz="$(ls -lh "$out" | awk '{print $5}')"
    echo "  .. $label → $(basename "$out") ($sz)"
  else
    echo "  .. $label: export failed"
  fi
}

export_for_basepath() {
  local base="$1"
  local dir="$(dirname "$base")"
  local name="$(basename "$base")"
  local SCA=""
  local VEC=""
  for ext in sca SCA; do [[ -f "$dir/$name.$ext" ]] && { SCA="$dir/$name.$ext"; break; }; done
  for ext in vec VEC; do [[ -f "$dir/$name.$ext" ]] && { VEC="$dir/$name.$ext"; break; }; done
  local OUT="$OUTPUT_DIR/$name"
  echo "→ Export: $name"
  [[ -n "$SCA" ]] && export_one "$SCA" 'type =~ scalar'     "${OUT}_scalars.json"     "scalars"
  [[ -n "$SCA" ]] && export_one "$SCA" 'type =~ parameter'  "${OUT}_parameters.json"  "parameters"
  [[ -n "$SCA" ]] && export_one "$SCA" 'type =~ histogram'  "${OUT}_histograms.json"  "histograms"
  [[ -n "$VEC" ]] && export_one "$VEC" 'type =~ vector AND module =~ "**.app[*]" AND NOT name =~ "trace_*"' "${OUT}_app_vectors.json" "app vectors"
  # ADD THESE LINES for trace vectors:
  [[ -n "$VEC" ]] && export_one "$VEC" 'type =~ vector AND name =~ "trace_*"' "${OUT}_trace_vectors.json" "trace vectors"
  echo ""
}

export -f export_one export_for_basepath
export OUTPUT_DIR

# Run export_for_basepath for many basepaths in parallel.
# Reads NUL-separated basepaths on stdin.
export_basepaths_parallel() {
  xargs -0 -r -P "$EXPORT_JOBS" -n 1 bash -c 'export_for_basepath "$1"' _
}

export_all_recursive() {
  local root="$1"
  local pattern="${2:-}"
  [[ -d "$root" ]] || return 0
  declare -A SEEN=()
  if [[ -n "$pattern" ]]; then
    while IFS= read -r -d '' f; do
      SEEN["${f%.*}"]=1
    done < <(find "$root" -type f -name "$pattern" -print0 2>/dev/null)
  else
    while IFS= read -r -d '' f; do
      SEEN["${f%.*}"]=1
    done < <(find "$root" -type f \( -iname '*.sca' -o -iname '*.vec' \) -print0 2>/dev/null)
  fi
  [[ ${#SEEN[@]} -eq 0 ]] && return 0
  echo "Exporting ${#SEEN[@]} result set(s) with $EXPORT_JOBS parallel jobs"
  printf '%s\0' "${!SEEN[@]}" | export_basepaths_parallel
}

# Export only recent results (modified in last N minutes)
export_recent() {
  local minutes="${1:-60}"
  echo "Mode: export RECENT results (modified in last ${minutes} minutes)"
  
  declare -A SEEN=()
  
  for root in "$RESULTS_DIR" "$ALT_RESULTS_DIR"; do
    [[ -d "$root" ]] || continue
    while IFS= read -r f; do
      [[ -n "$f" ]] && SEEN["${f%.*}"]=1
    done < <(find_recent_results "$root" "$minutes")
  done
  
  if [[ ${#SEEN[@]} -eq 0 ]]; then
    echo "⚠ No recent result files found (last ${minutes} min)"
    echo "  Falling back to export ALL..."
    export_all_recursive "$RESULTS_DIR"
    export_all_recursive "$ALT_RESULTS_DIR"
  else
    echo "Found ${#SEEN[@]} recent result set(s) (exporting with $EXPORT_JOBS parallel jobs)"
    printf '%s\0' "${!SEEN[@]}" | export_basepaths_parallel
  fi
  
  echo "✅ done."
}

# -------- modes --------
ARG="${1:-}"

# Mode 1: No args - export ALL recursively (optionally filtered by EXPORT_PATTERN)
if [[ -z "$ARG" ]]; then
  if [[ -n "${EXPORT_PATTERN:-}" ]]; then
    echo "Mode: export ALL matching pattern '$EXPORT_PATTERN'"
  else
    echo "Mode: export ALL (recursive)"
  fi
  export_all_recursive "$RESULTS_DIR" "${EXPORT_PATTERN:-}"
  export_all_recursive "$ALT_RESULTS_DIR" "${EXPORT_PATTERN:-}"
  echo "✅ done."
  exit 0
fi

# Mode 2: INI file provided
if [[ -f "$ARG" && "$ARG" == *.ini ]]; then
  prefix="$(detect_result_prefix_from_ini "$ARG")"
  
  # If prefix contains variables or is empty, fall back to recent exports
  if [[ -z "$prefix" ]]; then
    echo "INI file contains variable patterns - exporting recent results instead"
    export_recent 60
    exit 0
  fi
  
  base="$(latest_result_base_any "$prefix" sca)"
  [[ -z "$base" ]] && base="$(latest_result_base_any "$prefix" vec)"
  
  if [[ -z "$base" ]]; then
    echo "⚠ No results found for prefix '$prefix' - exporting recent results instead"
    export_recent 60
    exit 0
  fi
  
  echo "Mode: INI → prefix '$prefix' → base '$(basename "$base")'"
  export_for_basepath "$base"
  echo "✅ done."
  exit 0
fi

# Mode 3: Direct prefix
prefix="$ARG"
base="$(latest_result_base_any "$prefix" sca)"
[[ -z "$base" ]] && base="$(latest_result_base_any "$prefix" vec)"
[[ -z "$base" ]] && { echo "❌ no results for prefix '$prefix'"; exit 1; }
echo "Mode: prefix '$prefix' → base '$(basename "$base")'"
export_for_basepath "$base"
echo "✅ done."
