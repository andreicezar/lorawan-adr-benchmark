/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * ADRopt: Coutaud, Heusse, Tourancheau, WiMob 2020.
 * Paper-faithful reimplementation.
 */

#ifndef ADR_OPT_COMPONENT_H
#define ADR_OPT_COMPONENT_H

#include "lora-device-address.h"
#include "network-controller-components.h"
#include "network-status.h"

#include "ns3/log.h"
#include "ns3/object.h"
#include "ns3/packet.h"
#include "ns3/traced-callback.h"

#include <map>
#include <set>

namespace ns3
{
namespace lorawan
{

/**
 * @ingroup lorawan
 *
 * ADRopt network-controller component.
 *
 * Implements the ADRopt algorithm from Coutaud et al. (WiMob 2020):
 * models each gateway's channel as Rayleigh (exponential SNR),
 * predicts per-(SF,NbTrans) PER across gateways and time-diversity
 * repetitions, and picks the minimum-ToA configuration meeting PERmax.
 *
 * By default this keeps TxPower constant, which matches the paper's
 * simplified ADRopt formulation. An optional extension can also search
 * over TxPower values.
 */
class AdrOptComponent : public NetworkControllerComponent
{
  public:
    static TypeId GetTypeId();

    AdrOptComponent();
    ~AdrOptComponent() override;

    void OnReceivedPacket(Ptr<const Packet> packet,
                          Ptr<EndDeviceStatus> status,
                          Ptr<NetworkStatus> networkStatus) override;

    void BeforeSendingReply(Ptr<EndDeviceStatus> status,
                            Ptr<NetworkStatus> networkStatus) override;

    void OnFailedReply(Ptr<EndDeviceStatus> status,
                       Ptr<NetworkStatus> networkStatus) override;

  private:
    struct Decision
    {
        uint8_t sf;
        uint8_t nbTrans;
        double txPowerDbm;
        double predictedPer;
    };

    void AdrOptImplementation(Ptr<EndDeviceStatus> status, Decision* out);

    double GetCurrentPer(const EndDeviceStatus::ReceivedPacketList& packetList, int range) const;

    std::set<Address> GetReceptionGateways(const EndDeviceStatus::ReceivedPacketList& packetList,
                                           int range) const;

    double GetMaxSnrForGw(const Address& gw,
                          const EndDeviceStatus::ReceivedPacketList& packetList,
                          int range) const;

    double ComputeSnrApproxMax(double sizeS) const;

    /**
     * Adaptive safety margin (dB), subtracted from snrHat before config
     * selection. Closed-loop integral controller on the model mismatch:
     *   margin += eta * (PERcurrent - PERmax), clamped to [0, 12] dB.
     * Grows while the MEASURED PER exceeds the target (the Rayleigh-only FER
     * model is being optimistic — e.g. under log-normal shadowing), decays
     * when comfortably below, and converges where measured PER ~= PERmax.
     * PER is derived from FCnt gaps, so unlike an SNR-variance estimate it is
     * IMMUNE TO CENSORING (it counts exactly the frames the window cannot
     * see). An open-loop variance estimator was tried first and failed:
     * received-only SNR samples lose the deep-fade tail, pushing the observed
     * std below the 5.57 dB Rayleigh reference even under mild loss.
     * eta = AdaptiveMarginEta; 0 disables (stock ADRopt).
     */
    double UpdateAdaptiveMargin(LoraDeviceAddress addr, double perCurrent);

    double EstimateFer(double snrHatDb, uint8_t sf) const;

    double RxPowerToSnr(double rxPowerDbm) const;

    static uint8_t SfToDr(uint8_t sf);
    static uint8_t DrToSf(uint8_t dr);

    uint8_t TxPowerDbmToIndex(double txPowerDbm) const;

    int m_historyRange;
    double m_perMax;
    double m_adaptiveMarginEta; //!< integral gain (dB per unit PER error); 0 = stock ADRopt
    double m_txPowerPerRatio;   //!< TP-reduction guard vs measured PER; 1.0 = stock behaviour
    double m_nbTransFloorPer;   //!< NbTrans>=2 floor when measured PER > this; 1.0 = stock
    double m_maxTxPowerDbm;
    double m_minTxPowerDbm;
    double m_txPowerStepDbm;
    bool m_optimizeTxPower;
    bool m_fallbackKeepTxPower; //!< fallback keeps current TP when !m_optimizeTxPower
    bool m_allowTxPowerReduction;
    bool m_fecEnabled;
    // Upper bound of the NbTrans search range (lower bound is always 1).
    // Defaults to 3 to match the paper. Set to 1 to disable adaptive NbTrans
    // (only SF and TxPower are searched), which is useful for diagnostic
    // tests where MAC-frame counts must equal app-packet counts.
    uint8_t m_maxNbTrans;
    //! Unique uplinks between two decisions (paper Algo. 1: the NS decides when a
    //! downlink is due, on the last HistoryRange frames). 1 = legacy: decide at every
    //! reply opportunity and send only on change (all results up to 2026-09-28).
    int m_decisionPeriod;
    //! With m_decisionPeriod > 1: send the LinkAdrReq at every decision, even unchanged.
    bool m_alwaysSendDecision;
    //! Duty-cycle-feasible search: airtime budget per uplink period (s); 0 = off (stock).
    double m_dutyCycleBudgetS;
    //! PHY payload (bytes) used for the duty-cycle budget's ToA.
    uint32_t m_dutyCyclePayloadBytes;
    //! With OptimizeTxPower: true = paper rule (maximum power unless (SF7, NbTrans=1));
    //! false = previous rule (hold the current power unless (SF7, NbTrans=1)).
    bool m_txPowerPaperRule;

    //! Unique uplinks counted since the device's last decision (DecisionPeriod > 1).
    std::map<LoraDeviceAddress, int> m_framesSinceDecision;
    //! Last frame counter counted per device; gateway copies and NbTrans repetitions
    //! carry the same FCnt and are counted once.
    std::map<LoraDeviceAddress, uint16_t> m_lastCountedFCnt;

    std::map<LoraDeviceAddress, uint8_t> m_lastIssuedNbTrans;
    //! Per-device adaptive margin state (dB). See UpdateAdaptiveMargin.
    std::map<LoraDeviceAddress, double> m_adaptiveMarginDb;

    TracedCallback<LoraDeviceAddress, uint8_t, uint8_t, double, double, double>
        m_decisionTrace;

    static constexpr int m_bandwidth = 125000;
    static constexpr int m_noiseFigure = 6;
    // SNR demodulation floor per SF (SF7..SF12): -20 + (12-sf)*2.5 dB
    static constexpr double m_snrFloorSf7 = -7.5;
    static constexpr double m_snrFloorSf8 = -10.0;
    static constexpr double m_snrFloorSf9 = -12.5;
    static constexpr double m_snrFloorSf10 = -15.0;
    static constexpr double m_snrFloorSf11 = -17.5;
    static constexpr double m_snrFloorSf12 = -20.0;
};

} // namespace lorawan
} // namespace ns3

#endif // ADR_OPT_COMPONENT_H
