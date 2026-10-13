// scratch/adropt_compare/adropt_compare.cc
//
// ADRopt-only cross-simulator comparison harness (no FEC).
//
// Two sub-tests, selected by --case=NoColl or --case=Coll:
//
//   NoColl  2 EDs spatially far apart on the x-axis (±2000 m), TX schedules
//           offset by half a period so frames never overlap at the GW.
//           Predicted: zero collisions; cross-sim deltas surface PHY-baseline
//           differences (path-loss model + per-SF sensitivity table).
//
//   Coll    2 EDs co-located at (100 m, 0), synchronised TX schedule, but
//           with a 3 dB TX-power gap (14 dBm vs 11 dBm). Every frame collides
//           on the same SF. The 3 dB gap sits exactly between the two
//           same-SF capture thresholds: ns-3 diagonal=6 dB → no capture,
//           both lost; FLoRa diagonal=1 dB → stronger ED captures.
//
// Fixed (both cases): no fading, no shadowing, SF7, ADRopt enabled, no FEC.
// Output: CSV row per run with aggregate mac_sent / mac_received.

#include "ns3/class-a-end-device-lorawan-mac.h"
#include "ns3/command-line.h"
#include "ns3/config.h"
#include "ns3/core-module.h"
#include "ns3/end-device-lora-phy.h"
#include "ns3/forwarder-helper.h"
#include "ns3/gateway-lora-phy.h"
#include "ns3/log.h"
#include "ns3/lora-channel.h"
#include "ns3/lora-device-address-generator.h"
#include "ns3/lora-helper.h"
#include "ns3/lora-phy-helper.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/mobility-helper.h"
#include "ns3/network-module.h"
#include "ns3/network-controller-components.h"
#include "ns3/network-server.h"
#include "ns3/network-server-helper.h"
#include "ns3/periodic-sender-helper.h"
#include "ns3/periodic-sender.h"
#include "ns3/point-to-point-helper.h"
#include "ns3/propagation-loss-model.h"

#include <algorithm>
#include <cctype>
#include <fstream>
#include <regex>
#include <string>

using namespace ns3;
using namespace lorawan;

NS_LOG_COMPONENT_DEFINE("AdroptCompare");

// =============================================================================
// Per-ED receive counter installed on the network server.
//
// Counts unique uplinks delivered to the NS, keyed by the source ED address.
// Inherits NetworkControllerComponent so we can register it via
// NetworkServer::AddComponent and the NS pipeline routes every received
// uplink through OnReceivedPacket — same hook used by FecDecoderComponent
// and AdrOptComponent itself.
// =============================================================================
class PerEdCounter : public NetworkControllerComponent
{
  public:
    static TypeId GetTypeId()
    {
        static TypeId tid = TypeId("ns3::lorawan::PerEdCounter")
                                .SetParent<NetworkControllerComponent>()
                                .SetGroupName("lorawan")
                                .AddConstructor<PerEdCounter>();
        return tid;
    }
    PerEdCounter() = default;
    ~PerEdCounter() override = default;
    void OnReceivedPacket(Ptr<const Packet>,
                          Ptr<EndDeviceStatus> status,
                          Ptr<NetworkStatus>) override
    {
        if (status)
        {
            ++m_perEd[status->m_endDeviceAddress];
        }
    }
    void BeforeSendingReply(Ptr<EndDeviceStatus>, Ptr<NetworkStatus>) override {}
    void OnFailedReply(Ptr<EndDeviceStatus>, Ptr<NetworkStatus>) override {}

    uint32_t Count(LoraDeviceAddress a) const
    {
        auto it = m_perEd.find(a);
        return it == m_perEd.end() ? 0 : it->second;
    }

  private:
    std::map<LoraDeviceAddress, uint32_t> m_perEd;
};

struct Case {
    std::string name;
    // Per-ED placement and TX power.
    double ed0_x, ed1_x;
    double ed0_tp_dbm, ed1_tp_dbm;
    // Per-ED first-TX time (seconds). Same value → synchronised → forced
    // collisions on every cycle. Half-period offset → never overlap.
    double ed0_first_s, ed1_first_s;
    // 1 → SingleChannel region (all TX on 868.1 MHz, 100% same-channel
    // collisions when synchronised). 3 → EU region with the 3 mandatory
    // 868.x channels, so the ED MAC hops randomly per TX and only ~1/3 of
    // synchronised TXs land on the same channel.
    int numChannels;
};

static Case
SelectCase(const std::string& name)
{
    if (name == "NoColl")
    {
        // Far apart, staggered. ±2000 m from GW; 30 s TX offset (half of
        // the 60 s pktInterval) so no frame ever overlaps. Channel count
        // is irrelevant (no collisions either way) — keep 1 for parity.
        return {"NoColl",
                /*ed0_x*/ -2000.0, /*ed1_x*/ 2000.0,
                /*tp0*/ 14.0,      /*tp1*/ 14.0,
                /*first0_s*/ 10.0, /*first1_s*/ 40.0,
                /*numChannels*/ 1};
    }
    if (name == "Coll")
    {
        // Co-located, synchronised, 3 dB TX-power gap, single channel.
        // Every frame collides on the same SF and channel → pure capture
        // test (FLoRa 1 dB Bor vs ns-3 6 dB Goursaud).
        return {"Coll",
                /*ed0_x*/ 100.0,   /*ed1_x*/ 100.0,
                /*tp0*/ 14.0,      /*tp1*/ 11.0,
                /*first0_s*/ 10.0, /*first1_s*/ 10.0,
                /*numChannels*/ 1};
    }
    if (name == "Coll3")
    {
        // Same as Coll but with 3 EU868 mandatory channels enabled. The
        // ED MAC hops per TX, so synchronised TXs collide only ~1/3 of
        // the time — separates the channel-diversity effect from the
        // capture-matrix effect.
        return {"Coll3",
                /*ed0_x*/ 100.0,   /*ed1_x*/ 100.0,
                /*tp0*/ 14.0,      /*tp1*/ 11.0,
                /*first0_s*/ 10.0, /*first1_s*/ 10.0,
                /*numChannels*/ 3};
    }
    NS_FATAL_ERROR("Unknown --case='" << name << "'. Use NoColl, Coll, or Coll3.");
}

int
main(int argc, char* argv[])
{
    // Defaults.
    std::string caseName = "NoColl";
    double simTime = 12000.0;          // ~200 frames per ED at 60 s interval
    double pktInterval = 60.0;
    uint32_t pktSize = 15;
    int initialSF = 7;
    std::string adrType = "ns3::AdrOptComponent";
    // Match the FLoRa adropt_compare.ini default. Setting this to 1 in FLoRa
    // currently triggers a hang in the synchronised-collision Coll case once
    // ADRopt accumulates enough history; pinning both sides to 3 keeps the
    // cross-sim diagnostic runnable. The per-ED received counter is fed by
    // the NS post-dedup pipeline, so it remains app-level even with NbTrans>1.
    uint32_t maxNbTrans = 3;
    std::string outputFile = "results/adropt_compare/summary.csv";

    CommandLine cmd(__FILE__);
    cmd.AddValue("case", "Sub-test selector: NoColl | Coll", caseName);
    cmd.AddValue("simTime", "Simulation time (s)", simTime);
    cmd.AddValue("pktInterval", "Inter-packet interval (s)", pktInterval);
    cmd.AddValue("pktSize", "Payload size (B)", pktSize);
    cmd.AddValue("initialSF", "Initial spreading factor", initialSF);
    cmd.AddValue("adrType", "ADR component type", adrType);
    cmd.AddValue("maxNbTrans",
                 "Upper bound on AdrOptComponent NbTrans search (1..3). "
                 "Default 1 disables adaptive retransmissions so mac_sent "
                 "counts equal app-level packet counts.",
                 maxNbTrans);
    cmd.AddValue("outputFile", "Output CSV path", outputFile);
    cmd.Parse(argc, argv);

    LogComponentEnable("AdroptCompare", LOG_LEVEL_INFO);

    const Case k = SelectCase(caseName);

    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(1);

    Config::SetDefault("ns3::EndDeviceLorawanMac::ADR", BooleanValue(true));
    Config::SetDefault("ns3::AdrOptComponent::MaxNbTrans",
                       UintegerValue(maxNbTrans));

    // -------- Channel: log-distance only, no fading ------------------------
    Ptr<LogDistancePropagationLossModel> logLoss = CreateObject<LogDistancePropagationLossModel>();
    logLoss->SetPathLossExponent(3.76);
    logLoss->SetReference(1.0, 7.7);
    Ptr<PropagationDelayModel> delay = CreateObject<ConstantSpeedPropagationDelayModel>();
    Ptr<LoraChannel> channel = CreateObject<LoraChannel>(logLoss, delay);

    // -------- Helpers ------------------------------------------------------
    LoraPhyHelper phyHelper;
    phyHelper.SetChannel(channel);
    LorawanMacHelper macHelper;
    LoraHelper helper;
    helper.EnablePacketTracking();

    // -------- Gateway ------------------------------------------------------
    NodeContainer gateways;
    gateways.Create(1);
    Ptr<ListPositionAllocator> gwAlloc = CreateObject<ListPositionAllocator>();
    gwAlloc->Add(Vector(0.0, 0.0, 15.0));
    MobilityHelper gwMob;
    gwMob.SetPositionAllocator(gwAlloc);
    gwMob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    gwMob.Install(gateways);
    phyHelper.SetDeviceType(LoraPhyHelper::GW);
    macHelper.SetDeviceType(LorawanMacHelper::GW);
    // Region (channel set) is selected per case: 1 channel uses the
    // SingleChannel region (868.1 MHz only); 3 channels uses the EU
    // region (868.1/868.3/868.5 MHz mandatory). Set BEFORE both installs.
    macHelper.SetRegion(k.numChannels == 1 ? LorawanMacHelper::SingleChannel
                                           : LorawanMacHelper::EU);
    helper.Install(phyHelper, macHelper, gateways);

    // -------- End devices --------------------------------------------------
    NodeContainer endDevices;
    endDevices.Create(2);
    Ptr<ListPositionAllocator> edAlloc = CreateObject<ListPositionAllocator>();
    edAlloc->Add(Vector(k.ed0_x, 0.0, 0.0));
    edAlloc->Add(Vector(k.ed1_x, 0.0, 0.0));
    MobilityHelper edMob;
    edMob.SetPositionAllocator(edAlloc);
    edMob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    edMob.Install(endDevices);

    const uint8_t nwkId = 54;
    const uint32_t nwkAddr = 1864;
    Ptr<LoraDeviceAddressGenerator> addrGen =
        CreateObject<LoraDeviceAddressGenerator>(nwkId, nwkAddr);
    phyHelper.SetDeviceType(LoraPhyHelper::ED);
    macHelper.SetDeviceType(LorawanMacHelper::ED_A);
    macHelper.SetAddressGenerator(addrGen);
    NetDeviceContainer edDevs = helper.Install(phyHelper, macHelper, endDevices);

    // Lock SF7 and apply the per-ED TX powers from the case.
    const double tpDbm[2] = {k.ed0_tp_dbm, k.ed1_tp_dbm};
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        mac->SetDataRate(12 - initialSF);  // DR5 = SF7
        mac->SetTransmissionPowerDbm(tpDbm[i]);
    }

    // -------- Applications -------------------------------------------------
    // PeriodicSenderHelper installs the same app on both devices; we then
    // stagger each one's start time individually so the case parameters
    // control the inter-ED TX offset exactly.
    PeriodicSenderHelper app;
    app.SetPeriod(Seconds(pktInterval));
    app.SetPacketSize(pktSize);
    ApplicationContainer apps = app.Install(endDevices);
    // PeriodicSenderHelper installs each app with a *random* InitialDelay
    // in [0, period). For this diagnostic we want exact control of the
    // per-ED first-TX time so the NoColl / Coll cases produce the staggered
    // / synchronised schedules they advertise. Override after install.
    apps.Get(0)->SetStartTime(Seconds(0.0));
    apps.Get(1)->SetStartTime(Seconds(0.0));
    DynamicCast<PeriodicSender>(apps.Get(0))->SetInitialDelay(Seconds(k.ed0_first_s));
    DynamicCast<PeriodicSender>(apps.Get(1))->SetInitialDelay(Seconds(k.ed1_first_s));
    apps.Get(0)->SetStopTime(Seconds(simTime));
    apps.Get(1)->SetStopTime(Seconds(simTime));

    // -------- Network server with ADRopt -----------------------------------
    Ptr<Node> ns = CreateObject<Node>();
    PointToPointHelper p2p;
    p2p.SetDeviceAttribute("DataRate", StringValue("1Gbps"));
    p2p.SetChannelAttribute("Delay", StringValue("2ms"));
    P2PGwRegistration_t gwReg;
    for (auto gw = gateways.Begin(); gw != gateways.End(); ++gw)
    {
        auto c = p2p.Install(ns, *gw);
        gwReg.emplace_back(DynamicCast<PointToPointNetDevice>(c.Get(0)), *gw);
    }
    NetworkServerHelper nsHelper;
    nsHelper.EnableAdr(true);
    nsHelper.SetAdr(adrType);
    nsHelper.SetGatewaysP2P(gwReg);
    nsHelper.SetEndDevices(endDevices);
    nsHelper.Install(ns);

    // Install the per-ED receive counter on the NS pipeline. Look up the
    // NetworkServer application (NetworkServerHelper installs exactly one)
    // and add the component, mirroring how FecHelper installs the GF(256)
    // decoder.
    Ptr<PerEdCounter> perEd = CreateObject<PerEdCounter>();
    Ptr<NetworkServer> nsApp;
    for (uint32_t i = 0; i < ns->GetNApplications(); ++i)
    {
        nsApp = DynamicCast<NetworkServer>(ns->GetApplication(i));
        if (nsApp)
        {
            break;
        }
    }
    NS_ASSERT_MSG(nsApp, "NetworkServer application not found on NS node");
    nsApp->AddComponent(perEd);

    // Capture each ED's LoraDeviceAddress so we can look up per-ED received
    // counts after the run. Order matches endDevices container index.
    std::vector<LoraDeviceAddress> edAddrs;
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        edAddrs.push_back(mac->GetDeviceAddress());
    }

    ForwarderHelper fwdHelper;
    fwdHelper.Install(gateways);

    // -------- Run ----------------------------------------------------------
    Simulator::Stop(Seconds(simTime) + Seconds(10));
    Simulator::Run();

    LoraPacketTracker& tracker = helper.GetPacketTracker();
    std::string counts = tracker.CountMacPacketsGlobally(Seconds(0), Seconds(simTime));
    std::regex num(R"(([0-9]+(?:\.[0-9]+)?))");
    auto it = std::sregex_iterator(counts.begin(), counts.end(), num);
    auto end_ = std::sregex_iterator();
    std::vector<uint32_t> nums;
    for (; it != end_; ++it)
    {
        nums.push_back(static_cast<uint32_t>(std::stod((*it)[1].str())));
    }
    const uint32_t sent = nums.size() >= 1 ? nums[0] : 0;
    const uint32_t received = nums.size() >= 2 ? nums[1] : 0;

    // Per-ED counts. Sent is deterministic from the schedule (with
    // maxNbTrans=1, each PeriodicSender fires once per pktInterval starting
    // from its initialDelay). Received is from the NS-side counter.
    auto perEdSent = [pktInterval, simTime](double firstS) -> uint32_t {
        if (firstS >= simTime) return 0;
        return static_cast<uint32_t>(std::floor((simTime - firstS) / pktInterval)) + 1;
    };
    const uint32_t ed0_sent = perEdSent(k.ed0_first_s);
    const uint32_t ed1_sent = perEdSent(k.ed1_first_s);
    const uint32_t ed0_recv = perEd->Count(edAddrs[0]);
    const uint32_t ed1_recv = perEd->Count(edAddrs[1]);

    // -------- Write CSV (one row per invocation; appends if file exists) --
    {
        // Ensure parent directory exists; opening a file in a missing
        // directory would silently fail. (mkdir -p done by the shell driver.)
        const bool exists = std::ifstream(outputFile).good();
        std::ofstream out(outputFile, std::ios::app);
        if (out)
        {
            if (!exists)
            {
                out << "case,numChannels,ed0_x,ed1_x,ed0_tp_dbm,ed1_tp_dbm,"
                       "ed0_first_s,ed1_first_s,simTime_s,pktInterval_s,"
                       "initialSF,adrType,maxNbTrans,"
                       "mac_sent,mac_received,"
                       "ed0_sent,ed0_received,ed1_sent,ed1_received\n";
            }
            out << k.name << "," << k.numChannels << ","
                << k.ed0_x << "," << k.ed1_x << ","
                << k.ed0_tp_dbm << "," << k.ed1_tp_dbm << ","
                << k.ed0_first_s << "," << k.ed1_first_s << ","
                << simTime << "," << pktInterval << ","
                << initialSF << "," << adrType << "," << maxNbTrans << ","
                << sent << "," << received << ","
                << ed0_sent << "," << ed0_recv << ","
                << ed1_sent << "," << ed1_recv << "\n";
        }
    }

    NS_LOG_INFO("case=" << k.name << " mac_sent=" << sent
                        << " mac_received=" << received
                        << " ED0(" << edAddrs[0] << ")=" << ed0_recv << "/" << ed0_sent
                        << " ED1(" << edAddrs[1] << ")=" << ed1_recv << "/" << ed1_sent);

    Simulator::Destroy();
    return 0;
}
