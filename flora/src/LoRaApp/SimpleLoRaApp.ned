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

package flora.LoRaApp;

import inet.applications.contract.IApp;

//
// TODO auto-generated module
//
simple SimpleLoRaApp like IApp
{
    parameters:
        @signal[LoRa_AppPacketSent](type=long); // optional
        @statistic[LoRa_AppPacketSent](source=LoRa_AppPacketSent; record=count);
        int numberOfPacketsToSend = default(1);
        volatile double timeToFirstPacket @unit(s) = default(10s);
        volatile double timeToNextPacket @unit(s) = default(10s);
        // FLoRa's per-SF minimum interval: each next interval is redrawn while it is <= 7.808 s (SF7), 13.9776,
        // 24.6784, 49.3568, 85.6064 or 171.2128 s (SF12), i.e. 100 x FLoRa's frame duration. false = the
        // interval is exactly timeToNextPacket: Poisson traffic with timeToNextPacket = exponential(T), as in
        // LoRaSim and Garlisi et al. 2021. The default keeps FLoRa's behaviour. Added 2026-11-17 (Garlisi).
        bool minIntervalPerSF = default(true);
        double initialLoRaTP @unit(dBm) = default(14dBm);
        double initialLoRaCF @unit(Hz) = default(868MHz);
        int initialLoRaSF = default(12);
        double initialLoRaBW @unit(Hz) = default(125kHz);
        int initialLoRaCR = default(4);
        bool initialUseHeader = default(true);
        bool evaluateADRinNode = default(false);
        int dataSize @unit(B) = default(15B);
        // AFLoRa-inspired: when true, uplinks are tagged as CONF_DATA_UP
        // (=1) so the MAC kicks off the ACK/retry path. Default preserves
        // legacy unconfirmed behaviour.
        bool confirmedData = default(false);

        // EU868 multi-channel: number of 200-kHz channels starting at
        // initialLoRaCF.  Real LoRaWAN uses 3 mandatory channels (868.1,
        // 868.3, 868.5 MHz).  Set to 1 to disable channel hopping.
        int numberOfChannels = default(1);

        // ADRopt+FEC (Phase 3): inter-repetition delay used when NbTrans > 1.
        // Default 0s schedules repetitions back-to-back at the next event
        // boundary. Increase if you want repetitions to be spaced out for
        // time-diversity (recommended for the paper's "FEC over time" goal).
        // The FLORA stack's duty-cycle logic still applies on top.
        double nbTransRepetitionDelay @unit(s) = default(0s);

        // --- Inter-packet FEC encoder (paper [7]) ---
        // When true, the app wraps payloads in FEC SOURCE frames and
        // periodically emits CODED frames (GF(256) linear combinations).
        bool enableFecEncoder = default(false);
        // Sliding window size K (max 32). Sources in window participate
        // in each coded frame.
        int fecWindowSize = default(32);
        // Emit 1 CODED frame every (fecRedundancy - 1) SOURCE frames.
        // E.g. fecRedundancy=2 → 1 coded per 1 source (50% overhead).
        //      fecRedundancy=3 → 1 coded per 2 sources (33% overhead).
        int fecRedundancy = default(2);
        // Payload size for FEC source frames (bytes).
        int fecPayloadSize @unit(B) = default(15B);
        // Deterministic SOURCE-drop pattern for FEC correctness tests.
        // Format "every:K[:D]" drops SOURCE seq iff (seq % K) < D
        // (default D=1). Empty (default) = no drops. CODED frames are
        // never gated. The SOURCE seq is still incremented and pushed
        // to the encoder window so later CODED frames combine it as if
        // it had been transmitted-and-lost; LoRa_AppSourcePacketSent
        // still fires.
        string fecDropPattern = default("");
    gates:
        input socketIn @labels(LoRaAppPacket/up);
        output socketOut @labels(LoRaAppPacket/down);        
}

