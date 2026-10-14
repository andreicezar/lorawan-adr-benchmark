#==============================================================================
# SHARED BASE for the channel-effects grid (adropt_ned_chan_{ray,shadow,both}.ini).
# Everything except: output filenames, enableRayleighFading, sigma — those live
# in the 3 small inis that include this file (OMNeT ini: first match wins, so
# the channel lines come BEFORE this include).
#
# Axes: dist {1000,2500,4000} x nED {1,10,50,100,200} x ngw {1,2,4,8}
#       x adrMethod {adropt,adrttn} x fec=true x repeat=3 -> 360 runs per ini.
# Mirrors ns-3 fastrun-channelgrid.sh. 300 frames, deterministic even-spaced
# ED timing, initialSF=12 (realistic; NOTE: at nED=200 FLoRa's known downlink
# starvation applies — see ~/dev/scripturi/downlink_starvation/README.md).
#==============================================================================
network = flora.simulations.LoRaNetworkTest
cmdenv-express-mode = true
**.cmdenv-log-level = off

**.dist              = ${dist=1000,2500,4000}
**.numberOfNodes     = ${nED=1,10,50,100,200}
**.numberOfGateways  = ${ngw=1,2,4,8}
**.networkServer.app[0].adrMethod    = ${adrMethod="adropt","adrttn"}
**.networkServer.app[0].enableADRopt = ${adrMethod} == "adropt"
**.networkServer.app[0].enableFEC    = ${fec=true}

**.numberOfPacketsToSend = 300
**.timeToNextPacket  = 300s
# DETERMINISTIC even-spaced staggering; 10s base REQUIRED (SimpleLoRaApp spins
# on timeToFirstPacket <= 5).
**.loRaNodes[*].app[0].timeToFirstPacket = 10s + 300s * ancestorIndex(1) / ${nED}

simtime-resolution = -11
sim-time-limit = 95000s
repeat = 3
**.maxTransmissionDuration = 4s
**.energyDetection = -110dBm
**.vector-recording = false

**.constraintAreaMinX = -5000m
**.constraintAreaMinY = -5000m
**.constraintAreaMinZ = 0m
**.constraintAreaMaxX = 5000m
**.constraintAreaMaxY = 5000m
**.constraintAreaMaxZ = 100m

# GATEWAYS — ring at the swept distance; EDs co-located at origin
**.loRaGW[*].numUdpApps = 1
**.loRaGW[*].packetForwarder.localPort = 2000
**.loRaGW[*].packetForwarder.destPort = 1000
**.loRaGW[*].packetForwarder.destAddresses = "networkServer"
**.loRaGW[*].packetForwarder.indexNumber = 0
**.LoRaGWNic.radio.iAmGateway = true
**.loRaGW[*].**.initFromDisplayString = false
**.loRaGW[*].**.initialX = ${dist}m * cos(2 * 3.141592653589793 * ancestorIndex(1) / ${ngw})
**.loRaGW[*].**.initialY = ${dist}m * sin(2 * 3.141592653589793 * ancestorIndex(1) / ${ngw})
**.loRaGW[*].**.initialZ = 15m

**.loRaNodes[*].**.initFromDisplayString = false
**.loRaNodes[*].**.initialX = 0m
**.loRaNodes[*].**.initialY = 0m
**.loRaNodes[*].**.initialZ = 0m

# LORA RADIO INITIAL STATE
**.loRaNodes[*].**.initialLoRaSF = 12
**.loRaNodes[*].**.initialLoRaTP = 14dBm
**.loRaNodes[*].**.initialLoRaCF = 868.1MHz
**.loRaNodes[*].**initialLoRaBW = 125kHz
**.loRaNodes[*].**initialLoRaCR = 1
**.loRaNodes[*].**.initialUseHeader = true
**.loRaNodes[*].app[0].numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.numberOfChannels = 3
**.loRaNodes[*].LoRaNic.mac.baseCF = 868.1MHz

# CHANNEL — REAL log-distance path loss (calibrated); fading/sigma set by the
# including ini.
**.LoRaMedium.pathLossType = "LoRaLogNormalShadowing"
**.gamma = 2.08
**.d0 = 100m
**.PL_d0_db = 103.139dB
**.fixedTxPowerDbm = 14

# NETWORK SERVER ADRopt + FEC (identical to the SNR sweep)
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

# APPLICATION TRAFFIC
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

# ENERGY / RADIO / CLOUD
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
