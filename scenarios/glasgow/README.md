# Glasgow deployment (Citoni et al. 2022): how close do the simulators get to a real network?

**Question.** A LoRaWAN network measured in the field, rebuilt in both simulators: how far is each
simulator from the measured delivery, and do ns-3 and FLoRa agree with each other on it?

**Source.** B. Citoni, S. Ansari, Q. H. Abbasi, M. A. Imran, S. Hussain, *Comparative Analysis of an Urban
LoRaWAN Deployment: Real World Versus Simulation*, IEEE Sensors J. 22(17):17216–17223, 2022,
DOI 10.1109/JSEN.2022.3193504 (accepted manuscript: eprints.gla.ac.uk/275401, CC BY 4.0).
- 20 end devices (ED) in offices on the Gilmorehill campus and 15 gateways (GW): GW 1, 2 and 11 in the same
  building, 12 of IoT Scotland up to ~11 km away.
- December 2021, ~3.5 weeks; EU868 with 8 channels and 1 % duty cycle, 10 B payload, start at SF12 / 14 dBm,
  the operator's ADR.
- Measured delivery (PDR) 87.57 %. The authors' best ns-3 simulation is 21.3 pp from it, on average per ED.

**What we get** (complete stage, 2026-10-18; ± is the half-width of the 99 % interval over the repetitions):

| Simulator | Arm | PDR (%) | Mean difference per ED from the measurement (pp) |
|---|---|---|---|
| measured | | 87.57 | the authors' simulation: 21.3 |
| ns-3 | `citoni`, the authors' simulation | 98.9 ± 1.3 | 24.2 ± 1.7 |
| ns-3 | `zero`, no propagation loss (authors: 25.14) | 99.2 | 24.7 ± 0.2 |
| ns-3 | `regfara`, regression without fading (authors: 37.13) | 99.6 | 25.0 ± 0.1 |
| ns-3 | `xflora`, FLoRa's GW sensitivity and ADR | 96.7 ± 1.6 | 19.9 ± 1.7 |
| FLoRa | `xflorac1`, the same | 96.3 ± 1.5 | 19.1 ± 3.0 |
| ns-3 | `xfaraadr`, no ADR | 32.8 | 39.4 |
| FLoRa | `xfaraadrc1`, the same | 31.3 | 39.1 ± 0.1 |

- **The authors' simulation is reproduced in part.** `citoni` gives 24.2 pp against their 21.3 and `zero` 24.7
  against 25.14, but `regfara` gives 25.0 instead of 37.13. In the rebuilt geometry nearly every ED reaches
  ~99 % even without fading, because GW 1, 2 and 11 in the same building give triple diversity. Against the
  authors' simulated PDR per ED (their Fig. 5) 9.0 pp remain: the error of our reconstruction.
- **What neither simulator models.** The ED with a low measured PDR (ED 18 in a basement, 19.7 %; ED 12, 14,
  15 at 29–39 %; ED 11, 13 at 61–63 %) stay at ~93–99.7 % in every arm with the SX1301 sensitivity. Building
  losses (the chains of the paper's Table III with building loss) are not implemented. Every arm reproduces
  the 91 real GW–ED pairs of Table II, but adds ~205–209.
- **The `x` arms are the closest to the measurement** (19.1–19.9 pp, below the authors' 21.3). FLoRa's less
  sensitive GW (−124 … −137 dBm) brings the distant ED 4, 14, 15 and 19 down toward their measured PDR, but
  ED 16 drops to ~69–78 % against 95 % measured. It is a fit, not a better model of the cause.
- **Without ADR** (SF12, 14 dBm) the 1 % duty cycle limits the fast ED (2, 7, 9, 17) to ~10–13 % in ns-3:
  39.4 pp.
- **ns-3 against FLoRa, same model.** With an ED queue of one packet in FLoRa, the two simulators agree within
  0.8 pp per ED on average, with ADR (`xflora` / `xflorac1`, at most 5.8 pp, ED 16) and without
  (`xfaraadr` / `xfaraadrc1`, at most 6.8 pp, ED 12).
  - The rest is the duty-cycle off-time. At SF12, FLoRa's off-time table (1.4828 s, a ~25 B frame) is one
    5-symbol block longer than ns-3's 19 B frame (1.3189 s, without LDRO). ns-3 can send every 131.7 s,
    FLoRa every 146.8 s: 1.114 times as often. The PDR ratio of the duty-cycle-limited ED (2, 7, 9, 12, 17)
    is 1.109–1.117.
  - With the unlimited ED queue of our FLoRa fork, `xflora` differs by 3.1 pp and `xfaraadr` by 4.2 pp: FLoRa
    sends the queued backlog up to 116 h after the real ED stopped, and its MAC deletes queued packets when
    it re-enters its state machine at the end of RX2.

## Setup

**Reconstruction.** The authors' interactive map no longer exists, so the positions are rebuilt from the
paper's figures:
- **GW:** from Fig. 2, through an affine pixel → (latitude, longitude) fit on 23 neighbourhood labels (median
  residual 275 m, at most 509 m), in metres from GW 11. GW 1, 2 and 11 are placed in their building from the
  text and Table II (GW 11 on the roof, at 25 m).
- **ED:** Fig. 4 gives 13 distances to GW 11 (23 … 513 m) for 20 ED. Which ED sits at which distance and in
  which direction is assumed from the text and Table II (`PLASARE` in `gen_citoni.py`). This is the weakest part
  of the reconstruction.
- The digitization scripts are in [`tools/ned_topology/citoni_digitizare/`](../../tools/ned_topology/citoni_digitizare/CITESTE.md);
  the published values (Tables I–III, Figs. 3–5) are in [`lora_analysis/date_reale.py`](../../lora_analysis/date_reale.py).

**Traffic.** The paper's five groups: G1 300 s; G2 as fast as the duty cycle allows; G3 U(300, 900) s;
G4 U(f, 3f); G5 600 s by day and 7200 s by night. Two variants:
- `grupuri`: the rules taken literally, as the authors simulated them; each ED stops after its hours in
  Table I. "As fast as allowed" is 100 × the standard time on air at the current SF (10 + 13 B, CR 4/5, LDRO at
  SF11–12), the same in both simulators.
- `tabel`: each ED's measured rate and number of packets from Table I.

**Channel** (the best chain of the paper's Table III): log-distance from the paper's regression (exponent
1.819, 79.063 dB at 1 m), Rayleigh fading per frame, and the correlated shadowing of the ns-3 LoRaWAN module
(σ 4 dB) with its grid corners drawn deterministically. Both simulators therefore draw the same shadowing
field (seed = repetition + 1); [`lora_analysis/umbrire.py`](../../lora_analysis/umbrire.py) gives the same
values as both, to 12 decimals. Buildings are not modelled.

**Arms:**

| Arm | Simulator | What it reproduces |
|---|---|---|
| `citoni` | ns-3 | The authors' simulation: traffic groups; the SX1301 GW sensitivity of the original ns-3 module (−130 … −142.5 dBm); the original ns-3 ADR (maximum SNR over 20 frames, no margin); 8 channels, 1 % per sub-band. |
| `citonitabel` | ns-3 | The same, with each ED's measured traffic. |
| `real` | ns-3 | The closest to the deployment: measured traffic, 0.125 % per channel (the TTN library of the ED), the server keeps all 8 channels. |
| `zero`, `regfara` | ns-3 | Table III: no propagation loss; the regression without fading or shadowing. |
| `faraadr` | ns-3 | `real` without ADR. |
| `xflora`, `xfaraadr` | both | Measured traffic, FLoRa's GW sensitivity (−124 … −137 dBm), FLoRa's server ADR (maximum, 15 dB margin) and FLoRa's ED back-off, no LDRO; `xfaraadr` without ADR. |
| `xflorac1`, `xfaraadrc1` | FLoRa | `xflora` and `xfaraadr` with an ED queue of one packet (`LoRaNic.queue.packetCapacity = 1`); these are the pairs of the ns-3 `xflora` and `xfaraadr`. |

**Stages:** `proba` (repetition 0, the first simulated day) and `complet` (5 repetitions, ~25 simulated days
per run). FLoRa also has `diag` (as `proba`, `xflora` only, with every vector of ED 7 and ED 17) and `eroare`
(repetition 2 of `xflora` up to the moment it stops, with the log of ED 9).

## ns-3

| | |
|---|---|
| Program | [`ns3/scratch/reale/reale.cc`](../../ns3/scratch/reale/reale.cc): topology and traffic from a CSV, the five traffic modes, the deterministic correlated shadowing. It uses the module's opt-in hooks: `FloraAdrComponent` and `FloraAdrBackoff` (the `x` arms), the server history limits (`--istoricNs`, `--cautareDuplicate`) and the GW sensitivity table set back to SX1301 (`--sensibilitateGw=sx1301`). |
| Runner | [`ns3/scratch/reale/run_citoni.sh`](../../ns3/scratch/reale/run_citoni.sh) `ETAPA=proba\|complet` → `~/dev/rezultate/ns3/citoni/<stage>/` |
| Topologies | `scratch/reale/citoni/topologie_{grupuri,tabel}.csv`, written by [`tools/ned_topology/gen_citoni.py`](../../tools/ned_topology/gen_citoni.py); not stored here, so run the generator first |

## FLoRa

| | |
|---|---|
| Build | Its own: `flora/src` with [`flora/reala/src/`](../../flora/reala/README.txt) copied over it. It adds the traffic groups (`SimpleLoRaApp.trafficMode`) and the correlated shadowing (`LoRaLogNormalShadowing.correlatedSigma`). `install.sh` does not install it; see below. |
| Configurations | `flora/simulations/examples/citoni_<stage>_<arm>.ini`, with `citoni_gw.ini.inc` and `citoni_noduri_{grupuri,tabel}.ini.inc`, written by [`gen_citoni.py`](../../tools/ned_topology/gen_citoni.py), which the runner calls |
| Runner | [`flora/simulations/ruleaza_citoni.sh`](../../flora/simulations/ruleaza_citoni.sh) `ETAPA=proba\|complet\|diag\|eroare` → `~/dev/rezultate/flora/citoni/<stage>/`; it takes the build from `FLORA_SRC` (`~/dev/omnet/flora_reala/src`) and INET from `~/dev/omnet/inet4.4` |

**Building the FLoRa tree.** The Glasgow build is a second copy of the FLoRa sources, kept next to the FLoRa
project so that the relative INET path of the generated `src/Makefile` (`../../inet4.4`) still holds. In the
working tree it is `~/dev/omnet/flora_reala/src`. From a FLoRa project `$FLORA` in which `install.sh --flora`
installed and built this repository's `flora/src`, run from the repository root:

```bash
mkdir -p "$FLORA/../flora_reala"
cp -r "$FLORA/src" "$FLORA/../flora_reala/src"          # a copy of the built sources, Makefile included
cp -r flora/reala/src/. "$FLORA/../flora_reala/src/"     # the Glasgow sources over the copy
make -C "$FLORA/../flora_reala/src" MODE=release -j"$(nproc)"
```

Then point `FLORA_SRC` in `ruleaza_citoni.sh` at that `src/`. The runner stops if one of the changed sources
(`SimpleLoRaApp`, `LoRaLogNormalShadowing`, `NetworkServerApp`, `LoRaMac`) is newer than the library.

## Both simulators

No common runner: run the ns-3 stage, then the FLoRa one. The two use the same topology, traffic and
shadowing realization.

## Analysis

`python3 -m lora_analysis citoni --etapa proba|complet` (from the folder that holds `lora_analysis`) reads both
simulators. Per arm, averaged over the repetitions, it gives:
- the per-ED PDR against Table I and against the authors' Fig. 5;
- the paper's metric, the mean |ΔPDR| per ED;
- the PDR per group (Fig. 3) and the GW–ED pairs (Table II);
- the fate of every FLoRa packet, and the ns-3 / FLoRa pairs.

## Cost (complete stage, measured)

| | Runs | Hours on the clock | Compute hours | Longest run |
|---|---|---|---|---|
| ns-3 | 40 (8 arms × 5) | 0.08 | 0.47 | 2.6 min |
| FLoRa | 20 (4 arms × 5) | 0.33 | 1.56 | 5.7 min |

## Status

- **Done** (2026-10-18): ns-3, 8 arms × 5 repetitions; FLoRa, `xfaraadr`, `xflorac1` and `xfaraadrc1` × 5
  and `xflora` × 4. Repetition 2 of `xflora` stops with an error at t = 8766.2 s, every time: the MAC re-enters
  its state machine and sends a frame twice ("already transmitting"). This build does not have the opt-in
  correction that `flora/src` got for the water-meter scenario; `ETAPA=eroare` reproduces the stop.
- **To do:** the sensitivity to the ED placement (the same arms with other assignments of the ED to the
  distances), as an uncertainty interval of the reconstruction.

**History:** [docs/ADROPT_CHANGELOG.md](../../docs/ADROPT_CHANGELOG.md), 2026-10-17 and 2026-10-18.
