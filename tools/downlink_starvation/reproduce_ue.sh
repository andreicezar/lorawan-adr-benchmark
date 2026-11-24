#!/usr/bin/env bash
# Blocarea downlink-ului (Fig. 12 din articol) in conditiile campaniei finale (2026-10-05): aceeasi
# grila ca reproduce.sh (d = 500 m, o poarta, nED {1,50,200} x SF initial {7..12}, ADRopt cu FEC,
# fara estompare), plus:
#   - ciclul UE de 1% pe dispozitive (FLoRa; ns-3 il aplica mereu) si ADRopt cu limita de 3 s;
#   - propagarea FLoRa si in ns-3 (2,08 cu 103,139 dB la 100 m);
#   - cadenta lucrarii (implicita in cod).
# Iesiri: FLoRa rezultate/flora/redus/dlstarv_ue/, ns-3 rezultate/ns3/results_redus/dlstarv_ue_<data>/
# (reproduce.sh, cu iesirile in results/ si /tmp, ramane neatins).
#
# Folosire:  bash ~/dev/scripturi/downlink_starvation/reproduce_ue.sh 2>&1 | tee -a ~/dev/rezultate/flora/redus/dlstarv_ue.log
#   JOBS=n      procese in paralel (implicit 6)
#   DRY_RUN=1   arata ce s-ar rula si iese
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
FLORA=/home/andrei/dev/omnet/flora
NS3=/home/andrei/dev/ns3/ns-3-dev
INET=/home/andrei/dev/omnet/inet4.4
J="${JOBS:-6}"
OUTF=$FLORA/simulations/redus/dlstarv_ue
OUTN=$NS3/results_redus/dlstarv_ue_$(date +%Y%m%d_%H%M%S)
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
throttle() { while [ "$(jobs -rp | wc -l)" -ge "$J" ]; do wait -n; done; }
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:$NS3/build/lib:${LD_LIBRARY_PATH:-}

python3 /home/andrei/dev/scripturi/ned_topology/gen_dlstarv_ue_ini.py || exit 1
BIN="$(find "$NS3/build/scratch/adropt" -maxdepth 1 -name 'ns3*-adropt-*' -type f -executable | head -1)"
[[ -n "$BIN" ]] || { log "EROARE: lipseste binarul ns-3 adropt"; exit 1; }
log "FLoRa: 18 rulari -> redus/dlstarv_ue/; ns-3: 18 rulari -> $(basename "$OUTN")/; $J in paralel"
[[ "${DRY_RUN:-0}" == "1" ]] && exit 0

mkdir -p "$OUTF" "$OUTN"
cd "$FLORA/simulations/examples" || exit 1
NPATH=".:..:$FLORA/src:$INET/src"
for r in $(seq 0 17); do
  ( opp_run -u Cmdenv -c General -r "$r" -f redus_dlstarv_ue.ini \
      -n "$NPATH" -l "$FLORA/src/flora" -l "$INET/src/INET" > "$OUTF/run$r.log" 2>&1 \
      && rm -f "$OUTF/run$r.log" || echo "  FLoRa run $r a esuat (jurnal: $OUTF/run$r.log)" ) &
  throttle
done
for n in 1 50 200; do
  for sf in 7 8 9 10 11 12; do
    ( "$BIN" --edGwDistanceM=500 --nDevices="$n" --nGateways=1 --simTime=90300 \
        --pktInterval=300 --initialSF="$sf" --fadingModel=none \
        --adrType=ns3::AdrOptComponent --fec=true \
        --pathLossExponent=2.08 --refDistance=100 --refLoss=103.139 --adrDutyCycleBudget=3 \
        --outputFile="$OUTN/ns3_n${n}_sf${sf}.csv" > "$OUTN/ns3_n${n}_sf${sf}.log" 2>&1 \
        || echo "  ns-3 n$n sf$sf a esuat" ) &
    throttle
  done
done
wait
log "gata: $(ls "$OUTF"/*.sca 2>/dev/null | wc -l) fisiere .sca FLoRa, $(ls "$OUTN"/ns3_*.csv 2>/dev/null | grep -vc _nodes) rezumate ns-3"
PYTHONPATH=/home/andrei/dev/scripturi python3 -m lora_analysis downlink --flora "$OUTF" --ns3 "$OUTN"   # lora_analysis/downlink.py
