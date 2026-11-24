#ifndef __LORAMAC_H
#define __LORAMAC_H

#include "inet/physicallayer/wireless/common/contract/packetlevel/IRadio.h"
#include "inet/linklayer/contract/IMacProtocol.h"
#include "inet/linklayer/base/MacProtocolBase.h"
#include "inet/common/FSMA.h"
#include <functional>
#include <vector>
#include "inet/queueing/contract/IPacketQueue.h"
#include "LoRaMacControlInfo_m.h"
#include "LoRaMacFrame_m.h"
#include "inet/common/Protocol.h"
#include "inet/queueing/contract/IActivePacketSink.h"
#include "inet/queueing/contract/IPacketQueue.h"
#include "inet/linklayer/contract/IMacProtocol.h"

#include "LoRaRadio.h"

#include <omnetpp.h>

namespace flora {

using namespace physicallayer;

/**
 * Based on CSMA class
 */

class LoRaMac : public MacProtocolBase, public IMacProtocol, public queueing::IActivePacketSink
{
  protected:
    /**
     * @name Configuration parameters
     */
    //@{
    MacAddress address;
    bool useAck = true;
    double bitrate = NaN;
    int headerLength = -1;
    int ackLength = -1;
    simtime_t ackTimeout = -1;
    simtime_t slotTime = -1;
    simtime_t sifsTime = -1;
    simtime_t difsTime = -1;
    simtime_t waitDelay1Time = -1;
    simtime_t listening1Time = -1;
    simtime_t waitDelay2Time = -1;
    simtime_t listening2Time = -1;
    int retryLimit = -1;
    int cwMin = -1;
    int cwMax = -1;
    int cwMulticast = -1;
    int sequenceNumber = 0;
    //@}

    /** End of the Short Inter-Frame Time period */
    cMessage *endSifs = nullptr;

    /** End of the Data Inter-Frame Time period */
    cMessage *endDifs = nullptr;

    /** End of the backoff period */
    cMessage *endBackoff = nullptr;

    /** End of the ack timeout */
    cMessage *endAckTimeout = nullptr;

    // ---------------------------------------------------------------
    // AFLoRa-inspired additions (confirmed uplinks, duty cycle, TX queue
    // drop-on-full). All new behaviour is gated on NED parameters so
    // legacy unconfirmed simulations run unchanged.
    // ---------------------------------------------------------------

    /** True while the duty-cycle cooldown after the last TX is active. */
    bool dcTimeOff = false;

    /** Enable the AFLoRa-style duty-cycle regulator. */
    bool dutyCycleEnabled = false;

    /** Percent of airtime allowed per sub-band (e.g. 1.0 ⇒ 1 %). */
    double dutyCyclePercent = 1.0;

    /** True while we are waiting on an ACK for the current (confirmed) TX. */
    bool ACKPending = false;

    /** Enable confirmed uplinks + ACK retries. */
    bool useAckEnabled = false;

    /** Current retry count for the confirmed frame at the head of the queue. */
    int countRetry = 0;

    /** Maximum number of retries before dropping a confirmed frame. */
    int maxRetry = 8;

    /** EU868 multi-channel hopping (MAC-level). 1 = no hopping. */
    int numberOfChannels = 1;
    /** Base center frequency in Hz; channels = base + k*200kHz, k=0..N-1. */
    double baseCFHz = 868e6;

    /** Self-message for re-attempting a confirmed TX after RX2 times out. */
    cMessage *retransmission = nullptr;

    /** Self-message fired when duty-cycle cooldown expires. */
    cMessage *endDCTimeOff = nullptr;

    // AFLoRa-style stats
    long numSentConfirmed = 0;
    long numSentUnconfirmed = 0;
    long numAckReceived = 0;
    long numAckNotReceived = 0;
    long numDroppedDC = 0;        // uplink packets dropped because queue was full
    long numRetryGivenUp = 0;

    // 2026-11-17 (Garlisi): opt-in corrections, see LoRaMac.ned. With deferFsmEntryActions the entry
    // actions of the states are collected while the FSM runs and executed after it has settled
    // (the INET 4.6 Fsm::insertDelayedAction / executeDelayedActions of FLoRa 1.3.2, here in INET 4.4).
    bool deferFsmEntryActions = false;
    bool keepQueuedDuringDutyCycle = false;
    std::vector<std::function<void()>> fsmDelayedActions;
    void fsmEntry(std::function<void()> action);
    void executeFsmDelayedActions();

    // ---------------------------------------------------------------
    // NbTrans (LoRaWAN spec §4.2 / ADRopt paper) — MAC-level retx
    // After RX2 closes without downlink, the MAC re-sends the same
    // frame up to (nbTrans-1) additional times, waiting a full TX+RX
    // cycle between each attempt. This mirrors ns-3's implementation.
    // ---------------------------------------------------------------
    int nbTransRepetitionsLeft = 0;
    Packet *nbTransRetxFrame = nullptr;   // stored copy for re-TX
    cMessage *nbTransRetx = nullptr;      // self-msg to trigger repetition

    /**
     * @name CsmaCaMac state variables
     * Various state information checked and modified according to the state machine.
     */
    //@{
    enum State {
        IDLE,
        TRANSMIT,
        WAIT_DELAY_1,
        LISTENING_1,
        RECEIVING_1,
        WAIT_DELAY_2,
        LISTENING_2,
        RECEIVING_2,
    };

    IRadio *radio = nullptr;
    IRadio::TransmissionState transmissionState = IRadio::TRANSMISSION_STATE_UNDEFINED;
    IRadio::ReceptionState receptionState = IRadio::RECEPTION_STATE_UNDEFINED;

    cFSM fsm;

    /** Remaining backoff period in seconds */
    simtime_t backoffPeriod = -1;

    /** Number of frame retransmission attempts. */
    int retryCounter = -1;

    /** Messages received from upper layer and to be transmitted later */
    cPacketQueue transmissionQueue;

    /** Passive queue module to request messages from */
    cPacketQueue *queueModule = nullptr;
    //@}

    /** @name Timer messages */
    //@{
    /** Timeout after the transmission of a Data frame */
    cMessage *endTransmission = nullptr;

    /** Timeout after the reception of a Data frame */
    cMessage *endReception = nullptr;

    /** Timeout after the reception of a Data frame */
    cMessage *droppedPacket = nullptr;

    /** End of the Delay_1 */
    cMessage *endDelay_1 = nullptr;

    /** End of the Listening_1 */
    cMessage *endListening_1 = nullptr;

    /** End of the Delay_2 */
    cMessage *endDelay_2 = nullptr;

    /** End of the Listening_2 */
    cMessage *endListening_2 = nullptr;

    /** Radio state change self message. Currently this is optimized away and sent directly */
    cMessage *mediumStateChange = nullptr;
    //@}

    /** @name Statistics */
    //@{
    long numRetry;
    long numSentWithoutRetry;
    long numGivenUp;
    long numCollision;
    long numSent;
    long numReceived;
    long numSentBroadcast;
    long numReceivedBroadcast;
    //@}

    /**
     * Per-packet trace vectors (ED-side) for loss localization.
     *
     * These record the (transmitterAddress, sequenceNumber) tuple of each
     * uplink transmitted by the ED MAC.
     */
    omnetpp::cOutVector trace_ed_mac_tx_addr;
    omnetpp::cOutVector trace_ed_mac_tx_seq;

  public:
    /**
     * @name Construction functions
     */
    //@{
    virtual ~LoRaMac();
    //@}
    virtual MacAddress getAddress();
    virtual queueing::IPassivePacketSource *getProvider(cGate *gate) override;
    virtual void handleCanPullPacketChanged(cGate *gate) override;
    virtual void handlePullPacketProcessed(Packet *packet, cGate *gate, bool successful) override;

  protected:
    /**
     * @name Initialization functions
     */
    //@{
    /** @brief Initialization of the module and its variables */
    virtual void initialize(int stage) override;
    virtual void finish() override;
    virtual void configureNetworkInterface() override;
    //@}

    /**
     * @name Message handing functions
     * @brief Functions called from other classes to notify about state changes and to handle messages.
     */
    //@{
    virtual void handleSelfMessage(cMessage *msg) override;
    virtual void handleUpperPacket(Packet *packet) override;
    virtual void handleLowerPacket(Packet *packet) override;
    virtual void handleWithFsm(cMessage *msg);

    virtual void receiveSignal(cComponent *source, simsignal_t signalID, intval_t value, cObject *details) override;

    virtual Packet *encapsulate(Packet *msg);
    virtual Packet *decapsulate(Packet *frame);
    //@}

    // OperationalBase:
    virtual void handleStartOperation(LifecycleOperation *operation) override {}    //TODO implementation
    virtual void handleStopOperation(LifecycleOperation *operation) override {}    //TODO implementation
    virtual void handleCrashOperation(LifecycleOperation *operation) override {}    //TODO implementation

    /**
     * @name Frame transmission functions
     */
    //@{
    virtual void sendDataFrame(Packet *frameToSend);
    virtual void sendAckFrame();
    //virtual void sendJoinFrame();
    //@}

    /**
     * @name Utility functions
     */
    //@{
    virtual void finishCurrentTransmission();
    virtual Packet *getCurrentTransmission();

    virtual bool isReceiving();
    virtual bool isAck(const Ptr<const LoRaMacFrame> &frame);
    virtual bool isBroadcast(const Ptr<const LoRaMacFrame> & msg);
    virtual bool isForUs(const Ptr<const LoRaMacFrame> &msg);

    void turnOnReceiver(void);
    void turnOffReceiver(void);
    virtual void processUpperPacket();

    // AFLoRa-inspired helpers
    /** Airtime-based duty-cycle cooldown (seconds) for the current SF. */
    virtual simtime_t getDutyCycleTimeOff(int sf) const;
    /** Invoked at end of RX2 when no ACK arrived — retry or give up. */
    virtual void handleRx2Timeout();
    /** Release stored NbTrans retx frame and cancel pending self-msg. */
    virtual void clearNbTransState();
    //@}
};

} // namespace inet

#endif // ifndef __LORAMAC_H
