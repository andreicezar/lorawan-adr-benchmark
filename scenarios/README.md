# Scenarios

One folder per scenario, covering both simulators. Each README answers six questions:
- what the scenario answers and what we get from it;
- the setup;
- which ns-3 and FLoRa scripts run it;
- which analyzers read it;
- how long it takes;
- the status of its results.

The scripts themselves stay where the simulators run them (`ns3/`, `flora/`, `tools/`).
[docs/SCRIPTS.md](../docs/SCRIPTS.md) lists every script by folder.

The Python analyses have a single source, [`lora_analysis/`](../lora_analysis/README.md):
- each scenario calls only the analyses it needs, with `python3 -m lora_analysis <analysis>`;
- [`tools/ruleaza_analizoarele.sh`](../tools/ruleaza_analizoarele.sh) runs them for every scenario of
  the final campaign.

This covers ns-3 now; FLoRa follows. The analyzers of the early campaigns are kept, unchanged, in
[`istoric/`](../istoric/README.md).

| Scenario | What we get from it | Runs, ns-3 / FLoRa | Hours on the clock, ns-3 / FLoRa | Status of the results |
|---|---|---|---|---|
| [SNR sweep](snr_sweep/README.md) | Replication of the paper's threshold: 0–0.5 dB between the simulators, 1–2.5 dB above the paper. | 1970 / 1970 | 2.2 / 1.9 | Valid; FLoRa with coding rerun after the FEC fix. |
| [Dense cell](dense_cell/README.md) | What each correction adds; the values of η, t and r; limitations 2 and 3. | 72 / 75 | 4.4 / 24.5 | FLoRa with coding: rerun pending. |
| [Verification topology](holdout/README.md) | Whether the results hold with the parameters frozen. | 54 / 54 | 1.0 / 5.9 | FLoRa with coding: rerun pending. |
| [4 km with shadowing](shadowing_4km/README.md) | Limitation 1: ADRopt loses more than its own target. | 30 / 30 | < 0.1 / 0.2 | Valid; rerun after the FEC fix. |
| [Fleet join and downlink](fleet_join/README.md) | The downlink difference: in FLoRa ADR does not converge, in ns-3 it does. | 45 / 45 | 2.1 / 8.7 | Valid. |
| [PHY pre-validation](phy_prevalidation/README.md) | The physical layers of the two simulators are equivalent (article 1). | — | — | Done (article 1). |
| [FEC checks](fec_checks/README.md) | The inter-packet code recovers what it should; verification of the window fix. | — | — | Done. |
| [Multi-device studies](multi_ed/README.md) | Exploratory scaling and channel-effect studies that led to the final campaign. | — | — | Initial campaigns, kept for reference. |

**Scenarios from the literature** (October–November 2026). They are not part of the final campaign: each
rebuilds a published network in both simulators, with its own settings.

| Scenario | What we get from it | Runs, ns-3 / FLoRa | Hours on the clock, ns-3 / FLoRa | Status of the results |
|---|---|---|---|---|
| [Agricultural field](agricultural/README.md) (Yascaribay et al. 2022) | A published FLoRa ADR study: reproduced without ADR; ns-3 = FLoRa within 0.3–0.5 pp without ADR and 1.0–1.3 pp with the paper's ADR (average variant); the paper's ADR gain appears in neither simulator. | 630 / 703 | 2.2 / 20.7 | Done; ADRopt arms planned. |
| [Glasgow deployment](glasgow/README.md) (Citoni et al. 2022) | A measured network (20 ED, 15 GW): with ADR, both simulators are 19–25 pp per ED from the measurement (the authors' simulation: 21.3); with an ED queue of one packet, FLoRa = ns-3 within 0.8 pp per ED. | 40 / 20 | 0.1 / 0.3 | Done. |
| [Water meters](water_meters/README.md) (Garlisi et al. 2021) | ADRopt on a real metering network (268 ED, 1 GW): ADRopt + limită +1.0 … +2.7 pp over the network's static allocation in ns-3 under EU rules; in FLoRa the dynamic arms collapse from 2000–3000 packets per day (downlink). | 216 / 132 | 3.9 / 8.4 | Done with Poisson traffic; FLoRa repetitions 1–2 at 3000–8000 packets per day optional. |

The Glasgow FLoRa runs need their own build, `flora/src` with [`flora/reala/src/`](../flora/reala/README.txt)
copied over it; `install.sh --flora-reala DIR` installs and builds it.

**Cost of one full pass of the final campaign:** about 10 h on the clock in ns-3 and 41 h in FLoRa, i.e. 32 and 157 compute hours.

**The 100-device check after the FEC fix:** cell, verification topology and fleet join, in both simulators, took 4 minutes in ns-3 and 5.6 compute hours in FLoRa.

**How the times were measured** (on the runs themselves, October 2026):
- *Hours on the clock:* from the start of the first run to the end of the last, without the pauses between relaunches, with the parallelism actually used (3–10 processes).
- *Compute hours:* the sum of the run durations, one core each.
- *Run boundaries:* FLoRa runs go from the start time written in the `.sca` to the file's last write; ns-3 runs from the creation of the run's log to its summary.

## Scripts that serve every scenario

**Repository:**
- [`sync_from_dev.sh`](../sync_from_dev.sh): refreshes this repository from `~/dev`.
- [`install.sh`](../install.sh): installs the ns-3 parts, the FLoRa parts or both into your simulator trees,
  after checking their versions, and the FLoRa build of the Glasgow runs into a folder of its own
  ([README](../README.md#build)).

**Project history** ([docs/ADROPT_HISTORY.md](../docs/ADROPT_HISTORY.md)):
[`tools/build_history.py`](../tools/build_history.py) builds it, using
[`history_data.py`](../tools/history_data.py), [`history_text.py`](../tools/history_text.py),
[`history_s14.py`](../tools/history_s14.py) and [`history_s15.py`](../tools/history_s15.py).

**Generic FLoRa pipelines:**
- [`run_all_flora_scenarios.sh`](../flora/simulations/run_all_flora_scenarios.sh): re-runs every
  campaign.
- [`run_example_networks.sh`](../flora/simulations/run_example_networks.sh): runs every
  configuration.
- [`run_flora_batch_export_and_analyze.sh`](../flora/simulations/run_flora_batch_export_and_analyze.sh)
  and [`integrated_run_and_export.sh`](../flora/simulations/integrated_run_and_export.sh): run, export,
  analyze.
- [`complete_export_all_scenarios.sh`](../flora/simulations/complete_export_all_scenarios.sh): JSON
  export.
- [`analyze_all_scenarios.sh`](../flora/simulations/analyze_all_scenarios.sh): analysis of the
  August re-run.
- [`recover_and_analyze.sh`](../flora/simulations/recover_and_analyze.sh) and
  [`recover_export.sh`](../flora/simulations/recover_export.sh): recovery after a failed archive step.

**ns-3 helpers:**
- [`clear_results.sh`](../ns3/scripts/clear_results.sh): clears the result folders.
- [`adropt-smoke/run_smoke.sh`](../ns3/scratch/adropt-smoke/run_smoke.sh): attribute names exist
  in this ns-3.

**Figures and checks:**
- `python3 -m lora_analysis phy_rezultate` (formerly `tools/compare_outcome_figs.py`): paired ns-3 /
  FLoRa figures.
- [`tools/verifica_repetabilitate_flora.sh`](../tools/verifica_repetabilitate_flora.sh): FLoRa
  repeatability.

**Windows launcher:** [`tools/porneste_actualizare.ps1`](../tools/porneste_actualizare.ps1) starts a
long campaign and keeps the computer awake.

**Common to every scenario of the final campaign:**
- one packet every 300 s;
- 1% device duty cycle;
- ADRopt with the 1% budget in its search;
- one ADRopt decision every 20 frames, as in the paper;
- FLoRa's propagation model in both simulators (exponent 2.08, 103.139 dB at 100 m).
