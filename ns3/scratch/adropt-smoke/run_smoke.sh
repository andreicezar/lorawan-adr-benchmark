#!/usr/bin/env bash
# Smoke test: validate that ns3::JakesProcess::DopplerFrequencyHz and
# ns3::JakesProcess::NumberOfOscillators attribute names exist in this ns-3
# fork, by running a tiny Rayleigh/Jakes simulation end-to-end.
#
# Exit 0 on PASS, non-zero on FAIL. Writes a one-row CSV with the verdict.

set -euo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# ---- Configuration (override via env) ---------------------------------------
FADING_MODEL="${FADING_MODEL:-rayleigh}"
SIM_TIME="${SIM_TIME:-360}"             # ~0.1 h
N_DEVICES="${N_DEVICES:-2}"
N_GATEWAYS="${N_GATEWAYS:-1}"
DISTANCE="${DISTANCE:-1500}"
PKT_INTERVAL="${PKT_INTERVAL:-60}"
INITIAL_SF="${INITIAL_SF:-12}"
INITIAL_TP="${INITIAL_TP:-14}"
RAYLEIGH_DOPPLER_HZ="${RAYLEIGH_DOPPLER_HZ:-80}"
RAYLEIGH_OSCILLATORS="${RAYLEIGH_OSCILLATORS:-20}"

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_DIR="${RUN_DIR:-results/smoke_${TIMESTAMP}}"
mkdir -p "${RUN_DIR}"
CSV="${RUN_DIR}/adropt_smoke_results.csv"
LOG="${RUN_DIR}/smoke.log"

echo -e "${BLUE}=============================================================${NC}"
echo -e "${BLUE}  ADRopt Jakes/Rayleigh smoke test                           ${NC}"
echo -e "${BLUE}=============================================================${NC}"
echo "  fadingModel:        ${FADING_MODEL}"
echo "  simTime:            ${SIM_TIME} s"
echo "  nDevices:           ${N_DEVICES}"
echo "  nGateways:          ${N_GATEWAYS}"
echo "  distance:           ${DISTANCE} m"
echo "  rayleighDopplerHz:  ${RAYLEIGH_DOPPLER_HZ}"
echo "  rayleighOscillators:${RAYLEIGH_OSCILLATORS}"
echo "  CSV:                ${CSV}"
echo ""

if [[ ! -x "./ns3" ]]; then
    echo -e "${RED}[ERROR] ./ns3 not found. Run from the ns-3 root.${NC}"
    exit 2
fi

echo -e "${BLUE}Building ns-3...${NC}"
./ns3 build >/dev/null

export LD_LIBRARY_PATH="$PWD/build/lib:$PWD/build/lib64:${LD_LIBRARY_PATH:-}"

echo -e "${BLUE}Running smoke simulation...${NC}"
set +e
./ns3 run "scratch/adropt-smoke/adropt-smoke \
    --fadingModel=${FADING_MODEL} \
    --simTime=${SIM_TIME} \
    --nDevices=${N_DEVICES} \
    --nGateways=${N_GATEWAYS} \
    --distanceBetweenNodes=${DISTANCE} \
    --pktInterval=${PKT_INTERVAL} \
    --initialSF=${INITIAL_SF} \
    --initialTP=${INITIAL_TP} \
    --rayleighDopplerHz=${RAYLEIGH_DOPPLER_HZ} \
    --rayleighOscillators=${RAYLEIGH_OSCILLATORS} \
    --outputFile=${CSV}" > "${LOG}" 2>&1
RC=$?
set -e

echo ""
echo -e "${BLUE}--- Last 30 lines of log (${LOG}) ---${NC}"
tail -n 30 "${LOG}" || true
echo ""

if [[ ! -f "${CSV}" ]]; then
    echo -e "${RED}SMOKE FAIL: no CSV produced (${CSV}). ns3 exit=${RC}.${NC}"
    exit 1
fi

# Inspect the verdict row.
VERDICT_ROW=$(tail -n 1 "${CSV}")
echo -e "${BLUE}CSV verdict row:${NC} ${VERDICT_ROW}"

PASS_FIELD=$(echo "${VERDICT_ROW}" | awk -F',' '{print $NF}' | tr -d '[:space:]')
JAKES_DOPPLER_OK=$(echo "${VERDICT_ROW}" | awk -F',' '{print $2}' | tr -d '[:space:]')
JAKES_OSC_OK=$(echo "${VERDICT_ROW}" | awk -F',' '{print $3}' | tr -d '[:space:]')
MAC_SENT=$(echo "${VERDICT_ROW}" | awk -F',' '{print $4}' | tr -d '[:space:]')

echo ""
if [[ "${PASS_FIELD}" == "true" && ${RC} -eq 0 ]]; then
    echo -e "${GREEN}SMOKE PASS${NC}"
    echo -e "  ${GREEN}✔${NC} ns3::JakesProcess::DopplerFrequencyHz   exists"
    echo -e "  ${GREEN}✔${NC} ns3::JakesProcess::NumberOfOscillators exists"
    echo -e "  ${GREEN}✔${NC} Simulation completed with MAC uplinks=${MAC_SENT}"
    exit 0
else
    echo -e "${RED}SMOKE FAIL${NC}"
    echo -e "  jakes_doppler_ok=${JAKES_DOPPLER_OK}"
    echo -e "  jakes_oscillators_ok=${JAKES_OSC_OK}"
    echo -e "  mac_sent=${MAC_SENT}"
    echo -e "  ns3_exit=${RC}"
    echo -e "  ${YELLOW}See full log: ${LOG}${NC}"
    exit 1
fi
