# Historical analyzers

These are the analysis scripts of the early campaigns. The final campaign does not use them (the sets
they read are not part of it), so they were moved out of the active code on 2026-10-13, when the
analysis was condensed into [`lora_analysis/`](../lora_analysis/README.md). They are kept
**unchanged** and **not maintained**. Each one ran against the code of 2026-10-12, which is in
commit `f35577e1` of the `restructurare` branch and in `~/dev/_vechi/comasare_ns3_2026-10-13/`.
Some imports (`lora_analysis.loaders`, `history_data.ns3_rep`, `build_history.step`) no longer exist
in that form, so a script that needs them must be run from that commit.

The results they produced are recorded in the documents named below, so nothing here has to be rerun.
The former package's own documentation, which describes its structure before 2026-10-13, is kept
next to its scripts: [`lora_analysis/README_pachetul_vechi.md`](lora_analysis/README_pachetul_vechi.md)
and [`lora_analysis/WORKFLOW_DIAGRAMS.md`](lora_analysis/WORKFLOW_DIAGRAMS.md).

## ns-3 only

| Script | Former location | What it computed | Data | Recorded in |
|---|---|---|---|---|
| [`lora_analysis/analyze_energy.py`](lora_analysis/analyze_energy.py) | `ns3/ns-3-dev/lora_analysis/` | Energy campaign of 2026-09-24: regression against the reference campaigns, the step-by-step attribution chains (η = 2 at that time) on the dense cell and the verification topology, the threshold at each PERmax. | `results/run_dense1k_energie_20260924_205132`, `results/run_holdout_20260924_225801` (present) | `ADROPT_CHANGELOG.md` (energy, 2026-09-24); the final energy figures come from `articol_2/date_ue.py` (`energyTxFloraJ`, exact per transmission) |
| [`lora_analysis/diag_undershoot.py`](lora_analysis/diag_undershoot.py) | `ns3/ns-3-dev/lora_analysis/` | ADRopt overshoots its own loss target at 4 km once shadowing is added to Rayleigh fading (channels none / Rayleigh / shadowing / both). | `results/run_neddist_*_2026070*` (present) | `ADROPT_REPLICATION_HANDOFF.md` §7 (shadowing undershoot); the final 4 km scenario is article 2, Fig. 3 |
| [`lora_analysis/paper_plots.py`](lora_analysis/paper_plots.py) | `ns3/ns-3-dev/lora_analysis/` | Paper figures from the June `run_paper_*/paper_sweep.csv` format. Its reference overlay held values not from the paper and was disabled in June. | `run_paper_*` (no longer present) | replaced by `python3 -m lora_analysis snr` (figures 3–4, 99 % CI) |
| [`ns-3-dev/check_der.py`](ns-3-dev/check_der.py) | `ns3/ns-3-dev/` | May sanity check of the ranges of `der_extr` / `der_err` after loading. | `results/run_adropt_20260509_154423` (no longer present) | — |
| [`ns-3-dev/scratch/adropt/chk_9e.py`](ns-3-dev/scratch/adropt/chk_9e.py) | `scratch/adropt/` | Arithmetic of the threshold window: k(θ) = ⌊Rθ/(1−θ)⌋ + 1, the resolution near PER 0.5, the interval of t that selects a given k, the bounds of r and η. | none | `ADROPT_CHANGELOG.md`, `ADROPT_REPLICATION_HANDOFF.md` (threshold derivation) |

## Both simulators

| Script | Former location | What it computed | Data | Recorded in |
|---|---|---|---|---|
| [`tools/fit_nofec_sweep.py`](tools/fit_nofec_sweep.py) | `tools/` | Curves of the August no-FEC sweeps (t through the k it selects, η), candidate forms ranked by adjusted R², with one point held out and predicted. | ns-3 `results/run_nofec_sweep_2026082*` (present); FLoRa `simulations/results/nofec_*.sca` (no longer present) | `ADROPT_CHANGELOG.md` (no-FEC sweep, August) |
| [`tools/compare_redus.py`](tools/compare_redus.py) | `tools/` | Calibration of the reduced cell against the full one: the same 17 claims, verdict and z per claim (13 of 17 kept). | `results_redus/run_dense1k_n250_vechi*`, `n500_vechi*`, `redus/n250_vechi`, `n500_vechi` (present) | `ADROPT_HISTORY.md` S12 |
| [`ned_topology/analyze_ned.py`](ned_topology/analyze_ned.py) | `ned_topology/` | Error against the number of devices, per SNR, both simulators and their overlay. | `results/run_ned*`, FLoRa `json_exports/` (present) | replaced for ns-3 by `python3 -m lora_analysis ned` |
| [`ned_topology/ab_verdict.py`](ned_topology/ab_verdict.py) | `ned_topology/` | A/B on the spread topology (η = 2 against ADRopt and ADR-TTN, Rayleigh + shadowing): extraction and an airtime proxy. | `results/run_nedspread_*`, FLoRa `json_exports/json_20260705_*` (present) | `ADROPT_REPLICATION_HANDOFF.md` (spread topology, 2026-07-05) |
| [`ned_topology/compare_spread.py`](ned_topology/compare_spread.py) | `ned_topology/` | Extraction pivots (devices × gateways) of the two simulators on the spread topology. | the `ned_summary.csv` of both analyzers (present) | same |
| [`ned_topology/verify_channel_grid.py`](ned_topology/verify_channel_grid.py) | `ned_topology/` | Checks of the channel-effects grid: run counts, variation across repetitions, the channel actually applied, extraction against ns-3. | `results/run_neddist_{ray,shadow,both}_*`, FLoRa `json_exports/json_20260705_091125_*` (present) | `ADROPT_REPLICATION_HANDOFF.md` (channel-effects grid, 2026-07-05) |
| [`ned_topology/check_legend_parity.py`](ned_topology/check_legend_parity.py) | `ned_topology/` | The multi-device figures of the two analyzers use the same colours, line styles and markers. | two `ned_summary.csv` given on the command line | the figure code is now one (`lora_analysis/ned.py`) |
| [`ned_topology/plot_t_sweep.py`](ned_topology/plot_t_sweep.py) | `ned_topology/` | The threshold t = 0.05 / 0.10 / 0.20 on its own axis (delivery in both simulators, frames in ns-3). | `ned_topology/dense1k_plots_{ns3,flora}/dense1k_summary.txt` (present) | `ADROPT_CHANGELOG.md` (the NbTrans floor arms `nbfloor_t0.05/0.10/0.20`, July) |
