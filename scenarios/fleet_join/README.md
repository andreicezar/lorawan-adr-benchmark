# Fleet join and the downlink: does ADR converge?

**Question.** When a whole fleet joins at once from the default configuration (SF12, 14 dBm), do the
ADR commands reach the devices, and does the network converge?

**What we get.** The downlink difference between the two simulators:
- **FLoRa** sends the ADR command only in RX1, on the uplink's channel and SF. Devices receive on
  average at most about 0.1 commands and stay at SF12.
- **ns-3** falls back to RX2, on a dedicated channel. There ADR converges, and ADRopt + limită delivers
  more than standard ADR.
- **The downlink-saturation grid** shows where FLoRa locks up: initial SF ≥ 11 with 200 devices.

Used in article 2 Fig. 9 and Fig. 12 and on the downlink slide. Both behaviours exist in real
networks, so the two results are read as the edges of an interval.

## Setup

**Fleet join:**
- the 1000 devices of the dense-cell topology start at SF12 / 14 dBm, without coding;
- 1 / 2 / 4 gateways (a ring at 2000 m when there is more than one);
- standard ADR, ADRopt + limită, ADRopt + marjă + prag;
- final-campaign conditions (see [scenarios/README.md](../README.md));
- 3 repetitions: 27 runs per simulator.

**Downlink saturation:**
- 500 m, one gateway, 1 / 50 / 200 devices × initial SF 7…12;
- ADRopt with coding, no fading;
- 18 runs per simulator.

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc) |
| Fleet join | [`ns3/scratch/adropt/run_dense1k_realworld.sh`](../../ns3/scratch/adropt/run_dense1k_realworld.sh), with `ARMS_ONLY` and `EXTRA_ARGS` for the final conditions → `results_redus/run_dense1k_rw_ue_<date>/` |
| Downlink saturation | [`tools/downlink_starvation/reproduce_ue.sh`](../../tools/downlink_starvation/reproduce_ue.sh), which runs both simulators → `results_redus/dlstarv_ue_<date>/` |

## FLoRa

| | |
|---|---|
| Fleet join, configurations | final: [`gen_redus_inis.py`](../../tools/ned_topology/gen_redus_inis.py) set `rw`; initial: [`gen_rw_inis.sh`](../../tools/ned_topology/gen_rw_inis.sh) |
| Fleet join, runner | [`flora/simulations/ruleaza_redus.sh`](../../flora/simulations/ruleaza_redus.sh) `N=1000 MOD=ue SET=rw`, `JOBS=3` (about 2.9 GB per process) → `simulations/redus/n1000_ue/dense1k_rw_*` |
| Downlink, configuration | [`tools/ned_topology/gen_dlstarv_ue_ini.py`](../../tools/ned_topology/gen_dlstarv_ue_ini.py) → `examples/redus_dlstarv_ue.ini`, run by `reproduce_ue.sh` → `simulations/redus/dlstarv_ue/` |
| With the corrected FEC decoder | [`flora/fec128/ruleaza.sh`](../../flora/fec128/ruleaza.sh) `PARTI=scurte` (the downlink grid; done) |

## Both simulators

- [`tools/ruleaza_actualizare.sh`](../../tools/ruleaza_actualizare.sh) `PARTI=rw`.
- [`tools/ruleaza_scurte.sh`](../../tools/ruleaza_scurte.sh) `PARTI=downlink`.
- The original reproduction, under the initial conditions:
  [`tools/downlink_starvation/reproduce.sh`](../../tools/downlink_starvation/reproduce.sh). See also
  its [README](../../tools/downlink_starvation/README.md).

## Analysis

[`tools/ruleaza_analizoarele.sh`](../../tools/ruleaza_analizoarele.sh) `PARTI="pornire_flota downlink"`
runs:
- `python3 -m lora_analysis celula` (ns-3) and `celula --sim flora --scenario rw` (FLoRa);
- `python3 -m lora_analysis downlink` (the downlink grid, formerly `downlink_starvation/analyze.py`).

Loaders: [`tools/data/date_ue.py`](../../tools/data/date_ue.py) (RW, `dlstarv`).

## Cost (final campaign, measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3 | 45 (27 + 18) | 2.1 | 6.1 | 18 min |
| FLoRa | 45 (27 + 18) | 8.7 | 26.1 | 1.1 h |

## Status

- **Fleet join:** runs without coding, so it is valid in both simulators.
- **Downlink grid:** rerun with the corrected FEC decoder. Two runs with 200 devices differ from the
  archive, because FLoRa does not repeat multi-device runs exactly under contention.

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S10 (fleet join), S11 (downlink
saturation), S14.
