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
    // Per-gateway history of SNR (dB) observed for this node, keyed by GW
    // IP. Each deque holds at most HistoryRange samples (oldest popped).
    std::map<L3Address, std::deque<double>> perGwSnrHistory;
    // Rolling log of (seqNo, gwSet) for the last HistoryRange packets; used
    // to compute per-GW max SNR over exactly the same window the paper uses.
    std::deque<int> adroptSeqWindow;
    int firstSeqNoSeen = -1;
    int totalReceivedPackets = 0;     // for PER estimation
    // Last LinkADR command values issued by the NS (they may not have been
    // applied by the ED yet when the next uplink arrives). Seeded on first
    // sighting from the actual frame contents.
    int lastIssuedSF = -1;
    double lastIssuedTxPowerDbm = -1;
    int lastIssuedNbTrans = 1;
    int lastIssuedCR = -1;     // -1 = "untouched" (default)

    // --- FEC ("logicalGeneration" model) state ---
    // Tracks which sequence numbers have been seen within the current
    // generation. When the generation closes, the receiver decides whether
    // the lost sources can be reconstructed thanks to redundancy frames
    // (modelled statistically, not actually transmitted).
    std::set<int> currentGenerationReceived;
    int currentGenerationStartSeq = -1;
    int totalSourcesRecovered = 0;       // raw uplinks recovered without FEC
    int totalSourcesRecoveredWithFec = 0; // sources recovered including FEC reconstructions
    int totalSourcesExpected = 0;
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

    // FEC reconstruction trace (when a generation closes and is recovered)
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

    // ----- FEC bookkeeping (logicalGeneration model) -----
    // Called for every accepted uplink, AFTER duplicates have been merged.
    // Updates the per-device generation buffer. Does NOT modify any frame.
    void updateFecGeneration(int nodeIndex, int seqNo);
    // Closes the open generation for the device, decides which sources are
    // declared recovered thanks to redundancy, updates the *_after_fec
    // counters, and resets the buffer.
    void closeFecGeneration(int nodeIndex);

    void receiveSignal(cComponent *source, simsignal_t signalID, intval_t value, cObject *details) override;
    bool evaluateADRinServer;

    // --- ADRopt configuration (read from .ned at init) ---
    int adroptHistoryRange = 20;
    double adroptPerMax = 0.3;
    double adroptMinTxPowerDbm = 2.0;
    double adroptMaxTxPowerDbm = 14.0;
    double adroptTxPowerStepDbm = 2.0;
    bool adroptAllowTxPowerReduction = true;
    bool adroptOptimizeTxPower = false;

    // --- ADRopt+FEC parameters (Phase 0). Non-prefixed legacy names above
    //     remain authoritative when enableADRopt=false. When enableADRopt=true
    //     the values below override the legacy ones at initialize() time.
    bool enableADRopt = false;
    bool enableFEC = false;
    int adrOptMinNbTrans = 1;
    int adrOptMaxNbTrans = 3;
    int adrOptPayloadSizeBytes = 20;
    // FEC parameters
    std::string fecMode = "logicalGeneration";
    int fecGenerationSize = 128;
    double fecRedundancyRatio = 0.30;

    // --- FEC global counters (also recordScalar at finish()) ---
    int fecTotalSourcesExpected = 0;
    int fecTotalSourcesReceivedRaw = 0;
    int fecTotalSourcesRecoveredWithFec = 0;
    int fecGenerationsClosed = 0;

    // GF(256) FEC decoder (used when fecMode == "gf256").
    std::unique_ptr<FecDecoder> fecDecoder;
    // Per-device counters updated by the GF(256) decoder callback.
    std::map<int, int> fecGf256RecoveredCount;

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
