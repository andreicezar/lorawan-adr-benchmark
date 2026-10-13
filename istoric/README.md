# Historical analyzers

These are the analysis scripts of the early campaigns. The final campaign does not use them (the sets
they read are not part of it), so they were moved out of the active code when the analysis was
condensed into [`lora_analysis/`](../lora_analysis/README.md): the ns-3 ones on 2026-10-13, the
FLoRa ones on 2026-10-14. They are kept **unchanged** and **not maintained**.
- The ns-3 ones ran against the code of 2026-10-12, which is in commit `f35577e1` of the
  `restructurare` branch and in `~/dev/_vechi/comasare_ns3_2026-10-13/`.
- The FLoRa ones ran against the code of 2026-10-13, which is in commit `001f6e3a` and in
  `~/dev/_vechi/comasare_flora_2026-10-14/`.

Some imports (`lora_analysis.loaders`, `history_data.ns3_rep`, `build_history.step`, the whole
`flora_analysis` package) no longer exist in that form, so a script that needs them must be run from
that commit.

The results they produced are recorded in the documents named below, so nothing here has to be rerun.
The former packages' own documentation, which describes their structure before the condensation, is
kept next to their scripts:
- ns-3: [`lora_analysis/README_pachetul_vechi.md`](lora_analysis/README_pachetul_vechi.md),
  [`lora_analysis/WORKFLOW_DIAGRAMS.md`](lora_analysis/WORKFLOW_DIAGRAMS.md);
- FLoRa: [`flora_analysis/README_pachetul_vechi.md`](flora_analysis/README_pachetul_vechi.md),
  [`flora_analysis/WORKFLOW_DIAGRAMS.md`](flora_analysis/WORKFLOW_DIAGRAMS.md).

## ns-3 only

| Script | Former location | What it computed | Data | Recorded in |
|---|---|---|---|---|
| [`lora_analysis/analyze_energy.py`](lora_analysis/analyze_energy.py) | `ns3/ns-3-dev/lora_analysis/` | Energy campaign of 2026-09-24: regression against the reference campaigns, the step-by-step attribution chains (η = 2 at that time) on the dense cell and the verification topology, the threshold at each PERmax. | `results/run_dense1k_energie_20260924_205132`, `results/run_holdout_20260924_225801` (present) | `ADROPT_CHANGELOG.md` (energy, 2026-09-24); the final energy figures come from `articol_2/date_ue.py` (`energyTxFloraJ`, exact per transmission) |
| [`lora_analysis/diag_undershoot.py`](lora_analysis/diag_undershoot.py) | `ns3/ns-3-dev/lora_analysis/` | ADRopt overshoots its own loss target at 4 km once shadowing is added to Rayleigh fading (channels none / Rayleigh / shadowing / both). | `results/run_neddist_*_2026070*` (present) | `ADROPT_REPLICATION_HANDOFF.md` §7 (shadowing undershoot); the final 4 km scenario is article 2, Fig. 3 |
| [`lora_analysis/paper_plots.py`](lora_analysis/paper_plots.py) | `ns3/ns-3-dev/lora_analysis/` | Paper figures from the June `run_paper_*/paper_sweep.csv` format. Its reference overlay held values not from the paper and was disabled in June. | `run_paper_*` (no longer present) | replaced by `python3 -m lora_analysis snr` (figures 3–4, 99 % CI) |
| [`ns-3-dev/check_der.py`](ns-3-dev/check_der.py) | `ns3/ns-3-dev/` | May sanity check of the ranges of `der_extr` / `der_err` after loading. | `results/run_adropt_20260509_154423` (no longer present) | — |
| [`ns-3-dev/scratch/adropt/chk_9e.py`](ns-3-dev/scratch/adropt/chk_9e.py) | `scratch/adropt/` | Arithmetic of the threshold window: k(θ) = ⌊Rθ/(1−θ)⌋ + 1, the resolution near PER 0.5, the interval of t that selects a given k, the bounds of r and η. | none | `ADROPT_CHANGELOG.md`, `ADROPT_REPLICATION_HANDOFF.md` (threshold derivation) |

## FLoRa only

| Script | Former location | What it computed | Data | Recorded in |
|---|---|---|---|---|
| [`flora_analysis/energy_from_sca.py`](flora_analysis/energy_from_sca.py) | `omnet/flora/simulations/flora_analysis/` | Energy of the August archive and of the September verification sets, per arm: delivery, energy per device and per delivered packet, share ending at 14 dBm; the attribution steps of that time (η = 2, power, guard); the bit-identity tests of the inert guard. | `full_rerun_archive_clean/`, `flora_2609/`, `flora_2809/` (present) | `ADROPT_CHANGELOG.md` (energy, 2026-09-24 … 27), `ADROPT_REPLICATION_HANDOFF.md` §9g; its `label_of` and `load` are now `lora_analysis.flora.label_of` / `energy_arms` (used by `articol_2/date_bilant.py`) |
| [`flora_analysis/paper_plots.py`](flora_analysis/paper_plots.py) | `omnet/flora/simulations/flora_analysis/` | Paper figures from the JSON exports, with the reference overlay whose values were not from the paper (disabled in June). | `json_exports/` (present) | replaced by `python3 -m lora_analysis snr --sim flora` (figures 3–4, 99 % CI) |
| [`flora_analysis/paper_plots_simulations.py`](flora_analysis/paper_plots_simulations.py) | `omnet/flora/simulations/paper_plots.py` | An older copy of the same, for the May `adropt_fec_min` exports. | `json_exports/json_202605*` | same |
| [`flora_analysis/inspect_trace_vectors.py`](flora_analysis/inspect_trace_vectors.py) | `omnet/flora/simulations/flora_analysis/tools/` | Which `trace_*` vectors a JSON export holds (a check of the vector export behind the loss breakdown). | any PHY export | the loss breakdown is `python3 -m lora_analysis pierderi --sim flora` |
| [`tools/flora_radio_frames.py`](tools/flora_radio_frames.py) | `tools/` | Frames on air per dense-cell arm of the August archive (`LoRaTransmissionCreated:count` against `LoRa_AppPacketSent:count`). | `full_rerun_archive_clean/` (present) | the physical frames are now `lora_analysis.flora.run` (`tx` = Σ `numSent`) |

## Both simulators

| Script | Former location | What it computed | Data | Recorded in |
|---|---|---|---|---|
| [`tools/compare_adropt.py`](tools/compare_adropt.py) | `tools/` | ADRopt without FEC on the 2-device diagnostic scenario (`adropt_compare.ini`): MAC frames sent and received in each simulator, NoColl / Coll. | ns-3 `results/adropt_compare/`, FLoRa `results/adropt_compare_*.sca` (no longer present) | `ADROPT_REPLICATION_HANDOFF.md` §5 (ADRopt no-FEC compare) |
| [`tools/verify_fec_correctness.py`](tools/verify_fec_correctness.py) | `tools/` | GF(256) FEC parity of the two ports: source frames, recovered packets and delivery equal, full recovery up to the trailing frame. | ns-3 `results/fec_check/`, FLoRa `results/fec_check_*.sca` (no longer present) | `ADROPT_REPLICATION_HANDOFF.md` §3 (`run_fec_check.sh`, the FEC sanity check) |
| [`tools/fit_nofec_sweep.py`](tools/fit_nofec_sweep.py) | `tools/` | Curves of the August no-FEC sweeps (t through the k it selects, η), candidate forms ranked by adjusted R², with one point held out and predicted. | ns-3 `results/run_nofec_sweep_2026082*` (present); FLoRa `simulations/results/nofec_*.sca` (no longer present) | `ADROPT_CHANGELOG.md` (no-FEC sweep, August) |
| [`tools/compare_redus.py`](tools/compare_redus.py) | `tools/` | Calibration of the reduced cell against the full one: the same 17 claims, verdict and z per claim (13 of 17 kept). | `results_redus/run_dense1k_n250_vechi*`, `n500_vechi*`, `redus/n250_vechi`, `n500_vechi` (present) | `ADROPT_HISTORY.md` S12 |
| [`ned_topology/analyze_ned.py`](ned_topology/analyze_ned.py) | `ned_topology/` | Error against the number of devices, per SNR, both simulators and their overlay. | `results/run_ned*`, FLoRa `json_exports/` (present) | replaced by `python3 -m lora_analysis ned` (FLoRa: `--sim flora`), one figure set per simulator |
| [`ned_topology/ab_verdict.py`](ned_topology/ab_verdict.py) | `ned_topology/` | A/B on the spread topology (η = 2 against ADRopt and ADR-TTN, Rayleigh + shadowing): extraction and an airtime proxy. | `results/run_nedspread_*`, FLoRa `json_exports/json_20260705_*` (present) | `ADROPT_REPLICATION_HANDOFF.md` (spread topology, 2026-07-05) |
| [`ned_topology/compare_spread.py`](ned_topology/compare_spread.py) | `ned_topology/` | Extraction pivots (devices × gateways) of the two simulators on the spread topology. | the `ned_summary.csv` of both analyzers (present) | same |
| [`ned_topology/verify_channel_grid.py`](ned_topology/verify_channel_grid.py) | `ned_topology/` | Checks of the channel-effects grid: run counts, variation across repetitions, the channel actually applied, extraction against ns-3. | `results/run_neddist_{ray,shadow,both}_*`, FLoRa `json_exports/json_20260705_091125_*` (present) | `ADROPT_REPLICATION_HANDOFF.md` (channel-effects grid, 2026-07-05) |
| [`ned_topology/check_legend_parity.py`](ned_topology/check_legend_parity.py) | `ned_topology/` | The multi-device figures of the two analyzers use the same colours, line styles and markers. | two `ned_summary.csv` given on the command line | the figure code is now one (`lora_analysis/ned.py`) |
| [`ned_topology/plot_t_sweep.py`](ned_topology/plot_t_sweep.py) | `ned_topology/` | The threshold t = 0.05 / 0.10 / 0.20 on its own axis (delivery in both simulators, frames in ns-3). | `ned_topology/dense1k_plots_{ns3,flora}/dense1k_summary.txt` (present) | `ADROPT_CHANGELOG.md` (the NbTrans floor arms `nbfloor_t0.05/0.10/0.20`, July) |
