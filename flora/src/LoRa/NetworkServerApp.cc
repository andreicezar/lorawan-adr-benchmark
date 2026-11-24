//
// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU Lesser General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
// 
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU Lesser General Public License for more details.
// 
// You should have received a copy of the GNU Lesser General Public License
// along with this program.  If not, see http://www.gnu.org/licenses/.
// 

#include "NetworkServerApp.h"
//#include "inet/networklayer/ipv4/IPv4Datagram.h"
//#include "inet/networklayer/contract/ipv4/IPv4ControlInfo.h"
#include "inet/networklayer/common/L3AddressTag_m.h"
#include "inet/transportlayer/common/L4PortTag_m.h"
#include "inet/transportlayer/contract/udp/UdpControlInfo_m.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/common/ModuleAccess.h"
#include "inet/applications/base/ApplicationPacket_m.h"

#include "inet/networklayer/common/L3Tools.h"
#include "inet/networklayer/ipv4/Ipv4Header_m.h"

#include <cmath>
#include <limits>

namespace flora {

Define_Module(NetworkServerApp);


void NetworkServerApp::initialize(int stage)
{
    if (stage == 0) {
        ASSERT(recvdPackets.size()==0);
        LoRa_ServerPacketReceived = registerSignal("LoRa_ServerPacketReceived");
        localPort = par("localPort");
        destPort = par("destPort");
        adrMethod = par("adrMethod").stdstringValue();

        // Trace vectors (NS)
        trace_ns_rx_addr.setName("trace_ns_rx_addr");
        trace_ns_rx_seq.setName("trace_ns_rx_seq");
        trace_ns_accept_addr.setName("trace_ns_accept_addr");
        trace_ns_accept_seq.setName("trace_ns_accept_seq");
        trace_ns_reject_oldseq_addr.setName("trace_ns_reject_oldseq_addr");
        trace_ns_reject_oldseq_seq.setName("trace_ns_reject_oldseq_seq");
        trace_ns_merge_duplicate_addr.setName("trace_ns_merge_duplicate_addr");
        trace_ns_merge_duplicate_seq.setName("trace_ns_merge_duplicate_seq");

        // ADRopt decision trace
        trace_adropt_addr.setName("trace_adropt_addr");
        trace_adropt_sf.setName("trace_adropt_sf");
        trace_adropt_nbtrans.setName("trace_adropt_nbtrans");
        trace_adropt_tp.setName("trace_adropt_tp");
        trace_adropt_predPER.setName("trace_adropt_predPER");
        trace_adropt_perCurrent.setName("trace_adropt_perCurrent");
        trace_adropt_snrHatBest.setName("trace_adropt_snrHatBest");
        trace_adropt_snrApproxMax.setName("trace_adropt_snrApproxMax");
        trace_adropt_perTarget.setName("trace_adropt_perTarget");

        // FEC trace
        trace_fec_recovered_addr.setName("trace_fec_recovered_addr");
        trace_fec_recovered_count.setName("trace_fec_recovered_count");
    } else if (stage == INITSTAGE_APPLICATION_LAYER) {
        startUDP();
        sigAppPacketSent = registerSignal("LoRa_AppPacketSent");
        sigAppSourcePacketSent = registerSignal("LoRa_AppSourcePacketSent");
        getSimulation()->getSystemModule()->subscribe("LoRa_AppPacketSent", this);
        getSimulation()->getSystemModule()->subscribe("LoRa_AppSourcePacketSent", this);
        evaluateADRinServer = par("evaluateADRinServer");
        adrDeviceMargin = par("adrDeviceMargin");
        adrFloraCombining = par("adrFloraCombining").stdstringValue();
        if (adrFloraCombining != "max" && adrFloraCombining != "avg")
            throw cRuntimeError("adrFloraCombining must be \"max\" or \"avg\", not \"%s\"", adrFloraCombining.c_str());

        // ADRopt-specific parameters (legacy names — still authoritative).
        adroptHistoryRange = par("adroptHistoryRange");
        adroptPerMax = par("adroptPerMax");
        adroptMinTxPowerDbm = par("adroptMinTxPowerDbm");
        adroptMaxTxPowerDbm = par("adroptMaxTxPowerDbm");
        adroptTxPowerStepDbm = par("adroptTxPowerStepDbm");
        adroptAllowTxPowerReduction = par("adroptAllowTxPowerReduction");
        adroptOptimizeTxPower = par("adroptOptimizeTxPower");

        // ADRopt+FEC parameters (new aliases). When enableADRopt=true these
        // override the legacy values; otherwise they have no effect.
        enableADRopt = par("enableADRopt");
        enableFEC = par("enableFEC");
        adrOptMinNbTrans = par("adrOptMinNbTrans");
        adrOptMaxNbTrans = par("adrOptMaxNbTrans");
        adrOptPayloadSizeBytes = par("adrOptPayloadSize").intValue();

        // SNR-feedback calibration / diagnostics (FL-2 / FL-3).
        adrOptTrueSnr = par("adrOptTrueSnr");
        adrOptNoiseFloorDbm = par("adrOptNoiseFloorDbm");
        adrOptWarmupFrames = par("adrOptWarmupFrames");
        adrOptLogSnrFeed = par("adrOptLogSnrFeed");
        adroptDecisionPeriod = par("adrOptDecisionPeriod");
        adroptAlwaysSendDecision = par("adrOptAlwaysSendDecision");
        adrTtnCadence = par("adrTtnCadence");

        if (enableADRopt) {
            // Force ADRopt selection and override legacy ranges.
            adrMethod = "adropt";
            adroptHistoryRange = par("adrOptHistoryRange");
            // PER target depends on whether FEC is active. With FEC the
            // ceiling is permissive (paper: 0.3); without FEC use a stricter
            // target (paper §V suggests this scales with the FEC algorithm).
            adroptPerMax = enableFEC ? par("adrOptFecPerTarget").doubleValue()
                                     : par("adrOptPerTarget").doubleValue();
            adroptMinTxPowerDbm = par("adrOptMinTxPower").doubleValue();
            adroptMaxTxPowerDbm = par("adrOptMaxTxPower").doubleValue();
            adroptAllowTxPowerReduction = par("adrOptEnablePowerControl");
            adroptMarginEta = par("adrOptMarginEta").doubleValue();
            adroptTxPowerPerRatio = par("adrOptTxPowerPerRatio").doubleValue();
            adroptTxPowerPaperRule = par("adrOptTxPowerPaperRule");
            adroptNbTransFloorPer = par("adrOptNbTransFloorPer").doubleValue();
            adroptDutyCycleBudgetS = par("adrOptDutyCycleBudget").doubleValueInUnit("s");
            adroptDutyCyclePayloadBytes = par("adrOptDutyCyclePayload").intValue();

            EV << "[ADRopt] enabled."
               << " HistoryRange=" << adroptHistoryRange
               << " PERtarget=" << adroptPerMax
               << " (FEC=" << (enableFEC ? "on" : "off") << ")"
               << " TxPower=[" << adroptMinTxPowerDbm << ".." << adroptMaxTxPowerDbm << "]dBm"
               << " NbTrans=[" << adrOptMinNbTrans << ".." << adrOptMaxNbTrans << "]" << endl;
        }

        // Instantiate GF(256) FEC decoder if requested.
        if (enableFEC) {
            fecDecoder = std::make_unique<FecDecoder>(256);
            fecDecoder->setRecoveryCallback(
                [this](int deviceIndex, uint16_t seq, const std::vector<uint8_t>& payload) {
                    // Source payloads are deterministic (SimpleLoRaApp::
                    // sendFecSourceFrame), so every emitted source can be
                    // checked: a mismatch means encoder and decoder disagree
                    // on a coded frame (as with the 32-source window).
                    for (size_t i = 0; i < payload.size(); ++i) {
                        if (payload[i] != static_cast<uint8_t>((seq * 0x9E3779B1u + i) & 0xFF)) {
                            fecGf256PayloadMismatch++;
                            break;
                        }
                    }
                    // Gated on warmup so this (the DER-after-FEC numerator)
                    // shares the post-warmup domain with the source-sent
                    // denominator and with LoRa_NS_DER.
                    if (simTime() >= getSimulation()->getWarmupPeriod()) {
                        fecGf256RecoveredCount[deviceIndex]++;
                        if (deviceIndex >= 0 && deviceIndex < (int)knownNodes.size()) {
                            trace_fec_recovered_addr.record(
                                knownNodes[deviceIndex].srcAddr.getInt());
                        }
                        // Record the number of sources recovered in this
                        // event (always 1 — the GF(256) decoder emits once
                        // per distinct source). Summing this vector per
                        // node yields total recovered sources.
                        trace_fec_recovered_count.record(1);
                    }
                    EV << "[FEC-GF256] recovered deviceIdx=" << deviceIndex
                       << " seq=" << seq << endl;
                });
            EV << "[FEC] GF(256) decoder initialized." << endl;
        }

        receivedRSSI.setName("Received RSSI");
        totalReceivedPackets = 0;
        for(int i=0;i<6;i++)
        {
            counterUniqueReceivedPacketsPerSF[i] = 0;
            counterOfSentPacketsFromNodesPerSF[i] = 0;
        }
    }
}


void NetworkServerApp::startUDP()
{
    socket.setOutputGate(gate("socketOut"));
    const char *localAddress = par("localAddress");
    socket.bind(*localAddress ? L3AddressResolver().resolve(localAddress) : L3Address(), localPort);
}


void NetworkServerApp::handleMessage(cMessage *msg)
{
    if (msg->arrivedOn("socketIn")) {
        auto pkt = check_and_cast<Packet *>(msg);
        const auto &frame  = pkt->peekAtFront<LoRaMacFrame>();
        if (frame == nullptr)
            throw cRuntimeError("Header error type");

        // Trace: packet arrived at Network Server
        trace_ns_rx_addr.record(frame->getTransmitterAddress().getInt());
        trace_ns_rx_seq.record(frame->getSequenceNumber());
        //LoRaMacFrame *frame = check_and_cast<LoRaMacFrame *>(msg);
        if (simTime() >= getSimulation()->getWarmupPeriod())
        {
            totalReceivedPackets++;
        }
        processLoraMACPacket(pkt);
    }
    else if(msg->isSelfMessage()) {
        processScheduledPacket(msg);
    }
}

void NetworkServerApp::processLoraMACPacket(Packet *pk)
{
    const auto & frame = pk->peekAtFront<LoRaMacFrame>();
    if(isPacketProcessed(frame))
    {
        // Trace: reached NS but rejected (already processed / old sequence)
        trace_ns_reject_oldseq_addr.record(frame->getTransmitterAddress().getInt());
        trace_ns_reject_oldseq_seq.record(frame->getSequenceNumber());
        delete pk;
        return;
    }
    // Only accepted frames update per-node state (seq watermark, SNIR/RSSI
    // history): NbTrans repetitions rejected above must not feed ADR history
    // or the unique-packet counter a second time.
    updateKnownNodes(pk);
    addPktToProcessingTable(pk);
}

void NetworkServerApp::finish()
{
    recordScalar("LoRa_NS_DER", double(counterUniqueReceivedPackets)/counterOfSentPacketsFromNodes);

    for(uint i=0;i<knownNodes.size();i++)
    {
        delete knownNodes[i].historyAllSNIR;
        delete knownNodes[i].historyAllRSSI;
        delete knownNodes[i].receivedSeqNumber;
        delete knownNodes[i].calculatedSNRmargin;
        recordScalar("Send ADR for node", knownNodes[i].numberOfSentADRPackets);
    }
    for (std::map<int,int>::iterator it=numReceivedPerNode.begin(); it != numReceivedPerNode.end(); ++it)
    {
        const std::string stringScalar = "numReceivedFromNode " + std::to_string(it->first);
        recordScalar(stringScalar.c_str(), it->second);
    }

    receivedRSSI.recordAs("receivedRSSI");
    recordScalar("totalReceivedPackets", totalReceivedPackets);
    recordScalar("uniqueReceivedPackets", counterUniqueReceivedPackets);
    recordScalar("sentPacketsFromNodes", counterOfSentPacketsFromNodes);

    // GF(256) decoder stats.
    if (enableFEC && fecDecoder) {
        int totalGf256Recovered = 0;
        for (auto& kv : fecGf256RecoveredCount)
            totalGf256Recovered += kv.second;
        recordScalar("FEC_gf256_total_recovered", totalGf256Recovered);
        recordScalar("FEC_gf256_source_sent", counterOfSentSourcePackets);
        recordScalar("FEC_gf256_payload_mismatch", fecGf256PayloadMismatch);
        // DER-after-FEC = sources made available to the app / sources sent.
        // The decoder emits exactly once per distinct source sequence —
        // whether received directly (SOURCE frame ingested as a trivial
        // equation) or reconstructed from CODED frames — so
        // totalGf256Recovered already IS (direct + FEC-recovered) sources.
        // The denominator counts SOURCE frames only; CODED redundancy
        // frames are overhead and excluded. (The previous formula added
        // counterUniqueReceivedPackets, double-counting every directly
        // received source and crediting received CODED frames, over a
        // denominator inflated by CODED sends.)
        if (counterOfSentSourcePackets > 0) {
            double derAfterFecGf256 = std::min(1.0,
                double(totalGf256Recovered)
                / double(counterOfSentSourcePackets));
            recordScalar("LoRa_NS_DER_after_FEC_gf256", derAfterFecGf256);
        } else {
            recordScalar("LoRa_NS_DER_after_FEC_gf256", 0.0);
        }
    }

    while(!receivedPackets.empty()) {
        receivedPackets.back().endOfWaiting->removeControlInfo();
        delete receivedPackets.back().rcvdPacket;
        if (receivedPackets.back().endOfWaiting && receivedPackets.back().endOfWaiting->isScheduled()) {
            cancelAndDelete(receivedPackets.back().endOfWaiting);
        }
        else
            delete receivedPackets.back().endOfWaiting;
        receivedPackets.pop_back();
    }

    knownNodes.clear();
    receivedPackets.clear();

    recordScalar("counterUniqueReceivedPacketsPerSF SF7", counterUniqueReceivedPacketsPerSF[0]);
    recordScalar("counterUniqueReceivedPacketsPerSF SF8", counterUniqueReceivedPacketsPerSF[1]);
    recordScalar("counterUniqueReceivedPacketsPerSF SF9", counterUniqueReceivedPacketsPerSF[2]);
    recordScalar("counterUniqueReceivedPacketsPerSF SF10", counterUniqueReceivedPacketsPerSF[3]);
    recordScalar("counterUniqueReceivedPacketsPerSF SF11", counterUniqueReceivedPacketsPerSF[4]);
    recordScalar("counterUniqueReceivedPacketsPerSF SF12", counterUniqueReceivedPacketsPerSF[5]);
    if (counterOfSentPacketsFromNodesPerSF[0] > 0)
        recordScalar("DER SF7", double(counterUniqueReceivedPacketsPerSF[0]) / counterOfSentPacketsFromNodesPerSF[0]);
    else
        recordScalar("DER SF7", 0);

    if (counterOfSentPacketsFromNodesPerSF[1] > 0)
        recordScalar("DER SF8", double(counterUniqueReceivedPacketsPerSF[1]) / counterOfSentPacketsFromNodesPerSF[1]);
    else
        recordScalar("DER SF8", 0);

    if (counterOfSentPacketsFromNodesPerSF[2] > 0)
        recordScalar("DER SF9", double(counterUniqueReceivedPacketsPerSF[2]) / counterOfSentPacketsFromNodesPerSF[2]);
    else
        recordScalar("DER SF9", 0);

    if (counterOfSentPacketsFromNodesPerSF[3] > 0)
        recordScalar("DER SF10", double(counterUniqueReceivedPacketsPerSF[3]) / counterOfSentPacketsFromNodesPerSF[3]);
    else
        recordScalar("DER SF10", 0);

    if (counterOfSentPacketsFromNodesPerSF[4] > 0)
        recordScalar("DER SF11", double(counterUniqueReceivedPacketsPerSF[4]) / counterOfSentPacketsFromNodesPerSF[4]);
    else
        recordScalar("DER SF11", 0);

    if (counterOfSentPacketsFromNodesPerSF[5] > 0)
        recordScalar("DER SF12", double(counterUniqueReceivedPacketsPerSF[5]) / counterOfSentPacketsFromNodesPerSF[5]);
    else
        recordScalar("DER SF12", 0);
}

bool NetworkServerApp::isPacketProcessed(const Ptr<const LoRaMacFrame> &pkt)
{
    // A copy of this (node, seq) still waiting in the processing table is NOT
    // "processed": addPktToProcessingTable() must merge it (multi-gateway copy
    // arriving within the 1.2 s wait window).
    for(const auto & elem : receivedPackets) {
        const auto &pending = elem.rcvdPacket->peekAtFront<LoRaMacFrame>();
        if(pending->getTransmitterAddress() == pkt->getTransmitterAddress()
           && pending->getSequenceNumber() == pkt->getSequenceNumber())
            return false;
    }
    // Watermark check must be >=, not >: LoRaWAN NbTrans repetitions reuse the
    // SAME sequence number and arrive after RX2 (~2 s), i.e. after the wait
    // window already closed. With the old strict '>' every repetition was
    // counted as a new unique packet (LoRa_NS_DER up to NbTrans× inflated, and
    // ADR saw duplicate history entries). updateKnownNodes() is only called
    // for accepted frames, so the first copy is not self-rejected here.
    for(const auto & elem : knownNodes) {
        if(elem.srcAddr == pkt->getTransmitterAddress()) {
            if(elem.lastSeqNoProcessed >= pkt->getSequenceNumber()) return true;
        }
    }
    return false;
}

void NetworkServerApp::updateKnownNodes(Packet* pkt)
{
    const auto & frame = pkt->peekAtFront<LoRaMacFrame>();
    bool nodeExist = false;
    for(auto &elem : knownNodes)
    {
        if(elem.srcAddr == frame->getTransmitterAddress()) {
            nodeExist = true;
            if(elem.lastSeqNoProcessed < frame->getSequenceNumber()) {
                elem.lastSeqNoProcessed = frame->getSequenceNumber();
            }
            break;
        }
    }

    if(nodeExist == false)
    {
        knownNode newNode;
        newNode.srcAddr= frame->getTransmitterAddress();
        newNode.lastSeqNoProcessed = frame->getSequenceNumber();
        newNode.framesFromLastADRCommand = 0;
        newNode.numberOfSentADRPackets = 0;
        newNode.historyAllSNIR = new cOutVector;
        newNode.historyAllSNIR->setName("Vector of SNIR per node");
        //newNode.historyAllSNIR->record(pkt->getSNIR());
        newNode.historyAllSNIR->record(math::fraction2dB(frame->getSNIR()));
        newNode.historyAllRSSI = new cOutVector;
        newNode.historyAllRSSI->setName("Vector of RSSI per node");
        newNode.historyAllRSSI->record(frame->getRSSI());
        newNode.receivedSeqNumber = new cOutVector;
        newNode.receivedSeqNumber->setName("Received Sequence number");
        newNode.calculatedSNRmargin = new cOutVector;
        newNode.calculatedSNRmargin->setName("Calculated SNRmargin in ADR");
        knownNodes.push_back(newNode);
    }
}

void NetworkServerApp::addPktToProcessingTable(Packet* pkt)
{
    const auto & frame = pkt->peekAtFront<LoRaMacFrame>();
    bool packetExists = false;
    for(auto &elem : receivedPackets)
    {
        const auto &frameAux = elem.rcvdPacket->peekAtFront<LoRaMacFrame>();
        if(frameAux->getTransmitterAddress() == frame->getTransmitterAddress() && frameAux->getSequenceNumber() == frame->getSequenceNumber())
        {
            packetExists = true;

            // Trace: duplicate reception of the same uplink from another GW
            trace_ns_merge_duplicate_addr.record(frame->getTransmitterAddress().getInt());
            trace_ns_merge_duplicate_seq.record(frame->getSequenceNumber());

            const auto& networkHeader = getNetworkProtocolHeader(pkt);
            const L3Address& gwAddress = networkHeader->getSourceAddress();
            elem.possibleGateways.emplace_back(gwAddress, frame->getSNIR(), frame->getRSSI());
            delete pkt;
            break;
        }
    }
    if(packetExists == false)
    {
        receivedPacket rcvPkt;
        rcvPkt.rcvdPacket = pkt;
        rcvPkt.endOfWaiting = new cMessage("endOfWaitingWindow");
        rcvPkt.endOfWaiting->setControlInfo(pkt);
        const auto& networkHeader = getNetworkProtocolHeader(pkt);
        const L3Address& gwAddress = networkHeader->getSourceAddress();
        rcvPkt.possibleGateways.emplace_back(gwAddress, frame->getSNIR(), frame->getRSSI());
        EV << "Added " << gwAddress << " " << frame->getSNIR() << " " << frame->getRSSI() << endl;
        scheduleAt(simTime() + 1.2, rcvPkt.endOfWaiting);
        receivedPackets.push_back(rcvPkt);
    }
}

void NetworkServerApp::processScheduledPacket(cMessage* selfMsg)
{
    auto pkt = check_and_cast<Packet *>(selfMsg->removeControlInfo());
    const auto & frame = pkt->peekAtFront<LoRaMacFrame>();

    if (simTime() >= getSimulation()->getWarmupPeriod())
    {
        // Trace: packet accepted/processed at NS
        trace_ns_accept_addr.record(frame->getTransmitterAddress().getInt());
        trace_ns_accept_seq.record(frame->getSequenceNumber());
        counterUniqueReceivedPacketsPerSF[frame->getLoRaSF()-7]++;
    }
    L3Address pickedGateway;
    double SNIRinGW = -99999999999;
    double RSSIinGW = -99999999999;
    int packetNumber;
    int nodeNumber;
    for(uint i=0;i<receivedPackets.size();i++)
    {
        const auto &frameAux = receivedPackets[i].rcvdPacket->peekAtFront<LoRaMacFrame>();
        if(frameAux->getTransmitterAddress() == frame->getTransmitterAddress() && frameAux->getSequenceNumber() == frame->getSequenceNumber())        {
            packetNumber = i;
            nodeNumber = frame->getTransmitterAddress().getInt();
            if (numReceivedPerNode.count(nodeNumber-1)>0)
            {
                ++numReceivedPerNode[nodeNumber-1];
            } else {
                numReceivedPerNode[nodeNumber-1] = 1;
            }

            for(uint j=0;j<receivedPackets[i].possibleGateways.size();j++)
            {
                if(SNIRinGW < std::get<1>(receivedPackets[i].possibleGateways[j]))
                {
                    RSSIinGW = std::get<2>(receivedPackets[i].possibleGateways[j]);
                    SNIRinGW = std::get<1>(receivedPackets[i].possibleGateways[j]);
                    pickedGateway = std::get<0>(receivedPackets[i].possibleGateways[j]);
                }
            }
        }
    }
    emit(LoRa_ServerPacketReceived, true);
    if (simTime() >= getSimulation()->getWarmupPeriod())
    {
        counterUniqueReceivedPackets++;
    }
    receivedRSSI.collect(frame->getRSSI());

    // ADRopt needs per-gateway SNR history — fold every GW that heard
    // this frame into the node's rolling window. Keep the window size
    // aligned with adroptHistoryRange.
    int matchedNodeIndex = -1;
    if(evaluateADRinServer && adrMethod == "adropt")
    {
        for(uint k=0; k<knownNodes.size(); ++k)
        {
            auto &elem = knownNodes[k];
            if(elem.srcAddr != frame->getTransmitterAddress())
                continue;

            matchedNodeIndex = (int)k;
            if(elem.firstSeqNoSeen < 0)
                elem.firstSeqNoSeen = frame->getSequenceNumber();
            elem.totalReceivedPackets++;

            // FL-2 steady-state warmup gate: ignore the first N received
            // frames per node before feeding ADRopt's SNR/PER history.
            if (elem.totalReceivedPackets <= adrOptWarmupFrames)
                break;

            // SNR calibration offset (FL-3 fix). frame->getSNIR() is the
            // margin above the per-SF sensitivity, not a true SNR. Convert
            // to a true SNR vs the thermal noise floor:
            //   trueSNR = margin + sensitivity(SF) - noiseFloor
            const int rxSf = frame->getLoRaSF();
            const int sfIdx = std::min(std::max(rxSf - 7, 0), 5);
            const double snrCalibOffset = adrOptTrueSnr
                ? (snrCalibSensitivityDbm[sfIdx] - adrOptNoiseFloorDbm)
                : 0.0;

            // Paper §IV: append ONE shared-history entry for this network
            // uplink, holding the per-gateway SNR of every GW that heard it.
            std::map<L3Address, double> frameSnrs;
            for(const auto &gwObs : receivedPackets[packetNumber].possibleGateways)
            {
                const L3Address &gwAddr = std::get<0>(gwObs);
                double snrLin = std::get<1>(gwObs);
                double snrDbRaw = math::fraction2dB(snrLin);
                double snrDb = snrDbRaw + snrCalibOffset;
                if (adrOptLogSnrFeed) {
                    std::cout << "[ADRopt-SNRfeed] t=" << simTime()
                       << " node=" << frame->getTransmitterAddress().getInt()
                       << " seq=" << frame->getSequenceNumber()
                       << " SF=" << rxSf
                       << " reportedSNIR_dB=" << snrDbRaw
                       << " calibOffset_dB=" << snrCalibOffset
                       << " fedToADRopt_dB=" << snrDb << std::endl;
                }
                // Keep the best SNR if the same GW appears twice for one frame.
                auto it = frameSnrs.find(gwAddr);
                if (it == frameSnrs.end() || snrDb > it->second)
                    frameSnrs[gwAddr] = snrDb;
            }
            elem.adroptChHistory.push_back(std::move(frameSnrs));
            while((int)elem.adroptChHistory.size() > adroptHistoryRange)
                elem.adroptChHistory.pop_front();
            // Rolling log of sequence numbers — same window, for network PER.
            elem.adroptSeqWindow.push_back(frame->getSequenceNumber());
            while((int)elem.adroptSeqWindow.size() > adroptHistoryRange)
                elem.adroptSeqWindow.pop_front();
            break;
        }
    }

    // GF(256) FEC decoder: ingest SOURCE or CODED frames.
    if (enableFEC && fecDecoder)
    {
        if (matchedNodeIndex < 0) {
            for (uint k = 0; k < knownNodes.size(); ++k) {
                if (knownNodes[k].srcAddr == frame->getTransmitterAddress()) {
                    matchedNodeIndex = (int)k;
                    break;
                }
            }
        }
        if (matchedNodeIndex >= 0) {
            // Extract FEC fields from the app-layer packet.
            auto pktCopy = pkt->dup();
            pktCopy->trimFront();
            auto macHdr = pktCopy->removeAtFront<LoRaMacFrame>();
            if (pktCopy->getDataLength() > B(0)) {
                auto appPkt = pktCopy->peekAtFront<LoRaAppPacket>();
                int fecType = appPkt->getFecType();
                uint16_t baseFcnt = appPkt->getFecBaseFcnt();
                int winSz = appPkt->getFecWindowSize();

                // Extract payload bytes.
                size_t payloadLen = appPkt->getFecPayloadArraySize();
                std::vector<uint8_t> payload(payloadLen);
                for (size_t i = 0; i < payloadLen; ++i)
                    payload[i] = appPkt->getFecPayload(i);

                if (fecType == 0) {
                    // SOURCE frame
                    fecDecoder->ingestSourceFrame(matchedNodeIndex, baseFcnt, payload);
                } else {
                    // CODED frame
                    fecDecoder->ingestCodedFrame(matchedNodeIndex, baseFcnt,
                                                 static_cast<uint8_t>(winSz), payload);
                }
            }
            delete pktCopy;
        }
    }

    if(evaluateADRinServer)
    {
        // Feed the max/avg/TTN ADR the same calibrated true-SNR (dB) the
        // ADRopt path uses, NOT the raw linear margin-above-sensitivity SNIR.
        // `SNIRinGW` is a linear power ratio (frame->getSNIR()); the TTN margin
        // formula (SNRmargin = SNR - SFfloorDb - marginDb) is in dB, so feeding
        // the linear ratio was a unit error. Convert to dB and apply the same
        // FL-3 thermal-floor calibration (so TTN, ADRopt and ns-3's
        // AdrComponent all reason about the same true SNR).
        double snrFedToAdr = SNIRinGW;
        if (SNIRinGW > 0.0)
        {
            const int rxSf = frame->getLoRaSF();
            const int sfIdx = std::min(std::max(rxSf - 7, 0), 5);
            // "flora" is FLoRa's own ADR on FLoRa's minimum SNIR (noise = sensitivity + interference), uncalibrated.
            const double calOff = (adrOptTrueSnr && adrMethod != "flora")
                ? (snrCalibSensitivityDbm[sfIdx] - adrOptNoiseFloorDbm) : 0.0;
            snrFedToAdr = math::fraction2dB(SNIRinGW) + calOff;
        }
        evaluateADR(pkt, pickedGateway, snrFedToAdr, RSSIinGW);
    }
    delete receivedPackets[packetNumber].rcvdPacket;
    delete selfMsg;
    receivedPackets.erase(receivedPackets.begin()+packetNumber);
}

void NetworkServerApp::evaluateADR(Packet* pkt, L3Address pickedGateway, double SNIRinGW, double RSSIinGW)
{
    bool sendADR = false;
    bool sendADRAckRep = false;
    bool sendAck = false;
    double SNRm = 0.0; //needed for ADR (defensive init; set per adrMethod below)
    int nodeIndex;

    pkt->trimFront();
    auto frame = pkt->removeAtFront<LoRaMacFrame>();

    const auto & rcvAppPacket = pkt->peekAtFront<LoRaAppPacket>();

    if(rcvAppPacket->getOptions().getADRACKReq())
    {
        sendADRAckRep = true;
    }

    // AFLoRa: if this uplink was tagged as confirmed, schedule an ACK
    // downlink regardless of whether ADR has anything else to say.
    if(frame->getMType() == CONF_DATA_UP)
    {
        sendAck = true;
    }

    for(uint i=0;i<knownNodes.size();i++)
    {
        if(knownNodes[i].srcAddr == frame->getTransmitterAddress())
        {
            knownNodes[i].adrListSNIR.push_back(SNIRinGW);
            knownNodes[i].historyAllSNIR->record(SNIRinGW);
            knownNodes[i].historyAllRSSI->record(RSSIinGW);
            knownNodes[i].receivedSeqNumber->record(frame->getSequenceNumber());
            // ADR-TTN SNR window: keep the last 20 received frames (paper §II,
            // "maximal SNR ... for the last twenty received packets"). The stock
            // FLoRa idiom `if(size==20) pop_front()` runs after the push, so it
            // capped the window at 19 — an off-by-one vs the paper and vs ns-3's
            // AdrComponent::GetMaxSNR (which loops a full historyRange). Use the
            // same `while size > 20` trim as the ADRopt/ttnRxSeqWindow buffers.
            while((int) knownNodes[i].adrListSNIR.size() > 20)
                knownNodes[i].adrListSNIR.pop_front();
            // ADR-TTN PER window (last 20 received seq numbers).
            knownNodes[i].ttnRxSeqWindow.push_back(frame->getSequenceNumber());
            while((int) knownNodes[i].ttnRxSeqWindow.size() > 20)
                knownNodes[i].ttnRxSeqWindow.pop_front();
            knownNodes[i].framesFromLastADRCommand++;

            // ADRopt (Coutaud et al., WiMob 2020, Algo. 1) decides when a
            // downlink is due, on the last 20 frames: once every
            // adroptDecisionPeriod unique received frames (framesFromLastADRCommand
            // counts them), or when the device asks with ADRACKReq. Legacy
            // (adroptDecisionPeriod = 1, results up to 2026-09-28): evaluated on
            // every received uplink once the window is full, sent only on change.
            const bool isAdropt = (adrMethod == "adropt");
            const bool adroptWindowFull = (int) knownNodes[i].adroptSeqWindow.size()
                                              >= adroptHistoryRange;
            bool adroptTrigger = isAdropt && adroptWindowFull
                                 && (adroptDecisionPeriod <= 1
                                     || knownNodes[i].framesFromLastADRCommand
                                            >= adroptDecisionPeriod);
            // Standard ADR (max/avg/adrttn). adrTtnCadence (default): evaluated on
            // every received frame once 20 are in the window, sent only on change
            // or on ADRACKReq, as TTN's handleUplinkADR (the ADR-TTN the paper
            // cites) and ns-3 AdrComponent::TtnCadence. Legacy (false, results up
            // to 2026-09-28): every 20 frames, always sent.
            bool standardTrigger;
            if (isAdropt)
                standardTrigger = (adroptDecisionPeriod > 1)
                                      ? false
                                      : knownNodes[i].framesFromLastADRCommand == 20;
            else if (adrMethod == "flora")   // FLoRa 1.0.0: every 20 frames (or ADRACKReq), always sent
                standardTrigger = knownNodes[i].framesFromLastADRCommand == 20;
            else if (adrTtnCadence)
                standardTrigger = (int) knownNodes[i].adrListSNIR.size() >= 20;
            else
                standardTrigger = knownNodes[i].framesFromLastADRCommand == 20;
            if(adroptTrigger
               || standardTrigger
               || sendADRAckRep == true)
            {
                nodeIndex = i;
                knownNodes[i].framesFromLastADRCommand = 0;
                sendADR = true;
                // Paper §II: ADR-TTN estimates link quality as "the maximal
                // SNR value witnessed for the last twenty received packets".
                // The sweep's adrMethod="adrttn" maps to this max-SNR rule.
                if(adrMethod == "max" || adrMethod == "adrttn")
                {
                    SNRm = *max_element(knownNodes[i].adrListSNIR.begin(), knownNodes[i].adrListSNIR.end());
                }
                if(adrMethod == "avg")
                {
                    double totalSNR = 0;
                    int numberOfFields = 0;
                    for (std::list<double>::iterator it=knownNodes[i].adrListSNIR.begin(); it != knownNodes[i].adrListSNIR.end(); ++it)
                    {
                        totalSNR+=*it;
                        numberOfFields++;
                    }
                    SNRm = totalSNR/numberOfFields;
                }
                if(adrMethod == "adropt")
                {
                    // Arbitrary placeholder — the real decision lives in
                    // evaluateADROpt below; SNRm is unused on this branch.
                    SNRm = 0.0;
                }
                if(adrMethod == "flora")
                {
                    // FLoRa 1.0.0 kept at most 19 values (push, then pop_front at 20): the last 19 here.
                    auto first = knownNodes[i].adrListSNIR.begin();
                    if(knownNodes[i].adrListSNIR.size() == 20)
                        ++first;
                    if(adrFloraCombining == "avg")
                    {
                        double totalSNR = 0;
                        int numberOfFields = 0;
                        for(auto it = first; it != knownNodes[i].adrListSNIR.end(); ++it)
                        {
                            totalSNR += *it;
                            numberOfFields++;
                        }
                        SNRm = totalSNR/numberOfFields;
                    }
                    else
                        SNRm = *max_element(first, knownNodes[i].adrListSNIR.end());
                }
            }

        }
    }

    if(sendADR || sendADRAckRep || sendAck)
    {
        auto mgmtPacket = makeShared<LoRaAppPacket>();
        mgmtPacket->setMsgType(TXCONFIG);

        if(sendADR)
        {
            LoRaOptions newOptions;
            bool optionsReady = false;

            if(adrMethod == "adropt")
            {
                // Paper-faithful optimal (SF, NbTrans, PTx) search.
                optionsReady = evaluateADROpt(nodeIndex, frame, newOptions);
                if(!optionsReady)
                {
                    // No change needed — do not emit a LinkADR on this pass.
                    sendADR = false;
                }
            }
            else if(adrMethod == "flora")
            {
                // The server ADR of FLoRa 1.0.0, unchanged up to 1.3.2 (NetworkServerApp::evaluateADR there):
                // round(margin / 3) steps; SF down to 7, then TP -3 dB per step down to 2 dBm; negative
                // steps raise TP by 3 dB up to 14 dBm; SF and TP only; sent at every evaluation.
                double requiredSNR = -20;
                if(frame->getLoRaSF() == 7) requiredSNR = -7.5;
                if(frame->getLoRaSF() == 8) requiredSNR = -10;
                if(frame->getLoRaSF() == 9) requiredSNR = -12.5;
                if(frame->getLoRaSF() == 10) requiredSNR = -15;
                if(frame->getLoRaSF() == 11) requiredSNR = -17.5;
                if(frame->getLoRaSF() == 12) requiredSNR = -20;
                double SNRmargin = SNRm - requiredSNR - adrDeviceMargin;
                knownNodes[nodeIndex].calculatedSNRmargin->record(SNRmargin);
                int Nstep = (int) std::round(SNRmargin/3);
                int calculatedSF = frame->getLoRaSF();
                while(Nstep > 0 && calculatedSF > 7)
                {
                    calculatedSF--;
                    Nstep--;
                }
                double calculatedPowerdBm = math::mW2dBmW(frame->getLoRaTP()) + 30;
                while(Nstep > 0 && calculatedPowerdBm > 2)
                {
                    calculatedPowerdBm-=3;
                    Nstep--;
                }
                if(calculatedPowerdBm < 2) calculatedPowerdBm = 2;
                while(Nstep < 0 && calculatedPowerdBm < 14)
                {
                    calculatedPowerdBm+=3;
                    Nstep++;
                }
                if(calculatedPowerdBm > 14) calculatedPowerdBm = 14;
                // FLoRa 1.0.0 stored the commanded TP as a double; from 1.1.0 the ED applies it through
                // setTP(int), which truncates. The values here sit on the 3 dB integer grid (14, 11, 8, 5,
                // 2), so rounding removes the dBm <-> W round-trip error and keeps 1.0.0's behaviour.
                calculatedPowerdBm = std::round(calculatedPowerdBm);
                newOptions.setLoRaSF(calculatedSF);
                newOptions.setLoRaTP(calculatedPowerdBm);
                optionsReady = true;
            }
            else
            {
                double SNRmargin;
                double requiredSNR;
                if(frame->getLoRaSF() == 7) requiredSNR = -7.5;
                if(frame->getLoRaSF() == 8) requiredSNR = -10;
                if(frame->getLoRaSF() == 9) requiredSNR = -12.5;
                if(frame->getLoRaSF() == 10) requiredSNR = -15;
                if(frame->getLoRaSF() == 11) requiredSNR = -17.5;
                if(frame->getLoRaSF() == 12) requiredSNR = -20;

                SNRmargin = SNRm - requiredSNR - adrDeviceMargin;
                knownNodes[nodeIndex].calculatedSNRmargin->record(SNRmargin);
                // floor() to match the canonical LoRaWAN/TTN ADR and ns-3's
                // AdrComponent (was round(), which over-stepped by half a step).
                int Nstep = (int) std::floor(SNRmargin/3.0);

                // Increase the data rate with each step
                int calculatedSF = frame->getLoRaSF();
                while(Nstep > 0 && calculatedSF > 7)
                {
                    calculatedSF--;
                    Nstep--;
                }

                // Decrease the Tx power by 2 dB per step (EU868 TXPower index
                // step; matches ns-3 AdrComponent) until min reached.
                double calculatedPowerdBm = math::mW2dBmW(frame->getLoRaTP()) + 30;
                while(Nstep > 0 && calculatedPowerdBm > 2)
                {
                    calculatedPowerdBm-=2;
                    Nstep--;
                }
                if(calculatedPowerdBm < 2) calculatedPowerdBm = 2;

                // Increase the Tx power by 2 dB per step, until max reached
                while(Nstep < 0 && calculatedPowerdBm < 14)
                {
                    calculatedPowerdBm+=2;
                    Nstep++;
                }
                if(calculatedPowerdBm > 14) calculatedPowerdBm = 14;

                // Paper §II: ADR-TTN adapts NbTrans in [1,3] — increase if the
                // current PER > 0.3, decrease if PER < 0.05. PER is the network
                // loss over the device's received-sequence window.
                int curNbTrans = knownNodes[nodeIndex].lastIssuedNbTrans > 0
                                     ? knownNodes[nodeIndex].lastIssuedNbTrans : 1;
                double ttnPer = ttnCurrentPer(knownNodes[nodeIndex]);
                int newNbTrans = curNbTrans;
                if(ttnPer > 0.3 && curNbTrans < 3) newNbTrans++;
                else if(ttnPer < 0.05 && curNbTrans > 1) newNbTrans--;
                knownNodes[nodeIndex].lastIssuedNbTrans = newNbTrans;

                newOptions.setLoRaSF(calculatedSF);
                newOptions.setLoRaTP(calculatedPowerdBm);
                newOptions.setLoRaNbTrans(newNbTrans);
                EV << calculatedSF << endl;
                EV << calculatedPowerdBm << endl;
                optionsReady = true;

                // TTN cadence: send only when something changes, or to answer
                // ADRACKReq (ns-3 AdrComponent::TtnCadence does the same).
                const double currentTpDbm = math::mW2dBmW(frame->getLoRaTP()) + 30;
                if (adrTtnCadence && !sendADRAckRep
                    && calculatedSF == frame->getLoRaSF()
                    && std::fabs(calculatedPowerdBm - currentTpDbm) < 1e-6
                    && newNbTrans == curNbTrans)
                {
                    sendADR = false;
                }
            }

            if(optionsReady && sendADR)
                mgmtPacket->setOptions(newOptions);
        }

        // ADRopt may have declined to change anything. If there's also no
        // ADRACKReq and no confirmed-uplink ACK to honour, skip the
        // downlink entirely.
        if(!sendADR && !sendADRAckRep && !sendAck)
        {
            return;
        }

        if(simTime() >= getSimulation()->getWarmupPeriod() && sendADR == true)
        {
            knownNodes[nodeIndex].numberOfSentADRPackets++;
        }

        auto frameToSend = makeShared<LoRaMacFrame>();
        frameToSend->setChunkLength(B(par("headerLength").intValue()));

      //  LoRaMacFrame *frameToSend = new LoRaMacFrame("ADRPacket");

        //frameToSend->encapsulate(mgmtPacket);
        frameToSend->setReceiverAddress(frame->getTransmitterAddress());
        //FIXME: What value to set for LoRa TP
        //frameToSend->setLoRaTP(pkt->getLoRaTP());
        frameToSend->setLoRaTP(math::dBmW2mW(14));
        frameToSend->setLoRaCF(frame->getLoRaCF());
        frameToSend->setLoRaSF(frame->getLoRaSF());
        frameToSend->setLoRaBW(frame->getLoRaBW());
        // AFLoRa: stamp the ACK flag on the downlink so the ED MAC clears
        // its ACKPending state on reception.
        frameToSend->setMType(sendAck ? CONF_DATA_DOWN : UCONF_DATA_DOWN);
        frameToSend->setAck(sendAck);

        auto pktAux = new Packet("ADRPacket");
        mgmtPacket->setChunkLength(B(par("headerLength").intValue()));

        pktAux->insertAtFront(mgmtPacket);
        pktAux->insertAtFront(frameToSend);
        socket.sendTo(pktAux, pickedGateway, destPort);

    }
    //delete pkt;
}

void NetworkServerApp::receiveSignal(cComponent *source, simsignal_t signalID, intval_t value, cObject *details)
{
    if (simTime() < getSimulation()->getWarmupPeriod())
        return;

    if (signalID == sigAppSourcePacketSent)
    {
        // FEC SOURCE frame only (gf256 mode). Tracked separately so the
        // DER-after-FEC denominator excludes CODED redundancy frames.
        counterOfSentSourcePackets++;
        return;
    }

    // LoRa_AppPacketSent: every app frame (SOURCE + CODED + non-FEC).
    counterOfSentPacketsFromNodes++;
    counterOfSentPacketsFromNodesPerSF[value-7]++;
}

// ADR-TTN network PER over the device's received-sequence window: the
// fraction of the (minSeq..maxSeq) span that did NOT arrive. Same definition
// ADRopt uses (paper §III: PER = loss ratio ED↔NS). Returns 0 if too few
// samples to estimate.
double NetworkServerApp::ttnCurrentPer(const knownNode& node) const
{
    const auto& w = node.ttnRxSeqWindow;
    if(w.size() < 2) return 0.0;
    int minSeq = w.front(), maxSeq = w.front();
    for(int s : w) { if(s < minSeq) minSeq = s; if(s > maxSeq) maxSeq = s; }
    int span = maxSeq - minSeq + 1;
    if(span <= 0) return 0.0;
    double per = 1.0 - (double) w.size() / (double) span;
    if(per < 0.0) per = 0.0;
    if(per > 0.99) per = 0.99;
    return per;
}

// =====================================================================
// ADRopt (Coutaud, Heusse, Tourancheau — WiMob 2020) controller.
// Ported from the ns-3 AdrOptComponent implementation. The algorithm:
//   1. Estimate current PER from the FCnt span across the last
//      `historyRange` received packets, factoring in NbTrans.
//   2. Derive `sizeS` = effective number of observations, then
//      `snrApproxMax` = midpoint of the 90 % CI of the max-order-statistic
//      of an Exp(1) distribution.
//   3. For every gateway that has seen this node in the window, estimate
//      the mean SNR as (max observed SNR) - snrApproxMax.
//   4. Enumerate (SF, NbTrans, TxPower) and pick the config with
//      minimum ToA whose predicted PER <= PERtarget.
//      PERtarget tightens when measured PER overshoots PERmax.
//   5. TxPower is only reduced once the picked (SF, NbTrans) == (7, 1);
//      otherwise it's held at the device's current value.
// =====================================================================
// LoRa time on air (s) for the duty-cycle budget (adrOptDutyCycleBudget): Semtech
// AN1200.13, BW 125 kHz, CR 4/5, explicit header, CRC on, 8-symbol preamble, low data
// rate optimisation at SF11-12. Identical to ns-3 AdrOptComponent LoraToaSeconds.
static double adroptLoraToaSeconds(int sf, int payloadBytes)
{
    const double tSym = std::pow(2.0, sf) / 125000.0;
    const int de = (sf >= 11) ? 1 : 0;
    const double num = 8.0 * payloadBytes - 4.0 * sf + 28.0 + 16.0;
    const double nPayload = 8.0 + std::max(std::ceil(num / (4.0 * (sf - 2 * de))) * 5.0, 0.0);
    return (8.0 + 4.25 + nPayload) * tSym;
}

bool NetworkServerApp::evaluateADROpt(int nodeIndex,
                                      const Ptr<const LoRaMacFrame>& frame,
                                      LoRaOptions& outOptions)
{
    knownNode &node = knownNodes[nodeIndex];

    // --- Step 1. Current PER from FCnt span ---
    // Paper: PER ≈ 1 - received/sent over the history window.
    // A physical repetition carries the same FCnt as the first copy so
    // FLORA's `isPacketProcessed` already counts repetitions as one
    // logical packet — consistent with the paper.
    const int currentSF = frame->getLoRaSF();
    const double currentTpDbm = math::mW2dBmW(frame->getLoRaTP()) + 30;

    int nbTransCurrent = node.lastIssuedNbTrans > 0 ? node.lastIssuedNbTrans : 1;

    // Seed last-issued trackers on first sighting.
    if (node.lastIssuedSF < 0) {
        node.lastIssuedSF = currentSF;
        node.lastIssuedTxPowerDbm = currentTpDbm;
    }

    int seqSpan = 0;
    int windowReceived = (int) node.adroptSeqWindow.size();
    if (windowReceived >= 2) {
        seqSpan = node.adroptSeqWindow.back() - node.adroptSeqWindow.front() + 1;
    } else {
        seqSpan = std::max(1, windowReceived);
    }
    double perCurrent = 0.0;
    if (seqSpan > 0) {
        perCurrent = 1.0 - (double) windowReceived / (double) seqSpan;
    }
    if (perCurrent < 0.0) perCurrent = 0.0;
    if (perCurrent > 0.99) perCurrent = 0.99;

    // Adaptive snrHat margin (0 when adrOptMarginEta==0 = stock ADRopt):
    // integral feedback on measured-vs-target PER, compensating the
    // Rayleigh-only FER model's optimism under shadowing. Measured PER comes
    // from FCnt gaps, so it is immune to the received-only-window censoring
    // that defeats open-loop variance estimation. Mirrors ns-3
    // AdrOptComponent::UpdateAdaptiveMargin (handoff §9).
    if (adroptMarginEta > 0.0) {
        node.adroptAdaptiveMarginDb += adroptMarginEta * (perCurrent - adroptPerMax);
        if (node.adroptAdaptiveMarginDb < 0.0)  node.adroptAdaptiveMarginDb = 0.0;
        if (node.adroptAdaptiveMarginDb > 12.0) node.adroptAdaptiveMarginDb = 12.0;
    }

    // --- Step 2. SNR midpoint of 90 % CI of Exp(1) max-order-statistic ---
    double denom = 1.0 - std::min(perCurrent, 0.99);
    double sizeS = std::max(adroptHistoryRange / denom * nbTransCurrent, 2.0);
    double lo = -std::log(1.0 - std::pow(0.95, 1.0 / sizeS));
    double hi = -std::log(1.0 - std::pow(0.05, 1.0 / sizeS));
    double snrApproxMax = (10.0 * std::log10(lo) + 10.0 * std::log10(hi)) / 2.0;

    // --- Step 3. Per-gateway mean SNR estimate: max - snrApproxMax ---
    // Paper §IV: ChHistoryGW(SNRmax) — each gateway's max SNR taken over the
    // SHARED last-HistoryRange network-frame window, so it spans the same
    // transmissions as the network-PER-based sizeS correction above.
    if (node.adroptChHistory.empty())
        return false;

    std::map<L3Address, double> perGwMax;
    for (const auto &frameSnrs : node.adroptChHistory) {
        for (const auto &kv : frameSnrs) {
            auto it = perGwMax.find(kv.first);
            if (it == perGwMax.end() || kv.second > it->second)
                perGwMax[kv.first] = kv.second;
        }
    }

    struct GwEst { double snrHat; };
    std::vector<GwEst> gwEstimates;
    gwEstimates.reserve(perGwMax.size());
    for (auto &kv : perGwMax) {
        gwEstimates.push_back({kv.second - snrApproxMax - node.adroptAdaptiveMarginDb});
    }
    if (gwEstimates.empty())
        return false;

    // --- Step 4. Enumerate (SF, NbTrans, TxPower) ---
    // PER target: tighten when we've overshot PERmax.
    double perTarget = adroptPerMax;
    if (perCurrent > adroptPerMax)
        perTarget = std::max(0.01, adroptPerMax - (perCurrent - adroptPerMax));

    // SNR demodulation floor per SF (paper §III): -20 + (12-SF)*2.5 dB.
    auto snrFloor = [](int sf) -> double {
        return -20.0 + (12 - sf) * 2.5;
    };

    struct Candidate {
        int sf;
        int nbTrans;
        double txPowerDbm;
        double per;
        double toa;   // proportional to 2^(SF-7) * NbTrans
    };
    Candidate best {12, adrOptMaxNbTrans, adroptMaxTxPowerDbm, 1.0, std::numeric_limits<double>::infinity()};
    bool found = false;
    // adrOptTxPowerPaperRule bookkeeping: the minimum-ToA configuration at maximum
    // power (ties: lower predicted PER, then lower SF, as in ns-3), and the feasible
    // powers of (SF7, NbTrans=1): the lowest, and the lowest not below the current one.
    Candidate bestAtMax = best, low71 = best, keep71 = best;
    bool foundAtMax = false, found71 = false, foundKeep71 = false;

    // Reference TX power used for snrHat — the power of the current frame.
    const double refTpDbm = currentTpDbm;

    // When adroptOptimizeTxPower is false, search only at current PTx
    // (paper: "we consider a constant PTx"). When true, search the full range.
    std::vector<double> ptxSteps;
    if (adroptOptimizeTxPower) {
        for (double p = adroptMaxTxPowerDbm; p >= adroptMinTxPowerDbm - 1e-9; p -= adroptTxPowerStepDbm)
            ptxSteps.push_back(p);
    } else {
        ptxSteps.push_back(refTpDbm);
    }

    // Fix B (handoff §): if the ED's measured PER exceeds the configured
    // threshold, raise the effective minimum NbTrans to 2. Forces temporal
    // diversity for EDs whose loss the Rayleigh-only cost function otherwise
    // dismisses. adroptNbTransFloorPer = 1.0 (default) → floor never fires.
    int effectiveMinNbTrans = adrOptMinNbTrans;
    if (perCurrent > adroptNbTransFloorPer && effectiveMinNbTrans < 2)
        effectiveMinNbTrans = std::min(2, adrOptMaxNbTrans);

    for (int sf = 7; sf <= 12; ++sf) {
        for (int nbTrans = effectiveMinNbTrans; nbTrans <= adrOptMaxNbTrans; ++nbTrans) {
            // adrOptDutyCycleBudget > 0: skip configurations whose airtime per
            // uplink period does not fit the duty-cycle budget.
            if (adroptDutyCycleBudgetS > 0.0
                && adroptLoraToaSeconds(sf, adroptDutyCyclePayloadBytes) * nbTrans > adroptDutyCycleBudgetS + 1e-9)
                continue;
            for (double tp : ptxSteps)
            {
                // Aggregate PER across gateways, with NbTrans repetitions.
                double per = 1.0;
                double floorDb = snrFloor(sf);
                for (auto &g : gwEstimates) {
                    double snrAtTp = g.snrHat + (tp - refTpDbm);
                    // FER per frame per GW under Rayleigh fading:
                    //   FER = 1 - exp(-10^((floor - snr)/10))
                    double arg = std::pow(10.0, (floorDb - snrAtTp) / 10.0);
                    double fer = 1.0 - std::exp(-arg);
                    if (fer < 0.0) fer = 0.0;
                    if (fer > 1.0) fer = 1.0;
                    per *= std::pow(fer, nbTrans);
                }

                if (per > perTarget)
                    continue;

                double toa = std::pow(2.0, sf - 7) * nbTrans;
                if (adroptTxPowerPaperRule) {
                    if (std::fabs(tp - adroptMaxTxPowerDbm) < 1e-9
                        && (!foundAtMax || toa < bestAtMax.toa - 1e-9
                            || (std::fabs(toa - bestAtMax.toa) <= 1e-9 && per < bestAtMax.per - 1e-15))) {
                        bestAtMax = {sf, nbTrans, tp, per, toa};
                        foundAtMax = true;
                    }
                    if (sf == 7 && nbTrans == 1) {
                        if (!found71 || tp < low71.txPowerDbm) {
                            low71 = {sf, nbTrans, tp, per, toa};
                            found71 = true;
                        }
                        if (tp >= currentTpDbm - 1e-6 && (!foundKeep71 || tp < keep71.txPowerDbm)) {
                            keep71 = {sf, nbTrans, tp, per, toa};
                            foundKeep71 = true;
                        }
                    }
                }
                bool better = false;
                if (!found) better = true;
                else if (toa < best.toa - 1e-9) better = true;
                else if (std::fabs(toa - best.toa) <= 1e-9 && tp < best.txPowerDbm - 1e-9) better = true;

                if (better) {
                    best = {sf, nbTrans, tp, per, toa};
                    found = true;
                }
            }
        }
    }

    // --- Step 5. Fallback if nothing satisfies the target ---
    if (!found && adroptDutyCycleBudgetS > 0.0) {
        // adrOptDutyCycleBudget: the most robust configuration that fits the
        // budget (lowest predicted PER at the current TX power), searched from
        // the robust end so that ties keep the more robust one. TX power is
        // then handled below exactly as for the stock fallback.
        // Mirrors ns-3 AdrOptComponent fallback with DutyCycleAirtimeBudget.
        best = {12, 1, adroptMaxTxPowerDbm, 2.0, std::pow(2.0, 5)};
        for (int sf = 12; sf >= 7; --sf) {
            for (int nbTrans = adrOptMaxNbTrans; nbTrans >= effectiveMinNbTrans; --nbTrans) {
                if (adroptLoraToaSeconds(sf, adroptDutyCyclePayloadBytes) * nbTrans > adroptDutyCycleBudgetS + 1e-9)
                    continue;
                double per = 1.0;
                for (auto &g : gwEstimates) {
                    double arg = std::pow(10.0, (snrFloor(sf) - g.snrHat) / 10.0);
                    double fer = 1.0 - std::exp(-arg);
                    if (fer < 0.0) fer = 0.0;
                    if (fer > 1.0) fer = 1.0;
                    per *= std::pow(fer, nbTrans);
                }
                if (per < best.per)
                    best = {sf, nbTrans, adroptMaxTxPowerDbm, per, std::pow(2.0, sf - 7) * nbTrans};
            }
        }
        if (best.per > 1.0) best.per = 1.0;
    }
    else if (!found) {
        best = {12, adrOptMaxNbTrans, adroptMaxTxPowerDbm, 1.0,
                std::pow(2.0, 5) * adrOptMaxNbTrans};
    }

    // Defer TX-power reduction until the picked (SF, NbTrans) == (7, 1).
    // For every other config, hold the device's current TX power to mirror
    // the paper's "reduce power only when already at max data rate".
    // (SF7,NbTrans=1) branch: apply the measured-PER guard (handoff §8 fix A).
    double selectedTp = best.txPowerDbm;
    if (adroptOptimizeTxPower && adroptTxPowerPaperRule) {
        // adrOptTxPowerPaperRule (2026-10-05): (SF, NbTrans) chosen at maximum power;
        // maximum power for every configuration except (SF7, NbTrans=1); there the
        // lowest power that still meets the target, unless the measured-PER guard
        // blocks a reduction below the current power. A configuration feasible at some
        // power is feasible at the maximum one, so foundAtMax holds whenever found does;
        // the fallback (!found) already uses the maximum power.
        // Mirrors ns-3 AdrOptComponent TxPowerPaperRule.
        selectedTp = adroptMaxTxPowerDbm;
        if (found && foundAtMax) {
            best = bestAtMax;
            if (best.sf == 7 && best.nbTrans == 1 && adroptAllowTxPowerReduction && found71) {
                Candidate chosen = low71;
                const bool guardBlocks = adroptTxPowerPerRatio < 1.0
                    && low71.txPowerDbm < currentTpDbm - 1e-6
                    && perCurrent >= adroptTxPowerPerRatio * adroptPerMax;
                if (guardBlocks && foundKeep71)
                    chosen = keep71;
                best = chosen;
                selectedTp = chosen.txPowerDbm;
            }
        }
    }
    else if (!(best.sf == 7 && best.nbTrans == 1)) {
        if (adroptAllowTxPowerReduction) {
            // Cap at current level — allow increase, forbid decrease.
            if (selectedTp < currentTpDbm)
                selectedTp = currentTpDbm;
        } else {
            selectedTp = currentTpDbm;
        }
    } else if (adroptTxPowerPerRatio < 1.0
               && selectedTp < currentTpDbm
               && perCurrent >= adroptTxPowerPerRatio * adroptPerMax) {
        // Guard: only reduce TP when measured PER is comfortably below
        // target (< ratio * PERmax). Rayleigh-only FER model is optimistic
        // under shadowing; use ground-truth PER to gate power savings.
        selectedTp = currentTpDbm;
    }

    // --- Diagnostic (Phase 1): record SNR estimate + target on EVERY decision
    // (not just config changes) so the overshoot can be localized. snrHatBest
    // = most optimistic per-GW mean-SNR estimate driving the aggregate PER.
    if (simTime() >= getSimulation()->getWarmupPeriod()) {
        double snrHatBest = -std::numeric_limits<double>::infinity();
        for (auto &g : gwEstimates)
            if (g.snrHat > snrHatBest) snrHatBest = g.snrHat;
        trace_adropt_snrHatBest.record(snrHatBest);
        trace_adropt_snrApproxMax.record(snrApproxMax);
        trace_adropt_perTarget.record(perTarget);
    }

    // --- Emit: legacy only if something changed vs. last-issued config;
    //     periodic decisions answer the device and are sent every time
    //     (adroptAlwaysSendDecision), as in ns-3 AlwaysSendDecision ---
    bool changed = (best.sf != node.lastIssuedSF) ||
                   (best.nbTrans != node.lastIssuedNbTrans) ||
                   (std::fabs(selectedTp - node.lastIssuedTxPowerDbm) > 1e-6);
    const bool send = changed || (adroptDecisionPeriod > 1 && adroptAlwaysSendDecision);

    if (send) {
        node.lastIssuedSF = best.sf;
        node.lastIssuedNbTrans = best.nbTrans;
        node.lastIssuedTxPowerDbm = selectedTp;

        outOptions.setLoRaSF(best.sf);
        outOptions.setLoRaTP(selectedTp);
        outOptions.setLoRaNbTrans(best.nbTrans);

        // Decision trace (port of ns-3 AdrOptDecision trace).
        if (simTime() >= getSimulation()->getWarmupPeriod()) {
            trace_adropt_addr.record(node.srcAddr.getInt());
            trace_adropt_sf.record(best.sf);
            trace_adropt_nbtrans.record(best.nbTrans);
            trace_adropt_tp.record(selectedTp);
            trace_adropt_predPER.record(best.per);
            trace_adropt_perCurrent.record(perCurrent);
        }

        EV << "[ADRopt] node=" << node.srcAddr
           << " perCurrent=" << perCurrent
           << " perTarget=" << perTarget
           << " snrApproxMax=" << snrApproxMax
           << " => SF=" << best.sf
           << " NbTrans=" << best.nbTrans
           << " TxPower=" << selectedTp << " dBm"
           << " predPER=" << best.per << endl;
    }

    return send;
}

} //namespace inet

