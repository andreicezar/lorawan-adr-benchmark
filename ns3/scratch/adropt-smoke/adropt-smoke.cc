// ADRopt Rayleigh/Jakes smoke test (scratch/adropt-smoke/adropt-smoke.cc)
//
// Purpose
//   Minimal run that validates two things end-to-end in THIS ns-3 fork:
//     1) `ns3::JakesProcess::DopplerFrequencyHz` attribute exists.
//     2) `ns3::JakesProcess::NumberOfOscillators` attribute exists.
//   If either name is wrong, Config::SetDefault(..., StrictCheck) fails and
//   the program exits non-zero with a diagnostic, so the wrapper shell
//   script can treat exit code / CSV presence as the smoke verdict.
//
//   Keep the topology as small as possible (1 GW, 2 EDs, ~360 s), and
//   keep the scenario shape close to scratch/adropt/adropt.cc so that if
//   this smoke passes, the full adropt run is also valid w.r.t. Jakes.
//
// Usage
//   ./ns3 run "scratch/adropt-smoke/adropt-smoke --fadingModel=rayleigh"
//   Defaults below match the paper-faithful Jakes parameters used in
//   adropt.cc so they stay in lock-step.

#include "ns3/class-a-end-device-lorawan-mac.h"
#include "ns3/command-line.h"
#include "ns3/config.h"
#include "ns3/core-module.h"
#include "ns3/end-device-lora-phy.h"
#include "ns3/forwarder-helper.h"
#include "ns3/gateway-lora-phy.h"
#include "ns3/jakes-propagation-loss-model.h"
#include "ns3/log.h"
#include "ns3/lora-channel.h"
#include "ns3/lora-device-address-generator.h"
#include "ns3/lora-helper.h"
#include "ns3/lora-phy-helper.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/mobility-helper.h"
#include "ns3/network-module.h"
#include "ns3/network-server-helper.h"
#include "ns3/periodic-sender-helper.h"
#include "ns3/point-to-point-helper.h"
#include "ns3/propagation-loss-model.h"
#include "ns3/type-id.h"

#include <algorithm>
#include <cctype>
#include <cstdint>
#include <fstream>
#include <regex>
#include <string>

using namespace ns3;
using namespace lorawan;

NS_LOG_COMPONENT_DEFINE("AdroptSmoke");

static std::string
ToLower(std::string value)
{
    std::transform(value.begin(),
                   value.end(),
                   value.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    return value;
}

// Verify the attribute actually exists on ns3::JakesProcess by name.
// If the TypeId is missing or the attribute name changed upstream, we fail
// loudly here rather than silently ignoring the Config::SetDefault below
// (which in some ns-3 builds warns instead of aborting).
static bool
JakesAttributeExists(const std::string& attrName)
{
    TypeId tid;
    if (!TypeId::LookupByNameFailSafe("ns3::JakesProcess", &tid))
    {
        std::cerr << "[SMOKE] ns3::JakesProcess TypeId not found. "
                     "Is the propagation module built?"
                  << std::endl;
        return false;
    }
    TypeId::AttributeInformation info;
    if (!tid.LookupAttributeByName(attrName, &info))
    {
        std::cerr << "[SMOKE] ns3::JakesProcess::" << attrName
                  << " not found. Attribute may have been renamed in this fork."
                  << std::endl;
        return false;
    }
    return true;
}

int
main(int argc, char* argv[])
{
    // Tiny topology + short sim so this runs in seconds on any box.
    double simTime = 360.0; // ~0.1 h
    uint32_t nDevices = 2;
    uint32_t nGateways = 1;
    double distanceBetweenNodes = 1500.0;
    double pktInterval = 60.0;
    uint32_t pktSize = 15;
    int initialSF = 12;
    int initialTP = 14;

    std::string fadingModel = "rayleigh";
    double rayleighDopplerHz = 80.0;
    uint32_t rayleighOscillators = 20;

    std::string outputFile = "adropt_smoke_results.csv";

    CommandLine cmd(__FILE__);
    cmd.AddValue("simTime", "Simulation time (s)", simTime);
    cmd.AddValue("nDevices", "Number of end devices", nDevices);
    cmd.AddValue("nGateways", "Number of gateways", nGateways);
    cmd.AddValue("distanceBetweenNodes", "ED disc radius (m)", distanceBetweenNodes);
    cmd.AddValue("pktInterval", "Inter-packet interval (s)", pktInterval);
    cmd.AddValue("pktSize", "Payload size (B)", pktSize);
    cmd.AddValue("initialSF", "Initial spreading factor", initialSF);
    cmd.AddValue("initialTP", "Initial TX power (dBm)", initialTP);
    cmd.AddValue("fadingModel", "rayleigh | nakagami | none", fadingModel);
    cmd.AddValue("rayleighDopplerHz", "Jakes Doppler (Hz)", rayleighDopplerHz);
    cmd.AddValue("rayleighOscillators", "Jakes oscillators", rayleighOscillators);
    cmd.AddValue("outputFile", "Output CSV path", outputFile);
    cmd.Parse(argc, argv);

    LogComponentEnable("AdroptSmoke", LOG_LEVEL_INFO);

    fadingModel = ToLower(fadingModel);
    if (fadingModel != "rayleigh" && fadingModel != "nakagami" && fadingModel != "none")
    {
        NS_FATAL_ERROR("Unsupported fadingModel '" << fadingModel << "'");
    }

    // ---- JAKES ATTRIBUTE SMOKE CHECK ---------------------------------------
    bool jakesDopplerOk = false;
    bool jakesOscillatorsOk = false;
    if (fadingModel == "rayleigh")
    {
        jakesDopplerOk = JakesAttributeExists("DopplerFrequencyHz");
        jakesOscillatorsOk = JakesAttributeExists("NumberOfOscillators");
        if (!jakesDopplerOk || !jakesOscillatorsOk)
        {
            // Write a failing-row CSV so the shell wrapper sees the verdict
            // even though we're about to abort.
            std::ofstream out(outputFile, std::ios::app);
            if (out)
            {
                if (!std::ifstream(outputFile).good() ||
                    std::ifstream(outputFile).peek() == std::ifstream::traits_type::eof())
                {
                    out << "fadingModel,jakes_doppler_ok,jakes_oscillators_ok,"
                           "mac_sent,mac_received,pass\n";
                }
                out << fadingModel << "," << (jakesDopplerOk ? "true" : "false") << ","
                    << (jakesOscillatorsOk ? "true" : "false") << ",0,0,false\n";
            }
            NS_FATAL_ERROR("JakesProcess attribute missing. See stderr above.");
        }
        // Real configuration that the adropt scenario relies on.
        Config::SetDefault("ns3::JakesProcess::DopplerFrequencyHz",
                           DoubleValue(rayleighDopplerHz));
        Config::SetDefault("ns3::JakesProcess::NumberOfOscillators",
                           UintegerValue(rayleighOscillators));
        NS_LOG_INFO("Jakes attributes OK: DopplerFrequencyHz=" << rayleighDopplerHz
                                                               << " NumberOfOscillators="
                                                               << rayleighOscillators);
    }
    else
    {
        NS_LOG_INFO("Skipping Jakes smoke check (fadingModel=" << fadingModel << ")");
    }

    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(1);

    // Make sure ADR bit is on uplinks in case someone wires AdrOptComponent
    // in later; has no effect on the smoke verdict otherwise.
    Config::SetDefault("ns3::EndDeviceLorawanMac::ADR", BooleanValue(true));

    // -------- Channel ------------------------------------------------------
    Ptr<LogDistancePropagationLossModel> logLoss = CreateObject<LogDistancePropagationLossModel>();
    logLoss->SetPathLossExponent(3.76);
    logLoss->SetReference(1.0, 7.7);
    if (fadingModel == "rayleigh")
    {
        // Instantiating JakesPropagationLossModel is the *second* part of the
        // smoke check — if Config::SetDefault would have silently no-op'd,
        // constructing the model here uses the same attributes for real.
        Ptr<JakesPropagationLossModel> jakes = CreateObject<JakesPropagationLossModel>();
        logLoss->SetNext(jakes);
    }
    else if (fadingModel == "nakagami")
    {
        Ptr<NakagamiPropagationLossModel> naka = CreateObject<NakagamiPropagationLossModel>();
        logLoss->SetNext(naka);
    }
    Ptr<PropagationDelayModel> delay = CreateObject<ConstantSpeedPropagationDelayModel>();
    Ptr<LoraChannel> channel = CreateObject<LoraChannel>(logLoss, delay);

    // -------- Helpers ------------------------------------------------------
    LoraPhyHelper phyHelper;
    phyHelper.SetChannel(channel);
    LorawanMacHelper macHelper;
    LoraHelper helper;
    helper.EnablePacketTracking();

    // -------- Gateways -----------------------------------------------------
    NodeContainer gateways;
    gateways.Create(nGateways);
    Ptr<ListPositionAllocator> gwAlloc = CreateObject<ListPositionAllocator>();
    gwAlloc->Add(Vector(0.0, 0.0, 15.0));
    MobilityHelper gwMob;
    gwMob.SetPositionAllocator(gwAlloc);
    gwMob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    gwMob.Install(gateways);
    phyHelper.SetDeviceType(LoraPhyHelper::GW);
    macHelper.SetDeviceType(LorawanMacHelper::GW);
    helper.Install(phyHelper, macHelper, gateways);

    // -------- End devices --------------------------------------------------
    NodeContainer endDevices;
    endDevices.Create(nDevices);
    MobilityHelper edMob;
    edMob.SetPositionAllocator("ns3::UniformDiscPositionAllocator",
                               "rho",
                               DoubleValue(distanceBetweenNodes),
                               "X",
                               DoubleValue(0.0),
                               "Y",
                               DoubleValue(0.0));
    edMob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    edMob.Install(endDevices);

    const uint8_t nwkId = 54;
    const uint32_t nwkAddr = 1864;
    Ptr<LoraDeviceAddressGenerator> addrGen =
        CreateObject<LoraDeviceAddressGenerator>(nwkId, nwkAddr);
    phyHelper.SetDeviceType(LoraPhyHelper::ED);
    macHelper.SetDeviceType(LorawanMacHelper::ED_A);
    macHelper.SetAddressGenerator(addrGen);
    macHelper.SetRegion(LorawanMacHelper::EU);
    NetDeviceContainer edDevs = helper.Install(phyHelper, macHelper, endDevices);

    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        mac->SetDataRate(12 - initialSF);
        mac->SetTransmissionPowerDbm(initialTP);
    }

    // -------- App ----------------------------------------------------------
    PeriodicSenderHelper app;
    app.SetPeriod(Seconds(pktInterval));
    app.SetPacketSize(pktSize);
    ApplicationContainer apps = app.Install(endDevices);
    apps.Start(Seconds(5.0));
    apps.Stop(Seconds(simTime));

    // -------- NS -----------------------------------------------------------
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
    nsHelper.SetGatewaysP2P(gwReg);
    nsHelper.SetEndDevices(endDevices);
    nsHelper.Install(ns);

    ForwarderHelper fwdHelper;
    fwdHelper.Install(gateways);

    // -------- Run ----------------------------------------------------------
    Simulator::Stop(Seconds(simTime) + Seconds(10));
    Simulator::Run();

    LoraPacketTracker& tracker = helper.GetPacketTracker();
    std::string counts = tracker.CountMacPacketsGlobally(Seconds(0), Seconds(simTime));
    std::regex num(R"(([0-9]+(?:\.[0-9]+)?))");
    auto it = std::sregex_iterator(counts.begin(), counts.end(), num);
    auto end = std::sregex_iterator();
    std::vector<uint32_t> nums;
    for (; it != end; ++it)
    {
        nums.push_back(static_cast<uint32_t>(std::stod((*it)[1].str())));
    }
    uint32_t sent = nums.size() >= 1 ? nums[0] : 0;
    uint32_t received = nums.size() >= 2 ? nums[1] : 0;

    // Verdict: (a) Jakes attrs existed, (b) sim ran to completion, (c) at
    // least one uplink was produced (proves the MAC actually spun up under
    // the fading-augmented channel).
    const bool pass = (fadingModel != "rayleigh" || (jakesDopplerOk && jakesOscillatorsOk)) &&
                      sent > 0;

    const bool exists = std::ifstream(outputFile).good();
    std::ofstream out(outputFile, std::ios::app);
    if (out)
    {
        if (!exists)
        {
            out << "fadingModel,jakes_doppler_ok,jakes_oscillators_ok,"
                   "mac_sent,mac_received,pass\n";
        }
        out << fadingModel << "," << (jakesDopplerOk ? "true" : "false") << ","
            << (jakesOscillatorsOk ? "true" : "false") << "," << sent << "," << received << ","
            << (pass ? "true" : "false") << "\n";
    }

    NS_LOG_INFO("SMOKE " << (pass ? "PASS" : "FAIL") << " fading=" << fadingModel
                         << " mac_sent=" << sent << " mac_received=" << received
                         << " jakes_doppler_ok=" << jakesDopplerOk
                         << " jakes_oscillators_ok=" << jakesOscillatorsOk);

    Simulator::Destroy();
    return pass ? 0 : 1;
}
