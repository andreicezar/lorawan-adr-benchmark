//
// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU Lesser General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
// 
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU Lesser General Public License for more details.
// 
// You should have received a copy of the GNU Lesser General Public License
// along with this program.  If not, see http://www.gnu.org/licenses/.
// 

#include "LoRaLogNormalShadowing.h"
#include "inet/common/INETMath.h"
#include "inet/physicallayer/wireless/common/contract/packetlevel/IArrival.h"
#include "inet/physicallayer/wireless/common/contract/packetlevel/ITransmission.h"

#include <cmath>
#include <cstdint>

namespace flora {

Define_Module(LoRaLogNormalShadowing);

LoRaLogNormalShadowing::LoRaLogNormalShadowing()
{
}

void LoRaLogNormalShadowing::initialize(int stage)
{
    FreeSpacePathLoss::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        sigma = par("sigma");
        gamma = par("gamma");
        d0 = m(par("d0"));
        enableRayleighFading = par("enableRayleighFading");
        fixedMeanSnrDb = par("fixedMeanSnrDb");
        fixedTxPowerDbm = par("fixedTxPowerDbm");
        correlatedSigma = par("correlatedSigma");
        correlationDistance = m(par("correlationDistance")).get();
        shadowingSeed = static_cast<uint64_t>(par("shadowingSeed").intValue());
    }
}

namespace {

// Normala standard determinista: SplitMix64 peste cheia (samanta, a, b, c, d), apoi Box-Muller.
// Identica cu NormalaDeterminista din ns-3 scratch/reale/reale.cc si cu scripturi/scenarii_reale.
uint64_t splitMix64(uint64_t x)
{
    x += 0x9E3779B97F4A7C15ULL;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
    return x ^ (x >> 31);
}

double deterministicNormal(uint64_t seed, int64_t a, int64_t b, int64_t c, int64_t d)
{
    uint64_t h = splitMix64(seed);
    h = splitMix64(h ^ static_cast<uint64_t>(a));
    h = splitMix64(h ^ static_cast<uint64_t>(b));
    h = splitMix64(h ^ static_cast<uint64_t>(c));
    h = splitMix64(h ^ static_cast<uint64_t>(d));
    const uint64_t h2 = splitMix64(h);
    const double u1 = (static_cast<double>(h >> 11) + 0.5) / 9007199254740992.0;
    const double u2 = static_cast<double>(h2 >> 11) / 9007199254740992.0;
    return std::sqrt(-2.0 * std::log(u1)) * std::cos(2.0 * M_PI * u2);
}

// K^-1 din CorrelatedShadowingPropagationLossModel (modulul lorawan din ns-3)
const double kInv[4][4] = {
    {1.27968707244633, -0.366414485833771, -0.0415206295795327, -0.366414485833771},
    {-0.366414485833771, 1.27968707244633, -0.366414485833771, -0.0415206295795327},
    {-0.0415206295795327, -0.366414485833771, 1.27968707244633, -0.366414485833771},
    {-0.366414485833771, -0.0415206295795327, -0.366414485833771, 1.27968707244633}};

} // namespace

// Umbrirea (dB) a legaturii emitator (xa, ya) -> receptor (xb, yb), algoritmul din
// CorrelatedShadowingPropagationLossModel::ShadowingMap::GetLoss, ca UmbrireCorelata::Valoare (ns-3).
double LoRaLogNormalShadowing::correlatedShadowingDb(double xa, double ya, double xb, double yb) const
{
    const double D = correlationDistance;
    auto square = [D](double v) {
        return static_cast<int64_t>(((v > 0) - (v < 0)) * ((std::fabs(v) + D / 2) / D));
    };
    const int64_t ia = square(xa), ja = square(ya);
    const int64_t ib = square(xb), jb = square(yb);
    const double xmin = ib * D - D / 2, xmax = ib * D + D / 2;
    const double ymin = jb * D - D / 2, ymax = jb * D + D / 2;
    auto corner = [&](int64_t k, int64_t l) {
        return correlatedSigma * deterministicNormal(shadowingSeed, ia, ja, k, l);
    };
    const double q11 = corner(ib - 1, jb - 1), q21 = corner(ib, jb - 1);
    const double q22 = corner(ib, jb), q12 = corner(ib - 1, jb);
    const double c[2][4] = {{xmin, xmax, xmax, xmin}, {ymin, ymin, ymax, ymax}};
    double phi[4] = {0, 0, 0, 0};
    for (int j = 0; j < 4; ++j) {
        const double dist = std::sqrt((c[0][j] - xb) * (c[0][j] - xb) + (c[1][j] - yb) * (c[1][j] - yb));
        const double k = std::exp(-dist / D);
        for (int i = 0; i < 4; ++i)
            phi[i] += kInv[i][j] * k;
    }
    return q11 * phi[0] + q21 * phi[1] + q22 * phi[2] + q12 * phi[3];
}

double LoRaLogNormalShadowing::computePathLoss(const ITransmission *transmission, const IArrival *arrival) const
{
    // Calea originala (distanta -> computePathLoss de mai jos, cu sigma pe cadru si Rayleigh), apoi
    // umbrirea corelata fixa a legaturii, cand e ceruta.
    double loss = PathLossBase::computePathLoss(transmission, arrival);
    if (correlatedSigma > 0) {
        const Coord a = transmission->getStartPosition();
        const Coord b = arrival->getStartPosition();
        loss *= math::dB2fraction(-correlatedShadowingDb(a.x, a.y, b.x, b.y));
    }
    return loss;
}

std::ostream& LoRaLogNormalShadowing::printToStream(std::ostream& stream, int level, int evFlags) const
{
    stream << "LoRaLogNormalShadowing";
    if (level <= PRINT_LEVEL_TRACE)
        stream << ", alpha = " << alpha
               << ", systemLoss = " << systemLoss
               << ", sigma = " << sigma;
    return stream;
}

double LoRaLogNormalShadowing::computePathLoss(mps propagationSpeed, Hz frequency, m distance) const
{
    // ----- Fixed-SNR mode (paper §VI / scenario A1) -----
    // Bypass log-distance PL; set PL so mean received SNR = fixedMeanSnrDb.
    //   noise_floor = sensitivity[SF12] − SNR_floor[SF12] = −137 − (−20) = −117 dBm
    //   PL_db = fixedTxPowerDbm − (noiseFloor + fixedMeanSnrDb)
    if (!std::isnan(fixedMeanSnrDb)) {
        static const double noiseFloorDbm = -117.0;
        double PL_db = fixedTxPowerDbm - (noiseFloorDbm + fixedMeanSnrDb);

        double rayleighFading_dB = 0.0;
        if (enableRayleighFading) {
            double h2 = exponential(1.0);
            if (h2 < 1e-20) h2 = 1e-20;
            rayleighFading_dB = 10.0 * log10(h2);
        }

        return math::dB2fraction(-(PL_db - rayleighFading_dB));
    }

    // ----- Normal log-distance + shadowing + optional Rayleigh -----
    // parameters taken from paper "Do LoRa Low-Power Wide-Area Networks Scale?"
    // double PL_d0_db = 103.139; // ANDREI
    double PL_d0_db = par("PL_d0_db");
    double PL_db = PL_d0_db + 10 * gamma * log10(unit(distance / d0).get()) + normal(0.0, sigma);

    // Rayleigh fading: the received power envelope is Rayleigh-distributed,
    // so the received *power* is Exponential(mean=1).  In dB this is an
    // additive term: 10*log10(Exponential(1)).  This matches the statistical
    // Rayleigh channel in Coutaud et al. (WiMob 2020), where
    //   FER = 1 - exp(-10^((floor - SNR_hat)/10)).
    double rayleighFading_dB = 0.0;
    if (enableRayleighFading) {
        double h2 = exponential(1.0);  // |h|^2 ~ Exp(1)
        if (h2 < 1e-20) h2 = 1e-20;   // guard against -inf dB
        rayleighFading_dB = 10.0 * log10(h2);
    }

    EV_WARN << "DEBUG LoRaLogNormalShadowing: d=" << distance
        << " d0=" << d0
        << " gamma=" << gamma
        << " sigma=" << sigma
        << " PL_d0_db=" << PL_d0_db
        << " rayleighFading_dB=" << rayleighFading_dB
        << endl;

    return math::dB2fraction(-(PL_db - rayleighFading_dB));
}

m LoRaLogNormalShadowing::computeRange(W transmissionPower) const
{
    // parameters taken from paper "Do LoRa Low-Power Wide-Area Networks Scale?"
    double PL_d0_db = 103.139; // ANDREI
    double max_sensitivity = -137;
    double trans_power_db = round(10 * log10(transmissionPower.get()*1000));
    EV << "LoRaLogNormalShadowing transmissionPower in W = " << transmissionPower << " in dBm = " << trans_power_db << endl;
    double rhs = (trans_power_db - PL_d0_db - max_sensitivity)/(10 * gamma);
    double distance = d0.get() * pow(10, rhs);
    return m(distance);
}

}
