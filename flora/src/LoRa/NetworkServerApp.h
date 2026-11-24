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

#ifndef __LORANETWORK_NETWORKSERVERAPP_H_
#define __LORANETWORK_NETWORKSERVERAPP_H_

#include <omnetpp.h>
#include "inet/physicallayer/wireless/common/contract/packetlevel/RadioControlInfo_m.h"
#include <vector>
#include <tuple>
#include <algorithm>
#include "inet/common/INETDefs.h"

#include "LoRaMacControlInfo_m.h"
#include "LoRaMacFrame_m.h"
#include "inet/applications/base/ApplicationBase.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "../LoRaApp/LoRaAppPacket_m.h"
#include <list>
#include <deque>
#include <map>
#include <set>
#include <memory>

#include "FecDecoder.h"

namespace flora {

class knownNode
{
public:
    MacAddress srcAddr;
    int framesFromLastADRCommand;
    int lastSeqNoProcessed;
    int numberOfSentADRPackets;
    std::list<double> adrListSNIR;
    cOutVector *historyAllSNIR;
    cOutVector *historyAllRSSI;
    cOutVector *receivedSeqNumber;
    cOutVector *calculatedSNRmargin;

    // --- ADRopt (Coutaud 2020) additional state ---
    // Paper §IV: a SINGLE shared channel history of the last HistoryRange
    // frames received by the NS. Each entry holds the per-gateway SNR (dB)
    // for that one network-received frame. Per-GW max SNR is then taken over
    // this shared window, so it spans the SAME set of transmissions as the
    // network-PER-based sizeS censoring correction (consistent statistics).
    // (Previously this was an independent HistoryRange-deep buffer PER gateway,
    //  which at multi-GW spanned more transmissions than sizeS accounted for
    //  and so over-estimated the SNR — see ADROPT_REPLICATION_HANDOFF §9.)
    std::deque<std::map<L3Address, double>> adroptChHistory;
    // Rolling log of seqNo for the last HistoryRange network frames; used to
    // compute the network PER over the same window.
    std::deque<int> adroptSeqWindow;
    // Adaptive snrHat safety margin (dB), integral feedback on measured PER
    // vs PERmax (see adrOptMarginEta). Mirrors ns-3 m_adaptiveMarginDb.
    double adroptAdaptiveMarginDb = 0.0;
    // ADR-TTN: rolling window of received uplink sequence numbers (last 20),
    // populated for every method in evaluateADR; used for the paper's NbTrans
    // adaptation rule (increase if PER>0.3, decrease if PER<0.05).
    std::deque<int> ttnRxSeqWindow;
    int firstSeqNoSeen = -1;
    int totalReceivedPackets = 0;     // for PER estimation
    // Last LinkADR command values issued by the NS (they may not have been
    // applied by the ED yet when the next uplink arrives). Seeded on first
    // sighting from the actual frame contents.
    int lastIssuedSF = -1;
    double lastIssuedTxPowerDbm = -1;
    int lastIssuedNbTrans = 1;
    int lastIssuedCR = -1;     // -1 = "untouched" (default)
};

class knownGW
{
public:
    L3Address ipAddr;
};

class receivedPacket
{
public:
    Packet* rcvdPacket = nullptr;
    cMessage* endOfWaiting = nullptr;
    std::vector<std::tuple<L3Address, double, double>> possibleGateways; // <address, sinr, rssi>
};

class NetworkServerApp : public cSimpleModule, cListener
{
  protected:
    std::vector<knownNode> knownNodes;
    std::vector<knownGW> knownGateways;
    std::vector<receivedPacket> receivedPackets;
    int localPort = -1, destPort = -1;
    std::vector<std::tuple<MacAddress, int>> recvdPackets;
    // state
    UdpSocket socket;
    cMessage *selfMsg = nullptr;
    int totalReceivedPackets;
    std::string adrMethod;
    double adrDeviceMargin;
    std::string adrFloraCombining;   // adrMethod "flora": "max" or "avg" over the last 19 SNIR values
    std::map<int, int> numReceivedPerNode;

    // Per-packet trace vectors (NS) for loss localization
    cOutVector trace_ns_rx_addr;
    cOutVector trace_ns_rx_seq;
    cOutVector trace_ns_accept_addr;
    cOutVector trace_ns_accept_seq;
    cOutVector trace_ns_reject_oldseq_addr;
    cOutVector trace_ns_reject_oldseq_seq;
    cOutVector trace_ns_merge_duplicate_addr;
    cOutVector trace_ns_merge_duplicate_seq;

    // ADRopt decision trace (port of ns-3 AdrOptDecision trace)
    cOutVector trace_adropt_addr;
    cOutVector trace_adropt_sf;
    cOutVector trace_adropt_nbtrans;
    cOutVector trace_adropt_tp;
    cOutVector trace_adropt_predPER;
    cOutVector trace_adropt_perCurrent;
    // Diagnostic (Phase 1): estimated mean SNR fed to the FER model, the
    // best-GW snrHat, and the effective perTarget at the decision.
    cOutVector trace_adropt_snrHatBest;
    cOutVector trace_adropt_snrApproxMax;
    cOutVector trace_adropt_perTarget;

    // FEC reconstruction trace: fires once per GF(256) decoder recovery
    // event (direct SOURCE ingestion or FEC reconstruction). Value of
    // trace_fec_recovered_count is always 1; sum per node = total recovered.
    cOutVector trace_fec_recovered_addr;
    cOutVector trace_fec_recovered_count;

  protected:
    virtual void initialize(int stage) override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
    void processLoraMACPacket(Packet *pk);
    void startUDP();
    void setSocketOptions();
    virtual int numInitStages() const override { return NUM_INIT_STAGES; }
    bool isPacketProcessed(const Ptr<const LoRaMacFrame> &);
    void updateKnownNodes(Packet* pkt);
    void addPktToProcessingTable(Packet* pkt);
    void processScheduledPacket(cMessage* selfMsg);
    void evaluateADR(Packet *pkt, L3Address pickedGateway, double SNIRinGW, double RSSIinGW);
    // ADRopt (Coutaud, Heusse, Tourancheau — WiMob 2020) controller.
    // Produces (SF, NbTrans, TxPower) that minimises ToA under PER <= PERmax.
    // Writes to `outOptions` in place. Returns true when a LinkADR command
    // should be emitted (i.e. at least one setting changed).
    bool evaluateADROpt(int nodeIndex,
                        const Ptr<const LoRaMacFrame>& frame,
                        LoRaOptions& outOptions);
    // ADR-TTN network PER over the device's received-sequence window
    // (1 - received/(maxSeq-minSeq+1)); used for the NbTrans adaptation rule.
    double ttnCurrentPer(const knownNode& node) const;

    void receiveSignal(cComponent *source, simsignal_t signalID, intval_t value, cObject *details) override;
    bool evaluateADRinServer;

    // --- ADRopt configuration (read from .ned at init) ---
    int adroptHistoryRange = 20;
    double adroptPerMax = 0.3;
    double adroptMarginEta = 0.0; // adaptive-margin integral gain; 0 = stock
    double adroptTxPowerPerRatio = 1.0; // TP-reduction guard vs measured PER; 1.0 = stock
    double adroptNbTransFloorPer = 1.0; // NbTrans>=2 floor when measured PER > this; 1.0 = stock
    double adroptDutyCycleBudgetS = 0.0;  // airtime budget per uplink period (s); 0 = off (stock)
    int adroptDutyCyclePayloadBytes = 28; // PHY payload (bytes) for the budget's ToA
    int adroptDecisionPeriod = 20;      // unique frames between decisions; 1 = legacy (every frame)
    bool adroptAlwaysSendDecision = true; // with period > 1, send at every decision
    bool adrTtnCadence = true; // standard ADR: every frame, send on change/ADRACKReq; false = legacy
    double adroptMinTxPowerDbm = 2.0;
    double adroptMaxTxPowerDbm = 14.0;
    double adroptTxPowerStepDbm = 2.0;
    bool adroptAllowTxPowerReduction = true;
    bool adroptOptimizeTxPower = false;
    // With adroptOptimizeTxPower: true = paper rule (maximum power unless (SF7, NbTrans=1)).
    bool adroptTxPowerPaperRule = false;

    // --- ADRopt+FEC parameters (Phase 0). Non-prefixed legacy names above
    //     remain authoritative when enableADRopt=false. When enableADRopt=true
    //     the values below override the legacy ones at initialize() time.
    bool enableADRopt = false;
    bool enableFEC = false;
    int adrOptMinNbTrans = 1;
    int adrOptMaxNbTrans = 3;
    int adrOptPayloadSizeBytes = 20;

    // --- SNR-feedback calibration (FL-3 fix) ---
    // FLoRa's analog model sets the background-noise power equal to the
    // per-SF receiver sensitivity, so frame->getSNIR() is the MARGIN ABOVE
    // SENSITIVITY, not a true SNR referenced to a thermal noise floor.
    // ADRopt's FER model expects a true SNR vs a fixed per-SF demod floor
    // (paper §III). Left uncorrected, the SNR fed to ADRopt is too
    // optimistic by sensitivity(SF)+thermalFloor ≈ +7 dB (SF7) … +20 dB
    // (SF12). When adrOptTrueSnr=true we subtract that gap so the value
    // ADRopt consumes matches ns-3's RxPowerToSnr (true SNR ≈ meanSnrDb).
    bool adrOptTrueSnr = false;
    // Thermal noise floor reference (dBm). Matches the value used by the
    // fixed-SNR path-loss injection and by ns-3 (NF=6, BW=125 kHz →
    // -174+10log10(125e3)+6 ≈ -117 dBm).
    double adrOptNoiseFloorDbm = -117.0;
    // 125 kHz sensitivity table (SF7..SF12), identical to LoRaReceiver.
    double snrCalibSensitivityDbm[6] = {-124.0, -127.0, -130.0, -133.0, -135.0, -137.0};
    // Optional steady-state warmup gate for ADRopt SNR feedback (FL-2):
    // ignore the first N received frames per node before feeding ADRopt.
    int adrOptWarmupFrames = 0;
    // Verbose per-uplink SNR-feedback log (FL-3 probe).
    bool adrOptLogSnrFeed = false;

    // GF(256) FEC decoder (used when fecMode == "gf256").
    std::unique_ptr<FecDecoder> fecDecoder;
    // Per-device counters updated by the GF(256) decoder callback.
    std::map<int, int> fecGf256RecoveredCount;
    // Emitted sources whose payload differs from the encoder's (should be 0).
    int fecGf256PayloadMismatch = 0;

    cHistogram receivedRSSI;
  public:
    simsignal_t LoRa_ServerPacketReceived;
    // Cached IDs of the two subscribed app-layer send signals, so
    // receiveSignal() can tell SOURCE-only emissions apart from the
    // all-frames LoRa_AppPacketSent emission.
    simsignal_t sigAppPacketSent = -1;
    simsignal_t sigAppSourcePacketSent = -1;
    int counterOfSentPacketsFromNodes = 0;
    // FEC SOURCE frames sent (gf256 mode). Excludes CODED redundancy
    // frames; used as the DER-after-FEC denominator.
    int counterOfSentSourcePackets = 0;
    int counterOfSentPacketsFromNodesPerSF[6];
    int counterUniqueReceivedPackets = 0;
    int counterUniqueReceivedPacketsPerSF[6];
};
} //namespace inet
#endif
