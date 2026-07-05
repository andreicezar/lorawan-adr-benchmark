# ADRopt Replication — Reference

Replicate **Coutaud, Heusse, Tourancheau — "Fragmentation and Forward Error Correction for LoRaWAN small MTU networks" / ADRopt (WiMob 2020)** in **two independent simulators** (ns-3 + OMNeT++ FLoRa), without forcing/hardcoding results. We implemented **ADRopt** (the paper's ADR algorithm) and an **inter-packet FEC** scheme in both. Deliverable: a three-way comparison (ns-3 vs FLoRa vs paper).

Paper text: `~/dev/adropt_paper.txt`.

This document is a **reference for what is supported** — scenarios, settings, configurations, and how to run them. It is not a change history.

---

## 1. Environment & paths

Everything runs in **WSL ubuntu-22.04**; the Windows host sees files via `\\wsl.localhost\ubuntu-22.04\...`. Run Linux commands as `wsl -d ubuntu-22.04 -- bash -c "..."` from PowerShell, or use the Bash tool (note: the Bash tool's bare `python3`/`cd /home/...` resolve to Windows — always wrap in `wsl -d ubuntu-22.04 -- bash -lc '...'`).

| What | Path (WSL) |
|---|---|
| ns-3 root | `/home/andrei/dev/ns3/ns-3-dev` |
| ns-3 scenario (single, parameterized) | `scratch/adropt/adropt.cc` |
| ns-3 runners | `scratch/adropt/run_*.sh` |
| ns-3 analyzer | `lora_analysis/` (Python module) |
| ns-3 results / plots | `results/<run>/` , `plots/<run>/` |
| FLoRa root | `/home/andrei/dev/omnet/flora` |
| FLoRa scenario inis | `simulations/examples/adropt_*.ini`, `omnetpp-scenario-{capture,collision}*.ini` |
| FLoRa batch runner | `simulations/run_flora_batch_export_and_analyze.sh` |
| FLoRa analyzer | `simulations/flora_analysis/` (Python module) |
| FLoRa exports / analysis | `simulations/json_exports/` , `simulations/analysis_results/` |
| Cross-sim comparison | `~/dev/compare_adropt/compare_simulators.py` |
| Multi-ED (nED) analyzer + plots | `~/dev/ned_topology/analyze_ned.py` , `~/dev/ned_topology/ned_plots/` |
| OMNeT++ / INET | `~/tools/omnetpp-6.2.0` , `~/dev/omnet/inet4.4` |

---

## 2. Supported model settings (shared by both simulators)

These are the knobs we support and the values both sims are configured with for the paper replication.

- **Fixed mean SNR per (ED,GW) pair** — bypasses path loss so a target mean Rx SNR is set directly (14 dBm TX, −117 dBm thermal noise floor). ns-3 `--meanSnrDb`; FLoRa `fixedMeanSnrDb`.
- **Fading: i.i.d. Exp(1) Rayleigh** per frame per (ED,GW), paper-faithful. ns-3 uses `NakagamiPropagationLossModel` with m=1 (draws Exp(1)-scaled Rx power; `fadingModel="rayleigh"`); FLoRa uses `10·log10(exponential(1.0))`.
- **ADRopt** params: `historyRange = 20` (shared last-20 NS-received-frame channel window, per-GW max + `sizeS = 20·NbTrans/(1−PER)`), SF×NbTrans[1..3] search, SF floors −7.5…−20 dB, constant PTx, Rayleigh FER model.
- **PER targets:** `0.3` with FEC (`adrOptFecPerTarget`, paper Algo. 1 `PERmax=0.3`), `0.01` without FEC (`adrOptPerTarget`, our modeling choice mirroring the paper's DER<0.01 reliability goal — the paper gives no explicit no-FEC target). Both sims use the same pair.
- **FEC** (inter-packet, GF(256)): window `128` frames, redundancy `2`, payload `15 B`.
- **ADR-TTN** baseline (paper §II): max-SNR over last 20 frames; reduce SF when (SNR−floor)>15 dB; NbTrans 1→3 (PER>0.3 ↑, PER<0.05 ↓); 2 dB power steps.
- **Repeats:** 5 (paper uses 50). Transition-zone CIs are correspondingly wider; saturated zones don't need repeats.

**FLoRa-specific calibration — do NOT change:**
- **`adrOptTrueSnr = true`** ("FL-3 fix"): FLoRa's analog model reports SNIR as margin-above-sensitivity (+7…+20 dB too optimistic). This calibrates to a true thermal-floor SNR (−117 dBm) matching ns-3's `RxPowerToSnr`. Off → ADRopt picks too-aggressive SFs and ADRopt+FEC DER collapses.
- ADR-TTN SNR window is fed the same calibrated true-SNR (not the raw linear SNIR).
- Per-repetition output filenames include `-rep${repetition}` (else parallel jobs clobber each other).
- Vector recording is **off** by default (full recording ≈ 10 GB/config or ~212 GB for the sweep); analysis uses scalars. Selective vector recording is available for verification (see §6).

**ns-3-specific:**
- `adropt.cc` reads `--rngSeed`/`--rngRun` from CLI (do NOT re-`SetSeed` after `cmd.Parse()` — that silently made all repeats identical in the past). Runner maps `RNG_RUN = REP + 1`.
- `AdrComponent` (ADR-TTN baseline) has an `AdaptNbTrans` attribute (scenario sets it true) for the paper's NbTrans 1→3 rule.

---

## 3. ns-3 — scenario & how to run

**Scenario CLI (`scratch/adropt/adropt.cc`):**
```
--meanSnrDb --nGateways --nDevices --simTime --pktInterval=300 --pktSize=15
--initialSF=12 --initialTP=14 --fadingModel=rayleigh
--adrType=ns3::AdrOptComponent|ns3::AdrComponent --fec=true|false
--fecWindow=128 --fecRedundancy=2 --outputFile=... --rngSeed=N --rngRun=N
```
- `nDevices` defaults to 1; fixed-SNR mode supports **co-located multi-ED** (N EDs at origin, all link-identical) for the nED study.
- `--edGwDistanceM=D` — real-distance co-located mode (drops fixed-SNR): EDs at origin, GWs ring at distance `D` with real path loss; `distance_m` in the CSV reports `D`. Mutually exclusive with `--meanSnrDb`.
- `--shadowingSigmaDb=S` — per-frame log-normal shadowing (zero-mean normal loss, std `S` dB, drawn per frame per link; mirrors FLoRa's `sigma`). 0 = off. Reported as the last CSV column.
- `--topologyFile=path` — frozen-topology mode: ED positions = first `nDevices` ED rows of the CSV; GW positions = rows with `for_ngw == nGateways`. Guarantees position-identical deployments with FLoRa (both consume `gen_spread_topology.py` output). Mutually exclusive with `--meanSnrDb`/`--edGwDistanceM`.
- `perMax` is auto-selected: `fec ? 0.3 : 0.01`.

**Runners (`scratch/adropt/`):**
| Runner | Purpose |
|---|---|
| `run_snr_sweep.sh` | Main paper sweep — drives the SNR-sweep scenario (Fig 3/4). `REPEAT=5`, `NUM_JOBS=nproc`, builds once then calls the binary directly. |
| `run_ned_sweep.sh` | Multi-ED scaling sweep (fixed-SNR, co-located EDs). |
| `run_ned_dist_sweep.sh` | Multi-ED scaling sweep, **real distance** (`--edGwDistanceM`); env-overridable axes (`DISTANCES`, `N_DEVICES`, …, `SIM_TIME`). |
| `run_paper_sweep.sh` | Alt paper-reproduction sweep: nGW 1/3/8 × simHours 1/6/24 × perMax 0.1/0.2/0.3 × fec, 100 EDs, 4000 m radius. |
| `run_fec_check.sh` | FEC sanity/spot check. |
| `run_poc_parallel-adropt.sh` | 2-ED capture/collision proof-of-concept. |

**Convenience wrappers (ns-3 root):** `fastrun-adropt.sh` (build + SNR sweep + analyze), `fastrun-ned.sh` (build + nED sweep + analyze), `fastrun-no-adr.sh`.

**Analyze:**
```bash
cd /home/andrei/dev/ns3/ns-3-dev
python3 -m lora_analysis -i results/<run> -s adropt -p adropt -o plots/<run>
```
Outputs PNGs + `adropt_analysis.csv` into `plots/<run>/`. Paper figures auto-emit on every ADRopt SNR sweep (gated on the SNR axis being present).

---

## 4. FLoRa — scenarios & how to run

**Run a scenario (sim + JSON export + analyze, all in one):**
```bash
cd /home/andrei/dev/omnet/flora/simulations
bash ./run_flora_batch_export_and_analyze.sh --sim-jobs 12 examples/<scenario>.ini
```
Keep it in a foreground/`tmux` terminal (a WSL session blip kills detached jobs) — or launch fully detached with `setsid` (GNU parallel inside aborts on SIGHUP; plain `nohup` is NOT enough). The runner retries a failed run once and preserves logs in `simulations/failed_runs/`. `~3.3 h` for the 6,480-run SNR sweep on 12 cores. **Run counting is include-aware** (`flatten_ini` in the batch runner, added 2026-07-05): inis that keep axes/`repeat` in a shared `include` (e.g. the channel-grid and spread bases) are counted correctly; before this fix such inis silently ran only run 0.

**Convenience wrappers (`simulations/`):** `fastrun-adropt.sh`, `fastrun-ned.sh`, `fastrun-no-adr.sh`; `~/dev/chain_ned.sh` waits for the ns-3 nED sweep to finish, then launches the FLoRa one.

**Analyze manually (when needed):**
```bash
PYTHONPATH=simulations python3 -m flora_analysis.paper_plots analysis_results/<json_dir>
```

---

## 5. Scenario catalog (purpose of each)

| Scenario | Sim | Purpose | Axes |
|---|---|---|---|
| **SNR sweep** (`adropt_snr_sweep.ini` / `run_snr_sweep.sh`) | both | **Primary paper replication** (Fig 3 DER-vs-SNR, Fig 4 ToA-vs-SNR). 1 ED, fixed mean SNR per (ED,GW). | SNR −30…+10 dB @0.5 (81 pts) × GW {1,2,4,8} × {adropt,adrttn} × fec {on,off} × 5 reps = **6,480 runs** |
| **Multi-ED fixed-SNR** (`adropt_ned_fixedsnr.ini` / `run_ned_sweep.sh`) | both | **Contention scaling study.** Co-located EDs (position irrelevant under fixed-SNR → N equal contenders); how DER behaves as contender count grows. | SNR {−16,0} × nED 1..10 × GW {1,2,4,8} × {adropt,adrttn} × fec=true × 5 reps = **800 runs** |
| **Multi-ED reference-distance** (`adropt_ned_dist.ini` / `run_ned_dist_sweep.sh`) | both | **Real-path-loss contention study** (drops fixed-SNR), the "complete ADRopt analysis". EDs co-located at the origin, GW(s) ring at a swept ED-GW distance so every link is exactly `dist` apart and SNR is physical (~+13 dB @500 m to ~−7.5 dB @5000 m). Distance replaces SNR as the conditioning axis. ns-3 via `--edGwDistanceM`. **Fading is OFF** for this study (deterministic SNR per distance; ns-3 `FADING_MODEL=none`, FLoRa `enableRayleighFading=false`) — overrides the §2 global Rayleigh default. **ED timing is deterministic even-spaced** (ED *i* sends at `pktInterval·i/N`, identical in both sims; replaces FLoRa's old random `uniform(0,300)` and ns-3's synchronized start) ⇒ fully reproducible, no RNG in the ED schedule. | dist 500..5000 m @500m × nED {1,2,5,10,20,50,100,200} × GW {1,2,4,8} × {adropt,adrttn} × fec=true × **1 rep** = **640 runs/sim**. Contention emerges at high nED (spacing `300s/N` < frame airtime). Launch: `fastrun-neddist.sh` (each repo) or `~/dev/chain_neddist.sh` (both, sequential). |
| **Channel-effects grid** (`adropt_ned_chan_{ray,shadow,both}.ini` + shared `adropt_ned_channel_base.ini.inc` / `fastrun-channelgrid.sh` both repos, `~/dev/chain_channelgrid.sh`) | both | **"What is ADRopt missing" study**: same real-distance multi-ED setup swept under stochastic channels — `ray` (i.i.d. Rayleigh), `shadow` (per-frame log-normal σ=3.57 dB), `both` (realistic urban). Baseline `none` = the existing neddist datasets. ns-3 shadowing via new `--shadowingSigmaDb` (per-frame `RandomPropagationLossModel`+normal, mirrors FLoRa's `sigma`); runner envs `SHADOWING_SIGMA`, `RUN_TAG`. Stochastic ⇒ **3 reps**. | per channel: d {1000,2500,4000} × nED {1,10,50,100,200} × GW {1,2,4,8} × {adropt,adrttn} × fec=true × 3 reps = **360 runs/channel/sim** (1080 total per sim) |
| **Multi-ED SPREAD (heterogeneous, frozen random)** (`adropt_ned_spread_{none,both}.ini` + `adropt_ned_spread_base.ini.inc` / ns-3 `run_ned_spread_sweep.sh` via `--topologyFile`) | both | **Heterogeneous-links study**: EDs at RANDOM positions, drawn ONCE (uniform disc R=4000 m, **seed=20260705**, 200 EDs, distances 352–3991 m) and FROZEN — identical in both sims forever. Generator `~/dev/ned_topology/gen_spread_topology.py` (refuses to overwrite; outputs `spread_topology.csv` for ns-3, `spread_eds/gws.ini.inc` for FLoRa). nED=k uses the first k EDs. Per-ED SF assignment emerges (verified: SF7/8/9 mix at nED=10). GWs: 1=centre, 2/4/8=ring 2000 m, 15 m mast. | nED {10,50,100,200} × GW {1,2,4,8} × {adropt,adrttn} × fec=true; channels: `none` (1 rep, 32 runs) / `both` σ=3.57+Rayleigh (3 reps, 96 runs) per sim |
| **Multi-ED real-distance (circle)** (`adropt_ned_sweep.ini`) | FLoRa | Earlier real-path-loss variant — EDs added 1-by-1 on a frozen 1000 m circle (link-identical), SNR set by geometry. Topology template in `~/dev/ned_topology/`. | nED 1..10 × GW {1,2,4,8} × {adropt,adrttn} × fec=true × 5 reps = **400 runs** |
| **Paper-reproduction sweep** (`adropt_fec_min.ini` / `run_paper_sweep.sh`) | both | Larger-network variant: 100 EDs, 4000 m radius, sweeps sim duration / perMax. | GW {1,3,8} × simHours {1,6,24} × perMax {0.1,0.2,0.3} × fec {on,off} |
| **ADRopt no-FEC compare** (`adropt_compare.ini`) | both | Cross-simulator **diagnostic**: 2 EDs + 1 GW placed identically in both sims to locate where received-frame deltas come from (NoColl = PHY baseline; Coll = capture/power-gap effects). | NoColl, Coll configs |
| **Capture** (`omnetpp-scenario-capture{,-adropt}.ini`) | FLoRa | 2-ED **capture-effect** study (one ED captures the channel). `-adropt` adds ADRopt+FEC. Needs vector recording. | distance/SF/TP sweep |
| **Collision** (`omnetpp-scenario-collision{,-adropt}.ini`) | FLoRa | 2-ED **collision** study (same-SF mutual loss below capture threshold). `-adropt` adds ADRopt+FEC. | distance/SF/TP sweep |

---

## 6. Analyzers — what they produce

- **ns-3 `lora_analysis`** and **FLoRa `flora_analysis`** — parallel Python packages, kept feature-aligned. Produce per-run PNGs + `adropt_analysis.csv`. Plot conventions are identical across both (no-FEC: circle/dashed; FEC: triangle/square/solid; SNR plots (14,6); colors index GW count; one file per algorithm `*_adropt.png` / `*_adrttn.png`).
- **Paper figures** (`paper_figures.py`, byte-identical in both packages — edit both): auto-emitted on every ADRopt SNR sweep. `fig3_der_vs_snr_panels.png` (4 GW panels, ADR-TTN black/ADRopt red, 0.01 line + paper threshold marker), `fig4_toa_overhead_vs_snr.png` (FLoRa only — needs `finalSF`/`finalNbTrans`), and `*_all` uncoupled 4-series variants for our own analysis. 99% Student-t CIs (n=5 FLoRa / n=4 ns-3).
- **Loss / capture / collision breakdowns:** include a conservation check (`total_sent == delivered_ns + Σlosses + redundant`, prints PASS/ANOMALY) and a "Redundant (NbTrans/dedup)" non-loss category. DER labels are disambiguated: `DER_extr` = delivery (received/sent), `DER_err` = paper Fig 3 after-FEC error rate.
- **Multi-ED (nED) analysis — `-s ned`** (built into both packages; `_analyze_ned` in each `core.py`, identical body): the standard adropt analyzer groups by (snr, GW, adr, fec) and so **blends** ED counts. `-s ned` instead puts **nED on the x-axis** and emits `der_err_vs_ned_*` (log) + `der_extr_vs_ned_*` (extraction rate, the optimization target) per conditioning value, plus `ned_summary.csv`. It auto-picks the conditioning axis: **SNR** when `meanSnrDb`/`snrDb` is populated (fixed-SNR sweeps → `*_snr<v>.png`), else **distance** (`distance_m`, real-path-loss sweeps → `*_d<v>.png`). Styling: each `(GW, algorithm, FEC)` curve gets a **distinct color** (so curves stay separable even with a single GW), plus **linestyle = algorithm** (adropt solid / adrttn dashed) and **marker = FEC** (^ on / o off). The FLoRa loader exposes `distance_m` from the `dist` itervar; ns-3 writes `distance_m` directly. The FLoRa batch runner auto-detects `*ned*` scenarios and runs `-s ned` (so a ned sweep produces only the ned plots + `ned_summary.csv`, matching ns-3 — no stray gateway/SNR/paper plots). The older standalone `~/dev/ned_topology/analyze_ned.py` still exists for the cross-sim ns-3-vs-FLoRa overlay. *(Planned: a whole-run aggregate overview for bigger distance×SF×TP×nED sweeps, analogous to the base/collision/capture comparison — not yet built.)*
- **`compare_simulators.py`** (`~/dev/compare_adropt/`): ns-3-vs-FLoRa-vs-paper overlays + `comparison_summary.csv` (the threshold-SNR benchmark; paper plateau marked as vertical lines). **Defaults still point at older sweeps — repoint to the §8 canonical dirs before regenerating.**
- **`analyze_ned.py`** (`~/dev/ned_topology/`): adds the **nED axis** the standard adropt analyzers lack (they blend ED counts). Per-(snr,GW,adr,fec) DER_err-vs-nED plots + `ned_summary.csv`, plus an ns-3-vs-FLoRa overlay when both `--ns3` and `--flora` are given.
- **Vector verification** (FLoRa): `verify_adropt_vectors.sh` runs ONE config with selective `--**.trace_*.vector-recording=true`; `verify_vec_out/analyze.py` writes `toa_der_summary.csv`. Use for energy/airtime claims (see §7 ToA caveat).
- **Study diagnostics** (`~/dev/ned_topology/`): `verify_channel_grid.py` (skeptical validation of a channel-grid run: counts, rep stochasticity, channel-applied fingerprints, cross-sim extraction), `diag_undershoot.py` (raw-PLR-vs-PER-target analysis behind §9), `compare_spread.py` (ns-3-vs-FLoRa pivot on the frozen spread topology), `check_legend_parity.py` (asserts both sims' ned plots use identical legend/color/marker mapping).

---

## 7. Paper benchmark & known caveats

**The paper's headline metric** is the SNR at which ADRopt+FEC reaches **DER < 0.01** and stays below (§VI: 1 GW ≥ −21.5 dB, 8 GW ≥ −25 dB). 0.01 is a max-acceptable **ceiling**, not a setpoint — at high SNR even the cheapest config (SF7/NbTrans1) is far above the demod floor, so DER → ~0 ("over-satisfied"). Use this threshold benchmark, **not** `COUTAUD_REFERENCE` (a fabricated plateau dict still present but dead/unused in both `config.py` — do not use it).

**Open caveats (not blocking the core result):**
1. **ns-3 collision-ADRopt counter anomaly** — in the 2-ED collision-ADRopt scenario the breakdown does not conserve (`ns_ul_rx_ok_total > mac_ed_ul_tx_req_total`; receive counters count physical receptions across both EDs + NbTrans, sent counter is logical/ED1-centric). A **C++ counter-emission issue** (needs a logical-sent or both-ED physical-TX counter); plain collision + capture + base all conserve. The Python loaders cap `received≤sent`, which masks it.
2. **ToA / Fig 4 from `finalSF` is unreliable** — ADRopt re-issues config ~1000×/run; the end-of-run `finalSF`/`finalNbTrans` scalar can overstate ToA up to ~19% (1 GW −16 dB). Reconstruct ToA from `trace_adropt_sf`/`trace_adropt_nbtrans` vectors for any airtime/energy claim. (DER scalars are exact — verified to machine precision.)
3. **FLoRa residual +1.5 dB multi-GW ADRopt SNR optimism** → small ~1–4% DER wiggles in a narrow transition band. Next lever would be an N-gateway order-statistic correction to `snrApproxMax`. Low priority (qualitative + first-crossing parity already achieved).
4. **ADR-TTN high-SNR depth differs** — ns-3 ≈ paper (~0.29 @ +5 dB/1 GW), FLoRa milder (~0.10), from a second-order PHY reception/censoring difference. Affects ADR-TTN depth only, not ADRopt.
5. **Figs 5 & 6 (real-world PTx replays) — not reproducible.** They need the paper's recorded LoRa traces (refs [6][15][17]) + a PTx-sweep replay scenario; our campaign is synthetic Rayleigh swept over SNR with PTx fixed at 14 dBm.
6. **FLoRa ADRopt downlink starvation under heavy contention** (found 2026-06-29) — in the multi-ED real-distance study, at high nED (≈200) with EDs at the initial SF12, FLoRa's EDs get **locked at SF12** and delivery collapses (~60–74% vs ns-3's ~99%). Root cause: FLoRa sends the ADR SF-lowering downlink on the ED's **uplink channel+SF** (`NetworkServerApp.cc:790–791`) and the GW is duty-cycle limited (`LoRaGWMac.cc`, SF12→14.5 s block), so under SF12 channel saturation the downlink can't get through → EDs never told to drop SF. ns-3 uses a **dedicated RX2 downlink channel** and is unaffected. A **modeling difference, not a bug** (ns-3's is more standards-accurate). nED≤100 is unaffected and both sims agree. **SF-sweep result (2026-07-05, nED=200):** the collapse reproduces at **initial SF ≥ 11** (EDs locked at SF12, der ~0.75, GW duty-cycle drops 265–348); initSF ≤ 10 recovers (der ≥ 0.978); initSF=7 immune; **ns-3 ~1.0 at every SF** — a dynamical tipping point (higher start SF → channel saturates before the drop-to-SF7 downlink escapes). Fully documented + one-command reproduction: `~/dev/downlink_starvation/` (`README.md`, `reproduce.sh` sweeps nED {1,50,200} × initSF {7..12} for both sims, scenario `flora/simulations/examples/adropt_downlink_starvation.ini`).
7. **ADRopt shadowing undershoot (found 2026-07-05, BOTH sims — an algorithm limitation, not a sim bug):** under Rayleigh+shadowing (σ=3.57) ADRopt blows through its raw-PER budget (d4000: PLR 0.56 vs target 0.3) because its SNR estimator and FER model are Rayleigh-only → picks too-cheap configs → FEC cliff → extraction ~0.87 co-located / ~0.92 spread at 1 GW, and **ADR-TTN beats ADRopt** there. Masked by GW diversity (4–8 GW ≈ 100%). Root cause + fix design in **§9**; diagnostics `~/dev/ned_topology/{diag_undershoot.py, verify_channel_grid.py, compare_spread.py}`.

---

## 8. Current canonical datasets & status

| Dataset | Path |
|---|---|
| ns-3 SNR sweep | `results/run_snr_20260621_191821` (6,480 rows) |
| FLoRa SNR sweep | `json_exports/json_20260622_074328_adropt_snr_sweep_7856` (6,480 rows) |
| ns-3 multi-ED (nED) | `results/run_ned_20260628_110554` (800 rows) |
| FLoRa multi-ED (nED) | `json_exports/json_20260628_120003_adropt_ned_fixedsnr_0660` (800 rows) |
| nED analysis output | `~/dev/ned_topology/ned_plots/{ns3,flora,overlay}/` |
| ns-3 real-distance baseline (`none`) | `results/run_neddist_20260629_090252` (640 rows) |
| FLoRa real-distance baseline (`none`) | `json_exports/json_20260629_095839_adropt_ned_dist_4928` (640 rows) |
| ns-3 channel grid (ray/shadow/both) | `results/run_neddist_{ray_20260705_080303, shadow_20260705_081749, both_20260705_083056}` (360 rows each) |
| FLoRa channel grid | `json_exports/json_20260705_091125_adropt_ned_chan_{ray_2329, shadow_8745, both_9356}` (360 each) |
| ns-3 spread (frozen random topo) | `results/run_nedspread_{spreadnone_20260705_133513 (32), spreadboth_20260705_133712 (96)}` |
| FLoRa spread | `json_exports/json_20260705_134158_adropt_ned_spread_{none_0257 (32), both_5736 (96)}` |

**Headline result — ADRopt+FEC DER<0.01 first-crossing SNR** (the paper's main metric):

| GW | FLoRa | ns-3 | Paper |
|---|---|---|---|
| 1 | −18.0 | −18.0 | −21.5 |
| 2 | −20.5 | −21.0 | −22.5 |
| 4 | −20.5 | −22.5 | −24.0 |
| 8 | −23.5 | −24.0 | −25.0 |

The two independent simulators agree within 0–2 dB (the core replication goal); both are ~2–3.5 dB more conservative than the paper — a shared modeling difference (FEC decoder strength / SNR estimate), not a sim-specific bug.

**Multi-ED scaling — flat.** After-FEC DER_err stays ~0 across nED 1..10 at both SNRs in both sims (10 co-located EDs at the realistic 300 s interval is far below saturation). FLoRa sits at a steady ~2% floor, ns-3 at ~0.06% mean — the same residual sim offset, no nED trend. Contention only appears at a much lower inter-packet interval (>duty cycle) or hundreds of EDs.

**Channel-effects grid results (2026-07-05).** With fading off, both sims ~100% everywhere up to nED=100 (contention first bites at nED=200 where spacing 300s/N < airtime). Under stochastic channels the raw-PLR degradation ordering is `both > ray > shadow` (physically correct), FEC+NbTrans absorb it at short/mid distance, and reps genuinely vary (verified: `~/dev/ned_topology/verify_channel_grid.py`). **The key negative finding is the ADRopt shadowing undershoot — see §7 caveat 7 / §9.**

**Spread-topology results (2026-07-05, frozen random 200-ED disc, seed 20260705).** Heterogeneous per-ED SF assignment works in both sims (SF7/8/9 mix at nED=10). Cross-sim: agreement everywhere except the two known mechanisms — (a) `none`/nED=200: FLoRa 83% vs ns-3 100% at 1 GW = the **downlink starvation** (§7 caveat 6) in heterogeneous form; (b) `both`/1 GW: both sims lose 7–13% = the **shadowing undershoot** (§7 caveat 7). **Headline inversion:** at 1 GW under the realistic channel, ns-3's ADR-TTN baseline (96.3%) *beats* ADRopt (~92%) — the paper's algorithm loses to its own baseline; blunt margins absorb unmodeled variance better than precise Rayleigh-only optimization. GW diversity (4–8 GW) heals everything to ~99–100% in both sims. Comparison script: `~/dev/ned_topology/compare_spread.py`.

---

## 9. Improvement proposal — variance-aware ADRopt (designed, NOT yet implemented)

**Motivation (measured):** stock ADRopt violates its own raw-PER contract (PERmax=0.3 with FEC) as channel variance grows beyond its model. ns-3, d=4000, raw PLR: none 0.087 ✓ → ray 0.393 → shadow 0.424 → **both 0.559 (97% of rows over target)** → past the redundancy-2 FEC ~50% recovery cliff → extraction 0.87 (flat in nED ⇒ link-model failure, not contention). Diagnostic: `~/dev/ned_topology/diag_undershoot.py`.

**Root cause (code):** two Rayleigh-only assumptions in `src/lorawan/model/adr-opt-component.cc` — (1) `ComputeSnrApproxMax` (~line 476) corrects the max-of-20 SNR window using the **Exp(1) order statistic**; with extra shadowing variance the observed max overshoots more than the correction assumes → snrHat biased high; (2) the FER model (~line 510) `FER = 1 − exp(−10^((floor−snrHat)/10))` is the **pure-Rayleigh closed form**; the Rayleigh×log-normal composite has a heavier low tail. Both biases are optimistic and compound. (FLoRa's ADRopt shares the same structure.)

**Design:** self-calibrating variance margin. ADRopt already holds 20 per-frame SNRs — use their spread: observed std `s`; pure Rayleigh implies std(10·log10 Exp(1)) ≈ **5.57 dB**; `σ_extra = sqrt(max(0, s² − 5.57²))`; subtract `k·σ_extra` (k≈1.3, tunable) from snrHat before the SF×NbTrans search. No new radio knobs; **zero effect on a pure-Rayleigh channel** (σ_extra≈0 ⇒ paper replication untouched). Implement identically in both sims (~15 lines each).

**A/B testbed & success criteria:** the frozen spread topology (`both` channel, 1 GW): extraction ≥ 0.99 (from ~0.92 ns-3 / ~0.87 FLoRa) while remaining cheaper in ToA than ADR-TTN; regression: unchanged paper SNR-sweep thresholds (§8 headline table).
