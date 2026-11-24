/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * The network-server ADR of FLoRa 1.0.0 (unchanged up to 1.3.2); see flora-adr-component.h.
 */

#include "flora-adr-component.h"

#include "class-a-end-device-lorawan-mac.h"
#include "logical-lora-channel-helper.h"
#include "logical-lora-channel.h"
#include "lora-frame-header.h"
#include "lora-utils.h"
#include "lorawan-mac-header.h"

#include "ns3/abort.h"
#include "ns3/boolean.h"
#include "ns3/double.h"
#include "ns3/integer.h"
#include "ns3/log.h"

#include <algorithm>
#include <cmath>
#include <limits>

namespace ns3
{
namespace lorawan
{

NS_LOG_COMPONENT_DEFINE("FloraAdrComponent");

NS_OBJECT_ENSURE_REGISTERED(FloraAdrComponent);

TypeId
FloraAdrComponent::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::FloraAdrComponent")
            .SetGroupName("lorawan")
            .AddConstructor<FloraAdrComponent>()
            .SetParent<NetworkControllerComponent>()
            .AddAttribute("Average",
                          "Average of the SNIR list instead of its maximum (FLoRa adrMethod \"avg\"; "
                          "\"max\" is FLoRa's default, \"avg\" the value in FLoRa's ini files)",
                          BooleanValue(false),
                          MakeBooleanAccessor(&FloraAdrComponent::m_average),
                          MakeBooleanChecker())
            .AddAttribute("DeviceMargin",
                          "Margin [dB] subtracted before computing the steps (FLoRa adrDeviceMargin)",
                          DoubleValue(15.0),
                          MakeDoubleAccessor(&FloraAdrComponent::m_deviceMargin),
                          MakeDoubleChecker<double>(0.0, 40.0))
            .AddAttribute("HistorySize",
                          "SNIR values kept per device (FLoRa: 19, push then pop at 20)",
                          IntegerValue(19),
                          MakeIntegerAccessor(&FloraAdrComponent::m_historySize),
                          MakeIntegerChecker<int>(1, 100))
            .AddAttribute("Period",
                          "Unique uplinks between two evaluations (FLoRa: 20)",
                          IntegerValue(20),
                          MakeIntegerAccessor(&FloraAdrComponent::m_period),
                          MakeIntegerChecker<int>(1, 1000))
            .AddAttribute("StepDb",
                          "dB per step (FLoRa: 3)",
                          DoubleValue(3.0),
                          MakeDoubleAccessor(&FloraAdrComponent::m_stepDb),
                          MakeDoubleChecker<double>(0.5, 10.0))
            .AddAttribute("MinTxPowerDbm",
                          "Lowest transmission power [dBm] (FLoRa: 2)",
                          DoubleValue(2.0),
                          MakeDoubleAccessor(&FloraAdrComponent::m_minTxPowerDbm),
                          MakeDoubleChecker<double>())
            .AddAttribute("MaxTxPowerDbm",
                          "Highest transmission power [dBm] (FLoRa: 14)",
                          DoubleValue(14.0),
                          MakeDoubleAccessor(&FloraAdrComponent::m_maxTxPowerDbm),
                          MakeDoubleChecker<double>());
    return tid;
}

FloraAdrComponent::FloraAdrComponent()
    : m_average(false),
      m_deviceMargin(15.0),
      m_historySize(19),
      m_period(20),
      m_stepDb(3.0),
      m_minTxPowerDbm(2.0),
      m_maxTxPowerDbm(14.0)
{
}

FloraAdrComponent::~FloraAdrComponent()
{
}

void
FloraAdrComponent::OnReceivedPacket(Ptr<const Packet> packet,
                                    Ptr<EndDeviceStatus> status,
                                    Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this->GetTypeId() << packet << networkStatus);
    // As AdrComponent: act just before the reply, when every gateway copy has arrived.
}

double
FloraAdrComponent::SensitivityDbm(uint8_t sf)
{
    static const double sens[6] = {-124.0, -127.0, -130.0, -133.0, -135.0, -137.0};
    return sens[std::min<unsigned>(std::max<unsigned>(sf, 7), 12) - 7];
}

double
FloraAdrComponent::RequiredSnrDb(uint8_t sf)
{
    static const double req[6] = {-7.5, -10.0, -12.5, -15.0, -17.5, -20.0};
    return req[std::min<unsigned>(std::max<unsigned>(sf, 7), 12) - 7];
}

void
FloraAdrComponent::BeforeSendingReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this << status << networkStatus);

    Ptr<Packet> myPacket = status->GetLastPacketReceivedFromDevice()->Copy();
    LorawanMacHeader mHdr;
    LoraFrameHeader fHdr;
    fHdr.SetAsUplink();
    myPacket->RemoveHeader(mHdr);
    myPacket->RemoveHeader(fHdr);

    // FLoRa evaluates every unique uplink, whatever the ADR bit says; repetitions of an uplink
    // (same frame counter) count once.
    DeviceState& d = m_devices[status->m_endDeviceAddress];
    const uint16_t fcnt = fHdr.GetFCnt();
    if (d.haveFcnt && d.lastFcnt == fcnt)
    {
        return;
    }
    d.haveFcnt = true;
    d.lastFcnt = fcnt;

    const EndDeviceStatus::ReceivedPacketList& list = status->GetReceivedPacketList();
    if (list.empty())
    {
        return;
    }
    const EndDeviceStatus::ReceivedPacketInfo& info = list.back().second;
    const uint8_t sf = info.sf;

    // Minimum SNIR of the best gateway, as FLoRa computes it: noise = sensitivity of the frame's
    // SF + the largest co-channel interference during the frame, measured by the gateway.
    double snir = -std::numeric_limits<double>::infinity();
    for (const auto& gw : info.gwList)
    {
        double noiseW = DbmToW(SensitivityDbm(sf));
        if (!std::isnan(gw.second.maxInterferenceW))
        {
            noiseW += gw.second.maxInterferenceW;
        }
        snir = std::max(snir, gw.second.rxPower - WToDbm(noiseW));
    }
    d.snir.push_back(snir);
    while (static_cast<int>(d.snir.size()) > m_historySize)
    {
        d.snir.pop_front();
    }
    d.framesSinceCommand++;

    if (d.framesSinceCommand != m_period && !fHdr.GetAdrAckReq())
    {
        return;
    }
    d.framesSinceCommand = 0;

    double snrm;
    if (m_average)
    {
        double sum = 0.0;
        for (double v : d.snir)
        {
            sum += v;
        }
        snrm = sum / d.snir.size();
    }
    else
    {
        snrm = *std::max_element(d.snir.begin(), d.snir.end());
    }

    const double margin = snrm - RequiredSnrDb(sf) - m_deviceMargin;
    int steps = static_cast<int>(std::round(margin / m_stepDb));
    int newSf = sf;
    while (steps > 0 && newSf > 7)
    {
        newSf--;
        steps--;
    }
    Ptr<ClassAEndDeviceLorawanMac> mac = status->GetMac();
    double txPower = mac->GetTransmissionPowerDbm();
    while (steps > 0 && txPower > m_minTxPowerDbm)
    {
        txPower -= m_stepDb;
        steps--;
    }
    txPower = std::max(txPower, m_minTxPowerDbm);
    while (steps < 0 && txPower < m_maxTxPowerDbm)
    {
        txPower += m_stepDb;
        steps++;
    }
    txPower = std::min(txPower, m_maxTxPowerDbm);

    // Power index in the device's own table (FLoRa's grid: {14, 11, 8, 5, 2} dBm).
    int txPowerIndex = -1;
    for (int i = 0; i < 15; ++i)
    {
        const double dbm = mac->GetDbmForTxPower(static_cast<uint8_t>(i));
        if (dbm < 0)
        {
            break;
        }
        if (std::fabs(dbm - txPower) < 1e-6)
        {
            txPowerIndex = i;
            break;
        }
    }
    NS_ABORT_MSG_IF(txPowerIndex < 0,
                    "FloraAdrComponent: " << txPower
                                          << " dBm is not in the device's power table; set "
                                             "FLoRa's 3 dB table with SetTxDbmForTxPower({14, 11, 8, "
                                             "5, 2})");

    // NbTrans and channels stay as they are (FLoRa's command has SF and TP only).
    std::list<int> enabledChannels;
    auto channels = mac->GetLogicalLoraChannelHelper()->GetRawChannelArray();
    for (size_t i = 0; i < channels.size(); ++i)
    {
        if (channels[i] && channels[i]->IsEnabledForUplink())
        {
            enabledChannels.push_back(static_cast<int>(i));
        }
    }
    const uint8_t newDataRate = static_cast<uint8_t>(12 - newSf); // EU868: DR0 = SF12 ... DR5 = SF7

    NS_LOG_DEBUG("FLoRa ADR: SNRm=" << snrm << " margin=" << margin << " -> SF" << newSf << " "
                                    << txPower << " dBm");
    status->m_reply.frameHeader.AddLinkAdrReq(newDataRate,
                                              static_cast<uint8_t>(txPowerIndex),
                                              enabledChannels,
                                              mac->GetMaxNumberOfTransmissions());
    status->m_reply.frameHeader.SetAsDownlink();
    status->m_reply.macHeader.SetMType(LorawanMacHeader::UNCONFIRMED_DATA_DOWN);
    status->m_reply.needsReply = true;
}

void
FloraAdrComponent::OnFailedReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this->GetTypeId() << networkStatus);
}

} // namespace lorawan
} // namespace ns3
