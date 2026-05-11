// FEC decoder: GF(256) Gaussian elimination for inter-packet FEC.
// Ported from ns-3 lorawan/model/fec-decoder-component.cc (GPL-2.0-only).

#include "FecDecoder.h"
#include "Gf256.h"

#include <algorithm>

namespace flora {

FecDecoder::FecDecoder(uint32_t windowSize)
    : m_windowSize(windowSize)
{
}

void
FecDecoder::ingestSourceFrame(int deviceIndex, uint16_t seq,
                              const std::vector<uint8_t>& payload)
{
    DeviceState& ds = m_perDevice[deviceIndex];
    if (ds.payloadSize == 0)
        ds.payloadSize = static_cast<uint8_t>(payload.size());
    if (payload.size() != ds.payloadSize)
        return;

    Row row;
    row.coefs[seq] = 1;
    row.rhs = payload;
    ingestRow(deviceIndex, ds, std::move(row));
    garbageCollect(ds);
}

void
FecDecoder::ingestCodedFrame(int deviceIndex, uint16_t baseFcnt,
                             uint8_t windowSize, uint32_t coefBitmap,
                             const std::vector<uint8_t>& payload)
{
    DeviceState& ds = m_perDevice[deviceIndex];
    if (ds.payloadSize == 0)
        ds.payloadSize = static_cast<uint8_t>(payload.size());
    if (payload.size() != ds.payloadSize)
        return;

    std::vector<uint8_t> coefs;
    deriveCoefficients(baseFcnt, coefBitmap, coefs);

    Row row;
    row.rhs = payload;
    for (uint8_t i = 0; i < windowSize && i < MAX_WINDOW; ++i) {
        if (((coefBitmap >> i) & 1u) == 0)
            continue;
        if (coefs[i] == 0)
            continue;
        uint16_t seq = static_cast<uint16_t>(baseFcnt + i);
        row.coefs[seq] = coefs[i];
    }

    ingestRow(deviceIndex, ds, std::move(row));
    garbageCollect(ds);
}

void
FecDecoder::ingestRow(int deviceIndex, DeviceState& ds, Row newRow)
{
    // 1) Substitute already-recovered sources.
    for (auto it = newRow.coefs.begin(); it != newRow.coefs.end();) {
        auto knownIt = ds.recovered.find(it->first);
        if (knownIt != ds.recovered.end()) {
            Gf256::AddScaled(newRow.rhs.data(), knownIt->second.data(),
                             it->second, newRow.rhs.size());
            it = newRow.coefs.erase(it);
        } else {
            ++it;
        }
    }

    // 2) Reduce against existing pivots.
    for (const auto& pv : ds.pivots) {
        auto it = newRow.coefs.find(pv.first);
        if (it == newRow.coefs.end())
            continue;
        const uint8_t coef = it->second;
        Gf256::AddScaled(newRow.rhs.data(), pv.second.rhs.data(),
                         coef, newRow.rhs.size());
        newRow.coefs.erase(it);
        for (const auto& kv : pv.second.coefs) {
            if (kv.first == pv.first)
                continue;
            uint8_t add = Gf256::Mul(coef, kv.second);
            auto ins = newRow.coefs.emplace(kv.first, add);
            if (!ins.second) {
                ins.first->second ^= add;
                if (ins.first->second == 0)
                    newRow.coefs.erase(ins.first);
            }
        }
    }

    if (newRow.coefs.empty())
        return; // Redundant row.

    // 3) Make monic on smallest-seq unknown, install as pivot.
    const uint16_t pivotSeq = newRow.coefs.begin()->first;
    const uint8_t lead = newRow.coefs.begin()->second;
    if (lead != 1) {
        const uint8_t inv = Gf256::Inv(lead);
        Gf256::ScaleRow(newRow.rhs.data(), inv, newRow.rhs.size());
        for (auto& kv : newRow.coefs)
            kv.second = Gf256::Mul(kv.second, inv);
    }

    // 4) Back-reduce existing pivots that reference pivotSeq.
    for (auto& pv : ds.pivots) {
        auto it = pv.second.coefs.find(pivotSeq);
        if (it == pv.second.coefs.end())
            continue;
        const uint8_t coef = it->second;
        Gf256::AddScaled(pv.second.rhs.data(), newRow.rhs.data(),
                         coef, pv.second.rhs.size());
        pv.second.coefs.erase(it);
        for (const auto& kv : newRow.coefs) {
            if (kv.first == pivotSeq)
                continue;
            uint8_t add = Gf256::Mul(coef, kv.second);
            auto ins = pv.second.coefs.emplace(kv.first, add);
            if (!ins.second) {
                ins.first->second ^= add;
                if (ins.first->second == 0)
                    pv.second.coefs.erase(ins.first);
            }
        }
    }

    ds.pivots[pivotSeq] = std::move(newRow);

    // 5) Sweep: any monic pivot with single unknown = recovered source.
    bool progress = true;
    while (progress) {
        progress = false;
        for (auto it = ds.pivots.begin(); it != ds.pivots.end();) {
            if (it->second.coefs.size() == 1 &&
                ds.recovered.find(it->first) == ds.recovered.end())
            {
                const uint16_t seq = it->first;
                std::vector<uint8_t> payload = it->second.rhs;
                ds.recovered[seq] = payload;
                emit(deviceIndex, seq, payload);
                it = ds.pivots.erase(it);
                progress = true;

                // Back-substitute into remaining pivots.
                for (auto& pv : ds.pivots) {
                    auto cit = pv.second.coefs.find(seq);
                    if (cit == pv.second.coefs.end())
                        continue;
                    Gf256::AddScaled(pv.second.rhs.data(), payload.data(),
                                     cit->second, pv.second.rhs.size());
                    pv.second.coefs.erase(cit);
                }
            } else {
                ++it;
            }
        }
    }
}

void
FecDecoder::emit(int deviceIndex, uint16_t seq, const std::vector<uint8_t>& payload)
{
    if (m_cb)
        m_cb(deviceIndex, seq, payload);
}

void
FecDecoder::garbageCollect(DeviceState& ds)
{
    if (ds.recovered.size() <= m_windowSize)
        return;
    while (ds.recovered.size() > m_windowSize)
        ds.recovered.erase(ds.recovered.begin());
    const uint16_t cutoff = ds.recovered.begin()->first;
    for (auto it = ds.pivots.begin(); it != ds.pivots.end();) {
        if (it->first < cutoff)
            it = ds.pivots.erase(it);
        else
            ++it;
    }
}

int
FecDecoder::recoveredCount(int deviceIndex) const
{
    auto it = m_perDevice.find(deviceIndex);
    if (it == m_perDevice.end())
        return 0;
    return static_cast<int>(it->second.recovered.size());
}

void
FecDecoder::resetDevice(int deviceIndex)
{
    m_perDevice.erase(deviceIndex);
}

void
FecDecoder::deriveCoefficients(uint16_t baseFcnt, uint32_t coefBitmap,
                               std::vector<uint8_t>& coefs)
{
    // SplitMix64 — same PRNG convention as ns-3 FecEncoderApp::DeriveCoefficients.
    uint64_t state = (static_cast<uint64_t>(coefBitmap) << 16) ^ baseFcnt;
    state ^= 0x9E3779B97F4A7C15ull;
    coefs.resize(MAX_WINDOW);
    for (uint8_t i = 0; i < MAX_WINDOW; ++i) {
        state += 0x9E3779B97F4A7C15ull;
        uint64_t z = state;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        z = z ^ (z >> 31);
        uint8_t c = static_cast<uint8_t>(z & 0xFF);
        if (c == 0) c = 1;
        coefs[i] = c;
    }
}

} // namespace flora
