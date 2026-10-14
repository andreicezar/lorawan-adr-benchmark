# lora_analysis

The single source of the project's Python analysis code, for both simulators: ns-3 since 2026-10-13,
FLoRa since 2026-10-14. The ns-3 / FLoRa comparisons are commands of the same package.

Each scenario calls only the analyses it needs, through one command:

```bash
python3 -m lora_analysis <analysis> [--sim ns3|flora] [options]      # python3 -m lora_analysis <analysis> --help
```

`--sim flora` reads the FLoRa results with the same code and draws the same figures; the default is ns-3.

## Layout

| File | What it does |
|---|---|
| `ns3.py` | The only reader of ns-3 results: run summaries, `_nodes.csv`, the `edcfg/` configuration log, SNR and multi-device sweeps, frame logs, the downlink-starvation runs. |
| `flora.py` | The only reader of FLoRa results: the `.sca` files (scalars, parameters, per-device settings, energy, physical transmissions, the arm names), the SNR / multi-device / downlink-starvation sweeps, and the JSON exports (`table`, the application vectors). |
| `stats.py` | Every statistic of the comparisons: σ, the step between two variants, the two-simulator verdict, the SNR threshold, the 99 % confidence interval. |
| `lora.py` | LoRa formulas: time on air, the FLoRa and ns-3 transmit-current models. |
| `config.py`, `config_extractor.py` | PHY constants and the configuration of a post-run analysis. Only the ns-3 PHY scenarios read `simulation_config.json` or create it if missing. |
| `phy/` | The PHY scenarios of article 1 (BASE / COLLISION / CAPTURE) for ns-3: loaders, metrics, figures, tables, reports, the loss breakdown. |
| `phy/flora/` | The FLoRa PHY analyzer, moved unchanged from `flora/simulations/flora_analysis/` (its own loaders, metrics, figures, CLI options). |
| `phy/compara.py`, `phy/rezultate.py` | The two article 1 comparisons of the simulators. |
| `snr.py`, `ned.py`, `celula.py`, `cauze.py`, `putere.py`, `campanii.py`, `repetitii.py` | One analysis each (below). |
| `pasi.py`, `eta.py`, `prag.py`, `prag_fara_codare.py`, `garda.py`, `downlink.py` | One comparison each (below). |
| `cli.py` | The command line. |

Importing the package does not load matplotlib, so scripts that only need numbers stay fast:

```python
import sys; sys.path.insert(0, "/home/andrei/dev/scripturi")
from lora_analysis import flora, ns3, stats

n3 = ns3.arms(["results_redus/run_dense1k_n1000_ue_plflora_final_20261003_125429"])
fl = flora.arms("/home/andrei/dev/rezultate/flora/redus/n1000_ue")
s = stats.step(n3["adropt_eta8"], n3["adropt"])      # {"d", "s", "tx", "e", "ident"}
```

## Analyses of a run

| Command | Scenario | Input (ns-3 / `--sim flora`) | Output |
|---|---|---|---|
| `snr` | SNR sweep | `--input <run_snr_*>` / `--input <JSON export>` | Error and loss against SNR per gateway count, the paper's figures 3–4 (99 % CI), FER per SF, `<scenario>_analysis.csv`, `<scenario>_report.md` |
| `ned` | Multi-device studies | `--input <run_ned*>` / `--input <JSON export>` | Delivery against the number of devices, per SNR or distance; `ned_summary.csv` |
| `phy` | PHY pre-validation | `--input <run> --scenario base\|collision\|capture` / `--input <JSON export> --scenario ... [--ini ...]` | Article 1 figures, tables and report per propagation model |
| `pierderi` | PHY pre-validation | `<scenario>_summary.csv --output <dir>` / `<JSON export> --out <dir>` | PHY / MAC loss breakdown |
| `celula` | Dense cell, verification topology, fleet join | `--run <run>` / `--run <folder with .sca> --scenario dense1k\|holdout\|rw [--etichete-ns3] [--brate ...]` | Delivery per variant, final SF, NbTrans, ADR commands, SF against distance; `dense1k_summary.txt` (each simulator's columns) |
| `cauze` | Dense cell, verification topology (ns-3) | `--run <run> [--ref <run> ...]` | Regression against a reference campaign, frame accounting at the gateway, loss causes, the effect of power |
| `putere` | Dense cell, power (ns-3) | `--run <run> [--ref <run>]` | How devices reach 14 dBm, from the `edcfg/` log |
| `campanii` | Any (ns-3) | `--a <run> --b <run>` | The same variants in two campaigns: delivery, energy, share at 14 dBm, bit identity |
| `repetitii` | Any (FLoRa) | `<folder with .sca> ...` | Do the NbTrans repetitions go on air? Physical transmissions per packet per arm; exit code 1 if an arm has NbTrans > 1 without them |

`snr`, `ned` and `phy` write to `plots/<input folder name>` unless `--output` is given. `celula --sim
flora` without `--run` reads `simulations/results`; its default output depends on `--scenario`
(`ned_topology/<scenario>_plots_flora`, as before).

## Comparisons of the two simulators

| Command | Question | Input |
|---|---|---|
| `pasi` | The ADRopt correction chain, step by step (P2 / P3 / P5 / power / PERmax) | `--ns3 <runs> --flora <folder with .sca> [--set ...]` |
| `eta` | The η sweep: gain over η = 0 | `--ns3 <runs> --flora <folder>` |
| `prag` | The SNR delivery threshold 0.99 (figure 2): reference against the new run | `--ns3-nou <runs> --flora-nou <folder> [--metoda adrttn] [--ref-ns3 ... --ref-flora ...]` |
| `prag_fara_codare` | Table I without coding: SNR threshold and mean error at SNR ≥ 0 dB | the final-campaign folders |
| `garda` | The power guard is inert with the threshold active (bit identity) | the final-campaign folders; exit code 1 if not identical |
| `downlink` | Downlink starvation: final SF, delivery, commands lost at the gateway, per initial SF | `--flora <folder> --ns3 <folder>` |
| `phy_compara` | Article 1: the PHY scenarios cell by cell (DER, PLR, sent, received) | the latest runs, or `--ns3-*-dir` / `--flora-*-dir` |
| `phy_rezultate` | Article 1: the paired outcome figures of collision and capture | the article runs, `--lang ro\|en`, `--out <dir>` |

## Where it runs

- From the ns-3 root, where `lora_analysis` is a link to this package (`ns3/install.sh` creates it in a
  fresh ns-3 tree).
- From `omnet/flora/simulations`, where `lora_analysis` is a link too (relative folders such as
  `redus/n1000_ue` are then the same as before; in `~/dev` they are links to `~/dev/rezultate/flora/`).
- From anywhere else with `PYTHONPATH` set to the folder that holds the package (in `~/dev`:
  `PYTHONPATH=/home/andrei/dev/scripturi`).

In `~/dev` the package reads the results from `~/dev/rezultate/` (`flora.REZ`, `ns3` run folders under
`rezultate/ns3/`); `flora.SIM` is the FLoRa folder with the inis and the runners.

The older form used by the ns-3 runners in `scratch/` and `fastrun-*.sh` still works:

```bash
python3 -m lora_analysis --input <run> --scenario base|collision|capture|adropt|adrttn|ned|auto [--output <dir>] [--profile ...]
```

Here `adropt` / `adrttn` select `snr`, `ned` selects `ned`, base / collision / capture select `phy`,
and `auto` guesses the scenario.

## Conventions (the same in every analysis)

- **Delivery:** as computed by the simulator. With coding it is source packets recovered by the decoder
  over source packets sent.
  - ns-3: `der_extr`.
  - FLoRa: `LoRa_NS_DER_after_FEC_gf256` with coding, otherwise `LoRa_NS_DER`.
- **Frames:** physical transmissions.
  - ns-3: the sum of `sentPackets` in `_nodes.csv`. Not `mac_sent`: the tracker keeps packets by pointer
    and repetitions 2…NbTrans reuse the same copy, so `mac_sent` counts at most two transmissions per
    packet.
  - FLoRa: the sum of `numSent` of `LoRaNic.mac` over the devices.
- **Energy:** joules per device.
  - ns-3: with the transmit current from the FLoRa table. Runs from 2026-10-05 onward write
    `energyTxFloraJ`, so the energy is exact; older runs are converted at the final power, which is exact
    only where the power never changed.
  - FLoRa: `totalEnergyConsumed` of each device.
- **Arm names:** the ns-3 names; FLoRa files are labelled by `flora.label_of` (from the file name
  without `-rep<k>.sca`).
- **σ:** the difference of the means divided by s_p·√(2/n), with s_p = √((s_a² + s_b²)/2) and n the
  smaller number of repetitions.
- **Verdict:** a step is significant if |σ| ≥ 3. It reproduces if it is significant in both
  simulators with the same sign.
- **Identical runs:** ns-3, same seeds give the same `der_extr`, `mac_sent` and `mac_received`; FLoRa,
  the same scalar lines (`flora.scalar_lines`) or values (`flora.values`).

## Who calls it

**Per scenario, all analyses at once:**
- [`tools/ruleaza_analizoarele.sh`](../tools/ruleaza_analizoarele.sh): final campaign.
- [`tools/ruleaza_analizoarele_n100.sh`](../tools/ruleaza_analizoarele_n100.sh): the 100-device campaign.

**After each run:**
- ns-3: the runners in `scratch/` (`phy` and `pierderi`, in the older form) and `fastrun-*.sh`
  (`snr`, `ned`, `phy`).
- FLoRa: `run_flora_batch_export_and_analyze.sh` (`phy`, `snr`, `ned`, `pierderi` with `--sim flora`),
  `fastrun-ned.sh`, `analyze_all_scenarios.sh`, `recover_and_analyze.sh`, `run_all_flora_scenarios.sh`
  (`celula --sim flora`), `ruleaza_redus_holdout.sh` (`repetitii`), `downlink_starvation/reproduce*.sh`
  (`downlink`).
- The comparison runners in `tools/` (`ruleaza_ue.sh`, `ruleaza_p5.sh`, `ruleaza_putere_permax.sh`,
  `ruleaza_actualizare.sh`, `ruleaza_scurte.sh`): `pasi`, `eta`, `prag`, `prag_fara_codare`, `garda`.

**Through `ns3`, `flora` and `stats`:**
- The project history: `tools/history_data.py`, `build_history.py`, `history_s14.py`, `history_s15.py`.
- The result loaders that feed the documents: `articol_2/date_ue.py` (in the repository
  `tools/data/date_ue.py`) and `articol_2/date_bilant.py`.
- `tools/verifica_regula_putere.py` (it starts two short simulations), `omnet/flora_fec128/fec128.py`
  (`flora.values`).
- Through `phy/loaders` and `phy/flora/loaders`: the article 1 figure scripts and
  `tools/audit_article_figs.py`.

## Where the former scripts went

ns-3, 2026-10-13:

| Before | Now |
|---|---|
| `lora_analysis/analyze_dense1k.py` | `celula.py` (`python3 -m lora_analysis celula --run …`) |
| `lora_analysis/analyze_loss_causes.py` | `cauze.py` |
| `lora_analysis/analyze_tp_ratchet.py <run>` | `putere.py` (`--run <run>`) |
| `lora_analysis/compare_campaigns.py` | `campanii.py` |
| `lora_analysis/core.py` | `cli.py` (dispatch), `snr.py`, `ned.py`, `phy/core.py` |
| `lora_analysis/paper_figures.py` | `snr.py` (`paper_figures`) |
| `lora_analysis/loaders/adropt_loader.py`, `frame_log_loader.py` | `ns3.table`, `ns3.frame_log`, `ns3.fer_bursts` |
| `lora_analysis/{loaders,metrics,plots,exporters}/`, `packet_loss_breakdown.py` | `phy/` |
| `tools/history_data.ns3_rep`, `articol_2/date_bilant._ns3_run` | `ns3.run`, `ns3.energy` |
| σ, step, verdict, threshold, time on air in `tools/` and `articol_2/` | `stats.py`, `lora.py` |
| `analyze_energy.py`, `diag_undershoot.py`, `paper_plots.py`, `check_der.py`, `chk_9e.py`, `fit_nofec_sweep.py`, `compare_redus.py`, the July scripts in `ned_topology/` | [`istoric/`](../istoric/README.md), unchanged |

FLoRa and the comparisons, 2026-10-14:

| Before | Now |
|---|---|
| `python3 -m flora_analysis --scenario adropt\|adrttn` | `snr --sim flora` (`--scenario adropt\|adrttn`) |
| `python3 -m flora_analysis --scenario ned` | `ned --sim flora` |
| `python3 -m flora_analysis --scenario base\|collision\|capture`, its `config.py`, `ini_reader.py`, `loaders/`, `metrics/`, `plots/`, `exporters/` | `phy --sim flora`, `phy/flora/` (unchanged) |
| `flora_analysis/tools/packet_loss_breakdown.py <export> --out <dir>` | `pierderi --sim flora <export> --out <dir>` (`phy/flora/packet_loss_breakdown.py`) |
| `flora_analysis/loaders/adropt_loader.py`, the application-vector reader of `flora_analysis/core.py` | `flora.table`, `flora.fer_bursts` |
| `flora_analysis/analyze_dense1k.py --results <folder> [--etichete-ns3] [--scenario ...] [--brate ...]` | `celula --sim flora --results <folder> ...` (same options; `--run` works too) |
| `flora_analysis/check_nbtrans_tx.py <folder> ...` | `repetitii <folder> ...` (`flora.tx_counts`) |
| `flora_analysis/energy_from_sca.py`: `label_of`, `load` | `flora.label_of`, `flora.energy_arms` |
| `flora_analysis/paper_figures.py` | `snr.py` (`paper_figures`), already the same code |
| `tools/history_data.flora_rep` and the `.sca` parsers of `articol_2/date_ue.py`, `downlink_starvation/analyze.py`, `tools/verifica_regula_putere.py`, `omnet/flora_fec128/fec128.parse` | `flora.run`, `flora.arms`, `flora.snr_points`, `flora.ned_runs`, `flora.dlstarv`, `flora.scalars`, `flora.params`, `flora.values` |
| `tools/p2_steps.py`, `eta_sweep.py`, `compare_snr_prag.py`, `snr_fara_fec.py`, `verifica_garda_inerta.py` | `pasi`, `eta`, `prag`, `prag_fara_codare`, `garda` (same options) |
| `tools/compare_phy_scenarios.py`, `compare_outcome_figs.py` | `phy_compara`, `phy_rezultate` (same options) |
| `downlink_starvation/analyze.py` | `downlink` (same options) |
| `energy_from_sca.py` (the tables of the August archive), `flora_analysis/paper_plots.py`, `simulations/paper_plots.py`, `flora_analysis/tools/inspect_trace_vectors.py`, `tools/flora_radio_frames.py`, `tools/compare_adropt.py`, `tools/verify_fec_correctness.py`, the FLoRa analyzer's `README.md` and `WORKFLOW_DIAGRAMS.md` | [`istoric/`](../istoric/README.md), unchanged |

**Behaviour changes** (everything else was compared with the former scripts on every final-campaign
set and is identical, figures pixel for pixel):

2026-10-13 (ns-3):
- `ns3.table` no longer counts the `_nodes.csv` files of a sweep as runs. Before, an SNR sweep with
  580 runs was loaded as 1160 rows, half of them empty, labelled ADRopt without coding. Two empty
  figures came from those rows and are gone:
  - "PLR without coding" for sweeps that only ran with coding;
  - `*_vs_snr_adropt.png` in standard-ADR sweeps.
- The SNR figures always carry the algorithm in the name: `der_err_vs_snr_adropt.png`,
  `der_err_vs_snr_adrttn.png`, and the same for `plr_vs_snr_*`. A sweep with a single algorithm used
  to write `der_err_vs_snr.png`; the image is the same.
- `snr` and `ned` no longer rewrite `simulation_config.json` in the run folder.
- The fabricated paper reference values (`COUTAUD_REFERENCE`, disabled since June) are gone from
  `config.py`.

2026-10-14 (FLoRa):
- The FLoRa `snr`, `ned` and `celula` figures come from the ns-3 code, so they look like the ns-3 ones.
  The data are the same: every table (`*_analysis.csv`, `*_report.md`, `ned_summary.csv`,
  `dense1k_summary.txt`) is identical byte for byte. At `--dpi 150` (the former FLoRa resolution;
  the package default is 300) every figure whose style did not change came out identical pixel for
  pixel on the final-campaign exports (FER per SF and the burst lengths on a synthetic export: the real
  exports carry no vector values). What changed in the figures:
  - `plr_vs_gateways.png` has one line per device count, not per simulation duration;
  - `der_*_vs_gateways_fec_comparison.png` has the ns-3 markers and sizes and no fixed y-range;
  - `celula` has the ns-3 panel widths, rotated labels and two-decimal bar labels, the simulator in the
    title of the bar chart, and the ns-3 arm labels where the table has them;
  - the SNR figures carry the algorithm in the name, as in ns-3. For standard-ADR sweeps analysed with
    the default scenario, the former FLoRa title read "ADRopt"; it now reads "ADR-TTN".
- The tables kept each simulator's columns (`dense1k_summary.txt` in FLoRa: raw and decoded delivery,
  mean SF / NbTrans / commands, gateway downlink).
- `snr` names its table and summary after the scenario in both simulators, as FLoRa did:
  - with `--scenario adrttn` (`scratch/adr-ttn/run_ttn_sweep.sh`), ns-3 now writes
    `adrttn_analysis.csv` instead of `adropt_analysis.csv`;
  - ns-3 now also writes the summary `<scenario>_report.md`.
- `snr` skips the gateway figures when the table has no gateway count, as FLoRa did (an empty figure
  before). This only occurs in FLoRa exports without the `ngw` iteration variable.
- The FLoRa PHY analyzer is unchanged; only the unused `COUTAUD_REFERENCE` is gone from its `config.py`,
  as in ns-3.
