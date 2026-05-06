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
    }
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
            if(numberOfPacketsToSend == 0 || sentPackets < numberOfPacketsToSend)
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

} //end namespace inet

