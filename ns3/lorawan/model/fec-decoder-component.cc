/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "fec-decoder-component.h"

#include "fec-encoder-app.h"
#include "fec-header.h"
#include "gf256.h"
#include "lora-frame-header.h"
#include "lorawan-mac-header.h"

#include "ns3/log.h"
#include "ns3/packet.h"
#include "ns3/uinteger.h"

#include <algorithm>

namespace ns3
{
namespace lorawan
{

NS_LOG_COMPONENT_DEFINE("FecDecoderComponent");
NS_OBJECT_ENSURE_REGISTERED(FecDecoderComponent);

TypeId
FecDecoderComponent::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::lorawan::FecDecoderComponent")
            .SetParent<NetworkControllerComponent>()
            .SetGroupName("lorawan")
            .AddConstructor<FecDecoderComponent>()
            .AddAttribute("WindowSize",
                          "Max active source sequence numbers tracked per device.",
                          UintegerValue(256),
                          MakeUintegerAccessor(&FecDecoderComponent::m_windowSize),
                          MakeUintegerChecker<uint32_t>(8, 65535))
            .AddTraceSource("FecRecovered",
                            "Emitted when a source payload is (re)constructed.",
                            MakeTraceSourceAccessor(&FecDecoderComponent::m_recoveredTrace),
                            "ns3::FecDecoderComponent::RecoveredTracedCallback");
    return tid;
}

FecDecoderComponent::FecDecoderComponent()
    : m_windowSize(256)
{
}

FecDecoderComponent::~FecDecoderComponent()
{
}

void
FecDecoderComponent::BeforeSendingReply(Ptr<EndDeviceStatus>, Ptr<NetworkStatus>)
{
}

void
FecDecoderComponent::OnFailedReply(Ptr<EndDeviceStatus>, Ptr<NetworkStatus>)
{
}

void
FecDecoderComponent::OnReceivedPacket(Ptr<const Packet> packet,
                                      Ptr<EndDeviceStatus> status,
                                      Ptr<NetworkStatus>)
{
    NS_LOG_FUNCTION(this << packet);

    Ptr<Packet> p = packet->Copy();
    LorawanMacHeader mHdr;
    LoraFrameHeader fHdr;
    fHdr.SetAsUplink();
    p->RemoveHeader(mHdr);
    p->RemoveHeader(fHdr);

    if (p->GetSize() < FecHeader::SERIALIZED_SIZE)
    {
        return; // Not a FEC-wrapped payload.
    }

    FecHeader fec;
    uint32_t peek = p->PeekHeader(fec);
    if (peek == 0)
    {
        return;
    }
    // Sanity: enum must be SOURCE or CODED.
    if (fec.GetType() != FecHeader::SOURCE && fec.GetType() != FecHeader::CODED)
    {
        return;
    }
    p->RemoveHeader(fec);

    const uint32_t payloadSize = p->GetSize();
    if (payloadSize == 0)
    {
        return;
    }

    const LoraDeviceAddress addr = status->m_endDeviceAddress;
    DeviceState& ds = m_perDevice[addr];
    if (ds.payloadSize == 0)
    {
        ds.payloadSize = static_cast<uint8_t>(payloadSize);
    }
    if (payloadSize != ds.payloadSize)
    {
        NS_LOG_WARN("FEC payload size changed: was " << (unsigned)ds.payloadSize << " now "
                                                     << payloadSize << "; resetting state");
        ds = DeviceState();
        ds.payloadSize = static_cast<uint8_t>(payloadSize);
    }

    std::vector<uint8_t> rhs(payloadSize);
    p->CopyData(rhs.data(), payloadSize);

    Row row;
    row.rhs = std::move(rhs);

    if (fec.GetType() == FecHeader::SOURCE)
    {
        row.coefs[fec.GetBaseFcnt()] = 1;
    }
    else
    {
        const uint8_t k = fec.GetWindowSize();
        std::vector<uint8_t> coefs;
        FecEncoderApp::DeriveCoefficients(fec.GetBaseFcnt(), k, &coefs);
        for (uint8_t i = 0; i < k; ++i)
        {
            const uint16_t seq = static_cast<uint16_t>(fec.GetBaseFcnt() + i);
            row.coefs[seq] = coefs[i];
        }
    }

    IngestRow(addr, ds, std::move(row));
    GarbageCollect(ds);
}

void
FecDecoderComponent::IngestRow(LoraDeviceAddress addr, DeviceState& ds, Row newRow)
{
    // 1) Substitute already-recovered sources.
    for (auto it = newRow.coefs.begin(); it != newRow.coefs.end();)
    {
        auto knownIt = ds.recovered.find(it->first);
        if (knownIt != ds.recovered.end())
        {
            Gf256::AddScaled(newRow.rhs.data(),
                             knownIt->second.data(),
                             it->second,
                             newRow.rhs.size());
            it = newRow.coefs.erase(it);
        }
        else
        {
            ++it;
        }
    }

    // 2) Reduce against existing pivots (in ascending seq order).
    for (const auto& pv : ds.pivots)
    {
        auto it = newRow.coefs.find(pv.first);
        if (it == newRow.coefs.end())
        {
            continue;
        }
        const uint8_t coef = it->second; // pivots are monic (lead = 1)
        // newRow += coef * pivot
        Gf256::AddScaled(newRow.rhs.data(),
                         pv.second.rhs.data(),
                         coef,
                         newRow.rhs.size());
        newRow.coefs.erase(it);
        for (const auto& kv : pv.second.coefs)
        {
            if (kv.first == pv.first)
            {
                continue;
            }
            uint8_t add = Gf256::Mul(coef, kv.second);
            auto ins = newRow.coefs.emplace(kv.first, add);
            if (!ins.second)
            {
                ins.first->second ^= add;
                if (ins.first->second == 0)
                {
                    newRow.coefs.erase(ins.first);
                }
            }
        }
    }

    if (newRow.coefs.empty())
    {
        return; // Redundant.
    }

    // 3) Make newRow monic on its smallest-seq unknown, install as a pivot.
    const uint16_t pivotSeq = newRow.coefs.begin()->first;
    const uint8_t lead = newRow.coefs.begin()->second;
    if (lead != 1)
    {
        const uint8_t inv = Gf256::Inv(lead);
        Gf256::ScaleRow(newRow.rhs.data(), inv, newRow.rhs.size());
        for (auto& kv : newRow.coefs)
        {
            kv.second = Gf256::Mul(kv.second, inv);
        }
    }

    // 4) Back-reduce existing pivots that include pivotSeq.
    for (auto& pv : ds.pivots)
    {
        auto it = pv.second.coefs.find(pivotSeq);
        if (it == pv.second.coefs.end())
        {
            continue;
        }
        const uint8_t coef = it->second;
        Gf256::AddScaled(pv.second.rhs.data(),
                         newRow.rhs.data(),
                         coef,
                         pv.second.rhs.size());
        pv.second.coefs.erase(it);
        for (const auto& kv : newRow.coefs)
        {
            if (kv.first == pivotSeq)
            {
                continue;
            }
            uint8_t add = Gf256::Mul(coef, kv.second);
            auto ins = pv.second.coefs.emplace(kv.first, add);
            if (!ins.second)
            {
                ins.first->second ^= add;
                if (ins.first->second == 0)
                {
                    pv.second.coefs.erase(ins.first);
                }
            }
        }
    }

    ds.pivots[pivotSeq] = std::move(newRow);

    // 5) Sweep pivots; any monic pivot with a single unknown is a recovered source.
    bool progress = true;
    while (progress)
    {
        progress = false;
        for (auto it = ds.pivots.begin(); it != ds.pivots.end();)
        {
            if (it->second.coefs.size() == 1 &&
                ds.recovered.find(it->first) == ds.recovered.end())
            {
                const uint16_t seq = it->first;
                std::vector<uint8_t> payload = it->second.rhs;
                ds.recovered[seq] = payload;
                Emit(addr, seq, payload);
                it = ds.pivots.erase(it);
                progress = true;

                // Back-substitute into other pivots.
                for (auto& pv : ds.pivots)
                {
                    auto cit = pv.second.coefs.find(seq);
                    if (cit == pv.second.coefs.end())
                    {
                        continue;
                    }
                    Gf256::AddScaled(pv.second.rhs.data(),
                                     payload.data(),
                                     cit->second,
                                     pv.second.rhs.size());
                    pv.second.coefs.erase(cit);
                }
            }
            else
            {
                ++it;
            }
        }
    }
}

void
FecDecoderComponent::Emit(LoraDeviceAddress addr,
                          uint16_t seq,
                          const std::vector<uint8_t>& payload)
{
    NS_LOG_DEBUG("FEC recovered addr=" << addr << " seq=" << seq);
    m_recoveredTrace(addr, seq, payload);
}

void
FecDecoderComponent::GarbageCollect(DeviceState& ds)
{
    if (ds.recovered.size() <= m_windowSize)
    {
        return;
    }
    // Drop oldest recovered entries beyond window. Pivots referencing dropped
    // seqs become un-decodable and are also evicted.
    while (ds.recovered.size() > m_windowSize)
    {
        ds.recovered.erase(ds.recovered.begin());
    }
    const uint16_t cutoff = ds.recovered.begin()->first;
    for (auto it = ds.pivots.begin(); it != ds.pivots.end();)
    {
        if (it->first < cutoff)
        {
            it = ds.pivots.erase(it);
        }
        else
        {
            ++it;
        }
    }
}

} // namespace lorawan
} // namespace ns3
