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
        // Scenarii reale (flora_reala, 2026-10-17; grupurile de trafic din Citoni 2022). "" = traficul
        // original (timeToNextPacket, cu tabelul pe SF al FLoRa). Altfel intervalul pana la pachetul
        // urmator este, in secunde:
        //   fix       trafficP1
        //   uniform   U(trafficP1, trafficP2)
        //   rapid     f = trafficP1 * ToA + trafficP2 (trafficP1 = 100: cat permite 1 % la SF-ul curent)
        //   rapid3    U(f, 3 f), f ca la rapid
        //   zinoapte  trafficP1 in primele 12 h din fiecare 24 h de la primul pachet, trafficP2 in rest
        // ToA = timpul pe aer LoRaWAN al unui cadru de dataSize + 13 B la SF-ul curent (125 kHz, CR 4/5,
        // antet explicit, CRC, 8 simboluri de preambul, LDRO la SF11 si SF12), acelasi ca in
        // ns-3 scratch/reale.
        string trafficMode = default("");
        double trafficP1 = default(0);
        double trafficP2 = default(0);
        double trafficStart @unit(s) = default(-1s); // primul pachet, absolut; -1 = timeToFirstPacket
        double stopTime @unit(s) = default(-1s);     // niciun pachet nou de la acest moment; -1 = fara
    gates:
        input socketIn @labels(LoRaAppPacket/up);
        output socketOut @labels(LoRaAppPacket/down);        
}

