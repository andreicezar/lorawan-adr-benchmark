#!/usr/bin/env bash
# =============================================================================
# run_fec_t_sweep.sh — sweep the NbTrans lower-bound threshold t WITH FEC, over two
# history-window lengths, to identify whether the optimum sits at a fixed t or
# a fixed k.
#
# Companion to run_nofec_sweep.sh, which showed the lower bound does nothing without
# FEC (ANOVA p = 0.671). Reason, from handoff §9c: measured PER can only take
# the values k/(R+k), so both the lower bound and the algorithm's own perTarget
# tightening act on integer loss counts
#
#     k_t = ⌊R*t/(1-t)⌋ + 1        lower bound engages
#     k_P = ⌊R*PERmax/(1-PERmax)⌋ + 1   perTarget tightens
#
# Without FEC, PERmax = 0.01 gives k_P = 1, so the lower bound's window [k_t, k_P) is
# empty for every k_t >= 1 — the lower bound is structurally inert, not merely
# ineffective. With FEC, PERmax = 0.3 gives k_P = 9 at R = 20 (18 at R = 40),
# leaving a wide window in which only the lower bound acts. That is the regime swept
# here.
#
# THE DISCRIMINATING TEST. k_P scales with R but the bound t < PERmax does not,
# so the two candidate formulas make opposite predictions:
#   - optimum at fixed k  -> the R=20 and R=40 arms with the same k agree
#   - optimum at fixed t  -> the R=20 and R=40 arms with the same t agree
# Both comparisons are in the arm list below: R=40 carries a k-matched block
# (k = 1..8, the same integers as R=20) and a t-matched block (t = 0.18..0.27,
# the same thresholds as R=20's k = 5..8, which land on k = 9, 11, 13, 15).
#
# SCENARIO — READ THIS BEFORE TRUSTING THE DEFAULTS BELOW.
# The defaults are 200 EDs x ~1000 frames/ED, but **both campaigns that produced
# the §9c result were run at 1000 EDs with SIM_TIME=150000** (~250 source
# packets/ED), overriding the defaults from the command line:
#
#   N_DEVICES=1000 SIM_TIME=150000 R_LIST=20 NUM_JOBS=10 SKIP_BUILD=1 \
#     bash scratch/adropt/run_fec_t_sweep.sh
#
# Why 1000 and not the 200 the defaults suggest: thinning to 200 EDs was tried
# first, to remove dense1k's contention confound (the lower bound misreads
# collision loss as link loss — handoff §8, roadmap #2). It **destroys the
# effect**: baseline 99.947 ± 0.025 % against 99.966 % with the lower bound on,
# i.e. 0.019 pp at 0.8 sigma, nothing measurable. At 500 EDs the total headroom
# is still only 0.238 pp. The effect needs dense1k's contention to exist at all
# (measured: /tmp/base200.csv, /tmp/base500.csv), which also means contention
# loss is part of what the lower bound reacts to.
#
# Packet count matters for a different reason: at R = 40 ADRopt makes no
# decision until the window fills (adr-opt-component.cc:183), so warm-up is 8%
# of a 500-frame run against 4% at R = 20. Both campaigns use the same
# SIM_TIME so that R and t are the only variables; the residual warm-up
# asymmetry is a documented caveat, not a controlled variable.
#
# CONSEQUENCE: t* is calibrated for the dense1k density. Confirm on the
# held-out topology before changing any default.
#
# Env overrides: REPEAT (default 3), NUM_JOBS (default 3), R_LIST (default
# "20 40" — set to "20" to run only the first half), SKIP_BUILD=1
# =============================================================================
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
set -uo pipefail
cd /home/andrei/dev/ns3/ns-3-dev

TOPOLOGY_FILE=${TOPOLOGY_FILE:-/home/andrei/dev/scripturi/ned_topology/dense1k_topology.csv}
[[ -f "${TOPOLOGY_FILE}" ]] || { echo "missing topology: ${TOPOLOGY_FILE}" >&2; exit 1; }

N_DEVICES=${N_DEVICES:-200}
N_GATEWAYS=1
PKT_INTERVAL=${PKT_INTERVAL:-300}
N_PACKETS=${N_PACKETS:-1000}
SIM_TIME=${SIM_TIME:-$(( N_PACKETS * PKT_INTERVAL + 1000 ))}
INITIAL_SF=${INITIAL_SF:-7}
INITIAL_TP=${INITIAL_TP:-2}
PKT_SIZE=${PKT_SIZE:-15}
FADING_MODEL=${FADING_MODEL:-rayleigh}
SHADOWING_SIGMA=${SHADOWING_SIGMA:-3.57}
PER_MAX=${PER_MAX:-0.3}
FEC_WINDOW=${FEC_WINDOW:-128}
FEC_REDUNDANCY=${FEC_REDUNDANCY:-2}
REPEAT=${REPEAT:-3}
R_LIST=${R_LIST:-"20 40"}
NP=$(nproc 2>/dev/null || echo 8); NUM_JOBS=${NUM_JOBS:-3}
(( NUM_JOBS > NP )) && NUM_JOBS=$NP

RUN_DIR="results/run_fec_t_sweep_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${RUN_DIR}/logs" "${RUN_DIR}/summaries"

# t placed inside the interval ((k-1)/(R+k-1), k/(R+k)] that selects each k.
# Verified: k_t = ⌊R*t/(1-t)⌋ + 1 reproduces the intended k for every
# entry below.
#
#   R = 20                          R = 40
#   k=1  t in (0, .0476]    .03     k=1  t in (0, .0244]     .015
#   k=2       (.0476,.0909] .07     k=2       (.0244,.0476]  .035
#   k=3       (.0909,.1304] .11     k=3       (.0476,.0698]  .060
#   k=4       (.1304,.1667] .15     k=4       (.0698,.0909]  .080
#   k=5       (.1667,.2000] .18     k=5       (.0909,.1111]  .100
#   k=6       (.2000,.2308] .21     k=6       (.1111,.1304]  .120
#   k=7       (.2308,.2593] .24     k=7       (.1304,.1489]  .140
#   k=8       (.2593,.2857] .27     k=8       (.1489,.1667]  .160
#
# t-matched extension at R = 40 (same thresholds as R=20's k=5..8):
#   t=.18 -> k=9   t=.21 -> k=11   t=.24 -> k=13   t=.27 -> k=15
#
# label|historyRange|nbTransFloorPer
declare -a ARMS_R20=(
  "R20_base|20|1.0"
  "R20_k1|20|0.03"
  "R20_k2|20|0.07"
  "R20_k3|20|0.11"
  "R20_k4|20|0.15"
  "R20_k5|20|0.18"
  "R20_k6|20|0.21"
  "R20_k7|20|0.24"
  "R20_k8|20|0.27"
)
declare -a ARMS_R40=(
  "R40_base|40|1.0"
  # k-matched block
  "R40_k1|40|0.015"
  "R40_k2|40|0.035"
  "R40_k3|40|0.060"
  "R40_k4|40|0.080"
  "R40_k5|40|0.100"
  "R40_k6|40|0.120"
  "R40_k7|40|0.140"
  "R40_k8|40|0.160"
  # t-matched block (t identical to R20_k5..k8)
  "R40_t0.18_k9|40|0.18"
  "R40_t0.21_k11|40|0.21"
  "R40_t0.24_k13|40|0.24"
  "R40_t0.27_k15|40|0.27"
  # the prediction block — added after the derivation (handoff §9c). k_P = 18 at
  # R = 40, so k_opt = 17 is the last admissible level and the formula's whole
  # claim is that the optimum sits there. k=16 brackets it from below and k=18
  # is the control just outside the window (t = 0.30 = PERmax exactly, so the
  # lower bound and the target then fire on the same loss count and the window closes).
  # Without these three the campaign cannot test the prediction at all.
  "R40_k16|40|0.28"
  "R40_k17|40|0.29"
  "R40_k18_outside|40|0.30"
)

# =============================================================================
# TAIL BLOCKS — added 2026-09-04, after the R = 40 campaign refuted the closed
# form. Both earlier grids won at their aggressive edge without finding a
# downturn, so neither brackets an optimum (§9a makes exactly this criticism of
# the original t and r sweeps; we reproduced it).
#
# The downturn must exist. As t -> 1 the lower bound never engages and the arm
# degenerates to the baseline: 98.736 % at R = 40, 98.997 % at R = 20. Since
# k = 18 still delivers 99.431 % at R = 40, a ~0.70 pp fall sits between there
# and t = 1. These blocks bracket it.
#
# Run them ALONE — the 16 R=40 arms above are already measured, so
# R_LIST="40" would redo 48 finished runs. Use R_LIST="40tail" (12 runs, one
# batch at NUM_JOBS=12) or R_LIST="20tail" (15 runs). They are the cheapest
# arms in the campaign: at high k the lower bound reaches few EDs, so each run
# lands close to the baseline's cost.
#
# t placed inside [ (k-1)/(R+k-1) , k/(R+k) ) for each target k; every entry
# verified against k_t = floor(R*t/(1-t)) + 1.
#
#   R = 20  (k_P = 9)              R = 40  (k_P = 18)
#   k=9   [.2857,.3103)  .30       k=20  [.3220,.3333)  .325
#   k=10  [.3103,.3333)  .32       k=24  [.3651,.3750)  .37
#   k=12  [.3548,.3750)  .365      k=30  [.4203,.4286)  .424
#   k=15  [.4118,.4286)  .42       k=40  [.4937,.5000)  .497
#   k=20  [.4872,.5000)  .494
#
# R20_k9 matters on its own: it is k_P at R = 20, the direct analogue of the
# R40_k18_outside arm that turned out to be the cheapest with flat delivery.
# It was never measured.
# =============================================================================
declare -a ARMS_R20TAIL=(
  "R20_k9_atkP|20|0.30"
  "R20_k10|20|0.32"
  "R20_k12|20|0.365"
  "R20_k15|20|0.42"
  "R20_k20|20|0.494"
)
declare -a ARMS_R40TAIL=(
  "R40_k20|40|0.325"
  "R40_k24|40|0.37"
  "R40_k30|40|0.424"
  "R40_k40|40|0.497"
)

# -----------------------------------------------------------------------------
# FAR TAIL, R = 20 — added 2026-09-04 after the 20tail block ALSO ran out of
# grid. Three campaigns in a row ended at their largest k with delivery still on
# the plateau (R=20 at k=8, R=40 at k=18, R=20 at k=20), because every grid was
# anchored to a theory that predicted too tight a value. §9a levels exactly this
# criticism at the original t and r sweeps; we reproduced it three times.
#
# This block is anchored to DEGENERATION instead of to theory: push k until the
# threshold p = k/(R+k) exceeds any loss a device plausibly sustains, so the arm
# must collapse onto the baseline in both cost and delivery. At R = 20 the
# measured typical loss is plr ~ 0.24, so k ~ 6 is typical and k = 60 (p = 0.75)
# is far past anything real. If R20_k60 does NOT sit on the baseline, the model
# of the mechanism is wrong and that is itself the finding.
#
#   k=25  t in [.5455,.5556)  .55     p-hat = 25/45 = 0.556
#   k=30  t in [.5918,.6000)  .596    p-hat = 30/50 = 0.600
#   k=40  t in [.6610,.6667)  .664    p-hat = 40/60 = 0.667
#   k=60  t in [.7468,.7500)  .748    p-hat = 60/80 = 0.750
#
# Every entry verified against k_t = floor(R*t/(1-t)) + 1.
# R = 40 needs no equivalent: its break is already bracketed (k=30 on the
# plateau at -0.06 sigma, k=40 off it at -5.75 sigma).
# -----------------------------------------------------------------------------
declare -a ARMS_R20FAR=(
  "R20_k25|20|0.55"
  "R20_k30|20|0.596"
  "R20_k40|20|0.664"
  "R20_k60|20|0.748"
)

# -----------------------------------------------------------------------------
# R = 40, THE GAP BETWEEN k = 30 AND k = 40 — added 2026-09-04 to settle the one
# rule the data actually supports.
#
# The R=20 sweep, taken to degeneration, puts the optimum at k = 20 = R exactly,
# i.e. at a threshold of p-hat = k/(R+k) = 0.5. Candidate rule:
#
#     k_opt ~ R      <=>      p-hat_opt ~ 0.5
#
# "engage the lower bound once the device has lost about half its frames" — the
# point where doubling transmissions takes packet loss from 0.5 to 0.25, so the
# redundancy starts paying for itself.
#
# At R = 40 that predicts k_opt ~ 40, but the existing grid only has k = 30 (on
# the plateau, -0.06 sigma) and k = 40 (off it, -5.75 sigma) with nothing
# between, so it cannot tell k_opt ~ R from k_opt ~ 0.75R. These three arms
# bracket the break:
#
#   k=32  t in [.4366,.4444)  .44     p-hat = 32/72 = 0.444
#   k=35  t in [.4595,.4667)  .463    p-hat = 35/75 = 0.467
#   k=37  t in [.4737,.4805)  .477    p-hat = 37/77 = 0.481
#
# Reading: all three on the plateau -> optimum near 37-40, k_opt ~ R supported.
# All three off it -> optimum near 30, k_opt ~ R refuted. A break inside them
# locates it directly. Every entry verified against k_t = floor(R*t/(1-t)) + 1.
# -----------------------------------------------------------------------------
declare -a ARMS_R40FINE=(
  "R40_k32|40|0.44"
  "R40_k35|40|0.463"
  "R40_k37|40|0.477"
)

declare -a ARMS=()
for r in ${R_LIST}; do
  case "$r" in
    20)     ARMS+=("${ARMS_R20[@]}") ;;
    40)     ARMS+=("${ARMS_R40[@]}") ;;
    20tail) ARMS+=("${ARMS_R20TAIL[@]}") ;;
    40tail) ARMS+=("${ARMS_R40TAIL[@]}") ;;
    20far)  ARMS+=("${ARMS_R20FAR[@]}") ;;
    40fine) ARMS+=("${ARMS_R40FINE[@]}") ;;
    *)  echo "R_LIST supports 20, 40, 20tail, 40tail, 20far, 40fine (got '$r')" >&2; exit 1 ;;
  esac
done

if [[ "${SKIP_BUILD:-0}" != "1" ]]; then
  echo "[build] ./ns3 build adropt"
  ./ns3 build adropt >/dev/null || { echo "build failed" >&2; exit 1; }
fi

NS3_BINARY=$(find build/scratch/adropt -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -n "${NS3_BINARY}" ]] || { echo "cannot locate adropt binary" >&2; exit 1; }
echo "binary: ${NS3_BINARY}"

TOTAL=$(( ${#ARMS[@]} * REPEAT ))
# Frames/ED = SIM_TIME/PKT_INTERVAL; with fecRedundancy=2 half of them are CODED,
# so SOURCE packets per ED is that number halved. Derived from SIM_TIME so the
# line stays correct when SIM_TIME is overridden directly.
FRAMES_PER_ED=$(( SIM_TIME / PKT_INTERVAL ))
SOURCE_PER_ED=$(( FRAMES_PER_ED / FEC_REDUNDANCY ))
echo "nDevices: ${N_DEVICES}  simTime: ${SIM_TIME}s  frames/ED: ~${FRAMES_PER_ED} (~${SOURCE_PER_ED} source)  PERmax: ${PER_MAX}  R: ${R_LIST}"
echo "arms: ${#ARMS[@]}  reps: ${REPEAT}  total runs: ${TOTAL}  jobs: ${NUM_JOBS}"
echo "results: ${RUN_DIR}"

run_single() {
  local label="$1" hist="$2" nbMin="$3" rep="$4"
  local out="${RUN_DIR}/summaries/${label}_rep${rep}.csv"
  local log="${RUN_DIR}/logs/${label}_rep${rep}.log"
  local t0=$SECONDS
  if "${NS3_BINARY}" \
      --topologyFile=${TOPOLOGY_FILE} \
      --nDevices=${N_DEVICES} --nGateways=${N_GATEWAYS} \
      --simTime=${SIM_TIME} --pktInterval=${PKT_INTERVAL} --pktSize=${PKT_SIZE} \
      --initialSF=${INITIAL_SF} --initialTP=${INITIAL_TP} \
      --fadingModel=${FADING_MODEL} --shadowingSigmaDb=${SHADOWING_SIGMA} \
      --adrType=ns3::AdrOptComponent \
      --adrMarginEta=0 \
      --optimizeTxPower=false \
      --adrTxPowerPerRatio=1.0 \
      --adrNbTransFloorPer=${nbMin} \
      --historyRange=${hist} \
      --perMax=${PER_MAX} \
      --fec=true \
      --fecWindow=${FEC_WINDOW} --fecRedundancy=${FEC_REDUNDANCY} \
      --outputFile=${out} --rngRun=$((rep + 1)) > "${log}" 2>&1; then
    echo "OK    ${label} rep${rep}  ($((SECONDS - t0))s)"
  else
    echo "FAIL  ${label} rep${rep}  (${log})"
  fi
}
export -f run_single
export NS3_BINARY TOPOLOGY_FILE N_DEVICES N_GATEWAYS SIM_TIME PKT_INTERVAL PKT_SIZE
export INITIAL_SF INITIAL_TP FADING_MODEL SHADOWING_SIGMA PER_MAX
export FEC_WINDOW FEC_REDUNDANCY RUN_DIR

for arm in "${ARMS[@]}"; do
  IFS='|' read -r label hist nbMin <<< "$arm"
  for ((rep = 0; rep < REPEAT; rep++)); do
    printf '%s\0' "${label}|${hist}|${nbMin}|${rep}"
  done
done | xargs -0 -P "${NUM_JOBS}" -I{} bash -c '
  IFS="|" read -r l h n r <<< "{}"
  run_single "$l" "$h" "$n" "$r"'

echo "done: ${RUN_DIR}"
