//
// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU Lesser General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
// 
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU Lesser General Public License for more details.
// 
// You should have received a copy of the GNU Lesser General Public License
// along with this program.  If not, see http://www.gnu.org/licenses/.
// 

package flora.LoRa;
import inet.applications.contract.IApp;

simple NetworkServerApp like IApp
{
    @signal[LoRa_ServerPacketReceived](type=bool); // optional
    @statistic[LoRa_ServerPacketReceived](source=LoRa_ServerPacketReceived; record=count);
    int localPort = default(-1);  // local port (-1: use ephemeral port)
    string localAddress = default("");
    int destPort = default(-1);
    bool evaluateADRinServer = default(false);
    int headerLength @unit(B) = default(8B);

    // "max" and "avg" use the legacy Semtech ADR.
    // "adropt" selects the ADRopt algorithm (Coutaud et al., WiMob 2020):
    // paper-faithful optimal (SF, NbTrans, TxPower) search minimising
    // time-on-air subject to a packet-error-rate ceiling.
    string adrMethod = default("max");
    double adrDeviceMargin = default(15);

    // --- ADRopt-specific parameters (ignored unless adrMethod == "adropt") ---
    int adroptHistoryRange = default(20);          // paper's ChHistory window
    double adroptPerMax = default(0.3);            // PER ceiling fed to FEC
    double adroptMinTxPowerDbm = default(2);       // FLORA's TX power floor
    double adroptMaxTxPowerDbm = default(14);      // FLORA's TX power ceiling
    double adroptTxPowerStepDbm = default(2);      // dB between enumerated PTx values
    bool adroptAllowTxPowerReduction = default(true);
    bool adroptOptimizeTxPower = default(false);    // paper uses constant PTx; set true to search over TP

    // ====================================================================
    // ADRopt+FEC integration parameters (ported from ns-3 LoRaWAN ADRopt).
    // Defaults preserve legacy behaviour: enableADRopt=false leaves adrMethod
    // untouched and the legacy ADR (or whatever adrMethod selects) is used.
    // When enableADRopt=true, the controller is forced to "adropt" mode and
    // the PER ceiling is selected from {adrOptPerTarget, adrOptFecPerTarget}
    // depending on enableFEC.
    // ====================================================================
    bool enableADRopt = default(false);
    bool enableFEC = default(false);

    // Window of frames considered by ADRopt history. When enableADRopt=true
    // this OVERRIDES adroptHistoryRange.
    int adrOptHistoryRange = default(20);

    // PER ceilings. Paper §V: with FEC the PER ceiling is 0.3; without FEC
    // a stricter target (e.g. 0.1) is appropriate. Selection is automatic
    // based on enableFEC.
    double adrOptPerTarget = default(0.10);
    double adrOptFecPerTarget = default(0.30);

    // Whether ADRopt may reduce TxPower once (SF7, NbTrans=1) is reached.
    bool adrOptEnablePowerControl = default(true);

    // Payload size used for any ToA-related book-keeping inside the
    // statistical FEC model. Does NOT change actual transmitted payload
    // size — that is set at the end-device via SimpleLoRaApp.dataSize.
    int adrOptPayloadSize @unit(B) = default(20B);

    // TxPower exploration bounds (dBm) and quantisation step (dB).
    double adrOptMinTxPower @unit(dBm) = default(2dBm);
    double adrOptMaxTxPower @unit(dBm) = default(14dBm);

    // NbTrans bounds explored by ADRopt. Paper allows 1..3.
    int adrOptMinNbTrans = default(1);
    int adrOptMaxNbTrans = default(3);

    // FEC modelling. Important: this is the LOGICAL inter-packet FEC of the
    // paper (linear combinations spread over a generation), NOT the LoRa
    // PHY coding rate. PHY CR remains controllable independently via the
    // ED's initialLoRaCR or via TXCONFIG (when adrOptControlsCr=true,
    // which is off by default to avoid conflating the two concepts).
    //
    // "logicalGeneration" — statistical model: tracks generation buffers
    //                       per device, declares all sources recovered when
    //                       (received + redundancy*generationSize) >= generationSize.
    //                       This drives the *DER-after-FEC* statistic only;
    //                       it does not retransmit anything.
    // "gf256"             — full GF(256) Gaussian elimination decoder, ported
    //                       from ns-3 lorawan/model/fec-decoder-component.cc.
    //                       Ingests SOURCE and CODED frames from the FEC encoder
    //                       at the end-device and recovers lost sources via
    //                       linear algebra over GF(256). Requires the end-device
    //                       to use enableFecEncoder=true in SimpleLoRaApp.
    // "off"               — no FEC bookkeeping. Equivalent to enableFEC=false.
    string fecMode = default("gf256");
    int fecGenerationSize = default(128);
    double fecRedundancyRatio = default(0.30);

    gates:
    output socketOut @labels(UdpControlInfo/up);
    input socketIn @labels(UdpControlInfo/down);

}
