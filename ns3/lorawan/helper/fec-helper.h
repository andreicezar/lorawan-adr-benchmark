/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * Convenience helper for the ADRopt inter-packet FEC layer.
 */

#ifndef LORAWAN_FEC_HELPER_H
#define LORAWAN_FEC_HELPER_H

#include "ns3/application-container.h"
#include "ns3/attribute.h"
#include "ns3/node-container.h"
#include "ns3/object-factory.h"
#include "ns3/random-variable-stream.h"

namespace ns3
{
namespace lorawan
{

class FecDecoderComponent;

class FecHelper
{
  public:
    FecHelper();
    ~FecHelper();

    /**
     * Set an attribute on the FecEncoderApp instances created by Install().
     */
    void SetEncoderAttribute(std::string name, const AttributeValue& value);

    /**
     * Install a FecEncoderApp on every node in the container.
     */
    ApplicationContainer Install(NodeContainer nodes) const;
    ApplicationContainer Install(Ptr<Node> node) const;

    /**
     * Register a FecDecoderComponent on the NetworkServer application
     * hosted by nsNode. Returns the installed component so the caller can
     * hook its trace source.
     */
    Ptr<FecDecoderComponent> InstallDecoder(Ptr<Node> nsNode) const;

  private:
    ObjectFactory m_encoderFactory;
    /**
     * Per-device initial-delay randomization. Mirrors PeriodicSenderHelper:
     * each FecEncoderApp gets a uniform-random first-send offset in
     * [0, Interval) so that N devices don't all transmit in lock-step. Without
     * this, 100 EDs on 3 channels at SF12 would collide catastrophically and
     * ADRopt would never accumulate enough history to raise NbTrans.
     */
    Ptr<UniformRandomVariable> m_initialDelayRng{CreateObject<UniformRandomVariable>()};
};

} // namespace lorawan
} // namespace ns3

#endif // LORAWAN_FEC_HELPER_H
