// FEC decoder: GF(256) Gaussian elimination for inter-packet FEC.
// Ported from ns-3 lorawan/model/fec-decoder-component.{h,cc} (GPL-2.0-only).
//
// Usage: call ingestSourceFrame() for SOURCE packets, ingestCodedFrame()
// for CODED packets. Both may trigger recovery of lost sources, reported
// via the callback set by setRecoveryCallback().

#ifndef FLORA_FEC_DECODER_H
#define FLORA_FEC_DECODER_H

#include <cstdint>
#include <functional>
#include <map>
#include <set>
#include <vector>

namespace flora {

class FecDecoder
{
  public:
    // Callback signature: (deviceIndex, recoveredSeqNo, payload).
    using RecoveryCb = std::function<void(int, uint16_t, const std::vector<uint8_t>&)>;

    explicit FecDecoder(uint32_t windowSize = 256);

    void setRecoveryCallback(RecoveryCb cb) { m_cb = std::move(cb); }

    // Ingest a directly-received source frame.
    void ingestSourceFrame(int deviceIndex, uint16_t seq,
                           const std::vector<uint8_t>& payload);

    // Ingest a coded frame: a GF(256) linear combination of all k sources
    // [baseFcnt .. baseFcnt + k - 1], coefficients derived from (baseFcnt, k).
    void ingestCodedFrame(int deviceIndex, uint16_t baseFcnt, uint8_t k,
                          const std::vector<uint8_t>& payload);

    // Query how many distinct source sequences have been recovered
    // (directly or via FEC) for a device.
    int recoveredCount(int deviceIndex) const;

    // Reset state for a device.
    void resetDevice(int deviceIndex);

    // Derive the k PRNG coefficients of a coded frame — same convention as
    // ns-3 FecEncoderApp::DeriveCoefficients (seeded from baseFcnt and k).
    static void deriveCoefficients(uint16_t baseFcnt, uint8_t k,
                                   std::vector<uint8_t>& coefs);

    // ns-3 FecHeader::MAX_WINDOW (paper §VI: 128 frames). Was 32 until
    // 2026-10-12, which left sources 32..k-1 of every window undecodable.
    static constexpr uint8_t MAX_WINDOW = 128;

  private:
    struct Row {
        std::map<uint16_t, uint8_t> coefs;  // seq -> nonzero GF(256) coef
        std::vector<uint8_t> rhs;           // right-hand-side payload
    };

    struct DeviceState {
        std::map<uint16_t, std::vector<uint8_t>> recovered; // seq -> payload
        std::map<uint16_t, Row> pivots;                     // leading seq -> monic row
        uint8_t payloadSize = 0;
        uint16_t minKeptSeq = 0;
    };

    void ingestRow(int deviceIndex, DeviceState& ds, Row newRow);
    void emit(int deviceIndex, uint16_t seq, const std::vector<uint8_t>& payload);
    void garbageCollect(DeviceState& ds);

    uint32_t m_windowSize;
    std::map<int, DeviceState> m_perDevice;
    RecoveryCb m_cb;
};

} // namespace flora

#endif // FLORA_FEC_DECODER_H
