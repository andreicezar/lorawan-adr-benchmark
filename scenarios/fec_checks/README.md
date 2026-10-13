# Inter-packet FEC: correctness checks

**Question.** Does the inter-packet code (GF(256), window 128) recover exactly what it should, the
same way in both simulators?

**What we get.**
- **A deterministic cross-check of the two implementations.** One device; selected source packets
  are suppressed on air. The decoder must rebuild every one of them from later coded packets, and
  100% recovery is expected in both simulators.
- **The verification of the FLoRa decoder-window fix of 2026-10-12.** The FLoRa decoder used at most
  32 of the 128 sources of the window, so FLoRa with coding recovered about a third of the lost
  packets (ns-3: 85–95%).
  - After the fix, 1198 of 1208 reruns are bit-identical except for the two decoding scalars.
  - No recovered payload differs from the one sent (`FEC_gf256_payload_mismatch` = 0).
- **The repeatability control.** The old FLoRa library, rerun, differs from its own archived run (2191
  values). The remaining 10 differences, all at 100–200 devices, are therefore FLoRa
  non-repeatability under contention, not the fix.

## Setup (fec_check)

- 1 device, 1 gateway, ADR off, no fading, mean SNR 20 dB.
- SF7, 14 dBm, 15-byte payload, one packet every 60 s, 19 200 s simulated.
- Two sub-tests: every 4th source packet suppressed, and every 2nd.

## ns-3

| | |
|---|---|
| Runner | [`ns3/scratch/adropt/run_fec_check.sh`](../../ns3/scratch/adropt/run_fec_check.sh) (`--fecDropPattern`) |
| Implementation | `ns3/lorawan/model/fec-*`, `gf256.*`, `helper/fec-helper.*` |

## FLoRa

| | |
|---|---|
| Configuration | `flora/simulations/examples/fec_check.ini`, run with [`flora/simulations/run`](../../flora/simulations/run) |
| Implementation | `flora/src/LoRa/FecDecoder.*`, `Gf256.*`, the encoder in `flora/src/LoRaApp/SimpleLoRaApp.cc` |
| The window fix | [`flora/fec128/`](../../flora/fec128/): `ruleaza.sh` (reruns), `fec128.py` (verification and comparison with the archive), `verifica_repetabilitate.sh` (the control run), `stare.sh`, `viteza.sh`, `README.txt` (the bug and the fix) |

## Analysis

[`istoric/tools/verify_fec_correctness.py`](../../istoric/tools/verify_fec_correctness.py) read both
fec_check outputs and compared them; the outputs no longer exist, so it is in `istoric/`, unchanged.
`fec128.py` reads the `.sca` files through `lora_analysis.flora.values`.

## Cost

- fec_check: a few single-device runs.
- The verification of the fix reuses the reruns of the SNR sweep, the 4 km set and the downlink set.

## Status

- The fix is in `flora/src` of this repository.
- Still to rerun with it: the coded sets at 1000 and 500 devices and on the verification topology (see
  [dense_cell](../dense_cell/README.md) and [holdout](../holdout/README.md)).

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S15.
