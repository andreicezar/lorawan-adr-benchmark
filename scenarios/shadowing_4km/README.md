# 4 km with shadowing: limitation 1

**Question.** With shadowing on top of fading, at the edge of coverage, does ADRopt keep its own loss
target?

**What we get.** Limitation 1, which motivates the adaptive margin η:
- ADRopt + limită loses 38–42% (ns-3) and 30–34% (FLoRa) of the packets before decoding, above its
  own 30% target.
- It delivers less than standard ADR from 10 to 100 devices, in both simulators.

Used in article 2 Fig. 3 and on the shadowing slide.

## Setup

- One gateway; 1, 10, 50, 100 and 200 devices at 4 km.
- Rayleigh fading plus log-normal shadowing.
- With coding; ADRopt and standard ADR.
- Final-campaign conditions (see [scenarios/README.md](../README.md)).
- 3 repetitions: 30 runs per simulator.

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc) |
| Runner | [`ns3/scratch/adropt/run_ned_dist_sweep.sh`](../../ns3/scratch/adropt/run_ned_dist_sweep.sh), driven by [`tools/ruleaza_actualizare.sh`](../../tools/ruleaza_actualizare.sh) `PARTI=ned4km` |
| Output | `results_redus/run_neddist_ned4km_ue_<date>/` |

## FLoRa

| | |
|---|---|
| Configuration | [`tools/ned_topology/gen_ned4km_ue_ini.py`](../../tools/ned_topology/gen_ned4km_ue_ini.py) → `examples/redus_ned4km_ue.ini` |
| Runner | [`flora/simulations/redus/ruleaza_ned4km.sh`](../../flora/simulations/redus/ruleaza_ned4km.sh), with `JOBS`, `REIA=1` |
| With the corrected FEC decoder | [`flora/fec128/ruleaza.sh`](../../flora/fec128/ruleaza.sh) `PARTI=scurte` (done) → `redus/ned4km_ue_fec128/` |
| Output | `simulations/redus/ned4km_ue/` |

## Analysis

- The loader in [`tools/data/date_ue.py`](../../tools/data/date_ue.py) (`ned4km`, `ned4km_stat`): delivery
  after decoding and loss before decoding per number of devices, both simulators. These are the numbers of
  article 2 Fig. 3 and of `tools/ruleaza_analizoarele.sh` `PARTI=4km`.
- `python3 -m lora_analysis ned` (FLoRa: `--sim flora`) draws delivery against the number of devices for
  any multi-device run; here it is a single distance and channel.
- The July diagnostic of the same effect, with the channels separated:
  [`istoric/lora_analysis/diag_undershoot.py`](../../istoric/lora_analysis/diag_undershoot.py).

## Cost (final campaign, measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3 | 30 | 0.04 (3 min) | 0.12 | 1 min |
| FLoRa | 30 | 0.21 (13 min) | 1.2 | 11 min |

## Status

- **FLoRa:** rerun with the corrected FEC decoder on 2026-10-12.
- 8 of the 30 reruns, those with 100 and 200 devices, also differ from the archive outside the decoding
  scalars. The control run
  ([`flora/fec128/verifica_repetabilitate.sh`](../../flora/fec128/verifica_repetabilitate.sh)) shows
  that FLoRa does not repeat multi-device runs exactly under contention, even with the old library.

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S3 (scaling and channel), S14, S15.
