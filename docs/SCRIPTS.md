# Scripts and configuration

One line per script: what it runs or computes. Runners launch simulations; analyzers only read
results. Paths inside the scripts refer to the working tree at `~/dev` (see the README). For the same
scripts grouped by scenario, with setup, results and run times, see
[scenarios/README.md](../scenarios/README.md).
"Final campaign" means the October 2026 runs under EU conditions: 1% device duty cycle, one ADRopt
decision every 20 frames, the same propagation model in both simulators.

## Repository

| Script | Purpose |
|---|---|
| `sync_from_dev.sh` | Refreshes this repository from `~/dev`: code and scripts only, no results, no build outputs. |
| `install.sh` | Installs the ns-3 part (LoRaWAN module, scenarios, helpers), the FLoRa part (sources, simulations) or both into simulator trees you already have, after checking their versions (ns-3.45 or 3.46.1; flora-1.1.0 with INET 4.4.x and OMNeT++ 6.x). Moves what it replaces to `<tree>/.lorawan-adr-benchmark/backup/`, links the analysis package, and builds with `--build` (in an ns-3 tree configured with only some modules, it adds lorawan, config-store and wifi). With `--flora-reala DIR` it also installs the FLoRa build of the Glasgow runs into a folder of its own: FLoRa's project files and `flora/src`, with `flora/reala/src/` copied over it. `--check` only reports. |
| `ns3/install.sh` | The former ns-3 installer, kept as a wrapper: `bash install.sh --ns3 <tree> [--link]`. |

## Analysis package (`lora_analysis/`)

The single source of the Python analyses of both simulators: one reader per simulator (`ns3.py`,
`flora.py`), one set of statistics (`stats.py`: σ, step, two-simulator verdict, SNR threshold, 99 % CI),
the LoRa formulas (`lora.py`), and one module per analysis and per comparison. Every scenario calls only
the analyses it needs, with `python3 -m lora_analysis <analysis>` from the ns-3 root and
`python3 -m lora_analysis <analysis> --sim flora` from `flora/simulations/` (where `lora_analysis` is a
link to the package). Details and the mapping from the former scripts:
[lora_analysis/README.md](../lora_analysis/README.md).

| Analysis | Purpose |
|---|---|
| `snr` | SNR sweep: error and loss against SNR per gateway count, the paper's figures 3–4 with 99 % CI, FER per SF (FLoRa: from the JSON export). |
| `ned` | Multi-device studies: delivery against the number of devices, per SNR or distance. |
| `phy` | PHY pre-validation (article 1): BASE / COLLISION / CAPTURE figures, tables and reports (FLoRa: its own analyzer, `lora_analysis/phy/flora/`). |
| `pierderi` | PHY / MAC loss breakdown of a PHY scenario. |
| `celula` | One run of the dense cell, the verification topology or the fleet join: delivery per variant, final SF, NbTrans, ADR commands (FLoRa: the folder of `.sca` files). |
| `cauze` | Loss causes at the gateway, frame accounting, regression against a reference campaign, the effect of power (ns-3). |
| `putere` | How devices reach 14 dBm, from the configuration log (`ED_CONFIG_LOG=1`; ns-3). |
| `campanii` | The same variants in two campaigns: delivery, energy, share at 14 dBm, bit identity (ns-3). |
| `repetitii` | FLoRa: the NbTrans repetitions are transmitted (physical transmissions per packet, per arm). |

| Scenarios from the literature | Purpose |
|---|---|
| `agricol` | Agricultural field (FLoRa): every stage against the paper's figures; delivery, ADR gain, energy per ED, GW collisions, ED pushed out of or brought into coverage. |
| `agricol_ns3` | Agricultural field in ns-3: `--camp` exports the fields of the FLoRa runs without ADR as ns-3 topologies; `--etapa` compares ns-3 with FLoRa on the same field and with the paper, ED by ED. |
| `downlink_diag` | FLoRa runs with the diagnostic library (agricultural stage `diag`): every ADR command, step by step from the server to the ED's MAC, and the signals that take the ED receiver over. |
| `citoni` | Glasgow deployment, both simulators: per-ED PDR against the measured Table I and the authors' Fig. 5, the paper's mean \|ΔPDR\| per ED, PDR per group, GW–ED pairs, the fate of FLoRa's packets. |
| `garlisi` | Water meters, both simulators: delivery per arm, rate and regime, over the whole run and its second half, against Fig. 9-b; the checks of the probe. |

`date_reale.py` holds the published data of the Glasgow paper (Tables I–II transcribed, Figs. 2–5
digitized); `umbrire.py` is the Python twin of the deterministic correlated shadowing of both simulators.

| Comparison of the two simulators | Purpose |
|---|---|
| `pasi` | The ADRopt correction chain step by step, with and without FEC (`--set p2p3`, `p5`, `putere`, `verificare_putere`, `permax`). |
| `eta` | η sweep: delivery gain over η = 0 and frame cost, with and without FEC. |
| `prag` | The 0.99 delivery threshold with the old and the paper's decision cadence (or a reference against a test run). |
| `prag_fara_codare` | SNR sweep without FEC, one gateway, final conditions (Table I). |
| `garda` | The power guard is inert while the threshold is active (bit-identical runs). |
| `downlink` | The downlink-difference grid: final SF, delivery and commands lost at the gateway per initial SF. |
| `phy_compara` | Numerical cross-simulator comparison of base, collision and capture. |
| `phy_rezultate` | Paired ns-3 / FLoRa outcome figures of collision and capture (article 1). |

The ns-3 runners in `scratch/` keep calling the older form `python3 -m lora_analysis --input <run>
--scenario <scenario>`, which maps onto `phy`, `snr` or `ned`.

## Historical analyzers (`istoric/`)

The analyzers of the early campaigns (the 2026-09-24 energy campaign, the energy tables of the August
FLoRa archive, the July multi-device and channel studies, the August no-FEC sweep, the reduced-cell
calibration, the early paper-figure scripts, and checks whose data no longer exist), kept unchanged and
not maintained. What each computed, on which data and where the
result is recorded: [istoric/README.md](../istoric/README.md).

## ns-3

### Scenario programs (`ns3/scratch/<name>/<name>.cc`)

| Program | Purpose |
|---|---|
| `adropt/adropt.cc` | The ADRopt scenario used by every campaign: SNR sweep, dense cell, verification topology, multi-device distance studies, fleet join, and the agricultural and water-meter scenarios; ADRopt, standard ADR or FLoRa's ADR, with or without inter-packet FEC; every correction is a command-line option. |
| `reale/reale.cc` | Real deployments; the first is the Glasgow network of Citoni et al. 2022: topology and per-ED traffic from a CSV, five traffic modes, deterministic correlated shadowing, the original SX1301 GW sensitivity on request. |
| `base/base.cc` | PHY pre-validation BASE: one device, one gateway; attenuation and sensitivity (article 1). |
| `collisions_1gw_2eds/collisions_1gw_2eds.cc` | PHY pre-validation COLLISION: two devices on the same SF (article 1). |
| `collisions_1gw_2eds_single_channel/…cc` | The COLLISION scenario on a single channel. |
| `capture_1gw_2eds/capture_1gw_2eds.cc` | PHY pre-validation CAPTURE: two devices at different power (article 1). |
| `adr-ttn/adr-ttn.cc` | Standard (TTN) ADR on the topology and channel of the paper's sweep. |
| `adr-example/adr-example.cc` | The module's ADR example, kept as a reference. |
| `adropt-smoke/adropt-smoke.cc` | Smoke test: the Jakes fading attributes used by the scenarios exist in this ns-3. |
| `adropt_compare/adropt_compare.cc` | ADRopt without FEC, three sub-tests for the cross-simulator diagnostic. |
| `common/*.h` | Shared headers of the PHY scenarios: sender application, propagation model, energy setup. |

### ADRopt campaign runners (`ns3/scratch/adropt/`)

| Script | Purpose |
|---|---|
| `run_snr_sweep.sh` | Synthetic Rayleigh SNR sweep of the paper (§VI), full range. |
| `run_snr_prag.sh` | SNR sweep restricted to the DER < 0.01 threshold region: −26…−12 dB in 0.5 dB steps, 1/2/4/8 gateways, FEC, 5 repetitions (final campaign). |
| `run_paper_sweep.sh` | The parameter axes of the paper's reproduction. |
| `run_dense1k_sweep.sh` | Dense urban cell: 1000 devices at frozen positions in a 1 km disc; ADRopt variants and standard ADR. |
| `run_dense1k_redus.sh` | The same cell with the first N devices (reduced cells, final campaign with `MOD=ue`, 100-device campaign). |
| `run_dense1k_realworld.sh` | Fleet join: devices start at SF12 / 14 dBm, no FEC, 1/2/4 gateways. |
| `run_holdout.sh` | Verification topology, initial campaigns. |
| `run_holdout_nou.sh` | Verification topology with frozen corrections (η = 8, t = 0.05), final campaign. |
| `run_ned_sweep.sh` | Multi-device scaling at fixed SNR (co-located devices). |
| `run_ned_dist_sweep.sh` | Multi-device scaling at real distance (the 4 km study). |
| `run_ned_spread_sweep.sh` | Multi-device sweep on a frozen random spread topology. |
| `run_nofec_sweep.sh` | t and η swept separately, without FEC. |
| `run_fec_t_sweep.sh` | Retransmission floor t swept with FEC over two measurement windows (20 and 40 frames). |
| `run_fec_check.sh` | FEC correctness scenario, cross-checked by `istoric/tools/verify_fec_correctness.py` (its outputs no longer exist). |
| `run_poc_parallel-adropt.sh` | Early proof of concept: N devices, K gateways, FEC. |

### Runners of the scenarios from the literature (`ns3/scratch/`)

| Script | Purpose |
|---|---|
| `adropt/run_agricol.sh` | Agricultural field (Yascaribay et al. 2022) on the fields of the FLoRa runs without ADR: stages `proba`, `validare`, `articol`, `exemple`. |
| `adropt/run_garlisi.sh` | Water meters (Garlisi et al. 2021): stages `proba`, `lucrare` (as in the paper) and `ue` (EU rules), Poisson or FLoRa traffic; gives every option of `adropt.cc` and stops if its list differs from the source. |
| `adropt/verifica_neschimbat.sh` | The `adropt` binary gives the same results, bit for bit, after a module change that should change nothing: reruns the agricultural probe and compares the outputs byte by byte. |
| `reale/run_citoni.sh` | Glasgow deployment (Citoni et al. 2022): eight arms, stages `proba` and `complet`; the topologies come from `tools/ned_topology/gen_citoni.py`. |

### PHY pre-validation and other runners (`ns3/scratch/`)

| Script | Purpose |
|---|---|
| `run-all.sh` | Runs every PHY scenario for a positions CSV; `--all` for every positions file. |
| `base/run.sh` | BASE parametric study with MAC and PHY metrics. |
| `base/run_parallel.sh`, `base/run_parallel_base.sh` | BASE sweep in parallel. |
| `base/run_parallel_base_adropt.sh` | BASE with ADRopt and FEC (wrapper of `run_parallel_base.sh`). |
| `base/run_parallel_base_smoke.sh` | Short BASE run, smoke test. |
| `capture_1gw_2eds/run_poc.sh` | One CAPTURE run. |
| `capture_1gw_2eds/run_poc_parallel.sh`, `run_poc_parallel-capture.sh` | CAPTURE sweep over SF and power. |
| `capture_1gw_2eds/run_poc_parallel-capture-adropt.sh` | CAPTURE sweep with ADRopt. |
| `collisions_1gw_2eds/run_poc.sh` | One COLLISION run. |
| `collisions_1gw_2eds/run_poc_parallel.sh`, `run_poc_parallel-collisions.sh` | COLLISION sweep. |
| `collisions_1gw_2eds/run_poc_parallel-collisions-adropt.sh` | COLLISION sweep with ADRopt. |
| `collisions_1gw_2eds/run_poc_parallel_extended.sh` | COLLISION sweep with distances clustered around 3000 m. |
| `collisions_1gw_2eds_single_channel/run_poc*.sh` | The COLLISION runs on a single channel. |
| `adr-ttn/run_ttn_sweep.sh` | Standard-ADR sweep on the paper's topology. |
| `adropt-smoke/run_smoke.sh` | Runs the smoke test. |
| `adropt_compare/run_adropt_compare.sh` | Runs the three sub-tests of the no-FEC diagnostic. |

### Fast-run drivers and helpers (`ns3/scripts/`, installed in the ns-3 root)

| Script | Purpose |
|---|---|
| `fastrun-adropt.sh` | Builds ns-3, runs the ADRopt SNR sweep, then `lora_analysis snr` (plots under `plots/<run_id>`). |
| `fastrun-no-adr.sh` | The same for the PHY scenarios without ADR (base, collision, capture): `lora_analysis phy` and `pierderi`. |
| `fastrun-ned.sh` | Multi-device scaling at fixed SNR, then `lora_analysis ned`. |
| `fastrun-neddist.sh` | Real-distance multi-device study, then `lora_analysis ned`. |
| `fastrun-channelgrid.sh` | Channel-effects grid: the real-distance study under three stochastic channels. |
| `clear_results.sh` | Deletes `results/run_*`, `plots/run_*` and `adropt_results.csv` in the ns-3 root. |

## FLoRa

### Configuration (`flora/simulations/`)

| File | Purpose |
|---|---|
| `omnetpp.ini`, `package.ned` | FLoRa's base configuration and network package. |
| `cloudDelays.xml`, `energyConsumptionParameters.xml` | Network-server delays and the radio energy table. |
| `examples/*.inc` | Shared topology fragments (dense cell, multi-device channel and spread studies). |
| `examples/*.lista` | Run lists read by the batch runners. |

`examples/*.ini`, by family:

| Family | Files | Scenario |
|---|---|---|
| `omnetpp-scenario-{base,collision,capture}*` | 12 | PHY pre-validation (article 1). |
| `adropt_snr*` | 1 | SNR sweep of the paper, full range. |
| `redus_snr*` | 6 | SNR sweep in the threshold region, final campaign (ADRopt, standard, without FEC). |
| `adropt_dense1k*` | 35 | Dense cell, every variant: standard, ADRopt, η, t, power, guard, PERmax. |
| `adropt_dense1k_rw*` | 5 | Fleet join (SF12 / 14 dBm start, no FEC, 1/2/4 gateways). |
| `redus_n{100,250,500,1000}*` | 106 | Copies of the dense-cell configurations with N devices: calibration (250, 500), final campaign (500, 1000), 100-device campaign. |
| `n100*`, `n1000*` | 4 | Run subsets for the FEC-fixed reruns. |
| `adropt_holdout*` | 5 | Verification topology, initial campaigns. |
| `holdout_nou*` | 9 | Verification topology, final campaign. |
| `holdout_n100*` | 9 | Verification topology with 100 devices. |
| `adropt_ned_*` | 9 | Multi-device studies: fixed SNR, real distance, spread topology, channel grid. |
| `redus_ned4km*`, `redus_dlstarv*` | 2 | 4 km study and downlink saturation, final campaign. |
| `adropt_downlink*`, `adropt_fec*`, `fec*`, `adropt_compare*`, `adrttn*` | 5 | Single-purpose checks (downlink starvation, FEC, no-FEC diagnostic, standard ADR). |
| `agricol_*` | 76 | Agricultural field: calibration, probe, validation, diagnostic, unchanged FLoRa 1.3.2, the paper's setup, FLoRa 1.0.0's examples. |
| `citoni_*` | 10 | Glasgow deployment, with `citoni_gw.ini.inc` and `citoni_noduri_{grupuri,tabel}.ini.inc`; they need the `flora/reala/` build. |
| `garlisi_*` | 176 | Water meters: probe, as in the paper, EU rules; Poisson traffic and FLoRa traffic (`_traficflora`), with `garlisi_ed.ini.inc`. |

### Runners (`flora/simulations/`)

| Script | Purpose |
|---|---|
| `run` | Wrapper around `src/run_flora` (opp_run with FLoRa and INET). |
| `run_example_networks.sh` | Runs every `examples/` configuration in Cmdenv. |
| `fastrun-adropt.sh` | Rebuilds FLoRa, runs the ADRopt SNR sweep, then the analysis (`snr --sim flora`, through the batch runner). |
| `fastrun-no-adr.sh` | The same for the PHY scenarios without ADR (`phy` and `pierderi --sim flora`). |
| `fastrun-dense1k.sh` | Dense cell: ADRopt versus standard ADR, 3 repetitions. |
| `fastrun-ned.sh` | Multi-device scaling at fixed SNR (`ned --sim flora`, through the batch runner). |
| `fastrun-neddist.sh` | Real-distance multi-device study. |
| `fastrun-channelgrid.sh` | Channel-effects grid (Rayleigh, shadowing, both). |
| `run_adropt_snr_fixed.sh` | Full 336-run ADRopt SNR sweep with SNR feedback (initial campaigns). |
| `run_all_flora_scenarios.sh` | Re-runs every ADRopt campaign scenario except the PHY ones. |
| `run_flora_batch_export_and_analyze.sh` | Batch pipeline: run, export to JSON, analyze (`phy`, `snr` or `ned` with `--sim flora`, by scenario, and `pierderi`). |
| `integrated_run_and_export.sh` | Runs selected configurations and exports JSON after each run. |
| `complete_export_all_scenarios.sh` | Exports OMNeT++ results to JSON, per scenario. |
| `analyze_all_scenarios.sh` | Runs the right analysis for every scenario of the August re-run (`celula`, `downlink`, `snr`, `ned`). |
| `recover_and_analyze.sh`, `recover_export.sh` | Recovery of the exports and analysis after a failed archive step (August re-run). |
| `verify_adropt_vectors.sh` | One ADRopt SNR point with vector recording, exported to JSON. |
| `ruleaza_redus.sh` | Dense-cell campaigns with N devices (generates the configurations, runs, resumes with `REIA=1`). |
| `ruleaza_redus_holdout.sh` | Verification topology with frozen corrections, final campaign. |
| `ruleaza_redus_ned4km.sh` | 4 km study, final campaign. |
| `ruleaza_redus_snr_prag.sh` | SNR sweep in the threshold region, final campaign. |
| `ruleaza_agricol.sh` | Agricultural field: writes the configurations and runs a stage (`calibrare`, `proba`, `validare`, `diag`, `pristin`, `articol`, `exemple`); `REIA=1` resumes. |
| `ruleaza_citoni.sh` | Glasgow deployment, on the `flora/reala/` build: stages `proba`, `complet`, `diag`, `eroare`. |
| `ruleaza_garlisi.sh` | Water meters: stages `proba`, `lucrare`, `ue`, started through `tools/planificator_memorie.py` within a memory budget. |

### FEC-window fix (`flora/fec128/`)

| Script | Purpose |
|---|---|
| `ruleaza.sh` | Runs the FLoRa sets with the corrected FEC decoder (parts `snr_ue scurte n100 snr_ref dense1000`; `REIA=1` resumes, `DRY_RUN=1` lists). |
| `fec128.py` | Verifies the fix (reruns bit-identical except the decoding scalars; every recovered payload correct) and compares reruns with the archive (reads `.sca` through `lora_analysis.flora.values`). |
| `verifica_repetabilitate.sh` | Control: one multi-device run repeated with the old library and compared with its own archive. |
| `stare.sh` | Progress of the rerun: memory, processes, completed runs per set. |
| `viteza.sh` | Speed of the reruns compared with the original runs. |
| `README.txt` | The bug, the fix and how the fixed tree is built. |

### The Glasgow build (`flora/reala/`)

| File | Purpose |
|---|---|
| `src/` | The sources of the Glasgow build that differ from `flora/src`: traffic groups (`SimpleLoRaApp`), correlated shadowing (`LoRaLogNormalShadowing`) and the `LoRaMac` from before the water-meter options. `install.sh --flora-reala DIR` copies them over a copy of `flora/src` and, with `--build`, builds it ([scenarios/glasgow](../scenarios/glasgow/README.md#flora)). |
| `README.txt` | What the build adds and lacks, and how it was checked against `flora/src`. |

### Analysis

Since 2026-10-14 the FLoRa analyses are commands of `lora_analysis` (`--sim flora`, above); the former
`flora/simulations/flora_analysis/` package is gone, its PHY analyzer is `lora_analysis/phy/flora/`.

## Cross-simulator tools (`tools/`)

### Campaign runners (both simulators)

| Script | Purpose |
|---|---|
| `ruleaza_ue.sh` | The final campaign under EU conditions (1% duty cycle, ADRopt budget), both simulators. |
| `ruleaza_p5.sh` | ADRopt with the 1% budget on the verification topology. |
| `ruleaza_putere_permax.sh` | Power, guard and PERmax campaigns under final conditions. |
| `ruleaza_scurte.sh` | The short campaigns under final conditions. |
| `ruleaza_actualizare.sh` | Remaining figures rerun under final conditions (power, 4 km, fleet join, energy). |
| `porneste_actualizare.ps1` | Windows launcher for `ruleaza_actualizare.sh` that keeps the computer awake while it runs. |
| `ruleaza_n100.sh` | ns-3 side of the 100-device campaign. |
| `agricol_continua.sh` | Agricultural field, overnight: waits until no simulation runs, runs the FLoRa stages and then the ns-3 ones (with `REIA=1`), writes the reports, and can shut the computer down. |
| `agricol_opreste_dupa.sh` | Stops the running agricultural FLoRa stage cleanly once all its runs with a given N have started. |
| `agricol_reporneste.sh` | Stops the `agricol_continua.sh` chain without killing a simulation, so it can be started again with other settings. |
| `planificator_memorie.py` | Starts runs like GNU parallel, within a memory budget; watches each run's memory and progress and postpones the newest run if the sum would exceed the budget (FLoRa, water meters). |

### Analysis runners (read results only)

The comparisons of the two simulators are commands of `lora_analysis` (above); these runners call them
and the analyses for every scenario.

| Script | Purpose |
|---|---|
| `ruleaza_analizoarele.sh` | Every analysis of every scenario of the final campaign, both simulators. |
| `ruleaza_analizoarele_n100.sh` | The analyzers of the 100-device campaign and of the FEC-fixed FLoRa sets. |
| `exporta_json_flora.sh` | JSON export of every `.sca` in a FLoRa folder, input for `snr` / `ned --sim flora`. |

### Project history (`docs/ADROPT_HISTORY.md`)

| Script | Purpose |
|---|---|
| `build_history.py` | Builds `docs/ADROPT_HISTORY.md` from the results. |
| `history_data.py` | Recomputes every scenario from the raw data of both simulators (`history_data.json`). |
| `history_text.py` | The history's text; its numbers come from `build_history.py`. |
| `history_s14.py`, `history_s15.py` | Sections S14 (remaining figures under final conditions) and S15–S16 (FEC-window fix, 100-device campaign). |

### Checks

| Script | Purpose |
|---|---|
| `verifica_regula_putere.py` | The paper's power rule applies in both implementations (short run). |
| `verifica_repetabilitate_flora.sh` | FLoRa repeatability: the same run, repeated. |
| `verifica_parametri/verifica.py` | Water meters: every parameter of every run is set explicitly or is a reviewed default (`implicite_flora.tsv`, `implicite_ns3.tsv`); both runners call it at the end. |

## Topologies and configuration generators (`tools/ned_topology/`)

| Script or file | Purpose |
|---|---|
| `make_template.py` | The canonical frozen topology of the multi-device study. |
| `gen_spread_topology.py` | Frozen random spread topology (heterogeneous links). |
| `*_topology.{json,csv}`, `*.ini.inc` | The topologies (dense cell, verification, spread, template) as positions and configuration fragments. |
| `gen_redus_inis.py` | Dense-cell FLoRa configurations with N devices (calibration, final campaign). |
| `gen_eta_inis.py` | Dense-cell configurations of the η plan. |
| `gen_holdout_inis.sh`, `gen_holdout_nou_inis.py` | Verification-topology configurations (initial, final). |
| `gen_rw_inis.sh` | Fleet-join configurations. |
| `gen_snr_prag_ini.py` | SNR sweep in the threshold region. |
| `gen_ned4km_ue_ini.py` | 4 km study, final conditions. |
| `gen_dlstarv_ue_ini.py` | Downlink saturation, final conditions. |
| `gen_n100_inis.py` | The 100-device campaign. |
| `gen_phy_random_inis.sh` | PHY pre-validation configurations with randomness on. |
| `gen_agricol_inis.py` | Agricultural field: the FLoRa configurations and run lists of every stage. |
| `gen_citoni.py` | Glasgow deployment: the rebuilt topology, the ns-3 topology CSVs (`scratch/reale/citoni/`) and the FLoRa configurations. |
| `citoni_digitizare/` | Digitization of the Glasgow paper's map and figures (GW positions, ED distances, simulated PDR); the values are in `lora_analysis/date_reale.py`. |
| `gen_garlisi.py`, `garlisi_topologie.{csv,json}` | Water meters: the common topology from the paper's RSSI histogram, the FLoRa configurations and the run list. |

## Result loaders (`tools/data/`)

| Script | Purpose |
|---|---|
| `date_ue.py` | Loads the final-campaign results of both simulators (folders, statistics, steps, verdicts); used by the analyzers and the history. |
| `date_n100.py` | Points `date_ue.py` at the 100-device campaign folders. |
| `date_fec128.py` | Overlay used by the article: FLoRa runs with coding taken from the reruns with the corrected FEC decoder (`<set>_fec128`). |
| `date_plasa.py` | Overlay used by the article: on the verification topology, the ns-3 coded arms without power control from the rerun with the faithful fallback. |

## Downlink difference (`tools/downlink_starvation/`)

| Script | Purpose |
|---|---|
| `reproduce.sh` | Reproduces the ns-3 / FLoRa downlink difference over every initial SF (18 + 18 configurations), then prints the grid (`python3 -m lora_analysis downlink`). |
| `reproduce_ue.sh` | The same grid under final conditions. |
| `README.md` | The mechanism and how to read the grid. |

## Article 2 (`tools/articol_2/`)

The article's documents are built from generators of the working tree that are not in this repository; these
scripts check them and export the article's data.

| Script | Purpose |
|---|---|
| `exporta_date.py` | Exports the per-run data behind every figure and table into `data/articol_2/` (CSV, README, SHA256SUMS), from the raw outputs, with both overlays applied. |
| `cifre.py` | Prints the article's numbers that do not come straight from `date_ue.py` (steps with sigma, energy, NbTrans, SNR thresholds, 4 km, commands received in FLoRa). |
| `proba.sh` | Builds every document of the article into a separate folder and checks it, without touching the originals. |
| `verifica.py` | Checks that the documents hold no superseded value and every new one. |
| `prezentare.py` | Helper for the English deck's translation table. |
