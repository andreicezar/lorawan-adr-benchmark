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
| `phy/flora/` | The FLoRa PHY analyzer, moved from `flora/simulations/flora_analysis/` (its own loaders, metrics, figures, CLI options). Since 2026-10-15 its loaders also read FLoRa 1.3's per-device vector names (`Received SeqNo <address>`, ...) and AFLoRa's (TX times from the MAC's `SF node count`, per-device counts from the server's vectors when the `numReceivedFromNode` scalars are missing); the article 1 exports give the same `detailed.csv` as before. |
| `phy/compara.py`, `phy/rezultate.py`, `phy/straturi.py` | The article 1 comparisons: the two simulators, and the FLoRa layers against both. |
| `snr.py`, `ned.py`, `celula.py`, `cauze.py`, `putere.py`, `campanii.py`, `repetitii.py`, `agricol.py` | One analysis each (below). |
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
| `downlink_diag` | FLoRa runs with the diagnostic library `omnet/flora_diag` | `[<folder with .sca> ...]` (default `~/dev/rezultate/flora/agricol/diag`) | D9 and D5 of `documente/DIFERENTE_DE_MODEL_DOWNLINK.md`: every ADR command addressed to an ED, step by step from the server to the MAC (dropped by the GW duty cycle, refused or ignored at the radio, replaced, aborted, deleted by the MAC); the signals that take the ED receiver over (same / other SF, vs sensitivity, power vs the command, measured λ vs 1 − e^(−λT)); uplinks the GW loses or keeps while it transmits; checks that each step closes and ranks the loss causes |
| `agricol` | Agricultural scenario of Yascaribay et al. 2022 (FLoRa; `omnet/flora/simulations/ruleaza_agricol.sh`) | `--etapa calibrare\|proba\|validare\|pristin\|articol\|exemple\|diag [--in <folder>] [--out <folder>] [--rural / --ideal / --gw2]` | Calibration: no-ADR delivery per propagation model and GW placement against the paper, and the generator options for validation. Validation: delivery, ADR gain (FLoRa's ADR max / avg = the paper's, ADR-TTN for comparison; field-corrected), energy per ED, GW collisions against the paper's Figs. 10–14 (`livrare.png`, `energie.png`, `coliziuni.png`), and per ADR arm and N the EDs pushed out of / brought into coverage and the covered EDs that never received a command (against the no-ADR pair on the same field, averaged over repetitions); `pristin` = the same on unmodified FLoRa 1.3.2; `articol` = the paper's scenario (Fig. 9 grid at N = 100, 5 repetitions) and `exemple` = FLoRa 1.0.0's example inis included unchanged (with their shadowing σ 3.57 and without), both as plain 5-run means without the field correction, like the paper, plus the probe checks at N = 100 (same field, the arm's ADR and propagation read back from the `.sca`); `agricol_<etapa>.csv` in `~/dev/rezultate/analize/agricol/<etapa>/` |
| `citoni` | The real Glasgow deployment of Citoni et al. 2022 (20 ED, 15 GW) in ns-3 (`ns3/ns-3-dev/scratch/reale/run_citoni.sh`, program `scratch/reale/reale.cc`) and FLoRa (`omnet/flora/simulations/ruleaza_citoni.sh`, library `omnet/flora_reala`); reconstruction in `documente/CITONI_RECONSTRUCTIE.md`, published data in `date_reale.py` | `--etapa proba\|complet [--out <folder>]` | Per arm, averaged over repetitions: per-ED PDR (unique receptions / app packets, like the paper's MyCounter PDR) against Table I and against the authors' own simulation (Fig. 5, digitized), the paper's metric (mean \|ΔPDR\| per ED; authors 21.3 pp, perfect network 25.14 pp), PDR per group against Fig. 3, GW-ED pairs against Table II, generated / Table I packets (`complet`). `proba`: OK / ATENȚIE checks per run (ns-3 `_parametri.csv`, FLoRa `par` lines: propagation, shadowing seed, traffic modes, duty cycle, channels, ADR; counters; generated vs topology; FLoRa forwarder addresses) and the ns-3 / FLoRa pair per ED. `raport.txt`, `citoni_<etapa>.csv`, `pdr_ed.png` in `~/dev/rezultate/analize/citoni/<etapa>/` |
| `agricol_ns3` | The agricultural scenario in ns-3 (`ns3/ns-3-dev/scratch/adropt/run_agricol.sh`) | `--camp [--etape proba,validare]` or `--etapa proba\|validare\|articol\|exemple [--in <folder>] [--flora <folder>]` | `--camp`: exports each no-ADR FLoRa run's field (ED positions, initial SF / TP) as an ns-3 topology CSV (`~/dev/rezultate/ns3/agricol/campuri/<etapa>/`). `--etapa`: ns-3 delivery per arm and N against FLoRa on the same field and against the paper, gains, ADR commands, final SF / TP, EDs pushed out of coverage, GW outcomes; then ED by ED on the same field: which covered EDs each simulator pushes out, and how many of those pushed out only by ns-3 never received a command in FLoRa (lost commands, D2 / D9). With several repetitions (`articol`, `exemple`): plain means without the field correction, ADR details averaged, the ED-by-ED counts summed |
| `adr_straturi` | Simple ADR scenario on the FLoRa layers (FLoRa; `tools/flora_straturi/ruleaza_adr.sh`) | `[--dir <folder>] [--out <folder>]` | SF, TX power and delivery of each ED over time per variant (`adr_sf_tp_aproape.png`, `adr_sf_tp_departe.png`); the server's SNR against RSSI per SF and the first command the server rule gives each ED (`adr_rezumat.txt`) |
| `durate` | Every past run (both simulators) | `[--rezultate <folder>] [--out <folder>]` | Durations of the runs made before the timer (`tools/cronometru.sh`), rebuilt from the result files, per simulation in both simulators: FLoRa (start in the `.sca` header, end = file time) and ns-3 (start = creation time of `logs/<simulation>.log`, end = time of `summaries/<simulation>.csv`); copies and mass rewrites of archives excluded. `durate_estimate.tsv` (one row per simulation) and `durate_estimate.txt` (per ED count, and per folder / run with span, active time, batches and the sum of durations) in `~/dev/rezultate/` |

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
| `phy_straturi` | Article 1 on the FLoRa layers (1.3.2, AFLoRa original, 1.3.2 + AFLoRa, + our corrections): DER and outcomes per cell against the article's FLoRa and ns-3, cells that differ per pair of layers | `--dir <analyses of tools/flora_straturi/analizeaza_articol1.sh> [--out <dir>]` |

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
  (`downlink`); `ruleaza_agricol.sh` prints the `agricol` command when it ends.
- The FLoRa layers: `tools/flora_straturi/analizeaza_articol1.sh` (`phy --sim flora`, then
  `phy_straturi`).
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

2026-10-15 (figures; the tables are unchanged):
- `celula` colours every variant. Only the arm names in `CMAP` had a colour; every other name (the
  verification topology `ho_*`, the fleet join `rw_*`, the final-campaign arms) was drawn grey. Those
  arms now take colours from `PALETTE`, in alphabetical order, with the same colour in all five
  figures of a run.
- `celula` draws one panel per variant on a grid of at most four columns (three for 3, 6 or 9
  variants), not on a single row. A single row was up to 36,750 px wide.
- `dense1k_der_comparison.png` uses horizontal bars, so the variant names stay readable. Its title
  names the simulator and the set (the ns-3 run folder, or the FLoRa folder and scenario) instead of
  the fixed "Dense 1k (1 GW, 1 km)", which was wrong for the verification and fleet-join sets.
- The points of `dense1k_sf_vs_distance.png` are larger and less transparent. The mean line in
  `dense1k_adr_commands.png` is black.
- `snr` writes no empty figures:
  - the gateway figures need at least two gateway counts (one gateway gave a single point);
  - Fig. 3 and Fig. 4 of the paper need one of their two series: standard ADR without coding or
    ADRopt with coding. An ADRopt sweep without coding has neither;
  - the other figures need at least one curve.
- The title of `plr_vs_snr_*.png` no longer says "Paper Fig. 4" (Fig. 4 of the paper is the airtime
  cost).
- `tools/ruleaza_analizoarele.sh` (no-coding SNR part) detects the algorithm with a glob. The former
  `ls | grep -q` under `pipefail` sometimes labelled the ADRopt sweep `adrttn`, and both sweeps then
  went to `ns3_adrttn`.
- Both runners take `NAME=value` arguments (PowerShell). `NUMAI_GRAFICE=1` runs only the analyzers
  that draw figures.
