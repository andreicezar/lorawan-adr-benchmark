/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * ADRopt: Coutaud, Heusse, Tourancheau, WiMob 2020.
 */

#include "adr-opt-component.h"

#include "end-device-lorawan-mac.h"
#include "lora-frame-header.h"
#include "lorawan-mac-header.h"

#include "ns3/boolean.h"
#include "ns3/double.h"
#include "ns3/integer.h"
#include "ns3/log.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <vector>

namespace ns3
{
namespace lorawan
{

NS_LOG_COMPONENT_DEFINE("AdrOptComponent");
NS_OBJECT_ENSURE_REGISTERED(AdrOptComponent);

namespace
{
// LoRa time on air (s) for the duty-cycle budget (DutyCycleAirtimeBudget): Semtech
// AN1200.13, BW 125 kHz, CR 4/5, explicit header, CRC on, 8-symbol preamble, low data
// rate optimisation at SF11-12. Identical to FLoRa NetworkServerApp adroptLoraToaSeconds.
double
LoraToaSeconds(int sf, int payloadBytes)
{
    const double tSym = std::pow(2.0, sf) / 125000.0;
    const int de = (sf >= 11) ? 1 : 0;
    const double num = 8.0 * payloadBytes - 4.0 * sf + 28.0 + 16.0;
    const double nPayload = 8.0 + std::max(std::ceil(num / (4.0 * (sf - 2 * de))) * 5.0, 0.0);
    return (8.0 + 4.25 + nPayload) * tSym;
}
} // namespace

TypeId
AdrOptComponent::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::AdrOptComponent")
            .SetGroupName("lorawan")
            .SetParent<NetworkControllerComponent>()
            .AddConstructor<AdrOptComponent>()
            .AddAttribute("HistoryRange",
                          "Number of past frames used as the channel history window.",
                          IntegerValue(20),
                          MakeIntegerAccessor(&AdrOptComponent::m_historyRange),
                          MakeIntegerChecker<int>(1, 200))
            .AddAttribute("PERmax",
                          "Target maximum packet error rate (PER).",
                          DoubleValue(0.3),
                          MakeDoubleAccessor(&AdrOptComponent::m_perMax),
                          MakeDoubleChecker<double>(0.0, 1.0))
            .AddAttribute("AdaptiveMarginEta",
                          "Integral gain (dB per unit PER error) of the adaptive "
                          "snrHat safety margin: margin += eta*(PERcurrent-PERmax), "
                          "clamped to [0,12] dB. Compensates any optimism of the "
                          "Rayleigh-only FER model (e.g. log-normal shadowing) "
                          "using the measured, censoring-immune PER. "
                          "0 = disabled (stock ADRopt).",
                          DoubleValue(0.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_adaptiveMarginEta),
                          // 100 (was 20 until 2026-10-03): eta = 32 aborted; FLoRa has no limit
                          MakeDoubleChecker<double>(0.0, 100.0))
            .AddAttribute("NbTransFloorPer",
                          "NbTrans>=2 floor threshold (handoff fix B): when "
                          "the ED's measured PER exceeds this, the (SF, NbTrans) "
                          "search space's minimum NbTrans is raised to 2. "
                          "Forces temporal diversity for EDs the Rayleigh-only "
                          "cost function otherwise leaves at NbTrans=1 despite "
                          "measurable loss. 1.0 = disabled; recommended "
                          "0.05..0.20 (ADR-TTN uses 0.3 for its own rule, but "
                          "ADRopt's PERmax with FEC is 0.3 so we trigger earlier).",
                          DoubleValue(1.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_nbTransFloorPer),
                          MakeDoubleChecker<double>(0.0, 1.0))
            .AddAttribute("TxPowerPerRatio",
                          "TX-power reduction guard ratio (handoff §8 power-control "
                          "fix A): when ADRopt picks (SF7,NbTrans=1) and would reduce "
                          "TX power, only allow it if the ED's measured PER is below "
                          "ratio*PERmax. Prevents power savings from cannibalising "
                          "reliability when the Rayleigh-only FER model underestimates "
                          "loss under shadowing. 1.0 = disabled (stock behaviour); "
                          "lower = more conservative; 0.5 = half-target headroom. "
                          "Only takes effect when OptimizeTxPower=true.",
                          DoubleValue(1.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_txPowerPerRatio),
                          MakeDoubleChecker<double>(0.0, 1.0))
            .AddAttribute("MaxTxPowerDbm",
                          "Maximum permitted transmission power, in dBm.",
                          DoubleValue(14.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_maxTxPowerDbm),
                          MakeDoubleChecker<double>())
            .AddAttribute("MinTxPowerDbm",
                          "Minimum permitted transmission power, in dBm.",
                          DoubleValue(2.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_minTxPowerDbm),
                          MakeDoubleChecker<double>())
            .AddAttribute("TxPowerStepDbm",
                          "Step size for transmission power adjustments, in dB.",
                          DoubleValue(2.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_txPowerStepDbm),
                          MakeDoubleChecker<double>(0.5, 10.0))
            .AddAttribute("OptimizeTxPower",
                          "Whether ADRopt should search over TxPower values. Disabled by "
                          "default to match the paper's constant-TxPower formulation.",
                          BooleanValue(false),
                          MakeBooleanAccessor(&AdrOptComponent::m_optimizeTxPower),
                          MakeBooleanChecker())
            .AddAttribute("FallbackKeepTxPower",
                          "When no configuration meets the PER target, ADRopt falls back to "
                          "the most robust one (SF12, max NbTrans). With OptimizeTxPower=false "
                          "and this attribute true, the fallback keeps the device's current TX "
                          "power, as in the paper's constant-TxPower formulation (its 'most "
                          "robust configuration' is SF12 + NbTrans=3 + FEC; power is not a "
                          "variable). false = previous behaviour: the fallback also sets the "
                          "maximum TX power, which with OptimizeTxPower=false is never lowered "
                          "again. Has no effect when OptimizeTxPower=true.",
                          BooleanValue(false),
                          MakeBooleanAccessor(&AdrOptComponent::m_fallbackKeepTxPower),
                          MakeBooleanChecker())
            .AddAttribute("AllowTxPowerReduction",
                          "Whether to reduce TxPower once (SF,NbTrans) reach (SF7,1).",
                          BooleanValue(true),
                          MakeBooleanAccessor(&AdrOptComponent::m_allowTxPowerReduction),
                          MakeBooleanChecker())
            .AddAttribute("FecEnabled",
                          "When true, the PER ceiling is PERmax as-is (paper: 0.3 with "
                          "inter-packet FEC). When false, it is clamped to min(PERmax, 0.1) "
                          "— a legacy safety clamp, NOT a paper value (the paper does not "
                          "specify a no-FEC PER target; set PERmax=0.01 to match FLoRa). "
                          "The adropt SNR sweep leaves this true and passes PERmax per run.",
                          BooleanValue(true),
                          MakeBooleanAccessor(&AdrOptComponent::m_fecEnabled),
                          MakeBooleanChecker())
            .AddAttribute("MaxNbTrans",
                          "Upper bound of the NbTrans search range (lower bound is 1). "
                          "Default 3 matches the paper. Set to 1 to disable adaptive "
                          "NbTrans entirely (search only SF and TxPower).",
                          UintegerValue(3),
                          MakeUintegerAccessor(&AdrOptComponent::m_maxNbTrans),
                          MakeUintegerChecker<uint8_t>(1, 3))
            .AddAttribute("DecisionPeriod",
                          "Unique uplinks between two ADRopt decisions. The paper's network "
                          "server decides when a downlink is due (Algo. 1), on the last "
                          "HistoryRange frames; 20 = one decision per history window. "
                          "Gateway copies and NbTrans repetitions share a frame counter and "
                          "count once. 1 = legacy: decide at every reply opportunity and send "
                          "only on change (all results up to 2026-09-28).",
                          IntegerValue(20),
                          MakeIntegerAccessor(&AdrOptComponent::m_decisionPeriod),
                          MakeIntegerChecker<int>(1, 1000))
            .AddAttribute("AlwaysSendDecision",
                          "With DecisionPeriod > 1: send the LinkAdrReq at every decision, even "
                          "when the configuration does not change, since the decision answers "
                          "the device. false = send only on change. Ignored when "
                          "DecisionPeriod = 1.",
                          BooleanValue(true),
                          MakeBooleanAccessor(&AdrOptComponent::m_alwaysSendDecision),
                          MakeBooleanChecker())
            .AddAttribute("DutyCycleAirtimeBudget",
                          "Duty-cycle-feasible search (2026-10-02, our extension, not in the "
                          "paper): airtime budget per uplink period in seconds (duty cycle x "
                          "period, e.g. 1% x 300 s = 3 s). With a budget > 0 only (SF, NbTrans) "
                          "with ToA(SF, DutyCyclePayloadBytes) * NbTrans <= budget are "
                          "considered, and the fallback is the lowest-PER configuration within "
                          "the budget instead of (SF12, MaxNbTrans), which a 1% duty cycle "
                          "cannot sustain at 300 s. 0 = off (stock ADRopt). Mirrors FLoRa "
                          "adrOptDutyCycleBudget.",
                          DoubleValue(0.0),
                          MakeDoubleAccessor(&AdrOptComponent::m_dutyCycleBudgetS),
                          MakeDoubleChecker<double>(0.0))
            .AddAttribute("DutyCyclePayloadBytes",
                          "PHY payload in bytes used for the duty-cycle budget's ToA: 15 B "
                          "application payload + 13 B LoRaWAN header and MIC.",
                          UintegerValue(28),
                          MakeUintegerAccessor(&AdrOptComponent::m_dutyCyclePayloadBytes),
                          MakeUintegerChecker<uint32_t>(1, 255))
            .AddAttribute("TxPowerPaperRule",
                          "TX-power rule with OptimizeTxPower=true (2026-10-05). The paper keeps "
                          "PTx constant and reduces it from its maximum only when the signal is "
                          "very strong and SF and NbTrans are at their lowest values. true = that "
                          "rule: (SF, NbTrans) are chosen at maximum power (minimum ToA, then lower "
                          "predicted PER, then lower SF); every configuration except (SF7, "
                          "NbTrans=1) uses the maximum power; at (SF7, 1) the lowest power that "
                          "still meets the target is used, unless TxPowerPerRatio blocks a "
                          "reduction below the current power. false = previous behaviour: hold the "
                          "device's current power unless the pick is (SF7, 1). Mirrors FLoRa "
                          "adrOptTxPowerPaperRule.",
                          BooleanValue(false),
                          MakeBooleanAccessor(&AdrOptComponent::m_txPowerPaperRule),
                          MakeBooleanChecker())
            .AddTraceSource("AdrOptDecision",
                            "Emitted when ADRopt produces a LinkAdrReq decision.",
                            MakeTraceSourceAccessor(&AdrOptComponent::m_decisionTrace),
                            "ns3::AdrOptComponent::DecisionTracedCallback");
    return tid;
}

AdrOptComponent::AdrOptComponent()
    : m_historyRange(20),
      m_perMax(0.3),
      m_maxTxPowerDbm(14.0),
      m_minTxPowerDbm(2.0),
      m_txPowerStepDbm(2.0),
      m_optimizeTxPower(false),
      m_fallbackKeepTxPower(false),
      m_allowTxPowerReduction(true),
      m_fecEnabled(true),
      m_maxNbTrans(3),
      m_decisionPeriod(20),
      m_alwaysSendDecision(true),
      m_dutyCycleBudgetS(0.0),
      m_dutyCyclePayloadBytes(28),
      m_txPowerPaperRule(false)
{
}

AdrOptComponent::~AdrOptComponent()
{
}

void
AdrOptComponent::OnReceivedPacket(Ptr<const Packet> packet,
                                  Ptr<EndDeviceStatus> status,
                                  Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this << packet << networkStatus);

    if (m_decisionPeriod <= 1)
    {
        return;
    }

    // Count unique uplinks for the decision period: called once per GW copy and once per NbTrans
    // repetition, counting a frame only when its FCnt is new. A repetition carries the NEXT
    // packet's FCnt (C3, UPGRADE v0.3.7 in EndDeviceLorawanMac::DoSend): it can count as that one.
    Ptr<Packet> copy = packet->Copy();
    LorawanMacHeader mHdr;
    copy->RemoveHeader(mHdr);
    if (!mHdr.IsUplink())
    {
        return;
    }
    LoraFrameHeader fHdr;
    fHdr.SetAsUplink();
    copy->RemoveHeader(fHdr);

    const LoraDeviceAddress addr = fHdr.GetAddress();
    const uint16_t fcnt = fHdr.GetFCnt();
    auto it = m_lastCountedFCnt.find(addr);
    if (it != m_lastCountedFCnt.end() && fcnt <= it->second)
    {
        return;
    }
    m_lastCountedFCnt[addr] = fcnt;
    ++m_framesSinceDecision[addr];
}

void
AdrOptComponent::OnFailedReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this << networkStatus);
}

void
AdrOptComponent::BeforeSendingReply(Ptr<EndDeviceStatus> status,
                                    Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this << status << networkStatus);

    Ptr<Packet> myPacket = status->GetLastPacketReceivedFromDevice()->Copy();
    LorawanMacHeader mHdr;
    LoraFrameHeader fHdr;
    fHdr.SetAsUplink();
    myPacket->RemoveHeader(mHdr);
    myPacket->RemoveHeader(fHdr);

    if (!fHdr.GetAdr())
    {
        return;
    }

    if (static_cast<int>(status->GetReceivedPacketList().size()) < m_historyRange)
    {
        NS_LOG_DEBUG("Not enough history for ADRopt: "
                     << status->GetReceivedPacketList().size() << " < " << m_historyRange);
        return;
    }

    if (m_decisionPeriod > 1)
    {
        // Paper Algo. 1: decide only when a downlink is due, once per history
        // window. If the reply opportunity of the frame that completes the period
        // is lost (no gateway free for RX1/RX2), the next opportunity decides.
        auto fs = m_framesSinceDecision.find(status->m_endDeviceAddress);
        if (fs == m_framesSinceDecision.end() || fs->second < m_decisionPeriod)
        {
            return;
        }
        fs->second = 0;
    }

    Decision d;
    AdrOptImplementation(status, &d);

    const LoraDeviceAddress addr = status->m_endDeviceAddress;
    const uint8_t currentSf = status->GetFirstReceiveWindowSpreadingFactor();
    const double currentTxPowerDbm = status->GetMac()->GetTransmissionPowerDbm();
    uint8_t currentNbTrans;
    {
        auto it = m_lastIssuedNbTrans.find(addr);
        currentNbTrans = (it != m_lastIssuedNbTrans.end())
                             ? it->second
                             : status->GetMac()->GetMaxNumberOfTransmissions();
    }

    const double perCurrent = GetCurrentPer(status->GetReceivedPacketList(), m_historyRange);

    const uint8_t newDr = SfToDr(d.sf);
    const bool changed = (d.sf != currentSf) || (d.nbTrans != currentNbTrans) ||
                         (std::fabs(d.txPowerDbm - currentTxPowerDbm) > 1e-6);

    // Legacy (DecisionPeriod = 1): emit only on change. Periodic decisions answer
    // the device, so by default they are sent even when nothing changes.
    const bool send = changed || (m_decisionPeriod > 1 && m_alwaysSendDecision);
    if (!send)
    {
        NS_LOG_DEBUG("ADRopt: no change needed");
        return;
    }

    std::list<int> enabledChannels = {0, 1, 2};

    status->m_reply.frameHeader.AddLinkAdrReq(newDr,
                                              TxPowerDbmToIndex(d.txPowerDbm),
                                              enabledChannels,
                                              d.nbTrans);
    status->m_reply.frameHeader.SetAsDownlink();
    status->m_reply.macHeader.SetMType(LorawanMacHeader::UNCONFIRMED_DATA_DOWN);
    status->m_reply.needsReply = true;

    m_lastIssuedNbTrans[addr] = d.nbTrans;

    NS_LOG_DEBUG("ADRopt: addr=" << addr << " SF=" << (unsigned)d.sf
                                 << " NbTrans=" << (unsigned)d.nbTrans
                                 << " Ptx=" << d.txPowerDbm << "dBm PER=" << d.predictedPer
                                 << " PERcurrent=" << perCurrent);

    m_decisionTrace(addr, newDr, d.nbTrans, d.txPowerDbm, d.predictedPer, perCurrent);
}

void
AdrOptComponent::AdrOptImplementation(Ptr<EndDeviceStatus> status, Decision* out)
{
    const EndDeviceStatus::ReceivedPacketList& packetList = status->GetReceivedPacketList();
    const double perCurrent = GetCurrentPer(packetList, m_historyRange);

    const LoraDeviceAddress addr = status->m_endDeviceAddress;
    uint8_t nbTransCurrent;
    {
        auto it = m_lastIssuedNbTrans.find(addr);
        nbTransCurrent = (it != m_lastIssuedNbTrans.end())
                             ? it->second
                             : status->GetMac()->GetMaxNumberOfTransmissions();
    }
    if (nbTransCurrent == 0)
    {
        nbTransCurrent = 1;
    }

    const double perClamped = std::min(perCurrent, 0.99);
    // Paper formula (§V):
    //   sizeS = historyRange / (1 - PERcurrent) * NbTrans
    // The observed history stores successfully received packets, so we
    // reconstruct the underlying sample size before PER censoring and
    // multiply by the current repetition count (each logical packet
    // produces NbTrans independent physical frame observations).
    double sizeS = static_cast<double>(m_historyRange) /
                   (1.0 - perClamped) * static_cast<double>(nbTransCurrent);
    if (sizeS < 2.0)
    {
        sizeS = 2.0;
    }
    const double snrApproxMax = ComputeSnrApproxMax(sizeS);

    std::set<Address> gws = GetReceptionGateways(packetList, m_historyRange);
    if (gws.empty())
    {
        out->sf = 12;
        out->nbTrans = 3;
        // DutyCycleAirtimeBudget: the most repetitions at SF12 that fit the budget.
        while (m_dutyCycleBudgetS > 0.0 && out->nbTrans > 1 &&
               LoraToaSeconds(12, m_dutyCyclePayloadBytes) * out->nbTrans > m_dutyCycleBudgetS + 1e-9)
        {
            --out->nbTrans;
        }
        // See FallbackKeepTxPower: constant TX power unless power is a decision variable.
        out->txPowerDbm = (m_fallbackKeepTxPower && !m_optimizeTxPower)
                              ? status->GetMac()->GetTransmissionPowerDbm()
                              : m_maxTxPowerDbm;
        out->predictedPer = 1.0;
        return;
    }

    // Adaptive margin (0 when AdaptiveMarginEta==0 = stock ADRopt): integral
    // feedback on measured-vs-target PER, compensating any optimism of the
    // Rayleigh-only estimator+FER model (e.g. shadowing).
    const double varMargin = UpdateAdaptiveMargin(addr, perCurrent);

    std::map<Address, double> snrHat;
    for (const Address& gw : gws)
    {
        const double maxSnr = GetMaxSnrForGw(gw, packetList, m_historyRange);
        snrHat[gw] = maxSnr - snrApproxMax - varMargin;
    }

    const double ptxRef = status->GetMac()->GetTransmissionPowerDbm();

    // PER ceiling = m_perMax when FEC is enabled. The paper sets it to 0.3
    // (FEC layer recovers up to 30% loss); the no-FEC case is NOT specified by
    // the paper (see ADROPT_REPLICATION_HANDOFF §2). In the adropt SNR sweep
    // FecEnabled is left at its true default and the scenario passes
    // PERmax=0.01 for no-FEC, so effectivePerMax=0.01 to match FLoRa. The
    // `min(m_perMax, 0.1)` clamp below only applies if a caller sets
    // FecEnabled=false; with perMax<=0.1 it is a no-op. NOTE: the old comment
    // "0.1 without FEC" was NOT from the paper — 0.1 appears nowhere as a PER
    // target there.
    const double effectivePerMax = m_fecEnabled ? m_perMax : std::min(m_perMax, 0.1);
    double perTarget = effectivePerMax;
    if (perCurrent > effectivePerMax)
    {
        perTarget = std::max(0.01, effectivePerMax - (perCurrent - effectivePerMax));
    }

    struct Candidate
    {
        uint8_t sf;
        uint8_t nbTrans;
        double ptxDbm;
        double per;
        double toa;
    };

    std::vector<Candidate> feasible;

    std::vector<double> ptxSteps;
    if (m_optimizeTxPower)
    {
        for (double p = m_maxTxPowerDbm; p >= m_minTxPowerDbm - 1e-9; p -= m_txPowerStepDbm)
        {
            ptxSteps.push_back(p);
        }
    }
    else
    {
        ptxSteps.push_back(ptxRef);
    }

    // Fix B (handoff): raise minimum NbTrans to 2 when measured PER exceeds
    // the configured threshold. Forces temporal diversity for EDs whose loss
    // the Rayleigh-only cost function otherwise dismisses. Default 1.0 →
    // disabled (perCurrent never exceeds 1.0).
    uint8_t effectiveMinNbTrans = 1;
    if (perCurrent > m_nbTransFloorPer)
        effectiveMinNbTrans = std::min<uint8_t>(2, m_maxNbTrans);

    for (uint8_t sf = 7; sf <= 12; ++sf)
    {
        for (uint8_t nbTrans = effectiveMinNbTrans; nbTrans <= m_maxNbTrans; ++nbTrans)
        {
            // DutyCycleAirtimeBudget > 0: skip configurations whose airtime per uplink
            // period does not fit the duty-cycle budget.
            if (m_dutyCycleBudgetS > 0.0 &&
                LoraToaSeconds(sf, m_dutyCyclePayloadBytes) * nbTrans > m_dutyCycleBudgetS + 1e-9)
            {
                continue;
            }
            for (double ptx : ptxSteps)
            {
                double per = 1.0;
                for (const auto& kv : snrHat)
                {
                    const double snrShift = ptx - ptxRef;
                    const double fer = EstimateFer(kv.second + snrShift, sf);
                    per *= std::pow(fer, static_cast<double>(nbTrans));
                }
                if (per <= perTarget)
                {
                    Candidate c;
                    c.sf = sf;
                    c.nbTrans = nbTrans;
                    c.ptxDbm = ptx;
                    c.per = per;
                    c.toa = std::pow(2.0, static_cast<double>(sf - 7)) *
                            static_cast<double>(nbTrans);
                    feasible.push_back(c);
                }
            }
        }
    }

    if (feasible.empty())
    {
        // Fallback when no candidate meets perTarget: use the most-robust
        // settings the configured search allows (SF12, max NbTrans, max TP).
        // See FallbackKeepTxPower: constant TX power unless power is a decision variable.
        const double ptxFallback =
            (m_fallbackKeepTxPower && !m_optimizeTxPower) ? ptxRef : m_maxTxPowerDbm;
        if (m_dutyCycleBudgetS > 0.0)
        {
            // DutyCycleAirtimeBudget: the most robust configuration that fits the budget
            // (lowest predicted PER), searched from the robust end so that ties keep the
            // more robust one. Mirrors FLoRa NetworkServerApp::evaluateADROpt step 5.
            int bestSf = 12;
            int bestNb = 1;
            double bestPer = 2.0;
            for (int sf = 12; sf >= 7; --sf)
            {
                for (int nb = m_maxNbTrans; nb >= effectiveMinNbTrans; --nb)
                {
                    if (LoraToaSeconds(sf, m_dutyCyclePayloadBytes) * nb > m_dutyCycleBudgetS + 1e-9)
                    {
                        continue;
                    }
                    double per = 1.0;
                    for (const auto& kv : snrHat)
                    {
                        const double fer = EstimateFer(kv.second + (ptxFallback - ptxRef),
                                                       static_cast<uint8_t>(sf));
                        per *= std::pow(fer, static_cast<double>(nb));
                    }
                    if (per < bestPer)
                    {
                        bestPer = per;
                        bestSf = sf;
                        bestNb = nb;
                    }
                }
            }
            out->sf = static_cast<uint8_t>(bestSf);
            out->nbTrans = static_cast<uint8_t>(bestNb);
            out->txPowerDbm = ptxFallback;
            out->predictedPer = std::min(bestPer, 1.0);
            return;
        }
        out->sf = 12;
        out->nbTrans = m_maxNbTrans;
        out->txPowerDbm = ptxFallback;
        double per = 1.0;
        for (const auto& kv : snrHat)
        {
            const double snrShift = ptxFallback - ptxRef;
            const double fer = EstimateFer(kv.second + snrShift, 12);
            per *= std::pow(fer, static_cast<double>(m_maxNbTrans));
        }
        out->predictedPer = per;
        return;
    }

    std::sort(feasible.begin(), feasible.end(), [](const Candidate& a, const Candidate& b) {
        if (a.toa != b.toa)
            return a.toa < b.toa;
        if (a.ptxDbm != b.ptxDbm)
            return a.ptxDbm < b.ptxDbm;
        return a.per < b.per;
    });

    Candidate pick = feasible.front();

    if (m_optimizeTxPower && m_txPowerPaperRule)
    {
        // TxPowerPaperRule: (SF, NbTrans) are chosen at maximum power (minimum ToA, then lower
        // predicted PER, then lower SF). Every configuration except (SF7, NbTrans=1) uses the
        // maximum power; at (SF7, 1) the lowest power that still meets the target, unless the
        // measured-PER guard blocks a reduction below the current power. A configuration
        // feasible at some power is feasible at the maximum one, so atMax is always found.
        // Mirrors FLoRa NetworkServerApp::evaluateADROpt with adrOptTxPowerPaperRule.
        const Candidate* atMax = nullptr;
        for (const Candidate& c : feasible)
        {
            if (std::fabs(c.ptxDbm - m_maxTxPowerDbm) > 1e-6)
            {
                continue;
            }
            if (!atMax || c.toa < atMax->toa - 1e-9 ||
                (std::fabs(c.toa - atMax->toa) <= 1e-9 &&
                 (c.per < atMax->per - 1e-15 ||
                  (std::fabs(c.per - atMax->per) <= 1e-15 && c.sf < atMax->sf))))
            {
                atMax = &c;
            }
        }
        Candidate chosen = atMax ? *atMax : feasible.front();
        if (chosen.sf == 7 && chosen.nbTrans == 1 && m_allowTxPowerReduction)
        {
            const Candidate* low = nullptr;  // lowest feasible power at (SF7, 1)
            const Candidate* keep = nullptr; // lowest feasible power not below the current one
            for (const Candidate& c : feasible)
            {
                if (c.sf != 7 || c.nbTrans != 1)
                {
                    continue;
                }
                if (!low || c.ptxDbm < low->ptxDbm)
                {
                    low = &c;
                }
                if (c.ptxDbm >= ptxRef - 1e-6 && (!keep || c.ptxDbm < keep->ptxDbm))
                {
                    keep = &c;
                }
            }
            if (low)
            {
                chosen = *low;
                const bool guardBlocks = (m_txPowerPerRatio < 1.0) &&
                                         (low->ptxDbm < ptxRef - 1e-6) &&
                                         (perCurrent >= m_txPowerPerRatio * effectivePerMax);
                if (guardBlocks && keep)
                {
                    chosen = *keep;
                }
            }
        }
        out->sf = chosen.sf;
        out->nbTrans = chosen.nbTrans;
        out->txPowerDbm = chosen.ptxDbm;
        out->predictedPer = chosen.per;
        return;
    }

    // Only allow PTx reduction once the best config is already (SF7, NbTrans=1).
    // At (SF7,NbTrans=1): also guard with measured PER (handoff §8 fix A) —
    // only reduce TP when perCurrent < TxPowerPerRatio*PERmax (comfortably
    // below target). Prevents power savings from cannibalising reliability
    // when the Rayleigh-only FER model underestimates loss under shadowing.
    const bool atOptimalRate = (pick.sf == 7 && pick.nbTrans == 1);
    const bool perGuardBlocks =
        atOptimalRate && (m_txPowerPerRatio < 1.0)
        && (pick.ptxDbm < ptxRef)
        && (perCurrent >= m_txPowerPerRatio * effectivePerMax);
    const bool holdCurrentPtx =
        m_optimizeTxPower &&
        (!(atOptimalRate && m_allowTxPowerReduction) || perGuardBlocks);
    if (holdCurrentPtx)
    {
        for (const Candidate& c : feasible)
        {
            if (std::fabs(c.ptxDbm - ptxRef) < 1e-6)
            {
                pick = c;
                break;
            }
        }
    }

    out->sf = pick.sf;
    out->nbTrans = pick.nbTrans;
    out->txPowerDbm = pick.ptxDbm;
    out->predictedPer = pick.per;
}

double
AdrOptComponent::GetCurrentPer(const EndDeviceStatus::ReceivedPacketList& packetList,
                               int range) const
{
    if (packetList.empty())
    {
        return 0.0;
    }

    std::vector<uint16_t> fcnts;
    fcnts.reserve(range);

    int count = 0;
    for (auto it = packetList.rbegin(); it != packetList.rend() && count < range; ++it, ++count)
    {
        Ptr<Packet> copy = it->first->Copy();
        LorawanMacHeader mHdr;
        LoraFrameHeader fHdr;
        fHdr.SetAsUplink();
        copy->RemoveHeader(mHdr);
        copy->RemoveHeader(fHdr);
        fcnts.push_back(fHdr.GetFCnt());
    }

    if (fcnts.size() < 2)
    {
        return 0.0;
    }

    uint16_t minF = *std::min_element(fcnts.begin(), fcnts.end());
    uint16_t maxF = *std::max_element(fcnts.begin(), fcnts.end());
    if (maxF == minF)
    {
        return 0.0;
    }

    std::set<uint16_t> unique(fcnts.begin(), fcnts.end());
    const double expected = static_cast<double>(maxF - minF + 1);
    const double received = static_cast<double>(unique.size());
    double per = 1.0 - received / expected;
    if (per < 0.0)
    {
        per = 0.0;
    }
    if (per > 0.99)
    {
        per = 0.99;
    }
    return per;
}

std::set<Address>
AdrOptComponent::GetReceptionGateways(const EndDeviceStatus::ReceivedPacketList& packetList,
                                      int range) const
{
    std::set<Address> gws;
    int count = 0;
    for (auto it = packetList.rbegin(); it != packetList.rend() && count < range; ++it, ++count)
    {
        for (const auto& gwEntry : it->second.gwList)
        {
            gws.insert(gwEntry.first);
        }
    }
    return gws;
}

double
AdrOptComponent::GetMaxSnrForGw(const Address& gw,
                                const EndDeviceStatus::ReceivedPacketList& packetList,
                                int range) const
{
    double best = -std::numeric_limits<double>::infinity();
    int count = 0;
    for (auto it = packetList.rbegin(); it != packetList.rend() && count < range; ++it, ++count)
    {
        auto gwIt = it->second.gwList.find(gw);
        if (gwIt != it->second.gwList.end())
        {
            const double snr = RxPowerToSnr(gwIt->second.rxPower);
            // FL-3 probe: log the (true) SNR fed to ADRopt, alongside the
            // rxPower it was derived from, so it can be diffed against
            // FLoRa's [ADRopt-SNRfeed] line for the same scenario. Uses an
            // env-gated std::cout because the optimized build compiles out
            // NS_LOG. Off by default → zero cost in the production sweep.
            if (std::getenv("ADROPT_SNR_PROBE"))
            {
                std::cout << "[ADRopt-SNRfeed] rxPower_dBm=" << gwIt->second.rxPower
                          << " fedToADRopt_dB=" << snr << std::endl;
            }
            if (snr > best)
            {
                best = snr;
            }
        }
    }
    if (!std::isfinite(best))
    {
        return -200.0;
    }
    return best;
}

double
AdrOptComponent::UpdateAdaptiveMargin(LoraDeviceAddress addr, double perCurrent)
{
    if (m_adaptiveMarginEta <= 0.0)
    {
        return 0.0;
    }
    double& margin = m_adaptiveMarginDb[addr]; // default-constructed 0.0
    margin += m_adaptiveMarginEta * (perCurrent - m_perMax);
    if (margin < 0.0)
    {
        margin = 0.0;
    }
    if (margin > 12.0)
    {
        margin = 12.0;
    }
    if (std::getenv("ADROPT_VAR_PROBE"))
    {
        std::cout << "[ADRopt-AdaptiveMargin] per=" << perCurrent
                  << " target=" << m_perMax << " margin=" << margin << std::endl;
    }
    return margin;
}

double
AdrOptComponent::ComputeSnrApproxMax(double sizeS) const
{
    // Midpoint of the 90% CI of the max-order statistic of sizeS Exp(1) samples (dB):
    //   ( 10 log10(-ln(1 - 0.95^(1/S))) + 10 log10(-ln(1 - 0.05^(1/S))) ) / 2
    const double a = -std::log(1.0 - std::pow(0.95, 1.0 / sizeS));
    const double b = -std::log(1.0 - std::pow(0.05, 1.0 / sizeS));
    return (10.0 * std::log10(a) + 10.0 * std::log10(b)) / 2.0;
}

double
AdrOptComponent::EstimateFer(double snrHatDb, uint8_t sf) const
{
    double snrFloorDb;
    switch (sf)
    {
    case 7:
        snrFloorDb = m_snrFloorSf7;
        break;
    case 8:
        snrFloorDb = m_snrFloorSf8;
        break;
    case 9:
        snrFloorDb = m_snrFloorSf9;
        break;
    case 10:
        snrFloorDb = m_snrFloorSf10;
        break;
    case 11:
        snrFloorDb = m_snrFloorSf11;
        break;
    case 12:
    default:
        snrFloorDb = m_snrFloorSf12;
        break;
    }

    // FER = 1 - exp(-10^((floor - snrHat)/10))  (Rayleigh / exponential SNR).
    const double ratioLin = std::pow(10.0, (snrFloorDb - snrHatDb) / 10.0);
    double fer = 1.0 - std::exp(-ratioLin);
    if (fer < 0.0)
    {
        fer = 0.0;
    }
    if (fer > 1.0)
    {
        fer = 1.0;
    }
    return fer;
}

double
AdrOptComponent::RxPowerToSnr(double rxPowerDbm) const
{
    return rxPowerDbm + 174.0 - 10.0 * std::log10(static_cast<double>(m_bandwidth)) -
           static_cast<double>(m_noiseFigure);
}

uint8_t
AdrOptComponent::SfToDr(uint8_t sf)
{
    switch (sf)
    {
    case 12:
        return 0;
    case 11:
        return 1;
    case 10:
        return 2;
    case 9:
        return 3;
    case 8:
        return 4;
    case 7:
    default:
        return 5;
    }
}

uint8_t
AdrOptComponent::DrToSf(uint8_t dr)
{
    switch (dr)
    {
    case 0:
        return 12;
    case 1:
        return 11;
    case 2:
        return 10;
    case 3:
        return 9;
    case 4:
        return 8;
    case 5:
    default:
        return 7;
    }
}

uint8_t
AdrOptComponent::TxPowerDbmToIndex(double txPowerDbm) const
{
    // EU868: idx = 7 - txPower/2, clamped to [0, 7].
    const double idxD = 7.0 - txPowerDbm / 2.0;
    int idx = static_cast<int>(std::round(idxD));
    if (idx < 0)
    {
        idx = 0;
    }
    if (idx > 7)
    {
        idx = 7;
    }
    return static_cast<uint8_t>(idx);
}

} // namespace lorawan
} // namespace ns3
