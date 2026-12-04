// ADRopt demo (scratch/adropt/adropt.cc)
//
// Mirrors scratch/base/base.cc in shape, but:
//   - uses the ADRopt network-controller component on the NS,
//   - optionally swaps the stock PeriodicSender with the inter-packet FEC encoder
//     and installs the FEC decoder on the NS,
//   - supports multiple gateways (ADRopt needs macrodiversity to matter),
//   - writes a CSV with explicit pre-FEC PLR, DER_extr, and DER_err metrics.
//
// CLI (selected):
//   --nDevices=N --nGateways=K --simTime=SEC --distanceBetweenNodes=M
//   --fec=true|false  --fecRedundancy=R  --fecWindow=K
//   --initialSF=7..12 --initialTP=dBm  --outputFile=...

#include "ns3/basic-energy-source-helper.h"
#include "ns3/class-a-end-device-lorawan-mac.h"
#include "ns3/command-line.h"
#include "ns3/config.h"
#include "ns3/config-store-module.h"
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
#include "ns3/lora-tx-current-model.h"
#include "ns3/lora-tag.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/mobility-helper.h"
#include "ns3/network-module.h"
#include "ns3/network-server-helper.h"
#include "ns3/periodic-sender-helper.h"
#include "ns3/point-to-point-helper.h"
#include "ns3/propagation-loss-model.h"
#include "ns3/lorawan-mac-header.h"
#include "ns3/lora-frame-header.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <memory>
#include <set>
#include <sstream>
#include <utility>
#include <vector>
#include <regex>

using namespace ns3;
using namespace lorawan;
using namespace ns3::energy;

NS_LOG_COMPONENT_DEFINE("AdroptDemo");

struct Params
{
    // Timing
    double simTime = 3600.0 * 6;    // 6 h, enough history for ADRopt
    double pktInterval = 300.0;     // 5 min (paper-faithful)
    double firstPkt = 10.0;
    uint32_t pktSize = 15;          // 15 B (paper-faithful)

    // Topology
    uint32_t nDevices = 1;
    uint32_t nGateways = 4;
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
    bool useNakagami = false; // Deprecated compatibility alias.

    // ADR attributes
    bool enableAdr = true;        // when false, NetworkServerHelper installs no ADR component.
    std::string adrType = "ns3::AdrOptComponent";  // or "ns3::AdrComponent" for legacy TTN
    int historyRange = 20;
    double deviceMargin = 15.0;   // SNR margin (dB) for legacy TTN ADR (match FLoRa adrDeviceMargin=15)
    // Auto-select paper-faithful PERmax: 0.3 with FEC, 0.01 without FEC.
    double perMax = -1.0;
    bool optimizeTxPower = false;

    // FEC
    bool fec = true;
    uint32_t fecWindow = 32;
    uint32_t fecRedundancy = 2;
    // Deterministic SOURCE-drop pattern for FEC correctness tests.
    // Format "every:K[:D]"; empty = disabled. See FecEncoderApp::DropPattern.
    std::string fecDropPattern = "";

    // Energy (reuse base defaults; optional CSV output)
    double supplyVoltageV = 3.3;
    double initialEnergyJ = 10000.0;
    double rxCurrentA = 0.0097;
    double idleCurrentA = 0.0001;
    double sleepCurrentA = 0.0000015;
    double txEta = 0.10;
    double txStandbyA = 0.0001;

    std::string outputFile = "adropt_results.csv";
    std::string frameLogFile = "";  // empty = no per-frame log
    std::string derSeriesFile = "";
    // Jurnal al schimbarilor de putere si rata pe dispozitiv; gol = oprit.
    std::string edConfigLogFile = "";  // empty = no delivery time series
    double derSeriesBin = 5000.0;    // latimea intervalului, secunde

    // RNG control for independent replications
    uint32_t rngSeed = 1;
    uint32_t rngRun = 1;

    // Fixed-SNR sweep mode (paper §VI, scenario A1).
    // When set, forces nDevices=1, places ED at origin,
    // computes ED-GW distance from link budget so that mean SNR equals this value.
    double meanSnrDb = NAN;

    // Real-distance co-located mode (scenario for the multi-ED reference-distance
    // study). When set (and meanSnrDb is NaN), all EDs sit at the origin and the
    // GWs ring at this physical distance, using REAL log-distance path loss + fading
    // (no SNR override). distance_m in the CSV reports this value so the analyzer
    // can use distance as the conditioning axis (replacing meanSnrDb).
    double edGwDistanceM = NAN;

    // Log-normal shadowing: std-dev (dB) of a zero-mean normal loss drawn PER
    // FRAME per (ED,GW) link, chained after the log-distance path loss. Matches
    // FLoRa's `normal(0, sigma)` term in LoRaLogNormalShadowing::computePathLoss
    // (per-call draw). 0 = disabled (default).
    double shadowingSigmaDb = 0.0;

    // FROZEN topology mode: path to a spread_topology.csv (see
    // ~/dev/scripturi/ned_topology/gen_spread_topology.py). ED rows give the first
    // nDevices positions (heterogeneous links, random-but-frozen, IDENTICAL to
    // FLoRa's spread_*.ini.inc); GW rows (for_ngw == nGateways) give the GW
    // ring. Empty = disabled. Mutually exclusive with meanSnrDb/edGwDistanceM.
    std::string topologyFile = "";

    // ADRopt adaptive-margin integral gain eta (0 = stock ADRopt). See
    // AdrOptComponent::AdaptiveMarginEta / handoff §9.
    double adrMarginEta = 0.0;

    // TX-power reduction guard ratio (handoff §8 fix A). 1.0 = disabled
    // (stock behaviour); lower = block TP reduction unless measured PER
    // is below ratio*PERmax. Only takes effect with optimizeTxPower=true.
    // Mirrors FLoRa adrOptTxPowerPerRatio.
    double adrTxPowerPerRatio = 1.0;

    // Plasa de siguranta (nicio configuratie nu atinge tinta -> SF12, NbTrans maxim).
    // false = comportamentul vechi: plasa urca si puterea la maxim, iar fara control
    // de putere ADRopt nu o mai coboara. true = puterea curenta ramane (putere
    // constanta, ca in articolul original). Fara efect cu optimizeTxPower=true.
    bool adrFallbackKeepTxPower = false;

    // Pasul de reducere a puterii, in dB. Intra in derivarea D3:
    //   r = 10^(-DTP/10)  -> 0,631 la 2 dB, 0,398 la 4 dB.
    // Expus ca sa poata fi variat din scenariu; pana la 2026-09-15 ramanea
    // la valoarea implicita a atributului si derivarea era nefalsificabila.
    double adrTxPowerStepDbm = 2.0;

    // NbTrans floor threshold (handoff fix B). 1.0 = disabled; when
    // measured PER exceeds this, force minimum NbTrans in the search
    // to 2. Mirrors FLoRa adrOptNbTransFloorPer.
    double adrNbTransFloorPer = 1.0;

    // Cadenta deciziilor ADRopt: o decizie la fiecare adrDecisionPeriod uplink-uri
    // unice (algoritmul 1 din articol decide cand e datorat un downlink, pe ultimele
    // 20 de cadre). 1 = comportamentul vechi: decizie la fiecare oportunitate de
    // raspuns, trimisa doar la schimbare (toate rezultatele de pana la 2026-09-28).
    int adrDecisionPeriod = 20;
    // Cu adrDecisionPeriod > 1: comanda se trimite la fiecare decizie, si nemodificata.
    bool adrAlwaysSendDecision = true;
    // Limita ciclului de functionare in cautarea ADRopt (2026-10-02, extensia noastra, nu e in
    // articol): bugetul de timp in aer pe perioada de uplink, in secunde (ciclul x perioada,
    // 1% x 300 s = 3 s). 0 = oprit (ADRopt neschimbat). Pereche cu FLoRa adrOptDutyCycleBudget.
    double adrDutyCycleBudget = 0.0;
    // Sarcina PHY (octeti) pentru timpul in aer al bugetului: 15 B aplicatie + 13 B LoRaWAN.
    uint32_t adrDutyCyclePayload = 28;
    // Regula de putere cu optimizeTxPower (2026-10-05): true = ca in articol (puterea maxima,
    // redusa numai la SF7 cu o transmisie); false = regula veche (pastreaza puterea curenta).
    // Pereche cu FLoRa adrOptTxPowerPaperRule.
    bool adrTxPowerPaperRule = false;

    // ADR standard (AdrComponent) cu cadenta TTN: o evaluare la fiecare uplink unic,
    // comanda trimisa la schimbare sau la ADRACKReq, identic cu FLoRa adrTtnCadence.
    // false = ns-3 vechi: evaluare la fiecare oportunitate de raspuns, inclusiv la
    // repetitiile NbTrans (toate rezultatele de pana la 2026-09-28).
    bool adrTtnCadence = true;

    // Reproducerea scenariilor FLoRa (2026-10-16, scenariul agricol din Yascaribay et al. 2022).
    // Implicitele lasa rularile de pana acum neschimbate.
    // Traficul: "periodic" (PeriodicSender, esalonat) sau "flora" (SimpleLoRaApp din FLoRa: primul
    // pachet dupa exponential(pktInterval) retras cat e <= 5 s, urmatoarele dupa exponential(pktInterval)
    // retras cat e <= intervalul minim al SF-ului, 100 x durata cadrului din tabela FLoRa).
    std::string traffic = "periodic";
    bool singleChannel = false;     // ED-urile emit numai pe 868,1 MHz (FLoRa are un singur canal)
    bool noDutyCycle = false;       // fara ciclul de functionare la ED (902-928 MHz); traficul FLoRa
                                    // isi pastreaza oricum intervalul minim de 100 x durata
    double gwHeight = 15.0;         // inaltimea GW (FLoRa: pozitii in plan, deci 0)
    bool floraTxPowerTable = false; // tabela de puteri a ED-ului {14, 11, 8, 5, 2} dBm (pasii FLoRa de 3 dB)
    bool floraAdrBackoff = false;   // revenirea ADR din ED ca in FLoRa (SF + 1, fara putere / canale)
    bool floraAdrAverage = false;   // FloraAdrComponent: media SNIR in loc de maxim ("avg")
    uint32_t codingRate = 1;        // 1 = 4/5 ... 4 = 4/8 (FLoRa: CR 4)
    bool autoLdro = true;           // false = fara LDRO, ca formula de durata din FLoRa
    // Bitul ADR al ED-urilor (Garlisi, G10): "auto" = pornit exact cand --enableAdr=true, ca in
    // toate rularile de dinainte de 2026-11-17; "false" = fara ADRACKReq si fara revenire, o
    // alocare statica adevarata (ca FLoRa cu evaluateADRinNode = false); "true" = pornit. Intre
    // 2026-11-17 si 2026-12-04 implicitul era true si pornea bitul si fara ADR la server
    // (verifica_neschimbat.sh: cele 3 rulari faraadr diferite); Garlisi da optiunea in fiecare
    // brat, deci nu a fost atins.
    std::string edAdrBit = "auto";
    // 2026-11-17 (scenariul Garlisi): fisier text cu valoarea fiecarui atribut al fiecarui obiect, plus
    // implicitele si valorile globale (ConfigStore, RawText), scris inainte de pornire; "" = nimic.
    std::string attributeDumpFile = "";
};

// Per-run counters.
struct Counters
{
    uint32_t fecRecovered = 0;
    uint32_t sourceSent = 0;
};

static Counters g_counters;

// Momentele la care FloraTrafficApp a generat cate un pachet (--traffic=flora | poisson), pentru numitorul
// DER-ului din --derSeriesFile: un pachet anulat inainte de radio (ciclul de functionare, un pachet mai nou)
// nu ajunge in logical_sent, dar a fost generat (2026-11-17, scenariul Garlisi, G11).
static std::vector<double> g_generatedTimes;

// Traficul din SimpleLoRaApp (FLoRa 1.0.0 ... 1.3.2 si fork-ul nostru), pentru --traffic=flora: primul
// pachet dupa exponential(medie) retras cat e <= 5 s; fiecare urmator, programat cand pleaca cel curent,
// dupa exponential(medie) retras cat e <= intervalul minim al SF-ului de atunci (tabela FLoRa, 100 x
// durata unui cadru: 7,808 s la SF7 ... 171,2128 s la SF12). --traffic=poisson (2026-11-17, Garlisi et al.
// 2021, ca LoRaSim): acelasi prim pachet, apoi intervale exponential(medie) fara minim; pereche cu FLoRa
// minIntervalPerSF = false.
class FloraTrafficApp : public Application
{
  public:
    static TypeId GetTypeId()
    {
        static TypeId tid = TypeId("FloraTrafficApp")
                                .SetParent<Application>()
                                .SetGroupName("lorawan")
                                .AddConstructor<FloraTrafficApp>();
        return tid;
    }

    void Configure(uint32_t payloadSize, double meanIntervalS, bool minIntervalPerSf)
    {
        m_size = payloadSize;
        m_minPerSf = minIntervalPerSf;
        m_rv = CreateObject<ExponentialRandomVariable>();
        m_rv->SetAttribute("Mean", DoubleValue(meanIntervalS));
    }

  private:
    void StartApplication() override
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(GetNode()->GetDevice(0));
        m_mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        NS_ASSERT_MSG(m_mac && m_rv, "FloraTrafficApp: Configure() not called or no LoRa MAC");
        m_event = Simulator::Schedule(Seconds(Draw(5.0)), &FloraTrafficApp::Send, this);
    }

    void StopApplication() override
    {
        Simulator::Cancel(m_event);
    }

    double Draw(double minS)
    {
        double t;
        do
        {
            t = m_rv->GetValue();
        } while (t <= minS);
        return t;
    }

    void Send()
    {
        g_generatedTimes.push_back(Simulator::Now().GetSeconds());
        m_mac->Send(Create<Packet>(m_size));
        static const double minIntervalS[6] = {7.808, 13.9776, 24.6784, 49.3568, 85.6064, 171.2128};
        const unsigned sf = 12 - m_mac->GetDataRate();
        const double next = m_minPerSf ? Draw(minIntervalS[sf - 7]) : m_rv->GetValue();
        m_event = Simulator::Schedule(Seconds(next), &FloraTrafficApp::Send, this);
    }

    Ptr<EndDeviceLorawanMac> m_mac;
    Ptr<ExponentialRandomVariable> m_rv;
    uint32_t m_size = 10;
    bool m_minPerSf = true;
    EventId m_event;
};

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

// ==========================================================================
// Per-frame logging infrastructure
// ==========================================================================

struct FrameRecord
{
    double timeSec;
    uint32_t deviceId;
    uint8_t sf;
    double txPowerDbm;
    // outcome per gateway: gwNodeId -> {RECEIVED, INTERFERED, ...}
    std::map<int, int> gwOutcomes;
    bool receivedByAny = false;
};

// Map: packet UID -> FrameRecord
static std::map<uint32_t, FrameRecord> g_frameLog;
// Map: nodeId -> MAC pointer (for TX power lookup, also per-node CSV emission)
static std::map<uint32_t, Ptr<EndDeviceLorawanMac>> g_edMacs;
// Per-ED counters for FLoRa-parity per-node scalar CSV.
// - sentPackets: total ED-side application packets emitted (StartSending fires)
// - receivedADRCommands: successful LinkAdrReq → ED (proxied by DataRate trace,
//   which fires on every SF change caused by OnLinkAdrReq). Under downlink
//   starvation, commands the ED never received don't fire and are correctly
//   excluded — matching FLoRa's receivedADRCommands semantics.
static std::map<uint32_t, uint32_t> g_edSentPackets;
static std::map<uint32_t, uint32_t> g_edReceivedAdrCommands;

// LOGICAL delivery tracking (FLoRa LoRa_NS_DER parity for no-FEC runs).
// A logical packet is identified by (deviceAddress, FCnt) — physical NbTrans
// repetitions share the FCnt and dedup here. derExtrRaw (physical received /
// physical sent) UNDERSTATES logical delivery whenever NbTrans > 1; these sets
// give the true unique-payload extraction rate.
static std::map<std::pair<uint32_t, uint16_t>, double> g_logicalSent;
static std::set<std::pair<uint32_t, uint16_t>> g_logicalRecv;

// Energia pe dispozitiv, in J. Numarul de cadre nu vede puterea de emisie, deci
// controlul de putere nu poate fi evaluat pe cost fara aceste valori.
//  - total: modelul de energie al ns-3 (LoraRadioEnergyModel), toate starile
//    radio insumate: TX, RX, asteptare, somn. Nu include intervalul de dupa
//    ultima schimbare de stare (somn, ~1,5 uA), neglijabil.
//  - tx:    numai intervalele de emisie, contorizate de TxEnergyListener.
static std::map<uint32_t, double> g_edEnergyTotalJ;

// Curentul de emisie din tabelul FLoRa (simulations/energyConsumptionParameters.xml,
// txSupplyCurrent, mA, 2..14 dBm), ca energia de emisie din ns-3 sa se compare direct cu
// FLoRa (2026-10-05). Puterile din afara tabelului se limiteaza la capete.
static double
FloraTxCurrentA(double txPowerDbm)
{
    static const double mA[13] = {24, 24, 24, 25, 25, 25, 25, 26, 31, 32, 34, 35, 44};
    int k = static_cast<int>(std::lround(txPowerDbm)) - 2;
    k = std::max(0, std::min(12, k));
    return mA[k] / 1000.0;
}

// Energia de emisie pe intervalele TX reale ale PHY-ului: NotifyTxStart deschide
// intervalul, orice alta stare il inchide (dupa emisie PHY-ul trece in STANDBY).
// Curentul vine din acelasi LinearLoraTxCurrentModel, cu aceiasi parametri, ca
// modelul de energie, deci valoarea este exact partea de emisie din total.
// In paralel, aceleasi intervale cu curentul din tabelul FLoRa (energyTxFloraJ), exact
// pe fiecare emisie, si cand puterea se schimba in timpul rularii.
// Nu consuma numere aleatoare: rezultatele de livrare raman identice.
class TxEnergyListener : public EndDeviceLoraPhyListener
{
  public:
    TxEnergyListener(Ptr<LoraTxCurrentModel> model, double voltageV)
        : m_model(model),
          m_voltageV(voltageV)
    {
    }

    void NotifyTxStart(double txPowerDbm) override
    {
        Close();
        m_inTx = true;
        m_start = Simulator::Now();
        m_currentA = m_model->CalcTxCurrent(txPowerDbm);
        m_floraCurrentA = FloraTxCurrentA(txPowerDbm);
    }

    void NotifyRxStart() override
    {
        Close();
    }

    void NotifySleep() override
    {
        Close();
    }

    void NotifyStandby() override
    {
        Close();
    }

    double GetEnergyJ()
    {
        Close();
        return m_energyJ;
    }

    double GetEnergyFloraJ()
    {
        Close();
        return m_energyFloraJ;
    }

  private:
    void Close()
    {
        if (m_inTx)
        {
            const double dt = (Simulator::Now() - m_start).GetSeconds();
            m_energyJ += dt * m_currentA * m_voltageV;
            m_energyFloraJ += dt * m_floraCurrentA * m_voltageV;
            m_inTx = false;
        }
    }

    Ptr<LoraTxCurrentModel> m_model;
    double m_voltageV;
    bool m_inTx = false;
    Time m_start;
    double m_currentA = 0.0;
    double m_energyJ = 0.0;
    double m_floraCurrentA = 0.0;
    double m_energyFloraJ = 0.0;
};

// nodeId -> listener. PHY-ul pastreaza doar un pointer brut, deci obiectele
// trebuie sa traiasca pana la sfarsitul programului.
static std::map<uint32_t, std::unique_ptr<TxEnergyListener>> g_edTxEnergy;

static double
EdTxEnergyJ(uint32_t sysId)
{
    auto it = g_edTxEnergy.find(sysId);
    return (it != g_edTxEnergy.end()) ? it->second->GetEnergyJ() : 0.0;
}

static double
EdTxEnergyFloraJ(uint32_t sysId)
{
    auto it = g_edTxEnergy.find(sysId);
    return (it != g_edTxEnergy.end()) ? it->second->GetEnergyFloraJ() : 0.0;
}

static double
EdTotalEnergyJ(uint32_t sysId)
{
    auto it = g_edEnergyTotalJ.find(sysId);
    return (it != g_edEnergyTotalJ.end()) ? it->second : 0.0;
}

// Jurnalul de configuratie (--edConfigLogFile). Puterea de emisie a unui dispozitiv
// se schimba pe trei cai: initializarea (inainte de conectarea trace-urilor, deci
// nu apare), comanda LinkAdrReq de la server si mecanismul ADR de siguranta din
// dispozitiv (ExecuteADRBackoff: dupa 64 + 32 de emisii fara niciun downlink urca
// puterea la 14 dBm, apoi coboara rata). Trace-ul comenzii se declanseaza la
// inceputul OnLinkAdrReq, inainte ca valorile sa fie aplicate si in acelasi moment
// de simulare, deci o schimbare la momentul ultimei comenzi vine din comanda, iar
// oricare alta vine din dispozitiv. Nu consuma numere aleatoare.
struct EdConfigEvent
{
    double timeS;
    uint32_t nodeId;
    const char* what;   // "tp", "dr", "cmd"
    const char* source; // "cmd" sau "device" (pentru tp/dr); "-" pentru cmd
    double from;
    double to;
    double extra; // pentru cmd: NbTrans cerut
};

static bool g_edConfigLogOn = false;
static std::vector<EdConfigEvent> g_edConfigLog;
static std::map<uint32_t, Time> g_edLastCmdTime;

static const char*
EdChangeSource(uint32_t sysId)
{
    auto it = g_edLastCmdTime.find(sysId);
    return (it != g_edLastCmdTime.end() && it->second == Simulator::Now()) ? "cmd" : "device";
}

static void
EdTxPowerTrace(uint32_t sysId, double oldDbm, double newDbm)
{
    g_edConfigLog.push_back({Simulator::Now().GetSeconds(), sysId, "tp", EdChangeSource(sysId),
                             oldDbm, newDbm, 0.0});
}

static void
EdDataRateTrace(uint32_t sysId, uint8_t oldDr, uint8_t newDr)
{
    g_edConfigLog.push_back({Simulator::Now().GetSeconds(), sysId, "dr", EdChangeSource(sysId),
                             static_cast<double>(oldDr), static_cast<double>(newDr), 0.0});
}

static void
WriteEdConfigLog(const std::string& path)
{
    std::ofstream out(path);
    if (!out)
    {
        NS_LOG_WARN("cannot write " << path);
        return;
    }
    // cmd: from = DataRate cerut, to = indexul de putere cerut (0 = maxim), extra = NbTrans.
    out << "time_s,nodeId,what,source,from,to,extra\n" << std::setprecision(12);
    for (const auto& e : g_edConfigLog)
    {
        out << e.timeS << "," << e.nodeId << "," << e.what << "," << e.source << "," << e.from
            << "," << e.to << "," << e.extra << "\n";
    }
}

// Peel MAC + frame headers off a copy of an uplink packet to identify the
// logical (address, FCnt) pair. Returns false for non-uplink frames: with
// nGateways >= 2 a gateway's RX1 downlink (sent on the uplink channel) is
// overheard by OTHER gateways' receivers and lands in the same ReceivedPacket
// trace — parsing its MAC-command payload as an uplink frame header walks off
// the buffer (segfault seen at gw>=2, 2026-07-20).
static bool
ExtractAddrFcnt(Ptr<const Packet> packet, uint32_t& addr, uint16_t& fcnt)
{
    Ptr<Packet> copy = packet->Copy();
    if (copy->GetSize() < 12)
    {
        return false;
    }
    LorawanMacHeader mHdr;
    copy->RemoveHeader(mHdr);
    if (!mHdr.IsUplink())
    {
        return false;
    }
    LoraFrameHeader fHdr;
    fHdr.SetAsUplink();
    copy->RemoveHeader(fHdr);
    addr = fHdr.GetAddress().Get();
    fcnt = fHdr.GetFCnt();
    return true;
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
    // Get TX power from the device MAC
    auto macIt = g_edMacs.find(systemId);
    rec.txPowerDbm = (macIt != g_edMacs.end()) ? macIt->second->GetTransmissionPowerDbm() : 14.0;
    g_frameLog[packet->GetUid()] = rec;
}

// Per-ED counter callbacks (always on, populated at ED init).
static void
EdSentPacketCallback(uint32_t systemId, Ptr<const Packet> packet, uint32_t /*sysId2*/)
{
    g_edSentPackets[systemId] += 1;
    uint32_t addr;
    uint16_t fcnt;
    if (ExtractAddrFcnt(packet, addr, fcnt))
    {
        g_logicalSent.emplace(std::make_pair(addr, fcnt),
                              Simulator::Now().GetSeconds());
    }
}

// GW-side logical reception counter (always on): dedups by (address, FCnt).
static void
GwLogicalRxCallback(Ptr<const Packet> packet, uint32_t /*gwId*/)
{
    uint32_t addr;
    uint16_t fcnt;
    if (ExtractAddrFcnt(packet, addr, fcnt))
    {
        g_logicalRecv.insert({addr, fcnt});
    }
}

// Cauza pierderii fiecarei transmisii la poarta (mereu activ): 0 receptionata,
// 1 interferenta, 2 niciun demodulator liber, 3 sub sensibilitate, 4 poarta emitea.
// Contoare, nu inregistrari: repetitiile NbTrans pastreaza UID-ul pachetului, deci
// jurnalul pe cadru (cheiat pe UID) retine doar ultima transmisie a fiecarui pachet.
// Fiecare transmisie declanseaza exact unul dintre cele cinci evenimente la fiecare
// poarta, deci suma lor este mac_sent * nGateways. Nu consuma numere aleatoare.
static uint64_t g_gwOutcome[5] = {0, 0, 0, 0, 0};

static void
GwOutcomeCallback(int kind, Ptr<const Packet> /*packet*/, uint32_t /*gwId*/)
{
    g_gwOutcome[kind] += 1;
}

static void
EdLinkAdrReqReceivedCallback(uint32_t systemId,
                             uint8_t dataRate, uint8_t txPower,
                             uint16_t /*chMask*/, uint8_t /*chMaskCntl*/,
                             uint8_t nbTrans)
{
    g_edReceivedAdrCommands[systemId] += 1;
    if (g_edConfigLogOn)
    {
        g_edLastCmdTime[systemId] = Simulator::Now();
        g_edConfigLog.push_back({Simulator::Now().GetSeconds(), systemId, "cmd", "-",
                                 static_cast<double>(dataRate), static_cast<double>(txPower),
                                 static_cast<double>(nbTrans)});
    }
}

static void
FrameLogRxCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
    {
        it->second.gwOutcomes[gwId] = 0; // RECEIVED
        it->second.receivedByAny = true;
    }
}

static void
FrameLogInterferenceCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
    {
        it->second.gwOutcomes[gwId] = 1; // INTERFERED
    }
}

static void
FrameLogNoReceiversCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
    {
        it->second.gwOutcomes[gwId] = 2; // NO_MORE_RECEIVERS
    }
}

static void
FrameLogUnderSensCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
    {
        it->second.gwOutcomes[gwId] = 3; // UNDER_SENSITIVITY
    }
}

static void
FrameLogLostTxCallback(Ptr<const Packet> packet, uint32_t gwId)
{
    auto it = g_frameLog.find(packet->GetUid());
    if (it != g_frameLog.end())
    {
        it->second.gwOutcomes[gwId] = 4; // LOST_BECAUSE_TX
    }
}

static void
WriteFrameLog(const std::string& path)
{
    std::ofstream out(path);
    if (!out)
    {
        return;
    }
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
    {
        nums.push_back(static_cast<uint32_t>(std::stod((*it)[1].str())));
    }
    if (nums.size() >= 2)
    {
        sent = nums[0];
        received = nums[1];
    }
}

// Livrarea logica pe intervale de timp, grupata dupa momentul PRIMEI emisii a
// fiecarui pachet. Coloana `der_bin` este livrarea pachetelor nascute in acel
// interval; `der_cum` este cumulatul de la inceput, adica exact marimea
// raportata de campanii. Divergenta dintre ele este tranzitoriul de convergenta.
static void
WriteDerSeries(const std::string& path, double simTime, double bin)
{
    if (bin <= 0.0)
    {
        return;
    }
    const size_t nbins = static_cast<size_t>(std::ceil(simTime / bin));
    std::vector<uint32_t> sentBin(nbins, 0), recvBin(nbins, 0);
    for (const auto& kv : g_logicalSent)
    {
        const size_t b = std::min(nbins - 1, static_cast<size_t>(kv.second / bin));
        sentBin[b] += 1;
        if (g_logicalRecv.count(kv.first))
        {
            recvBin[b] += 1;
        }
    }
    // 2026-11-17 (G11): pachetele generate de FloraTrafficApp in interval, dupa momentul generarii; 0 cu
    // --traffic=periodic. der_generated_bin = primite (dupa prima emisie) / generate, numitorul din FLoRa.
    std::vector<uint32_t> genBin(nbins, 0);
    for (double t : g_generatedTimes)
    {
        genBin[std::min(nbins - 1, static_cast<size_t>(t / bin))] += 1;
    }
    std::ofstream out(path);
    if (!out)
    {
        NS_LOG_WARN("cannot write " << path);
        return;
    }
    out << "bin_start_s,bin_end_s,logical_sent,logical_recv,der_bin,der_cum,generated,der_generated_bin\n";
    uint32_t cs = 0, cr = 0;
    for (size_t b = 0; b < nbins; ++b)
    {
        cs += sentBin[b];
        cr += recvBin[b];
        out << (b * bin) << "," << std::min(simTime, (b + 1) * bin) << ","
            << sentBin[b] << "," << recvBin[b] << ","
            << (sentBin[b] ? static_cast<double>(recvBin[b]) / sentBin[b] : 0.0) << ","
            << (cs ? static_cast<double>(cr) / cs : 0.0) << "," << genBin[b] << ","
            << (genBin[b] ? static_cast<double>(recvBin[b]) / genBin[b] : 0.0) << "\n";
    }
}

// Per-ED scalar CSV: FLoRa .sca parity. One row per ED with position, final
// (SF, TP, NbTrans, CR), receivedADRCommands, sentPackets. Output path is
// derived from --outputFile: `<name>.csv` → `<name>_nodes.csv`.
static void
WritePerNodeCsv(const Params& p, const NodeContainer& endDevices)
{
    std::string path = p.outputFile;
    auto dot = path.rfind('.');
    if (dot != std::string::npos)
        path = path.substr(0, dot) + "_nodes.csv";
    else
        path += "_nodes.csv";

    std::ofstream out(path);
    if (!out) return;
    out << "nodeId,x_m,y_m,dist_m,finalSF,finalTP_dBm,finalNbTrans,finalCR,"
           "receivedADRCommands,sentPackets,energyTotalJ,energyTxJ,energyTxFloraJ\n";
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<Node> node = endDevices.Get(i);
        uint32_t sysId = node->GetId();
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(node->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        Vector pos = node->GetObject<MobilityModel>()->GetPosition();
        double dist = std::hypot(pos.x, pos.y);
        uint8_t dr = mac->GetDataRate();
        uint8_t sf = 12 - dr; // EU868: DR0=SF12 … DR5=SF7
        double txp = mac->GetTransmissionPowerDbm();
        uint8_t nbTrans = mac->GetMaxNumberOfTransmissions();
        // FLoRa reports finalCR as CR index (1..4). ns-3 doesn't adapt CR
        // per-ED, so we report the scenario-wide CR (=1) for parity.
        out << sysId << "," << pos.x << "," << pos.y << "," << dist << ","
            << unsigned(sf) << "," << txp << "," << unsigned(nbTrans) << ","
            << 1 << ","
            << g_edReceivedAdrCommands[sysId] << ","
            << g_edSentPackets[sysId] << ","
            << EdTotalEnergyJ(sysId) << "," << EdTxEnergyJ(sysId) << ","
            << EdTxEnergyFloraJ(sysId) << "\n";
    }
}

static void
WriteCsv(const Params& p,
         const std::string& fadingModel,
         uint32_t sent,
         uint32_t received,
         double plr,
         double derExtr,
         double derErr,
         const NodeContainer& endDevices)
{
    // End-of-run mean final SF / NbTrans across EDs, read straight from each
    // ED's MAC (same source as WritePerNodeCsv). For the SNR sweep (1 ED) this
    // is exactly that device's final config; it feeds the analyzer's ToA-
    // overhead figure (paper Fig. 4), giving ns-3 the finalSF/finalNbTrans the
    // FLoRa aggregate CSV already carried. NB: end-of-run scalars can overstate
    // ToA vs a per-frame reconstruction (handoff §7 caveat 2) — same in both sims.
    double sumSf = 0.0, sumNb = 0.0;
    uint32_t nEd = endDevices.GetN();
    for (uint32_t i = 0; i < nEd; ++i)
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        sumSf += 12.0 - mac->GetDataRate();            // EU868: DR0=SF12 … DR5=SF7
        sumNb += mac->GetMaxNumberOfTransmissions();
    }
    // Energia insumata pe toate dispozitivele (nu medie pe dispozitiv).
    double energyAllJ = 0.0, energyTxAllJ = 0.0;
    for (uint32_t i = 0; i < nEd; ++i)
    {
        const uint32_t sysId = endDevices.Get(i)->GetId();
        energyAllJ += EdTotalEnergyJ(sysId);
        energyTxAllJ += EdTxEnergyJ(sysId);
    }
    double meanFinalSf = nEd ? sumSf / nEd : std::nan("");
    double meanFinalNbTrans = nEd ? sumNb / nEd : std::nan("");

    const bool exists = std::ifstream(p.outputFile).good();
    std::ofstream out(p.outputFile, std::ios::app);
    if (!out)
    {
        return;
    }
    if (!exists)
    {
        out << "nDevices,nGateways,distance_m,initialSF,initialTP,simTime_s,fadingModel,"
               "rayleighDopplerHz,rayleighOscillators,adrType,fec,fecRedundancy,fecWindow,"
               "fecDropPattern,perMax,"
               "historyRange,meanSnrDb,mac_sent,mac_received,plr,der_extr,der_err,fec_recovered,"
               "source_sent,shadowingSigmaDb,finalSF,finalNbTrans,"
               "logical_sent,logical_recv,energy_all_eds_J,energy_tx_all_eds_J,"
               "gw_received,gw_interfered,gw_no_more_rx,gw_under_sens,gw_lost_tx,"
               "adrDecisionPeriod,adrAlwaysSendDecision,adrTtnCadence,"
               "pathLossExponent,refDistance_m,refLoss_dB,adrDutyCycleBudget_s,"
               "adrTxPowerPaperRule\n";
    }
    out << p.nDevices << "," << p.nGateways << "," << p.distanceBetweenNodes << ","
        << p.initialSF << "," << p.initialTP << "," << p.simTime << "," << fadingModel << ","
        << p.rayleighDopplerHz << "," << p.rayleighOscillators << ","
        << p.adrType << ","
        << (p.fec ? "true" : "false") << "," << p.fecRedundancy << "," << p.fecWindow << ","
        << p.fecDropPattern << ","
        << p.perMax << "," << p.historyRange << ",";
    if (std::isnan(p.meanSnrDb))
        out << ",";
    else
        out << p.meanSnrDb << ",";
    out << sent << "," << received << "," << plr
        << "," << derExtr << "," << derErr << "," << g_counters.fecRecovered
        << "," << g_counters.sourceSent << "," << p.shadowingSigmaDb
        << "," << meanFinalSf << "," << meanFinalNbTrans
        << "," << g_logicalSent.size() << "," << g_logicalRecv.size()
        << "," << energyAllJ << "," << energyTxAllJ;
    for (int k = 0; k < 5; ++k)
    {
        out << "," << g_gwOutcome[k];
    }
    out << "," << p.adrDecisionPeriod << "," << (p.adrAlwaysSendDecision ? 1 : 0) << ","
        << (p.adrTtnCadence ? 1 : 0);
    out << "," << p.pathLossExponent << "," << p.refDistance << "," << p.refLoss;
    out << "," << p.adrDutyCycleBudget;
    out << "," << (p.adrTxPowerPaperRule ? 1 : 0);
    out << "\n";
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
    // 2026-10-01: atenuarea FLoRa din scenariile cu topologie (LoRaLogNormalShadowing) este
    // gamma = 2,08 cu 103,139 dB la 100 m; implicitele de aici (3,76; 7,7 dB la 1 m) raman
    // neschimbate ca rularile vechi sa se reproduca. Aliniere: --pathLossExponent=2.08
    // --refDistance=100 --refLoss=103.139
    cmd.AddValue("refDistance", "Log-distance reference distance d0 (m)", p.refDistance);
    cmd.AddValue("refLoss", "Log-distance loss at the reference distance (dB)", p.refLoss);
    cmd.AddValue("fadingModel",
                 "Small-scale fading model: rayleigh | nakagami | none",
                 p.fadingModel);
    cmd.AddValue("rayleighDopplerHz",
                 "Doppler frequency (Hz) for the Jakes rayleigh model",
                 p.rayleighDopplerHz);
    cmd.AddValue("rayleighOscillators",
                 "Number of oscillators for the Jakes rayleigh model",
                 p.rayleighOscillators);
    cmd.AddValue("useNakagami",
                 "Deprecated: override fadingModel=rayleigh with nakagami",
                 p.useNakagami);
    cmd.AddValue("enableAdr",
                 "When false, do not install any ADR component on the NS. Default true.",
                 p.enableAdr);
    cmd.AddValue("adrType",
                 "ADR component type: ns3::AdrOptComponent (default) or ns3::AdrComponent (legacy TTN)",
                 p.adrType);
    cmd.AddValue("historyRange", "ADRopt channel history length", p.historyRange);
    cmd.AddValue("deviceMargin", "ADR device margin in dB for legacy TTN (0=off)", p.deviceMargin);
    cmd.AddValue("perMax",
                 "ADRopt target PER upper bound; <=0 auto-selects 0.3 with FEC and 0.01 "
                 "without FEC",
                 p.perMax);
    cmd.AddValue("optimizeTxPower",
                 "Enable the non-paper TxPower-search extension in AdrOptComponent",
                 p.optimizeTxPower);
    cmd.AddValue("fec", "Enable inter-packet FEC layer", p.fec);
    cmd.AddValue("fecRedundancy", "1 CODED frame per (R-1) SOURCE frames", p.fecRedundancy);
    cmd.AddValue("fecWindow", "FEC sliding-window size K (paper: 128)", p.fecWindow);
    cmd.AddValue("fecDropPattern",
                 "Deterministic SOURCE-drop pattern for FEC correctness tests. "
                 "Format \"every:K[:D]\" drops SOURCE seq iff (seq % K) < D. "
                 "Empty (default) = no drops. CODED frames are never gated.",
                 p.fecDropPattern);
    cmd.AddValue("outputFile", "Output CSV path", p.outputFile);
    cmd.AddValue("frameLogFile", "Per-frame log CSV path (empty=disabled)", p.frameLogFile);
    cmd.AddValue("derSeriesFile",
                 "Delivery-vs-time CSV path (empty=disabled). Separates the ADR "
                 "convergence transient from steady state, which a single cumulative "
                 "figure confounds.",
                 p.derSeriesFile);
    cmd.AddValue("derSeriesBin", "Bin width for --derSeriesFile, seconds", p.derSeriesBin);
    cmd.AddValue("edConfigLogFile",
                 "CSV cu fiecare schimbare de putere/rata pe dispozitiv si sursa ei "
                 "(comanda LinkAdrReq sau mecanismul ADR din dispozitiv); gol = oprit",
                 p.edConfigLogFile);
    cmd.AddValue("meanSnrDb",
                 "Fixed-SNR mode (paper §VI): set mean SNR (dB) to all GWs. Places "
                 "all EDs co-located at origin (so every ED sees the same mean SNR "
                 "to each GW); GWs ring at the link-budget distance. NaN = disabled.",
                 p.meanSnrDb);
    cmd.AddValue("edGwDistanceM",
                 "Real-distance co-located mode: place all EDs at the origin and "
                 "the GWs on a ring at this distance (m) using real path loss "
                 "(no SNR override). NaN = disabled.",
                 p.edGwDistanceM);
    cmd.AddValue("shadowingSigmaDb",
                 "Log-normal shadowing std-dev in dB (zero-mean normal loss drawn "
                 "per frame per link, like FLoRa's sigma). 0 = disabled.",
                 p.shadowingSigmaDb);
    cmd.AddValue("topologyFile",
                 "Frozen topology CSV (spread_topology.csv): ED rows place the "
                 "first nDevices, GW rows (for_ngw==nGateways) place the GWs. "
                 "Identical positions to FLoRa. Empty = disabled.",
                 p.topologyFile);
    cmd.AddValue("adrMarginEta",
                 "ADRopt adaptive-margin integral gain eta (dB per unit PER "
                 "error): margin += eta*(PERcurrent-PERmax), clamp [0,12] dB, "
                 "subtracted from snrHat. 0 = stock ADRopt.",
                 p.adrMarginEta);
    cmd.AddValue("adrTxPowerStepDbm",
                 "TX-power reduction step in dB. Enters D3: r = 10^(-step/10), "
                 "so 2 dB predicts r = 0.631 and 4 dB predicts r = 0.398. Only "
                 "meaningful with optimizeTxPower=true.",
                 p.adrTxPowerStepDbm);
    cmd.AddValue("adrFallbackKeepTxPower",
                 "ADRopt fallback (no config meets the PER target) keeps the current TX "
                 "power instead of raising it to max, when optimizeTxPower=false. "
                 "false = previous behaviour.",
                 p.adrFallbackKeepTxPower);
    cmd.AddValue("adrTxPowerPerRatio",
                 "TX-power reduction guard ratio (handoff §8 fix A): when "
                 "ADRopt picks (SF7,NbTrans=1) and would reduce TP, only "
                 "allow it if measured PER < ratio*PERmax. 1.0 = disabled "
                 "(stock behaviour). Only takes effect with "
                 "--optimizeTxPower=true.",
                 p.adrTxPowerPerRatio);
    cmd.AddValue("adrNbTransFloorPer",
                 "NbTrans>=2 floor threshold (handoff fix B): raise "
                 "minimum NbTrans in the (SF, NbTrans) search space to 2 "
                 "when the ED's measured PER exceeds this. 1.0 = disabled.",
                 p.adrNbTransFloorPer);
    cmd.AddValue("adrDecisionPeriod",
                 "ADRopt decides once every this many unique uplinks (20 = one decision "
                 "per history window, as in the paper). 1 = legacy: decide at every reply "
                 "opportunity and send only on change (results up to 2026-09-28).",
                 p.adrDecisionPeriod);
    cmd.AddValue("adrAlwaysSendDecision",
                 "With adrDecisionPeriod > 1, send the LinkAdrReq at every decision, even "
                 "when unchanged. false = send only on change.",
                 p.adrAlwaysSendDecision);
    cmd.AddValue("adrDutyCycleBudget",
                 "ADRopt duty-cycle-feasible search (our extension): airtime budget per uplink "
                 "period in seconds (duty cycle x period, 1% x 300 s = 3 s). Only (SF, NbTrans) "
                 "with ToA * NbTrans <= budget are considered; the fallback is the lowest-PER "
                 "configuration within the budget. 0 = off (stock ADRopt).",
                 p.adrDutyCycleBudget);
    cmd.AddValue("adrDutyCyclePayload",
                 "PHY payload in bytes for the duty-cycle budget's ToA (15 B app + 13 B LoRaWAN).",
                 p.adrDutyCyclePayload);
    cmd.AddValue("adrTxPowerPaperRule",
                 "With optimizeTxPower=true: true = the paper's rule (maximum power for every "
                 "configuration except SF7 with NbTrans=1, where the lowest feasible power is "
                 "used); false = previous rule (hold the current power unless SF7, NbTrans=1).",
                 p.adrTxPowerPaperRule);
    cmd.AddValue("adrTtnCadence",
                 "Standard ADR (AdrComponent): evaluate once per unique uplink and send on "
                 "change or ADRACKReq, as TTN and FLoRa adrTtnCadence. false = legacy ns-3 "
                 "(every reply opportunity, results up to 2026-09-28).",
                 p.adrTtnCadence);
    cmd.AddValue("traffic",
                 "periodic (PeriodicSender, staggered) | flora (FLoRa SimpleLoRaApp: exponential "
                 "pktInterval, redrawn below 5 s for the first packet and below the SF's minimum "
                 "interval, 100 x FLoRa's frame duration, for the others) | poisson (the same first "
                 "packet, then exponential pktInterval with no minimum, as LoRaSim and Garlisi et al. "
                 "2021; FLoRa minIntervalPerSF = false)",
                 p.traffic);
    cmd.AddValue("singleChannel", "EDs transmit on 868.1 MHz only (FLoRa has one channel)",
                 p.singleChannel);
    cmd.AddValue("noDutyCycle",
                 "No regulatory duty cycle at the EDs (e.g. 902-928 MHz); --traffic=flora keeps "
                 "FLoRa's minimum interval",
                 p.noDutyCycle);
    cmd.AddValue("gwHeight", "GW antenna height in m (FLoRa positions are planar: 0)", p.gwHeight);
    cmd.AddValue("floraTxPowerTable",
                 "ED power table {14, 11, 8, 5, 2} dBm, FLoRa's 3 dB steps (needed by "
                 "ns3::FloraAdrComponent)",
                 p.floraTxPowerTable);
    cmd.AddValue("floraAdrBackoff",
                 "ED ADR backoff as FLoRa: ADRACKReq on one uplink after 64 without a downlink, "
                 "SF + 1 after 96, no power or channel change",
                 p.floraAdrBackoff);
    cmd.AddValue("floraAdrAverage",
                 "ns3::FloraAdrComponent: average of the SNIR list instead of its maximum (FLoRa \"avg\")",
                 p.floraAdrAverage);
    cmd.AddValue("codingRate", "ED coding rate: 1 = 4/5 ... 4 = 4/8 (FLoRa: 4)", p.codingRate);
    cmd.AddValue("autoLdro",
                 "Low data rate optimization at SF11/12 (LoRaWAN); false = never, as FLoRa's airtime",
                 p.autoLdro);
    cmd.AddValue("edAdrBit",
                 "ED ADR bit (EndDeviceLorawanMac::ADR): auto, true or false. auto = on exactly "
                 "when --enableAdr=true (every run before 2026-11-17 and since 2026-12-04). "
                 "false = the EDs never send ADRACKReq and never back off: a truly static "
                 "allocation without ADR, as FLoRa with evaluateADRinNode = false",
                 p.edAdrBit);
    cmd.AddValue("attributeDumpFile",
                 "Write every attribute value of every object, every default and every global value "
                 "(ConfigStore, RawText) to this file before the run; empty = none. Read-only.",
                 p.attributeDumpFile);
    cmd.AddValue("rngSeed", "Global RNG seed (for independent replications)", p.rngSeed);
    cmd.AddValue("rngRun", "RNG run number (alternative to rngSeed for replications)", p.rngRun);
    cmd.Parse(argc, argv);

    LogComponentEnable("AdroptDemo", LOG_LEVEL_INFO);
    // LogComponentEnable("AdrOptComponent", LOG_LEVEL_DEBUG);
    // LogComponentEnable("FecDecoderComponent", LOG_LEVEL_DEBUG);

    // ---- Fixed-SNR mode (paper §VI / scenario A1) ----
    const bool fixedSnrMode = !std::isnan(p.meanSnrDb);
    double snrDistance = 0.0; // ED-GW distance when fixedSnrMode
    if (fixedSnrMode)
    {
        // Multi-ED allowed: all EDs are co-located at origin (below), so nDevices
        // is NOT forced to 1 — every ED simply shares the same mean SNR.
        // Noise floor derived from SF12 sensitivity and paper's SNR_floor:
        //   noise_floor = sensitivity[SF12] - SNR_floor[SF12]
        //               = -137 - (-20) = -117 dBm
        const double noiseFloorDbm = -117.0;
        const double desiredRxPowerDbm = noiseFloorDbm + p.meanSnrDb;
        const double pathLossDb = static_cast<double>(p.initialTP) - desiredRxPowerDbm;
        // LogDistance: PL = PL(d0) + 10*gamma*log10(d/d0)
        const double logDist =
            (pathLossDb - p.refLoss) / (10.0 * p.pathLossExponent);
        snrDistance = p.refDistance * std::pow(10.0, logDist);
        NS_LOG_INFO("Fixed-SNR mode: meanSnrDb=" << p.meanSnrDb
                    << " → distance=" << snrDistance << " m"
                    << " (noise floor " << noiseFloorDbm << " dBm)");
    }

    // ---- Real-distance co-located mode (multi-ED reference-distance study) ----
    const bool fixedDistMode = !std::isnan(p.edGwDistanceM) && !fixedSnrMode;
    if (fixedDistMode)
    {
        // Report the ED-GW distance as distance_m so the analyzer conditions on
        // it (the GW radius below uses edGwDistanceM, not half this value).
        p.distanceBetweenNodes = p.edGwDistanceM;
        NS_LOG_INFO("Real-distance mode: edGwDistanceM=" << p.edGwDistanceM << " m");
    }

    // ---- Frozen-topology mode (heterogeneous spread study) ----
    // CSV columns: kind,for_ngw,index,x_m,y_m,z_m (see gen_spread_topology.py), optionally followed by
    // sf,tp_dBm on ED rows: the initial SF / power of each ED (a FLoRa field exported from its .sca).
    const bool topoMode = !p.topologyFile.empty() && !fixedSnrMode && !fixedDistMode;
    std::vector<Vector> topoEds;
    std::vector<Vector> topoGws;
    std::vector<int> topoSf;      // -1 = the scenario's initialSF
    std::vector<double> topoTp;   // NaN = the scenario's initialTP
    if (topoMode)
    {
        std::ifstream tf(p.topologyFile);
        if (!tf)
        {
            NS_FATAL_ERROR("topologyFile not readable: " << p.topologyFile);
        }
        std::string line;
        std::getline(tf, line); // header
        while (std::getline(tf, line))
        {
            std::stringstream ss(line);
            std::string kind, forNgw, idx, xs, ys, zs, sfs, tps;
            std::getline(ss, kind, ',');
            std::getline(ss, forNgw, ',');
            std::getline(ss, idx, ',');
            std::getline(ss, xs, ',');
            std::getline(ss, ys, ',');
            std::getline(ss, zs, ',');
            std::getline(ss, sfs, ',');
            std::getline(ss, tps, ',');
            if (kind == "ED")
            {
                topoEds.emplace_back(std::stod(xs), std::stod(ys), std::stod(zs));
                topoSf.push_back(sfs.empty() ? -1 : std::stoi(sfs));
                topoTp.push_back(tps.empty() ? NAN : std::stod(tps));
            }
            else if (kind == "GW" && !forNgw.empty() &&
                     static_cast<uint32_t>(std::stoul(forNgw)) == p.nGateways)
            {
                // GWs at the usual 15 m mast height (matches the other modes); --gwHeight changes it.
                topoGws.emplace_back(std::stod(xs), std::stod(ys), p.gwHeight);
            }
        }
        if (topoEds.size() < p.nDevices)
        {
            NS_FATAL_ERROR("topologyFile has " << topoEds.size() << " EDs but nDevices="
                                               << p.nDevices);
        }
        if (topoGws.size() != p.nGateways)
        {
            NS_FATAL_ERROR("topologyFile has " << topoGws.size() << " GWs for nGateways="
                                               << p.nGateways);
        }
        NS_LOG_INFO("Frozen topology: " << topoEds.size() << " EDs available, using first "
                                        << p.nDevices << "; " << topoGws.size() << " GWs");
    }

    RngSeedManager::SetSeed(p.rngSeed);
    RngSeedManager::SetRun(p.rngRun);

    std::string fadingModel = ToLower(p.fadingModel);
    if (p.useNakagami)
    {
        if (fadingModel == "rayleigh")
        {
            NS_LOG_WARN("useNakagami is deprecated; using fadingModel=nakagami instead");
            fadingModel = "nakagami";
        }
        else
        {
            NS_LOG_WARN("Ignoring deprecated useNakagami because fadingModel=" << fadingModel);
        }
    }
    if (fadingModel != "rayleigh" && fadingModel != "nakagami" && fadingModel != "none")
    {
        NS_FATAL_ERROR("Unsupported fadingModel '" << p.fadingModel
                                                   << "'. Use rayleigh, nakagami, or none.");
    }
    // (Jakes/Doppler config removed: "rayleigh" now uses the i.i.d. Nakagami
    //  m=1 model — see the channel-setup block below.)

    const double effectivePerMax = (p.perMax > 0.0) ? p.perMax : (p.fec ? 0.3 : 0.01);
    if (p.perMax <= 0.0)
    {
        NS_LOG_INFO("ADRopt auto-selected PERmax=" << effectivePerMax
                                                   << (p.fec ? " (FEC enabled)" :
                                                               " (no FEC)"));
        p.perMax = effectivePerMax;
    }

    // ADR bit on every uplink, so ADR triggers (only when ADR is enabled
    // on the NS — if --enableAdr=false, the ED keeps the bit cleared so no
    // ADR-requested downlinks are ever produced). --edAdrBit=true / false
    // overrides it; the bit is set once, below, with the rest of the ED MAC.
    bool edAdrBitOn = p.enableAdr;
    if (p.edAdrBit == "true")
    {
        edAdrBitOn = true;
    }
    else if (p.edAdrBit == "false")
    {
        edAdrBitOn = false;
    }
    else if (p.edAdrBit != "auto")
    {
        NS_FATAL_ERROR("--edAdrBit must be auto, true or false, not " << p.edAdrBit);
    }
    if (p.enableAdr && p.adrType == "ns3::AdrOptComponent")
    {
        Config::SetDefault("ns3::AdrOptComponent::HistoryRange", IntegerValue(p.historyRange));
        Config::SetDefault("ns3::AdrOptComponent::PERmax", DoubleValue(p.perMax));
        Config::SetDefault("ns3::AdrOptComponent::OptimizeTxPower", BooleanValue(p.optimizeTxPower));
        Config::SetDefault("ns3::AdrOptComponent::AdaptiveMarginEta", DoubleValue(p.adrMarginEta));
        Config::SetDefault("ns3::AdrOptComponent::TxPowerPerRatio", DoubleValue(p.adrTxPowerPerRatio));
        Config::SetDefault("ns3::AdrOptComponent::FallbackKeepTxPower",
                           BooleanValue(p.adrFallbackKeepTxPower));
        Config::SetDefault("ns3::AdrOptComponent::TxPowerStepDbm",
                           DoubleValue(p.adrTxPowerStepDbm));
        Config::SetDefault("ns3::AdrOptComponent::NbTransFloorPer", DoubleValue(p.adrNbTransFloorPer));
        Config::SetDefault("ns3::AdrOptComponent::DecisionPeriod", IntegerValue(p.adrDecisionPeriod));
        Config::SetDefault("ns3::AdrOptComponent::AlwaysSendDecision",
                           BooleanValue(p.adrAlwaysSendDecision));
        Config::SetDefault("ns3::AdrOptComponent::DutyCycleAirtimeBudget",
                           DoubleValue(p.adrDutyCycleBudget));
        Config::SetDefault("ns3::AdrOptComponent::DutyCyclePayloadBytes",
                           UintegerValue(p.adrDutyCyclePayload));
        Config::SetDefault("ns3::AdrOptComponent::TxPowerPaperRule",
                           BooleanValue(p.adrTxPowerPaperRule));
    }
    else if (p.enableAdr && p.adrType == "ns3::AdrComponent")
    {
        Config::SetDefault("ns3::AdrComponent::DeviceMargin",
                           DoubleValue(p.deviceMargin));
        // Coutaud ADR-TTN adapts NbTrans 1..3 (PER>0.3 ↑, PER<0.05 ↓); stock
        // ns-3 AdrComponent fixes NbTrans=1, so enable the rule for parity.
        Config::SetDefault("ns3::AdrComponent::AdaptNbTrans", BooleanValue(true));
        Config::SetDefault("ns3::AdrComponent::TtnCadence", BooleanValue(p.adrTtnCadence));
    }
    else if (p.enableAdr && p.adrType == "ns3::FloraAdrComponent")
    {
        // ADR-ul serverului FLoRa 1.0.0 (cel din Yascaribay 2022): puterea comandata e pe grila FLoRa.
        if (!p.floraTxPowerTable)
        {
            NS_FATAL_ERROR("ns3::FloraAdrComponent needs --floraTxPowerTable=true (FLoRa's 3 dB grid)");
        }
        Config::SetDefault("ns3::FloraAdrComponent::Average", BooleanValue(p.floraAdrAverage));
        Config::SetDefault("ns3::FloraAdrComponent::DeviceMargin", DoubleValue(p.deviceMargin));
    }
    if (p.traffic != "periodic" && p.traffic != "flora" && p.traffic != "poisson")
    {
        NS_FATAL_ERROR("--traffic must be periodic, flora or poisson, not " << p.traffic);
    }
    if (p.traffic != "periodic" && p.fec)
    {
        NS_FATAL_ERROR("--traffic=" << p.traffic << " works without FEC (--fec=false)");
    }
    // MAC-ul ED pentru reproducerea FLoRa; implicitele lasa rularile vechi neschimbate.
    Config::SetDefault("ns3::EndDeviceLorawanMac::ADR", BooleanValue(edAdrBitOn));
    Config::SetDefault("ns3::EndDeviceLorawanMac::FloraAdrBackoff", BooleanValue(p.floraAdrBackoff));
    Config::SetDefault("ns3::EndDeviceLorawanMac::CodingRate", UintegerValue(p.codingRate));
    Config::SetDefault("ns3::EndDeviceLorawanMac::AutoLowDataRateOptimization",
                       BooleanValue(p.autoLdro));

    // =========================================================================
    // 1) Channel
    // =========================================================================
    Ptr<LogDistancePropagationLossModel> logLoss = CreateObject<LogDistancePropagationLossModel>();
    logLoss->SetPathLossExponent(p.pathLossExponent);
    logLoss->SetReference(p.refDistance, p.refLoss);

    Ptr<PropagationLossModel> loss = logLoss;
    if (fadingModel == "rayleigh" || fadingModel == "nakagami")
    {
        // i.i.d. Rayleigh fading per frame per (ED,GW): NakagamiPropagationLossModel
        // with m0=m1=m2=1 draws a fresh Erlang(1)=Exp(1)-scaled received power on
        // every DoCalcRxPower call. This matches FLoRa's `10*log10(exponential(1.0))`
        // and the paper's "i.i.d. Exp(1) Rayleigh fading per frame".
        //
        // NOTE: "rayleigh" previously used JakesPropagationLossModel — a temporally
        // CORRELATED sum-of-sinusoids model (Doppler 80 Hz). At the 300 s frame
        // interval it is ~i.i.d., but it is NOT the paper's model and is a different
        // fading process from FLoRa's. Switched to the i.i.d. model so both
        // simulators use the identical fading (verified: matching per-frame SNR
        // distribution and max-of-20). The rayleighDopplerHz/rayleighOscillators
        // CLI args are now unused (kept for CSV-schema compatibility).
        Ptr<NakagamiPropagationLossModel> naka = CreateObject<NakagamiPropagationLossModel>();
        logLoss->SetNext(naka);
        loss = naka; // chain tail
    }

    if (p.shadowingSigmaDb > 0.0)
    {
        // Per-frame log-normal shadowing: RandomPropagationLossModel draws a
        // fresh loss from the variable on every CalcRxPower call (per frame per
        // link), mirroring FLoRa's `+ normal(0, sigma)` in computePathLoss.
        Ptr<RandomPropagationLossModel> shadow = CreateObject<RandomPropagationLossModel>();
        std::ostringstream rv;
        rv << "ns3::NormalRandomVariable[Mean=0.0|Variance="
           << (p.shadowingSigmaDb * p.shadowingSigmaDb) << "]";
        shadow->SetAttribute("Variable", StringValue(rv.str()));
        loss->SetNext(shadow);
        NS_LOG_INFO("Shadowing enabled: sigma=" << p.shadowingSigmaDb << " dB");
    }
    loss = logLoss; // head of the chain feeds the channel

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
    if (topoMode)
    {
        for (const auto& v : topoGws)
        {
            gwAlloc->Add(v);
        }
    }
    else
    {
        const double gwRadius = fixedSnrMode  ? snrDistance
                                : fixedDistMode ? p.edGwDistanceM
                                                : (p.distanceBetweenNodes * 0.5);
        for (uint32_t i = 0; i < p.nGateways; ++i)
        {
            const double angle = 2.0 * M_PI * i / std::max<uint32_t>(p.nGateways, 1);
            gwAlloc->Add(Vector(gwRadius * std::cos(angle), gwRadius * std::sin(angle), p.gwHeight));
        }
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
    //    Matches FLoRa's placement: r = rho * sqrt((i+0.5)/N),
    //    theta = i * golden_angle.  This gives repeatable, uniform positions
    //    inside a disc of radius distanceBetweenNodes.
    // =========================================================================
    NodeContainer endDevices;
    endDevices.Create(p.nDevices);

    Ptr<ListPositionAllocator> edAlloc = CreateObject<ListPositionAllocator>();
    if (topoMode)
    {
        // Frozen random spread: first nDevices positions from the topology file
        // (identical to FLoRa's spread_eds.ini.inc — same generator output).
        for (uint32_t i = 0; i < p.nDevices; ++i)
        {
            edAlloc->Add(topoEds[i]);
        }
    }
    else if (fixedSnrMode || fixedDistMode)
    {
        // Co-located: ALL EDs at the origin. Every ED has the same link (same
        // mean SNR / distance to each GW) AND identical collision behaviour, so
        // they are perfectly equivalent — the clean "N equal contenders" setup.
        // (fixedSnrMode imposes the SNR; fixedDistMode lets real path loss set it.)
        for (uint32_t i = 0; i < p.nDevices; ++i)
            edAlloc->Add(Vector(0.0, 0.0, 0.0));
    }
    else
    {
        // Deterministic golden-angle sunflower disc.
        const double goldenAngle = 2.399963229728653; // pi * (3 - sqrt(5))
        for (uint32_t i = 0; i < p.nDevices; ++i)
        {
            const double r = p.distanceBetweenNodes *
                             std::sqrt((i + 0.5) / static_cast<double>(p.nDevices));
            const double theta = i * goldenAngle;
            edAlloc->Add(Vector(r * std::cos(theta), r * std::sin(theta), 0.0));
        }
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
        if (p.floraTxPowerTable)
        {
            mac->SetTxDbmForTxPower(std::vector<double>{14, 11, 8, 5, 2});
        }
        // Initial SF / power: per ED from the topology file when it has them (a FLoRa field).
        const int sf = (topoMode && i < topoSf.size() && topoSf[i] > 0) ? topoSf[i] : p.initialSF;
        const double tp =
            (topoMode && i < topoTp.size() && !std::isnan(topoTp[i])) ? topoTp[i] : p.initialTP;
        mac->SetDataRate(12 - sf);
        mac->SetTransmissionPowerDbm(tp);
        auto channels = mac->GetLogicalLoraChannelHelper()->GetRawChannelArray();
        if (p.singleChannel)
        {
            for (size_t c = 1; c < channels.size(); ++c)
            {
                if (channels[c])
                {
                    channels[c]->DisableForUplink();
                }
            }
        }
        if (p.noDutyCycle)
        {
            for (const auto& c : channels)
            {
                if (c)
                {
                    mac->GetLogicalLoraChannelHelper()->SetSubBandDutyCycle(c->GetFrequency(), 1.0);
                }
            }
        }
    }

    // =========================================================================
    // 4a) Per-ED trace hookup for the per-node scalar CSV (always on).
    //     Populates g_edMacs (also used by 4b frame log) and per-ED counters.
    //     Uses the ED's PHY StartSending trace for sent packets and the MAC's
    //     LinkAdrReqReceived trace for actual LinkAdrReq deliveries (FLoRa
    //     receivedADRCommands scalar parity — fires on every command the ED
    //     processes, regardless of whether new (SF, TP, NbTrans) differ).
    // =========================================================================
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<Node> node = endDevices.Get(i);
        uint32_t sysId = node->GetId();
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(node->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        g_edMacs[sysId] = mac;
        g_edSentPackets[sysId] = 0;
        g_edReceivedAdrCommands[sysId] = 0;
        // PHY StartSending → sent packet counter (bound to sysId).
        dev->GetPhy()->TraceConnectWithoutContext(
            "StartSending",
            MakeBoundCallback(&EdSentPacketCallback, sysId));
        // MAC LinkAdrReqReceived → ADR-command counter (bound to sysId).
        // Fires on every OnLinkAdrReq call — FLoRa `receivedADRCommands` parity.
        mac->TraceConnectWithoutContext(
            "LinkAdrReqReceived",
            MakeBoundCallback(&EdLinkAdrReqReceivedCallback, sysId));
        if (!p.edConfigLogFile.empty())
        {
            g_edConfigLogOn = true;
            mac->TraceConnectWithoutContext("TxPower",
                                            MakeBoundCallback(&EdTxPowerTrace, sysId));
            mac->TraceConnectWithoutContext("DataRate",
                                            MakeBoundCallback(&EdDataRateTrace, sysId));
        }
    }

    // GW PHY ReceivedPacket → logical delivery dedup set (always on; needed
    // for the no-FEC logical DER — see GwLogicalRxCallback).
    for (auto gw = gateways.Begin(); gw != gateways.End(); ++gw)
    {
        Ptr<LoraNetDevice> gwDev = DynamicCast<LoraNetDevice>((*gw)->GetDevice(0));
        gwDev->GetPhy()->TraceConnectWithoutContext(
            "ReceivedPacket", MakeCallback(&GwLogicalRxCallback));
        const char* outcomeTraces[5] = {"ReceivedPacket",
                                        "LostPacketBecauseInterference",
                                        "LostPacketBecauseNoMoreReceivers",
                                        "LostPacketBecauseUnderSensitivity",
                                        "NoReceptionBecauseTransmitting"};
        for (int k = 0; k < 5; ++k)
        {
            NS_ABORT_MSG_UNLESS(gwDev->GetPhy()->TraceConnectWithoutContext(
                                    outcomeTraces[k], MakeBoundCallback(&GwOutcomeCallback, k)),
                                "trace inexistent la poarta: " << outcomeTraces[k]);
        }
    }

    // =========================================================================
    // 4b) Per-frame logging trace connections (optional)
    // =========================================================================
    if (!p.frameLogFile.empty())
    {
        // Connect ED PHY StartSending
        for (uint32_t i = 0; i < endDevices.GetN(); ++i)
        {
            Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
            dev->GetPhy()->TraceConnectWithoutContext(
                "StartSending", MakeCallback(&FrameLogTxCallback));
        }
        // Connect GW PHY reception/loss traces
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
        // InitialDelay = 0: the first send happens at the per-ED (staggered)
        // application start time set below, not an extra fixed offset.
        fecHelper.SetEncoderAttribute("InitialDelay", TimeValue(Seconds(0.0)));
        fecHelper.SetEncoderAttribute("PayloadSize", UintegerValue(p.pktSize));
        fecHelper.SetEncoderAttribute("WindowSize", UintegerValue(p.fecWindow));
        fecHelper.SetEncoderAttribute("Redundancy", UintegerValue(p.fecRedundancy));
        fecHelper.SetEncoderAttribute("DropPattern", StringValue(p.fecDropPattern));
        apps = fecHelper.Install(endDevices);

        // Connect SourceSent trace on each encoder to count unique source payloads.
        for (uint32_t i = 0; i < apps.GetN(); ++i)
        {
            apps.Get(i)->TraceConnectWithoutContext("SourceSent",
                                                    MakeCallback(&OnFecSourceSent));
        }
    }
    else if (p.traffic == "flora" || p.traffic == "poisson")
    {
        // FLoRa's SimpleLoRaApp: exponential intervals; the app draws its own first time. poisson: no
        // per-SF minimum between packets.
        for (uint32_t i = 0; i < endDevices.GetN(); ++i)
        {
            Ptr<FloraTrafficApp> app = CreateObject<FloraTrafficApp>();
            app->Configure(p.pktSize, p.pktInterval, p.traffic == "flora");
            endDevices.Get(i)->AddApplication(app);
            apps.Add(app);
        }
    }
    else
    {
        PeriodicSenderHelper app;
        app.SetPeriod(Seconds(p.pktInterval));
        app.SetPacketSize(p.pktSize);
        apps = app.Install(endDevices);
    }
    // Deterministic even-spaced staggering (NOT random): ED i first-transmits at
    // firstPkt + i*(pktInterval/N), so the N co-located EDs are evenly distributed
    // across one interval. Identical scheme in FLoRa (timeToFirstPacket =
    // pktInterval*nodeIndex/N). Reproducible contention; no RNG in the ED schedule.
    // With --traffic=flora the apps start at 0 and draw their own first packet.
    const uint32_t nApps = apps.GetN();
    for (uint32_t i = 0; i < nApps; ++i)
    {
        const double off = (p.traffic == "flora" || p.traffic == "poisson")
                               ? 0.0
                               : p.firstPkt + (p.pktInterval * i) / static_cast<double>(nApps);
        apps.Get(i)->SetStartTime(Seconds(off));
        apps.Get(i)->SetStopTime(Seconds(p.simTime));
    }

    // =========================================================================
    // 6) Energy model (optional but keeps parity with base.cc)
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
    DeviceEnergyModelContainer edEnergyModels = reHelper.Install(edDevs, sources);

    // Acelasi model de curent si aceiasi parametri ca mai sus (vezi TxEnergyListener).
    Ptr<LinearLoraTxCurrentModel> txCurrentModel = CreateObject<LinearLoraTxCurrentModel>();
    txCurrentModel->SetAttribute("Eta", DoubleValue(p.txEta));
    txCurrentModel->SetAttribute("Voltage", DoubleValue(p.supplyVoltageV));
    txCurrentModel->SetAttribute("StandbyCurrent", DoubleValue(p.txStandbyA));
    for (uint32_t i = 0; i < edDevs.GetN(); ++i)
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(edDevs.Get(i));
        auto listener = std::make_unique<TxEnergyListener>(txCurrentModel, p.supplyVoltageV);
        DynamicCast<EndDeviceLoraPhy>(dev->GetPhy())->RegisterListener(listener.get());
        g_edTxEnergy[dev->GetNode()->GetId()] = std::move(listener);
    }

    // =========================================================================
    // 7) Network server with ADRopt (+ FEC decoder when FEC is enabled)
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

    NetworkServerHelper nsHelper;
    nsHelper.EnableAdr(p.enableAdr);
    if (p.enableAdr)
    {
        nsHelper.SetAdr(p.adrType);
    }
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
    // --attributeDumpFile: every attribute of every object reachable from the Config root, plus every
    // default and global value, written before the run (ConfigStore in Save mode only reads them).
    if (!p.attributeDumpFile.empty())
    {
        Config::SetDefault("ns3::ConfigStore::Filename", StringValue(p.attributeDumpFile));
        Config::SetDefault("ns3::ConfigStore::Mode", StringValue("Save"));
        Config::SetDefault("ns3::ConfigStore::FileFormat", StringValue("RawText"));
        ConfigStore attributeDump;
        attributeDump.ConfigureDefaults();
        attributeDump.ConfigureAttributes();
    }
    Simulator::Stop(stopTime);
    Simulator::Run();

    LoraPacketTracker& tracker = helper.GetPacketTracker();
    std::string counts = tracker.CountMacPacketsGlobally(Seconds(0), Seconds(p.simTime));
    uint32_t sent = 0;
    uint32_t received = 0;
    ParsePacketTrackerOutput(counts, sent, received);

    const double plr = (sent > 0) ? (1.0 - static_cast<double>(received) / sent) : 0.0;
    // LOGICAL extraction: unique (addr, FCnt) payloads delivered / generated.
    // Matches FLoRa's LoRa_NS_DER. The physical ratio received/sent understates
    // delivery whenever NbTrans > 1 (repetitions of one payload each count as a
    // separate physical trial). Fall back to the physical ratio if the logical
    // sets are unexpectedly empty.
    const double derExtrRaw =
        (!g_logicalSent.empty())
            ? static_cast<double>(g_logicalRecv.size()) / g_logicalSent.size()
            : ((sent > 0) ? static_cast<double>(received) / sent : 0.0);
    // Data extraction rate after FEC: unique source payloads delivered / source payloads sent.
    // g_counters.fecRecovered counts ALL unique source payloads resolved by the decoder
    // (direct receptions + FEC-decoded).  g_counters.sourceSent counts source payloads
    // generated by the encoder (excluding coded overhead).
    const double derExtrPostFec = (g_counters.sourceSent > 0)
                                      ? static_cast<double>(g_counters.fecRecovered) /
                                                          g_counters.sourceSent
                                      : 0.0;
    const double derExtr = p.fec ? derExtrPostFec : derExtrRaw;
    const double derErr = 1.0 - derExtr;

    NS_LOG_INFO("MAC sent=" << sent << " received=" << received << " PLR=" << plr
                            << " DER_extr_raw=" << derExtrRaw
                            << " FEC source_sent=" << g_counters.sourceSent
                            << " FEC recovered=" << g_counters.fecRecovered
                            << " DER_extr=" << derExtr << " DER_err=" << derErr);

    // Modelele sunt in ordinea dispozitivelor din edDevs (Install le perecheaza).
    for (uint32_t i = 0; i < edEnergyModels.GetN(); ++i)
    {
        g_edEnergyTotalJ[edDevs.Get(i)->GetNode()->GetId()] =
            edEnergyModels.Get(i)->GetTotalEnergyConsumption();
    }

    WriteCsv(p, fadingModel, sent, received, plr, derExtr, derErr, endDevices);
    WritePerNodeCsv(p, endDevices);

    if (!p.edConfigLogFile.empty())
    {
        WriteEdConfigLog(p.edConfigLogFile);
        NS_LOG_INFO("ED config log written: " << p.edConfigLogFile << " ("
                                               << g_edConfigLog.size() << " events)");
    }

    if (!p.derSeriesFile.empty())
    {
        WriteDerSeries(p.derSeriesFile, p.simTime, p.derSeriesBin);
        NS_LOG_INFO("DER series written: " << p.derSeriesFile);
    }

    if (!p.frameLogFile.empty())
    {
        WriteFrameLog(p.frameLogFile);
        NS_LOG_INFO("Frame log written: " << p.frameLogFile << " (" << g_frameLog.size()
                                           << " frames)");
    }

    Simulator::Destroy();
    return 0;
}
