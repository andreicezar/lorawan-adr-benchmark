/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * FEC encoder application for the ADRopt inter-packet FEC layer.
 *
 * Periodically generates fixed-size source payloads. Every (Redundancy-1)
 * sources, also emits a CODED frame: a GF(256) linear combination of up to
 * WindowSize recent source payloads. Coefficients are derived from a PRNG
 * seeded by (baseFcnt, windowSize) so the decoder reproduces them without
 * sending them on the wire.
 */

#ifndef LORAWAN_FEC_ENCODER_APP_H
#define LORAWAN_FEC_ENCODER_APP_H

#include "lorawan-mac.h"

#include "ns3/application.h"
#include "ns3/nstime.h"
#include "ns3/traced-callback.h"

#include <cstdint>
#include <deque>
#include <vector>

namespace ns3
{
namespace lorawan
{

class FecEncoderApp : public Application
{
  public:
    static TypeId GetTypeId();

    /// Callback signature: seq number of the source packet sent.
    typedef void (*SourceSentTracedCallback)(uint16_t seq);

    FecEncoderApp();
    ~FecEncoderApp() override;

    void SetInterval(Time interval);
    void SetInitialDelay(Time delay);
    void SetPayloadSize(uint8_t bytes);
    void SetWindowSize(uint8_t k);
    void SetRedundancy(uint8_t r);

    void StartApplication() override;
    void StopApplication() override;

    // Public so the test suite can drive the PRNG with the same convention.
    static void DeriveCoefficients(uint16_t baseFcnt,
                                   uint8_t windowSize,
                                   std::vector<uint8_t>* coefs);

  private:
    struct SourcePacket
    {
        uint16_t seq;
        std::vector<uint8_t> payload;
    };

    void SendNext();
    void SendSource();
    void SendCoded();

    Time m_interval;
    Time m_initialDelay;
    uint8_t m_payloadSize;
    uint8_t m_windowSize;
    uint8_t m_redundancy;

    // Deterministic source-drop pattern for FEC correctness tests.
    // Format: "every:K[:D]"  — drop SOURCE seq iff (seq % K) < D (default D=1).
    // Empty string (default) = no drops, normal behaviour.
    // Only SOURCE frames are gated; CODED frames always transmit.
    std::string m_dropPattern;
    uint32_t m_dropPeriod{0};  // 0 = no dropping
    uint32_t m_dropDepth{0};
    bool ShouldDropSource(uint16_t seq) const;

    std::deque<SourcePacket> m_window;
    uint16_t m_nextSeq;
    uint32_t m_sinceLastCoded;

    EventId m_sendEvent;
    Ptr<LorawanMac> m_mac;

    TracedCallback<uint16_t> m_sourceSentTrace;
};

} // namespace lorawan
} // namespace ns3

#endif // LORAWAN_FEC_ENCODER_APP_H
