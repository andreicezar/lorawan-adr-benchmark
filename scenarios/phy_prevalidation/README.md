# PHY pre-validation (article 1): BASE / COLLISION / CAPTURE

**Question.** Do ns-3 and FLoRa model the physical layer identically, so that differences in the ADR
results cannot come from it?

**What we get.** The foundation of the two-simulator method (article 1, accepted at SIITME 2026):
- **BASE** (attenuation and sensitivity) matches in 2028 of 2028 configurations.
- **COLLISION** matches in 9 of 14.
- **CAPTURE** matches in 276 of 294.

Every divergence is at SF12 and has the same cause, the capture threshold: about 1 dB in FLoRa
(measured), about 6 dB in ns-3 (theoretical). Consequence: delivery rates are compared across the
simulators, raw collision counts are not.

## Setup

Deterministic scenarios: no fading, fixed positions.
- **BASE:** one device, one gateway; distance × SF × transmit power.
- **COLLISION:** two devices on the same SF, one gateway; also on a single channel.
- **CAPTURE:** two devices at different SF / power, one gateway.

Each scenario also has a variant with ADRopt and FEC.

## ns-3

| | |
|---|---|
| Programs | [`base/base.cc`](../../ns3/scratch/base/base.cc), [`collisions_1gw_2eds/collisions_1gw_2eds.cc`](../../ns3/scratch/collisions_1gw_2eds/collisions_1gw_2eds.cc), [`collisions_1gw_2eds_single_channel/…cc`](../../ns3/scratch/collisions_1gw_2eds_single_channel/collisions_1gw_2eds_single_channel.cc), [`capture_1gw_2eds/capture_1gw_2eds.cc`](../../ns3/scratch/capture_1gw_2eds/capture_1gw_2eds.cc); shared headers in [`ns3/scratch/common/`](../../ns3/scratch/common/) |
| BASE runners | [`run_parallel_base.sh`](../../ns3/scratch/base/run_parallel_base.sh) (sweep), [`run_parallel.sh`](../../ns3/scratch/base/run_parallel.sh), [`run_parallel_base_adropt.sh`](../../ns3/scratch/base/run_parallel_base_adropt.sh) (with ADRopt and FEC), [`run_parallel_base_smoke.sh`](../../ns3/scratch/base/run_parallel_base_smoke.sh) (short), [`run.sh`](../../ns3/scratch/base/run.sh) (MAC + PHY metrics) |
| COLLISION runners | [`run_poc.sh`](../../ns3/scratch/collisions_1gw_2eds/run_poc.sh) (one run), [`run_poc_parallel.sh`](../../ns3/scratch/collisions_1gw_2eds/run_poc_parallel.sh), [`run_poc_parallel-collisions.sh`](../../ns3/scratch/collisions_1gw_2eds/run_poc_parallel-collisions.sh) (sweep), [`run_poc_parallel-collisions-adropt.sh`](../../ns3/scratch/collisions_1gw_2eds/run_poc_parallel-collisions-adropt.sh) (with ADRopt), [`run_poc_parallel_extended.sh`](../../ns3/scratch/collisions_1gw_2eds/run_poc_parallel_extended.sh) (distances around 3000 m); single channel: [`run_poc.sh`](../../ns3/scratch/collisions_1gw_2eds_single_channel/run_poc.sh), [`run_poc_parallel.sh`](../../ns3/scratch/collisions_1gw_2eds_single_channel/run_poc_parallel.sh), [`run_poc_parallel-collisions.sh`](../../ns3/scratch/collisions_1gw_2eds_single_channel/run_poc_parallel-collisions.sh) |
| CAPTURE runners | [`run_poc.sh`](../../ns3/scratch/capture_1gw_2eds/run_poc.sh) (one run), [`run_poc_parallel.sh`](../../ns3/scratch/capture_1gw_2eds/run_poc_parallel.sh), [`run_poc_parallel-capture.sh`](../../ns3/scratch/capture_1gw_2eds/run_poc_parallel-capture.sh) (sweep), [`run_poc_parallel-capture-adropt.sh`](../../ns3/scratch/capture_1gw_2eds/run_poc_parallel-capture-adropt.sh) (with ADRopt) |
| All at once | [`ns3/scratch/run-all.sh`](../../ns3/scratch/run-all.sh) `<positions.csv>` (`--all` for every positions file); with analysis: [`ns3/scripts/fastrun-no-adr.sh`](../../ns3/scripts/fastrun-no-adr.sh) |

## FLoRa

| | |
|---|---|
| Configurations | `flora/simulations/examples/omnetpp-scenario-{base,collision,capture}*.ini`; variants with randomness on: [`tools/ned_topology/gen_phy_random_inis.sh`](../../tools/ned_topology/gen_phy_random_inis.sh) |
| Runners | [`flora/simulations/fastrun-no-adr.sh`](../../flora/simulations/fastrun-no-adr.sh), [`run_flora_batch_export_and_analyze.sh`](../../flora/simulations/run_flora_batch_export_and_analyze.sh) |

## Analysis

With [`python3 -m lora_analysis`](../../lora_analysis/README.md):
- ns-3: `phy --scenario base|collision|capture` (the runners call it in the older form
  `--input … --scenario …`) and `pierderi <scenario>_summary.csv` (loss breakdown).
- FLoRa: `phy --sim flora --input <JSON export> --scenario … [--ini …]` (FLoRa's own PHY analyzer,
  `lora_analysis/phy/flora/`) and `pierderi --sim flora <JSON export> --out <dir>`; the batch runner calls
  both after every run.
- `phy_compara`: numerical comparison of both simulators, configuration by configuration.
- `phy_rezultate`: paired outcome figures, through the PHY loaders of `lora_analysis/phy/`.

## Cost and status

- Done for article 1; not part of the ADRopt final campaign.
- The scenarios are deterministic and short.

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S1.
