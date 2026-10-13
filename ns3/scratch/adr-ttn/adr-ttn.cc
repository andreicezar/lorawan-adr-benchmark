// ADR TTN baseline scenario (scratch/adr-ttn/adr-ttn.cc)
//
// Same topology, channel model, and placement as scratch/adropt/adropt.cc,
// but uses the legacy TTN ADR algorithm (ns3::AdrComponent) only.
// This provides the baseline for comparison against ADRopt.
//
// CLI (selected):
//   --nDevices=N --nGateways=K --simTime=SEC --distanceBetweenNodes=M
//   --initialSF=7..12 --initialTP=dBm  --outputFile=...

#include "ns3/basic-energy-source-helper.h"
#include "ns3/class-a-end-device-lorawan-mac.h"
#include "ns3/command-line.h"
#include "ns3/config.h"
#include "ns3/core-module.h"
#include "ns3/end-device-lora-phy.h"
#include "ns3/energy-module.h"
#include "ns3/fec-decoder-component.h"
#include "ns3/fec-helper.h"
#include "ns3/forwarder-helper.h"
#include "ns3/gateway-lora-phy.h"
#include "ns3/jakes-propagation-loss-model.h"
#include "ns3/log.h"
#include "ns3/lora-channel.h"
#include "ns3/lora-device-address-generator.h"
#include "ns3/lora-helper.h"
#include "ns3/lora-phy-helper.h"
#include "ns3/lora-radio-energy-model-helper.h"
#include "ns3/lora-tag.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/mobility-helper.h"
#include "ns3/network-module.h"
#include "ns3/network-server-helper.h"
#include "ns3/periodic-sender-helper.h"
#include "ns3/point-to-point-helper.h"
#include "ns3/propagation-loss-model.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <fstream>
#include <regex>

using namespace ns3;
using namespace lorawan;
using namespace ns3::energy;

NS_LOG_COMPONENT_DEFINE("AdrTtnDemo");

struct Params
{
    // Timing
    double simTime = 3600.0 * 6;    // 6 h
    double pktInterval = 300.0;     // 5 min
    double firstPkt = 10.0;
    uint32_t pktSize = 15;          // 15 B

    // Topology
    uint32_t nDevices = 100;
    uint32_t nGateways = 1;
    double distanceBetweenNodes = 4000.0;

    // LoRa initial state
    int initialSF = 12;
    int initialTP = 14;

    // Propagation (log-distance + optional small-scale fading)
    double pathLossExponent = 3.76;
    double refDistance = 1.0;
    double refLoss = 7.7;
    std::string fadingModel = "rayleigh";
    double rayleighDopplerHz = 80.0;
    uint32_t rayleighOscillators = 20;

    // ADR — always legacy TTN
    int historyRange = 20;
    double deviceMargin = 0.0;    // SNR margin (dB) subtracted from link budget

    // FEC (optional, for alignment with FLoRa adrttn_paper.ini)
    bool fec = false;
    uint32_t fecWindow = 32;
    uint32_t fecRedundancy = 2;

    // Energy
    double supplyVoltageV = 3.3;
    double initialEnergyJ = 10000.0;
    double rxCurrentA = 0.0097;
    double idleCurrentA = 0.0001;
    double sleepCurrentA = 0.0000015;
    double txEta = 0.10;
    double txStandbyA = 0.0001;

    // Output
    std::string outputFile = "adr_ttn_results.csv";
    std::string frameLogFile = "";
};

// ==========================================================================
// Per-frame logging infrastructure
// ==========================================================================

struct FrameRecord
{
    double timeSec;
    uint32_t deviceId;
    uint8_t sf;
    double txPowerDbm;
    std::map<int, int> gwOutcomes;
    bool receivedByAny = false;
};

static std::map<uint32_t, FrameRecord> g_frameLog;
static std::map<uint32_t, Ptr<EndDeviceLorawanMac>> g_edMacs;

static struct
{
    uint32_t fecRecovered = 0;
    uint32_t sourceSent = 0;
} g_counters;

static void
OnFecRecovered(LoraDeviceAddress, uint16_t, std::vector<uint8_t>)
{
    ++g_counters.fecRecovered;
}

static void
OnFecSourceSent(uint16_t)
{
    ++g_counters.sourceSent;
}

static void
FrameLogTxCallback(Ptr<const Packet> packet, uint32_t systemId)
{
    LoraTag tag;
    packet->PeekPacketTag(tag);
    FrameRecord rec;
    rec.timeSec = Simulator::Now().GetSeconds();
    rec.deviceId = systemId;
    rec.sf = tag.GetSpreadingFactor();
    auto macIt = g_edMacs.find(systemId);
    rec.txPowerDbm = (macIt != g_edMacs.end()) ? macIt->second->GetTransmissionPowerDbm() : 14.0;
    g_frameLog[packet->GetUid()] = rec;
}

static void
FrameLogRxCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
    {
        it->second.gwOutcomes[gwId] = 0;
        it->second.receivedByAny = true;
    }
}

static void
FrameLogInterferenceCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
        it->second.gwOutcomes[gwId] = 1;
}

static void
FrameLogNoReceiversCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
        it->second.gwOutcomes[gwId] = 2;
}

static void
FrameLogUnderSensCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
        it->second.gwOutcomes[gwId] = 3;
}

static void
FrameLogLostTxCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
        it->second.gwOutcomes[gwId] = 4;
}

static void
WriteFrameLog(const std::string& path)
{
    std::ofstream out(path);
    if (!out)
        return;
    out << "time_s,deviceId,sf,txPower_dBm,received,nGwReceived,nGwTotal,outcome_detail\n";
    for (const auto& kv : g_frameLog)
    {
        const FrameRecord& f = kv.second;
        uint32_t nGwRx = 0;
        std::string detail;
        for (const auto& gw : f.gwOutcomes)
        {
            if (gw.second == 0)
                nGwRx++;
            if (!detail.empty())
                detail += ";";
            detail += std::to_string(gw.first) + ":" + std::to_string(gw.second);
        }
        out << f.timeSec << "," << f.deviceId << "," << (int)f.sf << "," << f.txPowerDbm
            << "," << (f.receivedByAny ? 1 : 0) << "," << nGwRx << ","
            << (uint32_t)f.gwOutcomes.size() << "," << detail << "\n";
    }
}

static std::string
ToLower(std::string value)
{
    std::transform(value.begin(),
                   value.end(),
                   value.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    return value;
}

static void
ParsePacketTrackerOutput(const std::string& output, uint32_t& sent, uint32_t& received)
{
    sent = 0;
    received = 0;
    std::regex num(R"(([0-9]+(?:\.[0-9]+)?))");
    auto begin = std::sregex_iterator(output.begin(), output.end(), num);
    auto end = std::sregex_iterator();
    std::vector<uint32_t> nums;
    for (auto it = begin; it != end; ++it)
        nums.push_back(static_cast<uint32_t>(std::stod((*it)[1].str())));
    if (nums.size() >= 2)
    {
        sent = nums[0];
        received = nums[1];
    }
}

static void
WriteCsv(const Params& p,
         const std::string& fadingModel,
         uint32_t sent,
         uint32_t received,
         double plr,
         double derExtr,
         double derErr)
{
    const bool exists = std::ifstream(p.outputFile).good();
    std::ofstream out(p.outputFile, std::ios::app);
    if (!out)
        return;
    if (!exists)
    {
        out << "nDevices,nGateways,distance_m,initialSF,initialTP,simTime_s,fadingModel,"
               "rayleighDopplerHz,rayleighOscillators,adrType,fec,fecRedundancy,fecWindow,"
               "historyRange,deviceMargin,"
               "mac_sent,mac_received,plr,der_extr,der_err,fec_recovered\n";
    }
    out << p.nDevices << "," << p.nGateways << "," << p.distanceBetweenNodes << ","
        << p.initialSF << "," << p.initialTP << "," << p.simTime << "," << fadingModel << ","
        << p.rayleighDopplerHz << "," << p.rayleighOscillators << ","
        << "ns3::AdrComponent," << (p.fec ? "true" : "false") << ","
        << p.fecRedundancy << "," << p.fecWindow << ","
        << p.historyRange << "," << p.deviceMargin << ","
        << sent << "," << received << "," << plr
        << "," << derExtr << "," << derErr << "," << g_counters.fecRecovered << "\n";
}

int
main(int argc, char* argv[])
{
    Params p;

    CommandLine cmd(__FILE__);
    cmd.AddValue("nDevices", "Number of end devices", p.nDevices);
    cmd.AddValue("nGateways", "Number of gateways", p.nGateways);
    cmd.AddValue("distanceBetweenNodes",
                 "Max radius (m) for ED placement around the origin",
                 p.distanceBetweenNodes);
    cmd.AddValue("simTime", "Simulation time (s)", p.simTime);
    cmd.AddValue("pktInterval", "Time between packets (s)", p.pktInterval);
    cmd.AddValue("pktSize", "Application payload size (B)", p.pktSize);
    cmd.AddValue("initialSF", "Initial Spreading Factor (7..12)", p.initialSF);
    cmd.AddValue("initialTP", "Initial TX power (dBm)", p.initialTP);
    cmd.AddValue("pathLossExponent", "Log-distance path loss exponent", p.pathLossExponent);
    cmd.AddValue("fadingModel",
                 "Small-scale fading model: rayleigh | nakagami | none",
                 p.fadingModel);
    cmd.AddValue("rayleighDopplerHz",
                 "Doppler frequency (Hz) for the Jakes rayleigh model",
                 p.rayleighDopplerHz);
    cmd.AddValue("rayleighOscillators",
                 "Number of oscillators for the Jakes rayleigh model",
                 p.rayleighOscillators);
    cmd.AddValue("historyRange", "ADR history window length", p.historyRange);
    cmd.AddValue("deviceMargin", "ADR device margin in dB (0=off, 10=TTN default)", p.deviceMargin);
    cmd.AddValue("fec", "Enable inter-packet FEC layer", p.fec);
    cmd.AddValue("fecRedundancy", "1 CODED frame per (R-1) SOURCE frames", p.fecRedundancy);
    cmd.AddValue("fecWindow", "FEC sliding-window size K (<=32)", p.fecWindow);
    cmd.AddValue("outputFile", "Output CSV path", p.outputFile);
    cmd.AddValue("frameLogFile", "Per-frame log CSV path (empty=disabled)", p.frameLogFile);
    cmd.Parse(argc, argv);

    LogComponentEnable("AdrTtnDemo", LOG_LEVEL_INFO);

    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(1);

    std::string fadingModel = ToLower(p.fadingModel);
    if (fadingModel != "rayleigh" && fadingModel != "nakagami" && fadingModel != "none")
    {
        NS_FATAL_ERROR("Unsupported fadingModel '" << p.fadingModel
                                                   << "'. Use rayleigh, nakagami, or none.");
    }
    if (fadingModel == "rayleigh")
    {
        Config::SetDefault("ns3::JakesProcess::DopplerFrequencyHz",
                           DoubleValue(p.rayleighDopplerHz));
        Config::SetDefault("ns3::JakesProcess::NumberOfOscillators",
                           UintegerValue(p.rayleighOscillators));
    }

    // ADR — legacy TTN
    Config::SetDefault("ns3::EndDeviceLorawanMac::ADR", BooleanValue(true));

    // =========================================================================
    // 1) Channel
    // =========================================================================
    Ptr<LogDistancePropagationLossModel> logLoss = CreateObject<LogDistancePropagationLossModel>();
    logLoss->SetPathLossExponent(p.pathLossExponent);
    logLoss->SetReference(p.refDistance, p.refLoss);

    Ptr<PropagationLossModel> loss = logLoss;
    if (fadingModel == "rayleigh")
    {
        Ptr<JakesPropagationLossModel> jakes = CreateObject<JakesPropagationLossModel>();
        logLoss->SetNext(jakes);
    }
    else if (fadingModel == "nakagami")
    {
        Ptr<NakagamiPropagationLossModel> naka = CreateObject<NakagamiPropagationLossModel>();
        logLoss->SetNext(naka);
    }

    Ptr<PropagationDelayModel> delay = CreateObject<ConstantSpeedPropagationDelayModel>();
    Ptr<LoraChannel> channel = CreateObject<LoraChannel>(loss, delay);

    // =========================================================================
    // 2) Helpers
    // =========================================================================
    LoraPhyHelper phyHelper;
    phyHelper.SetChannel(channel);
    LorawanMacHelper macHelper;
    LoraHelper helper;
    helper.EnablePacketTracking();

    // =========================================================================
    // 3) Gateways — ring layout around the origin
    // =========================================================================
    NodeContainer gateways;
    gateways.Create(p.nGateways);

    Ptr<ListPositionAllocator> gwAlloc = CreateObject<ListPositionAllocator>();
    const double gwRadius = p.distanceBetweenNodes * 0.5;
    for (uint32_t i = 0; i < p.nGateways; ++i)
    {
        const double angle = 2.0 * M_PI * i / std::max<uint32_t>(p.nGateways, 1);
        gwAlloc->Add(Vector(gwRadius * std::cos(angle), gwRadius * std::sin(angle), 15.0));
    }
    MobilityHelper gwMobility;
    gwMobility.SetPositionAllocator(gwAlloc);
    gwMobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    gwMobility.Install(gateways);

    phyHelper.SetDeviceType(LoraPhyHelper::GW);
    macHelper.SetDeviceType(LorawanMacHelper::GW);
    helper.Install(phyHelper, macHelper, gateways);

    // =========================================================================
    // 4) End devices — deterministic golden-angle sunflower disc
    //    Same placement as adropt.cc and FLoRa's adropt_fec_min.ini.
    // =========================================================================
    NodeContainer endDevices;
    endDevices.Create(p.nDevices);

    Ptr<ListPositionAllocator> edAlloc = CreateObject<ListPositionAllocator>();
    const double goldenAngle = 2.399963229728653; // pi * (3 - sqrt(5))
    for (uint32_t i = 0; i < p.nDevices; ++i)
    {
        const double r = p.distanceBetweenNodes * std::sqrt((i + 0.5) / static_cast<double>(p.nDevices));
        const double theta = i * goldenAngle;
        edAlloc->Add(Vector(r * std::cos(theta), r * std::sin(theta), 0.0));
    }
    MobilityHelper edMobility;
    edMobility.SetPositionAllocator(edAlloc);
    edMobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    edMobility.Install(endDevices);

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
        mac->SetDataRate(12 - p.initialSF);
        mac->SetTransmissionPowerDbm(p.initialTP);
    }

    // =========================================================================
    // 4b) Per-frame logging trace connections (optional)
    // =========================================================================
    if (!p.frameLogFile.empty())
    {
        for (uint32_t i = 0; i < endDevices.GetN(); ++i)
        {
            Ptr<Node> node = endDevices.Get(i);
            Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(node->GetDevice(0));
            Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
            g_edMacs[node->GetId()] = mac;
        }
        for (uint32_t i = 0; i < endDevices.GetN(); ++i)
        {
            Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
            dev->GetPhy()->TraceConnectWithoutContext(
                "StartSending", MakeCallback(&FrameLogTxCallback));
        }
        for (auto gw = gateways.Begin(); gw != gateways.End(); ++gw)
        {
            Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>((*gw)->GetDevice(0));
            Ptr<LoraPhy> phy = dev->GetPhy();
            phy->TraceConnectWithoutContext("ReceivedPacket",
                                           MakeCallback(&FrameLogRxCallback));
            phy->TraceConnectWithoutContext("LostPacketBecauseInterference",
                                           MakeCallback(&FrameLogInterferenceCallback));
            phy->TraceConnectWithoutContext("LostPacketBecauseNoMoreReceivers",
                                           MakeCallback(&FrameLogNoReceiversCallback));
            phy->TraceConnectWithoutContext("LostPacketBecauseUnderSensitivity",
                                           MakeCallback(&FrameLogUnderSensCallback));
            phy->TraceConnectWithoutContext("NoReceptionBecauseTransmitting",
                                           MakeCallback(&FrameLogLostTxCallback));
        }
    }

    // =========================================================================
    // 5) Applications — PeriodicSender, or FEC encoder if --fec=true
    // =========================================================================
    ApplicationContainer apps;
    if (p.fec)
    {
        FecHelper fecHelper;
        fecHelper.SetEncoderAttribute("Interval", TimeValue(Seconds(p.pktInterval)));
        fecHelper.SetEncoderAttribute("InitialDelay", TimeValue(Seconds(p.firstPkt)));
        fecHelper.SetEncoderAttribute("PayloadSize", UintegerValue(p.pktSize));
        fecHelper.SetEncoderAttribute("WindowSize", UintegerValue(p.fecWindow));
        fecHelper.SetEncoderAttribute("Redundancy", UintegerValue(p.fecRedundancy));
        apps = fecHelper.Install(endDevices);
        for (uint32_t i = 0; i < apps.GetN(); ++i)
        {
            apps.Get(i)->TraceConnectWithoutContext("SourceSent",
                                                    MakeCallback(&OnFecSourceSent));
        }
    }
    else
    {
        PeriodicSenderHelper app;
        app.SetPeriod(Seconds(p.pktInterval));
        app.SetPacketSize(p.pktSize);
        apps = app.Install(endDevices);
    }
    apps.Start(Seconds(p.firstPkt));
    apps.Stop(Seconds(p.simTime));

    // =========================================================================
    // 6) Energy model
    // =========================================================================
    BasicEnergySourceHelper esHelper;
    esHelper.Set("BasicEnergySourceInitialEnergyJ", DoubleValue(p.initialEnergyJ));
    esHelper.Set("BasicEnergySupplyVoltageV", DoubleValue(p.supplyVoltageV));
    LoraRadioEnergyModelHelper reHelper;
    reHelper.Set("StandbyCurrentA", DoubleValue(p.idleCurrentA));
    reHelper.Set("RxCurrentA", DoubleValue(p.rxCurrentA));
    reHelper.Set("SleepCurrentA", DoubleValue(p.sleepCurrentA));
    reHelper.SetTxCurrentModel("ns3::LinearLoraTxCurrentModel",
                               "Eta", DoubleValue(p.txEta),
                               "Voltage", DoubleValue(p.supplyVoltageV),
                               "StandbyCurrent", DoubleValue(p.txStandbyA));
    auto sources = esHelper.Install(endDevices);
    reHelper.Install(edDevs, sources);

    // =========================================================================
    // 7) Network server with legacy TTN ADR (ns3::AdrComponent)
    // =========================================================================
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

    Config::SetDefault("ns3::AdrComponent::DeviceMargin",
                       DoubleValue(p.deviceMargin));

    NetworkServerHelper nsHelper;
    nsHelper.EnableAdr(true);
    nsHelper.SetAdr("ns3::AdrComponent");
    nsHelper.SetGatewaysP2P(gwReg);
    nsHelper.SetEndDevices(endDevices);
    nsHelper.Install(ns);

    if (p.fec)
    {
        FecHelper fecHelper;
        Ptr<FecDecoderComponent> dec = fecHelper.InstallDecoder(ns);
        dec->TraceConnectWithoutContext("FecRecovered", MakeCallback(&OnFecRecovered));
    }

    ForwarderHelper fwdHelper;
    fwdHelper.Install(gateways);

    // =========================================================================
    // 8) Run
    // =========================================================================
    Time stopTime = Seconds(p.simTime) + Minutes(5);
    Simulator::Stop(stopTime);
    Simulator::Run();

    LoraPacketTracker& tracker = helper.GetPacketTracker();
    std::string counts = tracker.CountMacPacketsGlobally(Seconds(0), Seconds(p.simTime));
    uint32_t sent = 0;
    uint32_t received = 0;
    ParsePacketTrackerOutput(counts, sent, received);

    const double plr = (sent > 0) ? (1.0 - static_cast<double>(received) / sent) : 0.0;
    const double derExtrRaw = (sent > 0) ? static_cast<double>(received) / sent : 0.0;
    const double derExtrPostFec = (g_counters.sourceSent > 0)
                                      ? static_cast<double>(g_counters.fecRecovered) /
                                            g_counters.sourceSent
                                      : 0.0;
    const double derExtr = p.fec ? derExtrPostFec : derExtrRaw;
    const double derErr = 1.0 - derExtr;

    NS_LOG_INFO("MAC sent=" << sent << " received=" << received << " PLR=" << plr
                            << " DER_extr=" << derExtr << " DER_err=" << derErr
                            << " FEC recovered=" << g_counters.fecRecovered);

    WriteCsv(p, fadingModel, sent, received, plr, derExtr, derErr);

    if (!p.frameLogFile.empty())
    {
        WriteFrameLog(p.frameLogFile);
        NS_LOG_INFO("Frame log written: " << p.frameLogFile << " (" << g_frameLog.size()
                                           << " frames)");
    }

    Simulator::Destroy();
    return 0;
}
