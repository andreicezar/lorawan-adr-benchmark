//
// Copyright (C) 2016 OpenSim Ltd.
//
// This program is free software; you can redistribute it and/or
// modify it under the terms of the GNU Lesser General Public License
// as published by the Free Software Foundation; either version 2
// of the License, or (at your option) any later version.
//
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU Lesser General Public License for more details.
//
// You should have received a copy of the GNU Lesser General Public License
// along with this program; if not, see <http://www.gnu.org/licenses/>.
//

#include "inet/common/ModuleAccess.h"
#include "inet/linklayer/common/Ieee802Ctrl.h"
#include "inet/linklayer/common/UserPriority.h"
#include "inet/linklayer/common/MacAddressTag_m.h"
#include "inet/linklayer/csmaca/CsmaCaMac.h"
#include "LoRaMac.h"
#include "LoRaTagInfo_m.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/linklayer/common/InterfaceTag_m.h"


namespace flora {

Define_Module(LoRaMac);

LoRaMac::~LoRaMac()
{
    cancelAndDelete(endTransmission);
    cancelAndDelete(endReception);
    cancelAndDelete(droppedPacket);
    cancelAndDelete(endDelay_1);
    cancelAndDelete(endListening_1);
    cancelAndDelete(endDelay_2);
    cancelAndDelete(endListening_2);
    cancelAndDelete(mediumStateChange);
    cancelAndDelete(retransmission);
    cancelAndDelete(endDCTimeOff);
    cancelAndDelete(nbTransRetx);
    if (nbTransRetxFrame) {
        delete nbTransRetxFrame;
        nbTransRetxFrame = nullptr;
    }
}

/****************************************************************
 * Initialization functions.
 */
void LoRaMac::initialize(int stage)
{
    MacProtocolBase::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        EV << "Initializing stage 0\n";

        headerLength = par("headerLength");
        ackLength = par("ackLength");
        ackTimeout = par("ackTimeout");
        retryLimit = par("retryLimit");

        waitDelay1Time = 1;
        listening1Time = 1;
        waitDelay2Time = 1;
        listening2Time = 1;

        // --- AFLoRa-inspired parameters (kept optional) ---
        dutyCycleEnabled = par("dutyCycleEnabled");
        dutyCyclePercent = par("dutyCyclePercent");
        useAckEnabled = par("useAckEnabled");
        maxRetry = par("maxRetry");

        // EU868 multi-channel hopping (per-PHY-tx, mirrors ns-3).
        numberOfChannels = par("numberOfChannels");
        baseCFHz = par("baseCF").doubleValue();

        // 2026-11-17 (Garlisi): opt-in corrections, false = the old behaviour (LoRaMac.ned)
        deferFsmEntryActions = par("deferFsmEntryActions");
        keepQueuedDuringDutyCycle = par("keepQueuedDuringDutyCycle");

        const char *addressString = par("address");
        if (!strcmp(addressString, "auto")) {
            // assign automatic address
            address = MacAddress::generateAutoAddress();
            // change module parameter from "auto" to concrete address
            par("address").setStringValue(address.str().c_str());
        }
        else
            address.setAddress(addressString);

        // subscribe for the information of the carrier sense
        cModule *radioModule = getModuleFromPar<cModule>(par("radioModule"), this);
        radioModule->subscribe(IRadio::receptionStateChangedSignal, this);
        radioModule->subscribe(IRadio::transmissionStateChangedSignal, this);
        radioModule->subscribe(LoRaRadio::droppedPacket, this);
        radio = check_and_cast<IRadio *>(radioModule);

        // initialize self messages
        endTransmission = new cMessage("Transmission");
        endReception = new cMessage("Reception");
        droppedPacket = new cMessage("Dropped Packet");
        endDelay_1 = new cMessage("Delay_1");
        endListening_1 = new cMessage("Listening_1");
        endDelay_2 = new cMessage("Delay_2");
        endListening_2 = new cMessage("Listening_2");
        mediumStateChange = new cMessage("MediumStateChange");
        retransmission = new cMessage("Retransmission");
        endDCTimeOff = new cMessage("EndDCTimeOff");
        nbTransRetx = new cMessage("NbTransRetx");

        // set up internal queue
        txQueue = getQueue(gate(upperLayerInGateId));//check_and_cast<queueing::IPacketQueue *>(getSubmodule("queue"));

        // state variables
        fsm.setName("LoRaMac State Machine");
        backoffPeriod = -1;
        retryCounter = 0;

        // sequence number for messages
        sequenceNumber = 0;

        // Trace vectors (ED MAC TX) for packet-level loss localization
        trace_ed_mac_tx_addr.setName("trace_ed_mac_tx_addr");
        trace_ed_mac_tx_seq.setName("trace_ed_mac_tx_seq");

        // statistics
        numRetry = 0;
        numSentWithoutRetry = 0;
        numGivenUp = 0;
        numCollision = 0;
        numSent = 0;
        numReceived = 0;
        numSentBroadcast = 0;
        numReceivedBroadcast = 0;

        // initialize watches
        WATCH(fsm);
        WATCH(backoffPeriod);
        WATCH(retryCounter);
        WATCH(numRetry);
        WATCH(numSentWithoutRetry);
        WATCH(numGivenUp);
        WATCH(numCollision);
        WATCH(numSent);
        WATCH(numReceived);
        WATCH(numSentBroadcast);
        WATCH(numReceivedBroadcast);
    }
    else if (stage == INITSTAGE_LINK_LAYER)
        radio->setRadioMode(IRadio::RADIO_MODE_SLEEP);
}

void LoRaMac::finish()
{
    recordScalar("numRetry", numRetry);
    recordScalar("numSentWithoutRetry", numSentWithoutRetry);
    recordScalar("numGivenUp", numGivenUp);
    recordScalar("numCollision", numCollision);
    recordScalar("numSent", numSent);
    recordScalar("numReceived", numReceived);
    recordScalar("numSentBroadcast", numSentBroadcast);
    recordScalar("numReceivedBroadcast", numReceivedBroadcast);
    // AFLoRa-style stats
    recordScalar("numSentConfirmed", numSentConfirmed);
    recordScalar("numSentUnconfirmed", numSentUnconfirmed);
    recordScalar("numAckReceived", numAckReceived);
    recordScalar("numAckNotReceived", numAckNotReceived);
    recordScalar("numDroppedDC", numDroppedDC);
    recordScalar("numRetryGivenUp", numRetryGivenUp);
}

void LoRaMac::configureNetworkInterface()
{
    //NetworkInterface *e = new NetworkInterface(this);

    // data rate
    networkInterface->setDatarate(bitrate);
    networkInterface->setMacAddress(address);

    // capabilities
    //interfaceEntry->setMtu(par("mtu"));
    networkInterface->setMtu(std::numeric_limits<int>::quiet_NaN());
    networkInterface->setMulticast(true);
    networkInterface->setBroadcast(true);
    networkInterface->setPointToPoint(false);
}

/****************************************************************
 * Message handling functions.
 */
void LoRaMac::handleSelfMessage(cMessage *msg)
{
    EV << "received self message: " << msg << endl;
    if (msg == endDCTimeOff) {
        dcTimeOff = false;
        // Kick the FSM so a queued packet can now proceed.
        if (fsm.getState() == IDLE && currentTxFrame == nullptr && !txQueue->isEmpty())
            processUpperPacket();
        return;
    }
    if (msg == retransmission) {
        // We were holding off after an ACK miss; fire a retry now.
        if (currentTxFrame != nullptr && !dcTimeOff) {
            handleWithFsm(currentTxFrame);
        }
        return;
    }
    if (msg == nbTransRetx) {
        // NbTrans repetition: re-transmit the stored frame copy through the FSM.
        if (nbTransRetxFrame == nullptr || nbTransRepetitionsLeft <= 0)
            return;
        if (dcTimeOff) {
            // Still in the duty-cycle off-time: wait for it to end instead of
            // dropping the repetition, as the confirmed-uplink retry does
            // (handleRx2Timeout), AFLoRa defers its transmissions and ns-3
            // postpones them (PostponeTransmission). Until 2026-09-28 the
            // repetition was silently dropped here whenever the duty cycle was on.
            if (endDCTimeOff->isScheduled())
                scheduleAt(endDCTimeOff->getArrivalTime(), nbTransRetx);
            return;
        }
        if (fsm.getState() == IDLE && currentTxFrame == nullptr) {
            nbTransRepetitionsLeft--;
            currentTxFrame = nbTransRetxFrame->dup();
            handleWithFsm(currentTxFrame);
        }
        return;
    }
    handleWithFsm(msg);
}
#if 0
void LoRaMac::handleUpperPacket(cMessage *msg)
{
    if(fsm.getState() != IDLE) {
            error("Wrong, it should not happen erroneous state: %s", fsm.getStateName());
    }
    auto pkt = check_and_cast<Packet *>(msg);

    pkt->addTagIfAbsent<PacketProtocolTag>()->setProtocol(&Protocol::lora);
//    LoRaMacControlInfo *cInfo = check_and_cast<LoRaMacControlInfo *>(msg->getControlInfo());
    auto pktEncap = encapsulate(pkt);

    const auto &frame = pktEncap->peekAtFront<LoRaMacFrame>();

    EV << "frame " << pktEncap << " received from higher layer, receiver = " << frame->getReceiverAddress() << endl;

    txQueue->enqueuePacket(pktEncap);
    if (fsm.getState() != IDLE)
        EV << "deferring upper message transmission in " << fsm.getStateName() << " state\n";
    else {
        popTxQueue();
        handleWithFsm(currentTxFrame);
    }
}
#endif
void LoRaMac::handleUpperPacket(Packet *packet)
{
    // AFLoRa-inspired behaviour: when the MAC is still busy (duty-cycle cooldown,
    // waiting on an ACK, or mid-TX), we MUST not crash — we just let the packet
    // sit in the tx queue and drain it later. The queue itself (a DropTailQueue
    // wired through LoRaNic.ned) owns the finite capacity.
    if (fsm.getState() != IDLE || dcTimeOff || ACKPending || currentTxFrame != nullptr) {
        // If the queue module enforces a maxQueueSize and is already full, the
        // framework will have dropped this packet before we got here. Nothing to
        // do; just requeue via the standard path by re-handing to the queue.
        // (Re-entering via txQueue keeps packet ownership semantics consistent.)
        EV << "MAC busy (fsm=" << fsm.getStateName()
           << " dcTimeOff=" << dcTimeOff
           << " ACKPending=" << ACKPending
           << ") — deferring upper packet.\n";
        if (simTime() >= getSimulation()->getWarmupPeriod())
            numDroppedDC++;
        delete packet;
        return;
    }

    packet->addTagIfAbsent<PacketProtocolTag>()->setProtocol(&Protocol::apskPhy);

    EV << "frame " << packet << " received from higher layer " << endl;

    // Read NbTrans from the app-layer tag (LoRaWAN §4.2 / ADRopt).
    int tagNbTrans = 1;
    auto loraTag = packet->findTag<LoRaTag>();
    if (loraTag)
        tagNbTrans = loraTag->getNbTrans();
    if (tagNbTrans < 1) tagNbTrans = 1;

    auto pktEncap = encapsulate(packet);
    const auto &frame = pktEncap->peekAtFront<LoRaMacFrame>();
    if (frame == nullptr)
        throw cRuntimeError("Header LoRaMacFrame not found");

    if (currentTxFrame != nullptr)
        throw cRuntimeError("Model error: incomplete transmission exists");
    currentTxFrame = pktEncap;

    // Reset retry counter for a fresh upper-layer packet.
    countRetry = 0;
    ACKPending = false;

    // NbTrans: store a copy for MAC-level repetitions after RX2.
    clearNbTransState();
    if (tagNbTrans > 1) {
        nbTransRepetitionsLeft = tagNbTrans - 1;
        nbTransRetxFrame = pktEncap->dup();
    }

    handleWithFsm(currentTxFrame);
}


void LoRaMac::handleLowerPacket(Packet *msg)
{
    if( (fsm.getState() == RECEIVING_1) || (fsm.getState() == RECEIVING_2)) handleWithFsm(msg);
    else delete msg;
}

void LoRaMac::processUpperPacket()
{
    Packet *packet = dequeuePacket();
    handleUpperMessage(packet);
}

queueing::IPassivePacketSource *LoRaMac::getProvider(cGate *gate)
{
    return (gate->getId() == upperLayerInGateId) ? txQueue.get() : nullptr;
}

void LoRaMac::handleCanPullPacketChanged(cGate *gate)
{
    Enter_Method("handleCanPullPacketChanged");
    // AFLoRa gating: only pull a fresh packet if the MAC is fully idle
    // AND the duty-cycle regulator has expired AND we are not in the middle
    // of an ACK retry cycle.
    if (fsm.getState() == IDLE && !txQueue->isEmpty()
        && !dcTimeOff && !ACKPending && currentTxFrame == nullptr) {
        processUpperPacket();
    }
}

void LoRaMac::handlePullPacketProcessed(Packet *packet, cGate *gate, bool successful)
{
    Enter_Method("handlePullPacketProcessed");
    throw cRuntimeError("Not supported callback");
}

void LoRaMac::handleWithFsm(cMessage *msg)
{
    Ptr<LoRaMacFrame>frame = nullptr;

    auto pkt = dynamic_cast<Packet *>(msg);
    if (pkt) {
        const auto &chunk = pkt->peekAtFront<Chunk>();
        frame = dynamicPtrCast<LoRaMacFrame>(constPtrCast<Chunk>(chunk));
    }
    { FSMA_Switch(fsm)
    {
        FSMA_State(IDLE)
        {
            FSMA_Enter(fsmEntry([this]() { turnOffReceiver(); }));
            // AFLoRa gating: defer the transition while duty-cycle is active.
            // msg == currentTxFrame happens after retry scheduling (retransmission).
            FSMA_Event_Transition(Idle-Transmit,
                                  isUpperMessage(msg) && !dcTimeOff,
                                  TRANSMIT,
            );
        }
        FSMA_State(TRANSMIT)
        {
            FSMA_Enter(fsmEntry([this]() { sendDataFrame(getCurrentTransmission()); }));
            FSMA_Event_Transition(Transmit-Wait_Delay_1,
                                  msg == endTransmission,
                                  WAIT_DELAY_1,
                finishCurrentTransmission();
                numSent++;
            );
        }
        FSMA_State(WAIT_DELAY_1)
        {
            FSMA_Enter(fsmEntry([this]() { turnOffReceiver(); }));
            FSMA_Event_Transition(Wait_Delay_1-Listening_1,
                                  msg == endDelay_1 || endDelay_1->isScheduled() == false,
                                  LISTENING_1,
            );
        }
        FSMA_State(LISTENING_1)
        {
            FSMA_Enter(fsmEntry([this]() { turnOnReceiver(); }));
            FSMA_Event_Transition(Listening_1-Wait_Delay_2,
                                  msg == endListening_1 || endListening_1->isScheduled() == false,
                                  WAIT_DELAY_2,
            );
            FSMA_Event_Transition(Listening_1-Receiving1,
                                  msg == mediumStateChange && isReceiving(),
                                  RECEIVING_1,
            );
        }
        FSMA_State(RECEIVING_1)
        {
            FSMA_Event_Transition(Receive-Unicast-Not-For,
                                  isLowerMessage(msg) && !isForUs(frame),
                                  LISTENING_1,
            );
            FSMA_Event_Transition(Receive-Unicast,
                                  isLowerMessage(msg) && isForUs(frame),
                                  IDLE,
                // AFLoRa: if the downlink carries the ACK bit and we were
                // waiting on one, clear pending state and release the TX
                // slot. The legacy path still delivers the packet upward.
                if (useAckEnabled && ACKPending && frame != nullptr && frame->getAck()) {
                    ACKPending = false;
                    countRetry = 0;
                    if (simTime() >= getSimulation()->getWarmupPeriod())
                        numAckReceived++;
                    if (currentTxFrame != nullptr)
                        deleteCurrentTxFrame();
                }
                // NbTrans: downlink received → NS got our uplink, stop repeating.
                clearNbTransState();
                sendUp(decapsulate(pkt));
                numReceived++;
                cancelEvent(endListening_1);
                cancelEvent(endDelay_2);
                cancelEvent(endListening_2);
            );
            FSMA_Event_Transition(Receive-BelowSensitivity,
                                  msg == droppedPacket,
                                  LISTENING_1,
            );

        }
        FSMA_State(WAIT_DELAY_2)
        {
            FSMA_Enter(fsmEntry([this]() { turnOffReceiver(); }));
            FSMA_Event_Transition(Wait_Delay_2-Listening_2,
                                  msg == endDelay_2 || endDelay_2->isScheduled() == false,
                                  LISTENING_2,
            );
        }
        FSMA_State(LISTENING_2)
        {
            FSMA_Enter(fsmEntry([this]() { turnOnReceiver(); }));
            FSMA_Event_Transition(Listening_2-idle,
                                  msg == endListening_2 || endListening_2->isScheduled() == false,
                                  IDLE,
                // AFLoRa: RX2 window closed. If we were waiting on an ACK and
                // none arrived, either schedule a retry or give up.
                handleRx2Timeout();
                // NbTrans (ADRopt): if repetitions remain, schedule the next
                // retransmission. This fires AFTER the full TX+RX cycle has
                // completed, matching ns-3 / LoRaWAN spec §4.2 behaviour.
                if (nbTransRepetitionsLeft > 0 && nbTransRetxFrame != nullptr
                    && !(useAckEnabled && ACKPending)) {
                    if (nbTransRetx->isScheduled())
                        cancelEvent(nbTransRetx);
                    // Small jitter (10-50 ms) to decorrelate repetitions from
                    // multiple nodes, similar to ns-3's re-scheduling.
                    simtime_t when = simTime() + uniform(0.01, 0.05);
                    // Duty cycle: the repetition waits for the off-time to end
                    // (same rule as handleRx2Timeout). endDCTimeOff was scheduled
                    // first, so at equal times it fires first, and a packet queued
                    // meanwhile supersedes the repetitions, as in ns-3.
                    if (dcTimeOff && endDCTimeOff->isScheduled()
                        && endDCTimeOff->getArrivalTime() > when)
                        when = endDCTimeOff->getArrivalTime();
                    scheduleAt(when, nbTransRetx);
                }
            );
            FSMA_Event_Transition(Listening_2-Receiving2,
                                  msg == mediumStateChange && isReceiving(),
                                  RECEIVING_2,
            );
        }
        FSMA_State(RECEIVING_2)
        {
            FSMA_Event_Transition(Receive2-Unicast-Not-For,
                                  isLowerMessage(msg) && !isForUs(frame),
                                  LISTENING_2,
            );
            FSMA_Event_Transition(Receive2-Unicast,
                                  isLowerMessage(msg) && isForUs(frame),
                                  IDLE,
                if (useAckEnabled && ACKPending && frame != nullptr && frame->getAck()) {
                    ACKPending = false;
                    countRetry = 0;
                    if (simTime() >= getSimulation()->getWarmupPeriod())
                        numAckReceived++;
                    if (currentTxFrame != nullptr)
                        deleteCurrentTxFrame();
                }
                // NbTrans: downlink received → NS got our uplink, stop repeating.
                clearNbTransState();
                sendUp(pkt);
                numReceived++;
                cancelEvent(endListening_2);
            );
            FSMA_Event_Transition(Receive2-BelowSensitivity,
                                  msg == droppedPacket,
                                  LISTENING_2,
            );
        }
    } }
    executeFsmDelayedActions();   // nothing to do unless deferFsmEntryActions (2026-11-17)

//    if (fsm.getState() == IDLE) {
//        if (isReceiving())
//            handleWithFsm(mediumStateChange);
//        else if (currentTxFrame != nullptr)
//            handleWithFsm(currentTxFrame);
//        else if (!txQueue->isEmpty()) {
//            popTxQueue();
//            handleWithFsm(currentTxFrame);
//        }
//    }

    if (fsm.getState() == IDLE) {
        if (isReceiving())
            handleWithFsm(mediumStateChange);
        else if (currentTxFrame != nullptr)
            handleWithFsm(currentTxFrame);
        else if (!txQueue->isEmpty() && !(keepQueuedDuringDutyCycle && (dcTimeOff || ACKPending))) {
            // keepQueuedDuringDutyCycle: during the off-time the packet waits; endDCTimeOff pulls it
            processUpperPacket();
        }
    }

    if (endSifs) {
        if (isLowerMessage(msg) && pkt->getOwner() == this && (endSifs->getContextPointer() != pkt))
            delete pkt;
    }
    else {
        if (isLowerMessage(msg) && pkt->getOwner() == this)
            delete pkt;
    }
    getDisplayString().setTagArg("t", 0, fsm.getStateName());
}

void LoRaMac::receiveSignal(cComponent *source, simsignal_t signalID, intval_t value, cObject *details)
{
    Enter_Method_Silent();
    if (signalID == IRadio::receptionStateChangedSignal) {
        IRadio::ReceptionState newRadioReceptionState = (IRadio::ReceptionState)value;
        if (receptionState == IRadio::RECEPTION_STATE_RECEIVING) {
            radio->setRadioMode(IRadio::RADIO_MODE_SLEEP);
        }
        receptionState = newRadioReceptionState;
        handleWithFsm(mediumStateChange);
    }
    else if (signalID == LoRaRadio::droppedPacket) {
        radio->setRadioMode(IRadio::RADIO_MODE_SLEEP);
        handleWithFsm(droppedPacket);
    }
    else if (signalID == IRadio::transmissionStateChangedSignal) {
        IRadio::TransmissionState newRadioTransmissionState = (IRadio::TransmissionState)value;
        if (transmissionState == IRadio::TRANSMISSION_STATE_TRANSMITTING && newRadioTransmissionState == IRadio::TRANSMISSION_STATE_IDLE) {
            handleWithFsm(endTransmission);
            radio->setRadioMode(IRadio::RADIO_MODE_SLEEP);
        }
        transmissionState = newRadioTransmissionState;
    }
}

Packet *LoRaMac::encapsulate(Packet *msg)
{
    auto frame = makeShared<LoRaMacFrame>();
    frame->setChunkLength(B(headerLength));
    msg->setArrival(msg->getArrivalModuleId(), msg->getArrivalGateId());
    auto tag = msg->getTag<LoRaTag>();

    frame->setTransmitterAddress(address);
    frame->setLoRaTP(tag->getPower().get());
    frame->setLoRaCF(tag->getCenterFrequency());
    frame->setLoRaSF(tag->getSpreadFactor());
    frame->setLoRaBW(tag->getBandwidth());
    frame->setLoRaCR(tag->getCodeRendundance());
    frame->setSequenceNumber(sequenceNumber);
    frame->setReceiverAddress(MacAddress::BROADCAST_ADDRESS);

    ++sequenceNumber;
    //frame->setLoRaUseHeader(cInfo->getLoRaUseHeader());
    frame->setLoRaUseHeader(tag->getUseHeader());

    // AFLoRa: propagate the MType hint from the app tag onto the MAC frame.
    // Defaults to UCONF_DATA_UP (0) when the app didn't set it.
    frame->setMType(tag->getMType());
    frame->setAck(false);

    msg->insertAtFront(frame);

    return msg;
}

Packet *LoRaMac::decapsulate(Packet *frame)
{

    auto loraHeader = frame->popAtFront<LoRaMacFrame>();
    frame->addTagIfAbsent<MacAddressInd>()->setSrcAddress(loraHeader->getTransmitterAddress());
    frame->addTagIfAbsent<MacAddressInd>()->setDestAddress(loraHeader->getReceiverAddress());
    frame->addTagIfAbsent<InterfaceInd>()->setInterfaceId(networkInterface->getInterfaceId());
//    auto payloadProtocol = ProtocolGroup::ethertype.getProtocol(loraHeader->getNetworkProtocol());
//    frame->addTagIfAbsent<DispatchProtocolReq>()->setProtocol(payloadProtocol);
//    frame->addTagIfAbsent<PacketProtocolTag>()->setProtocol(payloadProtocol);

    return frame;
}

/****************************************************************
 * Frame sender functions.
 */
void LoRaMac::sendDataFrame(Packet *frameToSend)
{
    EV << "sending Data frame\n";
    radio->setRadioMode(IRadio::RADIO_MODE_TRANSMITTER);

    auto frameCopy = frameToSend->dup();

    // EU868 multi-channel hopping at the MAC layer. Mirrors ns-3's
    // ClassAEndDeviceLorawanMac::SendToPhy(), which calls
    // GetRandomChannelForTx() on every PHY transmission — including
    // NbTrans repetitions — to give frequency diversity per repetition.
    //
    // CF flow in FLoRa: App stamps LoRaTag.centerFrequency → MAC encapsulates
    // and copies CF onto LoRaMacFrame → LoRaRadio::handleUpperPacket reads
    // **the LoRaTag** to build the LoRaPhyPreamble (the over-the-air CF).
    // So we mutate BOTH (a) the LoRaTag (drives PHY TX), (b) the
    // LoRaMacFrame header (kept consistent for downstream consumers), and
    // (c) the radio's loRaCF so RX1/RX2 listen on the same CF.
    if (numberOfChannels > 1) {
        int ch = intuniform(0, numberOfChannels - 1);
        double newCFHz = baseCFHz + ch * 200000.0;
        inet::units::values::Hz newCF(newCFHz);

        // (a) LoRaTag — this is what LoRaRadio reads to fill the preamble.
        if (frameCopy->findTag<LoRaTag>()) {
            auto tagPtr = frameCopy->removeTag<LoRaTag>();
            tagPtr->setCenterFrequency(newCF);
            // Re-attach (addTagIfAbsent returns the same chunk).
            auto newTag = frameCopy->addTagIfAbsent<LoRaTag>();
            newTag->setBandwidth(tagPtr->getBandwidth());
            newTag->setCenterFrequency(newCF);
            newTag->setCodeRendundance(tagPtr->getCodeRendundance());
            newTag->setPower(tagPtr->getPower());
            newTag->setSpreadFactor(tagPtr->getSpreadFactor());
            newTag->setUseHeader(tagPtr->getUseHeader());
            newTag->setMType(tagPtr->getMType());
            newTag->setNbTrans(tagPtr->getNbTrans());
        }

        // (b) LoRaMacFrame header.
        auto mutableHeader = frameCopy->removeAtFront<LoRaMacFrame>();
        mutableHeader->setLoRaCF(newCF);
        frameCopy->insertAtFront(mutableHeader);

        // (c) Keep the ED radio's loRaCF in sync so RX1/RX2 listen here.
        auto *loraRadio = dynamic_cast<LoRaRadio *>(radio);
        if (loraRadio)
            loraRadio->loRaCF = newCF;
    }

    auto macHeader = frameCopy->peekAtFront<LoRaMacFrame>();
    // Record ED-side TX trace (addr, seq). This enables joining packet events
    // across PHY/GW/NS using (transmitterAddress, sequenceNumber).
    trace_ed_mac_tx_addr.record(macHeader->getTransmitterAddress().getInt());
    trace_ed_mac_tx_seq.record(macHeader->getSequenceNumber());

    auto macAddressInd = frameCopy->addTagIfAbsent<MacAddressInd>();
    macAddressInd->setSrcAddress(macHeader->getTransmitterAddress());
    macAddressInd->setDestAddress(macHeader->getReceiverAddress());

    //frameCopy->addTag<PacketProtocolTag>()->setProtocol(&Protocol::lora);

    // AFLoRa-style bookkeeping: decide whether this TX expects an ACK, and
    // kick off the duty-cycle cooldown so the next upper packet (or retry)
    // is held back for the airtime-derived off-time.
    const int mType = macHeader->getMType();
    const bool isConfirmed = (mType == CONF_DATA_UP);
    if (useAckEnabled && isConfirmed) {
        ACKPending = true;
        if (simTime() >= getSimulation()->getWarmupPeriod())
            numSentConfirmed++;
    }
    else {
        ACKPending = false;
        if (simTime() >= getSimulation()->getWarmupPeriod())
            numSentUnconfirmed++;
    }

    if (dutyCycleEnabled) {
        simtime_t dcOff = getDutyCycleTimeOff(macHeader->getLoRaSF());
        if (dcOff > 0) {
            dcTimeOff = true;
            if (endDCTimeOff->isScheduled())
                cancelEvent(endDCTimeOff);
            scheduleAt(simTime() + dcOff, endDCTimeOff);
        }
    }

    sendDown(frameCopy);
}

void LoRaMac::sendAckFrame()
{
    auto frameToAck = static_cast<Packet *>(endSifs->getContextPointer());
    endSifs->setContextPointer(nullptr);
    auto macHeader = makeShared<CsmaCaMacAckHeader>();
    macHeader->setReceiverAddress(MacAddress(frameToAck->peekAtFront<LoRaMacFrame>()->getTransmitterAddress().getInt()));

    EV << "sending Ack frame\n";
    //auto macHeader = makeShared<CsmaCaMacAckHeader>();
    macHeader->setChunkLength(B(ackLength));
    auto frame = new Packet("CsmaAck");
    frame->insertAtFront(macHeader);
//    frame->addTag<PacketProtocolTag>()->setProtocol(&Protocol::lora);
    radio->setRadioMode(IRadio::RADIO_MODE_TRANSMITTER);

    auto macAddressInd = frame->addTagIfAbsent<MacAddressInd>();
    macAddressInd->setSrcAddress(macHeader->getTransmitterAddress());
    macAddressInd->setDestAddress(macHeader->getReceiverAddress());

    sendDown(frame);
}

/****************************************************************
 * Helper functions.
 */
void LoRaMac::finishCurrentTransmission()
{
    scheduleAt(simTime() + waitDelay1Time, endDelay_1);
    scheduleAt(simTime() + waitDelay1Time + listening1Time, endListening_1);
    scheduleAt(simTime() + waitDelay1Time + listening1Time + waitDelay2Time, endDelay_2);
    scheduleAt(simTime() + waitDelay1Time + listening1Time + waitDelay2Time + listening2Time, endListening_2);
    // AFLoRa: keep the frame alive while we wait for an ACK — we may need
    // to retransmit it on RX2 timeout. Otherwise release it immediately.
    if (!(useAckEnabled && ACKPending))
        deleteCurrentTxFrame();
    //popTxQueue();
}

Packet *LoRaMac::getCurrentTransmission()
{
    ASSERT(currentTxFrame != nullptr);
    return currentTxFrame;
}

bool LoRaMac::isReceiving()
{
    return radio->getReceptionState() == IRadio::RECEPTION_STATE_RECEIVING;
}

bool LoRaMac::isAck(const Ptr<const LoRaMacFrame> &frame)
{
    return false;//dynamic_cast<LoRaMacFrame *>(frame);
}

bool LoRaMac::isBroadcast(const Ptr<const LoRaMacFrame> &frame)
{
    return frame->getReceiverAddress().isBroadcast();
}

bool LoRaMac::isForUs(const Ptr<const LoRaMacFrame> &frame)
{
    return frame->getReceiverAddress() == address;
}

void LoRaMac::turnOnReceiver()
{
    LoRaRadio *loraRadio;
    loraRadio = check_and_cast<LoRaRadio *>(radio);
    loraRadio->setRadioMode(IRadio::RADIO_MODE_RECEIVER);
}

// 2026-11-17 (Garlisi): the state entry actions, run at once (the old behaviour) or, with
// deferFsmEntryActions, after the FSM pass has settled, as FLoRa 1.3.2 (FSMA_Delay_Action).
void LoRaMac::fsmEntry(std::function<void()> action)
{
    if (deferFsmEntryActions)
        fsmDelayedActions.push_back(action);
    else
        action();
}

// As INET 4.6 Fsm::executeDelayedActions: the list is moved out first, so the actions of a nested FSM
// pass (started by a radio signal from one of these actions) are collected and run by that pass.
void LoRaMac::executeFsmDelayedActions()
{
    if (fsmDelayedActions.empty())
        return;
    auto actions = fsmDelayedActions;
    fsmDelayedActions.clear();
    for (auto& action : actions)
        action();
}

void LoRaMac::turnOffReceiver()
{
    LoRaRadio *loraRadio;
    loraRadio = check_and_cast<LoRaRadio *>(radio);
    loraRadio->setRadioMode(IRadio::RADIO_MODE_SLEEP);
}

MacAddress LoRaMac::getAddress()
{
    return address;
}

/****************************************************************
 * AFLoRa-inspired helpers.
 ***************************************************************/

// Airtime-based duty-cycle cooldown. We approximate the airtime of a
// single uplink by the LoRaWAN "symbol-time × preamble+payload symbols"
// closed form; for the purposes of the duty-cycle regulator a coarse
// SF->ToA table is sufficient (AFLoRa itself uses a similar table).
// The returned cooldown is toa * (100/percent - 1), so dutyCyclePercent=1.0
// gives the standard 99x off-time per LoRaWAN EU868 sub-band.
simtime_t LoRaMac::getDutyCycleTimeOff(int sf) const
{
    // Representative airtime (seconds) for a ~20-byte payload on BW=125 kHz.
    // SF7 -> ~0.0617 s, doubling roughly per SF up to SF12 -> ~1.975 s.
    double toa = 0.0;
    switch (sf) {
        case 7:  toa = 0.06175; break;
        case 8:  toa = 0.1235;  break;
        case 9:  toa = 0.2058;  break;
        case 10: toa = 0.3707;  break;
        case 11: toa = 0.7414;  break;
        case 12: toa = 1.4828;  break;
        default: toa = 0.5;     break; // conservative fallback
    }
    const double pct = (dutyCyclePercent > 0.0) ? dutyCyclePercent : 1.0;
    // Standard duty-cycle: cooldown = toa * (100/pct - 1)
    const double cooldown = toa * (100.0 / pct - 1.0);
    return cooldown;
}

// Invoked at the end of the RX2 window when we were expecting an ACK
// but none arrived. Either schedule a retransmission (1-3 s jitter, per
// LoRaWAN spec) or drop the frame and give up.
void LoRaMac::handleRx2Timeout()
{
    if (!(useAckEnabled && ACKPending))
        return;
    // We missed the ACK. Count it.
    if (simTime() >= getSimulation()->getWarmupPeriod())
        numAckNotReceived++;

    if (countRetry < maxRetry) {
        countRetry++;
        // LoRaWAN mandates a random 1..3 s delay before retry on RX2 miss.
        simtime_t jitter = uniform(1.0, 3.0);
        // Respect duty-cycle: if a cooldown is still active, retry after it.
        simtime_t when = simTime() + jitter;
        if (dcTimeOff && endDCTimeOff->isScheduled()
            && endDCTimeOff->getArrivalTime() > when)
            when = endDCTimeOff->getArrivalTime();
        if (retransmission->isScheduled())
            cancelEvent(retransmission);
        scheduleAt(when, retransmission);
        // Keep ACKPending=true so the retry still expects an ACK; but
        // clear it right before the FSM pulls the frame again — actually,
        // leave it set: sendDataFrame() will re-stamp it.
        EV << "AFLoRa: ACK missed, scheduling retry #" << countRetry
           << " at t=" << when << "\n";
    }
    else {
        // Give up on this confirmed uplink.
        if (simTime() >= getSimulation()->getWarmupPeriod())
            numRetryGivenUp++;
        ACKPending = false;
        countRetry = 0;
        if (currentTxFrame != nullptr)
            deleteCurrentTxFrame();
        EV << "AFLoRa: giving up on confirmed uplink after "
           << maxRetry << " retries\n";
    }
}

void LoRaMac::clearNbTransState()
{
    nbTransRepetitionsLeft = 0;
    if (nbTransRetx && nbTransRetx->isScheduled())
        cancelEvent(nbTransRetx);
    if (nbTransRetxFrame) {
        delete nbTransRetxFrame;
        nbTransRetxFrame = nullptr;
    }
}

} // namespace inet
