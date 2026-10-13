# Multi-device exploratory studies

**Question.** How does ADRopt scale with the number of devices, and which channel effects does its
model miss?

These studies came before the final campaign and led to it. Their results are not part of the final
verdicts.

**What we got.**
- ADRopt's Rayleigh-only model is optimistic under shadowing. This is the basis of limitation 1 and of
  the adaptive margin η.
- With a fixed SNR and co-located devices, ADRopt scales.
- On heterogeneous links (frozen spread topology), the differences between the simulators show up.

## Studies

| Study | ns-3 | FLoRa | Analysis |
|---|---|---|---|
| Fixed SNR, co-located devices | [`run_ned_sweep.sh`](../../ns3/scratch/adropt/run_ned_sweep.sh), [`fastrun-ned.sh`](../../ns3/scripts/fastrun-ned.sh) | `examples/adropt_ned_fixedsnr.ini`, [`fastrun-ned.sh`](../../flora/simulations/fastrun-ned.sh) | `python3 -m lora_analysis ned` (ns-3) and `ned --sim flora` (FLoRa), the same figures; the July overlay: [`istoric/ned_topology/analyze_ned.py`](../../istoric/ned_topology/analyze_ned.py) |
| Real distance | [`run_ned_dist_sweep.sh`](../../ns3/scratch/adropt/run_ned_dist_sweep.sh), [`fastrun-neddist.sh`](../../ns3/scripts/fastrun-neddist.sh) | `examples/adropt_ned_dist.ini`, [`fastrun-neddist.sh`](../../flora/simulations/fastrun-neddist.sh) | the same |
| Frozen spread topology | [`run_ned_spread_sweep.sh`](../../ns3/scratch/adropt/run_ned_spread_sweep.sh) | `examples/adropt_ned_spread*.ini` | `lora_analysis ned`; [`compare_spread.py`](../../istoric/ned_topology/compare_spread.py), [`ab_verdict.py`](../../istoric/ned_topology/ab_verdict.py) (in `istoric/`) |
| Channel effects: Rayleigh, shadowing, both | [`fastrun-channelgrid.sh`](../../ns3/scripts/fastrun-channelgrid.sh) | `examples/adropt_ned_chan*.ini`, [`fastrun-channelgrid.sh`](../../flora/simulations/fastrun-channelgrid.sh) | `lora_analysis ned`; [`verify_channel_grid.py`](../../istoric/ned_topology/verify_channel_grid.py), [`diag_undershoot.py`](../../istoric/lora_analysis/diag_undershoot.py) (in `istoric/`) |

The one-off analyzers of these studies (July 2026) are in [`istoric/`](../../istoric/README.md), unchanged,
with what each computed.

**Topologies:**
- the frozen template: [`make_template.py`](../../tools/ned_topology/make_template.py);
- the spread topology: [`gen_spread_topology.py`](../../tools/ned_topology/gen_spread_topology.py),
  uniform disc of 4 km, seed 20260705.

**Channel grid:**
- distance {1000, 2500, 4000} m × devices {1, 10, 50, 100, 200} × gateways {1, 2, 4, 8} × {ADRopt,
  standard}, with coding, 3 repetitions;
- 360 runs per channel, about 30–45 min on 12 cores in ns-3, according to its runner.

## Status

These studies ran with the initial decision cadence (one decision per frame) and, in FLoRa, without
the device duty cycle. They are kept for reference and are not rerun.

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S3.
