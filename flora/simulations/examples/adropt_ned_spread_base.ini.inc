#==============================================================================
# SHARED BASE for the SPREAD (heterogeneous) multi-ED study.
# EDs at FROZEN RANDOM positions (uniform disc R=4000 m, seed=20260705) — the
# same positions in both simulators, generated ONCE:
#   ~/dev/scripturi/ned_topology/gen_spread_topology.py  ->  spread_eds/gws.ini.inc (FLoRa)
#                                              ->  spread_topology.csv    (ns-3)
# Each ED has its OWN distance/SNR (352..3991 m): ADRopt must assign per-ED
# configs; near-far, capture and mixed-SF contention appear.
#
# Channel (fading/sigma), output filenames and repeat live in the small inis
# that include this file (adropt_ned_spread_{none,both}.ini).
# Axes: nED {10,50,100,200} x ngw {1,2,4,8} x adrMethod {adropt,adrttn} -> 32 cfgs.
#==============================================================================
network = flora.simulations.LoRaNetworkTest
cmdenv-express-mode = true
**.cmdenv-log-level = off

**.numberOfNodes     = ${nED=10,50,100,200}
**.numberOfGateways  = ${ngw=1,2,4,8}
# NOTE: the adrMethod axis + enableADRopt line live in the INCLUDING ini
# (OMNeT forbids redefining an iteration variable, and the A/B variant
# adropt_ned_spread_bothvar.ini restricts the axis to adropt only).
**.networkServer.app[0].enableFEC    = ${fec=true}

**.numberOfPacketsToSend = 300
**.timeToNextPacket  = 300s
# DETERMINISTIC even-spaced staggering; 10s base REQUIRED (SimpleLoRaApp spins
# on timeToFirstPacket <= 5).
**.loRaNodes[*].app[0].timeToFirstPacket = 10s + 300s * ancestorIndex(1) / ${nED}

simtime-resolution = -11
sim-time-limit = 95000s
**.maxTransmissionDuration = 4s
**.energyDetection = -110dBm
**.vector-recording = false

**.constraintAreaMinX = -4500m
**.constraintAreaMinY = -4500m
**.constraintAreaMinZ = 0m
**.constraintAreaMaxX = 4500m
**.constraintAreaMaxY = 4500m
**.constraintAreaMaxZ = 100m

#==============================================================================
# POSITIONS — frozen spread topology (EDs random disc; GW centre/ring)
#==============================================================================
**.loRaGW[*].numUdpApps = 1
**.loRaGW[*].packetForwarder.localPort = 2000
**.loRaGW[*].packetForwarder.destPort = 1000
**.loRaGW[*].packetForwarder.destAddresses = "networkServer"
**.loRaGW[*].packetForwarder.indexNumber = 0
**.LoRaGWNic.radio.iAmGateway = true
**.loRaGW[*].**.initFromDisplayString = false
include /home/andrei/dev/scripturi/ned_topology/spread_gws.ini.inc

**.loRaNodes[*].**.initFromDisplayString = false
include /home/andrei/dev/scripturi/ned_topology/spread_eds.ini.inc

#==============================================================================
# LORA RADIO INITIAL STATE
#==============================================================================
**.loRaNodes[*].**.initialLoRaSF = 12
**.loRaNodes[*].**.initialLoRaTP = 14dBm
**.loRaNodes[*].**.initialLoRaCF = 868.1MHz
**.loRaNodes[*].**initialLoRaBW = 125kHz
**.loRaNodes[*].**initialLoRaCR = 1
**.loRaNodes[*].**.initialUseHeader = true
**.loRaNodes[*].app[0].numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.baseCF = 868.1MHz

#==============================================================================
# CHANNEL — REAL log-distance path loss; fading/sigma set by the including ini
#==============================================================================
**.LoRaMedium.pathLossType = "LoRaLogNormalShadowing"
**.gamma = 2.08
**.d0 = 100m
**.PL_d0_db = 103.139dB
**.fixedTxPowerDbm = 14

#==============================================================================
# NETWORK SERVER ADRopt + FEC (identical to the SNR sweep)
#==============================================================================
**.networkServer.numApps = 1
**.networkServer.**.evaluateADRinServer = true
**.networkServer.app[0].typename = "NetworkServerApp"
**.networkServer.app[0].destPort = 2000
**.networkServer.app[0].localPort = 1000
**.networkServer.app[0].adrOptHistoryRange = 20
**.networkServer.app[0].adrOptMinTxPower = 2dBm
**.networkServer.app[0].adrOptMaxTxPower = 14dBm
**.networkServer.app[0].adrOptEnablePowerControl = false
**.networkServer.app[0].adrOptMinNbTrans = 1
**.networkServer.app[0].adrOptMaxNbTrans = 3
**.networkServer.app[0].adrOptPerTarget = 0.01
**.networkServer.app[0].adrOptFecPerTarget = 0.3
**.networkServer.app[0].adrOptPayloadSize = 15B
**.networkServer.app[0].adroptOptimizeTxPower = false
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
**.loRaNodes[*].app[0].enableFecEncoder = ${fec}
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
