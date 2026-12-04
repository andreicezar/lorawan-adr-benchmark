# Water meters (Garlisi et al. 2021): ADRopt against the network's own allocation

**Question.** On a real metering network, does ADRopt (with our corrections) deliver more than the SF
allocation chosen by the operator's ADR, as the traffic grows?

**Source.** D. Garlisi, I. Tinnirello, G. Bianchi, F. Cuomo, *Capture Aware Sequential Waterfilling for LoRaWAN
Adaptive Data Rate*, IEEE Trans. Wireless Commun. 20(3):2019–2033, 2021, DOI 10.1109/TWC.2020.3038638, §VI-C.
- 268 water meters, each an end device (ED), on the operator's network with 2 gateways (GW), 18 messages a
  week each.
- From six months of data, the authors took each ED's mean RSSI (Fig. 9-a) and the SF given by the network's
  ADR, then simulated the network in LoRaSim at 18 to 8000 packets per day per ED.
- Their curve "LoRaWAN" (Fig. 9-b) keeps those SFs fixed: a static allocation, compared with their EXPLoRa-C.
  EXPLoRa-C enters here only through the published numbers.

**What we get** (2026-11-18):
- **As in the paper** (no duty cycle, one channel, static allocation): the shape of Fig. 9-b is reproduced in
  both simulators, which are at most 5 pp apart. The paper's fixed ~19 % loss at the lowest rate, where there
  are no collisions, stays unexplained.
- **EU conditions, ns-3** (1 % duty cycle, three channels, 3 repetitions): ADRopt + limită delivers +1.0 …
  +2.7 pp more than the static allocation at 1000–7000 packets per day; ADR-TTN loses at every rate.
- **EU conditions, FLoRa:**
  - the static allocation is +1.5 … +8.2 pp above ns-3, mostly through losses before the radio;
  - at 18 packets per day, every arm matches ns-3 within 0.1 pp;
  - at 1000 per day, ADRopt + limită has the opposite sign: +1.7 pp in ns-3, −1.0 pp in FLoRa;
  - the dynamic arms collapse from 2000–3000 packets per day, and from 4000 per day 190–250 of the 268 ED end
    at SF12 (−30 … −50 pp against the static allocation). FLoRa's GW refuses a downlink while it waits out its
    duty cycle after the previous one, without falling back to RX2, and its ED receive only a part of the
    downlinks sent, so the ED climb toward SF12 on their own. This measures FLoRa's downlink model, not the
    ADR algorithm: in FLoRa the ADRopt comparison is meaningful only at low rates.
- **ADRopt + prag at high rates, in both simulators:** at 8000 packets per day all 268 ED end at SF12 and the
  delivery is 0.03. With PER > 0.05 the threshold asks for NbTrans ≥ 2, the 1 % budget leaves no configuration
  with NbTrans ≥ 2, so ADRopt falls back to its safety net, SF12. A result about the algorithm, not the
  simulators.

## Setup

- **Topology:** one GW (the paper does not say how many its reconstruction has, or where) and 268 ED at
  distances that reproduce the RSSI histogram of Fig. 9-a (RSSI uniform in each 5 dB bin, distance from the
  path loss, angle from a golden-angle spiral, so it is deterministic); the same field in both simulators. ED
  and GW at 0 m height, as in LoRaSim.
- **Channel** (the paper's Table I): log-distance with exponent 2.9 and 66 dB at 40 m; shadowing σ = √6 =
  2.449 dB, drawn per frame and per receiver; no fading.
- **Frame:** 20 B (9 B header + 11 B data), 125 kHz, CR 4/5 at every SF, 14 dBm. The paper has CR 4/6 at
  SF11–SF12, but neither simulator can change the coding rate with the SF under a dynamic ADR.
- **Static allocation** (the paper's "LoRaWAN"): for each ED, the lowest SF with RSSI + 117 − threshold(SF) ≥
  10 dB, the default margin of Semtech's rate-adaptation note. That gives ~211 ED at SF7, ~14 at SF8, ~10 at
  SF9, ~8 at SF10, ~7 at SF11 and ~18 at SF12.
- **Rates:** 18, 1000, 2000, …, 8000 packets per day per ED. The traffic is Poisson by default
  (`TRAFIC=poisson`: exponential intervals, as in the paper). `TRAFIC=flora` keeps FLoRa's per-SF minimum
  interval (7.808 … 171.2128 s), which both simulators otherwise apply.
- **Two regimes:**
  - `lucrare`, as in the paper: no duty cycle (a declared exception to the 1 % rule, for validation only),
    one channel, 4 h; the static allocation only; 9 rates × 3 repetitions = 27 runs per simulator.
  - `ue`, EU conditions: 1 % duty cycle, the three EU868 channels, max(4 h, 200 mean intervals), i.e. 11.1 days
    at 18 packets per day. Seven arms: static; ADR-TTN (15 dB margin, NbTrans 1–3); ADRopt + limită (PERmax
    0.01); + marjă (η 8); + putere (guard r 0.3, the paper's power rule); ADRopt + limită with PERmax 0.3; and
    that + prag (t 0.05). 7 × 9 × 3 = 189 runs per simulator. The dynamic arms start from the static
    allocation, at 14 dBm and NbTrans 1.
- **Delivery** is counted over the whole run and over its second half, after the ADR has converged, with the
  same denominator in both simulators: the packets generated.
- **Every model parameter is written explicitly** in the ns-3 runner and in the FLoRa configurations. The
  others are read back from each run and checked against reviewed lists of defaults
  ([`tools/verifica_parametri/`](../../tools/verifica_parametri/verifica.py)); a parameter on neither list
  stops the probe.
- **Declared differences:** capture (ns-3 6 dB, FLoRa ~1 dB, the paper probabilistic); the sensitivities
  (both simulators −124 … −137 dBm, LoRaSim −126.5 … −133.25 dBm); FLoRa's own frame-duration formula; the ED
  duty cycle (ns-3 exactly 1 % per sub-band; FLoRa 99 × its table time, measured at most 1.071 % per ED at
  SF10, ns-3 1.017 %); ADR commands only in RX1 in FLoRa; the class A receive windows (FLoRa's ED is busy ~4 s
  after each uplink, ns-3's ~2 s). FLoRa's ED queue is limited to one packet (`packetCapacity = 1`):
  otherwise, under the 1 % duty cycle, FLoRa would keep old packets that ns-3 drops.

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/adropt/adropt.cc`](../../ns3/scratch/adropt/adropt.cc), with three options added for this scenario, defaults unchanged: `--traffic=poisson` (no per-SF minimum), `--edAdrBit=false` (the static arm sends no ADRACKReq and does not back off), `--attributeDumpFile` (every attribute of every object at start) |
| Runner | [`ns3/scratch/adropt/run_garlisi.sh`](../../ns3/scratch/adropt/run_garlisi.sh) `ETAPA=proba\|lucrare\|ue` `TRAFIC=poisson\|flora` → `~/dev/rezultate/ns3/garlisi/<stage>[_traficflora]/`. It gives every option of `adropt.cc` explicitly and stops if its list differs from the source. |
| Topology and run list | [`tools/ned_topology/garlisi_topologie.csv`](../../tools/ned_topology/garlisi_topologie.csv) and `garlisi_rulari.tsv`, written by [`gen_garlisi.py`](../../tools/ned_topology/gen_garlisi.py), which the runner calls |

## FLoRa

| | |
|---|---|
| Build | `flora/src`, with three options added for this scenario, all off by default: `SimpleLoRaApp.minIntervalPerSF` (false = Poisson traffic), `LoRaMac.deferFsmEntryActions` (state entry actions run after the state machine has settled, as `FSMA_Delay_Action` in FLoRa 1.3.2) and `LoRaMac.keepQueuedDuringDutyCycle` (a queued packet waits for the end of the off-time instead of being deleted). The configurations with Poisson traffic turn both MAC options on. |
| Configurations | `flora/simulations/examples/garlisi_<stage>[_traficflora]_<run>.ini` (176) and `garlisi_ed.ini.inc`, written by [`gen_garlisi.py`](../../tools/ned_topology/gen_garlisi.py), which the runner calls |
| Runner | [`flora/simulations/ruleaza_garlisi.sh`](../../flora/simulations/ruleaza_garlisi.sh) `ETAPA=proba\|lucrare\|ue` `TRAFIC=poisson\|flora` → `~/dev/rezultate/flora/garlisi/<stage>[_traficflora]/`. A FLoRa run keeps every transmission in memory until it ends (3.6 GB at 8000 packets per day over 4 h), so the runs start through [`tools/planificator_memorie.py`](../../tools/planificator_memorie.py), within a memory budget (`MEM_MB`). |

## Analysis

- `python3 -m lora_analysis garlisi --etapa proba|lucrare|ue --trafic poisson|flora`: delivery per arm, rate
  and regime, over the whole run and its second half, against Fig. 9-b; the checks of the probe.
- `python3 tools/verifica_parametri/verifica.py garlisi --sim flora|ns3|ambele --etapa …`: every parameter set
  explicitly or a reviewed default. Both runners call it at the end.

## Cost (Poisson traffic, measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3, `lucrare` | 27 | 1.1 | 2.2 | 35 min |
| ns-3, `ue` | 189 | 2.8 | 5.7 | 3.1 min |
| FLoRa, `lucrare` | 27 | 4.8 | 9.0 | 42 min |
| FLoRa, `ue` | 105 | 3.7 | 22.3 | 44 min |

ns-3 ran two processes at a time, FLoRa up to ten under the memory budget. The probes (16 runs per simulator)
took 0.7 compute hours in ns-3 and 3.6 in FLoRa.

## Status

- **Done** (2026-11-18), with Poisson traffic: `lucrare` in both simulators; `ue` in ns-3 with 3 repetitions,
  in FLoRa with 3 repetitions at 18–2000 packets per day and repetition 0 at 3000–8000.
- **Optional:** FLoRa repetitions 1–2 at 3000–8000 packets per day (84 runs, ~3.5–4 h, `REIA=1`).
- The `TRAFIC=flora` configurations are generated but were not run.

**History:** [docs/ADROPT_CHANGELOG.md](../../docs/ADROPT_CHANGELOG.md), 2026-11-17 and 2026-11-18.
