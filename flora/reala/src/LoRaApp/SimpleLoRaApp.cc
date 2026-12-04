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

#include "SimpleLoRaApp.h"
#include "inet/mobility/static/StationaryMobility.h"
#include "../LoRa/LoRaTagInfo_m.h"
#include "../LoRa/LoRaMacFrame_m.h"   // for MType enum (CONF_DATA_UP etc.)
#include "inet/common/packet/Packet.h"
#include "../LoRa/Gf256.h"
#include "../LoRa/FecDecoder.h"        // for FecDecoder::deriveCoefficients / MAX_WINDOW
#include <algorithm>
#include <cmath>


namespace flora {

Define_Module(SimpleLoRaApp);

void SimpleLoRaApp::initialize(int stage)
{
    cSimpleModule::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        std::pair<double,double> coordsValues = std::make_pair(-1, -1);
        cModule *host = getContainingNode(this);
        // Generate random location for nodes if circle deployment type
        if (strcmp(host->par("deploymentType").stringValue(), "circle")==0) {
           coordsValues = generateUniformCircleCoordinates(host->par("maxGatewayDistance").doubleValue(), host->par("gatewayX").doubleValue(), host->par("gatewayY").doubleValue());
           StationaryMobility *mobility = check_and_cast<StationaryMobility *>(host->getSubmodule("mobility"));
           mobility->par("initialX").setDoubleValue(coordsValues.first);
           mobility->par("initialY").setDoubleValue(coordsValues.second);
        }
    }
    else if (stage == INITSTAGE_APPLICATION_LAYER) {
        bool isOperational;
        NodeStatus *nodeStatus = dynamic_cast<NodeStatus *>(findContainingNode(this)->getSubmodule("status"));
        isOperational = (!nodeStatus) || nodeStatus->getState() == NodeStatus::UP;
        if (!isOperational)
            throw cRuntimeError("This module doesn't support starting in node DOWN state");
        // Scenarii reale (flora_reala): traficul pe grupuri; "" lasa codul original neschimbat.
        trafficMode = par("trafficMode").stdstringValue();
        trafficP1 = par("trafficP1").doubleValue();
        trafficP2 = par("trafficP2").doubleValue();
        stopTime = par("stopTime");
        trafficPayload = par("dataSize").intValue();
        if (!trafficMode.empty() && trafficMode != "fix" && trafficMode != "uniform" &&
            trafficMode != "rapid" && trafficMode != "rapid3" && trafficMode != "zinoapte")
            throw cRuntimeError("trafficMode necunoscut: '%s'", trafficMode.c_str());
        const simtime_t trafficStart = par("trafficStart");
        if (!trafficMode.empty() && trafficStart >= SIMTIME_ZERO)
            timeToFirstPacket = trafficStart;
        else
        do {
            timeToFirstPacket = par("timeToFirstPacket");
            EV << "Wylosowalem czas :" << timeToFirstPacket << endl;
            //if(timeToNextPacket < 5) error("Time to next packet must be grater than 3");
        } while(timeToFirstPacket <= 5);

        //timeToFirstPacket = par("timeToFirstPacket");
        sendMeasurements = new cMessage("sendMeasurements");
        scheduleAt(simTime()+timeToFirstPacket, sendMeasurements);

        sentPackets = 0;
        receivedADRCommands = 0;
        numberOfPacketsToSend = par("numberOfPacketsToSend");

        LoRa_AppPacketSent = registerSignal("LoRa_AppPacketSent");
        LoRa_AppSourcePacketSent = registerSignal("LoRa_AppSourcePacketSent");

        //LoRa physical layer parameters
        loRaRadio = check_and_cast<LoRaRadio *>(getParentModule()->getSubmodule("LoRaNic")->getSubmodule("radio"));
        loRaRadio->loRaTP = par("initialLoRaTP").doubleValue();
//        setTP(par("initialLoRaTP").doubleValue());
//        loRaCF = units::values::Hz(par("initialLoRaCF").doubleValue());
        loRaRadio->loRaCF = units::values::Hz(par("initialLoRaCF").doubleValue());
//        loRaSF = par("initialLoRaSF");
        loRaRadio->loRaSF = par("initialLoRaSF");
//        loRaBW = inet::units::values::Hz(par("initialLoRaBW").doubleValue());
        loRaRadio->loRaBW = inet::units::values::Hz(par("initialLoRaBW").doubleValue());
//        loRaCR = par("initialLoRaCR");
        loRaRadio->loRaCR = par("initialLoRaCR");
//        loRaUseHeader = par("initialUseHeader");
        loRaRadio->loRaUseHeader = par("initialUseHeader");
        evaluateADRinNode = par("evaluateADRinNode");

        // ADRopt+FEC: optional inter-repetition delay (.ned default 0).
        nbTransRepetitionDelay = par("nbTransRepetitionDelay").doubleValue();

        // EU868 multi-channel hopping
        numberOfChannels = par("numberOfChannels");
        baseCF = units::values::Hz(par("initialLoRaCF").doubleValue());

        sfVector.setName("SF Vector");
        tpVector.setName("TP Vector");
        crVector.setName("CR Vector");
        nbTransVector.setName("NbTrans Vector");

        // FEC encoder parameters
        fecEnabled = par("enableFecEncoder").boolValue();
        if (fecEnabled) {
            fecWindowSize = par("fecWindowSize");
            if (fecWindowSize < 1 || fecWindowSize > FecDecoder::MAX_WINDOW)
                throw cRuntimeError("fecWindowSize = %d, must be 1..%d (FecDecoder::MAX_WINDOW)",
                                    fecWindowSize, (int)FecDecoder::MAX_WINDOW);
            fecRedundancy = par("fecRedundancy");
            fecPayloadSize = par("fecPayloadSize");
            fecNextSeq = 0;
            fecSinceLastCoded = 0;

            // Parse deterministic SOURCE-drop pattern. Format "every:K[:D]".
            fecDropPattern = par("fecDropPattern").stdstringValue();
            fecDropPeriod = 0;
            fecDropDepth = 0;
            if (!fecDropPattern.empty()) {
                const std::string prefix = "every:";
                if (fecDropPattern.compare(0, prefix.size(), prefix) == 0) {
                    const std::string rest = fecDropPattern.substr(prefix.size());
                    const auto colon = rest.find(':');
                    const std::string kStr =
                        (colon == std::string::npos) ? rest : rest.substr(0, colon);
                    const std::string dStr =
                        (colon == std::string::npos) ? "1" : rest.substr(colon + 1);
                    const int k = std::atoi(kStr.c_str());
                    const int d = std::atoi(dStr.c_str());
                    if (k > 0 && d >= 0 && d <= k) {
                        fecDropPeriod = k;
                        fecDropDepth = d;
                        EV << "[FEC] DropPattern=" << fecDropPattern
                           << " → period=" << fecDropPeriod
                           << " depth=" << fecDropDepth << endl;
                    } else {
                        EV_WARN << "[FEC] DropPattern '" << fecDropPattern
                                << "' invalid (K>0 and 0<=D<=K); ignoring" << endl;
                    }
                } else {
                    EV_WARN << "[FEC] DropPattern '" << fecDropPattern
                            << "' unrecognised format; ignoring" << endl;
                }
            }
        }
    }
}

bool SimpleLoRaApp::shouldDropFecSource(uint16_t seq) const
{
    if (fecDropPeriod <= 0)
        return false;
    return (static_cast<int>(seq) % fecDropPeriod) < fecDropDepth;
}

std::pair<double,double> SimpleLoRaApp::generateUniformCircleCoordinates(double radius, double gatewayX, double gatewayY)
{
    double randomValueRadius = uniform(0,(radius*radius));
    double randomTheta = uniform(0,2*M_PI);

    // generate coordinates for circle with origin at 0,0
    double x = sqrt(randomValueRadius) * cos(randomTheta);
    double y = sqrt(randomValueRadius) * sin(randomTheta);
    // Change coordinates based on coordinate system used in OMNeT, with origin at top left
    x = x + gatewayX;
    y = gatewayY - y;
    std::pair<double,double> coordValues = std::make_pair(x,y);
    return coordValues;
}

void SimpleLoRaApp::finish()
{
    cModule *host = getContainingNode(this);
    StationaryMobility *mobility = check_and_cast<StationaryMobility *>(host->getSubmodule("mobility"));
    Coord coord = mobility->getCurrentPosition();
    recordScalar("positionX", coord.x);
    recordScalar("positionY", coord.y);
    recordScalar("finalTP", getTP());
    recordScalar("finalSF", getSF());
    recordScalar("finalCR", getCR());
    recordScalar("finalNbTrans", nbTrans);
    recordScalar("sentPackets", sentPackets);
    recordScalar("receivedADRCommands", receivedADRCommands);

    if (sendRepetition) {
        cancelAndDelete(sendRepetition);
        sendRepetition = nullptr;
    }
}

void SimpleLoRaApp::handleMessage(cMessage *msg)
{
    if (msg->isSelfMessage()) {
        if (msg == sendMeasurements)
        {
            sendJoinRequest();
            if (simTime() >= getSimulation()->getWarmupPeriod())
                sentPackets++;

            delete msg;
            if (!trafficMode.empty())
            {
                // Scenarii reale: intervalul grupului, fara tabelul pe SF al FLoRa; nu mai
                // programam pachete de la stopTime sau dupa numberOfPacketsToSend.
                sendMeasurements = nullptr;
                if (numberOfPacketsToSend == 0 || sentPackets < numberOfPacketsToSend)
                {
                    timeToNextPacket = nextTrafficInterval();
                    if (stopTime < SIMTIME_ZERO || simTime() + timeToNextPacket < stopTime)
                    {
                        sendMeasurements = new cMessage("sendMeasurements");
                        scheduleAt(simTime() + timeToNextPacket, sendMeasurements);
                    }
                }
            }
            else if(numberOfPacketsToSend == 0 || sentPackets < numberOfPacketsToSend)
            {
                double time;
                int loRaSF = getSF();
                if(loRaSF == 7) time = 7.808;
                if(loRaSF == 8) time = 13.9776;
                if(loRaSF == 9) time = 24.6784;
                if(loRaSF == 10) time = 49.3568;
                if(loRaSF == 11) time = 85.6064;
                if(loRaSF == 12) time = 171.2128;
                do {
                    timeToNextPacket = par("timeToNextPacket");
                    //if(timeToNextPacket < 3) error("Time to next packet must be grater than 3");
                } while(timeToNextPacket <= time);
                sendMeasurements = new cMessage("sendMeasurements");
                scheduleAt(simTime() + timeToNextPacket, sendMeasurements);
            }
        }
        else if (msg == sendRepetition)
        {
            // NbTrans repetitions are now handled at the MAC layer.
            // This branch kept for safety; should never fire.
            delete msg;
            sendRepetition = nullptr;
        }
    }
    else
    {
        handleMessageFromLowerLayer(msg);
        delete msg;
        //cancelAndDelete(sendMeasurements);
        //sendMeasurements = new cMessage("sendMeasurements");
        //scheduleAt(simTime(), sendMeasurements);
    }
}

void SimpleLoRaApp::handleMessageFromLowerLayer(cMessage *msg)
{
//    LoRaAppPacket *packet = check_and_cast<LoRaAppPacket *>(msg);
    auto pkt = check_and_cast<Packet *>(msg);
    const auto & packet = pkt->peekAtFront<LoRaAppPacket>();
    if (simTime() >= getSimulation()->getWarmupPeriod())
        receivedADRCommands++;
    if(evaluateADRinNode)
    {
        ADR_ACK_CNT = 0;
        if(packet->getMsgType() == TXCONFIG)
        {
            if(packet->getOptions().getLoRaTP() != -1)
            {
                setTP(packet->getOptions().getLoRaTP());
            }
            if(packet->getOptions().getLoRaSF() != -1)
            {
                setSF(packet->getOptions().getLoRaSF());
            }
            // ADRopt+FEC Phase 2: apply LoRaCR if the NS sent one. CR is
            // a real PHY parameter in FLORA (LoRaTransmitter uses it to
            // compute ToA), but it is NOT equivalent to the paper's
            // inter-packet FEC — see NetworkServerApp.ned comments.
            if(packet->getOptions().getLoRaCR() != -1)
            {
                setCR(packet->getOptions().getLoRaCR());
                EV << "New CR " << getCR() << endl;
            }
            // ADRopt LinkADR: accept NbTrans if the NS sent one.
            if(packet->getOptions().getLoRaNbTrans() != -1)
            {
                nbTrans = packet->getOptions().getLoRaNbTrans();
                EV << "New NbTrans " << nbTrans << endl;
            }
            EV << "New TP " << getTP() << endl;
            EV << "New SF " << getSF() << endl;
        }
    }
}

bool SimpleLoRaApp::handleOperationStage(LifecycleOperation *operation, IDoneCallback *doneCallback)
{
    Enter_Method_Silent();

    throw cRuntimeError("Unsupported lifecycle operation '%s'", operation->getClassName());
    return true;
}

void SimpleLoRaApp::sendJoinRequest()
{
    randomizeChannel();

    if (fecEnabled) {
        // FEC encoder: alternate between SOURCE and CODED frames.
        bool codedTurn = (fecRedundancy > 1) &&
                         (fecSinceLastCoded >= (uint32_t)(fecRedundancy - 1)) &&
                         (fecWindow.size() >= 2);
        if (codedTurn) {
            sendFecCodedFrame();
            fecSinceLastCoded = 0;
        } else {
            sendFecSourceFrame();
            fecSinceLastCoded++;
        }
    } else {
        // Original non-FEC path.
        auto pktRequest = new Packet("DataFrame");
    pktRequest->setKind(DATA);

    auto payload = makeShared<LoRaAppPacket>();
    payload->setChunkLength(B(par("dataSize").intValue()));

    lastSentMeasurement = rand();
    payload->setSampleMeasurement(lastSentMeasurement);

    if(evaluateADRinNode && sendNextPacketWithADRACKReq)
    {
        auto opt = payload->getOptions();
        opt.setADRACKReq(true);
        payload->setOptions(opt);
        //request->getOptions().setADRACKReq(true);
        sendNextPacketWithADRACKReq = false;
    }


    auto loraTag = pktRequest->addTagIfAbsent<LoRaTag>();
    loraTag->setBandwidth(getBW());
    loraTag->setCenterFrequency(getCF());
    loraTag->setSpreadFactor(getSF());
    loraTag->setCodeRendundance(getCR());
    loraTag->setPower(mW(math::dBmW2mW(getTP())));
    // AFLoRa: tell the MAC whether this uplink needs an ACK.
    // MType is stored as plain int on LoRaTag so the .msg doesn't have to
    // import LoRaMacFrame.msg; the integer values match the MType enum.
    loraTag->setMType(par("confirmedData").boolValue() ? CONF_DATA_UP : UCONF_DATA_UP);
    // NbTrans: pass to MAC so it handles retransmissions at the link layer.
    loraTag->setNbTrans(nbTrans);

    //add LoRa control info
  /*  LoRaMacControlInfo *cInfo = new LoRaMacControlInfo();
    cInfo->setLoRaTP(loRaTP);
    cInfo->setLoRaCF(loRaCF);
    cInfo->setLoRaSF(loRaSF);
    cInfo->setLoRaBW(loRaBW);
    cInfo->setLoRaCR(loRaCR);
    pktRequest->setControlInfo(cInfo);*/

    sfVector.record(getSF());
    tpVector.record(getTP());
    crVector.record(getCR());
    nbTransVector.record(nbTrans);
    EV << "Wysylam pakiet z TP: " << getTP() << endl;
    EV << "Wysylam pakiet z SF: " << getSF() << endl;
    pktRequest->insertAtBack(payload);
    send(pktRequest, "socketOut");
    if(evaluateADRinNode)
    {
        ADR_ACK_CNT++;
        if(ADR_ACK_CNT == ADR_ACK_LIMIT) sendNextPacketWithADRACKReq = true;
        if(ADR_ACK_CNT >= ADR_ACK_LIMIT + ADR_ACK_DELAY)
        {
            ADR_ACK_CNT = 0;
            increaseSFIfPossible();
        }
    }
    } // end non-FEC else block
    emit(LoRa_AppPacketSent, getSF());
}

void SimpleLoRaApp::increaseSFIfPossible()
{
//    if(loRaSF < 12) loRaSF++;
    if(getSF() < 12) setSF(getSF() + 1);
}

void SimpleLoRaApp::setSF(int SF) {
    loRaRadio->loRaSF = SF;
}

int SimpleLoRaApp::getSF() {
    return loRaRadio->loRaSF;
}

void SimpleLoRaApp::setTP(int TP) {
    loRaRadio->loRaTP = TP;
}

double SimpleLoRaApp::getTP() {
    return loRaRadio->loRaTP;
}

void SimpleLoRaApp::setCF(units::values::Hz CF) {
    loRaRadio->loRaCF = CF;
}

units::values::Hz SimpleLoRaApp::getCF() {
    return loRaRadio->loRaCF;
}

// Scenarii reale (flora_reala): intervalul pana la pachetul urmator al grupului (vezi .ned).
double SimpleLoRaApp::nextTrafficInterval()
{
    if (trafficMode == "fix")
        return trafficP1;
    if (trafficMode == "uniform")
        return uniform(trafficP1, trafficP2);
    if (trafficMode == "zinoapte") {
        // timeToFirstPacket = momentul primului pachet (absolut, programat la t = 0)
        const double t = std::fmod((simTime() - timeToFirstPacket).dbl(), 86400.0);
        return (t < 43200.0) ? trafficP1 : trafficP2;
    }
    const double f = trafficP1 * standardTimeOnAir(getSF()) + trafficP2;
    return (trafficMode == "rapid") ? f : uniform(f, 3 * f);
}

// Timpul pe aer LoRaWAN (Semtech AN1200.13) al unui cadru de trafficPayload + 13 B: 125 kHz, CR 4/5,
// antet explicit, CRC, 8 simboluri de preambul, LDRO la SF11 si SF12. Acelasi calcul ca
// TraficReal::TimpPeAer din ns-3 (scratch/reale/reale.cc).
double SimpleLoRaApp::standardTimeOnAir(int sf) const
{
    const int L = trafficPayload + 13;
    const double tsym = std::pow(2.0, sf) / 125000.0;
    const int de = (sf >= 11) ? 1 : 0;
    const double num = 8.0 * L - 4.0 * sf + 28 + 16;
    const int n = 8 + std::max(static_cast<int>(std::ceil(num / (4.0 * (sf - 2 * de)))) * 5, 0);
    return (8 + 4.25 + n) * tsym;
}

void SimpleLoRaApp::randomizeChannel() {
    if (numberOfChannels > 1) {
        // EU868 mandatory channels: 868.1, 868.3, 868.5 MHz (200 kHz spacing)
        int ch = intuniform(0, numberOfChannels - 1);
        setCF(units::values::Hz(baseCF.get() + ch * 200000.0));
    }
}

void SimpleLoRaApp::setBW(units::values::Hz BW) {
    loRaRadio->loRaBW = BW;
}

units::values::Hz SimpleLoRaApp::getBW() {
    return loRaRadio->loRaBW;
}

void SimpleLoRaApp::setCR(int CR) {
    loRaRadio->loRaCR = CR;
}

int SimpleLoRaApp::getCR() {
    return loRaRadio->loRaCR;
}

// =====================================================================
// FEC encoder methods (inter-packet FEC, paper [7]).
// =====================================================================

void SimpleLoRaApp::sendFecSourceFrame()
{
    FecSourcePacket sp;
    sp.seq = fecNextSeq++;
    sp.payload.resize(fecPayloadSize);
    // Deterministic payload so the decoder can verify recovery.
    for (int i = 0; i < fecPayloadSize; ++i)
        sp.payload[i] = static_cast<uint8_t>((sp.seq * 0x9E3779B1u + i) & 0xFF);

    sendFecPacket(0 /*SOURCE*/, sp.seq, 1, 0x1, sp.payload);

    fecWindow.push_back(std::move(sp));
    if ((int)fecWindow.size() > fecWindowSize)
        fecWindow.pop_front();
}

void SimpleLoRaApp::sendFecCodedFrame()
{
    // All k sources in the window are combined, with coefficients derived from
    // (base, k) — the ns-3 convention (FecEncoderApp::SendCoded). Until
    // 2026-10-12 this built a 32-bit bitmap and read coefs[i] past 32.
    const uint16_t baseSeq = fecWindow.front().seq;
    const uint8_t k = static_cast<uint8_t>(fecWindow.size());

    std::vector<uint8_t> coefs;
    FecDecoder::deriveCoefficients(baseSeq, k, coefs);

    std::vector<uint8_t> combined(fecPayloadSize, 0);
    for (uint8_t i = 0; i < k; ++i)
        Gf256::AddScaled(combined.data(), fecWindow[i].payload.data(),
                         coefs[i], fecPayloadSize);

    sendFecPacket(1 /*CODED*/, baseSeq, k, 0 /*bitmap, unused*/, combined);
}

void SimpleLoRaApp::sendFecPacket(int fecType, uint16_t baseFcnt, int windowSz,
                                  uint32_t bitmap, const std::vector<uint8_t>& payload)
{
    auto pkt = new Packet("DataFrame");
    pkt->setKind(DATA);

    auto appPkt = makeShared<LoRaAppPacket>();
    // Chunk length = FEC header metadata (8 B) + payload.
    appPkt->setChunkLength(B(8 + fecPayloadSize));
    appPkt->setSampleMeasurement(0);

    // FEC header fields
    appPkt->setFecType(fecType);
    appPkt->setFecBaseFcnt(baseFcnt);
    appPkt->setFecWindowSize(windowSz);
    appPkt->setFecCoefBitmap(bitmap);
    appPkt->setFecPayloadArraySize(payload.size());
    for (size_t i = 0; i < payload.size(); ++i)
        appPkt->setFecPayload(i, payload[i]);

    if (evaluateADRinNode && sendNextPacketWithADRACKReq) {
        auto opt = appPkt->getOptions();
        opt.setADRACKReq(true);
        appPkt->setOptions(opt);
        sendNextPacketWithADRACKReq = false;
    }

    auto loraTag = pkt->addTagIfAbsent<LoRaTag>();
    loraTag->setBandwidth(getBW());
    loraTag->setCenterFrequency(getCF());
    loraTag->setSpreadFactor(getSF());
    loraTag->setCodeRendundance(getCR());
    loraTag->setPower(mW(math::dBmW2mW(getTP())));
    loraTag->setMType(par("confirmedData").boolValue() ? CONF_DATA_UP : UCONF_DATA_UP);
    loraTag->setNbTrans(nbTrans);

    sfVector.record(getSF());
    tpVector.record(getTP());
    crVector.record(getCR());
    nbTransVector.record(nbTrans);

    pkt->insertAtBack(appPkt);

    // Deterministic-loss gate: only SOURCE frames are eligible; CODED
    // frames always transmit. When the pattern selects this seq we drop
    // the on-air send but still fire LoRa_AppSourcePacketSent below — the
    // encoder generated this source, the loss is in the (simulated)
    // channel, so source_sent semantics are preserved. The seq is also
    // already in the encoder window, so later CODED frames will combine
    // it as if it had been transmitted-and-lost.
    const bool dropThisSource = (fecType == 0) && shouldDropFecSource(baseFcnt);
    if (!dropThisSource) {
        send(pkt, "socketOut");
    } else {
        EV << "[FEC] DROP SOURCE seq=" << baseFcnt << " (DropPattern)" << endl;
        delete pkt;
    }

    // SOURCE frames carry application payload; CODED frames are redundancy.
    // The NS uses this to size the DER-after-FEC denominator correctly.
    if (fecType == 0)
        emit(LoRa_AppSourcePacketSent, getSF());

    if (evaluateADRinNode) {
        ADR_ACK_CNT++;
        if (ADR_ACK_CNT == ADR_ACK_LIMIT) sendNextPacketWithADRACKReq = true;
        if (ADR_ACK_CNT >= ADR_ACK_LIMIT + ADR_ACK_DELAY) {
            ADR_ACK_CNT = 0;
            increaseSFIfPossible();
        }
    }

    EV << "[FEC] sent " << (fecType == 0 ? "SOURCE" : "CODED")
       << " base=" << baseFcnt << " K=" << windowSz << endl;
}

} //end namespace inet

