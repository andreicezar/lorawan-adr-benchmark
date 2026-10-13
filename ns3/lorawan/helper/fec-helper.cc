/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "fec-helper.h"

#include "ns3/fec-decoder-component.h"
#include "ns3/fec-encoder-app.h"
#include "ns3/log.h"
#include "ns3/network-server.h"
#include "ns3/nstime.h"
#include "ns3/pointer.h"

namespace ns3
{
namespace lorawan
{

NS_LOG_COMPONENT_DEFINE("FecHelper");

FecHelper::FecHelper()
{
    m_encoderFactory.SetTypeId(FecEncoderApp::GetTypeId());
}

FecHelper::~FecHelper()
{
}

void
FecHelper::SetEncoderAttribute(std::string name, const AttributeValue& value)
{
    m_encoderFactory.Set(name, value);
}

ApplicationContainer
FecHelper::Install(Ptr<Node> node) const
{
    ApplicationContainer apps;
    Ptr<FecEncoderApp> app = m_encoderFactory.Create<FecEncoderApp>();

    // Randomize each device's first-send time uniformly within [0, Interval)
    // to prevent lock-step collisions across the device fleet. Mirrors
    // PeriodicSenderHelper::InstallPriv (see periodic-sender-helper.cc:111).
    // The ObjectFactory's configured InitialDelay (if any) is used as a base
    // bias on top of the random offset.
    TimeValue intervalTv;
    app->GetAttribute("Interval", intervalTv);
    TimeValue biasTv;
    app->GetAttribute("InitialDelay", biasTv);
    const double intervalSec = intervalTv.Get().GetSeconds();
    const Time offset = Seconds(m_initialDelayRng->GetValue(0.0, intervalSec));
    app->SetAttribute("InitialDelay", TimeValue(biasTv.Get() + offset));

    node->AddApplication(app);
    apps.Add(app);
    return apps;
}

ApplicationContainer
FecHelper::Install(NodeContainer nodes) const
{
    ApplicationContainer apps;
    for (auto it = nodes.Begin(); it != nodes.End(); ++it)
    {
        apps.Add(Install(*it));
    }
    return apps;
}

Ptr<FecDecoderComponent>
FecHelper::InstallDecoder(Ptr<Node> nsNode) const
{
    Ptr<NetworkServer> ns;
    for (uint32_t i = 0; i < nsNode->GetNApplications(); ++i)
    {
        ns = DynamicCast<NetworkServer>(nsNode->GetApplication(i));
        if (ns)
        {
            break;
        }
    }
    NS_ASSERT_MSG(ns, "FecHelper::InstallDecoder: node has no NetworkServer application");

    Ptr<FecDecoderComponent> dec = CreateObject<FecDecoderComponent>();
    ns->AddComponent(dec);
    return dec;
}

} // namespace lorawan
} // namespace ns3
