/*
 * Copyright (c) 2018 University of Padova
 *
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * Author: Matteo Perin <matteo.perin.2@studenti.unipd.it
 */

#include "adr-component.h"

#include <algorithm>
#include <set>
#include <vector>

namespace ns3
{
namespace lorawan
{

////////////////////////////////////////
// LinkAdrRequest commands management //
////////////////////////////////////////

NS_LOG_COMPONENT_DEFINE("AdrComponent");

NS_OBJECT_ENSURE_REGISTERED(AdrComponent);

TypeId
AdrComponent::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::AdrComponent")
            .SetGroupName("lorawan")
            .AddConstructor<AdrComponent>()
            .SetParent<NetworkControllerComponent>()
            .AddAttribute("MultipleGwCombiningMethod",
                          "Whether to average the received power of gateways or to use the maximum",
                          EnumValue(AdrComponent::MAXIMUM),
                          MakeEnumAccessor<CombiningMethod>(&AdrComponent::tpAveraging),
                          MakeEnumChecker(AdrComponent::AVERAGE,
                                          "avg",
                                          AdrComponent::MAXIMUM,
                                          "max",
                                          AdrComponent::MINIMUM,
                                          "min"))
            .AddAttribute("MultiplePacketsCombiningMethod",
                          "Whether to average SNRs from multiple packets or to use the maximum",
                          EnumValue(AdrComponent::MAXIMUM),
                          MakeEnumAccessor<CombiningMethod>(&AdrComponent::historyAveraging),
                          MakeEnumChecker(AdrComponent::AVERAGE,
                                          "avg",
                                          AdrComponent::MAXIMUM,
                                          "max",
                                          AdrComponent::MINIMUM,
                                          "min"))
            .AddAttribute("HistoryRange",
                          "Number of packets to use for averaging",
                          IntegerValue(20),
                          MakeIntegerAccessor(&AdrComponent::historyRange),
                          MakeIntegerChecker<int>(0, 100))
            .AddAttribute("ChangeTransmissionPower",
                          "Whether to toggle the transmission power or not",
                          BooleanValue(true),
                          MakeBooleanAccessor(&AdrComponent::m_toggleTxPower),
                          MakeBooleanChecker())
            .AddAttribute("DeviceMargin",
                          "SNR margin (dB) subtracted from link budget before computing steps",
                          DoubleValue(0.0),
                          MakeDoubleAccessor(&AdrComponent::m_deviceMargin),
                          MakeDoubleChecker<double>(0.0, 30.0))
            .AddAttribute("AdaptNbTrans",
                          "Adapt NbTrans in [1,3] per the Coutaud ADR-TTN rule "
                          "(increase if PER>0.3, decrease if PER<0.05). Default "
                          "false = stock ns-3 behaviour (NbTrans fixed at 1).",
                          BooleanValue(false),
                          MakeBooleanAccessor(&AdrComponent::m_adaptNbTrans),
                          MakeBooleanChecker())
            .AddAttribute("TtnCadence",
                          "Evaluate once per unique uplink (frame counter), as TTN's "
                          "handleUplinkADR, which the ADRopt paper uses as ADR-TTN; send the "
                          "LinkAdrReq when the result changes or the device sets ADRACKReq. "
                          "Identical to FLoRa's adrTtnCadence. false = legacy ns-3: evaluate "
                          "at every reply opportunity, NbTrans repetitions included, and send "
                          "only on change (results up to 2026-09-28).",
                          BooleanValue(true),
                          MakeBooleanAccessor(&AdrComponent::m_ttnCadence),
                          MakeBooleanChecker());
    return tid;
}

AdrComponent::AdrComponent()
{
}

AdrComponent::~AdrComponent()
{
}

void
AdrComponent::OnReceivedPacket(Ptr<const Packet> packet,
                               Ptr<EndDeviceStatus> status,
                               Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this->GetTypeId() << packet << networkStatus);

    // We will only act just before reply, when all Gateways will have received
    // the packet, since we need their respective received power.
}

void
AdrComponent::BeforeSendingReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this << status << networkStatus);

    Ptr<Packet> myPacket = status->GetLastPacketReceivedFromDevice()->Copy();
    LorawanMacHeader mHdr;
    LoraFrameHeader fHdr;
    fHdr.SetAsUplink();
    myPacket->RemoveHeader(mHdr);
    myPacket->RemoveHeader(fHdr);

    // Execute the Adaptive Data Rate (ADR) algorithm only if the request bit is set
    if (fHdr.GetAdr())
    {
        if (int(status->GetReceivedPacketList().size()) < historyRange)
        {
            NS_LOG_ERROR("Not enough packets received by this device ("
                         << status->GetReceivedPacketList().size()
                         << ") for the algorithm to work (need " << historyRange << ")");
        }
        else
        {
            if (m_ttnCadence)
            {
                // TTN handleUplinkADR runs once per deduplicated uplink; this runs once per frame,
                // repetitions included, so evaluate each FCnt once. A repetition carries the NEXT
                // packet's FCnt (C3, UPGRADE v0.3.7 note in EndDeviceLorawanMac::DoSend).
                const LoraDeviceAddress addr = status->m_endDeviceAddress;
                const uint16_t fcnt = fHdr.GetFCnt();
                auto ev = m_lastEvaluatedFCnt.find(addr);
                if (ev != m_lastEvaluatedFCnt.end() && ev->second == fcnt)
                {
                    return;
                }
                m_lastEvaluatedFCnt[addr] = fcnt;
            }

            NS_LOG_DEBUG("New Adaptive Data Rate (ADR) request");

            // Get the spreading factor used by the device
            uint8_t spreadingFactor = status->GetFirstReceiveWindowSpreadingFactor();

            // Get the device transmission power (dBm)
            double transmissionPowerDbm = status->GetMac()->GetTransmissionPowerDbm();

            // New parameters for the end-device
            uint8_t newDataRate;
            double newTxPowerDbm;

            // Adaptive Data Rate (ADR) Algorithm
            AdrImplementation(&newDataRate, &newTxPowerDbm, status);

            // Change the power back to the default if we don't want to change it
            if (!m_toggleTxPower)
            {
                newTxPowerDbm = transmissionPowerDbm;
            }

            // NbTrans adaptation (Coutaud et al. ADR-TTN, §II): NbTrans in [1,3],
            // increase if PER>0.3, decrease if PER<0.05. Off by default (stock
            // ns-3 keeps rep=1).
            int rep = 1;
            int currentNbTrans = 1;
            if (m_adaptNbTrans)
            {
                const LoraDeviceAddress addr = status->m_endDeviceAddress;
                auto it = m_lastNbTrans.find(addr);
                currentNbTrans = (it != m_lastNbTrans.end())
                                     ? it->second
                                     : status->GetMac()->GetMaxNumberOfTransmissions();
                if (currentNbTrans < 1)
                {
                    currentNbTrans = 1;
                }
                const double per = GetCurrentPer(status->GetReceivedPacketList(), historyRange);
                rep = currentNbTrans;
                if (per > 0.3 && rep < 3)
                {
                    rep++;
                }
                else if (per < 0.05 && rep > 1)
                {
                    rep--;
                }
                if (std::getenv("ADR_NBTRANS_PROBE") && rep != currentNbTrans)
                {
                    std::cout << "[ADR-TTN-NbTrans] PER=" << per << " NbTrans " << currentNbTrans
                              << " -> " << rep << std::endl;
                }
            }

            const bool nbTransChanged = m_adaptNbTrans && (rep != currentNbTrans);
            // TTN answers ADRACKReq with its LinkADRReq even when nothing changes
            // (forceADR in handleUplinkADR); FLoRa does the same (sendADRAckRep).
            const bool answerAdrAckReq = m_ttnCadence && fHdr.GetAdrAckReq();

            if (newDataRate != SfToDr(spreadingFactor) || newTxPowerDbm != transmissionPowerDbm ||
                nbTransChanged || answerAdrAckReq)
            {
                // Create a list with mandatory channel indexes
                int channels[] = {0, 1, 2};
                std::list<int> enabledChannels(channels, channels + sizeof(channels) / sizeof(int));

                NS_LOG_DEBUG("Sending LinkAdrReq with DR = "
                             << (unsigned)newDataRate << " and TP = " << newTxPowerDbm
                             << "dBm NbTrans = " << rep);

                status->m_reply.frameHeader.AddLinkAdrReq(newDataRate,
                                                          GetTxPowerIndex(newTxPowerDbm),
                                                          enabledChannels,
                                                          rep);
                status->m_reply.frameHeader.SetAsDownlink();
                status->m_reply.macHeader.SetMType(LorawanMacHeader::UNCONFIRMED_DATA_DOWN);

                status->m_reply.needsReply = true;

                if (m_adaptNbTrans)
                {
                    m_lastNbTrans[status->m_endDeviceAddress] = rep;
                }
                if (std::getenv("ADR_TP_PROBE"))
                {
                    std::cout << "[ADR-TTN-decision] DR=" << (unsigned)newDataRate
                              << " (SF" << (12 - (unsigned)newDataRate) << ") TP=" << newTxPowerDbm
                              << " NbTrans=" << rep << std::endl;
                }
            }
            else
            {
                NS_LOG_DEBUG("Skipped request");
            }
        }
    }
    else
    {
        // Do nothing
    }
}

void
AdrComponent::OnFailedReply(Ptr<EndDeviceStatus> status, Ptr<NetworkStatus> networkStatus)
{
    NS_LOG_FUNCTION(this->GetTypeId() << networkStatus);
}

void
AdrComponent::AdrImplementation(uint8_t* newDataRate,
                                double* newTxPower,
                                Ptr<EndDeviceStatus> status)
{
    // Compute the maximum or median SNR, based on the boolean value historyAveraging
    double m_SNR = 0;
    switch (historyAveraging)
    {
    case AdrComponent::AVERAGE:
        m_SNR = GetAverageSNR(status->GetReceivedPacketList(), historyRange);
        break;
    case AdrComponent::MAXIMUM:
        m_SNR = GetMaxSNR(status->GetReceivedPacketList(), historyRange);
        break;
    case AdrComponent::MINIMUM:
        m_SNR = GetMinSNR(status->GetReceivedPacketList(), historyRange);
    }

    NS_LOG_DEBUG("m_SNR = " << m_SNR);

    // Get the spreading factor used by the device
    uint8_t spreadingFactor = status->GetFirstReceiveWindowSpreadingFactor();

    NS_LOG_DEBUG("SF = " << (unsigned)spreadingFactor);

    // Get the device data rate and use it to get the SNR demodulation threshold
    double req_SNR = threshold[SfToDr(spreadingFactor)];

    NS_LOG_DEBUG("Required SNR = " << req_SNR);

    // Get the device transmission power (dBm)
    double transmissionPower = status->GetMac()->GetTransmissionPowerDbm();

    NS_LOG_DEBUG("Transmission Power = " << transmissionPower);

    // Compute the SNR margin taking into consideration the SNR of
    // previously received packets, minus the configurable device margin.
    double margin_SNR = m_SNR - req_SNR - m_deviceMargin;

    NS_LOG_DEBUG("Margin = " << margin_SNR);

    // Number of steps to decrement the spreading factor (thereby increasing the data rate)
    // and the TP.
    int steps = std::floor(margin_SNR / 3);

    NS_LOG_DEBUG("steps = " << steps);

    // If the number of steps is positive (margin_SNR is positive, so its
    // decimal value is high) increment the data rate, if there are some
    // leftover steps after reaching the maximum possible data rate
    //(corresponding to the minimum spreading factor) decrement the transmission power as
    // well for the number of steps left.
    // If, on the other hand, the number of steps is negative (margin_SNR is
    // negative, so its decimal value is low) increase the transmission power
    //(note that the spreading factor is not incremented as this particular algorithm
    // expects the node itself to raise its spreading factor whenever necessary).
    while (steps > 0 && spreadingFactor > min_spreadingFactor)
    {
        spreadingFactor--;
        steps--;
        NS_LOG_DEBUG("Decreased SF by 1");
    }
    while (steps > 0 && transmissionPower > min_transmissionPower)
    {
        transmissionPower -= 2;
        steps--;
        NS_LOG_DEBUG("Decreased Ptx by 2");
    }
    while (steps < 0 && transmissionPower < max_transmissionPower)
    {
        transmissionPower += 2;
        steps++;
        NS_LOG_DEBUG("Increased Ptx by 2");
    }

    *newDataRate = SfToDr(spreadingFactor);
    *newTxPower = transmissionPower;
}

uint8_t
AdrComponent::SfToDr(uint8_t sf)
{
    switch (sf)
    {
    case 12:
        return 0;
        break;
    case 11:
        return 1;
        break;
    case 10:
        return 2;
        break;
    case 9:
        return 3;
        break;
    case 8:
        return 4;
        break;
    default:
        return 5;
        break;
    }
}

double
AdrComponent::RxPowerToSNR(double transmissionPower) const
{
    // The following conversion ignores interfering packets
    return transmissionPower + 174 - 10 * log10(B) - NF;
}

// Get the maximum received power (it considers the values in dB!)
double
AdrComponent::GetMinTxFromGateways(EndDeviceStatus::GatewayList gwList)
{
    auto it = gwList.begin();
    double min = it->second.rxPower;

    for (; it != gwList.end(); it++)
    {
        if (it->second.rxPower < min)
        {
            min = it->second.rxPower;
        }
    }

    return min;
}

// Get the maximum received power (it considers the values in dB!)
double
AdrComponent::GetMaxTxFromGateways(EndDeviceStatus::GatewayList gwList)
{
    auto it = gwList.begin();
    double max = it->second.rxPower;

    for (; it != gwList.end(); it++)
    {
        if (it->second.rxPower > max)
        {
            max = it->second.rxPower;
        }
    }

    return max;
}

// Get the maximum received power
double
AdrComponent::GetAverageTxFromGateways(EndDeviceStatus::GatewayList gwList)
{
    double sum = 0;

    for (auto it = gwList.begin(); it != gwList.end(); it++)
    {
        NS_LOG_DEBUG("Gateway at " << it->first << " has TP " << it->second.rxPower);
        sum += it->second.rxPower;
    }

    double average = sum / gwList.size();

    NS_LOG_DEBUG("TP (average) = " << average);

    return average;
}

double
AdrComponent::GetReceivedPower(EndDeviceStatus::GatewayList gwList)
{
    switch (tpAveraging)
    {
    case AdrComponent::AVERAGE:
        return GetAverageTxFromGateways(gwList);
    case AdrComponent::MAXIMUM:
        return GetMaxTxFromGateways(gwList);
    case AdrComponent::MINIMUM:
        return GetMinTxFromGateways(gwList);
    default:
        return -1;
    }
}

// TODO Make this more elegant
double
AdrComponent::GetMinSNR(const EndDeviceStatus::ReceivedPacketList& packetList, int historyRange)
{
    double m_SNR;

    // Take elements from the list starting at the end
    auto it = packetList.rbegin();
    double min = RxPowerToSNR(GetReceivedPower(it->second.gwList));

    for (int i = 0; i < historyRange; i++, it++)
    {
        m_SNR = RxPowerToSNR(GetReceivedPower(it->second.gwList));

        NS_LOG_DEBUG("Received power: " << GetReceivedPower(it->second.gwList));
        NS_LOG_DEBUG("m_SNR = " << m_SNR);

        if (m_SNR < min)
        {
            min = m_SNR;
        }
    }

    NS_LOG_DEBUG("SNR (min) = " << min);

    return min;
}

double
AdrComponent::GetMaxSNR(const EndDeviceStatus::ReceivedPacketList& packetList, int historyRange)
{
    double m_SNR;

    // Take elements from the list starting at the end
    auto it = packetList.rbegin();
    double max = RxPowerToSNR(GetReceivedPower(it->second.gwList));

    for (int i = 0; i < historyRange; i++, it++)
    {
        m_SNR = RxPowerToSNR(GetReceivedPower(it->second.gwList));

        NS_LOG_DEBUG("Received power: " << GetReceivedPower(it->second.gwList));
        NS_LOG_DEBUG("m_SNR = " << m_SNR);

        if (m_SNR > max)
        {
            max = m_SNR;
        }
    }

    NS_LOG_DEBUG("SNR (max) = " << max);

    return max;
}

double
AdrComponent::GetAverageSNR(const EndDeviceStatus::ReceivedPacketList& packetList,
                            int historyRange)
{
    double sum = 0;
    double m_SNR;

    // Take elements from the list starting at the end
    auto it = packetList.rbegin();
    for (int i = 0; i < historyRange; i++, it++)
    {
        m_SNR = RxPowerToSNR(GetReceivedPower(it->second.gwList));

        NS_LOG_DEBUG("Received power: " << GetReceivedPower(it->second.gwList));
        NS_LOG_DEBUG("m_SNR = " << m_SNR);

        sum += m_SNR;
    }

    double average = sum / historyRange;

    NS_LOG_DEBUG("SNR (average) = " << average);

    return average;
}

uint8_t
AdrComponent::GetTxPowerIndex(double txPower)
{
    NS_ASSERT_MSG(txPower >= 0 && txPower <= 14, "TxPower dBm value out of supported range");
    NS_ASSERT_MSG(fmod(txPower, 2) == 0, "Invalid TxPower value");
    return 7 - txPower / 2;
}

double
AdrComponent::GetCurrentPer(const EndDeviceStatus::ReceivedPacketList& packetList, int range) const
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
    double per = 1.0 - static_cast<double>(unique.size()) / static_cast<double>(maxF - minF + 1);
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
} // namespace lorawan
} // namespace ns3
