/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * 4-byte FEC header for the ADRopt inter-packet FEC layer.
 *
 * Layout (big-endian):
 *   1 B  type         0x00 = SOURCE, 0x01 = CODED
 *   2 B  baseFcnt     lowest FCnt covered by this frame
 *   1 B  windowSize   K, the sliding window size used by the encoder
 *
 * A CODED frame always combines ALL K source frames in the window
 * (baseFcnt … baseFcnt+K-1). Coefficients are derived from a PRNG seeded
 * by (baseFcnt, windowSize); see FecEncoderApp::DeriveCoefficients.
 */

#ifndef LORAWAN_FEC_HEADER_H
#define LORAWAN_FEC_HEADER_H

#include "ns3/header.h"

#include <cstdint>

namespace ns3
{
namespace lorawan
{

class FecHeader : public Header
{
  public:
    enum Type : uint8_t
    {
        SOURCE = 0x00,
        CODED = 0x01,
    };

    static constexpr std::size_t SERIALIZED_SIZE = 4;
    static constexpr uint8_t MAX_WINDOW = 128; // paper §VI: 128 frames

    static TypeId GetTypeId();
    TypeId GetInstanceTypeId() const override;
    uint32_t GetSerializedSize() const override;
    void Serialize(Buffer::Iterator start) const override;
    uint32_t Deserialize(Buffer::Iterator start) override;
    void Print(std::ostream& os) const override;

    void SetType(Type t) { m_type = t; }
    Type GetType() const { return m_type; }

    void SetBaseFcnt(uint16_t f) { m_baseFcnt = f; }
    uint16_t GetBaseFcnt() const { return m_baseFcnt; }

    void SetWindowSize(uint8_t k) { m_windowSize = k; }
    uint8_t GetWindowSize() const { return m_windowSize; }

  private:
    Type m_type{SOURCE};
    uint16_t m_baseFcnt{0};
    uint8_t m_windowSize{0};
};

} // namespace lorawan
} // namespace ns3

#endif // LORAWAN_FEC_HEADER_H
