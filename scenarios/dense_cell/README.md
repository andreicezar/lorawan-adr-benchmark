# Dense cell: the corrections, step by step

**Question.** In a dense urban cell, what does each correction add to ADRopt, compared with ADRopt
alone and with standard ADR, with and without inter-packet coding? Which values should η, t and r
take?

**What we get.**
- **The main results:** the chain ADRopt + limită → + marjă (η = 8) → + prag (t = 0.05), against
  standard ADR, with and without coding (article 2, Fig. 13–14 left panels and Table III).
- **The choice η = 8:** the margin swept on the reduced cell (Fig. 12, left).
- **The mechanism of t:** the threshold acts only when the loss target opens its window, at PERmax
  0.25 (Fig. 12, right).
- **The power rule and the guard r = 0.3:** power control without the guard loses delivery; the guard
  turns it into a gain; with the threshold active, the guard is inert.
- **Limitations 2 and 3:** 82–83% of the devices stay at one transmission, and power is reduced on the
  predicted loss.

## Setup

- 1000 devices at frozen random positions in a 1 km disc (seed 20260705,
  `tools/ned_topology/dense1k_topology.csv`), one gateway.
- Urban channel: Rayleigh fading plus log-normal shadowing, σ = 3.57 dB.
- Devices start at SF7 / 2 dBm; 65 000 s simulated; 3 repetitions.
- Final-campaign conditions (see [scenarios/README.md](../README.md)).

| Sweep (`SET=`) | Devices | Variants | Coding |
|---|---|---|---|
| `final` (steps) | 1000 | standard, ADRopt + limită, + marjă (η = 8), + prag (t = 0.05) | with and without |
| `eta` / `eta_complet` | 500 | η = 0, 2, 8, 16, 32 | with and without |
| `putere` | 1000 | + power, + power with guard r = 0.3, + marjă + prag + power with guard | with |
| `garda` | 1000 | + marjă + prag + power without guard (the guard must be inert) | with |
| `permax` | 1000 | loss target 0.25, with and without t, η = 8 | without |
| all of the above | 100 | preliminary check after the FEC fix | both |

The reduced cell keeps the first 500 devices of the same topology. The calibration of 2026-09-29…10-01
showed that it keeps 13 of the 17 verdicts of the 1000-device cell.

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc) |
| Runner | [`ns3/scratch/adropt/run_dense1k_redus.sh`](../../ns3/scratch/adropt/run_dense1k_redus.sh) with `MOD=ue PROPAGARE=flora`, `N=1000\|500\|100`, `SET=final\|eta\|putere\|garda\|permax`, `NUM_JOBS`, `DRY_RUN=1` |
| Output | `results_redus/run_dense1k_n<N>_ue_plflora_<set>[_plasa]_<date>/`; `_plasa` holds the arms without coding and without power control, run with the faithful fallback |
| Initial campaigns | [`run_dense1k_sweep.sh`](../../ns3/scratch/adropt/run_dense1k_sweep.sh) (earlier cadence), [`run_nofec_sweep.sh`](../../ns3/scratch/adropt/run_nofec_sweep.sh), [`run_fec_t_sweep.sh`](../../ns3/scratch/adropt/run_fec_t_sweep.sh) (t swept with k = 1…60) |

## FLoRa

| | |
|---|---|
| Configuration | [`tools/ned_topology/gen_redus_inis.py`](../../tools/ned_topology/gen_redus_inis.py) `--n <N> --mod ue` → `flora/simulations/examples/redus_n<N>_ue*.ini`; 100 devices: [`gen_n100_inis.py`](../../tools/ned_topology/gen_n100_inis.py) |
| Runner | [`flora/simulations/redus/ruleaza.sh`](../../flora/simulations/redus/ruleaza.sh) with `N`, `MOD=ue`, `SET` as in ns-3; `PARTE=fec\|nofec`, `REIA=1` resumes unfinished runs, `DRY_RUN=1` |
| With the corrected FEC decoder | [`flora/fec128/ruleaza.sh`](../../flora/fec128/ruleaza.sh): `PARTI=n100` (done), `PARTI=dense1000` (to run) |
| Output | `simulations/redus/n<N>_ue/` |
| Memory | without coding, at 1000 devices, one FLoRa process reaches about 2.9 GB, so 3 run in parallel |

## Both simulators

- [`tools/ruleaza_ue.sh`](../../tools/ruleaza_ue.sh): η on 500 devices and the steps on 1000.
- [`tools/ruleaza_actualizare.sh`](../../tools/ruleaza_actualizare.sh) `PARTI=putere`.
- [`tools/ruleaza_putere_permax.sh`](../../tools/ruleaza_putere_permax.sh) `PARTI=permax`.
- [`tools/ruleaza_scurte.sh`](../../tools/ruleaza_scurte.sh) `PARTI=garda`.
- [`tools/ruleaza_n100.sh`](../../tools/ruleaza_n100.sh): ns-3 at 100 devices.

## Analysis

[`tools/ruleaza_analizoarele.sh`](../../tools/ruleaza_analizoarele.sh) `PARTI="densa_n500 densa_n1000"`
runs all of these:

- Both simulators, [`python3 -m lora_analysis`](../../lora_analysis/README.md): `pasi` (steps, power,
  PERmax), `eta`, `garda`.
- ns-3:
  - `celula`: each set;
  - `cauze`: every set except the guard;
  - `putere`: the power set;
  - `campanii`: the exact-energy reruns against the original runs.
- FLoRa: `celula --sim flora --etichete-ns3` (each set, the same figures as ns-3) and `repetitii`.
- Loaders: [`tools/data/date_ue.py`](../../tools/data/date_ue.py) (P1, P2) and
  [`date_n100.py`](../../tools/data/date_n100.py).

## Other scripts of this scenario (initial campaigns, calibration, checks)

**Calibration:** [`istoric/tools/compare_redus.py`](../../istoric/tools/compare_redus.py) checked that the
reduced cell gives the same claims as the full one (September; in `istoric/`).

**Configurations:** [`tools/ned_topology/gen_eta_inis.py`](../../tools/ned_topology/gen_eta_inis.py)
generates the η-plan configurations of the full cell.

**Initial campaigns:**
- [`flora/simulations/fastrun-dense1k.sh`](../../flora/simulations/fastrun-dense1k.sh): ADRopt
  versus standard ADR, 3 repetitions.
- Their one-off analyzers are in [`istoric/`](../../istoric/README.md), unchanged:
  - `analyze_energy.py`: the energy campaign of 2026-09-24;
  - `fit_nofec_sweep.py`: curves of the no-FEC t and η sweeps;
  - `plot_t_sweep.py`: t on its own axis;
  - `chk_9e.py`: the arithmetic of the threshold window.

**Power rule:**
- [`tools/verifica_regula_putere.py`](../../tools/verifica_regula_putere.py): checks the rule in both
  implementations.
- [`flora/simulations/redus/verificare_putere/control/control.sh`](../../flora/simulations/redus/verificare_putere/control/control.sh):
  its reverse control, with the rule switched off.

**Frames:** [`istoric/tools/flora_radio_frames.py`](../../istoric/tools/flora_radio_frames.py) counted
the frames actually transmitted by each FLoRa variant of the August archive; the frames of every run are
now in `lora_analysis.flora.run` (`tx`).

**ADRopt without coding, cross-simulator diagnostic:**
[`ns3/scratch/adropt_compare/`](../../ns3/scratch/adropt_compare/)
([`run_adropt_compare.sh`](../../ns3/scratch/adropt_compare/run_adropt_compare.sh)) and
[`istoric/tools/compare_adropt.py`](../../istoric/tools/compare_adropt.py) (its outputs no longer exist).

**100-device analyzers:**
[`tools/ruleaza_analizoarele_n100.sh`](../../tools/ruleaza_analizoarele_n100.sh).

## Cost (final campaign, measured)

| Sweep | ns-3 runs | ns-3 h on the clock / compute | FLoRa runs | FLoRa h on the clock / compute | Longest FLoRa run |
|---|---|---|---|---|---|
| steps, 1000 | 24 | 2.2 / 6.6 | 24 | 13.2 / 48.4 | 2.8 h |
| power and guard, 1000 | 12 | 1.1 / 3.2 | 12 | 5.2 / 20.0 | 2.2 h |
| PERmax 0.25, 1000 | 6 | 0.5 / 1.5 | 6 | 3.4 / 10.1 | 2.1 h |
| η, 500 | 30 | 0.6 / 1.8 | 33 | 2.7 / 15.0 | 0.7 h |
| **total** | 72 | 4.4 / 13.1 | 75 | 24.5 / 93.4 | |

The 100-device campaign (this cell, the verification topology and the fleet join) took 4 minutes in
ns-3 (150 runs) and 5.6 compute hours in FLoRa (141 runs).

## Status

- **ns-3, and every run without coding:** valid.
- **FLoRa with coding, at 1000 and 500 devices:** predates the FEC decoder fix (the decoder recovered
  only about a third of the lost packets). Still to rerun: 24 + 18 runs, about 46 compute hours, with
  `flora/fec128/ruleaza.sh PARTI=dense1000`.
- **100-device campaign:** run entirely after the fix, in both simulators (preliminary results).

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md):
- S4: dense cell;
- S5–S7: η, t, r;
- S8: without coding;
- S12: decision cadence and the reduced cell;
- S13: final campaign;
- S14: power;
- S16: 100 devices.
