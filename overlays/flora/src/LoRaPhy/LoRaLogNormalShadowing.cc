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
    }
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
