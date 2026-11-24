#!/usr/bin/env bash
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
# =============================================================================
# HELD-OUT VALIDATION — ns-3 counterpart of FLoRa's adropt_holdout_*.ini.
#
# PURPOSE: the fix parameters (eta=2, NbTrans floor t=0.05, TP guard r=0.3)
# were all selected by sweeping on dense1k and reported on dense1k. This run
# applies them FROZEN to a topology they were never tuned on:
#   dense1k : 1000 EDs, 1 km disc, seed 20260705, median link ~700 m
#   holdout :  500 EDs, 2 km disc, seed 20260721, median link 1415 m
#
# *** DO NOT SWEEP ANY FIX PARAMETER HERE. *** Run once, report once.
#
# Everything else matches dense1k (SF7/TP2 start, Rayleigh + shadowing 3.57,
# 200 pkts @ 300 s, 1 GW). FEC is an axis so both headline claims are tested.
#
# 5 arms x fec{false,true} x 3 reps = 30 runs.
#
# 2026-09-24: bratul `pow` (control de putere FARA garda, r = 1,0 = garda
# oprita) e treapta dintre nbeta si all. Nu e o valoare noua a unui parametru
# de corectie, deci regula de mai sus ramane respectata. Rularea din nou a
# celorlalte patru brate e pentru coloanele de energie: aceleasi seminte,
# deci livrarea trebuie sa iasa identica cu run_holdout_20260723_013222.
#
# DRY_RUN=1 listeaza rularile si iese fara sa ruleze nimic.
# ARMS_ONLY="a,b" ruleaza doar bratele numite. RUN_TAG=x -> run_holdout_x_<data>.
# ED_CONFIG_LOG=1 scrie in <run>/edcfg/ fiecare schimbare de putere/rata pe
# dispozitiv, cu sursa ei (comanda de la server sau mecanismul ADR din dispozitiv).
# FALLBACK_KEEP_TP=1: plasa ADRopt pastreaza puterea curenta (--adrFallbackKeepTxPower).
# EXTRA_ARGS="..." se adauga la fiecare rulare (de ex. propagarea FLoRa); implicit gol.
# FEC_MODES="false" sau "true" ruleaza un singur regim (implicit ambele).
# 2026-10-01 (P3): bratele eta8 si eta8_t0.05 (ARMS_EXTRA) se ruleaza numai cand sunt numite
# in ARMS_ONLY; fara ARMS_ONLY raman cele 5 brate de mai jos. Folosit de run_holdout_nou.sh.
# =============================================================================
TOPOLOGY_FILE=${TOPOLOGY_FILE:-/home/andrei/dev/scripturi/ned_topology/holdout_topology.csv}
SIM_TIME=${SIM_TIME:-65000}
REPEAT=${REPEAT:-3}
NUM_JOBS=${NUM_JOBS:-3}
read -ra FEC_MODES <<< "${FEC_MODES:-false true}"

if [[ ! -f "${TOPOLOGY_FILE}" ]]; then
  echo "Error: topology not found: ${TOPOLOGY_FILE}" >&2
  echo "Generate: python3 ~/dev/scripturi/ned_topology/gen_spread_topology.py --prefix holdout --n-ed 500 --r-disc 2000 --r-gw 2000 --seed 20260721" >&2
  exit 1
fi

RESULTS_DIR="${RESULTS_DIR:-results}"
RUN_DIR="${RESULTS_DIR}/run_holdout${RUN_TAG:+_${RUN_TAG}}_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

# label|adrType|eta|optTp|perRatio|nbFloor[|dcBudget_s]   (FROZEN — do not sweep)
declare -a ARMS=(
  "stock|ns3::AdrOptComponent|0|false|1.0|1.0"
  "adrttn|ns3::AdrComponent|0|false|1.0|1.0"
  "nbeta|ns3::AdrOptComponent|2|false|1.0|0.05"
  "pow|ns3::AdrOptComponent|2|true|1.0|0.05"
  "all|ns3::AdrOptComponent|2|true|0.3|0.05"
)
# P3 (cadenta noua): eta = 8 ales in P1 pe celula densa, aplicat INGHETAT; numai prin ARMS_ONLY
declare -a ARMS_EXTRA=(
  "eta8|ns3::AdrOptComponent|8|false|1.0|1.0"
  "eta8_t0.05|ns3::AdrOptComponent|8|false|1.0|0.05"
  # P5 (2026-10-02): limita ciclului de 1% in cautare (--adrDutyCycleBudget, 1% x 300 s = 3 s)
  "stock_dc|ns3::AdrOptComponent|0|false|1.0|1.0|3"
  "eta8_dc|ns3::AdrOptComponent|8|false|1.0|1.0|3"
  "eta8_t0.05_dc|ns3::AdrOptComponent|8|false|1.0|0.05|3"
  # 2026-10-05: controlul de putere peste eta 8 + t 0,05 cu limita, fara garda si cu garda r = 0,3;
  # regula de putere a articolului vine din run_holdout_nou.sh SET=putere (--adrTxPowerPaperRule)
  "eta8_t0.05_pow_dc|ns3::AdrOptComponent|8|true|1.0|0.05|3"
  "eta8_t0.05_powguard_dc|ns3::AdrOptComponent|8|true|0.3|0.05|3"
)

if [[ -n "${ARMS_ONLY:-}" ]]; then
  IFS=',' read -r -a _want <<< "${ARMS_ONLY//[[:space:]]/}"
  declare -a _sel=()
  for _w in "${_want[@]}"; do
    _hit=0
    for _a in "${ARMS[@]}" "${ARMS_EXTRA[@]}"; do
      if [[ "${_a%%|*}" == "$_w" ]]; then _sel+=("$_a"); _hit=1; break; fi
    done
    if (( _hit == 0 )); then
      echo "Error: ARMS_ONLY contine bratul necunoscut '$_w'" >&2
      rmdir "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}" 2>/dev/null
      exit 1
    fi
  done
  ARMS=("${_sel[@]}")
fi
[[ "${ED_CONFIG_LOG:-0}" == "1" ]] && mkdir -p "${RUN_DIR}/edcfg"

if [[ "${DRY_RUN:-0}" == "1" ]]; then
  echo "DRY_RUN=1 — nu se ruleaza nimic. Brate care S-AR rula:"
  printf '  %-14s %-18s %-5s %-6s %-5s %-5s %-4s %s\n' LABEL ADRTYPE ETA OPT_TP R T DC FEC
  for _a in "${ARMS[@]}"; do
    IFS='|' read -r _l _t _e _o _r _n _d <<< "$_a"
    printf '  %-14s %-18s %-5s %-6s %-5s %-5s %-4s %s\n' \
      "$_l" "${_t#ns3::}" "$_e" "$_o" "$_r" "$_n" "${_d:--}" "${FEC_MODES[*]}"
  done
  echo "Total: $(( ${#ARMS[@]} * ${#FEC_MODES[@]} * REPEAT )) rulari, simTime=${SIM_TIME}s, NUM_JOBS=${NUM_JOBS}"
  echo "Jurnal de configuratie: ${ED_CONFIG_LOG:-0}   Plasa cu putere constanta: ${FALLBACK_KEEP_TP:-0}"
  echo "Argumente in plus: ${EXTRA_ARGS:-(niciunul)}"
  rmdir "${RUN_DIR}/edcfg" "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}" 2>/dev/null
  exit 0
fi

if [[ "${SKIP_BUILD:-0}" != "1" ]]; then
  ./ns3 build adropt >/dev/null || { echo "build failed" >&2; exit 1; }
fi
NS3_BINARY=$(find build/scratch/adropt -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -n "${NS3_BINARY}" ]] || { echo "binary not found" >&2; exit 1; }
echo "Using binary: ${NS3_BINARY}"
TOTAL=$(( ${#ARMS[@]} * ${#FEC_MODES[@]} * REPEAT ))
echo "Total runs: ${TOTAL}   Results: ${RUN_DIR}"

run_single() {
  local label="$1" adrType="$2" eta="$3" optTp="$4" perRatio="$5" nbFloor="$6"
  local fec="$7" rep="$8" counter="$9" total="${10}" dcBudget="${11:-}"
  local out="${RUN_DIR}/summaries/${label}_fec${fec}_rep${rep}.csv"
  local log="${RUN_DIR}/logs/${label}_fec${fec}_rep${rep}.log"
  local cfg=()
  if [[ "${ED_CONFIG_LOG:-0}" == "1" ]]; then
    cfg=(--edConfigLogFile="${RUN_DIR}/edcfg/${label}_fec${fec}_rep${rep}.csv")
  fi
  [[ "${FALLBACK_KEEP_TP:-0}" == "1" ]] && cfg+=(--adrFallbackKeepTxPower=true)
  [[ -n "$dcBudget" ]] && cfg+=(--adrDutyCycleBudget="$dcBudget")
  if [[ -n "${EXTRA_ARGS:-}" ]]; then
    local _ea=()
    read -r -a _ea <<< "${EXTRA_ARGS}"
    cfg+=("${_ea[@]}")
  fi
  if "${NS3_BINARY}" \
      --topologyFile=${TOPOLOGY_FILE} --nDevices=500 --nGateways=1 \
      --simTime=${SIM_TIME} --pktInterval=300 --pktSize=15 \
      --initialSF=7 --initialTP=2 \
      --fadingModel=rayleigh --shadowingSigmaDb=3.57 \
      --adrMarginEta=${eta} --optimizeTxPower=${optTp} \
      --adrTxPowerPerRatio=${perRatio} --adrNbTransFloorPer=${nbFloor} \
      --historyRange=20 --deviceMargin=15 \
      --adrType=${adrType} --fec=${fec} \
      --fecWindow=128 --fecRedundancy=2 \
      --outputFile=${out} --rngRun=$((rep + 1)) "${cfg[@]}" > "${log}" 2>&1; then
    echo "[${counter}/${total}] SUCCESS  ${label}  fec=${fec}  rep${rep}"
  else
    echo "[${counter}/${total}] FAILED   ${label}  fec=${fec}  rep${rep}  (see ${log})"
  fi
}
export -f run_single
export NS3_BINARY TOPOLOGY_FILE SIM_TIME RUN_DIR ED_CONFIG_LOG FALLBACK_KEEP_TP EXTRA_ARGS

JOBLIST=$(mktemp); counter=0
for arm in "${ARMS[@]}"; do
  IFS='|' read -r label adrType eta optTp perRatio nbFloor dcBudget <<< "${arm}"
  for fec in "${FEC_MODES[@]}"; do
    for ((r = 0; r < REPEAT; r++)); do
      counter=$((counter + 1))
      printf "run_single %q %q %s %s %s %s %s %d %d %d %q\n" \
        "${label}" "${adrType}" "${eta}" "${optTp}" "${perRatio}" "${nbFloor}" \
        "${fec}" "${r}" "${counter}" "${TOTAL}" "${dcBudget}" >> "${JOBLIST}"
    done
  done
done
CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
parallel --joblog "$(cron_joblog run_holdout)" -j "${NUM_JOBS}" --no-notice < "${JOBLIST}"
rm -f "${JOBLIST}"
echo "Done: ${RUN_DIR}/summaries/"
