// GF(256) arithmetic over the AES polynomial 0x11B.
// Ported from ns-3 lorawan/model/gf256.h (GPL-2.0-only).

#ifndef FLORA_GF256_H
#define FLORA_GF256_H

#include <cstdint>
#include <cstddef>

namespace flora {

class Gf256
{
  public:
    static uint8_t Mul(uint8_t a, uint8_t b);
    static uint8_t Inv(uint8_t a);
    static uint8_t Div(uint8_t a, uint8_t b);

    // In-place: row[i] ^= mul[coef][other[i]] for i in [0, length).
    static void AddScaled(uint8_t* row, const uint8_t* other, uint8_t coef, std::size_t length);

    // In-place: row[i] = mul[coef][row[i]] for i in [0, length). coef != 0.
    static void ScaleRow(uint8_t* row, uint8_t coef, std::size_t length);

  private:
    static void EnsureInitialized();
    static uint8_t s_mul[256][256];
    static uint8_t s_inv[256];
    static bool s_initialized;
};

} // namespace flora

#endif // FLORA_GF256_H
