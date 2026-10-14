#!/usr/bin/env bash
# Generate the 4 dense1k real-world FLoRa inis (SF12/TP14 start, no FEC,
# ED duty cycle ON, ngw axis {1,2,4}).
set -euo pipefail
cd /home/andrei/dev/omnet/flora/simulations/examples

make_ini() {
  local arm="$1" adrMethod="$2" enableOpt="$3" eta="$4" floor="$5" powctl="$6" optpow="$7" guard="$8"
  cat > "adropt_dense1k_rw_${arm}.ini" <<EOF
[General]
#==============================================================================
# DENSE1K REAL-WORLD ARM: ${arm}
# Production-like configuration: devices join at SF12/14 dBm (over-provisioned;
# ADR must DESCEND), no inter-packet FEC (none deployed in production), ED
# duty cycle ENFORCED (EU868 1%), GW axis {1,2,4} (real networks overlap).
# GWs for ngw>1 sit on the frozen 2000 m ring (spread-generator convention,
# identical to ns-3 dense1k_topology.csv).
# 3 reps x ngw {1,2,4} = 9 runs.
#==============================================================================
network = flora.simulations.LoRaNetworkTest

output-vector-file = ../results/dense1k_rw_${arm}-gw\${ngw}-rep\${repetition}.vec
output-scalar-file = ../results/dense1k_rw_${arm}-gw\${ngw}-rep\${repetition}.sca
cmdenv-express-mode = true
**.cmdenv-log-level = off

**.numberOfNodes     = 1000
**.numberOfGateways  = \${ngw=1,2,4}
**.networkServer.app[0].adrMethod    = "${adrMethod}"
**.networkServer.app[0].enableADRopt = ${enableOpt}
**.networkServer.app[0].enableFEC    = \${fec=false}
**.networkServer.app[0].adrOptMarginEta       = ${eta}
**.networkServer.app[0].adrOptNbTransFloorPer = ${floor}
**.networkServer.app[0].adrOptTxPowerPerRatio = ${guard}

**.numberOfPacketsToSend = 200
**.timeToNextPacket  = 300s
**.loRaNodes[*].app[0].timeToFirstPacket = 10s + 300s * ancestorIndex(1) / 1000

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

**.loRaGW[*].numUdpApps = 1
**.loRaGW[*].packetForwarder.localPort = 2000
**.loRaGW[*].packetForwarder.destPort = 1000
**.loRaGW[*].packetForwarder.destAddresses = "networkServer"
**.loRaGW[*].packetForwarder.indexNumber = 0
**.LoRaGWNic.radio.iAmGateway = true
**.loRaGW[*].**.initFromDisplayString = false
include /home/andrei/dev/scripturi/ned_topology/dense1k_gws.ini.inc

**.loRaNodes[*].**.initFromDisplayString = false
include /home/andrei/dev/scripturi/ned_topology/dense1k_eds.ini.inc

#============================== REAL-WORLD START ==============================
**.loRaNodes[*].**.initialLoRaSF = 12
**.loRaNodes[*].**.initialLoRaTP = 14dBm
**.loRaNodes[*].**.initialLoRaCF = 868.1MHz
**.loRaNodes[*].**initialLoRaBW = 125kHz
**.loRaNodes[*].**initialLoRaCR = 1
**.loRaNodes[*].**.initialUseHeader = true
**.loRaNodes[*].app[0].numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.baseCF = 868.1MHz
# ED duty cycle ENFORCED (EU868 1%) — matches ns-3 SetRegion(EU); handoff caveat 8
**.loRaNodes[*].LoRaNic.mac.dutyCycleEnabled = true
**.loRaNodes[*].LoRaNic.mac.dutyCyclePercent = 1.0

**.LoRaMedium.pathLossType = "LoRaLogNormalShadowing"
**.gamma = 2.08
**.d0 = 100m
**.PL_d0_db = 103.139dB
**.sigma = 3.57
**.enableRayleighFading = true
**.fixedTxPowerDbm = 14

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
  echo "wrote adropt_dense1k_rw_${arm}.ini"
}

#        arm     adrMethod  enableOpt eta  floor powctl optpow guard
make_ini stock   adropt     true      0    1.0   false  false  1.0
make_ini nbeta   adropt     true      2.0  0.05  false  false  1.0
make_ini all     adropt     true      2.0  0.05  true   true   0.3
make_ini adrttn  adrttn     false     0    1.0   false  false  1.0
