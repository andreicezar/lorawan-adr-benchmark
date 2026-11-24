#!/usr/bin/env bash
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
# =============================================================================
# DENSE URBAN CELL — ns-3 counterpart of FLoRa's adropt_dense1k*.ini family.
# 1000 EDs at random-but-frozen positions in a 1 km disc (seed 20260705),
# 1 GW at centre. Frozen positions come from ~/dev/scripturi/ned_topology/gen_spread_topology.py
# --prefix dense1k, IDENTICAL to FLoRa (dense1k_eds/gws.ini.inc + this CSV).
# SF7/TP2 start (under-provisioned). Rayleigh + log-normal shadowing σ=3.57
# (realistic urban).
#
# Arms (matches FLoRa dense1k eight-way + nbfloor sweep):
#   1. stock adropt              — adropt, eta=0, no power control
#   2. adrttn                    — AdrComponent (blunt max-SNR baseline)
#   3. adropt_eta2               — adropt, eta=2, no power control (§9)
#   4. adropt_pow                — adropt, eta=0, +optimizeTxPower
#   5. adropt_eta2pow            — adropt, eta=2, +optimizeTxPower
#   6. adropt_powguard r∈{0.3,0.5,0.7} — adropt, eta=0, +optimizeTxPower + guard (§8 fix A)
#   7. adropt_nbfloor t∈{0.05,0.10,0.20} — adropt, eta=0, no power, +NbTrans>=2 floor (fix B)
#   8. adropt_nbeta — combined algorithmic: eta=2 + nbfloor t=0.05, no power
#   9. adropt_all   — everything: eta=2 + nbfloor t=0.05 + power + guard r=0.3
#  10. adropt_nbeta_nofec / adrttn_nofec — real-world config: FEC OFF,
#      NbTrans is the only recovery mechanism (perMax auto-drops to 0.01)
#  11. lantul de atribuire complet (cu si fara codare) si baleiajul PERmax
#      fara codare — vezi comentariile de la brate. Campania de energie.
#
# 3 reps per arm × 15 arms = 45 runs. All packet counts, intervals, channel
# parameters match FLoRa's dense1k arms byte-for-byte where possible.
# Note: ns-3 does not have the FLoRa downlink-starvation bug (§7 caveat 6),
# so results are expected to differ from FLoRa on the same topology.
#
# Env overrides:
#   REPEAT (default 3), NUM_JOBS (default nproc), SKIP_BUILD=1
#   RUN_TAG (appends to results dir name)
#   FALLBACK_KEEP_TP=1  plasa ADRopt pastreaza puterea curenta (--adrFallbackKeepTxPower)
#   ED_CONFIG_LOG=1     jurnal de putere/rata pe dispozitiv in <run>/edcfg/
#   N_DEVICES (implicit 1000) celula redusa: primele N dispozitive din topologia
#                       inghetata (esantion aleator prin constructie); decalajul
#                       pornirilor se adapteaza singur in adropt.cc (300 s / N).
#   EXTRA_ARGS="..."    argumente adaugate la fiecare rulare, de ex. cadenta de
#                       pana la 2026-09-28: "--adrDecisionPeriod=1 --adrTtnCadence=false"
#   RESULTS_DIR         implicit results; pentru celula redusa foloseste alt folder,
#                       altfel python3 -m lora_analysis celula o ia drept "ultima rulare"
# =============================================================================
TOPOLOGY_FILE=${TOPOLOGY_FILE:-/home/andrei/dev/scripturi/ned_topology/dense1k_topology.csv}
if [[ ! -f "${TOPOLOGY_FILE}" ]]; then
  echo "Error: topology file not found: ${TOPOLOGY_FILE}" >&2
  echo "Generate it: python3 ~/dev/scripturi/ned_topology/gen_spread_topology.py --prefix dense1k --n-ed 1000 --r-disc 1000" >&2
  exit 1
fi

N_DEVICES=${N_DEVICES:-1000}
N_GATEWAYS=1
SIM_TIME=${SIM_TIME:-65000}          # matches FLoRa sim-time-limit (200 pkts × 300s + buffer)
INITIAL_SF=${INITIAL_SF:-7}
INITIAL_TP=${INITIAL_TP:-2}
PKT_INTERVAL=${PKT_INTERVAL:-300}
PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
SHADOWING_SIGMA=${SHADOWING_SIGMA:-3.57}
HISTORY_RANGE=${HISTORY_RANGE:-20}
DEVICE_MARGIN=${DEVICE_MARGIN:-15}
FEC_WINDOW=${FEC_WINDOW:-128}
FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
REPEAT=${REPEAT:-3}
RUN_TAG=${RUN_TAG:-}
# 1000-ED sims are memory-heavy (~3 GB each). Cap parallelism to avoid OOM.
# 12 GB WSL → 3 safe; override with NUM_JOBS env if you have more RAM.
NP=$(nproc 2>/dev/null || echo 8); NUM_JOBS=${NUM_JOBS:-3}
if (( NUM_JOBS > NP )); then NUM_JOBS=$NP; fi

RESULTS_DIR="${RESULTS_DIR:-results}"
RUN_DIR="${RESULTS_DIR}/run_dense1k${RUN_TAG:+_${RUN_TAG}}_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

# Arms: label|adrType|adrMarginEta|optimizeTxPower|adrTxPowerPerRatio|adrNbTransFloorPer|fec
#       [|adrTxPowerStepDbm|fecWindow|perMax]   (campuri optionale; gol = valoarea implicita)
declare -a ARMS=(
  "adropt|ns3::AdrOptComponent|0|false|1.0|1.0|true"
  "adrttn|ns3::AdrComponent|0|false|1.0|1.0|true"
  "adropt_eta2|ns3::AdrOptComponent|2|false|1.0|1.0|true"
  "adropt_pow|ns3::AdrOptComponent|0|true|1.0|1.0|true"
  "adropt_eta2pow|ns3::AdrOptComponent|2|true|1.0|1.0|true"
  "adropt_powguard_r0.3|ns3::AdrOptComponent|0|true|0.3|1.0|true"
  "adropt_powguard_r0.5|ns3::AdrOptComponent|0|true|0.5|1.0|true"
  "adropt_powguard_r0.7|ns3::AdrOptComponent|0|true|0.7|1.0|true"
  "adropt_nbfloor_t0.05|ns3::AdrOptComponent|0|false|1.0|0.05|true"
  "adropt_nbfloor_t0.10|ns3::AdrOptComponent|0|false|1.0|0.10|true"
  "adropt_nbfloor_t0.20|ns3::AdrOptComponent|0|false|1.0|0.20|true"
  # Combined-fix arms (best isolated values for each knob)
  "adropt_nbeta|ns3::AdrOptComponent|2|false|1.0|0.05|true"
  "adropt_all|ns3::AdrOptComponent|2|true|0.3|0.05|true"
  # No-FEC arms (real-world config — no inter-packet FEC in production;
  # perMax auto-selects the no-FEC target 0.01 in adropt.cc)
  "adropt_nbeta_nofec|ns3::AdrOptComponent|2|false|1.0|0.05|false"
  "adrttn_nofec|ns3::AdrComponent|0|false|1.0|1.0|false"
  # --- prag la optimul masurat (campania run_fec_t_sweep) --------------------
  # p_masurat = k/(R+k); la R = 20 orice t in [0,4872 ; 0,5000) selecteaza
  # k = 20, adica p = 0,5 — pragul de la care redundanta se amortizeaza.
  # Aceleasi brate ca mai sus, singura diferenta fiind t: 0,05 -> 0,49.
  "adropt_nbfloor_t0.49|ns3::AdrOptComponent|0|false|1.0|0.49|true"
  "adropt_nbeta_t0.49|ns3::AdrOptComponent|2|false|1.0|0.49|true"
  "adropt_all_t0.49|ns3::AdrOptComponent|2|true|0.3|0.49|true"
  # Fara FEC tinta este 0,01, alt regim: maturarea NU stabileste 0,5 acolo.
  # Bratul exista ca sa poata fi masurat, nu ca o confirmare asteptata.
  "adropt_nbeta_nofec_t0.49|ns3::AdrOptComponent|2|false|1.0|0.49|false"
  # --- eta CU codare ---------------------------------------------------------
  # Baleiajul existent (run_nofec_sweep_20260827_113103) e numai fara codare,
  # unde PERmax = 0,01. Cu codare tinta e 0,3, deci eroarea de regim difera si
  # marginea de stabilitate D4 se deplaseaza. eta = 0 si 2 exista deja
  # (adropt, adropt_eta2), deci se ruleaza doar restul.
  "adropt_eta0.5|ns3::AdrOptComponent|0.5|false|1.0|1.0|true"
  "adropt_eta1|ns3::AdrOptComponent|1|false|1.0|1.0|true"
  "adropt_eta4|ns3::AdrOptComponent|4|false|1.0|1.0|true"
  "adropt_eta8|ns3::AdrOptComponent|8|false|1.0|1.0|true"
  "adropt_eta16|ns3::AdrOptComponent|16|false|1.0|1.0|true"
  # --- eta cu cadenta noua (2026-10-01) ------------------------------------
  # Cu o decizie la 20 de cadre marja se integreaza de ~20 de ori mai rar, deci
  # eta = 2 aproape nu mai actioneaza; baleiajul urca spre 32, cu si fara codare.
  "adropt_eta32|ns3::AdrOptComponent|32|false|1.0|1.0|true"
  "adropt_eta8_nofec|ns3::AdrOptComponent|8|false|1.0|1.0|false"
  "adropt_eta16_nofec|ns3::AdrOptComponent|16|false|1.0|1.0|false"
  "adropt_eta32_nofec|ns3::AdrOptComponent|32|false|1.0|1.0|false"
  # --- bratele finale (P2): eta = 8 ales din baleiaj, cu si fara pragul t = 0,05 ---
  "adropt_eta8_t0.05|ns3::AdrOptComponent|8|false|1.0|0.05|true"
  "adropt_eta8_t0.05_nofec|ns3::AdrOptComponent|8|false|1.0|0.05|false"
  # --- ADRopt + marja + prag + putere cu garda (2026-10-05), pentru frontiera energiei ---
  # Ca adropt_eta8_t0.05, plus control de putere cu garda r = 0,3 (ca adropt_all, cu eta 8).
  # Se ruleaza cu --adrTxPowerPaperRule=true (run_dense1k_redus.sh, MOD=ue).
  "adropt_eta8_t0.05_powguard|ns3::AdrOptComponent|8|true|0.3|0.05|true"
  # Acelasi brat fara garda (r = 1): cu t = 0,05 < r · PERmax = 0,09 garda e inerta, deci cele
  # doua trebuie sa iasa identice bit cu bit (verificare, 2026-10-05).
  "adropt_eta8_t0.05_pow|ns3::AdrOptComponent|8|true|1.0|0.05|true"
  # --- pasul de putere, pentru D3 --------------------------------------------
  # r = 10^(-DTP/10) prezice 0,398 la 4 dB in loc de 0,631 la 2. Bratele de mai
  # jos pun pasul la 4 si baleiaza r in jurul valorii prezise; perechea la 2 dB
  # exista deja (adropt_powguard_r0.3/0.5/0.7).
  "adropt_tp4_r0.3|ns3::AdrOptComponent|0|true|0.3|1.0|true|4.0"
  "adropt_tp4_r0.4|ns3::AdrOptComponent|0|true|0.4|1.0|true|4.0"
  "adropt_tp4_r0.5|ns3::AdrOptComponent|0|true|0.5|1.0|true|4.0"
  "adropt_tp4_r0.7|ns3::AdrOptComponent|0|true|0.7|1.0|true|4.0"
  # --- fereastra de codare ---------------------------------------------------
  # Ipoteza: penalizarea post-codare a pragului permisiv scade cu durata fiindca
  # o fereastra de 128 pachete e acoperita de tot mai multe pachete per
  # dispozitiv. La fereastra 32 compensarea ar trebui sa fie deja completa la
  # 65 000 s. Perechea la 128 exista (adropt_nbfloor_t0.05 / _t0.49).
  "adropt_fw32_t0.05|ns3::AdrOptComponent|0|false|1.0|0.05|true||32"
  "adropt_fw32_t0.49|ns3::AdrOptComponent|0|false|1.0|0.49|true||32"
  # --- lantul de atribuire complet, pentru energie -----------------------------
  # De la 2026-09-24 adropt.cc scrie energia (energy_all_eds_J, energy_tx_all_eds_J).
  # Lantul cu codare: adropt -> adropt_eta2 -> adropt_nbeta -> adropt_nbeta_pow
  # -> adropt_all, fiecare pas schimba un singur lucru. adropt_nbeta_pow lipsea:
  # adropt_pow are eta = 0 si niciun prag, deci nu e treapta dintre nbeta si all,
  # iar pasii "control de putere" si "garda" nu erau separati.
  "adropt_nbeta_pow|ns3::AdrOptComponent|2|true|1.0|0.05|true"
  # Acelasi lant fara codare (PERmax = 0,01 automat). adrttn_nofec si
  # adropt_nbeta_nofec exista deja mai sus.
  "adropt_nofec|ns3::AdrOptComponent|0|false|1.0|1.0|false"
  "adropt_eta2_nofec|ns3::AdrOptComponent|2|false|1.0|1.0|false"
  "adropt_nbeta_pow_nofec|ns3::AdrOptComponent|2|true|1.0|0.05|false"
  "adropt_all_nofec|ns3::AdrOptComponent|2|true|0.3|0.05|false"
  # --- PERmax fara codare ------------------------------------------------------
  # 0,01 e o alegere de modelare: articolul original nu da o tinta fara codare.
  # In fiecare pereche eta2 / nbeta difera doar pragul, deci diferenta lor la un
  # PERmax dat este efectul pragului acolo. Cu R = 20 si t = 0,05 (k_t = 2),
  # k_P = floor(R*PERmax/(1-PERmax)) + 1, iar fereastra exclusiva [k_t, k_P) e:
  #   0,01 -> k_P = 1, goala      0,03 -> k_P = 1, goala     0,05 -> k_P = 2, goala
  #   0,10 -> k_P = 3, {2}        0,25 -> k_P = 7, {2..6}
  # Valorile evita granitele k/(R+k), unde comparatia in virgula mobila ar decide.
  # Handoff §9c zice ca pragul e inert unde fereastra e goala; baleiajul k fara
  # codare (run_nofec_sweep_20260827_113103) arata insa cadre monoton descrescatoare
  # cu k. Bratele masoara care dintre cele doua e adevarata, pe livrare si energie.
  # Punctul 0,01 este perechea adropt_eta2_nofec / adropt_nbeta_nofec.
  "adropt_eta2_nofec_pm0.03|ns3::AdrOptComponent|2|false|1.0|1.0|false|||0.03"
  "adropt_nbeta_nofec_pm0.03|ns3::AdrOptComponent|2|false|1.0|0.05|false|||0.03"
  "adropt_eta2_nofec_pm0.05|ns3::AdrOptComponent|2|false|1.0|1.0|false|||0.05"
  "adropt_nbeta_nofec_pm0.05|ns3::AdrOptComponent|2|false|1.0|0.05|false|||0.05"
  "adropt_eta2_nofec_pm0.10|ns3::AdrOptComponent|2|false|1.0|1.0|false|||0.10"
  "adropt_nbeta_nofec_pm0.10|ns3::AdrOptComponent|2|false|1.0|0.05|false|||0.10"
  "adropt_eta2_nofec_pm0.25|ns3::AdrOptComponent|2|false|1.0|1.0|false|||0.25"
  "adropt_nbeta_nofec_pm0.25|ns3::AdrOptComponent|2|false|1.0|0.05|false|||0.25"
  # 2026-10-05, campania finala: aceeasi pereche la 0,25 cu eta = 8 (Fig. 10 dreapta, Tabelul III);
  # perechea la 0,01 e adropt_eta8_nofec / adropt_eta8_t0.05_nofec (P2)
  "adropt_eta8_nofec_pm0.25|ns3::AdrOptComponent|8|false|1.0|1.0|false|||0.25"
  "adropt_eta8_t0.05_nofec_pm0.25|ns3::AdrOptComponent|8|false|1.0|0.05|false|||0.25"
  # --- pasul 0 fara codare: puterea in locul factorului de imprastiere -----------
  # In FLoRa, fara codare, marja scade pierderile sub sensibilitate (15,6% -> 6,9%
  # din cadre) dar creste coliziunile (9,2% -> 22,4%), fiindca urca SF-ul. Puterea
  # acopera fara timp in aer suplimentar. Toate bratele fara codare cu putere de
  # pana acum aveau si eta = 2 si prag, deci efectul puterii singure n-a fost
  # masurat niciodata. Cauza pierderilor o dau coloanele gw_* (mereu active de la
  # 2026-09-27); adrttn_nofec / adropt_nofec / adropt_eta2_nofec se reiau pentru ele.
  "adropt_pow_nofec|ns3::AdrOptComponent|0|true|1.0|1.0|false"
  "adropt_powguard_r0.3_nofec|ns3::AdrOptComponent|0|true|0.3|1.0|false"
)

# ARMS_ONLY="a,b" ruleaza doar bratele numite, in loc de toate. Necesar pentru
# completari: fara el, o campanie noua reface cele 15 brate existente cu
# aceleasi seminte si produce rezultate identice, adica timp pierdut.
if [[ -n "${ARMS_ONLY:-}" ]]; then
  IFS=',' read -r -a _want <<< "${ARMS_ONLY//[[:space:]]/}"
  declare -a _sel=()
  for _w in "${_want[@]}"; do
    [[ -z "$_w" ]] && continue
    _hit=0
    for _a in "${ARMS[@]}"; do
      if [[ "${_a%%|*}" == "$_w" ]]; then _sel+=("$_a"); _hit=1; break; fi
    done
    if (( _hit == 0 )); then
      echo "Error: ARMS_ONLY contine bratul necunoscut '$_w'" >&2
      printf '  brate disponibile: ' >&2
      for _a in "${ARMS[@]}"; do printf '%s ' "${_a%%|*}" >&2; done
      echo >&2
      exit 1
    fi
  done
  ARMS=("${_sel[@]}")
  echo "ARMS_ONLY: ${#ARMS[@]} brate selectate"
fi

if [[ "${SKIP_BUILD:-0}" != "1" ]]; then
  echo "[build] ./ns3 build adropt"
  ./ns3 build adropt >/dev/null || { echo "build failed" >&2; exit 1; }
fi

# Locate the built binary — MUST be scratch/adropt/, not adropt-smoke/adropt_compare
NS3_BINARY=$(find build/scratch/adropt -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
if [[ -z "${NS3_BINARY}" ]]; then
  # fallback: any non-smoke/compare adropt binary
  NS3_BINARY=$(find build -type f -name 'ns*-adropt-*' \
    ! -path '*adropt-smoke*' ! -path '*adropt_compare*' | head -1)
fi
if [[ -z "${NS3_BINARY}" ]]; then
  echo "Error: cannot locate built adropt binary under build/" >&2
  exit 1
fi
echo "Using binary: ${NS3_BINARY}"

TOTAL_RUNS=$((${#ARMS[@]} * REPEAT))
echo "Total runs: ${TOTAL_RUNS}  (${#ARMS[@]} arms × ${REPEAT} reps)"
echo "Parallel jobs: ${NUM_JOBS}"
echo "Results dir: ${RUN_DIR}"
echo "Plasa cu putere constanta: ${FALLBACK_KEEP_TP:-0}   Jurnal de putere: ${ED_CONFIG_LOG:-0}"
echo "Dispozitive: ${N_DEVICES}   Argumente in plus: ${EXTRA_ARGS:-(niciunul)}"
[[ "${ED_CONFIG_LOG:-0}" == "1" ]] && mkdir -p "${RUN_DIR}/edcfg"

# DRY_RUN=1 descrie campania si iese. Verifica selectia de brate fara sa
# consume ore de calcul — folositor mai ales cu ARMS_ONLY.
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  echo
  echo "DRY_RUN=1 — nu se ruleaza nimic. Brate care S-AR rula:"
  printf '  %-26s %-18s %-5s %-6s %-5s %-5s %-6s %-6s %-7s %s\n' \
    LABEL ADRTYPE ETA OPT_TP R T FEC dTP fecWin PERmax
  for _a in "${ARMS[@]}"; do
    IFS='|' read -r _l _t _e _o _r _n _f _s _w _p <<< "$_a"
    if [[ -n "$_p" ]]; then _pm="$_p"; elif [[ "$_f" == "true" ]]; then _pm="(0.3)"; else _pm="(0.01)"; fi
    printf '  %-26s %-18s %-5s %-6s %-5s %-5s %-6s %-6s %-7s %s\n' \
      "$_l" "${_t#ns3::}" "$_e" "$_o" "$_r" "$_n" "$_f" \
      "${_s:-(2)}" "${_w:-(${FEC_WINDOW})}" "$_pm"
  done
  echo
  echo "Total: ${TOTAL_RUNS} rulari (${#ARMS[@]} brate x ${REPEAT} repetitii), simTime=${SIM_TIME}s"
  echo "Serie DER pe intervale: ${DER_SERIES:-0} (bin ${DER_SERIES_BIN:-5000}s)"
  rmdir "${RUN_DIR}/edcfg" "${RUN_DIR}/logs" "${RUN_DIR}/summaries" "${RUN_DIR}" 2>/dev/null
  exit 0
fi

run_single() {
  local label="$1" adrType="$2" eta="$3" optTp="$4" perRatio="$5" nbFloor="$6" fec="$7" rep="$8"
  local counter="$9" total="${10}"
  # Campuri 8 si 9 ale bratului: pasul de putere si fereastra FEC. Lipsa lor
  # inseamna valorile globale, deci bratele definite inainte raman identice.
  local tpStep="${11:-}" fecWin="${12:-}" perMax="${13:-}"
  local extra=()
  [[ -n "$tpStep" ]] && extra+=(--adrTxPowerStepDbm="$tpStep")
  [[ -n "$fecWin" ]] && extra+=(--fecWindow="$fecWin")
  # Campul 10: PERmax explicit. Gol = alegerea automata din adropt.cc (0,3 / 0,01).
  [[ -n "$perMax" ]] && extra+=(--perMax="$perMax")
  [[ "${FALLBACK_KEEP_TP:-0}" == "1" ]] && extra+=(--adrFallbackKeepTxPower=true)
  [[ "${ED_CONFIG_LOG:-0}" == "1" ]] && \
    extra+=(--edConfigLogFile="${RUN_DIR}/edcfg/${label}_rep${rep}.csv")
  if [[ -n "${EXTRA_ARGS:-}" ]]; then
    local _ea=()
    read -r -a _ea <<< "${EXTRA_ARGS}"
    extra+=("${_ea[@]}")
  fi
  local out="${RUN_DIR}/summaries/${label}_rep${rep}.csv"
  local log="${RUN_DIR}/logs/${label}_rep${rep}.log"
  # DER_SERIES=1 separa tranzitoriul de convergenta de regimul permanent.
  # Cifra cumulata le insumeaza, iar pragul t le misca in sensuri opuse,
  # deci un singur numar da alt raspuns pentru fiecare durata de rulare.
  local series=()
  if [[ "${DER_SERIES:-0}" == "1" ]]; then
    series=(--derSeriesFile="${RUN_DIR}/summaries/${label}_rep${rep}_der.csv"
            --derSeriesBin="${DER_SERIES_BIN:-5000}")
  fi
  if "${NS3_BINARY}" \
      --topologyFile=${TOPOLOGY_FILE} \
      --nDevices=${N_DEVICES} --nGateways=${N_GATEWAYS} \
      --simTime=${SIM_TIME} --pktInterval=${PKT_INTERVAL} --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} --shadowingSigmaDb=${SHADOWING_SIGMA} \
      --adrMarginEta=${eta} \
      --optimizeTxPower=${optTp} \
      --adrTxPowerPerRatio=${perRatio} \
      --adrNbTransFloorPer=${nbFloor} \
      --historyRange=${HISTORY_RANGE} \
      --deviceMargin=${DEVICE_MARGIN} \
      --adrType=${adrType} --fec=${fec} \
      --fecWindow=${FEC_WINDOW} --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${out} --rngRun=$((rep + 1)) "${series[@]}" "${extra[@]}" > "${log}" 2>&1; then
    echo "[${counter}/${total}] SUCCESS  ${label}  rep${rep}"
  else
    echo "[${counter}/${total}] FAILED   ${label}  rep${rep}  (see ${log})"
  fi
}

export -f run_single
export NS3_BINARY TOPOLOGY_FILE N_DEVICES N_GATEWAYS SIM_TIME PKT_INTERVAL PKT_SIZE
export DER_SERIES DER_SERIES_BIN FALLBACK_KEEP_TP ED_CONFIG_LOG EXTRA_ARGS
export INITIAL_SF INITIAL_TP FADING_MODEL SHADOWING_SIGMA HISTORY_RANGE DEVICE_MARGIN
export FEC_WINDOW FEC_REDUNDANCY RUN_DIR

# Build the flat job list
JOBLIST=$(mktemp)
counter=0
for arm in "${ARMS[@]}"; do
  IFS='|' read -r label adrType eta optTp perRatio nbFloor fec tpStep fecWin perMax <<< "${arm}"
  for ((r = 0; r < REPEAT; r++)); do
    counter=$((counter + 1))
    printf "run_single %q %q %s %s %s %s %s %d %d %d %q %q %q\n" \
      "${label}" "${adrType}" "${eta}" "${optTp}" "${perRatio}" "${nbFloor}" "${fec}" \
      "${r}" "${counter}" "${TOTAL_RUNS}" "${tpStep:-}" "${fecWin:-}" "${perMax:-}" >> "${JOBLIST}"
  done
done

# Run in parallel
CRON_DIR=$(realpath -m "$RUN_DIR")   # cronometru: duratele langa rezultate
parallel --joblog "$(cron_joblog run_dense1k_sweep)" -j "${NUM_JOBS}" --no-notice < "${JOBLIST}"
rm -f "${JOBLIST}"

echo ""
echo "============================================================"
echo "Dense1k sweep complete."
echo "Results: ${RUN_DIR}/summaries/"
echo "Analyze: python3 -m lora_analysis celula --run ${RUN_DIR} -o plots/dense1k${RUN_TAG:+_${RUN_TAG}}"
echo "============================================================"
