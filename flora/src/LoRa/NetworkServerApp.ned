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
    // "flora" is the server ADR of FLoRa 1.0.0 (identical up to 1.3.2), the one Yascaribay
    // et al. (Agriculture 2022) ran: every 20 frames or on ADRACKReq, SNRm over the last 19 SNIR values
    // (FLoRa's own minimum SNIR, noise = sensitivity of the SF + co-channel interference of any SF;
    // adrOptTrueSnr does not apply), round(margin / 3) steps, SF down to 7, then TP -3 dB per step down
    // to 2 dBm, +3 dB per negative step up to 14 dBm, no NbTrans, always sent. The commanded TP is
    // rounded to the 3 dB grid (1.0.0 kept it exact; from 1.1.0 the ED truncates it to an integer).
    // Our "max"/"avg" were changed since (window 20, floor, 2 dB, cadence).
    string adrMethod = default("max");
    double adrDeviceMargin = default(15);
    string adrFloraCombining = default("max");   // adrMethod "flora": "max" (FLoRa default) or "avg"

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

    // Adaptive snrHat safety margin (handoff §9): integral gain in dB per unit
    // PER error — margin += eta*(PERcurrent - PERmax), clamped [0,12] dB,
    // subtracted from every per-GW snrHat before config selection. Compensates
    // the Rayleigh-only FER model's optimism under shadowing, using the
    // measured (censoring-immune) PER. 0 = disabled (stock ADRopt).
    // Mirrors ns-3 AdrOptComponent::AdaptiveMarginEta.
    double adrOptMarginEta = default(0);

    // TX-power reduction guard ratio (handoff §8 power-control fix A): when
    // ADRopt picks (SF7,NbTrans=1) and would reduce TX power, only allow it
    // if the ED's measured PER (FCnt-gap based, censoring-immune) is below
    // `ratio * adroptPerMax`. Prevents power savings from cannibalising
    // reliability when the Rayleigh-only FER model underestimates loss under
    // shadowing. 1.0 = disabled (stock behaviour: TP reduced whenever the
    // model allows). Lower = more conservative; 0.5 = half-target headroom.
    // Only takes effect when adrOptEnablePowerControl=true.
    // Mirrors ns-3 AdrOptComponent::TxPowerPerRatio.
    double adrOptTxPowerPerRatio = default(1.0);

    // TX-power rule with adroptOptimizeTxPower=true (2026-10-05). The paper keeps
    // PTx constant and reduces it from its maximum only when the signal is very
    // strong and SF and NbTrans are at their lowest values. true = that rule:
    // (SF, NbTrans) are chosen at maximum power (minimum ToA, then lower
    // predicted PER, then lower SF); every configuration except (SF7, NbTrans=1)
    // uses the maximum power; at (SF7, 1) the lowest power that still meets the
    // target, unless adrOptTxPowerPerRatio blocks a reduction below the current
    // power. false = previous behaviour: raise power to the pick's power for any
    // configuration and lower it only at (SF7, 1).
    // Mirrors ns-3 AdrOptComponent::TxPowerPaperRule.
    bool adrOptTxPowerPaperRule = default(false);

    // NbTrans floor threshold on measured PER (handoff fix B): when the ED's
    // measured (FCnt-gap based) PER exceeds this, the (SF, NbTrans) enumerator's
    // minimum NbTrans is raised to max(2, adrOptMinNbTrans). Forces temporal
    // diversity for EDs that the Rayleigh-only cost function otherwise leaves
    // at NbTrans=1 despite measurable loss. Default 1.0 = disabled (no PER ever
    // exceeds 1.0 → floor never fires). Recommended range 0.05–0.20; ADR-TTN
    // uses 0.3 for its own NbTrans↑ rule, but ADRopt's FEC PER target is
    // already 0.3 so we trigger earlier.
    // Mirrors ns-3 AdrOptComponent::NbTransFloorPer.
    double adrOptNbTransFloorPer = default(1.0);

    // Duty-cycle-feasible search (2026-10-02, our extension, not in the paper):
    // with a budget > 0, ADRopt only considers (SF, NbTrans) whose airtime
    // ToA(SF, adrOptDutyCyclePayload) * NbTrans fits adrOptDutyCycleBudget
    // (duty cycle x uplink period, e.g. 1% x 300 s = 3 s), and the fallback is
    // the lowest-PER configuration within the budget instead of (SF12, max
    // NbTrans), which a 1% duty cycle cannot sustain at 300 s. 0 = off (stock).
    // ToA: Semtech AN1200.13, BW 125 kHz, CR 4/5, explicit header, CRC on,
    // 8-symbol preamble, LDRO at SF11-12.
    // Mirrors ns-3 AdrOptComponent::DutyCycleAirtimeBudget / DutyCyclePayloadBytes.
    double adrOptDutyCycleBudget @unit(s) = default(0s);
    int adrOptDutyCyclePayload @unit(B) = default(28B);  // 15 B app + 13 B LoRaWAN header and MIC

    // Decision cadence (paper Algo. 1: the NS decides when a downlink is due,
    // on the last 20 frames). ADRopt decides once every adrOptDecisionPeriod
    // unique received frames; 1 = legacy: decide on every received frame and
    // send only on change (all results up to 2026-09-28).
    // Mirrors ns-3 AdrOptComponent::DecisionPeriod.
    int adrOptDecisionPeriod = default(20);
    // With adrOptDecisionPeriod > 1: send the LinkADR command at every decision,
    // even when the configuration is unchanged. Mirrors ns-3 AlwaysSendDecision.
    bool adrOptAlwaysSendDecision = default(true);

    // Standard ADR (adrMethod max/avg/adrttn) cadence. true: evaluated on every
    // received frame once 20 are in the window, LinkADR sent only when the
    // result changes or the device sets ADRACKReq — as TTN's handleUplinkADR
    // (the ADR-TTN the ADRopt paper cites) and ns-3 AdrComponent::TtnCadence.
    // false = legacy FLoRa: every 20 frames, always sent (results up to 2026-09-28).
    bool adrTtnCadence = default(true);

    // --- SNR-feedback calibration (FL-3) ---
    // FLoRa's analog model uses the per-SF sensitivity as the noise floor,
    // so frame->getSNIR() is the margin above sensitivity, not a true SNR.
    // ADRopt's FER model (paper §III) expects a true SNR vs a fixed per-SF
    // demod floor. With adrOptTrueSnr=true the NS converts the reported
    // margin to a true SNR (margin + sensitivity(SF) - noiseFloor) so the
    // value ADRopt consumes matches ns-3's RxPowerToSnr. Default false to
    // preserve historical behaviour.
    bool adrOptTrueSnr = default(false);
    double adrOptNoiseFloorDbm = default(-117.0);
    // FL-2 steady-state warmup: ignore first N received frames per node.
    int adrOptWarmupFrames = default(0);
    // FL-3 probe: verbose per-uplink SNR-feedback log line.
    bool adrOptLogSnrFeed = default(false);

    // FEC modelling: full GF(256) Gaussian elimination decoder, ported from
    // ns-3 lorawan/model/fec-decoder-component.cc. Ingests SOURCE and CODED
    // frames from the FEC encoder at the end-device and recovers lost
    // sources via linear algebra over GF(256). Requires the end-device to
    // use enableFecEncoder=true in SimpleLoRaApp. This is the paper's
    // inter-packet FEC, NOT the LoRa PHY coding rate.

    gates:
    output socketOut @labels(UdpControlInfo/up);
    input socketIn @labels(UdpControlInfo/down);

}
