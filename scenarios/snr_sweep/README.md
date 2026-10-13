# SNR sweep: replication of the paper's threshold

**Question.** Does our ADRopt reproduce the paper's main result, the mean SNR at which delivery
reaches 99% (DER < 0.01), with 1, 2, 4 and 8 gateways?

**What we get.** The replication result of the project:
- ns-3 and FLoRa agree within 0–0.5 dB, and both are 1–2.5 dB more conservative than the paper.
- With coding for both algorithms, standard ADR reaches the same threshold or a lower one (0–1 dB).
  The paper compares ADRopt with coding against standard ADR without it.
- Without coding, ADRopt is the better of the two.

These results feed the replication figure and table of article 2 and the replication slide.

## Setup

- One device, 1 / 2 / 4 / 8 gateways.
- Rayleigh fading with a fixed mean SNR per device–gateway pair; path loss is bypassed.
- Final-campaign conditions (see [scenarios/README.md](../README.md)).
- Methods: ADRopt and standard ADR.
- With coding: −26…−12 dB in 0.5 dB steps (the threshold region), 5 repetitions, so 29 × 4 × 5 = 580
  runs per method.
- Without coding: −30…+10 dB, one gateway, 405 runs per method.

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc) |
| Runner | [`ns3/scratch/adropt/run_snr_prag.sh`](../../ns3/scratch/adropt/run_snr_prag.sh): `UE=1` final conditions, `METODA=adrttn` standard ADR, `FARA_FEC=1` without coding, `NUM_JOBS`, `DRY_RUN=1` |
| Output | `results_redus/snr_ue/run_snr_*` (ADRopt), `results_redus/run_snr_*` (standard), `results_redus/snr_fara_fec_ue/` |
| Full range of the paper (initial campaigns) | [`run_snr_sweep.sh`](../../ns3/scratch/adropt/run_snr_sweep.sh), [`run_paper_sweep.sh`](../../ns3/scratch/adropt/run_paper_sweep.sh) |

## FLoRa

| | |
|---|---|
| Configuration | [`tools/ned_topology/gen_snr_prag_ini.py`](../../tools/ned_topology/gen_snr_prag_ini.py) → `flora/simulations/examples/redus_snr_prag*.ini` |
| Runner | [`flora/simulations/redus/ruleaza_snr_prag.sh`](../../flora/simulations/redus/ruleaza_snr_prag.sh): `UE=1`, `METODA=adrttn`, `FARA_FEC=1`, `JOBS` |
| With the corrected FEC decoder | [`flora/fec128/ruleaza.sh`](../../flora/fec128/ruleaza.sh) `PARTI=snr_ue` → `redus/snr_prag[_adrttn]_ue_fec128/` |
| Output | `simulations/redus/snr_prag[_adrttn]_ue/`, `snr_fara_fec[_adrttn]_ue/` |

## Both simulators

- [`tools/ruleaza_ue.sh`](../../tools/ruleaza_ue.sh): the sweep with coding (step 1).
- [`tools/ruleaza_scurte.sh`](../../tools/ruleaza_scurte.sh) `PARTI=snr`: the sweep without coding.

## Analysis

- [`tools/compare_snr_prag.py`](../../tools/compare_snr_prag.py): threshold per gateway count, both simulators.
- [`tools/snr_fara_fec.py`](../../tools/snr_fara_fec.py): the rows without coding.
- ns-3: `python3 -m lora_analysis snr --input <run_snr_*>`: curves per gateway count and the paper's
  figures 3–4 with 99 % CI ([lora_analysis/README.md](../../lora_analysis/README.md)).
- FLoRa: `flora_analysis --scenario adropt`, after the JSON export from
  [`tools/exporta_json_flora.sh`](../../tools/exporta_json_flora.sh).
- The loaders in [`tools/data/date_ue.py`](../../tools/data/date_ue.py) (`threshold`, `snr_curve`).
- All of them at once: `tools/ruleaza_analizoarele.sh PARTI="snr_cu_codare snr_fara_codare"`.

## Other scripts of this scenario (initial campaigns and checks)

- [`flora/simulations/run_adropt_snr_fixed.sh`](../../flora/simulations/run_adropt_snr_fixed.sh): the
  full 336-run FLoRa sweep with SNR feedback.
- The `fastrun-adropt.sh` drivers ([ns-3](../../ns3/scripts/fastrun-adropt.sh),
  [FLoRa](../../flora/simulations/fastrun-adropt.sh)): build, sweep, analysis.
- [`flora/simulations/verify_adropt_vectors.sh`](../../flora/simulations/verify_adropt_vectors.sh):
  one SNR point with vector recording.
- [`flora/simulations/paper_plots.py`](../../flora/simulations/paper_plots.py): replication figures
  from the FLoRa JSON exports.
- [`ns3/scratch/adr-ttn/run_ttn_sweep.sh`](../../ns3/scratch/adr-ttn/run_ttn_sweep.sh): standard ADR
  on the paper's topology.
- [`ns3/scratch/adropt/run_poc_parallel-adropt.sh`](../../ns3/scratch/adropt/run_poc_parallel-adropt.sh):
  the early proof of concept with N devices and K gateways.

## Cost (final campaign, measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3 | 1970 | 2.2 | 9.0 | 2 min |
| FLoRa | 1970 | 1.9 | 9.8 | 1 min |

## Status

- **FLoRa with coding:** rerun with the corrected FEC decoder on 2026-10-12 (580 + 580 runs). The
  thresholds above come from the rerun.
- **ns-3, and all runs without coding:** not affected.

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S2 (replication), S13 (final
campaign), S15 (FEC window fix).
