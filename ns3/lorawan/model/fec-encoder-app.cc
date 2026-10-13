/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "fec-encoder-app.h"

#include "fec-header.h"
#include "gf256.h"
#include "lora-net-device.h"

#include "ns3/double.h"
#include "ns3/log.h"
#include "ns3/packet.h"
#include "ns3/pointer.h"
#include "ns3/simulator.h"
#include "ns3/string.h"
#include "ns3/uinteger.h"

#include <cstdlib>
#include <cstring>

namespace ns3
{
namespace lorawan
{

NS_LOG_COMPONENT_DEFINE("FecEncoderApp");
NS_OBJECT_ENSURE_REGISTERED(FecEncoderApp);

TypeId
FecEncoderApp::GetTypeId()
{
    static TypeId tid = TypeId("ns3::lorawan::FecEncoderApp")
                            .SetParent<Application>()
                            .SetGroupName("lorawan")
                            .AddConstructor<FecEncoderApp>()
                            .AddAttribute("Interval",
                                          "Send interval between source payloads.",
                                          TimeValue(Minutes(5)),
                                          MakeTimeAccessor(&FecEncoderApp::m_interval),
                                          MakeTimeChecker())
                            .AddAttribute("InitialDelay",
                                          "Delay before first transmission.",
                                          TimeValue(Seconds(0)),
                                          MakeTimeAccessor(&FecEncoderApp::m_initialDelay),
                                          MakeTimeChecker())
                            .AddAttribute("PayloadSize",
                                          "Source payload size, in bytes.",
                                          UintegerValue(15),
                                          MakeUintegerAccessor(&FecEncoderApp::m_payloadSize),
                                          MakeUintegerChecker<uint8_t>(1, 200))
                            .AddAttribute("WindowSize",
                                          "Sliding window size K (paper §VI: 128).",
                                          UintegerValue(32),
                                          MakeUintegerAccessor(&FecEncoderApp::m_windowSize),
                                          MakeUintegerChecker<uint8_t>(1, FecHeader::MAX_WINDOW))
                            .AddAttribute("Redundancy",
                                          "1 CODED frame emitted for every (Redundancy-1) SOURCE.",
                                          UintegerValue(2),
                                          MakeUintegerAccessor(&FecEncoderApp::m_redundancy),
                                          MakeUintegerChecker<uint8_t>(1, 10))
                            .AddAttribute("DropPattern",
                                          "Deterministic SOURCE-drop pattern for FEC correctness tests. "
                                          "Format \"every:K[:D]\" drops SOURCE seq iff (seq % K) < D "
                                          "(default D=1). Empty string disables. CODED frames are never "
                                          "gated. The SOURCE is still pushed to the encoder window so "
                                          "later CODED frames reference it as if it had been "
                                          "transmitted-and-lost; the SourceSent trace still fires.",
                                          StringValue(""),
                                          MakeStringAccessor(&FecEncoderApp::m_dropPattern),
                                          MakeStringChecker())
                            .AddTraceSource("SourceSent",
                                            "Emitted when a SOURCE payload is generated.",
                                            MakeTraceSourceAccessor(&FecEncoderApp::m_sourceSentTrace),
                                            "ns3::FecEncoderApp::SourceSentTracedCallback");
    return tid;
}

FecEncoderApp::FecEncoderApp()
    : m_interval(Minutes(5)),
      m_initialDelay(Seconds(0)),
      m_payloadSize(15),
      m_windowSize(32),
      m_redundancy(2),
      m_nextSeq(0),
      m_sinceLastCoded(0)
{
}

FecEncoderApp::~FecEncoderApp()
{
}

void
FecEncoderApp::SetInterval(Time interval)
{
    m_interval = interval;
}

void
FecEncoderApp::SetInitialDelay(Time delay)
{
    m_initialDelay = delay;
}

void
FecEncoderApp::SetPayloadSize(uint8_t bytes)
{
    m_payloadSize = bytes;
}

void
FecEncoderApp::SetWindowSize(uint8_t k)
{
    NS_ASSERT(k >= 1 && k <= FecHeader::MAX_WINDOW);
    m_windowSize = k;
}

void
FecEncoderApp::SetRedundancy(uint8_t r)
{
    NS_ASSERT(r >= 1);
    m_redundancy = r;
}

void
FecEncoderApp::StartApplication()
{
    NS_LOG_FUNCTION(this);
    Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(GetNode()->GetDevice(0));
    NS_ASSERT(dev);
    m_mac = dev->GetMac();

    // Parse DropPattern attribute exactly once. Format: "every:K[:D]".
    m_dropPeriod = 0;
    m_dropDepth = 0;
    if (!m_dropPattern.empty())
    {
        const std::string prefix = "every:";
        if (m_dropPattern.compare(0, prefix.size(), prefix) == 0)
        {
            const std::string rest = m_dropPattern.substr(prefix.size());
            const auto colon = rest.find(':');
            const std::string kStr = (colon == std::string::npos) ? rest : rest.substr(0, colon);
            const std::string dStr = (colon == std::string::npos) ? "1" : rest.substr(colon + 1);
            const long k = std::strtol(kStr.c_str(), nullptr, 10);
            const long d = std::strtol(dStr.c_str(), nullptr, 10);
            if (k > 0 && d >= 0 && d <= k)
            {
                m_dropPeriod = static_cast<uint32_t>(k);
                m_dropDepth = static_cast<uint32_t>(d);
                NS_LOG_INFO("FEC DropPattern=" << m_dropPattern << " → period=" << m_dropPeriod
                                                << " depth=" << m_dropDepth);
            }
            else
            {
                NS_LOG_WARN("FEC DropPattern '" << m_dropPattern
                                                 << "' invalid (K>0 and 0<=D<=K); ignoring");
            }
        }
        else
        {
            NS_LOG_WARN("FEC DropPattern '" << m_dropPattern
                                             << "' has unrecognised format; ignoring");
        }
    }

    m_sendEvent = Simulator::Schedule(m_initialDelay, &FecEncoderApp::SendNext, this);
}

bool
FecEncoderApp::ShouldDropSource(uint16_t seq) const
{
    if (m_dropPeriod == 0)
    {
        return false;
    }
    return (static_cast<uint32_t>(seq) % m_dropPeriod) < m_dropDepth;
}

void
FecEncoderApp::StopApplication()
{
    NS_LOG_FUNCTION(this);
    Simulator::Cancel(m_sendEvent);
}

void
FecEncoderApp::SendNext()
{
    const bool codedTurn = (m_redundancy > 1) &&
                           (m_sinceLastCoded >= static_cast<uint32_t>(m_redundancy - 1)) &&
                           (m_window.size() >= 2);
    if (codedTurn)
    {
        SendCoded();
        m_sinceLastCoded = 0;
    }
    else
    {
        SendSource();
        ++m_sinceLastCoded;
    }
    m_sendEvent = Simulator::Schedule(m_interval, &FecEncoderApp::SendNext, this);
}

void
FecEncoderApp::SendSource()
{
    SourcePacket sp;
    sp.seq = m_nextSeq++;
    sp.payload.resize(m_payloadSize);
    // Deterministic payload content so tests can check recovery.
    for (std::size_t i = 0; i < sp.payload.size(); ++i)
    {
        sp.payload[i] = static_cast<uint8_t>((sp.seq * 0x9E3779B1u + i) & 0xFF);
    }

    FecHeader hdr;
    hdr.SetType(FecHeader::SOURCE);
    hdr.SetBaseFcnt(sp.seq);
    hdr.SetWindowSize(1);

    Ptr<Packet> pkt = Create<Packet>(sp.payload.data(), sp.payload.size());
    pkt->AddHeader(hdr);

    // Deterministic-loss gate: when DropPattern selects this seq, the
    // encoder still increments seq, still fires SourceSent, and still
    // pushes to the sliding window — so later CODED frames combine this
    // payload as if it had been transmitted-and-lost. Only the on-air
    // Send is suppressed.
    if (!ShouldDropSource(sp.seq))
    {
        NS_LOG_DEBUG("FEC send SOURCE seq=" << sp.seq);
        m_mac->Send(pkt);
    }
    else
    {
        NS_LOG_DEBUG("FEC drop SOURCE seq=" << sp.seq << " (DropPattern)");
    }
    m_sourceSentTrace(sp.seq);

    m_window.push_back(std::move(sp));
    if (m_window.size() > m_windowSize)
    {
        m_window.pop_front();
    }
}

void
FecEncoderApp::SendCoded()
{
    const uint16_t baseSeq = m_window.front().seq;
    const uint8_t k = static_cast<uint8_t>(m_window.size());

    // All K source frames in the window are combined.
    std::vector<uint8_t> coefs;
    DeriveCoefficients(baseSeq, k, &coefs);

    std::vector<uint8_t> combined(m_payloadSize, 0);
    for (uint8_t i = 0; i < k; ++i)
    {
        Gf256::AddScaled(combined.data(),
                         m_window[i].payload.data(),
                         coefs[i],
                         m_payloadSize);
    }

    FecHeader hdr;
    hdr.SetType(FecHeader::CODED);
    hdr.SetBaseFcnt(baseSeq);
    hdr.SetWindowSize(k);

    Ptr<Packet> pkt = Create<Packet>(combined.data(), combined.size());
    pkt->AddHeader(hdr);

    NS_LOG_DEBUG("FEC send CODED base=" << baseSeq << " K=" << (unsigned)k);
    m_mac->Send(pkt);
}

void
FecEncoderApp::DeriveCoefficients(uint16_t baseFcnt,
                                  uint8_t windowSize,
                                  std::vector<uint8_t>* coefs)
{
    // SplitMix64 seeded from (baseFcnt, windowSize). Generates exactly
    // windowSize nonzero GF(256) coefficients — one per source frame in the
    // window [baseFcnt … baseFcnt+windowSize-1].
    uint64_t state = (static_cast<uint64_t>(windowSize) << 16) ^ baseFcnt;
    state ^= 0x9E3779B97F4A7C15ull;
    coefs->resize(windowSize);
    for (uint8_t i = 0; i < windowSize; ++i)
    {
        state += 0x9E3779B97F4A7C15ull;
        uint64_t z = state;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        z = z ^ (z >> 31);
        uint8_t c = static_cast<uint8_t>(z & 0xFF);
        if (c == 0)
        {
            c = 1; // keep nonzero for participating slots
        }
        (*coefs)[i] = c;
    }
}

} // namespace lorawan
} // namespace ns3
