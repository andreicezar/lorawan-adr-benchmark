#==============================================================================
# Shared body for the no-FEC t/eta sweep. Included by the three thin inis:
#   adropt_dense1k_nofec_tsweep.ini    t swept,   eta = 0
#   adropt_dense1k_nofec_etasweep.ini  eta swept, floor disabled
#   adropt_dense1k_nofec_ref.ini       neither correction, plus ADR-TTN
#
# Everything the three share lives here: the frozen dense1k topology, the
# channel, the SF7/TP2 start and the FEC-off traffic. Only the swept axis and
# the output file names differ, and those stay in the thin inis so the batch
# runner (which scans for ${var=...}) counts the runs correctly.
#
# perMax auto-selects to the no-FEC target 0.01 because enableFEC=false.
#==============================================================================
network = flora.simulations.LoRaNetworkTest
cmdenv-express-mode = true
**.cmdenv-log-level = off

**.numberOfNodes     = 1000
**.numberOfGateways  = ${ngw=1}
**.networkServer.app[0].enableFEC = false

**.numberOfPacketsToSend = 200
**.timeToNextPacket  = 300s
**.loRaNodes[*].app[0].timeToFirstPacket = 10s + 300s * ancestorIndex(1) / 1000

simtime-resolution = -11
sim-time-limit = 65000s
repeat = 3
**.maxTransmissionDuration = 4s
**.energyDetection = -110dBm
**.vector-recording = false

**.constraintAreaMinX = -1500m
**.constraintAreaMinY = -1500m
**.constraintAreaMinZ = 0m
**.constraintAreaMaxX = 1500m
**.constraintAreaMaxY = 1500m
**.constraintAreaMaxZ = 100m

#==============================================================================
# POSITIONS — frozen dense1k topology
#==============================================================================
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

#==============================================================================
# LORA RADIO INITIAL STATE — SF7/TP2 start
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

#==============================================================================
# CHANNEL — Rayleigh + log-normal shadowing σ=3.57
#==============================================================================
**.LoRaMedium.pathLossType = "LoRaLogNormalShadowing"
**.gamma = 2.08
**.d0 = 100m
**.PL_d0_db = 103.139dB
**.sigma = 3.57
**.enableRayleighFading = true
**.fixedTxPowerDbm = 14

#==============================================================================
# NETWORK SERVER — no FEC; ADRopt arm carries eta2 + NbTrans floor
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
# APPLICATION TRAFFIC — FEC encoder off
#==============================================================================
**.loRaNodes[*].**.evaluateADRinNode = true
**.loRaNodes[*].numApps = 1
**.loRaNodes[*].app[0].typename = "SimpleLoRaApp"
**.loRaNodes[*].app[0].dataSize = 15B
**.loRaNodes[*].app[0].confirmedData = false
**.loRaNodes[*].app[0].nbTransRepetitionDelay = 0s
**.loRaNodes[*].app[0].enableFecEncoder = false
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
