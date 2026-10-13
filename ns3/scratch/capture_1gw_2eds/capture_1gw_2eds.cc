#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/mobility-helper.h"
#include "ns3/lora-helper.h"
#include "ns3/lora-phy-helper.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/periodic-sender-helper.h"
#include "ns3/network-server-helper.h"
#include "ns3/fec-decoder-component.h"
#include "ns3/fec-helper.h"
#include "ns3/network-server.h"
#include "ns3/forwarder-helper.h"
#include "ns3/log.h"
#include "ns3/lora-tag.h"
#include "ns3/lorawan-mac-header.h"
#include "ns3/lora-frame-header.h"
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
#include "ns3/energy-module.h"
#include "ns3/basic-energy-source-helper.h"
#include "ns3/lora-radio-energy-model-helper.h"
#include "ns3/wifi-utils.h"
#include <fstream>
#include <sstream>
#include <regex> 
#include <iterator>
#include <cmath>
#include <algorithm>
#include <unordered_map>
#include <unordered_set>
#include <type_traits>
#include <cstdint>
using namespace ns3;
using namespace lorawan; 
using namespace ns3::energy;
NS_LOG_COMPONENT_DEFINE("SimulationFile"); 

// CONFIGURATION STRUCT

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
    int initialSF = 7;
    int initialTP = 14;
    // ED2 fixed configuration (anchor / interferer)
    int ed2SF = 12;
    int ed2TP = 14;
    int codingRate = 4; // Coding rate 4/8 (CR=4) 

    // Energy Model Parameters (defaults match FLORA XML units where noted)
    double supplyVoltage = 3.3; // V (FLORA: supplyVoltage)
    double receiverReceivingSupplyCurrent = 9.7; // mA (FLORA units)
    double receiverBusySupplyCurrent = 9.7; // mA (FLORA units)
    double idleSupplyCurrent = 0.0001; // mA (FLORA units)

    // --- ns-3 friendly / legacy names (units in A where appropriate) ---
    double supply_voltage_v = 3.3;       // V
    double initial_energy_j = 10000.0;   // J
    double update_interval_s = 3600;     // s
    double rx_current_a = 0.0097;        // A
    double sleep_current_a = 0.0000015;  // A
    double idle_current_a = 0.0001;      // A (note: user-configurable)
    double tx_model_eta = 0.10;          // unitless
    double tx_model_standby_a = 0.0001;  // A
    // Per-tx-power mapping (mA in XML -> stored as A)
    std::map<int, double> tx_supply_currents_a; // key: txPower(dBm), value: A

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
    double frequencyHz = 868e6;  // 868 MHz for LoRa
    int environment = 0;         // 0=Urban, 1=SubUrban, 2=OpenAreas
    int citySize = 2;            // 0=Small, 1=Medium, 2=Large 
    // Network
    int nDevices = 2;
    int nGateways = 1; 
    // Cloud/Backhaul
    std::string cloudBackhaulDataRate = "1Gbps";
    std::string cloudBackhaulDelay = "10ms"; 
    // Output
    std::string outputFile = "results.csv";
    std::string rssiSnrFilename = "rssi_snr_log.csv";
    // Energy config file path (optional)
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

// Load energy parameters from a FLORA XML file (simple, robust parser)
static void
LoadEnergyConfigFromXml(const std::string& path, SimulationParameters& params)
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
        params.receiverReceivingSupplyCurrent = v; // mA as in FLORA
        params.rx_current_a = v / 1000.0;         // convert to A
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
        params.idleSupplyCurrent = v;         // mA
        params.idle_current_a = v / 1000.0;   // A
        params.tx_model_standby_a = params.idle_current_a;
        params.sleep_current_a = params.idle_current_a;
    }

    // txSupplyCurrent entries (txPower -> supplyCurrent) (mA -> A)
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

    // If we have at least two points, fit a linear-PA model (eta + standby) so the LinearLoraTxCurrentModel
    // reproduces the FLORA measurements (best-effort). Fall back to default otherwise.
    if (vec.size() >= 2)
    {
        auto minmax = std::minmax_element(vec.begin(), vec.end(), [](auto &a, auto &b) { return a.first < b.first; });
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
            if (eta <= 0.0 || std::isnan(eta) || std::isinf(eta))
            {
                eta = params.tx_model_eta;
            }
            double standby = I1 - W1 / (params.supply_voltage_v * eta);
            params.tx_model_eta = eta;
            params.tx_model_standby_a = standby;
        }
    }
    else if (vec.size() == 1)
    {
        auto p = vec.front();
        double W = DbmToW((double)p.first);
        double I = p.second;
        double eta = params.tx_model_eta;
        double standby = I - W / (params.supply_voltage_v * eta);
        params.tx_model_eta = eta;
        params.tx_model_standby_a = standby;
    }
}

// CSV OUTPUT FUNCTION - CAPTURE EFFECT METRICS
// Forward decl (needed by WriteResultsToCSV)
static std::string FormatNwkAddrCounts(const std::unordered_map<uint32_t, uint64_t>& m);

void WriteResultsToCSV(
    const std::string& filename,
    const SimulationParameters& params,
    uint32_t sent,
    uint32_t received,
    double plr,
    double der,
    uint32_t collisions,
    uint32_t captureEffectLosses,
    uint64_t drv_non_capture_loss_total,
    uint64_t ns_ul_rx_ok_total,
    const std::unordered_map<uint32_t, uint64_t>& ns_ul_rx_ok_by_nwkaddr)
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
        outfile << "distance,sent,distance_m,sf,tp,fadingModel,"
                << "mac_sent_total,mac_gw_ul_rx_ok_total,"
                << "drv_mac_plr_percent,drv_mac_der,"
                << "drv_collision_loss_total,drv_capture_loss_total,drv_non_capture_loss_total,"
                << "ns_ul_rx_ok_total,ns_ul_rx_ok_by_nwkaddr"
                << std::endl;
    }

    outfile << params.distanceBetweenNodes << ","
            << params.initialSF << ","
            << params.initialTP << ","
            << params.fadingModel << ","
            << sent << ","                 // mac_sent_total
            << received << ","             // mac_gw_ul_rx_ok_total
            << plr << ","                  // drv_mac_plr_percent
            << der << ","                  // drv_mac_der
            << collisions << ","           // drv_collision_loss_total
            << captureEffectLosses << ","  // drv_capture_loss_total
            << drv_non_capture_loss_total << ","
            << ns_ul_rx_ok_total << ","
            << '"' << FormatNwkAddrCounts(ns_ul_rx_ok_by_nwkaddr) << '"'
            << std::endl;
    
    outfile.close();
    NS_LOG_INFO("Results written to: " << filename);
}

// PARSE PACKET TRACKER OUTPUT
void ParsePacketTrackerOutput(const std::string& output, uint32_t& sent, uint32_t& received)
{
    sent = 0;
    received = 0;

    try {
        // Adjusted regex to match two floating-point numbers
        std::regex packetCountsRegex(R"(\s*([0-9]+\.[0-9]+)\s+([0-9]+\.[0-9]+)\s*)");

        std::smatch match;
        if (std::regex_search(output, match, packetCountsRegex)) {
            // Convert the floating-point values to integers (by truncating them)
            sent = static_cast<uint32_t>(std::stof(match[1].str()));
            received = static_cast<uint32_t>(std::stof(match[2].str()));
        }

        // Fallback if regex does not match (shouldn't happen now)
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
            } else if (nums.size() == 1) {
                // If only one number is present, treat it as both sent and received
                sent = nums[0];
                received = nums[0];
            }
        }
    } catch (const std::exception& e) {
        NS_LOG_ERROR("Failed to parse packet tracker output: " << e.what());
    } catch (...) {
        NS_LOG_ERROR("Failed to parse packet tracker output");
    }
}
// ========================= LAYERED (MAC/PHY) COUNTERS =========================
// Rules:
//  - mac_* counters come only from MAC (or MAC-level tracker outputs)
//  - phy_* counters come only from PHY trace sources
//  - drv_* are derived metrics (computed from mac_/phy_ only)
struct LayeredCounters
{
    // MAC
    uint64_t mac_gw_ul_rx_ok_total = 0;     // Gateway MAC: ReceivedPacket
    uint64_t mac_sent_total = 0;            // From PacketTracker (MAC global)
    uint64_t mac_received_total = 0;        // From Gateway MAC trace (should match tracker received in this scenario)

    // PHY RX accounting (Gateway)
    uint64_t phy_gw_rx_begin_total = 0;     // LoraPhy: PhyRxBegin
    uint64_t phy_gw_rx_end_total = 0;       // LoraPhy: PhyRxEnd
    uint64_t phy_gw_rx_ok_total = 0;        // LoraPhy: ReceivedPacket (PHY)

    // PHY (Gateway)
    uint64_t phy_gw_loss_interfered_total = 0;         // Packet destroyed by interference/collision/capture loser
    uint64_t phy_gw_loss_under_sensitivity_total = 0;  // Packet dropped because below sensitivity
    uint64_t phy_gw_loss_no_more_receivers_total = 0;  // Packet dropped because no demodulators available
    uint64_t phy_gw_loss_tx_mode_total = 0;            // Packet dropped because GW transmitting

    // Derived (capture classification)
    uint64_t drv_capture_loss_total = 0;       // Interfered losses that coincide with >=1 MAC success in same collision instance
    uint64_t drv_collision_loss_total = 0;     // Interfered losses NOT classified as capture
    uint64_t drv_non_capture_loss_total = 0;   // All losses except capture losses

    // Network Server (application layer)
    uint64_t ns_ul_rx_ok_total = 0; // Uplink packets that reached the Network Server application
    std::unordered_map<uint32_t, uint64_t> ns_ul_rx_ok_by_nwkaddr; // key: NwkAddr (25-bit), value: count
};

// Forward declaration: used in both legacy and layered CSV writers
static std::string FormatNwkAddrCounts(const std::unordered_map<uint32_t, uint64_t>& m);

static std::string
FormatNwkAddrCounts(const std::unordered_map<uint32_t, uint64_t>& m)
{
    if (m.empty())
    {
        return "";
    }
    // Stable-ish output for debugging (sorted keys)
    std::vector<uint32_t> keys;
    keys.reserve(m.size());
    for (const auto& kv : m)
    {
        keys.push_back(kv.first);
    }
    std::sort(keys.begin(), keys.end());

    std::ostringstream oss;
    bool first = true;
    for (uint32_t k : keys)
    {
        auto it = m.find(k);
        if (it == m.end())
        {
            continue;
        }
        if (!first)
        {
            oss << ";";
        }
        first = false;
        oss << k << ":" << it->second;
    }
    return oss.str();
}

// CSV OUTPUT FUNCTION - LAYERED (MAC/PHY/DRV/NS) CAPTURE METRICS
// Column prefix rule:
//   mac_* : gateway MAC / packet tracker at MAC
//   phy_* : gateway PHY
//   drv_* : derived (classification)
//   ns_*  : network server application receive
static void
WriteLayeredResultsToCSV(const std::string& filename,
                         const SimulationParameters& params,
                         const LayeredCounters& c,
                         double drv_mac_plr_percent,
                         double drv_mac_der)
{
    std::ofstream outfile;
    bool fileExists = std::ifstream(filename).good();

    outfile.open(filename, std::ios::app);
    if (!outfile.is_open())
    {
        NS_LOG_ERROR("Could not open file for writing: " << filename);
        return;
    }

    if (!fileExists)
    {
        outfile << "distance,sent,distance_m,sf,tp,fadingModel,"
                << "mac_sent_total,mac_received_total,mac_gw_ul_rx_ok_total,"
                << "ns_ul_rx_ok_total,ns_ul_rx_ok_by_nwkaddr,"
                << "phy_gw_rx_begin_total,phy_gw_rx_end_total,phy_gw_rx_ok_total,"
                << "phy_gw_loss_interfered_total,phy_gw_loss_under_sensitivity_total,phy_gw_loss_no_more_receivers_total,phy_gw_loss_tx_mode_total,"
                << "drv_capture_loss_total,drv_collision_loss_total,drv_non_capture_loss_total,"
                << "drv_mac_plr_percent,drv_mac_der"
                << std::endl;
    }

    outfile << params.distanceBetweenNodes << ","
            << c.mac_sent_total << ","            // sent (analyzer compat)
            << params.distanceBetweenNodes << ","  // distance_m
            << params.initialSF << ","
            << params.initialTP << ","
            << params.fadingModel << ","
            << c.mac_sent_total << ","
            << c.mac_received_total << ","
            << c.mac_gw_ul_rx_ok_total << ","
            << c.ns_ul_rx_ok_total << ","
            << '"' << FormatNwkAddrCounts(c.ns_ul_rx_ok_by_nwkaddr) << '"' << ","
            << c.phy_gw_rx_begin_total << ","
            << c.phy_gw_rx_end_total << ","
            << c.phy_gw_rx_ok_total << ","
            << c.phy_gw_loss_interfered_total << ","
            << c.phy_gw_loss_under_sensitivity_total << ","
            << c.phy_gw_loss_no_more_receivers_total << ","
            << c.phy_gw_loss_tx_mode_total << ","
            << c.drv_capture_loss_total << ","
            << c.drv_collision_loss_total << ","
            << c.drv_non_capture_loss_total << ","
            << drv_mac_plr_percent << ","
            << drv_mac_der
            << std::endl;

    outfile.close();
}

struct LossBucket
{
    uint32_t mac_ok = 0;
    uint32_t phy_interfered = 0;
    uint32_t phy_under_sens = 0;
    uint32_t phy_no_more = 0;
    uint32_t phy_tx_mode = 0;
};

// Bucket by end-of-reception timestamp (µs). 1 ms bucket is robust for aligned periodic transmissions.
static uint64_t g_lossBucketUs = 1000;
static std::unordered_map<uint64_t, LossBucket> g_lossBuckets;

static LayeredCounters g_counts;

// De-duplicate NS traces (ReceivedPacket + ReceivedUplink may both fire for the same packet)
static std::unordered_set<uint32_t> g_nsSeenPacketUids;

// Compatibility globals (kept because existing code uses them in logs/CSV)
// NOTE: Do not interpret these names literally; they are mapped to phy_/mac_ in g_counts.
static uint32_t g_macInterferenceCounter = 0; // maps to phy_gw_loss_interfered_total (legacy name)
static uint32_t g_macCollisionCounter = 0;    // maps to drv_collision_loss_total (legacy name)
static uint32_t g_captureWins = 0;            // maps to mac_gw_ul_rx_ok_total (legacy name)

// Helper to connect traces without relying on TraceConnectWithoutContext return type (bool vs void).
template <typename T, typename CallbackT>
static inline void SafeTraceConnect(Ptr<T> obj, const std::string& traceName, CallbackT cb)
{
    if (!obj)
    {
        return;
    }
    if constexpr (std::is_same_v<decltype(obj->TraceConnectWithoutContext(traceName, cb)), bool>)
    {
        obj->TraceConnectWithoutContext(traceName, cb);
    }
    else
    {
        obj->TraceConnectWithoutContext(traceName, cb);
    }
}
// =============================================================================

static std::ofstream* g_rssiSnrFile = nullptr;
static uint32_t g_packetCounter = 0;


// ---------------- PHY RX accounting (Gateway) ----------------
// Note: These are PHY-level events and must use phy_* counters.
void OnPhyRxBegin(Ptr<const Packet> packet)
{
    (void)packet;
    g_counts.phy_gw_rx_begin_total++;
}

void OnPhyRxEnd(Ptr<const Packet> packet)
{
    (void)packet;
    g_counts.phy_gw_rx_end_total++;
}

// PHY RX OK at the gateway (successful decode at PHY)
void OnPhyPacketReceived(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;
    (void)nodeId;
g_counts.phy_gw_rx_ok_total++;
}


// Callback for successfully received packets at MAC (capture effect winner)
void OnPacketReceived(Ptr<const Packet> packet) 
{
g_packetCounter++;
g_captureWins++;
g_counts.mac_gw_ul_rx_ok_total++;
g_counts.mac_received_total++;

const uint64_t bucket = Simulator::Now().GetMicroSeconds() / g_lossBucketUs;
g_lossBuckets[bucket].mac_ok++;

LoraTag tag;
packet->PeekPacketTag(tag);

double rssi = tag.GetReceivePower();
const double BW = 125000.0;
const double NF = 6.0;
double snr = rssi + 174.0 - 10.0 * log10(BW) - NF;

uint8_t sf = tag.GetSpreadingFactor();

NS_LOG_UNCOND("MAC_RX_OK (capture winner) #" << g_packetCounter
              << " | RSSI: " << rssi << " dBm"
              << " | SNR: " << snr << " dB"
              << " | SF: " << unsigned(sf));

if (g_rssiSnrFile && g_rssiSnrFile->is_open())
{
    (*g_rssiSnrFile) << g_packetCounter << "," << rssi << "," << snr << "," << unsigned(sf) << std::endl;
}

}

// Callback for packets destroyed by interference at PHY
void OnPacketInterfered(Ptr<const Packet> packet, uint32_t nodeId)
{
g_macInterferenceCounter++;
g_counts.phy_gw_loss_interfered_total++;

const uint64_t bucket = Simulator::Now().GetMicroSeconds() / g_lossBucketUs;
g_lossBuckets[bucket].phy_interfered++;

LoraTag tag;
packet->PeekPacketTag(tag);
uint8_t destroyedBy = tag.GetDestroyedBy();

NS_LOG_UNCOND("PHY_LOSS_INTERFERED: Packet destroyed by SF" << unsigned(destroyedBy)
             << " at GW nodeId=" << nodeId);

}

// Callback for packets dropped due to no available demodulator (capture effect loser)
void OnNoMoreDemodulators(Ptr<const Packet> packet, uint32_t nodeId)
{
g_counts.phy_gw_loss_no_more_receivers_total++;

const uint64_t bucket = Simulator::Now().GetMicroSeconds() / g_lossBucketUs;
g_lossBuckets[bucket].phy_no_more++;

LoraTag tag;
packet->PeekPacketTag(tag);
double rssi = tag.GetReceivePower();

NS_LOG_UNCOND("PHY_LOSS_NO_MORE_RECEIVERS: Packet dropped (demodulator busy, RSSI=" << rssi << " dBm)"
              << " at GW nodeId=" << nodeId);

}

void OnUnderSensitivity(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;

    g_counts.phy_gw_loss_under_sensitivity_total++;

    const uint64_t bucket = Simulator::Now().GetMicroSeconds() / g_lossBucketUs;
    g_lossBuckets[bucket].phy_under_sens++;

    NS_LOG_UNCOND("PHY_LOSS_UNDER_SENSITIVITY: Packet dropped (below sensitivity) at GW nodeId=" << nodeId);
}

void OnNoReceptionBecauseTransmitting(Ptr<const Packet> packet, uint32_t nodeId)
{
    (void)packet;

    g_counts.phy_gw_loss_tx_mode_total++;

    const uint64_t bucket = Simulator::Now().GetMicroSeconds() / g_lossBucketUs;
    g_lossBuckets[bucket].phy_tx_mode++;

    NS_LOG_UNCOND("PHY_LOSS_TX_MODE: Packet dropped (GW transmitting) at GW nodeId=" << nodeId);
}

// Callback for packets that reached the Network Server application
// This indicates the uplink made it past PHY/MAC reception at the gateway and the forwarder/backhaul.
void OnNetworkServerReceived(Ptr<const Packet> packet)
{
    const uint32_t uid = packet->GetUid();
    if (!g_nsSeenPacketUids.insert(uid).second)
    {
        return; // already counted via another NS trace
    }

    // Authoritative "reached NS" event: packet arrived at NetworkServer::Receive.
    // Count ONLY uplinks, and attribute to ED using DevAddr->NwkAddr(25-bit).
    Ptr<Packet> copy = packet->Copy();

    LorawanMacHeader macHdr;
    if (copy->PeekHeader(macHdr) == 0)
    {
        return;
    }
    copy->RemoveHeader(macHdr);

    if (!macHdr.IsUplink())
    {
        return;
    }

    LoraFrameHeader frameHdr;
    if (copy->PeekHeader(frameHdr) == 0)
    {
        return;
    }

    const LoraDeviceAddress addr = frameHdr.GetAddress();
    const uint32_t devAddr = addr.Get();
    const uint32_t nwkAddr25 = devAddr & 0x01FFFFFF;

    g_counts.ns_ul_rx_ok_total++;
    g_counts.ns_ul_rx_ok_by_nwkaddr[nwkAddr25]++;

    NS_LOG_UNCOND("NS_RX_OK: DevAddr=" << devAddr << " (NwkAddr25)=" << nwkAddr25);
}

// New trace variant (added in model/network-server.*): DevAddr is provided directly.
void OnNetworkServerReceivedUplink(Ptr<const Packet> packet, uint32_t devAddr)
{
    const uint32_t uid = packet->GetUid();
    if (!g_nsSeenPacketUids.insert(uid).second)
    {
        return; // already counted via another NS trace
    }

    (void)packet;
    const uint32_t nwkAddr25 = devAddr & 0x01FFFFFF;

    g_counts.ns_ul_rx_ok_total++;
    g_counts.ns_ul_rx_ok_by_nwkaddr[nwkAddr25]++;

    NS_LOG_UNCOND("NS_RX_OK: DevAddr=" << devAddr << " (NwkAddr25)=" << nwkAddr25);
}


void InitializeRssiSnrFile(const std::string& filename)
{
if (g_rssiSnrFile)
{
    delete g_rssiSnrFile;
    g_rssiSnrFile = nullptr;
}

g_rssiSnrFile = new std::ofstream(filename);

g_packetCounter = 0;
g_macInterferenceCounter = 0;
g_macCollisionCounter = 0;
g_captureWins = 0;

g_counts = LayeredCounters{};
g_lossBuckets.clear();

    g_nsSeenPacketUids.clear();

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


// -----------------------------
// Run header printing (reproducibility)
// -----------------------------
static std::string
PropagationModelToString(SimulationParameters::PropagationModelType m)
{
    switch (m)
    {
    case SimulationParameters::LOG_DISTANCE:
        return "LogDistance";
    case SimulationParameters::OKUMURA_HATA:
        return "OkumuraHata";
    default:
        return "Unknown";
    }
}

// Sensitivities are taken directly from the ns-3 LoRaWAN model source
// (GatewayLoraPhy::sensitivity / EndDeviceLoraPhy::sensitivity) to avoid any
// hardcoded or "typical" values in this scratch simulation.

static void
PrintRunHeaderParsedArgs(const SimulationParameters& params)
{
    NS_LOG_UNCOND("================================================================================");
    NS_LOG_UNCOND("RUN HEADER (parsed args)");
    NS_LOG_UNCOND("  Model: " << PropagationModelToString(params.propagationModel)
                               << " (propagationModel=" << (int)params.propagationModel << ")");
    NS_LOG_UNCOND("  SimTime: " << params.totalTimeToBeSimulated << " s"
                               << " | FirstPacket: " << params.timeToFirstPacket << " s"
                               << " | Period: " << params.timeBetweenPackets << " s"
                               << " | Payload: " << params.packetSize << " B");
    NS_LOG_UNCOND("  LoRa: SF=" << params.initialSF << " | TP=" << params.initialTP
                                << " dBm | CR=" << params.codingRate << " (4/" << (4 + params.codingRate) << ")");
    NS_LOG_UNCOND("  ED1 pos: (" << params.initialEDPositionX << ", " << params.initialEDPositionY << ", " << params.initialEDPositionZ << ") m");
    NS_LOG_UNCOND("  ED2 pos: (" << params.ed2PositionX << ", " << params.ed2PositionY << ", " << params.ed2PositionZ << ") m");
    NS_LOG_UNCOND("  GW  pos: (" << params.initialGWPositionX << ", " << params.initialGWPositionY << ", " << params.initialGWPositionZ << ") m");
    NS_LOG_UNCOND("  distanceBetweenNodes: " << params.distanceBetweenNodes << " m (used in summary CSV)");
    NS_LOG_UNCOND("  Output summary CSV: " << params.outputFile);
    NS_LOG_UNCOND("  Output RSSI/SNR CSV: " << params.rssiSnrFilename);

    if (params.propagationModel == SimulationParameters::LOG_DISTANCE)
    {
        NS_LOG_UNCOND("  LogDistance params: gamma=" << params.pathLossExponent
                                                     << " | d0=" << params.referenceDistance << " m"
                                                     << " | L(d0)=" << params.referenceLoss << " dB");
        NS_LOG_UNCOND("  Shadowing: " << (params.useShadowing ? "enabled" : "disabled") << " (sigma not configured in this scenario)");
    }
    else if (params.propagationModel == SimulationParameters::OKUMURA_HATA)
    {
        NS_LOG_UNCOND("  OkumuraHata params: f=" << params.frequencyHz << " Hz"
                                                << " | env=" << params.environment
                                                << " | citySize=" << params.citySize);
    }

    NS_LOG_UNCOND("  Sensitivity (from ns-3 lorawan sources):");
    NS_LOG_UNCOND("    GW  (GatewayLoraPhy::sensitivity)  : "
                 << "SF7="  << GatewayLoraPhy::sensitivity[0] << " dBm"
                 << " | SF8="  << GatewayLoraPhy::sensitivity[1] << " dBm"
                 << " | SF9="  << GatewayLoraPhy::sensitivity[2] << " dBm"
                 << " | SF10=" << GatewayLoraPhy::sensitivity[3] << " dBm"
                 << " | SF11=" << GatewayLoraPhy::sensitivity[4] << " dBm"
                 << " | SF12=" << GatewayLoraPhy::sensitivity[5] << " dBm");
    NS_LOG_UNCOND("    ED  (EndDeviceLoraPhy::sensitivity): "
                 << "SF7="  << EndDeviceLoraPhy::sensitivity[0] << " dBm"
                 << " | SF8="  << EndDeviceLoraPhy::sensitivity[1] << " dBm"
                 << " | SF9="  << EndDeviceLoraPhy::sensitivity[2] << " dBm"
                 << " | SF10=" << EndDeviceLoraPhy::sensitivity[3] << " dBm"
                 << " | SF11=" << EndDeviceLoraPhy::sensitivity[4] << " dBm"
                 << " | SF12=" << EndDeviceLoraPhy::sensitivity[5] << " dBm");
    NS_LOG_UNCOND("================================================================================");
}

static void
PrintRunHeaderPreRun(const SimulationParameters& params,
                     const NodeContainer& endDevices,
                     const NodeContainer& gateways)
{
    NS_LOG_UNCOND("================================================================================");
    NS_LOG_UNCOND("RUN HEADER (topology snapshot before Simulator::Run)");
    NS_LOG_UNCOND("  EDs: " << endDevices.GetN() << " | GWs: " << gateways.GetN());
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<Node> n = endDevices.Get(i);
        Ptr<MobilityModel> mob = n->GetObject<MobilityModel>();
        if (mob)
        {
            Vector p = mob->GetPosition();
            NS_LOG_UNCOND("  ED[" << i << "] position: (" << p.x << ", " << p.y << ", " << p.z << ") m");
        }
        else
        {
            NS_LOG_UNCOND("  ED[" << i << "] position: (no MobilityModel)");
        }
    }
    for (uint32_t i = 0; i < gateways.GetN(); ++i)
    {
        Ptr<Node> n = gateways.Get(i);
        Ptr<MobilityModel> mob = n->GetObject<MobilityModel>();
        if (mob)
        {
            Vector p = mob->GetPosition();
            NS_LOG_UNCOND("  GW[" << i << "] position: (" << p.x << ", " << p.y << ", " << p.z << ") m");
        }
        else
        {
            NS_LOG_UNCOND("  GW[" << i << "] position: (no MobilityModel)");
        }
    }
    NS_LOG_UNCOND("================================================================================");
}

static void EnsureFilePrefix(const std::string& prefix, std::string& path)
{
    auto pos = path.find_last_of("/\\");
    std::string dir = (pos == std::string::npos) ? "" : path.substr(0, pos + 1);
    std::string base = (pos == std::string::npos) ? path : path.substr(pos + 1);

    if (base.rfind(prefix, 0) != 0)
        base = prefix + base;

    path = dir + base;
}



// Approximate LoRa Time-on-Air (ToA) in microseconds for BW=125kHz.
// cr: 1..4 corresponds to 4/5..4/8. For your setup (4/8), cr=4.
static uint64_t
ComputeLoraToAUs(uint8_t sf,
                 uint32_t payloadBytes,
                 uint32_t bwHz,
                 uint8_t cr,
                 bool crcEnabled = true,
                 bool implicitHeader = false,
                 uint8_t preambleSymbols = 8)
{
    const double bw = static_cast<double>(bwHz);
    const double tsym = (std::pow(2.0, sf) / bw); // seconds
    const double tpreamble = (static_cast<double>(preambleSymbols) + 4.25) * tsym;

    const int DE = (sf >= 11 && bwHz == 125000) ? 1 : 0;
    const int IH = implicitHeader ? 1 : 0;
    const int CRC = crcEnabled ? 1 : 0;

    const double payloadSymbNbNumer =
        (8.0 * payloadBytes) - (4.0 * sf) + 28.0 + (16.0 * CRC) - (20.0 * IH);
    const double payloadSymbNbDenom = 4.0 * (sf - (2.0 * DE));
    double tmp = 0.0;
    if (payloadSymbNbDenom > 0.0)
    {
        tmp = std::ceil(payloadSymbNbNumer / payloadSymbNbDenom) * (cr + 4.0);
    }
    const double payloadSymbNb = 8.0 + std::max(0.0, tmp);
    const double tpayload = payloadSymbNb * tsym;

    const double toa_s = tpreamble + tpayload;
    const double toa_us = toa_s * 1e6;
    return static_cast<uint64_t>(std::llround(toa_us));
}


// MAIN

int main(int argc, char* argv[])
{
    // =========================================================================
    // 1. INITIALIZE CONFIGURATION
    // =========================================================================
    SimulationParameters params;
    
    // Use int for command line parsing (enums don't work)
    int propagationModelInt = static_cast<int>(params.propagationModel);
    // LogComponentEnableAll(LOG_LEVEL_ALL);
    // Minimal - just see power values
    // LogComponentEnable("LoraChannel", LOG_LEVEL_DEBUG);
    // LogComponentEnable("SimpleGatewayLoraPhy", LOG_LEVEL_INFO);

    // // Medium - see transmission flow
    // LogComponentEnable("LoraChannel", LOG_LEVEL_DEBUG);
    // LogComponentEnable("SimpleGatewayLoraPhy", LOG_LEVEL_INFO);
    // LogComponentEnable("SimpleEndDeviceLoraPhy", LOG_LEVEL_INFO);
    // LogComponentEnable("ClassAEndDeviceLorawanMac", LOG_LEVEL_DEBUG);

    // // Detailed - see everything about power
    // LogComponentEnable("LoraChannel", LOG_LEVEL_ALL);
    // LogComponentEnable("SimpleGatewayLoraPhy", LOG_LEVEL_ALL);
    // LogComponentEnable("SimpleEndDeviceLoraPhy", LOG_LEVEL_ALL);

    CommandLine cmd(__FILE__);
    cmd.AddValue("distanceBetweenNodes", "Distance between ED and GW (m)", params.distanceBetweenNodes);
    cmd.AddValue("initialSF", "Spreading Factor (7-12)", params.initialSF);
    cmd.AddValue("initialTP", "Transmission Power (dBm)", params.initialTP);
    cmd.AddValue("ed2SF", "ED2 spreading factor (7-12)", params.ed2SF);
    cmd.AddValue("ed2TP", "ED2 transmission power (dBm)", params.ed2TP);
    cmd.AddValue("propagationModel", "Model (0=LogDistance, 1=OkumuraHata)", propagationModelInt);
    cmd.AddValue("verbosity", "Enable verbose logging", params.verbosity);
    cmd.AddValue("simTime", "Simulation time (s)", params.totalTimeToBeSimulated);
    cmd.AddValue("outputFile", "Output CSV filename", params.outputFile);
    cmd.AddValue("pathLossExponent", "Path loss exponent (LogDistance)", params.pathLossExponent);
    cmd.AddValue("frequencyHz", "Frequency in Hz (OkumuraHata)", params.frequencyHz);
    cmd.AddValue("environment", "Environment (0=Urban,1=SubUrban,2=OpenAreas)", params.environment);
    cmd.AddValue("citySize", "City size (0=Small,1=Medium,2=Large)", params.citySize);
    cmd.AddValue("energyConfigXml", "Path to FLORA energyConsumptionParameters.xml", params.energyConfigPath);
    cmd.AddValue("rssiSnrFile", "RSSI/SNR log filename", params.rssiSnrFilename);
    cmd.AddValue("ed1X", "ED1 X position (overrides distanceBetweenNodes)", params.initialEDPositionX);
    cmd.AddValue("ed1Y", "ED1 Y position", params.initialEDPositionY);
    cmd.AddValue("ed1Z", "ED1 Z position", params.initialEDPositionZ);
    cmd.AddValue("ed2X", "ED2 X position", params.ed2PositionX);
    cmd.AddValue("ed2Y", "ED2 Y position", params.ed2PositionY);
    cmd.AddValue("ed2Z", "ED2 Z position", params.ed2PositionZ);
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
    cmd.AddValue("packetSize", "Application payload size (bytes)", params.packetSize);
    cmd.AddValue("pktInterval", "Packet interval (s)", params.timeBetweenPackets);
    cmd.Parse(argc, argv);

    // Do not force a prefix for outputFile; analysis tooling expects basename patterns (e.g., summary_<Model>_...)
    EnsureFilePrefix("capture_effect_", params.rssiSnrFilename);

    // Configure collision-instance bucket size based on ToA (plus slack), capped below half the packet period.
    // This avoids misclassification for large SF (e.g., SF12 ToA is multiple seconds).
    {
        const uint64_t toaUs = ComputeLoraToAUs(static_cast<uint8_t>(std::max(params.initialSF, params.ed2SF)),
                                               static_cast<uint32_t>(params.packetSize),
                                               125000,
                                               static_cast<uint8_t>(params.codingRate),
                                               true,   // CRC
                                               false,  // explicit header
                                               8);     // preamble
        uint64_t bucketUs = toaUs + 100000; // +100ms slack
        const uint64_t halfPeriodUs = static_cast<uint64_t>(std::llround(params.timeBetweenPackets * 1e6 * 0.5));
        if (halfPeriodUs > 0)
        {
            bucketUs = std::min(bucketUs, halfPeriodUs);
        }
        g_lossBucketUs = std::max<uint64_t>(1000, bucketUs);
        NS_LOG_UNCOND("Configured loss bucket: " << g_lossBucketUs << " us (ToA=" << toaUs << " us)");
    }

    // Convert int back to enum
    params.propagationModel = static_cast<SimulationParameters::PropagationModelType>(propagationModelInt); 

    // Print run header for reproducibility (parsed arguments)
    PrintRunHeaderParsedArgs(params);
    // Update end device X position based on distance
    // params.initialEDPositionX = params.distanceBetweenNodes; 
    // Load energy config from XML if provided
    if (!params.energyConfigPath.empty())
    {
        LoadEnergyConfigFromXml(params.energyConfigPath, params);
    }
    // Enable logging if verbose
    if (params.verbosity)
    {
        LogComponentEnable("SimulationFile", LOG_LEVEL_ALL);
    } 
    // Set random seed
    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(1); 
    // Configuration logging only in verbose mode
    if (params.verbosity) {
        NS_LOG_INFO("Distance: " << params.distanceBetweenNodes << "m");
        NS_LOG_INFO("SF: " << params.initialSF);
        NS_LOG_INFO("TP: " << params.initialTP << " dBm");
        NS_LOG_INFO("Model: " << (params.propagationModel == SimulationParameters::LOG_DISTANCE ? "LogDistance" : "OkumuraHata"));
    } 
    // =========================================================================
    // 2. CREATE THE CHANNEL
    // ========================================================================= 
    Ptr<PropagationLossModel> loss;
    
    if (params.propagationModel == SimulationParameters::LOG_DISTANCE)
    {
        // LogDistance model
        Ptr<LogDistancePropagationLossModel> logLoss = 
            CreateObject<LogDistancePropagationLossModel>();
        logLoss->SetPathLossExponent(params.pathLossExponent);
        logLoss->SetReference(params.referenceDistance, params.referenceLoss);
        loss = logLoss;
    }
    else
    {
        // Okumura-Hata model
        Ptr<OkumuraHataPropagationLossModel> okumuraLoss = 
            CreateObject<OkumuraHataPropagationLossModel>();
        
        // Set frequency
        okumuraLoss->SetAttribute("Frequency", DoubleValue(params.frequencyHz));
        
        // Set environment (using proper enum values from propagation-environment.h)
        if (params.environment == 0)
        {
            okumuraLoss->SetAttribute("Environment", EnumValue(UrbanEnvironment));
        }
        else if (params.environment == 1)
        {
            okumuraLoss->SetAttribute("Environment", EnumValue(SubUrbanEnvironment));
        }
        else
        {
            okumuraLoss->SetAttribute("Environment", EnumValue(OpenAreasEnvironment));
        }
        
        // Set city size (using proper enum values)
        if (params.citySize == 0)
        {
            okumuraLoss->SetAttribute("CitySize", EnumValue(SmallCity));
        }
        else if (params.citySize == 1)
        {
            okumuraLoss->SetAttribute("CitySize", EnumValue(MediumCity));
        }
        else
        {
            okumuraLoss->SetAttribute("CitySize", EnumValue(LargeCity));
        }
        
        loss = okumuraLoss;
    } 
    // Add shadowing and/or small-scale fading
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
    // =========================================================================
    // 3. CREATE HELPERS
    // ========================================================================= 
    LoraPhyHelper phyHelper = LoraPhyHelper();
    phyHelper.SetChannel(channel); 
    LorawanMacHelper macHelper = LorawanMacHelper();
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
    
    // =========================================================================
    // 4. CREATE END DEVICES
    // ========================================================================= 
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
    // Configure SF, TP, and Coding Rate via EndDeviceLorawanMac and EndDeviceLoraPhy
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<Node> node = endDevices.Get(i);
        Ptr<LoraNetDevice> loraNetDevice = node->GetDevice(0)->GetObject<LoraNetDevice>();
        Ptr<EndDeviceLorawanMac> mac = loraNetDevice->GetMac()->GetObject<EndDeviceLorawanMac>();
        
        // Set Spreading Factor (Data Rate = 12 - SF)
        const int sf = (i == 0) ? params.initialSF : params.ed2SF;
        const int tp = (i == 0) ? params.initialTP : params.ed2TP;

        mac->SetDataRate(12 - sf);
        
        // Set Transmission Power using the correct method name
        mac->SetTransmissionPowerDbm(tp);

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
        // Set Coding Rate (CR=4 for 4/8)
        // Ptr<EndDeviceLoraPhy> phy = loraNetDevice->GetPhy()->GetObject<EndDeviceLoraPhy>();
        // phy->GetObject<EndDeviceLoraPhy>()->SetCodingRate(params.codingRate);
    } 
    // =========================================================================
    // 5. CREATE GATEWAY
    // ========================================================================= 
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

    // Connect to Gateway MAC and PHY traces
    for (uint32_t i = 0; i < gateways.GetN(); ++i)
    {
        Ptr<Node> gwNode = gateways.Get(i);
        Ptr<LoraNetDevice> loraNetDevice = gwNode->GetDevice(0)->GetObject<LoraNetDevice>();
        Ptr<GatewayLorawanMac> gwMac = loraNetDevice->GetMac()->GetObject<GatewayLorawanMac>();
        Ptr<GatewayLoraPhy> gwPhy = loraNetDevice->GetPhy()->GetObject<GatewayLoraPhy>();
        
        NS_ASSERT_MSG(gwMac != nullptr, "Gateway MAC is null!");
        NS_ASSERT_MSG(gwPhy != nullptr, "Gateway PHY is null!");
        
        // MAC trace: capture effect winners (successfully received packets)
        SafeTraceConnect(gwMac, "ReceivedPacket", MakeCallback(&OnPacketReceived));
        
        // PHY RX accounting (these help validate invariants at PHY level)
        SafeTraceConnect(gwPhy, "PhyRxBegin", MakeCallback(&OnPhyRxBegin));
        SafeTraceConnect(gwPhy, "PhyRxEnd", MakeCallback(&OnPhyRxEnd));
        // PHY loss traces (different versions use different trace names; connect to both where applicable)
        SafeTraceConnect(gwPhy, "LostPacketBecauseInterference", MakeCallback(&OnPacketInterfered));
        SafeTraceConnect(gwPhy, "InterferedPacket", MakeCallback(&OnPacketInterfered));

        SafeTraceConnect(gwPhy, "LostPacketBecauseUnderSensitivity", MakeCallback(&OnUnderSensitivity));
        SafeTraceConnect(gwPhy, "UnderSensitivity", MakeCallback(&OnUnderSensitivity));

        // PHY trace: packets dropped because GW is transmitting
        SafeTraceConnect(gwPhy, "NoReceptionBecauseTransmitting", MakeCallback(&OnNoReceptionBecauseTransmitting));

        
        // PHY trace: packets dropped due to busy demodulator (capture effect losers)
        SafeTraceConnect(gwPhy, "LostPacketBecauseNoMoreReceivers", MakeCallback(&OnNoMoreDemodulators));

    }
    // =========================================================================
    // 6. INSTALL APPLICATIONS
    // ========================================================================= 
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

    // Force deterministic / synchronized first TX (only applicable to PeriodicSender; FecHelper manages its own timing)
    if (!params.fec)
    {
        for (uint32_t i = 0; i < appContainer.GetN(); ++i)
        {
            Ptr<PeriodicSender> sender = appContainer.Get(i)->GetObject<PeriodicSender>();
            NS_ASSERT_MSG(sender, "Installed app is not PeriodicSender");
            sender->SetInitialDelay(Seconds(0));
        }
    }

    // =========================================================================
    // 7. INSTALL ENERGY MODELS
    // =========================================================================
    // Configure energy source
    basicSourceHelper.Set("BasicEnergySourceInitialEnergyJ", DoubleValue(params.initial_energy_j));
    basicSourceHelper.Set("BasicEnergySupplyVoltageV", DoubleValue(params.supply_voltage_v));

    // Configure radio energy model
    radioEnergyHelper.Set("StandbyCurrentA", DoubleValue(params.idle_current_a));
    radioEnergyHelper.Set("RxCurrentA", DoubleValue(params.rx_current_a));
    radioEnergyHelper.Set("SleepCurrentA", DoubleValue(params.sleep_current_a));

    // Set TX current model - Linear model
    radioEnergyHelper.SetTxCurrentModel("ns3::LinearLoraTxCurrentModel",
                                        "Eta", DoubleValue(params.tx_model_eta),
                                        "Voltage", DoubleValue(params.supply_voltage_v),
                                        "StandbyCurrent", DoubleValue(params.tx_model_standby_a));

    // Install energy source on end devices
    energy::EnergySourceContainer sources = basicSourceHelper.Install(endDevices);

    // Install device energy model
    DeviceEnergyModelContainer deviceModels = 
        radioEnergyHelper.Install(endDevicesNetDevices, sources);

    // =========================================================================
    // 8. CREATE NETWORK SERVER
    // ========================================================================= 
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

    // Connect to Network Server receive trace: confirms which uplinks reach the NS application.
    // This is the authoritative "reached the NS" event (as opposed to GW MAC RX OK).
    Ptr<NetworkServer> nsApp = nullptr;
    for (uint32_t i = 0; i < networkServer->GetNApplications(); ++i)
    {
        Ptr<Application> app = networkServer->GetApplication(i);
        nsApp = app->GetObject<NetworkServer>();
        if (nsApp)
        {
            break;
        }
    }
    NS_ASSERT_MSG(nsApp != nullptr, "NetworkServer application not found on networkServer node");
    SafeTraceConnect(nsApp, "ReceivedUplink", MakeCallback(&OnNetworkServerReceivedUplink));
    SafeTraceConnect(nsApp, "ReceivedPacket", MakeCallback(&OnNetworkServerReceived));

    forHelper.Install(gateways); 
    // After gateway installation
    for (uint32_t i = 0; i < gateways.GetN(); ++i)
    {
        Ptr<Node> gwNode = gateways.Get(i);
        Ptr<LoraNetDevice> loraNetDevice = gwNode->GetDevice(0)->GetObject<LoraNetDevice>();
        Ptr<GatewayLoraPhy> gwPhy = loraNetDevice->GetPhy()->GetObject<GatewayLoraPhy>();
        Ptr<GatewayLorawanMac> gwMac = loraNetDevice->GetMac()->GetObject<GatewayLorawanMac>();
        
        NS_ASSERT_MSG(gwPhy != nullptr, "Gateway PHY is null!");
        NS_ASSERT_MSG(gwMac != nullptr, "Gateway MAC is null!");
        NS_ASSERT_MSG(gwPhy->GetDevice() == loraNetDevice, "PHY not linked to device!");
        NS_ASSERT_MSG(gwMac->GetPhy() == gwPhy, "MAC not linked to PHY!");
    } 
    

    // Initialize RSSI/SNR logging
    // Print topology snapshot before the simulation starts
    PrintRunHeaderPreRun(params, endDevices, gateways);

    InitializeRssiSnrFile(params.rssiSnrFilename); 

    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        auto nd = endDevices.Get(i)->GetDevice(0)->GetObject<LoraNetDevice>();
        NS_LOG_UNCOND("ED[" << i << "] PHY=" << nd->GetPhy()->GetInstanceTypeId().GetName()
                            << " MAC=" << nd->GetMac()->GetInstanceTypeId().GetName());
    }
    for (uint32_t i = 0; i < gateways.GetN(); ++i)
    {
        auto nd = gateways.Get(i)->GetDevice(0)->GetObject<LoraNetDevice>();
        NS_LOG_UNCOND("GW[" << i << "] PHY=" << nd->GetPhy()->GetInstanceTypeId().GetName()
                            << " MAC=" << nd->GetMac()->GetInstanceTypeId().GetName());
    }

    // =========================================================================
    // 9. RUN SIMULATION
    // =========================================================================
    Simulator::Stop(simulationTime + Minutes(10)); 
    Simulator::Run(); 
    // =========================================================================
    // 10. SAVE AND PRINT RESULTS
    // =========================================================================
    LoraPacketTracker& tracker = helper.GetPacketTracker(); 
    // Get packet counts - parse string output
    std::string packetCountsStr = tracker.CountMacPacketsGlobally(Seconds(0), simulationTime);
    
    uint32_t sent = 0;
    uint32_t received = 0;
    ParsePacketTrackerOutput(packetCountsStr, sent, received);

// MAC sent/received accounting:
// - sent is taken from PacketTracker (MAC global)
// - received is taken from GW MAC 'ReceivedPacket' trace (MAC RX OK)
g_counts.mac_sent_total = sent;
uint32_t trackerReceived = received;
received = g_captureWins;
g_counts.mac_received_total = received;

if (trackerReceived != received)
{
    NS_LOG_UNCOND("WARNING: PacketTracker received=" << trackerReceived
                  << " differs from GW MAC ReceivedPacket count=" << received
                  << ". Using GW MAC count for 'received'.");
}

    double plr = (sent > 0) ? (1.0 - (double)received / sent) * 100.0 : 0.0;
    double der = (sent > 0) ? (double)received / sent : 0.0; 

    // ========================= CAPTURE/COLLISION CLASSIFICATION =========================
// We do NOT assume "all losses are capture".
// We classify losses by PHY cause traces, and classify capture losses as:
//   interfered losses that occur in a collision instance where >=1 packet is successfully received (MAC RX OK).
uint64_t drv_capture_losses = 0;
uint64_t drv_collision_losses = 0;

for (const auto& kv : g_lossBuckets)
{
    const LossBucket& b = kv.second;
    if (b.mac_ok > 0 && b.phy_interfered > 0)
    {
        // In a capture instance, some packets are received and some are interfered.
        // Count as capture-loss those interfered packets that coincide with success.
        drv_capture_losses += b.phy_interfered;
}
}

if (g_counts.phy_gw_loss_interfered_total >= drv_capture_losses)
{
    drv_collision_losses = g_counts.phy_gw_loss_interfered_total - drv_capture_losses;
}
else
{
    // Should never happen; keep safe.
    drv_collision_losses = 0;
    drv_capture_losses = g_counts.phy_gw_loss_interfered_total;
}

uint64_t drv_non_capture_losses =
    drv_collision_losses +
    g_counts.phy_gw_loss_under_sensitivity_total +
    g_counts.phy_gw_loss_no_more_receivers_total +
    g_counts.phy_gw_loss_tx_mode_total;

g_counts.drv_capture_loss_total = drv_capture_losses;
g_counts.drv_collision_loss_total = drv_collision_losses;
g_counts.drv_non_capture_loss_total = drv_non_capture_losses;

// Legacy compatibility mapping for CSV/logs
g_macCollisionCounter = static_cast<uint32_t>(drv_collision_losses);
uint32_t captureEffectLosses = static_cast<uint32_t>(drv_capture_losses);

// ========================= CONSISTENCY / INVARIANTS CHECKS =========================
// These checks are meant to catch counter drift / missing trace connections.
// They do NOT abort the simulation; they emit warnings for diagnosis.
{
    // 1) Interference split: interfered_total = capture + collision
    if (g_counts.drv_capture_loss_total + g_counts.drv_collision_loss_total != g_counts.phy_gw_loss_interfered_total)
    {
        NS_LOG_UNCOND("WARNING: Invariant failed: phy_gw_loss_interfered_total ("
                      << g_counts.phy_gw_loss_interfered_total
                      << ") != drv_capture_loss_total ("
                      << g_counts.drv_capture_loss_total
                      << ") + drv_collision_loss_total ("
                      << g_counts.drv_collision_loss_total << ")");
    }

    // 2) NS uplinks cannot exceed GW MAC RX OK in this topology (single GW -> NS via forwarder)
    if (g_counts.ns_ul_rx_ok_total > g_counts.mac_gw_ul_rx_ok_total)
    {
        NS_LOG_UNCOND("WARNING: Invariant failed: ns_ul_rx_ok_total ("
                      << g_counts.ns_ul_rx_ok_total
                      << ") > mac_gw_ul_rx_ok_total ("
                      << g_counts.mac_gw_ul_rx_ok_total << ")");
    }

    // 3) Map sum equals ns total
    uint64_t mapSum = 0;
    for (const auto& kv : g_counts.ns_ul_rx_ok_by_nwkaddr)
    {
        mapSum += kv.second;
    }
    if (mapSum != g_counts.ns_ul_rx_ok_total)
    {
        NS_LOG_UNCOND("WARNING: Invariant failed: sum(ns_ul_rx_ok_by_nwkaddr)="
                      << mapSum << " != ns_ul_rx_ok_total=" << g_counts.ns_ul_rx_ok_total);
    }

    // 4) PHY end accounting (best-effort): only check if a PHY RX-OK trace is connected
    if (g_counts.phy_gw_rx_end_total > 0 && g_counts.phy_gw_rx_ok_total > 0)
    {
        const uint64_t sumOutcomes =
            g_counts.phy_gw_rx_ok_total +
            g_counts.phy_gw_loss_interfered_total +
            g_counts.phy_gw_loss_under_sensitivity_total +
            g_counts.phy_gw_loss_no_more_receivers_total +
            g_counts.phy_gw_loss_tx_mode_total;

        if (g_counts.phy_gw_rx_end_total != sumOutcomes)
        {
            NS_LOG_UNCOND("WARNING: Invariant check (PHY): phy_gw_rx_end_total="
                          << g_counts.phy_gw_rx_end_total
                          << " != (phy_gw_rx_ok_total + sum(phy losses))="
                          << sumOutcomes
                          << ". This may indicate missing trace(s) or additional PHY drop causes.");
        }
    }

    // 5) Capture losses are a subset of interfered losses
    if (g_counts.drv_capture_loss_total > g_counts.phy_gw_loss_interfered_total)
    {
        NS_LOG_UNCOND("WARNING: Invariant failed: drv_capture_loss_total ("
                      << g_counts.drv_capture_loss_total
                      << ") > phy_gw_loss_interfered_total ("
                      << g_counts.phy_gw_loss_interfered_total << ")");
    }
}
// =============================================================================

// =============================================================================// MAC Layer Statistics - CAPTURE EFFECT
    NS_LOG_UNCOND("=== CAPTURE EFFECT STATISTICS ===");
    NS_LOG_UNCOND("PHY loss breakdown:");
    NS_LOG_UNCOND("  phy_gw_loss_interfered_total=" << g_counts.phy_gw_loss_interfered_total);
    NS_LOG_UNCOND("  phy_gw_loss_under_sensitivity_total=" << g_counts.phy_gw_loss_under_sensitivity_total);
    NS_LOG_UNCOND("  phy_gw_loss_no_more_receivers_total=" << g_counts.phy_gw_loss_no_more_receivers_total);
    NS_LOG_UNCOND("  phy_gw_loss_tx_mode_total=" << g_counts.phy_gw_loss_tx_mode_total);
    NS_LOG_UNCOND("Derived:");
    NS_LOG_UNCOND("  drv_capture_loss_total=" << g_counts.drv_capture_loss_total);
    NS_LOG_UNCOND("  drv_collision_loss_total=" << g_counts.drv_collision_loss_total);
    NS_LOG_UNCOND("  drv_non_capture_loss_total=" << g_counts.drv_non_capture_loss_total);

    NS_LOG_UNCOND("Total packets sent: " << sent);
    NS_LOG_UNCOND("MAC RX OK (capture winners): " << g_captureWins);
    NS_LOG_UNCOND("Capture losses (classified): " << captureEffectLosses);
    NS_LOG_UNCOND("PHY interfered losses (total): " << g_macInterferenceCounter);
    NS_LOG_UNCOND("MAC delivery rate: " << der * 100 << "%");
    NS_LOG_UNCOND("MAC loss rate: " << plr << "%");
    // Write a single per-simulation summary CSV with strict layer prefixes (mac_/phy_/ns_/drv_)
    WriteLayeredResultsToCSV(params.outputFile, params, g_counts, plr, der);

    Simulator::Destroy(); 
    // Close RSSI/SNR file
    CloseRssiSnrFile();
    return 0;
}