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

package flora.LoRaPhy;

import inet.physicallayer.wireless.common.pathloss.FreeSpacePathLoss;

module LoRaLogNormalShadowing extends FreeSpacePathLoss
{
    parameters:
        //parameters taken from paper LoRaSim
        double d0 = default(40m) @unit(m);
        double gamma = default(2.08);
        double sigma = default(3.57);
        double PL_d0_db = default(103.139dB) @unit(dB);
        // Rayleigh fading: multiply received power by Exponential(1) r.v.
        // (statistical per-frame Rayleigh channel as in Coutaud et al. WiMob 2020).
        bool enableRayleighFading = default(false);
        // Fixed-SNR mode (paper §VI / scenario A1): bypass log-distance PL,
        // set PL so that mean SNR = this value.  Requires fixedTxPowerDbm.
        // nan = disabled (default).
        double fixedMeanSnrDb = default(nan);
        double fixedTxPowerDbm = default(14);  // TX power assumed for SNR→PL mapping
        // Scenarii reale (flora_reala, 2026-10-17): umbrirea corelata a modulului lorawan din ns-3
        // (CorrelatedShadowingPropagationLossModel), cu varfurile grilei trase determinist din
        // (shadowingSeed, patratul emitatorului, varful): aceeasi realizare ca ns-3 scratch/reale
        // (--umbrire, --distCorelare, --samantaUmbrire) pentru aceleasi pozitii x, y. Fixa in timp,
        // se adauga peste sigma (care ramane umbrire noua la fiecare cadru). 0 = oprita.
        double correlatedSigma = default(0);
        double correlationDistance @unit(m) = default(110m);
        int shadowingSeed = default(1);
        @class(LoRaLogNormalShadowing);
}
