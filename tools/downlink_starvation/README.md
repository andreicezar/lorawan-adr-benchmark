# ADRopt downlink starvation — ns-3 vs FLoRa modeling difference

A **reproducible modeling difference** found in the multi-ED real-distance ADRopt
study (2026-06-29). Under heavy uplink contention, FLoRa's EDs get **locked at
the initial SF12** and delivery collapses, while ns-3's EDs correctly drop to
SF7. It is **not a bug** in either simulator — it is a difference in how the two
model the **downlink path**.

## Symptom
Real-distance ADRopt sweep, short distance (d=500 m, ~+13 dB SNR, so ADRopt
*wants* SF7), fading off, deterministic even-spaced ED timing:

| nED | FLoRa extraction | ns-3 extraction |
|---|---|---|
| ≤ 100 | ~100 % | ~100 % |
| **200** | **~60–74 %** (collapse) | ~99 % |

At nED=200, FLoRa's EDs report `finalSF = 12` even though ADRopt should have moved
them to SF7. Extraction also (anomalously) *falls* as gateways increase — a tell
that it is not genuine physical contention.

## Root cause
FLoRa transmits the ADR (SF-lowering) **downlink on the ED's own uplink channel
at the ED's uplink SF**:

- `src/LoRa/NetworkServerApp.cc` (~line 790–791):
  `frameToSend->setLoRaCF(frame->getLoRaCF()); frameToSend->setLoRaSF(frame->getLoRaSF());`
- `src/LoRa/LoRaGWMac.cc` (~line 126–141): the gateway is **duty-cycle limited** —
  an SF12 downlink blocks it for **14.5 s**; anything attempted meanwhile is
  dropped and counted in `GW_droppedDC`.

With many EDs stuck at SF12, the channel saturates. The "drop to SF7" downlink is
therefore both (a) **rate-limited** by the gateway duty cycle and (b) transmitted
at SF12 **on the same congested channel**, so it **collides / arrives while the
target ED is transmitting (half-duplex)** → the ED never decodes it → stays SF12.
Positive-feedback lock: *SF12 saturates the channel → the command to leave SF12
can't get through.*

**ns-3** delivers the same ADR command in the LoRaWAN Class A **RX2 window on a
dedicated downlink frequency** (`class-a-end-device-lorawan-mac.cc:OpenSecondReceiveWindow`,
`m_secondReceiveWindowFrequencyHz`), which the SF12 uplink traffic never touches →
the downlink always has a clear channel → EDs move to SF7 → no collapse.

Arguably ns-3's is the more standards-accurate model (RX2 is a real dedicated
channel), though real gateways *do* also have downlink duty-cycle limits — so
FLoRa's starvation is not unphysical, just harsher because it shares the uplink
channel.

## Evidence (measured)
`GW_droppedDC` at d=500/1GW/adropt rises with nED: **0 → 49 → 294** (nED 1→50→200);
`GW_forwardedDown` = 1023 at nED=200 yet EDs still stuck at SF12 → the forwarded
downlinks are lost on the congested uplink channel. Discriminating test: with
`initialLoRaSF=7`, EDs stay SF7 and DER ≈ 1.0 (no downlink needed → no starvation),
proving it is **stuck-at-initial**, not ADRopt actively escalating. Node-side ADR
(`evaluateADRinNode`) was ruled out (toggling it did not change the lock).

## Reproduce
```bash
bash ~/dev/scripturi/downlink_starvation/reproduce.sh
```
Runs 18 FLoRa + 18 ns-3 configs **in parallel** (d=500 m, nED {1,50,200} ×
initialSF {7,8,9,10,11,12}) and prints the comparison grid — showing **for which
initial SF the FLoRa starvation reproduces**. Scenario:
`flora/simulations/examples/adropt_downlink_starvation.ini`.

**Expected:** at nED=200, FLoRa starves (finalSF locked, der ≪ 1, `GW_droppedDC`>0)
above some onset SF; `initSF=7` never starves; **ns-3 stays ≈ 1.0 at every SF**
(dedicated RX2 downlink).

## Result — SF sweep (measured 2026-07-05)
nED=1 and nED=50: 1.000 at every initial SF in **both** sims (no contention).
nED=200 (contention), FLoRa vs ns-3:

| initSF | FLoRa finalSF | FLoRa der | GW_drop | ns-3 der |
|---|---|---|---|---|
| 7  | 7  | 1.000 | 0   | 0.999 |
| 8  | 11 | 1.000 | 48  | 0.999 |
| 9  | 7  | 0.999 | 7   | 0.999 |
| 10 | 7  | 0.978 | 117 | 0.999 |
| **11** | **12** | **0.746** | **348** | 0.995 |
| **12** | **12** | **0.772** | **265** | 0.991 |

**Onset: the collapse reproduces at initial SF ≥ 11** (delivery ~0.75, EDs locked
at SF12, GW duty-cycle drops 265–348). initSF ≤ 10 recovers (der ≥ 0.978); initSF=7
is fully immune (already at target). **ns-3 stays ≈ 1.0 at every SF.**

It is a **dynamical tipping point**, not a clean cutoff: the higher the start SF,
the longer the initial airtime → the faster the channel saturates → the less
chance the "drop-to-SF7" downlink escapes before the fleet is stranded. Below the
threshold, enough early downlinks get through to pull EDs down first; the mid-range
is noisy (e.g. initSF=8 lands stuck at SF11, whose airtime still fits the nED=200
spacing, so delivery is fine).

## Files
- `flora/simulations/examples/adropt_downlink_starvation.ini` — FLoRa repro scenario
- `ns-3` side: `scratch/adropt/adropt.cc` via `--edGwDistanceM=500 --initialSF={7,12}`
- `reproduce.sh` / `reproduce_ue.sh` — one-command run; the comparison table is
  `python3 -m lora_analysis downlink [--flora <dir> --ns3 <dir>]` (`lora_analysis/downlink.py`, formerly `analyze.py`)
