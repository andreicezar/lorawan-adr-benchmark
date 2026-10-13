# lora_analysis

The single source of the project's Python analysis code. It holds the ns-3 analyses now; the FLoRa
analyses (today in `flora/simulations/flora_analysis/`) and the ns-3 / FLoRa comparisons (today in
`tools/`) move here next.

Each scenario calls only the analyses it needs, through one command:

```bash
python3 -m lora_analysis <analysis> [options]      # python3 -m lora_analysis <analysis> --help
```

## Layout

| File | What it does |
|---|---|
| `ns3.py` | The only reader of ns-3 results: run summaries, `_nodes.csv`, the `edcfg/` configuration log, SNR and multi-device sweeps, the downlink-starvation runs. |
| `stats.py` | Every statistic of the comparisons: σ, the step between two variants, the two-simulator verdict, the SNR threshold, the 99 % confidence interval. |
| `lora.py` | LoRa formulas: time on air, the FLoRa and ns-3 transmit-current models. |
| `config.py`, `config_extractor.py` | PHY constants and the configuration of a post-run analysis. Only the PHY scenarios read `simulation_config.json` or create it if missing. |
| `phy/` | The PHY scenarios of article 1 (BASE / COLLISION / CAPTURE): loaders, metrics, figures, tables, reports, the loss breakdown. |
| `snr.py`, `ned.py`, `celula.py`, `cauze.py`, `putere.py`, `campanii.py` | One analysis each (below). |
| `cli.py` | The command line. |

Importing the package does not load matplotlib, so scripts that only need numbers stay fast:

```python
import sys; sys.path.insert(0, "/home/andrei/dev")
from lora_analysis import ns3, stats

arms = ns3.arms(["results_redus/run_dense1k_n1000_ue_plflora_final_20261003_125429"])
s = stats.step(arms["adropt_eta8"], arms["adropt"])      # {"d", "s", "tx", "e", "ident"}
```

## Analyses

| Command | Scenario | Input | Output |
|---|---|---|---|
| `snr` | SNR sweep | `--input <run_snr_*>` | Error and loss against SNR per gateway count, the paper's figures 3–4 (99 % CI), FER per SF, `adropt_analysis.csv` |
| `ned` | Multi-device studies | `--input <run_ned*>` | Delivery against the number of devices, per SNR or distance; `ned_summary.csv` |
| `phy` | PHY pre-validation | `--input <run> --scenario base\|collision\|capture` | Article 1 figures, tables and report per propagation model |
| `pierderi` | PHY pre-validation | `<scenario>_summary.csv --output <dir>` | PHY / MAC loss breakdown |
| `celula` | Dense cell, verification topology, fleet join | `--run <run>` | Delivery per variant, final SF, NbTrans, ADR commands, SF against distance; `dense1k_summary.txt` |
| `cauze` | Dense cell, verification topology | `--run <run> [--ref <run> ...]` | Regression against a reference campaign, frame accounting at the gateway, loss causes, the effect of power |
| `putere` | Dense cell (power) | `--run <run> [--ref <run>]` | How devices reach 14 dBm, from the `edcfg/` log |
| `campanii` | Any | `--a <run> --b <run>` | The same variants in two campaigns: delivery, energy, share at 14 dBm, bit identity |

`snr`, `ned` and `phy` write to `plots/<input folder name>` unless `--output` is given. The analyses
are run from the ns-3 root, where `lora_analysis` is a link to this package (`ns3/install.sh`
creates it in a fresh ns-3 tree).

The older form used by the ns-3 runners in `scratch/` and `fastrun-*.sh` still works:

```bash
python3 -m lora_analysis --input <run> --scenario base|collision|capture|adropt|adrttn|ned|auto [--output <dir>] [--profile ...]
```

Here `adropt` / `adrttn` select `snr`, `ned` selects `ned`, base / collision / capture select `phy`,
and `auto` guesses the scenario.

## Conventions (the same in every analysis)

- **Delivery:** `der_extr` as computed by the simulator. With coding it is source packets recovered by
  the decoder over source packets sent.
- **Frames:** physical transmissions, the sum of `sentPackets` in `_nodes.csv`. Not `mac_sent`: the
  ns-3 tracker keeps packets by pointer and repetitions 2…NbTrans reuse the same copy, so `mac_sent`
  counts at most two transmissions per packet.
- **Energy:** joules per device, with the transmit current from the FLoRa table.
  - Runs from 2026-10-05 onward write `energyTxFloraJ`, so the energy is exact.
  - Older runs are converted at the final power, which is exact only where the power never changed.
- **σ:** the difference of the means divided by s_p·√(2/n), with s_p = √((s_a² + s_b²)/2) and n the
  smaller number of repetitions.
- **Verdict:** a step is significant if |σ| ≥ 3. It reproduces if it is significant in both
  simulators with the same sign.
- **Identical runs:** same seeds give the same `der_extr`, `mac_sent` and `mac_received`.

## Who calls it

**Per scenario, all analyses at once:**
- [`tools/ruleaza_analizoarele.sh`](../tools/ruleaza_analizoarele.sh): final campaign.
- [`tools/ruleaza_analizoarele_n100.sh`](../tools/ruleaza_analizoarele_n100.sh): the 100-device campaign.

**After each run:** the ns-3 runners in `scratch/` (`phy` and `pierderi`, in the older form) and
`fastrun-*.sh` (`snr`, `ned`, `phy`).

**Through `ns3` and `stats`:**
- The two-simulator comparisons in `tools/`: `p2_steps.py`, `eta_sweep.py`, `compare_snr_prag.py`,
  `snr_fara_fec.py`, `verifica_garda_inerta.py` and `verifica_regula_putere.py`.
- The project history: `history_data.py`, `build_history.py`, `history_s14.py`, `history_s15.py`.
- The result loaders that feed the documents: `articol_2/date_ue.py` (in the repository
  `tools/data/date_ue.py`) and `articol_2/date_bilant.py`.
- `downlink_starvation/analyze.py`.
- Through `phy/loaders`: the article 1 figure scripts and `tools/compare_outcome_figs.py`.

## Where the former scripts went (2026-10-13)

| Before | Now |
|---|---|
| `lora_analysis/analyze_dense1k.py` | `celula.py` (`python3 -m lora_analysis celula --run …`) |
| `lora_analysis/analyze_loss_causes.py` | `cauze.py` |
| `lora_analysis/analyze_tp_ratchet.py <run>` | `putere.py` (`--run <run>`) |
| `lora_analysis/compare_campaigns.py` | `campanii.py` |
| `lora_analysis/core.py` | `cli.py` (dispatch), `snr.py`, `ned.py`, `phy/core.py` |
| `lora_analysis/paper_figures.py` | `snr.py` (`paper_figures`) |
| `lora_analysis/loaders/adropt_loader.py`, `frame_log_loader.py` | `ns3.table`, `ns3.frame_log` |
| `lora_analysis/{loaders,metrics,plots,exporters}/`, `packet_loss_breakdown.py` | `phy/` |
| `tools/history_data.ns3_rep`, `articol_2/date_bilant._ns3_run` | `ns3.run`, `ns3.energy` |
| σ, step, verdict, threshold, time on air in `tools/` and `articol_2/` | `stats.py`, `lora.py` |
| `analyze_energy.py`, `diag_undershoot.py`, `paper_plots.py`, `check_der.py`, `chk_9e.py`, `fit_nofec_sweep.py`, `compare_redus.py`, the July scripts in `ned_topology/` | [`istoric/`](../istoric/README.md), unchanged |

**Behaviour changes** (everything else was compared with the former scripts on every final-campaign
set and is identical, figures pixel for pixel):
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
