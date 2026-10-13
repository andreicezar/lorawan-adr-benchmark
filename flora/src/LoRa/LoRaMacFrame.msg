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

//
// TODO generated message class
//

import inet.common.INETDefs;
import inet.common.Units;
import inet.linklayer.common.MacAddress;
import inet.common.packet.chunk.Chunk;

cplusplus {{
using namespace inet;
}}

namespace flora;

//
// AFLoRa-inspired MAC frame type. Ported from
// lluiscas/AFloRa (Casals et al., 2021). Distinguishes confirmed vs
// unconfirmed traffic so the MAC can decide whether to retransmit on
// RX2 timeout and whether the NS should emit an ACK downlink.
//
enum MType
{
    UCONF_DATA_UP = 0;    // unconfirmed uplink (default)
    CONF_DATA_UP = 1;     // confirmed uplink; needs ACK
    UCONF_DATA_DOWN = 2;  // unconfirmed downlink
    CONF_DATA_DOWN = 3;   // confirmed downlink
}

class LoRaMacFrame extends inet::FieldsChunk {
    inet::MacAddress transmitterAddress;
    inet::MacAddress receiverAddress;

    int sequenceNumber;
    double LoRaTP;
    inet::Hz LoRaCF;
    int LoRaSF;
    inet::Hz LoRaBW;
    int LoRaCR;
    bool LoRaUseHeader;
    double RSSI;
    double SNIR;

    // AFLoRa extensions (default values preserve legacy unconfirmed behaviour):
    int mType @enum(MType) = UCONF_DATA_UP;
    bool ack = false;
}
