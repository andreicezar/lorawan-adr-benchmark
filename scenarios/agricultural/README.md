# Agricultural field (Yascaribay et al. 2022): a published ADR study, in both simulators

**Question.** Can a published ADR study made in FLoRa be reproduced, in FLoRa and in ns-3, before ADRopt is
run on it? And do the two simulators agree on the paper's own ADR?

**Source.** Yascaribay, Huerta, Silva, Clotet, *Agriculture* 12(6):786, 2022. A FLoRa simulation (FLoRa
1.0.0), not a measured network: a 5 × 5 km field with 100–1000 end devices (ED) and 1 or 2 gateways (GW),
without ADR and with FLoRa's server ADR. The paper reports ADR gains of +10 … +17 pp with 1 GW and
+28 … +30 pp with 2 GW.

**What we get** (stage `articol`, 5 repetitions, 2026-10-17 … 18):
- **Without ADR, ns-3 = FLoRa:** the mean absolute difference is 0.3 pp (ideal), 0.4 pp (rural) and 0.5 pp
  (rural, 2 GW); at most 0.8 pp.
- **Without ADR, FLoRa against the paper:** rural −2.7 pp (at most 3.4) and rural with 2 GW −1.8 pp (at most
  2.7), so these are reproduced; with 1 GW the rural delivery falls from 58.6 % to 51.8 % for N = 100 … 1000,
  against 59 % to 53 % in the paper. The ideal case is −7.9 pp (at most 10.8): the known gap of the Oulu
  model with σ 0.
- **The paper's ADR, average variant:** ns-3 and FLoRa differ by 1.0–1.3 pp in delivery (at most 2.4) and by
  0.7–1.1 pp in the gain. The gain in FLoRa is −12.1 pp (ideal), −16.4 pp (rural) and −15.4 pp (2 GW) at
  N = 100, about 0 at N = 300–400 and +0.8 … +1.9 pp from N = 500; the paper has +10 … +17, +10 and +28 … +30 pp.
- **The paper's ADR, maximum variant:** the gain in FLoRa is −23 … −8 pp, and ns-3 is 3.7–5.0 pp lower on
  average (at most 8.3, ideal, N = 1000). Up to N = 200 both simulators push exactly the same ED out of
  coverage. Above it, 96–97 % of the ED pushed out only by ns-3 never received a command in FLoRa: FLoRa loses
  the commands that would have pushed them out too.
- **Why the paper's gain is out of reach in both:** with deterministic propagation (Hata, Oulu σ 0) an ED is
  heard always or never. The server cannot command the ED it does not hear, and the ED back-off needs 96
  uplinks, more than the ~86 it sends in a day; at 100 ED no ADR can win more than ~2 pp (collisions). At
  100 ED, FLoRa's ADR even does the opposite of the paper: it pushes almost half of the heard ED out of
  coverage (rural: coverage 49 % → 27 %), because FLoRa's SNIR (RSSI − sensitivity) is 7–20 dB too
  optimistic. Unchanged FLoRa 1.3.2 gives the same gain as our fork within 1.3 pp, so this is FLoRa's ADR,
  not our port of it. ADR-TTN, with a calibrated SNR, pushes none out (+0.4 … +0.8 pp).
- **FLoRa 1.0.0's example networks** (stage `exemple`; their ED are at most 365 m from the GW, so the geometry
  is not the paper's): at N = 100, ns-3 = FLoRa within 1 pp, with ADR or without. At N = 1000 without ADR:
  −1.1 pp with their shadowing (σ 3.57 dB); without it, ns-3 is +5.4 pp, cause not verified (the candidate is
  the capture threshold, 6 dB in ns-3 against ~1 dB in FLoRa, in a dense deterministic cell).
- **ADRopt** on this scenario is planned, not run.

## Setup

- **Field:** 5 × 5 km; N = 100 … 1000 ED in steps of 100; at N = 100 the ED sit on the grid of the paper's
  Fig. 9, above it they are uniform. One simulated day, as in the paper.
- **Cases:** `ideal` = Oulu with σ 0, 1 GW; `rural` = Hata, 1 GW; `rural2` = Hata, 2 adjacent GW. The
  calibration stage chose these models among Hata, Oulu σ 0 and Oulu σ 7.8, with 1 or 2 GW.
- **Channel:** deterministic, path loss only, no shadowing and no fading (user decision, 2026-10-16). ns-3
  writes FLoRa's formulas as log-distance with d0 = 1 m (Oulu σ 0: 57.35 dB at 1 m, exponent 2.32; Hata:
  21.9 dB at 1 m, exponent 3.52), because ns-3 does not attenuate below d0; GW at ground level, as FLoRa's
  plane.
- **Radio and traffic:** one channel in the 902–928 MHz band, so no ED duty cycle; FLoRa's traffic
  (exponential with a mean of 1000 s, redrawn below the SF's minimum interval); a 27 B frame (14 B application
  data + 13 B LoRaWAN, i.e. FLoRa's 17 B header + 10 B), CR 4/8, no LDRO.
- **ADR arms:** `faraadr` (no ADR); `adrflora` and `adrfloraavg`, FLoRa 1.0.0's server ADR with the maximum or
  the average SNIR (the paper does not say which: maximum is FLoRa's default, average is in every FLoRa
  configuration); `adrstd` (ADR-TTN) in the FLoRa validation, for comparison.
- **ns-3 runs on the same field as FLoRa:** the ED positions and initial SF / TP are exported from the FLoRa
  run without ADR of the same case and N. The paper's ADR in ns-3 is `FloraAdrComponent` with FLoRa's power
  grid {14, 11, 8, 5, 2} dBm and FLoRa's ED back-off; its SNIR is FLoRa's minimum SNIR (noise = the SF's
  sensitivity + the strongest interference on the channel, of any SF, measured at the GW). ns-3 keeps its own
  capture and interference, command path, receive windows and energy model.

**Stages:**

| Stage | Simulator | Runs |
|---|---|---|
| `calibrare` | FLoRa | 5 arms without ADR (Hata, Oulu σ 0, Oulu σ 7.8 with 1 GW; Hata with 2 GW, adjacent or symmetric) × N = 100, 500 = 10 |
| `proba` | both | the validation arms at N = 100: 12 in FLoRa, 3 per case in ns-3 |
| `validare` | both | FLoRa: 12 arms (rural 1 GW and 2 GW, ideal 1 GW; no ADR, ADR maximum, ADR average, ADR-TTN) × N = 100 … 1000 = 120; ns-3: 3 arms × 3 cases × 10 = 90 |
| `articol` | both | the paper as closely as possible: 3 cases × 3 arms × N = 100 … 1000 × 5 repetitions = 450 each |
| `exemple` | both | FLoRa 1.0.0's example configurations, unchanged (n100-gw1, n1000-gw1, n1000-gw2), with their shadowing and without, 3 arms, 5 repetitions = 90 each |
| `diag` | FLoRa | standard ADR, ideal and rural, N = 100, 500, 1000 = 6, with the diagnostic library: what happens to every command addressed to an ED |
| `pristin` | FLoRa | rural 1 GW / 2 GW, ideal; no ADR, ADR maximum, average; N = 100, 500, 1000 = 27, on unchanged FLoRa 1.3.2 with INET 4.6: the reference for the paper's ADR as implemented in our fork |

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc) with `FloraAdrComponent` and the module's opt-in hooks: FLoRa's ED back-off (`--floraAdrBackoff`), CR 4/8, LDRO off, no sub-band duty cycle (`--noDutyCycle`) |
| Runner | [`ns3/scratch/adropt/run_agricol.sh`](../../ns3/scratch/adropt/run_agricol.sh) `ETAPA=proba\|validare\|articol\|exemple` `CAZURI=ideal,rural,rural2` → `~/dev/rezultate/ns3/agricol/<stage>/`. It first exports the fields of the FLoRa runs without ADR, so each stage needs them. |

## FLoRa

| | |
|---|---|
| Build | `flora/src`: the paper's ADR is `NetworkServerApp.adrMethod = "flora"` with `adrFloraCombining = "max"` or `"avg"`. Stage `diag` uses a copy with diagnostic counters only (`~/dev/omnet/flora_diag`), stage `pristin` unchanged FLoRa 1.3.2 with INET 4.6; neither is in this repository. |
| Configurations | `flora/simulations/examples/agricol_<stage>_<arm>.ini` (76) and the run lists `agricol_<stage>.lista`, written by [`tools/ned_topology/gen_agricol_inis.py`](../../tools/ned_topology/gen_agricol_inis.py), which the runner calls |
| Runner | [`flora/simulations/ruleaza_agricol.sh`](../../flora/simulations/ruleaza_agricol.sh) `ETAPA=calibrare\|proba\|validare\|diag\|pristin\|articol\|exemple` → `~/dev/rezultate/flora/agricol/<stage>/` |

## Both simulators

- [`tools/agricol_continua.sh`](../../tools/agricol_continua.sh): an overnight chain. It waits until no
  simulation runs, runs the requested FLoRa stages and then the ns-3 ones (all with `REIA=1`), writes the
  reports, and can shut the computer down afterwards.
- [`tools/agricol_opreste_dupa.sh`](../../tools/agricol_opreste_dupa.sh): stops the FLoRa stage cleanly once all
  its runs with a given N have started.
- [`tools/agricol_reporneste.sh`](../../tools/agricol_reporneste.sh): stops the chain without killing any
  simulation, so that it can be started again with other settings.

## Analysis

- `python3 -m lora_analysis agricol --etapa <stage>` (FLoRa): delivery, ADR gain, energy per ED and GW
  collisions against the paper's Figs. 10–14; per ADR arm and N, the ED pushed out of or brought into
  coverage.
- `python3 -m lora_analysis agricol_ns3 --camp` exports the fields of the FLoRa runs without ADR as ns-3
  topologies; `agricol_ns3 --etapa <stage>` compares ns-3 with FLoRa on the same field and with the paper, ED
  by ED.
- `python3 -m lora_analysis downlink_diag` reads the `diag` stage: every ADR command, step by step from the
  server to the ED's MAC.

## Cost (measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3, `validare` | 90 | 0.3 | 1.8 | 3.2 min |
| ns-3, `articol` | 450 | 1.4 | 15.3 | 5.7 min |
| ns-3, `exemple` | 90 | 0.5 | 5.5 | 6.1 min |
| FLoRa, `calibrare` | 10 | 0.1 | 0.4 | 4.5 min |
| FLoRa, `validare` | 120 | 2.9 | 17.9 | 26 min |
| FLoRa, `diag` | 6 | 0.7 | 1.4 | 35 min |
| FLoRa, `pristin` | 27 | 0.7 | 3.9 | 22 min |
| FLoRa, `articol` | 450 | 12.3 | 98.0 | 44 min |
| FLoRa, `exemple` | 90 | 4.0 | 24.2 | 26 min |

## Status

- **Done** (2026-10-15 … 18): every stage above, in both simulators where the table says so.
- **Planned:** the ADRopt arms on this scenario.

**History:** [docs/ADROPT_CHANGELOG.md](../../docs/ADROPT_CHANGELOG.md), 2026-10-15 … 2026-10-18.
