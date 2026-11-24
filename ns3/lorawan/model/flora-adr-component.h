/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * The network-server ADR of FLoRa 1.0.0 (unchanged up to 1.3.2, NetworkServerApp::evaluateADR),
 * the ADR used by Yascaribay et al., Agriculture 12(6):786, 2022. Written to reproduce FLoRa
 * scenarios in ns-3; the FLoRa side is adrMethod "flora" in our FLoRa fork.
 */

#ifndef FLORA_ADR_COMPONENT_H
#define FLORA_ADR_COMPONENT_H

#include "lora-device-address.h"
#include "network-controller-components.h"
#include "network-status.h"

#include <deque>
#include <map>

namespace ns3
{
namespace lorawan
{

/**
 * @ingroup lorawan
 *
 * FLoRa's server ADR. For every unique uplink of a device it stores the SNIR of the best gateway,
 * computed as FLoRa's minimum SNIR: the noise is the sensitivity of the frame's SF plus the largest
 * total power of the other signals on the same frequency (any SF) during the frame, as the gateway
 * measured it (LoraInterferenceHelper::GetMaxInterferencePower, carried in the LoraTag).
 * The list keeps the last 19 values. Every 20 unique uplinks, or when the uplink carries ADRACKReq:
 *   - SNRm = maximum (or average) of the list;
 *   - margin = SNRm - required SNR of the SF (-7.5 ... -20 dB) - DeviceMargin;
 *   - steps = round(margin / 3);
 *   - the SF goes down one step at a time to 7, then the power goes down 3 dB per step to 2 dBm;
 *     negative steps raise the power by 3 dB per step up to 14 dBm; the SF never goes up;
 *   - a LinkAdrReq with the new SF and power (NbTrans and channels unchanged) is sent every time,
 *     even when nothing changes.
 * The power index is looked up in the device's own power table, so the device must use FLoRa's
 * 3 dB grid: LorawanMac::SetTxDbmForTxPower({14, 11, 8, 5, 2}).
 */
class FloraAdrComponent : public NetworkControllerComponent
{
  public:
    /**
     * Register this type.
     * @return The object TypeId.
     */
    static TypeId GetTypeId();

    FloraAdrComponent();           //!< Default constructor
    ~FloraAdrComponent() override; //!< Destructor

    void OnReceivedPacket(Ptr<const Packet> packet,
                          Ptr<EndDeviceStatus> status,
                          Ptr<NetworkStatus> networkStatus) override;

    void BeforeSendingReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus) override;

    void OnFailedReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus) override;

  private:
    /// Per-device state, as FLoRa's knownNode.
    struct DeviceState
    {
        std::deque<double> snir;     //!< last SNIR values (dB), at most m_historySize
        int framesSinceCommand = 0;  //!< unique uplinks since the last evaluation
        bool haveFcnt = false;       //!< a frame counter was seen
        uint16_t lastFcnt = 0;       //!< frame counter of the last evaluated uplink
    };

    /**
     * FLoRa's gateway sensitivity (LoRaReceiver::getSensitivity, 125 kHz).
     * @param sf The spreading factor.
     * @return The sensitivity [dBm].
     */
    static double SensitivityDbm(uint8_t sf);

    /**
     * FLoRa's required SNR per SF (NetworkServerApp::evaluateADR).
     * @param sf The spreading factor.
     * @return The required SNR [dB].
     */
    static double RequiredSnrDb(uint8_t sf);

    std::map<LoraDeviceAddress, DeviceState> m_devices; //!< state per device
    bool m_average;         //!< "avg" instead of FLoRa's default "max"
    double m_deviceMargin;  //!< adrDeviceMargin [dB]
    int m_historySize;      //!< SNIR values kept (FLoRa: 19)
    int m_period;           //!< unique uplinks between evaluations (FLoRa: 20)
    double m_stepDb;        //!< dB per step (FLoRa: 3)
    double m_minTxPowerDbm; //!< lowest power (FLoRa: 2 dBm)
    double m_maxTxPowerDbm; //!< highest power (FLoRa: 14 dBm)
};

} // namespace lorawan
} // namespace ns3

#endif /* FLORA_ADR_COMPONENT_H */
