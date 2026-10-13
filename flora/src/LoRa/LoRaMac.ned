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

//based on Ieee802154NarrowbandMac

package flora.LoRa;

import inet.linklayer.csmaca.CsmaCaMac;

module LoRaMac extends CsmaCaMac
{
    parameters:
        bitrate = 250bps;
        @class(LoRaMac);

        // ------------------------------------------------------------------
        // AFLoRa-inspired parameters. Defaults preserve legacy unconfirmed,
        // no-duty-cycle behaviour so existing .ini files run unchanged.
        // ------------------------------------------------------------------
        // Enable the airtime-based duty-cycle regulator (per-SF cooldown
        // after each uplink). When false the MAC behaves as before.
        bool dutyCycleEnabled = default(false);
        // Percent of airtime allowed per sub-band (e.g. 1.0 => 1%).
        double dutyCyclePercent = default(1.0);
        // Enable confirmed uplinks + ACK retries on the ED side. The app
        // still has to stamp the LoRaTag with mType = CONF_DATA_UP (=1).
        bool useAckEnabled = default(false);
        // Maximum number of retries for a confirmed uplink before giving up.
        int maxRetry = default(8);
        // EU868 multi-channel hopping at the MAC layer. When > 1, every PHY
        // transmission (including NbTrans repetitions) re-picks a CF from
        // {baseCF, baseCF+200kHz, ..., baseCF+(N-1)*200kHz}. Mirrors ns-3's
        // GetRandomChannelForTx() called from SendToPhy.
        int numberOfChannels = default(1);
        double baseCF @unit(Hz) = default(868MHz);
    gates:
        input upperMgmtIn;
        output upperMgmtOut;
}
