/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "gf256.h"

namespace ns3
{
namespace lorawan
{

uint8_t Gf256::s_mul[256][256];
uint8_t Gf256::s_inv[256];
bool Gf256::s_initialized = false;

static uint8_t
SlowMul(uint8_t a, uint8_t b)
{
    uint8_t r = 0;
    for (int i = 0; i < 8; ++i)
    {
        if (b & 1)
        {
            r ^= a;
        }
        const bool hi = (a & 0x80) != 0;
        a = static_cast<uint8_t>(a << 1);
        if (hi)
        {
            a ^= 0x1B; // AES reducing polynomial 0x11B, low byte.
        }
        b >>= 1;
    }
    return r;
}

void
Gf256::EnsureInitialized()
{
    if (s_initialized)
    {
        return;
    }
    for (int a = 0; a < 256; ++a)
    {
        for (int b = 0; b < 256; ++b)
        {
            s_mul[a][b] = SlowMul(static_cast<uint8_t>(a), static_cast<uint8_t>(b));
        }
    }
    s_inv[0] = 0;
    for (int a = 1; a < 256; ++a)
    {
        for (int b = 1; b < 256; ++b)
        {
            if (s_mul[a][b] == 1)
            {
                s_inv[a] = static_cast<uint8_t>(b);
                break;
            }
        }
    }
    s_initialized = true;
}

uint8_t
Gf256::Mul(uint8_t a, uint8_t b)
{
    EnsureInitialized();
    return s_mul[a][b];
}

uint8_t
Gf256::Inv(uint8_t a)
{
    EnsureInitialized();
    return s_inv[a];
}

uint8_t
Gf256::Div(uint8_t a, uint8_t b)
{
    EnsureInitialized();
    return s_mul[a][s_inv[b]];
}

void
Gf256::AddScaled(uint8_t* row, const uint8_t* other, uint8_t coef, std::size_t length)
{
    EnsureInitialized();
    if (coef == 0)
    {
        return;
    }
    const uint8_t* table = s_mul[coef];
    for (std::size_t i = 0; i < length; ++i)
    {
        row[i] ^= table[other[i]];
    }
}

void
Gf256::ScaleRow(uint8_t* row, uint8_t coef, std::size_t length)
{
    EnsureInitialized();
    const uint8_t* table = s_mul[coef];
    for (std::size_t i = 0; i < length; ++i)
    {
        row[i] = table[row[i]];
    }
}

} // namespace lorawan
} // namespace ns3
