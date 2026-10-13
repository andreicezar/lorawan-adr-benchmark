#include "ns3/core-module.h"
#include "ns3/network-module.h"

#include <sstream>
#include "ns3/mobility-helper.h"
#include "ns3/lora-helper.h"
#include "ns3/lora-phy-helper.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/periodic-sender-helper.h"
#include "ns3/network-server-helper.h"
#include "ns3/fec-decoder-component.h"
#include "ns3/fec-helper.h"
#include "ns3/fec-encoder-app.h"
#include "ns3/forwarder-helper.h"
#include "ns3/log.h"
#include <unordered_map>
#include "ns3/lora-tag.h"
#include "ns3/command-line.h"
#include "ns3/point-to-point-helper.h"
#include "ns3/class-a-end-device-lorawan-mac.h"
#include "ns3/end-device-lora-phy.h"
#include "ns3/gateway-lora-phy.h"
#include "ns3/propagation-loss-model.h"
#include "ns3/okumura-hata-propagation-loss-model.h"
#include "ns3/correlated-shadowing-propagation-loss-model.h"
#include "ns3/jakes-propagation-loss-model.h"
#include "ns3/propagation-environment.h"
#include <algorithm>
#include "ns3/energy-module.h"
#include "ns3/basic-energy-source-helper.h"
#include "ns3/lora-radio-energy-model-helper.h"
#include "ns3/wifi-utils.h"
#include "ns3/logical-lora-channel-helper.h"
#include <fstream>
#include <regex>
#include <iterator>
#include <cmath>

using namespace ns3;
using namespace lorawan;
using namespace ns3::energy;

NS_LOG_COMPONENT_DEFINE("CollisionStudy");

// =============================================================================
// GLOBAL COUNTERS - Strict layer prefixes
// =============================================================================
// MAC
static uint64_t mac_ed_ul_tx_req_total = 0;      // ED MAC: uplink TX requests (from PacketTracker)
static uint64_t mac_gw_ul_rx_ok_total = 0;       // GW MAC: uplinks delivered to MAC (winners)

// PHY (Gateway)
static uint64_t phy_gw_rx_begin_total = 0;       // RX attempts begin at GW PHY
static uint64_t phy_gw_rx_end_total = 0;         // RX attempts end at GW PHY (if trace exists)
static uint64_t phy_gw_loss_interfered_total = 0;
static uint64_t phy_gw_loss_under_sensitivity_total = 0;
static uint64_t phy_gw_loss_no_more_receivers_total = 0;
static uint64_t phy_gw_loss_tx_mode_total = 0;

// Network Server
static uint64_t ns_ul_rx_ok_total = 0;

// Derived
static uint64_t drv_capture_loss_total = 0;
static uint64_t drv_collision_loss_total = 0;
static uint64_t drv_non_capture_loss_total = 0;

// Collision-instance bucketing (time window in microseconds)
static const uint64_t g_bucket_us = 5ULL * 1000ULL * 1000ULL; // 5s
struct CollisionBucket
{
    uint32_t mac_ok = 0;
    uint32_t phy_interfered = 0;
};
static std::unordered_map<uint64_t, CollisionBucket> g_buckets;

static inline uint64_t BucketKeyNow()
{
    const uint64_t nowUs = ns3::Simulator::Now().GetMicroSeconds();
    return (g_bucket_us == 0) ? nowUs : (nowUs / g_bucket_us);
}

// RSSI/SNR logging
static std::ofstream* g_rssiSnrFile = nullptr;
static uint32_t g_packet_counter = 0;

// =============================================================================
// CONFIGURATION STRUCT
// =============================================================================
struct SimulationParameters
{
    // Timing
    double totalTimeToBeSimulated = 3410;
    double timeBetweenPackets = 377.8;
    double timeToFirstPacket = 10;
    int packetSize = 15;
    bool verbosity = true;
    
    // Mobility
    std::string mobilityModel = "ConstantPositionMobilityModel";
    bool useShadowing = false;
    // Per-frame log-normal shadowing std-dev in dB (0 = off). Matches FLoRa's
    // `sigma`; distinct from useShadowing (spatially correlated model).
    double shadowingSigmaDb = 0.0;
    std::string fadingModel = "none";
    double rayleighDopplerHz = 80.0;
    uint32_t rayleighOscillators = 20;

    // Positions
    double distanceBetweenNodes = 100.0;
    double initialEDPositionX = 100.0;
    double initialEDPositionY = 0.0;
    double initialEDPositionZ = 0.0;
    double ed2PositionX = 0.0;
    double ed2PositionY = 3000.0;
    double ed2PositionZ = 0.0;
    double initialGWPositionX = 0.0;
    double initialGWPositionY = 0.0;
    double initialGWPositionZ = 0.0;
    
    // LoRa Parameters
    int initialSF = 12;
    int initialTP = 14;
    int codingRate = 4;
    
    // Energy Model Parameters
    double supplyVoltage = 3.3;
    double receiverReceivingSupplyCurrent = 9.7;
    double receiverBusySupplyCurrent = 9.7;
    double idleSupplyCurrent = 0.0001;
    double supply_voltage_v = 3.3;
    double initial_energy_j = 10000.0;
    double update_interval_s = 3600;
    double rx_current_a = 0.0097;
    double sleep_current_a = 0.0000015;
    double idle_current_a = 0.0001;
    double tx_model_eta = 0.10;
    double tx_model_standby_a = 0.0001;
    std::map<int, double> tx_supply_currents_a;
    
    // Propagation Model Selection
    enum PropagationModelType
    {
        LOG_DISTANCE = 0,
        OKUMURA_HATA = 1
    };
    PropagationModelType propagationModel = LOG_DISTANCE;
    
    // LogDistance Parameters
    double pathLossExponent = 2.08;
    double referenceDistance = 100.0;
    double referenceLoss = 103.139;
    
    // Okumura-Hata Parameters
    double frequencyHz = 868e6;
    int environment = 0;
    int citySize = 2;
    
    // Network
    int nDevices = 2;
    int nGateways = 1;
    
    // Cloud/Backhaul
    std::string cloudBackhaulDataRate = "1Gbps";
    std::string cloudBackhaulDelay = "10ms";
    
    // Output
    std::string outputFile = "collision_results.csv";
    std::string rssiSnrFilename = "rssi_snr_log.csv";
    std::string energyConfigPath = "energyConsumptionParameters.xml";

    // ADRopt + FEC (off by default to preserve PHY-only behaviour)
    bool enableAdr = false;
    std::string adrType = "ns3::AdrOptComponent";
    bool fec = false;
    int fecWindow = 32;
    int fecRedundancy = 2;
    int historyRange = 20;
    double perMax = 0.3;
};

// =============================================================================
// ENERGY CONFIG LOADER (preserved from original)
// =============================================================================
static void LoadEnergyConfigFromXml(const std::string& path, SimulationParameters& params)
{
    std::ifstream in(path);
    if (!in)
    {
        NS_LOG_INFO("Energy config not found: " << path);
        return;
    }

    std::string content((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    std::smatch m;

    // supplyVoltage
    std::regex rSupply(R"(<supplyVoltage\s+value\s*=\s*\"([0-9+\-\.eE]+)\"))");
    if (std::regex_search(content, m, rSupply))
    {
        params.supplyVoltage = std::stod(m[1].str());
        params.supply_voltage_v = params.supplyVoltage;
    }

    // receiverReceivingSupplyCurrent (mA)
    std::regex rRx(R"(<receiverReceivingSupplyCurrent\s+value\s*=\s*\"([0-9+\-\.eE]+)\"))");
    if (std::regex_search(content, m, rRx))
    {
        double v = std::stod(m[1].str());
        params.receiverReceivingSupplyCurrent = v;
        params.rx_current_a = v / 1000.0;
    }

    // receiverBusySupplyCurrent (mA)
    std::regex rBusy(R"(<receiverBusySupplyCurrent\s+value\s*=\s*\"([0-9+\-\.eE]+)\"))");
    if (std::regex_search(content, m, rBusy))
    {
        params.receiverBusySupplyCurrent = std::stod(m[1].str());
    }

    // idleSupplyCurrent (mA)
    std::regex rIdle(R"(<idleSupplyCurrent\s+value\s*=\s*\"([0-9+\-\.eE]+)\"))");
    if (std::regex_search(content, m, rIdle))
    {
        double v = std::stod(m[1].str());
        params.idleSupplyCurrent = v;
        params.idle_current_a = v / 1000.0;
        params.tx_model_standby_a = params.idle_current_a;
        params.sleep_current_a = params.idle_current_a;
    }

    // txSupplyCurrent entries
    std::regex rTx(R"(<txSupplyCurrent\s+txPower\s*=\s*\"([0-9]+)\"\s+supplyCurrent\s*=\s*\"([0-9+\-\.eE]+)\"))");
    auto begin = std::sregex_iterator(content.begin(), content.end(), rTx);
    auto end = std::sregex_iterator();
    std::vector<std::pair<int, double>> vec;
    for (auto it = begin; it != end; ++it)
    {
        int tp = std::stoi((*it)[1].str());
        double sc_mA = std::stod((*it)[2].str());
        double sc_A = sc_mA / 1000.0;
        params.tx_supply_currents_a[tp] = sc_A;
        vec.emplace_back(tp, sc_A);
    }

    // Linear PA model fitting
    if (vec.size() >= 2)
    {
        auto minmax = std::minmax_element(vec.begin(), vec.end(),
                                         [](auto& a, auto& b) { return a.first < b.first; });
        auto p1 = *minmax.first;
        auto p2 = *minmax.second;
        double W1 = DbmToW((double)p1.first);
        double W2 = DbmToW((double)p2.first);
        double I1 = p1.second;
        double I2 = p2.second;
        double denom = (I2 - I1);
        if (denom != 0.0)
        {
            double eta = (W2 - W1) / (params.supply_voltage_v * denom);
            if (eta > 0.0 && !std::isnan(eta) && !std::isinf(eta))
            {
                double standby = I1 - W1 / (params.supply_voltage_v * eta);
                params.tx_model_eta = eta;
                params.tx_model_standby_a = standby;
            }
        }
    }
}

// =============================================================================
// CALLBACK FUNCTIONS - Proper metric tracking
// =============================================================================

// GW PHY: RX attempt begin/end (trace signature: Ptr<const Packet>)
void OnPhyGwRxBegin(Ptr<const Packet> packet)
{
    (void)packet;
    phy_gw_rx_begin_total++;
}

void OnPhyGwRxEnd(Ptr<const Packet> packet)
{
    (void)packet;
    phy_gw_rx_end_total++;
}

// DEBUG COUNTERS - to track where packets are lost

// DEBUG: Track packets arriving at gateway PHY
void OnPhyGwStartReceive(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    // Legacy debug callback disabled (not used for collision accounting)
}

// DEBUG: Track packets lost due to wrong frequency
void OnPhyGwWrongFrequency(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    // Legacy debug callback disabled (GW is single-channel in this scenario)
}

// DEBUG: Track packets lost due to wrong SF
void OnPhyGwWrongSF(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    // Legacy debug callback disabled (SF is fixed and equal for both EDs)
}

// DEBUG: Track packets lost due to under sensitivity
void OnPhyGwUnderSensitivity(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    phy_gw_loss_under_sensitivity_total++;
}

void OnPhyGwNoReceptionBecauseTransmitting(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    phy_gw_loss_tx_mode_total++;
}

// GW MAC: Track successful packet delivery
void OnGwMacPacketReceived(Ptr<const Packet> packet)
{
    (void)packet;
    mac_gw_ul_rx_ok_total++;
    const uint64_t key = BucketKeyNow();
    g_buckets[key].mac_ok++;
}

// GW PHY: Track interference losses
void OnPhyGwPacketInterfered(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    phy_gw_loss_interfered_total++;
    const uint64_t key = BucketKeyNow();
    g_buckets[key].phy_interfered++;
}

// GW PHY: Track demodulator saturation losses
void OnPhyGwNoMoreReceivers(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
    phy_gw_loss_no_more_receivers_total++;
}

// Network Server: Track packets reaching NS
void OnNetworkServerPacketReceived(Ptr<const Packet> packet)
{
    (void)packet;
    ns_ul_rx_ok_total++;
}

// =============================================================================
// CSV OUTPUT - Following metric naming convention
// =============================================================================
void WriteResultsToCSV(const std::string& filename, const SimulationParameters& params)
{
    std::ofstream outfile;
    bool fileExists = std::ifstream(filename).good();
    
    outfile.open(filename, std::ios::app);
    
    if (!outfile.is_open())
    {
        NS_LOG_ERROR("Could not open output file: " << filename);
        return;
    }
    
    if (!fileExists)
    {
        outfile << "distance_m,sf,tp,fadingModel,"
                << "mac_ed_ul_tx_req_total,mac_gw_ul_rx_ok_total,ns_ul_rx_ok_total,"
                << "phy_gw_rx_begin_total,phy_gw_rx_end_total,"
                << "phy_gw_loss_interfered_total,phy_gw_loss_under_sensitivity_total,phy_gw_loss_no_more_receivers_total,phy_gw_loss_tx_mode_total,"
                << "drv_collision_loss_total,drv_capture_loss_total,drv_non_capture_loss_total,"
                << "drv_mac_plr_percent,drv_mac_der"
                << std::endl;
    }
    
    double drv_mac_plr_percent = (mac_ed_ul_tx_req_total > 0) 
                     ? (1.0 - (double)mac_gw_ul_rx_ok_total / mac_ed_ul_tx_req_total) * 100.0 
                     : 0.0;
    double drv_mac_der = (mac_ed_ul_tx_req_total > 0) 
                     ? (double)mac_gw_ul_rx_ok_total / mac_ed_ul_tx_req_total 
                     : 0.0;
    
    outfile << params.distanceBetweenNodes << ","
            << params.initialSF << ","
            << params.initialTP << ","
            << params.fadingModel << ","
            << mac_ed_ul_tx_req_total << ","
            << mac_gw_ul_rx_ok_total << ","
            << ns_ul_rx_ok_total << ","
            << phy_gw_rx_begin_total << ","
            << phy_gw_rx_end_total << ","
            << phy_gw_loss_interfered_total << ","
            << phy_gw_loss_under_sensitivity_total << ","
            << phy_gw_loss_no_more_receivers_total << ","
            << phy_gw_loss_tx_mode_total << ","
            << drv_collision_loss_total << ","
            << drv_capture_loss_total << ","
            << drv_non_capture_loss_total << ","
            << drv_mac_plr_percent << ","
            << drv_mac_der
            << std::endl;
    
    outfile.close();
}

// =============================================================================
// PARSE PACKET TRACKER OUTPUT
// =============================================================================
void ParsePacketTrackerOutput(const std::string& output, uint32_t& sent, uint32_t& received)
{
    sent = 0;
    received = 0;

    try {
        // Try to match floating-point numbers (tracker returns decimals)
        std::regex packetCountsRegex(R"(\s*([0-9]+\.[0-9]+)\s+([0-9]+\.[0-9]+)\s*)");
        std::smatch match;
        if (std::regex_search(output, match, packetCountsRegex)) {
            sent = static_cast<uint32_t>(std::stof(match[1].str()));
            received = static_cast<uint32_t>(std::stof(match[2].str()));
        }

        // Fallback: try integer regex
        if (sent == 0 && received == 0) {
            std::regex numRegex("([0-9]+)");
            auto begin = std::sregex_iterator(output.begin(), output.end(), numRegex);
            auto end = std::sregex_iterator();
            std::vector<uint32_t> nums;
            for (auto it = begin; it != end; ++it) {
                nums.push_back(static_cast<uint32_t>(std::stoul((*it)[1].str())));
            }
            if (nums.size() >= 2) {
                sent = nums[0];
                received = nums[1];
            }
        }
    } catch (const std::exception& e) {
        NS_LOG_ERROR("Failed to parse packet tracker output: " << e.what());
    }
}

// =============================================================================
// RSSI/SNR FILE MANAGEMENT
// =============================================================================
void InitializeRssiSnrFile(const std::string& filename)
{
    g_rssiSnrFile = new std::ofstream(filename);
    g_packet_counter = 0;
    if (g_rssiSnrFile->is_open())
    {
        (*g_rssiSnrFile) << "packet_num,rssi_dbm,snr_db,sf" << std::endl;
    }
}

void CloseRssiSnrFile()
{
    if (g_rssiSnrFile)
    {
        if (g_rssiSnrFile->is_open())
        {
            g_rssiSnrFile->close();
        }
        delete g_rssiSnrFile;
        g_rssiSnrFile = nullptr;
    }
}

// =============================================================================
// INVARIANT CHECKS
// =============================================================================
void CheckInvariants()
{
    NS_LOG_UNCOND("\n=== INVARIANT CHECKS (layered-safe) ===");

    // INV1: MAC winners cannot exceed PHY RX attempts
    const bool inv1 = (mac_gw_ul_rx_ok_total <= phy_gw_rx_begin_total);
    NS_LOG_UNCOND("INV1: mac_gw_ul_rx_ok_total <= phy_gw_rx_begin_total: "
                  << (inv1 ? "PASS" : "FAIL")
                  << " (" << mac_gw_ul_rx_ok_total << " <= " << phy_gw_rx_begin_total << ")");

    // INV2: Sum of PHY losses cannot exceed PHY RX attempts
    const uint64_t phy_losses =
        phy_gw_loss_interfered_total +
        phy_gw_loss_under_sensitivity_total +
        phy_gw_loss_no_more_receivers_total +
        phy_gw_loss_tx_mode_total;

    const bool inv2 = (phy_losses <= phy_gw_rx_begin_total);
    NS_LOG_UNCOND("INV2: phy_losses <= phy_gw_rx_begin_total: "
                  << (inv2 ? "PASS" : "FAIL")
                  << " (" << phy_losses << " <= " << phy_gw_rx_begin_total << ")");

    // INV3: GW MAC winners cannot exceed ED TX requests (PacketTracker sent)
    const bool inv3 = (mac_gw_ul_rx_ok_total <= mac_ed_ul_tx_req_total);
    NS_LOG_UNCOND("INV3: mac_gw_ul_rx_ok_total <= mac_ed_ul_tx_req_total: "
                  << (inv3 ? "PASS" : "FAIL")
                  << " (" << mac_gw_ul_rx_ok_total << " <= " << mac_ed_ul_tx_req_total << ")");

    // INV4: NS OK cannot exceed GW MAC OK
    const bool inv4 = (ns_ul_rx_ok_total <= mac_gw_ul_rx_ok_total);
    NS_LOG_UNCOND("INV4: ns_ul_rx_ok_total <= mac_gw_ul_rx_ok_total: "
                  << (inv4 ? "PASS" : "FAIL")
                  << " (" << ns_ul_rx_ok_total << " <= " << mac_gw_ul_rx_ok_total << ")");
}



// =============================================================================
// MAIN SIMULATION
// =============================================================================
int main(int argc, char* argv[])
{
    SimulationParameters params;

    // Command line parameters
    CommandLine cmd;
    cmd.AddValue("distanceBetweenNodes", "Distance ED1 from GW", params.distanceBetweenNodes);
    cmd.AddValue("ed1X", "ED1 X position", params.initialEDPositionX);
    cmd.AddValue("ed1Y", "ED1 Y position", params.initialEDPositionY);
    cmd.AddValue("ed1Z", "ED1 Z position", params.initialEDPositionZ);
    cmd.AddValue("ed2X", "ED2 X position", params.ed2PositionX);
    cmd.AddValue("ed2Y", "ED2 Y position", params.ed2PositionY);
    cmd.AddValue("ed2Z", "ED2 Z position", params.ed2PositionZ);
    cmd.AddValue("initialSF", "Spreading Factor", params.initialSF);
    cmd.AddValue("initialTP", "Transmission Power (dBm)", params.initialTP);
    cmd.AddValue("propagationModel", "0=LogDistance, 1=OkumuraHata", 
                 reinterpret_cast<int&>(params.propagationModel));
    cmd.AddValue("outputFile", "CSV output file", params.outputFile);
    cmd.AddValue("rssiSnrFile", "RSSI/SNR log file", params.rssiSnrFilename);
    cmd.AddValue("fadingModel", "Small-scale fading: rayleigh | nakagami | none", params.fadingModel);
    cmd.AddValue("shadowingSigmaDb",
                 "Per-frame log-normal shadowing std-dev in dB (0 = off). "
                 "Mirrors FLoRa's sigma; distinct from --useShadowing.",
                 params.shadowingSigmaDb);
    cmd.AddValue("rayleighDopplerHz", "Doppler frequency (Hz) for Jakes model", params.rayleighDopplerHz);
    cmd.AddValue("rayleighOscillators", "Number of oscillators for Jakes model", params.rayleighOscillators);
    cmd.AddValue("enableAdr", "Enable ADR on the network server", params.enableAdr);
    cmd.AddValue("adrType", "ADR component TypeId (ns3::AdrOptComponent or ns3::AdrComponent)", params.adrType);
    cmd.AddValue("fec", "Enable GF(256) inter-packet FEC", params.fec);
    cmd.AddValue("fecWindow", "FEC encoder sliding window size", params.fecWindow);
    cmd.AddValue("fecRedundancy", "FEC coded frames per source frame", params.fecRedundancy);
    cmd.AddValue("historyRange", "ADRopt history window size", params.historyRange);
    cmd.AddValue("perMax", "ADRopt PER target", params.perMax);
    cmd.AddValue("simTime", "Simulation time (s)", params.totalTimeToBeSimulated);
    cmd.AddValue("pktInterval", "Packet interval (s)", params.timeBetweenPackets);
    cmd.AddValue("packetSize", "Application payload size (bytes)", params.packetSize);
    cmd.Parse(argc, argv);

    // Load energy config if available
    LoadEnergyConfigFromXml(params.energyConfigPath, params);
    
    // Reset counters
    mac_ed_ul_tx_req_total = 0;
    mac_gw_ul_rx_ok_total = 0;
    phy_gw_rx_begin_total = 0;

    phy_gw_loss_interfered_total = 0;
    phy_gw_loss_no_more_receivers_total = 0;
    ns_ul_rx_ok_total = 0;
    
    NS_LOG_UNCOND("\n=== COLLISION STUDY CONFIGURATION ===");
    NS_LOG_UNCOND("ED1 Position: (" << params.initialEDPositionX << ", " 
                  << params.initialEDPositionY << ", " << params.initialEDPositionZ << ")");
    NS_LOG_UNCOND("ED2 Position: (" << params.ed2PositionX << ", " 
                  << params.ed2PositionY << ", " << params.ed2PositionZ << ")");
    NS_LOG_UNCOND("GW Position: (" << params.initialGWPositionX << ", " 
                  << params.initialGWPositionY << ", " << params.initialGWPositionZ << ")");
    NS_LOG_UNCOND("SF: " << params.initialSF << ", TP: " << params.initialTP << " dBm");
    NS_LOG_UNCOND("Region: SingleChannel (ALOHA) on 868.1 MHz");
    
    // =============================================================================
    // 1. CREATE CHANNEL
    // =============================================================================
    Ptr<PropagationLossModel> loss;
    
    if (params.propagationModel == SimulationParameters::LOG_DISTANCE)
    {
        Ptr<LogDistancePropagationLossModel> logLoss = 
            CreateObject<LogDistancePropagationLossModel>();
        logLoss->SetPathLossExponent(params.pathLossExponent);
        logLoss->SetReference(params.referenceDistance, params.referenceLoss);
        loss = logLoss;
    }
    else
    {
        Ptr<OkumuraHataPropagationLossModel> okumuraLoss = 
            CreateObject<OkumuraHataPropagationLossModel>();
        okumuraLoss->SetAttribute("Frequency", DoubleValue(params.frequencyHz));
        
        if (params.environment == 0)
            okumuraLoss->SetAttribute("Environment", EnumValue(UrbanEnvironment));
        else if (params.environment == 1)
            okumuraLoss->SetAttribute("Environment", EnumValue(SubUrbanEnvironment));
        else
            okumuraLoss->SetAttribute("Environment", EnumValue(OpenAreasEnvironment));
        
        if (params.citySize == 0)
            okumuraLoss->SetAttribute("CitySize", EnumValue(SmallCity));
        else if (params.citySize == 1)
            okumuraLoss->SetAttribute("CitySize", EnumValue(MediumCity));
        else
            okumuraLoss->SetAttribute("CitySize", EnumValue(LargeCity));
        
        loss = okumuraLoss;
    }
    
    Ptr<PropagationLossModel> chainTail = loss;
    if (params.useShadowing)
    {
        Ptr<CorrelatedShadowingPropagationLossModel> shadowing =
            CreateObject<CorrelatedShadowingPropagationLossModel>();
        chainTail->SetNext(shadowing);
        chainTail = shadowing;
    }
    std::string fadingModel = params.fadingModel;
    std::transform(fadingModel.begin(), fadingModel.end(), fadingModel.begin(), ::tolower);
    if (fadingModel == "rayleigh")
    {
        Config::SetDefault("ns3::JakesProcess::DopplerFrequencyHz",
                           DoubleValue(params.rayleighDopplerHz));
        Config::SetDefault("ns3::JakesProcess::NumberOfOscillators",
                           UintegerValue(params.rayleighOscillators));
        Ptr<JakesPropagationLossModel> jakes = CreateObject<JakesPropagationLossModel>();
        chainTail->SetNext(jakes);
        chainTail = jakes;
    }
    else if (fadingModel == "nakagami")
    {
        Ptr<NakagamiPropagationLossModel> naka = CreateObject<NakagamiPropagationLossModel>();
        chainTail->SetNext(naka);
        chainTail = naka;
    }
    if (params.shadowingSigmaDb > 0.0)
    {
        // Per-frame log-normal shadowing, mirroring FLoRa's `+ normal(0, sigma)`
        // and adropt.cc's --shadowingSigmaDb. Deliberately NOT the spatially
        // correlated model behind --useShadowing (no FLoRa equivalent).
        Ptr<RandomPropagationLossModel> shadow = CreateObject<RandomPropagationLossModel>();
        std::ostringstream rv;
        rv << "ns3::NormalRandomVariable[Mean=0.0|Variance="
           << (params.shadowingSigmaDb * params.shadowingSigmaDb) << "]";
        shadow->SetAttribute("Variable", StringValue(rv.str()));
        chainTail->SetNext(shadow);
        chainTail = shadow;
    }

    Ptr<PropagationDelayModel> delay = CreateObject<ConstantSpeedPropagationDelayModel>();
    Ptr<LoraChannel> channel = CreateObject<LoraChannel>(loss, delay);
    
    // =============================================================================
    // 2. CREATE HELPERS
    // =============================================================================
    LoraPhyHelper phyHelper = LoraPhyHelper();
    phyHelper.SetChannel(channel);
    
    LorawanMacHelper macHelper = LorawanMacHelper();
    
    macHelper.SetRegion(LorawanMacHelper::EU); 
    
    LoraHelper helper = LoraHelper();
    helper.EnablePacketTracking();
    
    NetworkServerHelper nsHelper = NetworkServerHelper();
    // ADR / ADRopt / FEC: conditionally enabled via CLI flags.
    Config::SetDefault("ns3::EndDeviceLorawanMac::ADR", BooleanValue(params.enableAdr));
    if (params.enableAdr)
    {
        nsHelper.EnableAdr(true);
        nsHelper.SetAdr(params.adrType);
        if (params.adrType == "ns3::AdrOptComponent")
        {
            Config::SetDefault("ns3::AdrOptComponent::HistoryRange", IntegerValue(params.historyRange));
            Config::SetDefault("ns3::AdrOptComponent::PERmax", DoubleValue(params.perMax));
            Config::SetDefault("ns3::AdrOptComponent::FecEnabled", BooleanValue(params.fec));
        }
    }
    else
    {
        nsHelper.EnableAdr(false);
    }
    ForwarderHelper forHelper = ForwarderHelper();

    BasicEnergySourceHelper basicSourceHelper;
    LoraRadioEnergyModelHelper radioEnergyHelper;
    
    // =============================================================================
    // 3. CREATE END DEVICES
    // =============================================================================
    NodeContainer endDevices;
    endDevices.Create(params.nDevices);
    
    MobilityHelper mobility;
    mobility.SetMobilityModel("ns3::" + params.mobilityModel);
    
    Ptr<ListPositionAllocator> edAllocator = CreateObject<ListPositionAllocator>();
    edAllocator->Add(Vector(params.initialEDPositionX, 
                           params.initialEDPositionY, 
                           params.initialEDPositionZ));
    if (params.nDevices >= 2)
    {
        edAllocator->Add(Vector(params.ed2PositionX,
                               params.ed2PositionY,
                               params.ed2PositionZ));
    }
    mobility.SetPositionAllocator(edAllocator);
    mobility.Install(endDevices);
    
    phyHelper.SetDeviceType(LoraPhyHelper::ED);
    macHelper.SetDeviceType(LorawanMacHelper::ED_A);
    
    uint8_t nwkId = 54;
    uint32_t nwkAddr = 1864;
    Ptr<LoraDeviceAddressGenerator> addrGen =
        CreateObject<LoraDeviceAddressGenerator>(nwkId, nwkAddr);
    macHelper.SetAddressGenerator(addrGen);
    
    NetDeviceContainer endDevicesNetDevices = helper.Install(phyHelper, macHelper, endDevices);
    
    // Configure SF and TP for both devices
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<Node> node = endDevices.Get(i);
        Ptr<LoraNetDevice> loraNetDevice = node->GetDevice(0)->GetObject<LoraNetDevice>();
        Ptr<EndDeviceLorawanMac> mac = loraNetDevice->GetMac()->GetObject<EndDeviceLorawanMac>();
        Ptr<ClassAEndDeviceLorawanMac> classamac = mac->GetObject<ClassAEndDeviceLorawanMac>();
        
        // Set Spreading Factor (Data Rate = 12 - SF)
        mac->SetDataRate(12 - params.initialSF);
        
        // Set Transmission Power
        mac->SetTransmissionPowerDbm(params.initialTP);
        
        // FORCE SINGLE CHANNEL: Disable channels 1-7, keep only channel 0 (868.1 MHz)
        Ptr<LogicalLoraChannelHelper> channelHelper = mac->GetLogicalLoraChannelHelper();
        NS_ASSERT_MSG(channelHelper, "LogicalLoraChannelHelper is null!");
        
        // 1. Obținem vectorul de canale
        auto channels = channelHelper->GetRawChannelArray();

        // 2. Iterăm prin canale și le dezactivăm pe cele nedorite
        // Începem de la 1 pentru a păstra canalul 0 activ
        for (std::size_t ch = 1; ch < channels.size(); ch++) 
        {
            // !!! FIX: Verificăm dacă pointerul este valid (nu este NULL) !!!
            if (channels.at(ch))
            {
                channels.at(ch)->DisableForUplink();
            }
        }
        
        NS_LOG_UNCOND("ED[" << i << "] configured: SF=" << params.initialSF 
                      << ", TP=" << params.initialTP << " dBm, forced to channel 0 only");
    }
    
    // =============================================================================
    // 4. CREATE GATEWAY
    // =============================================================================
    NodeContainer gateways;
    gateways.Create(params.nGateways);
    
    Ptr<ListPositionAllocator> gwAllocator = CreateObject<ListPositionAllocator>();
    gwAllocator->Add(Vector(params.initialGWPositionX, 
                           params.initialGWPositionY, 
                           params.initialGWPositionZ));
    mobility.SetPositionAllocator(gwAllocator);
    mobility.Install(gateways);
    
    phyHelper.SetDeviceType(LoraPhyHelper::GW);
    macHelper.SetDeviceType(LorawanMacHelper::GW);
    
    NetDeviceContainer gatewaysNetDevices = helper.Install(phyHelper, macHelper, gateways);
    
    // Configure gateway with MULTIPLE reception paths for collision study
    for (uint32_t i = 0; i < gateways.GetN(); ++i)
    {
        Ptr<LoraNetDevice> gwNetDevice = gatewaysNetDevices.Get(i)->GetObject<LoraNetDevice>();
        Ptr<GatewayLoraPhy> gwPhy = gwNetDevice->GetPhy()->GetObject<GatewayLoraPhy>();
        
        // 1. Resetăm configurația implicită (ștergem toate canalele default)
        gwPhy->ResetReceptionPaths();
        
        // 2. Adăugăm frecvența pe care vrem să ascultăm (CRITIC!)
        gwPhy->AddFrequency(868.1e6);
        
        // 3. Deschidem demodulatoarele (Reception Paths)
        // Standard un GW are 8, deci le deschidem pe toate pe această frecvență
        for (int path = 0; path < 8; path++)
        {
            gwPhy->AddReceptionPath();
        }
        NS_LOG_UNCOND("Gateway configured with 8 reception paths on 868.1 MHz (COLLISION STUDY mode)");
    }
    
    // Connect to Gateway traces
    for (uint32_t i = 0; i < gateways.GetN(); ++i)
    {
        Ptr<Node> gwNode = gateways.Get(i);
        Ptr<LoraNetDevice> loraNetDevice = gwNode->GetDevice(0)->GetObject<LoraNetDevice>();
        Ptr<GatewayLorawanMac> gwMac = loraNetDevice->GetMac()->GetObject<GatewayLorawanMac>();
        Ptr<GatewayLoraPhy> gwPhy = loraNetDevice->GetPhy()->GetObject<GatewayLoraPhy>();
        
        NS_ASSERT_MSG(gwMac != nullptr, "Gateway MAC is null!");
        NS_ASSERT_MSG(gwPhy != nullptr, "Gateway PHY is null!");
        
        // MAC trace: successfully received packets
        gwMac->TraceConnectWithoutContext("ReceivedPacket", 
                                          MakeCallback(&OnGwMacPacketReceived));
        
        // PHY traces for loss tracking (Gateway)
        // RX begin/end: signature Ptr<const Packet>
        gwPhy->TraceConnectWithoutContext("PhyRxBegin",
                                          MakeCallback(&OnPhyGwRxBegin));
        gwPhy->TraceConnectWithoutContext("PhyRxEnd",
                                          MakeCallback(&OnPhyGwRxEnd));

        // Interference: signature Ptr<const Packet>, uint32_t
        gwPhy->TraceConnectWithoutContext("LostPacketBecauseInterference",
                                          MakeCallback(&OnPhyGwPacketInterfered));

        // Under-sensitivity: signature Ptr<const Packet>, uint32_t
        gwPhy->TraceConnectWithoutContext("LostPacketBecauseUnderSensitivity",
                                          MakeCallback(&OnPhyGwUnderSensitivity));

        // GW-specific: signature Ptr<const Packet>, uint32_t
        gwPhy->TraceConnectWithoutContext("LostPacketBecauseNoMoreReceivers",
                                          MakeCallback(&OnPhyGwNoMoreReceivers));
        gwPhy->TraceConnectWithoutContext("NoReceptionBecauseTransmitting",
                                          MakeCallback(&OnPhyGwNoReceptionBecauseTransmitting));

        NS_LOG_UNCOND("DEBUG: All PHY traces connected for gateway " << i);
    }
    
    // =============================================================================
    // 5. INSTALL APPLICATIONS (Synchronized transmission)
    // =============================================================================
    ApplicationContainer appContainer;
    if (params.fec)
    {
        FecHelper fecHelper;
        fecHelper.SetEncoderAttribute("Interval", TimeValue(Seconds(params.timeBetweenPackets)));
        fecHelper.SetEncoderAttribute("InitialDelay", TimeValue(Seconds(params.timeToFirstPacket)));
        fecHelper.SetEncoderAttribute("PayloadSize", UintegerValue(params.packetSize));
        fecHelper.SetEncoderAttribute("WindowSize", UintegerValue(params.fecWindow));
        fecHelper.SetEncoderAttribute("Redundancy", UintegerValue(params.fecRedundancy));
        appContainer = fecHelper.Install(endDevices);
    }
    else
    {
        PeriodicSenderHelper appHelper = PeriodicSenderHelper();
        appHelper.SetPeriod(Seconds(params.timeBetweenPackets));
        appHelper.SetPacketSize(params.packetSize);
        appContainer = appHelper.Install(endDevices);
    }

    Time simulationTime = Seconds(params.totalTimeToBeSimulated);
    appContainer.Start(Seconds(params.timeToFirstPacket));
    appContainer.Stop(simulationTime);
    
    // Force synchronized transmission: override any random delay set by helpers
    for (uint32_t i = 0; i < appContainer.GetN(); ++i)
    {
        if (params.fec)
        {
            Ptr<FecEncoderApp> encoder = appContainer.Get(i)->GetObject<FecEncoderApp>();
            NS_ASSERT_MSG(encoder, "Installed app is not FecEncoderApp");
            encoder->SetInitialDelay(Seconds(0));
        }
        else
        {
            Ptr<PeriodicSender> sender = appContainer.Get(i)->GetObject<PeriodicSender>();
            NS_ASSERT_MSG(sender, "Installed app is not PeriodicSender");
            sender->SetInitialDelay(Seconds(0));
        }
    }
    
    // =============================================================================
    // 6. INSTALL ENERGY MODELS
    // =============================================================================
    basicSourceHelper.Set("BasicEnergySourceInitialEnergyJ", 
                         DoubleValue(params.initial_energy_j));
    basicSourceHelper.Set("BasicEnergySupplyVoltageV", 
                         DoubleValue(params.supply_voltage_v));
    
    radioEnergyHelper.Set("StandbyCurrentA", DoubleValue(params.idle_current_a));
    radioEnergyHelper.Set("RxCurrentA", DoubleValue(params.rx_current_a));
    radioEnergyHelper.Set("SleepCurrentA", DoubleValue(params.sleep_current_a));
    
    radioEnergyHelper.SetTxCurrentModel("ns3::LinearLoraTxCurrentModel",
                                        "Eta", DoubleValue(params.tx_model_eta),
                                        "Voltage", DoubleValue(params.supply_voltage_v),
                                        "StandbyCurrent", DoubleValue(params.tx_model_standby_a));
    
    energy::EnergySourceContainer sources = basicSourceHelper.Install(endDevices);
    DeviceEnergyModelContainer deviceModels = 
        radioEnergyHelper.Install(endDevicesNetDevices, sources);
    
    // =============================================================================
    // 7. CREATE NETWORK SERVER
    // =============================================================================
    Ptr<Node> networkServer = CreateObject<Node>();
    
    PointToPointHelper p2p;
    p2p.SetDeviceAttribute("DataRate", StringValue(params.cloudBackhaulDataRate));
    p2p.SetChannelAttribute("Delay", StringValue(params.cloudBackhaulDelay));
    
    P2PGwRegistration_t gwRegistration;
    for (auto gw = gateways.Begin(); gw != gateways.End(); ++gw)
    {
        auto container = p2p.Install(networkServer, *gw);
        auto serverP2PNetDev = DynamicCast<PointToPointNetDevice>(container.Get(0));
        gwRegistration.emplace_back(serverP2PNetDev, *gw);
    }
    
    nsHelper.SetGatewaysP2P(gwRegistration);
    nsHelper.SetEndDevices(endDevices);
    nsHelper.Install(networkServer);

    // FEC decoder on the network server (if enabled)
    if (params.fec)
    {
        FecHelper fecHelper;
        fecHelper.InstallDecoder(networkServer);
    }

    forHelper.Install(gateways);
    
    // Connect to Network Server trace
    Ptr<NetworkServer> ns = networkServer->GetApplication(0)->GetObject<NetworkServer>();
    if (ns)
    {
        ns->TraceConnectWithoutContext("ReceivedPacket", 
                                       MakeCallback(&OnNetworkServerPacketReceived));
    }
    
    // =============================================================================
    // 8. RUN SIMULATION
    // =============================================================================
    NS_LOG_UNCOND("\n=== STARTING SIMULATION ===");
    
    // Initialize RSSI/SNR logging
    InitializeRssiSnrFile(params.rssiSnrFilename);
    
    Simulator::Stop(simulationTime + Minutes(10));
    Simulator::Run();
    
    // =============================================================================
    // 9. PARSE TRACKER AND COMPUTE FINAL RESULTS
    // =============================================================================
    // Get packet counts from LoraPacketTracker FIRST
    LoraPacketTracker& tracker = helper.GetPacketTracker();
    std::string packetCountsStr = tracker.CountMacPacketsGlobally(Seconds(0), simulationTime);
    
    uint32_t tracker_sent = 0;
    uint32_t tracker_received = 0;
    ParsePacketTrackerOutput(packetCountsStr, tracker_sent, tracker_received);

    // Use tracker's sent count as mac_ed_ul_tx_req_total
    mac_ed_ul_tx_req_total = tracker_sent;
    
    // NOW print results with correct values
    NS_LOG_UNCOND("\n=== COLLISION STUDY RESULTS ===");
    NS_LOG_UNCOND("mac_ed_ul_tx_req_total: " << mac_ed_ul_tx_req_total);
    NS_LOG_UNCOND("mac_gw_ul_rx_ok_total: " << mac_gw_ul_rx_ok_total);
    NS_LOG_UNCOND("phy_gw_rx_total: " << phy_gw_rx_begin_total);
        NS_LOG_UNCOND("phy_gw_loss_interfered: " << phy_gw_loss_interfered_total);
    NS_LOG_UNCOND("phy_gw_loss_no_more_receivers: " << phy_gw_loss_no_more_receivers_total);
    NS_LOG_UNCOND("ns_ul_rx_total: " << ns_ul_rx_ok_total);
    
    // DEBUG counters to diagnose where packets are lost
    NS_LOG_UNCOND("\n=== DEBUG: PHY-LEVEL PACKET TRACKING ===");
    NS_LOG_UNCOND("phy_gw_start_receive: " << 0 << " (packets arriving at GW PHY)");
    NS_LOG_UNCOND("phy_gw_wrong_frequency: " << 0 << " (lost: wrong freq)");
    NS_LOG_UNCOND("phy_gw_wrong_sf: " << 0 << " (lost: wrong SF)");
    NS_LOG_UNCOND("phy_gw_under_sensitivity: " << phy_gw_loss_under_sensitivity_total << " (lost: under sensitivity)");
    
    if (0 == 0)
    {
        NS_LOG_UNCOND("WARNING: No packets arrived at gateway PHY! Check channel/propagation setup.");
    }
    else if (0 > 0)
    {
        NS_LOG_UNCOND("WARNING: Packets lost due to frequency mismatch! Check ED and GW channel config.");
    }
    
    double drv_mac_plr_percent = (mac_ed_ul_tx_req_total > 0) 
                     ? (1.0 - (double)mac_gw_ul_rx_ok_total / mac_ed_ul_tx_req_total) * 100.0 
                     : 0.0;
    double drv_mac_der = (mac_ed_ul_tx_req_total > 0) 
                     ? (double)mac_gw_ul_rx_ok_total / mac_ed_ul_tx_req_total 
                     : 0.0;
    
    NS_LOG_UNCOND("drv_mac_plr_percent (Packet Loss Rate): " << drv_mac_plr_percent << "%");
    NS_LOG_UNCOND("drv_mac_der (Delivery Rate): " << drv_mac_der);
    
    
    // =============================================================================
    // DERIVED CLASSIFICATION (drv_) - collision vs capture vs non-capture
    // =============================================================================
    drv_capture_loss_total = 0;
    drv_collision_loss_total = 0;

    for (const auto& kv : g_buckets)
    {
        const CollisionBucket& b = kv.second;
        if (b.phy_interfered == 0)
            continue;

        if (b.mac_ok > 0)
            drv_capture_loss_total += b.phy_interfered;
        else
            drv_collision_loss_total += b.phy_interfered;
    }

    drv_non_capture_loss_total =
        phy_gw_loss_under_sensitivity_total +
        phy_gw_loss_no_more_receivers_total +
        phy_gw_loss_tx_mode_total +
        drv_collision_loss_total;

    if (drv_capture_loss_total + drv_collision_loss_total > phy_gw_loss_interfered_total)
    {
        NS_LOG_UNCOND("WARNING: invariant violated: drv_capture + drv_collision > phy_gw_loss_interfered_total");
    }

CheckInvariants();
    
    WriteResultsToCSV(params.outputFile, params);
    
    Simulator::Destroy();
    
    // Close RSSI/SNR file
    CloseRssiSnrFile();
    
    return 0;
}