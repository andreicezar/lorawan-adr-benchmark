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

#ifndef __LORA_OMNET_SIMPLELORAAPP_H_
#define __LORA_OMNET_SIMPLELORAAPP_H_

#include <omnetpp.h>
#include "inet/common/lifecycle/ILifecycle.h"
#include "inet/common/lifecycle/NodeStatus.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/lifecycle/LifecycleOperation.h"

#include "LoRaAppPacket_m.h"
#include "LoRa/LoRaMacControlInfo_m.h"
#include "LoRa/LoRaRadio.h"

#include <cstdint>
#include <deque>
#include <vector>

using namespace omnetpp;
using namespace inet;

namespace flora {

/**
 * TODO - Generated class
 */
class SimpleLoRaApp : public cSimpleModule, public ILifecycle
{
    protected:
        void initialize(int stage) override;
        void finish() override;
        int numInitStages() const override { return NUM_INIT_STAGES; }
        void handleMessage(cMessage *msg) override;
        virtual bool handleOperationStage(LifecycleOperation *operation, IDoneCallback *doneCallback) override;

        void handleMessageFromLowerLayer(cMessage *msg);
        std::pair<double,double> generateUniformCircleCoordinates(double radius, double gatewayX, double gatewayY);
        void sendJoinRequest();
        // ADRopt+FEC: send the actual frame on the wire. Used both for
        // the original transmission and for any NbTrans repetitions.
        void sendOneCopy(int seqNoForLogging);
        void sendDownMgmtPacket();

        int numberOfPacketsToSend;
        int sentPackets;
        int receivedADRCommands;
        int lastSentMeasurement;
        simtime_t timeToFirstPacket;
        simtime_t timeToNextPacket;

        cMessage *configureLoRaParameters;
        cMessage *sendMeasurements;

        // ADRopt+FEC: NbTrans repetition self-message. Reuses the same
        // logical-payload semantics as the original transmission so the NS
        // sees them as duplicates of the same uplink (paper §V).
        cMessage *sendRepetition = nullptr;
        int repetitionsRemaining = 0;

        //history of sent packets;
        cOutVector sfVector;
        cOutVector tpVector;
        // ADRopt+FEC additional traces.
        cOutVector crVector;
        cOutVector nbTransVector;

        //LoRa parameters control
        LoRaRadio *loRaRadio;

        void setSF(int SF);
        int getSF();
        void setTP(int TP);
        double getTP();
        void setCR(int CR);
        int getCR();
        void setCF(units::values::Hz CF);
        units::values::Hz getCF();
        void setBW(units::values::Hz BW);
        units::values::Hz getBW();

        // ADRopt-controlled NbTrans (number of MAC-layer repetitions).
        // Phase 3 implements NbTrans at application level: the same payload
        // is re-sent (NbTrans-1) more times, with a small inter-repetition
        // gap, sharing the same framing values. This is approximate w.r.t.
        // a true LoRaWAN MAC NbTrans implementation but matches the paper's
        // assumption that repetitions are independent observations seen by
        // the NS as duplicates of the same logical packet.
        int nbTrans = 1;

        // Inter-repetition delay (seconds). Read from .ned. Default zero
        // means: schedule immediately so reps go back-to-back at the next
        // simulation event boundary, respecting the rest of the stack's
        // duty-cycle / channel-busy logic.
        double nbTransRepetitionDelay = 0.0;


        //variables to control ADR
        bool evaluateADRinNode;
        int ADR_ACK_CNT = 0;
        int ADR_ACK_LIMIT = 64; //64;
        int ADR_ACK_DELAY = 32; //32;
        bool sendNextPacketWithADRACKReq = false;
        void increaseSFIfPossible();

        // EU868 multi-channel hopping
        int numberOfChannels = 1;
        units::values::Hz baseCF = units::values::Hz(868100000);
        void randomizeChannel();

        // Scenarii reale (flora_reala): traficul pe grupuri, vezi SimpleLoRaApp.ned.
        std::string trafficMode;
        double trafficP1 = 0;
        double trafficP2 = 0;
        simtime_t stopTime = -1;
        int trafficPayload = 15;
        double nextTrafficInterval();
        double standardTimeOnAir(int sf) const;

    public:
        SimpleLoRaApp() {}
        simsignal_t LoRa_AppPacketSent;
        // Emitted only for FEC SOURCE frames (fecType==0), in addition to
        // LoRa_AppPacketSent. Lets the NS tally application source payloads
        // separately from CODED redundancy frames for a correct
        // DER-after-FEC denominator in gf256 mode.
        simsignal_t LoRa_AppSourcePacketSent;

    // --- Inter-packet FEC encoder state (paper [7]) ---
    protected:
        bool fecEnabled = false;
        int fecWindowSize = 32;
        int fecRedundancy = 2;
        int fecPayloadSize = 15;

        struct FecSourcePacket {
            uint16_t seq;
            std::vector<uint8_t> payload;
        };
        std::deque<FecSourcePacket> fecWindow;
        uint16_t fecNextSeq = 0;
        uint32_t fecSinceLastCoded = 0;

        // Deterministic SOURCE-drop pattern (see .ned doc). Parsed once
        // at initialize(); empty pattern → no drops.
        std::string fecDropPattern;
        int fecDropPeriod = 0;  // 0 = no dropping
        int fecDropDepth = 0;
        bool shouldDropFecSource(uint16_t seq) const;

        void sendFecSourceFrame();
        void sendFecCodedFrame();
        // Build and send a LoRa packet carrying FEC header fields.
        void sendFecPacket(int fecType, uint16_t baseFcnt, int windowSz,
                           uint32_t bitmap, const std::vector<uint8_t>& payload);
};

}

#endif

