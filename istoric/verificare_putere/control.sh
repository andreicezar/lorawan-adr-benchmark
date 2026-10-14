#!/usr/bin/env bash
# Control invers pentru tools/verifica_regula_putere.py (2026-10-05): aceleasi rulari cu regula
# OPRITA; trebuie sa apara dispozitive in afara (SF7, 1) sub 14 dBm, altfel verificarea n-ar
# deosebi regulile.
D=/home/andrei/dev/omnet/flora/simulations/redus/verificare_putere/control
NS=/home/andrei/dev/ns3/ns-3-dev
BIN=$(ls $NS/build/scratch/adropt/ns*-adropt-optimized | head -1)
LD_LIBRARY_PATH=$NS/build/lib $BIN --topologyFile=/home/andrei/dev/ned_topology/dense1k_topology.csv \
  --nDevices=100 --nGateways=1 --simTime=13000 --pktInterval=300 --pktSize=15 --initialSF=7 --initialTP=2 \
  --fadingModel=rayleigh --shadowingSigmaDb=3.57 --adrMarginEta=0 --optimizeTxPower=true --adrTxPowerPerRatio=1.0 \
  --adrNbTransFloorPer=1.0 --historyRange=20 --deviceMargin=15 --adrType=ns3::AdrOptComponent --fec=false \
  --outputFile=$D/ns3.csv --rngRun=1 --pathLossExponent=2.08 --refDistance=100 --refLoss=103.139 \
  --adrDutyCycleBudget=3 --adrTxPowerPaperRule=false > $D/ns3.log 2>&1
awk -F, 'NR>1 && !($5==7 && $7==1) {o++; if ($6<14) b++} END {printf "ns-3 regula oprita: in afara (SF7,1): %d, sub 14 dBm: %d\n", o, b}' $D/ns3_nodes.csv
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib
F=/home/andrei/dev/omnet/flora/src; I=/home/andrei/dev/omnet/inet4.4/src
cd /home/andrei/dev/omnet/flora/simulations/examples
opp_run -u Cmdenv -c General -r 0 -f redus_n100_ue_adropt_dense1k_pow.ini -n ".:..:$F:$I" -l $F/flora -l $I/INET \
  --sim-time-limit=13000s --output-scalar-file=$D/flora.sca --output-vector-file=$D/flora.vec \
  '--**.networkServer.app[0].enableFEC=false' '--**.loRaNodes[*].app[0].enableFecEncoder=false' \
  '--**.networkServer.app[0].adrOptTxPowerPaperRule=false' > $D/flora.log 2>&1
grep "^par .*networkServer.app\[0\] adrOptTxPowerPaperRule" $D/flora.sca
awk '$1=="scalar" && $2 ~ /loRaNodes\[[0-9]+\]\.app\[0\]$/ {
       if ($3=="finalSF") sf[$2]=$4; if ($3=="finalNbTrans") nb[$2]=$4; if ($3=="finalTP") tp[$2]=$4 }
     END { for (m in sf) if (!(sf[m]==7 && nb[m]==1)) { o++; if (tp[m]<14) b++ }
           printf "FLoRa regula oprita: in afara (SF7,1): %d, sub 14 dBm: %d\n", o, b }' $D/flora.sca
