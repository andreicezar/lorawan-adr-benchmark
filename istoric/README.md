# Historical analyzers and runners

These are the analysis scripts of the early campaigns. The final campaign does not use them (the sets
they read are not part of it), so they were moved out of the active code when the analysis was
condensed into [`lora_analysis/`](../lora_analysis/README.md): the ns-3 ones on 2026-10-13, the
FLoRa ones on 2026-10-14. The scripts left in the root of `~/dev` (the threshold campaign of
September, the chains of runs of June and July) followed on 2026-10-14, when `~/dev` was cleaned up;
they sit in the root of this folder, as they did in `~/dev`. When `~/dev` was reorganized by type
(also 2026-10-14: results in `~/dev/rezultate/`, scripts in `~/dev/scripturi/`, this folder included), the
four scripts that sat inside result folders came here too: the runners of the September FLoRa sets
(`flora_2609/`, `flora_2809/`), the inverse control of the power rule (`verificare_putere/`) and the vector
check (`verify_vec_out/`). All are kept **unchanged** and
**not maintained**; the paths written inside them are those of their time.
- The ns-3 ones ran against the code of 2026-10-12, which is in commit `f35577e1` of the
  `restructurare` branch and in `~/dev/_vechi/comasare_ns3_2026-10-13/`.
- The FLoRa ones ran against the code of 2026-10-13, which is in commit `001f6e3a` and in
  `~/dev/_vechi/comasare_flora_2026-10-14/`.
- The scripts from the root of `~/dev` import nothing: they read the result files directly (awk on the
  summary CSVs) or start the runners.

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
| [`analyze_final20.sh`](analyze_final20.sh) | `~/dev/` | Threshold campaign with FEC, R = 20 (k = 1…60): the delivery plateau, where it breaks, the frames against the arm without the lower bound, the marginal price in frames per recovered packet. | `results/run_fec_t_sweep_20260829_212541`, `…_20260904_085211`, `…_20260904_115402` (present) | `SCENARIOS_CATALOG.md` §14; `ADROPT_REPLICATION_HANDOFF.md` §9c |
| [`analyze_final40.sh`](analyze_final40.sh) | `~/dev/` | The same at R = 40 (k = 1…40, with the tail and the fine block): the test of k_opt ≈ R. | `results/run_fec_t_sweep_20260903_230548`, `…_20260904_071341`, `…_20260904_152653` (present) | same (“direction confirmed, closed form refuted”) |
| [`fit_r40.sh`](fit_r40.sh) | `~/dev/` | Least-squares fit frames(k) = a + b·e^(−ck) at R = 40, without the arm without the lower bound; the fitted asymptote against that measured arm. | `results/run_fec_t_sweep_20260903_230548` (present) | `ADROPT_REPLICATION_HANDOFF.md` §9c |
| [`collapse_test.sh`](collapse_test.sh) | `~/dev/` | Nested-model test: one decay C/R shared by the R = 20 and R = 40 campaigns, against two free decays. | `results/run_fec_t_sweep_20260829_212541`, `…_20260903_230548` (present) | same; the arithmetic of the window is `ns-3-dev/scratch/adropt/chk_9e.py` |

The four threshold scripts write their intermediate files in `/tmp`, as they did in September.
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
| [`verify_vec_out/analyze.py`](verify_vec_out/analyze.py) | `omnet/flora/simulations/verify_vec_out/` | One ADRopt configuration's exported scalars and vectors: delivery from the scalar against its reconstruction from the vector, time on air of the final configuration against the trajectory average; appends to `toa_der_summary.csv` next to itself. | the exports written by `verify_adropt_vectors.sh`, in `~/dev/rezultate/flora/verify_vec_out/` (present) | `ADROPT_REPLICATION_HANDOFF.md` §6 (vector verification) |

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
| [`ned_topology/plot_t_sweep.py`](ned_topology/plot_t_sweep.py) | `ned_topology/` | The threshold t = 0.05 / 0.10 / 0.20 on its own axis (delivery in both simulators, frames in ns-3). | `ned_topology/dense1k_plots_{ns3,flora}/dense1k_summary.txt` (present) | `ADROPT_CHANGELOG.md` (the NbTrans floor arms `nbfloor_t0.05/0.10/0.20`, July); its figure `t_sweep_nbfloor.png` is in `~/dev/_vechi/curatenie_2026-10-14/ned_topology/` |
| [`compare_adropt/compare_simulators.py`](compare_adropt/compare_simulators.py) | `compare_adropt/` | ns-3 against FLoRa against the paper: delivery error and loss against SNR, the plateau against the number of gateways, the threshold SNR per gateway count (`comparison_summary.csv`), from the analysis tables of each simulator. | the June SNR sweeps (`plots/run_snr_20260614_202017`, `analysis_results/json_20260615_023012_adropt_snr_sweep_0900`, no longer present); its June figures are in `~/dev/_vechi/curatenie_2026-10-14/compare_adropt/plots/` | `ADROPT_REPLICATION_HANDOFF.md` §6; replaced by `python3 -m lora_analysis snr` (paper figures with the paper's 0.01 threshold) and `prag` (threshold table with the paper's column) |

## Runners

They start simulations: the chains of runs and the pipeline of June and July, the runners of the September
FLoRa sets. The runners they call
still exist and are documented with their scenarios; these scripts only put them in sequence.

| Script | Former location | What it ran | Log | Recorded in |
|---|---|---|---|---|
| [`chain_ned.sh`](chain_ned.sh) | `~/dev/` | Waited for the ns-3 multi-device sweep (`run_ned_sweep.sh`) to end, then started FLoRa's `fastrun-ned.sh` (June). | `~/dev/ned_chain.log` (no longer present) | `ADROPT_REPLICATION_HANDOFF.md` §4 |
| [`chain_neddist.sh`](chain_neddist.sh) | `~/dev/` | The real-distance multi-device study in both simulators, one after the other (`fastrun-neddist.sh` of each, June). | `neddist_chain.log`, in `~/dev/_vechi/curatenie_2026-10-14/` | `ADROPT_REPLICATION_HANDOFF.md` §5 (multi-ED reference distance) |
| [`chain_channelgrid.sh`](chain_channelgrid.sh) | `~/dev/` | The channel-effects grid in both simulators, one after the other (`fastrun-channelgrid.sh` of each, July). | `channelgrid.log`, same place | `ADROPT_REPLICATION_HANDOFF.md` §5 (channel-effects grid) |
| [`run_full_pipeline.sh`](run_full_pipeline.sh) | `~/dev/` | The PHY pre-validation of article 1 in both simulators: one build, then BASE / COLLISION / CAPTURE in ns-3 and in FLoRa, then the same with ADRopt and FEC (June). | `~/dev/pipeline_<date>.log` (no longer present) | article 1; the scenario runners it calls are listed with the PHY pre-validation |
| [`flora_2609/noapte.sh`](flora_2609/noapte.sh) | `omnet/flora/simulations/flora_2609/` | The FLoRa verification campaign of 2026-09-25/26: four groups one after the other (power and guard, no coding, PERmax 0.25, η with coding), each copied into its folder and analysed. It expects to sit in its result folder. | `noapte.log`, in `~/dev/rezultate/flora/flora_2609/` | `ADROPT_REPLICATION_HANDOFF.md` §9g.5 |
| [`verificare_putere/control.sh`](verificare_putere/control.sh) | `omnet/flora/simulations/redus/verificare_putere/control/` | The inverse control of `tools/verifica_regula_putere.py` (2026-10-05): the same two short runs with the paper's power rule off, so that devices outside (SF7, 1) must appear below 14 dBm; otherwise the check could not tell the rules apart. | its outputs stay in `~/dev/rezultate/flora/redus/verificare_putere/control/` | `ADROPT_HISTORY.md` (the power rule: 26 of 26 in ns-3, 39 of 40 in FLoRa) |
| [`flora_2809/verificare.sh`](flora_2809/verificare.sh) | `omnet/flora/simulations/flora_2809/` | The FLoRa rerun of the verification topology after the fix of 2026-09-28 (NbTrans repetitions lost when the device duty cycle was on): 5 arms × 2 coding modes × 3 repetitions, same inis and seeds as the archive. It expects to sit in its result folder. | `verificare.log`, in `~/dev/rezultate/flora/flora_2809/` | `ADROPT_HISTORY.md` (verification topology) |
