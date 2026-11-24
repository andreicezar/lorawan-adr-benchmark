#!/usr/bin/env bash
# Reproduce the ADRopt DOWNLINK-STARVATION modeling difference (ns-3 vs FLoRa),
# swept over ALL initial SFs. See README.md. Runs 18 FLoRa + 18 ns-3 configs
# (d=500 m, nED {1,50,200} x initialSF {7,8,9,10,11,12}) IN PARALLEL and prints
# a comparison grid: for which initial SF does FLoRa lock/collapse? ns-3 never.
#
# Usage:  bash ~/dev/scripturi/downlink_starvation/reproduce.sh
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
FLORA=~/dev/omnet/flora
NS3=~/dev/ns3/ns-3-dev
INET="${INET_ROOT:-$HOME/dev/omnet/inet4.4}"
J="${JOBS:-12}"

throttle() { while [ "$(jobs -rp | wc -l)" -ge "$J" ]; do wait -n; done; }

echo "############## FLoRa: adropt_downlink_starvation.ini (18 runs, ${J}-way) ##############"
cd "$FLORA/simulations"
set +u; source ~/tools/omnetpp-6.2.0/setenv >/dev/null 2>&1 || true; set -u
rm -f results/dlstarv-*.sca results/dlstarv-*.vec results/dlstarv-*.vci
cd examples
NPATH=".:..:$FLORA/src:$INET/src"
for r in $(seq 0 17); do
  ( opp_run -u Cmdenv -c General -r "$r" -f adropt_downlink_starvation.ini \
      -n "$NPATH" -l "$FLORA/src/flora" -l "$INET/src/INET" >/dev/null 2>&1 \
      || echo "  FLoRa run $r failed" ) &
  throttle
done
wait
echo " FLoRa done."

echo "############## ns-3: nED{1,50,200} x initSF{7..12} (18 configs, ${J}-way) ##############"
BIN="$(find "$NS3/build/scratch/adropt" -maxdepth 1 -name 'ns3*-adropt-*' -type f -executable | head -1)"
export LD_LIBRARY_PATH="$NS3/build/lib:$NS3/build/lib64:${LD_LIBRARY_PATH:-}"
mkdir -p /tmp/dlstarv_ns3; rm -f /tmp/dlstarv_ns3/*.csv
for n in 1 50 200; do
  for sf in 7 8 9 10 11 12; do
    ( "$BIN" --edGwDistanceM=500 --nDevices="$n" --nGateways=1 --simTime=90300 \
        --pktInterval=300 --initialSF="$sf" --fadingModel=none \
        --adrType=ns3::AdrOptComponent --fec=true \
        --outputFile="/tmp/dlstarv_ns3/ns3_n${n}_sf${sf}.csv" >/dev/null 2>&1 \
        || echo "  ns-3 n$n sf$sf failed" ) &
    throttle
  done
done
wait
echo " ns-3 done."

echo "############## COMPARISON ##############"
PYTHONPATH=/home/andrei/dev/scripturi python3 -m lora_analysis downlink   # lora_analysis/downlink.py
