# Verification topology: do the results generalise?

**Question.** The corrections' values were chosen on the dense cell. Do the corrections still help,
with those values frozen, on a topology they were not tuned on?

**What we get.** The generalisation of the steps (article 2, Fig. 13–14 right panels):
- **With coding:** margin + threshold raise ADRopt + limită by 9.4 / 3.9 pp (ns-3 / FLoRa).
- **Without coding:**
  - the margin loses 3.7 / 4.3 pp: it moves far devices to SF11–12, where collisions grow;
  - ADRopt + limită stays above standard ADR, by 9.1 / 7.0 pp.
- **The 1% budget in ADRopt's search costs no delivery** (set `dc`).
- **The power rule on top of margin + threshold** (set `putere`).

**Criteria, written down before the runs:**
- (a) margin + threshold must beat the same variant without them, with and without coding;
- (b) without coding, margin + threshold must stay above standard ADR.

## Setup

- 500 devices in a 2 km disc: double radius, so links are about twice as long.
- Positions drawn with a different seed than the dense cell (`tools/ned_topology/holdout_topology.csv`).
- One gateway; the dense cell's channel.
- η = 8 and t = 0.05 frozen; 3 repetitions.
- Final-campaign conditions (see [scenarios/README.md](../README.md)).

| Set | Variants | Coding | Runs |
|---|---|---|---|
| base (P3) | standard, ADRopt, + marjă, + marjă + prag | with and without | 24 |
| `dc` (P5) | the ADRopt variants with the 1% budget in the search | with and without | 18 |
| `putere` | + marjă + prag + power, without and with guard r = 0.3 | with and without | 12 |
| 100 devices | the same, 100 devices | both | in the 100-device campaign |

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc) |
| Runner | [`ns3/scratch/adropt/run_holdout_nou.sh`](../../ns3/scratch/adropt/run_holdout_nou.sh), with `SET=dc`, `SET=putere`, `NUM_JOBS`, `DRY_RUN=1` |
| Output | `results_redus/run_holdout_{nou,dc,putere}_plflora[_plasa]_<date>/` |
| Initial campaigns | [`run_holdout.sh`](../../ns3/scratch/adropt/run_holdout.sh); FLoRa configurations of that time: [`tools/ned_topology/gen_holdout_inis.sh`](../../tools/ned_topology/gen_holdout_inis.sh) |

## FLoRa

| | |
|---|---|
| Configuration | [`tools/ned_topology/gen_holdout_nou_inis.py`](../../tools/ned_topology/gen_holdout_nou_inis.py) → `examples/holdout_nou*.ini`; 100 devices: `holdout_n100*.ini` from [`gen_n100_inis.py`](../../tools/ned_topology/gen_n100_inis.py) |
| Runner | [`flora/simulations/redus/ruleaza_holdout.sh`](../../flora/simulations/redus/ruleaza_holdout.sh), with `SET=dc`, `SET=putere`, `REIA=1`; at the end it checks that the NbTrans repetitions were transmitted (`python3 -m lora_analysis repetitii`) |
| With the corrected FEC decoder | [`flora/fec128/ruleaza.sh`](../../flora/fec128/ruleaza.sh) `PARTI=dense1000` includes the 27 runs with coding of this set |
| Output | `simulations/redus/holdout_nou/` |

## Both simulators

- [`tools/ruleaza_p5.sh`](../../tools/ruleaza_p5.sh): the budget, including the bit-identity check of
  the new binaries.
- [`tools/ruleaza_putere_permax.sh`](../../tools/ruleaza_putere_permax.sh) `PARTI=putere`.

## Analysis

[`tools/ruleaza_analizoarele.sh`](../../tools/ruleaza_analizoarele.sh) `PARTI=verificare` runs:
- [`python3 -m lora_analysis`](../../lora_analysis/README.md) `pasi` (`p2p3`, `p5`, `verificare_putere`);
- in ns-3, `celula` and `cauze` on each set; in FLoRa, `celula --sim flora --scenario holdout
  --etichete-ns3`.

Loaders: [`tools/data/date_ue.py`](../../tools/data/date_ue.py) (HO).

## Cost (final campaign, measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3 | 54 | 1.0 | 3.4 | 5 min |
| FLoRa | 54 | 5.9 | 26.0 | 51 min |

## Status

- **FLoRa with coding:** predates the FEC decoder fix. 27 runs to rerun, 11.4 compute hours, with
  `flora/fec128/ruleaza.sh PARTI=dense1000`.
- **ns-3, and all runs without coding:** valid.

**History:** [docs/ADROPT_HISTORY.md](../../docs/ADROPT_HISTORY.md) S9 (verification topology), S13,
S14.
