/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * FEC decoder component for the network server.
 *
 * Strips the FecHeader from each received uplink, treats SOURCE frames as
 * trivial equations (single unknown, coef=1) and CODED frames as GF(256)
 * linear combinations. Per-device rows are maintained in reduced row-echelon
 * form; whenever a row collapses to a single unknown, the corresponding
 * source payload is recovered and emitted via the FecRecovered trace.
 */

#ifndef LORAWAN_FEC_DECODER_COMPONENT_H
#define LORAWAN_FEC_DECODER_COMPONENT_H

#include "lora-device-address.h"
#include "network-controller-components.h"

#include "ns3/traced-callback.h"

#include <cstdint>
#include <map>
#include <set>
#include <vector>

namespace ns3
{
namespace lorawan
{

class FecDecoderComponent : public NetworkControllerComponent
{
  public:
    static TypeId GetTypeId();

    FecDecoderComponent();
    ~FecDecoderComponent() override;

    void OnReceivedPacket(Ptr<const Packet> packet,
                          Ptr<EndDeviceStatus> status,
                          Ptr<NetworkStatus> networkStatus) override;
    void BeforeSendingReply(Ptr<EndDeviceStatus> status,
                            Ptr<NetworkStatus> networkStatus) override;
    void OnFailedReply(Ptr<EndDeviceStatus> status,
                       Ptr<NetworkStatus> networkStatus) override;

  private:
    struct Row
    {
        // Sparse map: unknown seq -> nonzero coefficient (GF(256)).
        std::map<uint16_t, uint8_t> coefs;
        std::vector<uint8_t> rhs; // right-hand side payload bytes
    };

    struct DeviceState
    {
        std::map<uint16_t, std::vector<uint8_t>> recovered; // seq -> payload
        std::map<uint16_t, Row> pivots;                     // leading seq -> monic pivot row
        uint8_t payloadSize = 0;
        uint16_t minKeptSeq = 0;
    };

    void IngestRow(LoraDeviceAddress addr, DeviceState& ds, Row newRow);
    void Emit(LoraDeviceAddress addr, uint16_t seq, const std::vector<uint8_t>& payload);
    void GarbageCollect(DeviceState& ds);

    uint32_t m_windowSize;

    std::map<LoraDeviceAddress, DeviceState> m_perDevice;

    TracedCallback<LoraDeviceAddress, uint16_t, std::vector<uint8_t>> m_recoveredTrace;
};

} // namespace lorawan
} // namespace ns3

#endif // LORAWAN_FEC_DECODER_COMPONENT_H
