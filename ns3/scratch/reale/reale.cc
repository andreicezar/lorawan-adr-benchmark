// Desfasurari reale reproduse in ns-3 (scratch/reale/reale.cc)
//
// Primul caz: Citoni et al., IEEE Sensors J. 22(17), 2022 (Glasgow, 20 ED, 15 GW, ~3,5 saptamani).
// Topologia si traficul fiecarui ED vin dintr-un CSV scris de scripturi/scenarii_reale/gen_citoni.py:
//   tip,id,x,y,z,trafic,p1,p2,start,stop,max_pachete,grup
//   GW,<id>,x,y,z,,,,,,,
//   ED,<id>,x,y,z,<trafic>,<p1>,<p2>,<start s>,<stop s>,<max pachete, 0 = fara>,<grup>
// Traficul (intervalul pana la pachetul urmator, in secunde):
//   fix       p1
//   uniform   U(p1, p2)
//   rapid     f = p1 * ToA(SF-ul curent) + p2   (p1 = 100: cat permite ciclul de 1 % la SF-ul curent;
//             ToA standard al cadrului real de sarcina + 13 B, CR 4/5, LDRO la SF11-12, ca in FLoRa
//             flora_reala, deci aceleasi intervale in ambele simulatoare)
//   rapid3    U(f, 3 f), f ca la rapid
//   zinoapte  p1 in primele 12 h din fiecare 24 h numarate de la start, p2 in celelalte 12 h
// ED-ul nu mai genereaza pachete dupa stop sau dupa max_pachete.
//
// Canalul: log-distance cu d0 = 1 m (--exponent, --L0), apoi optional umbrirea corelata (--umbrire =
// sigma in dB; algoritmul CorrelatedShadowingPropagationLossModel din modulul lorawan, cu varfurile
// grilei trase determinist, vezi UmbrireCorelata) si Rayleigh pe cadru (Nakagami m = 1).
// --pierdere=zero da reteaua "fara pierderi de propagare" din Tabelul III al lui Citoni.
//
// Iesiri (prefixul --iesire):
//   <prefix>_ed.csv        pe ED: pachete generate, transmisii, primite (unice), PDR, SF/TP final, ...
//   <prefix>_gw_ed.csv     receptii reusite pe fiecare pereche GW-ED, cu duplicate (Tabelul II, Citoni)
//   <prefix>_gw.csv        pe GW: receptii si pierderi pe cauze
//   <prefix>_parametri.csv parametrii folositi (verificarile analizorului)
//
// Biblioteca lorawan nu e schimbata de scenariu; singura legatura e tabelul de sensibilitate al GW
// (GatewayLoraPhy::sensitivity): --sensibilitateGw=sx1301 il trece pe valorile ns-3 originale.

#include "ns3/class-a-end-device-lorawan-mac.h"
#include "ns3/command-line.h"
#include "ns3/config.h"
#include "ns3/core-module.h"
#include "ns3/end-device-lora-phy.h"
#include "ns3/end-device-status.h"
#include "ns3/forwarder-helper.h"
#include "ns3/gateway-lora-phy.h"
#include "ns3/gateway-lorawan-mac.h"
#include "ns3/logical-lora-channel-helper.h"
#include "ns3/logical-lora-channel.h"
#include "ns3/lora-channel.h"
#include "ns3/lora-device-address-generator.h"
#include "ns3/lora-helper.h"
#include "ns3/lora-net-device.h"
#include "ns3/lora-phy-helper.h"
#include "ns3/lora-phy.h"
#include "ns3/lorawan-mac-helper.h"
#include "ns3/mobility-helper.h"
#include "ns3/network-module.h"
#include "ns3/network-server-helper.h"
#include "ns3/point-to-point-helper.h"
#include "ns3/propagation-delay-model.h"
#include "ns3/propagation-loss-model.h"
#include "ns3/sub-band.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <map>
#include <sstream>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using namespace ns3;
using namespace lorawan;

NS_LOG_COMPONENT_DEFINE("Reale");

namespace
{

// ---------------------------------------------------------------------------------------------
// Normala standard determinista: SplitMix64 peste cheia (samanta, a, b, c, d), apoi Box-Muller.
// Aceeasi functie exista in FLoRa (flora_reala) si in scripturi/scenarii_reale/umbrire.py.
// ---------------------------------------------------------------------------------------------
uint64_t
SplitMix64(uint64_t x)
{
    x += 0x9E3779B97F4A7C15ULL;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
    return x ^ (x >> 31);
}

double
NormalaDeterminista(uint64_t samanta, int64_t a, int64_t b, int64_t c, int64_t d)
{
    uint64_t h = SplitMix64(samanta);
    h = SplitMix64(h ^ static_cast<uint64_t>(a));
    h = SplitMix64(h ^ static_cast<uint64_t>(b));
    h = SplitMix64(h ^ static_cast<uint64_t>(c));
    h = SplitMix64(h ^ static_cast<uint64_t>(d));
    const uint64_t h2 = SplitMix64(h);
    const double u1 = (static_cast<double>(h >> 11) + 0.5) / 9007199254740992.0; // (0, 1)
    const double u2 = static_cast<double>(h2 >> 11) / 9007199254740992.0;        // [0, 1)
    return std::sqrt(-2.0 * std::log(u1)) * std::cos(2.0 * M_PI * u2);
}

} // namespace

// =============================================================================================
// Umbrirea corelata a modulului lorawan (CorrelatedShadowingPropagationLossModel, Magrin et al.):
// fiecare patrat de latura D (110 m) in care sta emitatorul are o harta; valoarea la pozitia
// receptorului se interpoleaza (kriging, aceeasi matrice K^-1) din cele 4 varfuri ale patratului
// receptorului. Diferente fata de modul: varfurile sunt N(0, Sigma^2) trase determinist din
// (samanta, patratul emitatorului, varful), deci aceeasi realizare in ns-3, FLoRa si Python, fara
// ordinea de evaluare care in modul suprascrie varfurile comune; dispersia e un atribut (modulul
// original are 16, adica 4 dB, furca noastra 12,7449, adica 3,57 dB, ambele fixate in cod).
// =============================================================================================
class UmbrireCorelata : public PropagationLossModel
{
  public:
    static TypeId GetTypeId();
    UmbrireCorelata() = default;
    double Valoare(double xa, double ya, double xb, double yb) const;

  private:
    double DoCalcRxPower(double txPowerDbm,
                         Ptr<MobilityModel> a,
                         Ptr<MobilityModel> b) const override;
    int64_t DoAssignStreams(int64_t) override;

    double m_sigma{4.0};
    double m_distanta{110.0};
    uint64_t m_samanta{1};
    static const double s_kInv[4][4];
};

NS_OBJECT_ENSURE_REGISTERED(UmbrireCorelata);

const double UmbrireCorelata::s_kInv[4][4] = {
    {1.27968707244633, -0.366414485833771, -0.0415206295795327, -0.366414485833771},
    {-0.366414485833771, 1.27968707244633, -0.366414485833771, -0.0415206295795327},
    {-0.0415206295795327, -0.366414485833771, 1.27968707244633, -0.366414485833771},
    {-0.366414485833771, -0.0415206295795327, -0.366414485833771, 1.27968707244633}};

TypeId
UmbrireCorelata::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::UmbrireCorelata")
            .SetParent<PropagationLossModel>()
            .SetGroupName("Lora")
            .AddConstructor<UmbrireCorelata>()
            .AddAttribute("Sigma",
                          "Abaterea standard a valorilor din varfurile grilei (dB)",
                          DoubleValue(4.0),
                          MakeDoubleAccessor(&UmbrireCorelata::m_sigma),
                          MakeDoubleChecker<double>(0.0))
            .AddAttribute("DistantaCorelare",
                          "Latura patratelor grilei (m), ca CorrelationDistance din modul",
                          DoubleValue(110.0),
                          MakeDoubleAccessor(&UmbrireCorelata::m_distanta),
                          MakeDoubleChecker<double>(1.0))
            .AddAttribute("Samanta",
                          "Samanta realizarii (aceeasi in FLoRa si in Python)",
                          UintegerValue(1),
                          MakeUintegerAccessor(&UmbrireCorelata::m_samanta),
                          MakeUintegerChecker<uint64_t>());
    return tid;
}

double
UmbrireCorelata::Valoare(double xa, double ya, double xb, double yb) const
{
    const double D = m_distanta;
    // Patratul unei coordonate, exact ca in modul: semnul inmultit cu (|v| + D/2) / D, trunchiat.
    auto patrat = [D](double v) {
        return static_cast<int64_t>(((v > 0) - (v < 0)) * ((std::fabs(v) + D / 2) / D));
    };
    const int64_t ia = patrat(xa);
    const int64_t ja = patrat(ya);
    const int64_t ib = patrat(xb);
    const int64_t jb = patrat(yb);
    const double xmin = ib * D - D / 2;
    const double xmax = ib * D + D / 2;
    const double ymin = jb * D - D / 2;
    const double ymax = jb * D + D / 2;
    // Varful (k + 1/2) D, (l + 1/2) D al harti emitatorului (ia, ja).
    auto varf = [&](int64_t k, int64_t l) {
        return m_sigma * NormalaDeterminista(m_samanta, ia, ja, k, l);
    };
    const double q11 = varf(ib - 1, jb - 1); // stanga jos
    const double q21 = varf(ib, jb - 1);     // dreapta jos
    const double q22 = varf(ib, jb);         // dreapta sus
    const double q12 = varf(ib - 1, jb);     // stanga sus
    const double c[2][4] = {{xmin, xmax, xmax, xmin}, {ymin, ymin, ymax, ymax}};
    double phi[4] = {0, 0, 0, 0};
    for (int j = 0; j < 4; ++j)
    {
        const double dist =
            std::sqrt((c[0][j] - xb) * (c[0][j] - xb) + (c[1][j] - yb) * (c[1][j] - yb));
        const double k = std::exp(-dist / D);
        for (int i = 0; i < 4; ++i)
        {
            phi[i] += s_kInv[i][j] * k;
        }
    }
    return q11 * phi[0] + q21 * phi[1] + q22 * phi[2] + q12 * phi[3];
}

double
UmbrireCorelata::DoCalcRxPower(double txPowerDbm, Ptr<MobilityModel> a, Ptr<MobilityModel> b) const
{
    const Vector pa = a->GetPosition();
    const Vector pb = b->GetPosition();
    return txPowerDbm - Valoare(pa.x, pa.y, pb.x, pb.y);
}

int64_t
UmbrireCorelata::DoAssignStreams(int64_t)
{
    return 0;
}

// =============================================================================================
// Traficul unui ED (grupurile de transmisie din Citoni 2022, sectiunea IV-A).
// =============================================================================================
struct SpecTrafic
{
    std::string mod = "fix";
    double p1 = 300.0;
    double p2 = 0.0;
    double start = 10.0;
    double stop = 1e12;
    uint32_t maxPachete = 0;
    int grup = 0;
};

class TraficReal : public Application
{
  public:
    static TypeId GetTypeId();
    void Configureaza(const SpecTrafic& s, uint32_t sarcina);
    uint32_t Generate() const;
    double PrimulPachet() const;
    double UltimulPachet() const;

  private:
    void StartApplication() override;
    void StopApplication() override;
    void Trimite();
    double TimpPeAer() const;
    double Interval();

    SpecTrafic m_s;
    uint32_t m_sarcina{10};
    Ptr<EndDeviceLorawanMac> m_mac;
    Ptr<UniformRandomVariable> m_u;
    EventId m_ev;
    uint32_t m_generate{0};
    double m_primul{-1.0};
    double m_ultimul{-1.0};
};

NS_OBJECT_ENSURE_REGISTERED(TraficReal);

TypeId
TraficReal::GetTypeId()
{
    static TypeId tid = TypeId("ns3::TraficReal")
                            .SetParent<Application>()
                            .SetGroupName("Lora")
                            .AddConstructor<TraficReal>();
    return tid;
}

void
TraficReal::Configureaza(const SpecTrafic& s, uint32_t sarcina)
{
    if (s.mod != "fix" && s.mod != "uniform" && s.mod != "rapid" && s.mod != "rapid3" &&
        s.mod != "zinoapte")
    {
        NS_FATAL_ERROR("trafic necunoscut: " << s.mod);
    }
    m_s = s;
    m_sarcina = sarcina;
}

uint32_t
TraficReal::Generate() const
{
    return m_generate;
}

double
TraficReal::PrimulPachet() const
{
    return m_primul;
}

double
TraficReal::UltimulPachet() const
{
    return m_ultimul;
}

void
TraficReal::StartApplication()
{
    Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(GetNode()->GetDevice(0));
    m_mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
    NS_ABORT_MSG_UNLESS(m_mac, "TraficReal are nevoie de MAC-ul unui ED");
    m_u = CreateObject<UniformRandomVariable>();
    const double intarziere = std::max(0.0, m_s.start - Simulator::Now().GetSeconds());
    m_ev = Simulator::Schedule(Seconds(intarziere), &TraficReal::Trimite, this);
}

void
TraficReal::StopApplication()
{
    Simulator::Cancel(m_ev);
}

double
TraficReal::TimpPeAer() const
{
    // Timpul pe aer LoRaWAN (Semtech AN1200.13) al cadrului dispozitivului real: sarcina + 13 B
    // (MHDR 1, FHDR 7, FPort 1, MIC 4), 125 kHz, CR 4/5, antet explicit, CRC, 8 simboluri de
    // preambul, LDRO la SF11 si SF12. Acelasi calcul ca SimpleLoRaApp::standardTimeOnAir din
    // flora_reala, ca "rapid" sa dea acelasi interval in ambele simulatoare.
    const int sf = 12 - m_mac->GetDataRate(); // EU868: DR0..DR5 = SF12..SF7 la 125 kHz
    const int L = static_cast<int>(m_sarcina) + 13;
    const double tsym = std::pow(2.0, sf) / 125000.0;
    const int de = (sf >= 11) ? 1 : 0;
    const double num = 8.0 * L - 4.0 * sf + 28 + 16;
    const int n = 8 + std::max(static_cast<int>(std::ceil(num / (4.0 * (sf - 2 * de)))) * 5, 0);
    return (8 + 4.25 + n) * tsym;
}

double
TraficReal::Interval()
{
    if (m_s.mod == "fix")
    {
        return m_s.p1;
    }
    if (m_s.mod == "uniform")
    {
        return m_u->GetValue(m_s.p1, m_s.p2);
    }
    if (m_s.mod == "rapid")
    {
        return m_s.p1 * TimpPeAer() + m_s.p2;
    }
    if (m_s.mod == "rapid3")
    {
        const double f = m_s.p1 * TimpPeAer() + m_s.p2;
        return m_u->GetValue(f, 3.0 * f);
    }
    // zinoapte: ziua (p1) in primele 12 h ale fiecarui ciclu de 24 h de la start, noaptea (p2) dupa
    const double t = std::fmod(Simulator::Now().GetSeconds() - m_s.start, 86400.0);
    return (t < 43200.0) ? m_s.p1 : m_s.p2;
}

void
TraficReal::Trimite()
{
    const double acum = Simulator::Now().GetSeconds();
    if (acum >= m_s.stop || (m_s.maxPachete > 0 && m_generate >= m_s.maxPachete))
    {
        return;
    }
    m_mac->Send(Create<Packet>(m_sarcina));
    ++m_generate;
    if (m_primul < 0)
    {
        m_primul = acum;
    }
    m_ultimul = acum;
    m_ev = Simulator::Schedule(Seconds(Interval()), &TraficReal::Trimite, this);
}

// =============================================================================================
// Contoare
// =============================================================================================
namespace
{

struct ContorED
{
    uint32_t transmisii = 0;
    uint32_t amanate = 0; // CannotSendBecauseDutyCycle (ciclu sau ferestre de receptie)
    uint32_t comenziAdr = 0;
    uint32_t txSf[6] = {0, 0, 0, 0, 0, 0};
    std::unordered_set<uint64_t> primite; // UID-uri primite la cel putin un GW
    double ultimaReceptie = -1.0;
};

struct ContorGW
{
    uint32_t receptii = 0;
    uint32_t interferenta = 0;
    uint32_t subSensibilitate = 0;
    uint32_t faraDemodulatoare = 0;
    uint32_t inTransmisie = 0;
    uint32_t necunoscute = 0; // receptii reusite ale unor cadre care nu vin de la un ED (downlink-uri)
};

std::vector<ContorED> g_ed;
std::vector<ContorGW> g_gw;
std::vector<std::vector<uint32_t>> g_gwEd;          // [gw][ed] receptii reusite, cu duplicate
std::unordered_map<uint64_t, uint32_t> g_uidLaEd;  // UID-ul cadrului -> indicele ED-ului
std::vector<Ptr<EndDeviceLorawanMac>> g_macEd;

void
CbTransmisie(uint32_t ed, Ptr<const Packet> p, uint32_t)
{
    g_ed[ed].transmisii++;
    const int sf = 12 - g_macEd[ed]->GetDataRate();
    if (sf >= 7 && sf <= 12)
    {
        g_ed[ed].txSf[sf - 7]++;
    }
    g_uidLaEd[p->GetUid()] = ed;
}

void
CbAmanat(uint32_t ed, Ptr<const Packet>)
{
    g_ed[ed].amanate++;
}

void
ReactiveazaCanale(Ptr<EndDeviceLorawanMac> mac)
{
    for (const auto& c : mac->GetLogicalLoraChannelHelper()->GetRawChannelArray())
    {
        if (c)
        {
            c->EnableForUplink();
        }
    }
}

void
CbLinkAdr(uint32_t ed, bool pastreazaCanale, uint8_t, uint8_t, uint16_t, uint8_t, uint8_t)
{
    g_ed[ed].comenziAdr++;
    if (pastreazaCanale)
    {
        // Masca ns-3 (AdrComponent) lasa doar canalele 0..2; un server real pastreaza toate canalele
        // configurate. Dupa ce MAC-ul a aplicat comanda (acelasi moment, eveniment urmator), le
        // reactivam.
        Simulator::ScheduleNow(&ReactiveazaCanale, g_macEd[ed]);
    }
}

void
CbReceptieGw(uint32_t gw, Ptr<const Packet> p, uint32_t)
{
    auto it = g_uidLaEd.find(p->GetUid());
    if (it == g_uidLaEd.end())
    {
        g_gw[gw].necunoscute++;
        return;
    }
    g_gw[gw].receptii++;
    g_gwEd[gw][it->second]++;
    g_ed[it->second].primite.insert(p->GetUid());
    g_ed[it->second].ultimaReceptie = Simulator::Now().GetSeconds();
}

void
CbPierdereGw(uint32_t gw, int cauza, Ptr<const Packet>, uint32_t)
{
    switch (cauza)
    {
    case 0:
        g_gw[gw].interferenta++;
        break;
    case 1:
        g_gw[gw].subSensibilitate++;
        break;
    case 2:
        g_gw[gw].faraDemodulatoare++;
        break;
    default:
        g_gw[gw].inTransmisie++;
    }
}

struct Nod
{
    int id;
    Vector poz;
    SpecTrafic trafic;
};

std::string
Camp(std::stringstream& ss)
{
    std::string s;
    std::getline(ss, s, ',');
    while (!s.empty() && (s.back() == '\r' || s.back() == ' '))
    {
        s.pop_back();
    }
    return s;
}

} // namespace

int
main(int argc, char* argv[])
{
    std::string topologie;
    std::string iesire = "reale";
    std::string pierdere = "logdist";
    double exponent = 1.819;
    double L0 = 79.063;
    bool rayleigh = true;
    double umbrire = 0.0;
    double distCorelare = 110.0;
    uint32_t samantaUmbrire = 1;
    std::string sensibilitateGw = "flora";
    uint32_t canale = 8;
    std::string ciclu = "subbanda";
    bool pastreazaCanale = true;
    uint32_t sarcina = 10;
    int sfInitial = 12;
    double tpInitial = 14.0;
    uint32_t codingRate = 1;
    bool ldroAuto = true;
    std::string adr = "ns3";
    double marjaAdr = 0.0;
    bool cadentaTtn = false;
    bool backoffFlora = false;
    uint32_t rngRun = 1;
    double durata = 0.0;
    uint32_t istoricNs = 1000;
    uint32_t cautareDuplicate = 16;

    CommandLine cmd(__FILE__);
    cmd.AddValue("topologie", "CSV-ul cu GW-urile si ED-urile (gen_citoni.py)", topologie);
    cmd.AddValue("iesire", "Prefixul fisierelor de iesire", iesire);
    cmd.AddValue("pierdere", "logdist (L0 + 10 n log10(d / 1 m)) sau zero (fara pierderi)", pierdere);
    cmd.AddValue("exponent", "Exponentul log-distance n", exponent);
    cmd.AddValue("L0", "Pierderea la 1 m (dB)", L0);
    cmd.AddValue("rayleigh", "Rayleigh pe cadru (Nakagami m = 1)", rayleigh);
    cmd.AddValue("umbrire", "Sigma umbririi corelate (dB); 0 = fara", umbrire);
    cmd.AddValue("distCorelare", "Latura grilei umbririi corelate (m)", distCorelare);
    cmd.AddValue("samantaUmbrire", "Samanta realizarii umbririi", samantaUmbrire);
    cmd.AddValue("sensibilitateGw",
                 "flora (tabelul furcii: -124 ... -137 dBm) sau sx1301 (ns-3 original: -130 ... -142,5)",
                 sensibilitateGw);
    cmd.AddValue("canale", "3 (868,1/3/5 MHz) sau 8 (plus 867,1 ... 867,9 MHz)", canale);
    cmd.AddValue("ciclu",
                 "subbanda (EU ns-3, 1 % pe subbanda), canal (0,125 % pe canal, ca biblioteca TTN "
                 "a The Things Uno) sau fara",
                 ciclu);
    cmd.AddValue("pastreazaCanale", "Dupa LinkAdrReq ED-ul pastreaza toate canalele", pastreazaCanale);
    cmd.AddValue("sarcina", "Sarcina aplicatiei (B)", sarcina);
    cmd.AddValue("sfInitial", "SF-ul initial", sfInitial);
    cmd.AddValue("tpInitial", "Puterea initiala (dBm)", tpInitial);
    cmd.AddValue("codingRate", "1 = 4/5 ... 4 = 4/8", codingRate);
    cmd.AddValue("ldroAuto", "LDRO cand simbolul depaseste 16 ms (SF11, SF12)", ldroAuto);
    cmd.AddValue("adr",
                 "fara, ns3 (AdrComponent), flora (FloraAdrComponent, maxim), floraavg (medie)",
                 adr);
    cmd.AddValue("marjaAdr", "Marja dispozitivului in ADR (dB); ns-3 original: 0", marjaAdr);
    cmd.AddValue("cadentaTtn", "AdrComponent::TtnCadence (false = ns-3 original)", cadentaTtn);
    cmd.AddValue("backoffFlora", "Backoff-ul ADR al ED-ului ca in FLoRa", backoffFlora);
    cmd.AddValue("rngRun", "Numarul rularii (RNG)", rngRun);
    cmd.AddValue("durata", "Durata simularii (s); 0 = cel mai tarziu stop + 600 s", durata);
    cmd.AddValue("istoricNs",
                 "Pachete pastrate de server pe ED (0 = toate, ca ns-3; ADR-urile folosesc ultimele 20)",
                 istoricNs);
    cmd.AddValue("cautareDuplicate",
                 "Ultimele intrari in care serverul cauta o copie a pachetului (0 = toata lista)",
                 cautareDuplicate);
    cmd.Parse(argc, argv);

    if (pierdere != "logdist" && pierdere != "zero")
    {
        NS_FATAL_ERROR("--pierdere trebuie sa fie logdist sau zero");
    }
    if (canale != 3 && canale != 8)
    {
        NS_FATAL_ERROR("--canale trebuie sa fie 3 sau 8");
    }
    if (ciclu != "subbanda" && ciclu != "canal" && ciclu != "fara")
    {
        NS_FATAL_ERROR("--ciclu trebuie sa fie subbanda, canal sau fara");
    }
    if (adr != "fara" && adr != "ns3" && adr != "flora" && adr != "floraavg")
    {
        NS_FATAL_ERROR("--adr trebuie sa fie fara, ns3, flora sau floraavg");
    }
    if (sensibilitateGw == "sx1301")
    {
        const double sx1301[6] = {-130.0, -132.5, -135.0, -137.5, -140.0, -142.5};
        std::copy(sx1301, sx1301 + 6, GatewayLoraPhy::sensitivity);
    }
    else if (sensibilitateGw != "flora")
    {
        NS_FATAL_ERROR("--sensibilitateGw trebuie sa fie flora sau sx1301");
    }

    // ---- Topologia ----
    std::vector<Nod> gwuri;
    std::vector<Nod> eduri;
    {
        std::ifstream f(topologie);
        if (!f)
        {
            NS_FATAL_ERROR("nu pot citi --topologie=" << topologie);
        }
        std::string linie;
        std::getline(f, linie); // antetul
        while (std::getline(f, linie))
        {
            if (linie.empty() || linie[0] == '#')
            {
                continue;
            }
            std::stringstream ss(linie);
            const std::string tip = Camp(ss);
            Nod n;
            n.id = std::stoi(Camp(ss));
            const double x = std::stod(Camp(ss));
            const double y = std::stod(Camp(ss));
            const double z = std::stod(Camp(ss));
            n.poz = Vector(x, y, z);
            if (tip == "GW")
            {
                gwuri.push_back(n);
                continue;
            }
            NS_ABORT_MSG_UNLESS(tip == "ED", "tip necunoscut in topologie: " << tip);
            n.trafic.mod = Camp(ss);
            n.trafic.p1 = std::stod(Camp(ss));
            const std::string p2 = Camp(ss);
            n.trafic.p2 = p2.empty() ? 0.0 : std::stod(p2);
            n.trafic.start = std::stod(Camp(ss));
            n.trafic.stop = std::stod(Camp(ss));
            const std::string mx = Camp(ss);
            n.trafic.maxPachete = mx.empty() ? 0 : static_cast<uint32_t>(std::stoul(mx));
            const std::string gr = Camp(ss);
            n.trafic.grup = gr.empty() ? 0 : std::stoi(gr);
            eduri.push_back(n);
        }
    }
    NS_ABORT_MSG_IF(gwuri.empty() || eduri.empty(), "topologia nu are GW-uri sau ED-uri");
    double ultimulStop = 0.0;
    for (const auto& e : eduri)
    {
        ultimulStop = std::max(ultimulStop, e.trafic.stop);
    }
    if (durata <= 0.0)
    {
        durata = ultimulStop + 600.0;
    }

    // Istoricul serverului: nelimitat, fiecare pachet nou parcurge toata lista ED-ului (cost O(n^2)
    // pe ~25 de zile), iar dupa 65.536 de uplink-uri contorul de 16 biti l-ar lipi de o intrare veche.
    EndDeviceStatus::SetHistoryLimits(istoricNs, cautareDuplicate);

    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(rngRun);

    // ---- ADR si MAC-ul ED-urilor ----
    Config::SetDefault("ns3::EndDeviceLorawanMac::ADR", BooleanValue(adr != "fara"));
    Config::SetDefault("ns3::EndDeviceLorawanMac::CodingRate", UintegerValue(codingRate));
    Config::SetDefault("ns3::EndDeviceLorawanMac::AutoLowDataRateOptimization",
                       BooleanValue(ldroAuto));
    Config::SetDefault("ns3::EndDeviceLorawanMac::FloraAdrBackoff", BooleanValue(backoffFlora));
    std::string tipAdr;
    if (adr == "ns3")
    {
        tipAdr = "ns3::AdrComponent";
        Config::SetDefault("ns3::AdrComponent::DeviceMargin", DoubleValue(marjaAdr));
        Config::SetDefault("ns3::AdrComponent::AdaptNbTrans", BooleanValue(false));
        Config::SetDefault("ns3::AdrComponent::TtnCadence", BooleanValue(cadentaTtn));
    }
    else if (adr == "flora" || adr == "floraavg")
    {
        tipAdr = "ns3::FloraAdrComponent";
        Config::SetDefault("ns3::FloraAdrComponent::Average", BooleanValue(adr == "floraavg"));
        Config::SetDefault("ns3::FloraAdrComponent::DeviceMargin", DoubleValue(marjaAdr));
    }

    // ---- Canalul ----
    Ptr<LogDistancePropagationLossModel> logLoss = CreateObject<LogDistancePropagationLossModel>();
    if (pierdere == "logdist")
    {
        logLoss->SetPathLossExponent(exponent);
        logLoss->SetReference(1.0, L0);
    }
    else
    {
        logLoss->SetPathLossExponent(0.0);
        logLoss->SetReference(1.0, 0.0);
    }
    Ptr<PropagationLossModel> coada = logLoss;
    if (umbrire > 0.0)
    {
        Ptr<UmbrireCorelata> u = CreateObject<UmbrireCorelata>();
        u->SetAttribute("Sigma", DoubleValue(umbrire));
        u->SetAttribute("DistantaCorelare", DoubleValue(distCorelare));
        u->SetAttribute("Samanta", UintegerValue(samantaUmbrire));
        coada->SetNext(u);
        coada = u;
    }
    if (rayleigh)
    {
        Ptr<NakagamiPropagationLossModel> naka = CreateObject<NakagamiPropagationLossModel>();
        naka->SetAttribute("m0", DoubleValue(1.0));
        naka->SetAttribute("m1", DoubleValue(1.0));
        naka->SetAttribute("m2", DoubleValue(1.0));
        coada->SetNext(naka);
        coada = naka;
    }
    Ptr<LoraChannel> canal =
        CreateObject<LoraChannel>(logLoss, CreateObject<ConstantSpeedPropagationDelayModel>());

    LoraPhyHelper phyHelper;
    phyHelper.SetChannel(canal);
    LorawanMacHelper macHelper;
    LoraHelper helper;

    // ---- GW-uri ----
    NodeContainer gateways;
    gateways.Create(gwuri.size());
    Ptr<ListPositionAllocator> pozGw = CreateObject<ListPositionAllocator>();
    for (const auto& g : gwuri)
    {
        pozGw->Add(g.poz);
    }
    MobilityHelper mobGw;
    mobGw.SetPositionAllocator(pozGw);
    mobGw.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mobGw.Install(gateways);
    phyHelper.SetDeviceType(LoraPhyHelper::GW);
    macHelper.SetDeviceType(LorawanMacHelper::GW);
    helper.Install(phyHelper, macHelper, gateways);

    const std::vector<uint32_t> frecvente8 = {868100000, 868300000, 868500000, 867100000,
                                              867300000, 867500000, 867700000, 867900000};
    if (canale == 8)
    {
        for (uint32_t i = 0; i < gateways.GetN(); ++i)
        {
            Ptr<GatewayLoraPhy> phy = DynamicCast<GatewayLoraPhy>(
                DynamicCast<LoraNetDevice>(gateways.Get(i)->GetDevice(0))->GetPhy());
            for (uint32_t k = 3; k < 8; ++k)
            {
                phy->AddFrequency(frecvente8[k]);
            }
        }
    }

    // ---- ED-uri ----
    NodeContainer endDevices;
    endDevices.Create(eduri.size());
    Ptr<ListPositionAllocator> pozEd = CreateObject<ListPositionAllocator>();
    for (const auto& e : eduri)
    {
        pozEd->Add(e.poz);
    }
    MobilityHelper mobEd;
    mobEd.SetPositionAllocator(pozEd);
    mobEd.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mobEd.Install(endDevices);
    Ptr<LoraDeviceAddressGenerator> adrese = CreateObject<LoraDeviceAddressGenerator>(54, 1864);
    phyHelper.SetDeviceType(LoraPhyHelper::ED);
    macHelper.SetDeviceType(LorawanMacHelper::ED_A);
    macHelper.SetAddressGenerator(adrese);
    macHelper.SetRegion(LorawanMacHelper::EU);
    helper.Install(phyHelper, macHelper, endDevices);

    g_ed.assign(eduri.size(), ContorED());
    g_gw.assign(gwuri.size(), ContorGW());
    g_gwEd.assign(gwuri.size(), std::vector<uint32_t>(eduri.size(), 0));
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<LoraNetDevice> dev = DynamicCast<LoraNetDevice>(endDevices.Get(i)->GetDevice(0));
        Ptr<EndDeviceLorawanMac> mac = DynamicCast<EndDeviceLorawanMac>(dev->GetMac());
        g_macEd.push_back(mac);
        if (adr == "flora" || adr == "floraavg")
        {
            mac->SetTxDbmForTxPower(std::vector<double>{14, 11, 8, 5, 2});
        }
        mac->SetDataRate(12 - sfInitial);
        mac->SetTransmissionPowerDbm(tpInitial);

        Ptr<LogicalLoraChannelHelper> ch = mac->GetLogicalLoraChannelHelper();
        if (canale == 8)
        {
            for (uint32_t k = 3; k < 8; ++k)
            {
                ch->SetChannel(k, Create<LogicalLoraChannel>(frecvente8[k], 0, 5));
            }
        }
        if (ciclu == "canal")
        {
            // Biblioteca TTN pentru RN2483 (The Things Uno) pune 0,125 % pe fiecare din cele 8 canale:
            // cate o subbanda pe canal, plus subbanda RX2 (869,525 MHz).
            Ptr<LogicalLoraChannelHelper> nou = Create<LogicalLoraChannelHelper>(16);
            const double dcCanal = (canale == 8) ? 0.00125 : 0.01 / 3.0;
            uint8_t idx = 0;
            for (const auto& c : ch->GetRawChannelArray())
            {
                if (c)
                {
                    const uint32_t f = c->GetFrequency();
                    nou->AddSubBand(Create<SubBand>(f - 100000, f + 100000, dcCanal, 14));
                    nou->SetChannel(idx, c);
                }
                ++idx;
            }
            nou->AddSubBand(Create<SubBand>(869400000, 869650000, 0.1, 27));
            mac->SetLogicalLoraChannelHelper(nou);
            ch = nou;
        }
        else if (ciclu == "fara")
        {
            for (const auto& c : ch->GetRawChannelArray())
            {
                if (c)
                {
                    ch->SetSubBandDutyCycle(c->GetFrequency(), 1.0);
                }
            }
        }

        dev->GetPhy()->TraceConnectWithoutContext("StartSending",
                                                  MakeBoundCallback(&CbTransmisie, i));
        mac->TraceConnectWithoutContext("CannotSendBecauseDutyCycle",
                                        MakeBoundCallback(&CbAmanat, i));
        mac->TraceConnectWithoutContext("LinkAdrReqReceived",
                                        MakeBoundCallback(&CbLinkAdr, i, pastreazaCanale));
    }
    for (uint32_t g = 0; g < gateways.GetN(); ++g)
    {
        Ptr<LoraPhy> phy = DynamicCast<LoraNetDevice>(gateways.Get(g)->GetDevice(0))->GetPhy();
        NS_ABORT_MSG_UNLESS(
            phy->TraceConnectWithoutContext("ReceivedPacket", MakeBoundCallback(&CbReceptieGw, g)),
            "lipseste ReceivedPacket la GW");
        const char* pierderi[4] = {"LostPacketBecauseInterference",
                                   "LostPacketBecauseUnderSensitivity",
                                   "LostPacketBecauseNoMoreReceivers",
                                   "NoReceptionBecauseTransmitting"};
        for (int k = 0; k < 4; ++k)
        {
            NS_ABORT_MSG_UNLESS(
                phy->TraceConnectWithoutContext(pierderi[k], MakeBoundCallback(&CbPierdereGw, g, k)),
                "lipseste " << pierderi[k] << " la GW");
        }
    }

    // ---- Aplicatiile ----
    std::vector<Ptr<TraficReal>> aplicatii;
    for (uint32_t i = 0; i < endDevices.GetN(); ++i)
    {
        Ptr<TraficReal> app = CreateObject<TraficReal>();
        app->Configureaza(eduri[i].trafic, sarcina);
        app->SetStartTime(Seconds(0));
        app->SetStopTime(Seconds(durata));
        endDevices.Get(i)->AddApplication(app);
        aplicatii.push_back(app);
    }

    // ---- Serverul de retea ----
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
    nsHelper.EnableAdr(adr != "fara");
    if (adr != "fara")
    {
        nsHelper.SetAdr(tipAdr);
    }
    nsHelper.SetGatewaysP2P(gwReg);
    nsHelper.SetEndDevices(endDevices);
    nsHelper.Install(ns);
    ForwarderHelper fwdHelper;
    fwdHelper.Install(gateways);

    Simulator::Stop(Seconds(durata));
    Simulator::Run();

    // ---- Iesirile ----
    uint64_t totalGen = 0;
    uint64_t totalPrim = 0;
    {
        std::ofstream f(iesire + "_ed.csv");
        f << "ed,grup,x,y,z,generate,transmisii,primite,pdr,amanate,comenzi_adr,sf_final,tp_final,"
             "tx_sf7,tx_sf8,tx_sf9,tx_sf10,tx_sf11,tx_sf12,primul_s,ultimul_s,ultima_receptie_s\n";
        f << std::setprecision(10);
        for (uint32_t i = 0; i < eduri.size(); ++i)
        {
            const auto& c = g_ed[i];
            const uint32_t gen = aplicatii[i]->Generate();
            totalGen += gen;
            totalPrim += c.primite.size();
            f << eduri[i].id << "," << eduri[i].trafic.grup << "," << eduri[i].poz.x << ","
              << eduri[i].poz.y << "," << eduri[i].poz.z << "," << gen << "," << c.transmisii << ","
              << c.primite.size() << ","
              << (gen > 0 ? static_cast<double>(c.primite.size()) / gen : 0.0) << "," << c.amanate
              << "," << c.comenziAdr << "," << 12 - static_cast<int>(g_macEd[i]->GetDataRate())
              << "," << g_macEd[i]->GetTransmissionPowerDbm();
            for (int s = 0; s < 6; ++s)
            {
                f << "," << c.txSf[s];
            }
            f << "," << aplicatii[i]->PrimulPachet() << "," << aplicatii[i]->UltimulPachet() << ","
              << c.ultimaReceptie << "\n";
        }
    }
    {
        std::ofstream f(iesire + "_gw_ed.csv");
        f << "gw,ed,receptii\n";
        for (uint32_t g = 0; g < gwuri.size(); ++g)
        {
            for (uint32_t i = 0; i < eduri.size(); ++i)
            {
                f << gwuri[g].id << "," << eduri[i].id << "," << g_gwEd[g][i] << "\n";
            }
        }
    }
    {
        std::ofstream f(iesire + "_gw.csv");
        f << "gw,x,y,z,receptii,interferenta,sub_sensibilitate,fara_demodulatoare,in_transmisie,"
             "necunoscute\n";
        for (uint32_t g = 0; g < gwuri.size(); ++g)
        {
            const auto& c = g_gw[g];
            f << gwuri[g].id << "," << gwuri[g].poz.x << "," << gwuri[g].poz.y << ","
              << gwuri[g].poz.z << "," << c.receptii << "," << c.interferenta << ","
              << c.subSensibilitate << "," << c.faraDemodulatoare << "," << c.inTransmisie << ","
              << c.necunoscute << "\n";
        }
    }
    {
        std::ofstream f(iesire + "_parametri.csv");
        f << "cheie,valoare\n";
        f << "topologie," << topologie << "\n"
          << "pierdere," << pierdere << "\n"
          << "exponent," << exponent << "\n"
          << "L0," << L0 << "\n"
          << "rayleigh," << rayleigh << "\n"
          << "umbrire," << umbrire << "\n"
          << "distCorelare," << distCorelare << "\n"
          << "samantaUmbrire," << samantaUmbrire << "\n"
          << "sensibilitateGw," << sensibilitateGw << "\n";
        for (int s = 0; s < 6; ++s)
        {
            f << "sensibilitateGw_sf" << 7 + s << "," << GatewayLoraPhy::sensitivity[s] << "\n";
        }
        f << "canale," << canale << "\n"
          << "ciclu," << ciclu << "\n"
          << "pastreazaCanale," << pastreazaCanale << "\n"
          << "sarcina," << sarcina << "\n"
          << "sfInitial," << sfInitial << "\n"
          << "tpInitial," << tpInitial << "\n"
          << "codingRate," << codingRate << "\n"
          << "ldroAuto," << ldroAuto << "\n"
          << "adr," << adr << "\n"
          << "marjaAdr," << marjaAdr << "\n"
          << "cadentaTtn," << cadentaTtn << "\n"
          << "backoffFlora," << backoffFlora << "\n"
          << "rngRun," << rngRun << "\n"
          << "durata," << durata << "\n"
          << "istoricNs," << istoricNs << "\n"
          << "cautareDuplicate," << cautareDuplicate << "\n"
          << "gw," << gwuri.size() << "\n"
          << "ed," << eduri.size() << "\n";
    }
    std::cout << "reale: " << eduri.size() << " ED, " << gwuri.size() << " GW, " << durata
              << " s; generate " << totalGen << ", primite " << totalPrim << ", PDR "
              << (totalGen > 0 ? 100.0 * totalPrim / totalGen : 0.0) << " %" << std::endl;

    Simulator::Destroy();
    return 0;
}
