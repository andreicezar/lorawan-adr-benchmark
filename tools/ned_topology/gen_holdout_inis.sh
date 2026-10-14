#!/usr/bin/env bash
# Generate the HELD-OUT validation inis (FLoRa).
#
# PURPOSE: the fix parameters (eta=2, NbTrans-floor t=0.05, TP-guard r=0.3) were
# all selected by sweeping on dense1k, then reported on dense1k. That is an
# overfitting exposure. This scenario applies those parameters — FROZEN, no
# sweeping — to a topology they were never tuned on:
#   dense1k : 1000 EDs, 1 km disc, seed 20260705, median link ~700 m
#   holdout :  500 EDs, 2 km disc, seed 20260721, median link 1415 m
# Half the density, double the radius, independent seed.
#
# *** DO NOT SWEEP ANY FIX PARAMETER ON THIS SCENARIO. ***
# Doing so destroys its value as held-out evidence. Run once, report once.
#
# Everything else matches dense1k so topology/density is the ONLY changed
# variable: SF7/TP2 start, Rayleigh + shadowing sigma=3.57, 200 pkts @300 s,
# 1 GW, 3 sub-channels. FEC is an axis (both headline claims get tested).
#
# 4 arms x fec{false,true} x 3 reps = 24 runs.
set -euo pipefail
EX=/home/andrei/dev/omnet/flora/simulations/examples

make_ini() {
  local arm="$1" adrMethod="$2" enableOpt="$3" eta="$4" floor="$5" ratio="$6" powctl="$7" optpow="$8"
  cat > "$EX/adropt_holdout_${arm}.ini" <<EOF
[General]
#==============================================================================
# HELD-OUT VALIDATION — arm: ${arm}
#
# Frozen fix parameters applied to a topology they were NEVER tuned on
# (500 EDs, 2 km disc, seed 20260721). Tests whether the dense1k-derived
# settings generalise. DO NOT sweep any fix parameter here.
#
# fec {false,true} x 3 reps = 6 runs per arm.
#==============================================================================
network = flora.simulations.LoRaNetworkTest

output-vector-file = ../results/holdout_${arm}-fec\${fec}-rep\${repetition}.vec
output-scalar-file = ../results/holdout_${arm}-fec\${fec}-rep\${repetition}.sca
cmdenv-express-mode = true
**.cmdenv-log-level = off

**.numberOfNodes     = 500
**.numberOfGateways  = \${ngw=1}
**.networkServer.app[0].adrMethod    = "${adrMethod}"
**.networkServer.app[0].enableADRopt = ${enableOpt}
**.networkServer.app[0].enableFEC    = \${fec=false,true}
**.networkServer.app[0].adrOptMarginEta       = ${eta}
**.networkServer.app[0].adrOptNbTransFloorPer = ${floor}
**.networkServer.app[0].adrOptTxPowerPerRatio = ${ratio}

**.numberOfPacketsToSend = 200
**.timeToNextPacket  = 300s
# Deterministic even-spaced staggering across one interval (500 EDs here).
**.loRaNodes[*].app[0].timeToFirstPacket = 10s + 300s * ancestorIndex(1) / 500

simtime-resolution = -11
sim-time-limit = 65000s
repeat = 3
**.maxTransmissionDuration = 4s
**.energyDetection = -110dBm
**.vector-recording = false

**.constraintAreaMinX = -2500m
**.constraintAreaMinY = -2500m
**.constraintAreaMinZ = 0m
**.constraintAreaMaxX = 2500m
**.constraintAreaMaxY = 2500m
**.constraintAreaMaxZ = 100m

#==============================================================================
# POSITIONS — frozen HELD-OUT topology (500 EDs, 2 km disc, seed 20260721)
#==============================================================================
**.loRaGW[*].numUdpApps = 1
**.loRaGW[*].packetForwarder.localPort = 2000
**.loRaGW[*].packetForwarder.destPort = 1000
**.loRaGW[*].packetForwarder.destAddresses = "networkServer"
**.loRaGW[*].packetForwarder.indexNumber = 0
**.LoRaGWNic.radio.iAmGateway = true
**.loRaGW[*].**.initFromDisplayString = false
include /home/andrei/dev/scripturi/ned_topology/holdout_gws.ini.inc

**.loRaNodes[*].**.initFromDisplayString = false
include /home/andrei/dev/scripturi/ned_topology/holdout_eds.ini.inc

#==============================================================================
# LORA RADIO INITIAL STATE — SF7/TP2 start (identical to dense1k)
#==============================================================================
**.loRaNodes[*].**.initialLoRaSF = 7
**.loRaNodes[*].**.initialLoRaTP = 2dBm
**.loRaNodes[*].**.initialLoRaCF = 868.1MHz
**.loRaNodes[*].**initialLoRaBW = 125kHz
**.loRaNodes[*].**initialLoRaCR = 1
**.loRaNodes[*].**.initialUseHeader = true
**.loRaNodes[*].app[0].numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.baseCF = 868.1MHz
**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true
**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1.0

#==============================================================================
# CHANNEL — identical to dense1k (Rayleigh + log-normal shadowing sigma=3.57)
#==============================================================================
**.LoRaMedium.pathLossType = "LoRaLogNormalShadowing"
**.gamma = 2.08
**.d0 = 100m
**.PL_d0_db = 103.139dB
**.sigma = 3.57
**.enableRayleighFading = true
**.fixedTxPowerDbm = 14

#==============================================================================
# NETWORK SERVER — frozen fix parameters for this arm
#==============================================================================
**.networkServer.numApps = 1
**.networkServer.**.evaluateADRinServer = true
**.networkServer.app[0].typename = "NetworkServerApp"
**.networkServer.app[0].destPort = 2000
**.networkServer.app[0].localPort = 1000
**.networkServer.app[0].adrOptHistoryRange = 20
**.networkServer.app[0].adrOptMinTxPower = 2dBm
**.networkServer.app[0].adrOptMaxTxPower = 14dBm
**.networkServer.app[0].adrOptEnablePowerControl = ${powctl}
**.networkServer.app[0].adrOptMinNbTrans = 1
**.networkServer.app[0].adrOptMaxNbTrans = 3
**.networkServer.app[0].adrOptPerTarget = 0.01
**.networkServer.app[0].adrOptFecPerTarget = 0.3
**.networkServer.app[0].adrOptPayloadSize = 15B
**.networkServer.app[0].adroptOptimizeTxPower = ${optpow}
**.networkServer.app[0].adrOptTrueSnr = true

#==============================================================================
# APPLICATION TRAFFIC
#==============================================================================
**.loRaNodes[*].**.evaluateADRinNode = true
**.loRaNodes[*].numApps = 1
**.loRaNodes[*].app[0].typename = "SimpleLoRaApp"
**.loRaNodes[*].app[0].dataSize = 15B
**.loRaNodes[*].app[0].confirmedData = false
**.loRaNodes[*].app[0].nbTransRepetitionDelay = 0s
**.loRaNodes[*].app[0].enableFecEncoder = \${fec}
**.loRaNodes[*].app[0].fecWindowSize = 128
**.loRaNodes[*].app[0].fecRedundancy = 2
**.loRaNodes[*].app[0].fecPayloadSize = 15B

#==============================================================================
# ENERGY / RADIO / CLOUD
#==============================================================================
**.loRaNodes[*].LoRaNic.radio.energyConsumer.typename = "LoRaEnergyConsumer"
**.loRaNodes[*].**.energySourceModule = "^.IdealEpEnergyStorage"
**.loRaNodes[*].LoRaNic.radio.energyConsumer.configFile = xmldoc("../energyConsumptionParameters.xml")
**.radio.radioMediumModule = "LoRaMedium"
**.alohaChannelModel = false
**.minInterferenceTime = 0s
**.displayAddresses = false
LoRaNetworkTest.**.radio.separateTransmissionParts = false
LoRaNetworkTest.**.radio.separateReceptionParts = false
**.ipv4Delayer.config = xmldoc("../cloudDelays.xml")
rng-class = "cMersenneTwister"
EOF
  echo "wrote adropt_holdout_${arm}.ini"
}

#        arm     adrMethod  enableOpt eta  floor ratio powctl optpow
make_ini stock   adropt     true      0    1.0   1.0   false  false
make_ini adrttn  adrttn     false     0    1.0   1.0   false  false
make_ini nbeta   adropt     true      2.0  0.05  1.0   false  false
# 2026-09-25: control de putere FARA garda (r = 1,0 = garda oprita), treapta dintre
# nbeta si all. Nu e o valoare noua a unui parametru de corectie (regula de mai sus
# ramane); separa puterea de garda, ca bratul ns-3 run_holdout.sh `pow`.
make_ini pow     adropt     true      2.0  0.05  1.0   true   true
make_ini all     adropt     true      2.0  0.05  0.3   true   true
