/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * GF(256) arithmetic over the AES polynomial 0x11B.
 * Used by the ADRopt inter-packet FEC encoder/decoder.
 */

#ifndef LORAWAN_GF256_H
#define LORAWAN_GF256_H

#include <cstdint>

namespace ns3
{
namespace lorawan
{

class Gf256
{
  public:
    static uint8_t Mul(uint8_t a, uint8_t b);
    static uint8_t Inv(uint8_t a);      // Requires a != 0.
    static uint8_t Div(uint8_t a, uint8_t b);

    // In-place: row <- row + coef * other (length bytes).
    static void AddScaled(uint8_t* row, const uint8_t* other, uint8_t coef, std::size_t length);

    // In-place: row <- row * coef (length bytes). coef != 0.
    static void ScaleRow(uint8_t* row, uint8_t coef, std::size_t length);

  private:
    static void EnsureInitialized();
    static uint8_t s_mul[256][256];
    static uint8_t s_inv[256];
    static bool s_initialized;
};

} // namespace lorawan
} // namespace ns3

#endif // LORAWAN_GF256_H
