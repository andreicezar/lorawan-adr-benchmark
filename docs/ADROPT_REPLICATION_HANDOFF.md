# ADRopt Replication — Reference

> **Whole-project status (2026-11-18): start from [`STAREA_PROIECTULUI.md`](STAREA_PROIECTULUI.md)**, in Romanian. It covers in one place what is replicated, every scenario and its result (Garlisi included), the differences between the simulators, the deliverables and everything still open. Its §9 lists the contradictions and stale notes found in this document; they were corrected here on 2026-11-18, each place marked "corrected 2026-11-18".

> **Article 2 (2026-10-27): start from [`ARTICOL_2_HANDOFF.md`](ARTICOL_2_HANDOFF.md)** — its documents and generators, where every number comes from, the decisions taken, what is still open, and the tools (`scripturi/tools/articol_2/`: test build, number check, deck translation helper).

> **Status (2026-09-27):** campaign complete in both simulators and re-examined on a second axis. **Energy per device** is now measured (ns-3 output added 2026-09-24; FLoRa already recorded it) and compared on FLoRa's transmit-current table. A **FLoRa verification campaign** (36 runs, `rezultate/flora/flora_2609/`) ran every arm that an algorithm-level claim needed and only ns-3 had. **Result (§9g):** six effects reproduce in both simulators — ADRopt beats the standard without FEC (+7.5 / +8.8 pp), margin and threshold raise delivery with FEC, the threshold acts only inside the window `[k_t, k_P)`, the guard is **bit-identical-inert** whenever `t < r·PERmax`, and the guard helps when the threshold is absent. Four do **not**: the margin's no-FEC gain (+2.27 ns-3 / −1.88 FLoRa — the old "corrections add 2.4 pp" claim is withdrawn), the shape of the η curve with FEC (flat / rising), the sign of power control on the hold-out topology, and corrected-vs-standard in the dense cell. A **shared-code deviation** was found and fixed as an option: our ADRopt fallback raised TX power to max although the paper holds power constant (`FallbackKeepTxPower`, §9g.3). Frame counts proved a misleading cost proxy (all corrections: +23% frames, −1.5% energy vs standard, ns-3). All documents were rebuilt 2026-09-27 (§11). **Open:** why FLoRa's η curve keeps rising; the ~7× absolute-energy gap between simulators; which device model (with or without LoRaWAN ADR backoff) is closer to real hardware; FLoRa still carries the old fallback (it never fired there). *(Corrected 2026-11-18, §9g.3: FLoRa has no separate fallback switch. With `adrOptEnablePowerControl = false`, which every FLoRa arm without power control sets, its fallback already keeps the current power, as the paper does; with `true`, the NED default, it raises the device to 14 dBm. FLoRa also has a device-side ADR backoff: ADRACKReq after 64 uplinks without a downlink, SF + 1 after 96, never TP.)*

> ⚠️ **2026-09-28 — read [`ADROPT_HISTORY.md`](ADROPT_HISTORY.md) first.** It is the complete, regenerated inventory (every scenario, every result, from raw data; `python3 scripturi/tools/build_history.py`). It records three measurement problems found 2026-09-27 that the status above predates: (1) ns-3 `mac_sent` misses NbTrans repetitions 3…n — every ns-3 frame count in the documents is low (e.g. "+23% frames" is +7.4% physically); physical frames = Σ `sentPackets` in `_nodes.csv`; (2) **FLoRa dropped every NbTrans repetition when the ED duty cycle was on** (`LoRaMac.cc`, `nbTransRetx` vs `dcTimeOff`; our code — FLoRa 1.1.0 has no NbTrans, AFLoRa defers rather than drops) — the hold-out and real-world FLoRa runs never repeated a frame, so FLoRa hold-out results involving NbTrans are invalid, including the hold-out rows of the scorecard below. **Fixed 2026-09-28** (duty-cycle-off runs verified bit-identical); rerun 2026-09-28 (`flora_2809/verificare/`, 30 runs, repetitions verified): the hold-out now reproduces in most steps — ADRopt > standard without FEC (+9.14 / +4.63), margin+threshold without FEC negative in both (−6.89 / −1.53), power step with FEC still opposite (−1.95 / +1.63); (3) the threshold campaign ran 150,000 s (123 runs), not 260,000 s / 114. Also: without FEC none of our corrections gives a reproduced gain (power alone −9.5 pp, ns-3). And (2026-09-28): the original paper compares ADRopt **with** FEC against the standard **without** FEC; with FEC for both, under the paper's conditions, the two are equivalent (±1.5 dB) — ADRopt's algorithmic advantage is the FEC-less one (ADROPT_HISTORY S2). All documents now state coding + conditions for every ADRopt-vs-standard claim and carry the corrected numbers (changelog 2026-09-28).

> ⚠️ **2026-10-01 — decision cadence.** Every campaign listed in §8 ran with the **initial cadence**: ADRopt re-decided at every received frame, and standard ADR was evaluated differently per port. Since 2026-09-28/29 both ports use the paper's cadence by default: one ADRopt decision per 20 frames, always sent, and standard ADR at the TTN cadence. Legacy behaviour stays reproducible and bit-identical with `--adrDecisionPeriod=1 --adrTtnCadence=false` (FLoRa: `adrOptDecisionPeriod = 1`, `adrTtnCadence = false`).
>
> What changed under the paper's cadence (ADROPT_HISTORY S2, S12):
> - **SNR threshold:** it moves 0–2.5 dB toward the paper (1 GW: −18.0 → −19.5 dB in both sims). The sims agree within 0–1 dB and sit 0.5–2 dB from the paper. *(Values of that date. Final campaign, with the 1 % budget and the FLoRa decoder fixed: 0–0.5 dB between the sims, 1–2.5 dB from the paper; §8, corrected 2026-11-18.)*
> - **Dense cell at 500 devices:** 10 of 17 verdicts hold. The η=2 margin with FEC and unguarded power weaken, so η needs retuning.
>
> The reduced cell (first N devices, everything else identical) is calibrated against the archive:
> - **N=500:** keeps all 13 §5.1 verdicts, but not the magnitudes.
> - **N=250:** too small for the contention-driven effects.
>
> Tools:
> - FLoRa: `scripturi/ned_topology/gen_redus_inis.py`, `omnet/flora/simulations/ruleaza_redus.sh`, `ruleaza_redus_snr_prag.sh`.
> - ns-3: `scratch/adropt/run_dense1k_redus.sh`.
> - Comparison: `scripturi/istoric/tools/compare_redus.py`, `python3 -m lora_analysis prag` (formerly `tools/compare_snr_prag.py`).
> - Reduced results go to `rezultate/ns3/results_redus/` and `rezultate/flora/redus/`, never `results/`.
>
> Documents were updated on 2026-10-01: Fig. 2 uses the new cadence, everything else is labelled "initial cadence". Still open, only if 1000-device numbers with the paper's cadence are wanted:
> - aligning path loss in ns-3 `adropt.cc`;
> - a common power rule;
> - retuning η;
> - measuring standard ADR in the SNR sweep.

> ⚠️ **2026-10-03 — final campaign under EU conditions ([`ADROPT_HISTORY.md`](ADROPT_HISTORY.md) S13).** The EU 1% duty cycle is mandatory in every scenario. ns-3 always enforces it; FLoRa disables it by default (`LoRaMac.ned`), so FLoRa's dense-cell and SNR-sweep runs had none. The final campaign runs both simulators with the paper's cadence, FLoRa path loss (2.08 / 103.139 dB at 100 m), the 1% device duty cycle, and ADRopt with a 1% airtime budget in its search (see "The settings", §budget).
> - Done: path loss aligned, η retuned (η = 8), standard ADR measured in the SNR sweep. Still open: a common power rule; power control, guard, fleet join, threshold campaign and energy frontier under EU conditions (they stay labelled "initial campaigns"). All but the threshold campaign were done on 2026-10-05 (note below).
> - Recommendation: with FEC, ADRopt + η 8 + t 0.05; without FEC, uncorrected ADRopt; both with the 1% budget.
> - All documents were regenerated on 2026-10-03; their numbers come from `articol_2/date_ue.py`.
> - Run: `scripturi/tools/ruleaza_ue.sh`, `scripturi/tools/ruleaza_p5.sh`. Print every number: `cd ~/dev/articol_2 && python3 date_ue.py`.

> ⚠️ **2026-10-05 — P6: the figures left on the initial campaigns, redone under EU conditions ([`ADROPT_HISTORY.md`](ADROPT_HISTORY.md) S14).**
> - **Common power rule** — the paper's: (SF, NbTrans) chosen at maximum power, maximum power for every configuration except (SF7, 1), the lowest feasible power there unless the guard blocks it. Option `TxPowerPaperRule` (ns-3, `--adrTxPowerPaperRule`) / `adrOptTxPowerPaperRule` (FLoRa), off by default, on with `MOD=ue`. Verified with `scripturi/tools/verifica_regula_putere.py` plus an inverse control (`redus/verificare_putere/control/`).
> - **Exact ns-3 energy:** `adropt.cc` also integrates transmit energy with FLoRa's current table on every transmission (`energyTxFloraJ` in `_nodes.csv`). `date_ue.py` uses it for the dense cell (`ENERGIE` reruns; delivery and frames bit-identical to the originals, checked on load). The old final-power conversion was badly off for the power arms.
> - **Results** (ns-3 / FLoRa, dense cell, with FEC): unguarded power −0.75 / −0.96 pp; the guard vs unguarded power +3.21 / +2.27; guarded power on top of margin + threshold −2.12 / −1.25 — all reproduced. 4 km: ADRopt + budget below the standard from 10 to 100 devices in both. Fleet join: FLoRa never converges (≤ 0.1 commands per device); in ns-3 ADRopt + budget leads the standard by +2.9 / +10.9 / +14.1 pp at 1 / 2 / 4 gateways.
> - Recommendation unchanged: with FEC, ADRopt + budget + η 8 + t 0.05, without power control; without FEC, ADRopt + budget.
> - Run: `scripturi/tools/ruleaza_actualizare.sh` (log `rezultate/flora/redus/actualizare.log`). Still open under EU conditions: the long threshold campaign only.

> ⚠️ **2026-10-05 (evening) — the remaining initial-campaign results, redone under EU conditions ([`ADROPT_HISTORY.md`](ADROPT_HISTORY.md) S14b); in the documents since 2026-10-06.**
> - **No-FEC SNR sweep (Table I):** the standard never reaches DER < 0.01 up to +10 dB in either sim; mean error at SNR ≥ 0 dB: ADRopt + budget 0.010 / 0.003, standard 0.22 / 0.17 (ns-3 / FLoRa).
> - **Power on the verification topology** (paper rule in both): with FEC −0.84 (n.s.) / −2.08 pp (same sign now; initially −1.95 / +1.63 with different rules); without FEC +8.76 / +6.17 pp, because without power control ADRopt keeps the 2 dBm start power. **PER_max 0.25 threshold:** +5.58 / +4.20 pp (> 40 σ), inert at 0.01. **Downlink starvation (Fig. 12):** onset still at initial SF11 in FLoRa (75–76% at 200 devices); ns-3 ≥ 98.8%.
> - **Guard inertness:** identical in ns-3; FLoRa identical on verification and on dense rep1–2, but dense rep0 differed in every device although the code makes the guard inert. Rerun on 2026-10-06 (`scripturi/tools/verifica_repetabilitate_flora.sh`): pow and powguard rep0 come out bit-identical with each other and with the earlier pow run, while the P6 powguard rep0 run does not reproduce itself (same config, same binary). The guard is inert in FLoRa too; **FLoRa does not always reproduce the same run** (cause not found) — confirm FLoRa bit-identity by rerunning. Table III has no rows marked * any more.
> - **Guard derivation dropped (2026-10-06):** r = 10^(−ΔTP/10) assumes one-step power reductions; at (SF7, 1) both ports jump to the lowest feasible power (ns-3 P6: 32% of reductions are one step, 15% are 12 dB). r = 0.3 is an empirical choice; campaign 5 (4 dB step) was not run.
> - Run: `scripturi/tools/ruleaza_scurte.sh`, `scripturi/tools/ruleaza_putere_permax.sh` (both resume where they stopped). Fig. 12 now has a generator (`articol_2/build_fig_bilant.py`).
> - **Analyzers (2026-10-06):** every scenario analyzer on every final dataset, both simulators: `scripturi/tools/ruleaza_analizoarele.sh` → `~/dev/rezultate/analize/campania_finala/<scenario>/` (README lists the non-applicable ones and reading pitfalls). New results in the report, 5.16: with coding for both, ADRopt + budget uses 2–8× less airtime than the standard above the threshold (same curves in both sims, `figR_cost_toa.png`); FLoRa downlink: the standard issues 5–6× more commands, 35% not transmitted (gateway duty cycle); under the paper rule, margin + threshold + guarded power sends 99.8% of devices through 14 dBm.

> ⚠️ **2026-10-12 — FLoRa FEC window bug: FIXED in a separate tree, final-campaign SNR / 4 km / downlink sets rerun, whole final campaign rerun at 100 devices; plus an undeclared FEC deviation in both ports ([`ADROPT_HISTORY.md`](ADROPT_HISTORY.md) S15, changelog 2026-10-12).** Found while explaining slide 11 of the deck (dense cell with FEC: threshold +5.35 pp in FLoRa vs +1.70 in ns-3).
> - **Bug (ours, FLoRa only, in EVERY FLoRa coded run since May):** `omnet/flora/src/LoRa/FecDecoder.{h,cc}` (unchanged since 2026-05-09) has `MAX_WINDOW = 32` and a 32-bit coefficient bitmap; `ingestCodedFrame` uses only the first 32 sources of a coded frame's window. `SimpleLoRaApp::sendFecCodedFrame` combines all k ≤ `fecWindowSize` sources, sets bitmap bits with `1u << i` also for i ≥ 32 and reads `coefs[i]` past the 32-element vector (undefined behaviour). The inis use `fecWindowSize = 128` (paper footnote 10). The window base stays at source 0 until 128 sources, so with 101 sources per device (dense cell, verification) FLoRa recovered only sources 0–31; in the SNR sweeps (2,501 sources) the last 96 were never covered — exactly where the DER < 0.01 threshold is decided.
> - **Evidence:** old dense sets (July, Aug, Sep, Oct) recover 33–38% of lost packets vs 85–95% in ns-3 (32 of 101 sources coverable; two arms exceed 31.7% because losses are front-loaded — devices start at SF7 / 2 dBm). FLoRa was far below ns-3 only with coding (9.5–14.9 pp); without coding at most 1 pp below, usually above.
> - **Fix (applied 2026-10-12):** ns-3 convention — window ≤ 128, coefficients from (base, k), all k combined; the server also checks every recovered payload (`FEC_gf256_payload_mismatch`, must be 0). It lives in **`~/dev/omnet/flora_fec128/src`** (built; README there). The in-place edit of `omnet/flora/src` was refused by the auto-mode classifier, so **`omnet/flora/src` and every existing runner (`ruleaza_redus.sh` …) still use the buggy decoder**; to make the fix the default, copy the 5 changed files (`LoRa/FecDecoder.{h,cc}`, `LoRa/NetworkServerApp.{h,cc}`, `LoRaApp/SimpleLoRaApp.cc`) and rebuild. Old sources + old `libflora.so`: `omnet/flora/_vechi_2026-10-12_fereastra_fec/`.
> - **Verification:** the old library reproduces the archive; with the new one 1198 of 1208 reruns are bit-identical outside `FEC_gf256_total_recovered` / `LoRa_NS_DER_after_FEC_gf256`. The other 10 (4 km at 100–200 devices, downlink at 200 devices / SF 11–12) differ in trajectory. **Confirmed as FLoRa non-repeatability, not the fix** (control run by the user 2026-10-12, `omnet/flora_fec128/verifica_repetabilitate.sh`, ned4km nED = 100 adrttn rep1): the OLD library, rerun, differs from its own archived run in 2191 values (FEC recovered 12709 → 12752); the corrected rerun differs from the archive in 124. Wrongly recovered payloads: 0.
> - **Runners / analysis (the user runs; Claude prepares):** FLoRa `omnet/flora_fec128/ruleaza.sh` (parts `snr_ue scurte n100 snr_ref dense1000`, outputs `redus/<set>_fec128/`, `REIA=1`, `DRY_RUN=1`); ns-3 `scripturi/tools/ruleaza_n100.sh`; 100-device inis `scripturi/ned_topology/gen_n100_inis.py`; analyzers `scripturi/tools/ruleaza_analizoarele_n100.sh` → `~/dev/rezultate/analize/campania_n100/`; `articol_2/date_n100.py` points `date_ue` at the N = 100 folders; status deck `articol_2/prezentare/stare_2026-10-12/` (`genereaza.sh`).
> - **⚠️ OMNeT++ SIGTERM pitfall:** an interrupted run still calls `finish()` and writes results at the stop time, so its log contains "Calling finish()" (plus "SIGINT or SIGTERM received"); a SIGKILL during finish truncates the `.sca` (read as delivery 0 by `history_data`). Seven runs Claude stopped on 2026-10-12 entered the data this way (`n100` nofec_eta2 run 0, nofec_eta8 run 1; SNR standard runs 295–299); `flora_fec128/ruleaza.sh` now checks both markers; the user redid all seven the same day (`REIA=1 PARTI="snr_ue n100"`), and the analysis (`date_stare.py`, `history_s15._oprita`) still excludes any run with the marker or a truncated `.sca`. The original `ruleaza_redus.sh` has the same weakness (checks only "Calling finish()").
> - **Results with the fix.** SNR threshold (ADRopt + budget, 1/2/4/8 GW): FLoRa −19 / −20.5 / −22 / −23.5 dB vs ns-3 −19 / −21 / −22.5 / −24 → **0–0.5 dB** agreement (was 1–1.5 dB; the "1–1.5 dB" sentence is in Fig. 2's title, the article RO/EN and the SIITME abstract). 100-device cell, with coding: ADRopt + budget vs standard −1.60 / −0.71 pp (reproduces); + margin n.s. in both; + threshold +1.01 / +0.52 (reproduces); ADRopt + budget + margin + threshold vs standard n.s. in both (was "semne opuse" at 1000 with the buggy FLoRa). Caveat: 100 devices is ~10× less channel load (the calibration found 250 already loses contention effects) — these are verdicts of a small cell.
> - **Still to do:** the 1000/500-device FLoRa coded sets (`PARTI=dense1000`: 24 + 18 + 27 runs, ~57 CPU-h, ~10 h at 6 parallel); merging the fix into `omnet/flora/src`; regenerating the documents (FLoRa coded numbers, the "1–1.5 dB" claim, Fig. 8 / Fig. 12 downlink captions, the §9 downlink-starvation attribution); the per-device list of received FEC frames (proposed, not done). *(Status 2026-11-18: the coded sets were rerun and every article-2 document regenerated by 2026-10-24; the fix is still not merged into `omnet/flora/src`. The downlink-starvation attribution in this document was corrected on 2026-11-18, §7 caveat 6.)*
> - **Deviation from the paper, both ports (declared in the documents since 2026-10-24):** the paper piggybacks the redundancy in every frame (payload 15 → 1 + (15 + 3) × 2 = 37 B, footnote 13; same frame count as without FEC). Our ports send separate frames, source and coded alternately (S, S, C, S, C …), 15 B of data plus a FEC header each — 2 frames per data unit, half the data rate of the no-FEC arms at the same 300 s period. Same average data and redundancy at the server under independent losses, but different airtime, energy, collision exposure and 1% budget use per data unit. ADRopt-vs-standard comparisons with FEC for both share the factor; it does not cause the cross-sim gap. The report says „Codarea inter-pachet este evaluată ca în lucrarea originală" (`build_raport_utcn.py`) — inexact. Recommendation: declare it in the documents rather than change it (changing it would mean rerunning every coded arm in both simulators).

> ⚠️ **2026-10-24 — final-campaign configuration audited; verification coded ns-3 arms switched to the faithful fallback; every article-2 document updated ([`ADROPT_HISTORY.md`](ADROPT_HISTORY.md) S18, [`VERIFICARE_CONFIGURARE.md`](VERIFICARE_CONFIGURARE.md), changelog 2026-10-24).**
> - **Audit** (`bash ~/dev/scripturi/tools/audit_configuratie/ruleaza.sh`, read-only, ~3 min): positions, channel, traffic, ADR parameters, 1% budget formula and FEC window are identical in both simulators. Differences: ns-3 coded arms kept the old fallback (14 dBm); frames 24/28 B (ns-3) vs 32/40 B (FLoRa, +6…36% airtime); 200 (FLoRa) vs ~216 (ns-3) packets per ED; separate coded frames vs the paper's piggyback; FLoRa EDs receive only 30–85% of transmitted commands (D9); D11 deletes ≤ 0.76% of packets; ns-3 downlink-blocking runs used FEC window 32; D8.
> - **Switch:** `articol_2/date_plasa.py` (overlay, like `date_fec128.py`) makes the verification coded non-power ns-3 arms come from `run_holdout_plasacod_20261012_222550`. Two verdicts change: ADRopt + budget + margin + threshold vs standard with coding → ns-3 only (−3.19 / +0.82); the budget on margin + threshold → n.s. in both. Abstract/conclusions: "within 1.2 pp" became "within 0.5 pp in the dense cell; on verification level in FLoRa, 3.2 pp below in ns-3". P1 coded η = 32 (9.3% at 14 dBm) has no faithful rerun — declared.
> - **Duty cycle:** reported as the simulators declare it, 1% in both (user decision); FLoRa's effective share (code estimate 1.14–1.52%) to be measured later.
> - **Documents:** article 2 RO/EN, UTCN report (new 6.12), SIITME abstract, decks RO/EN (new slide "Ce am verificat după campania finală"), derivation note; the user regenerates them (commands in the changelog).

Replicate **Coutaud, Heusse, Tourancheau — "Adaptive Data Rate for Multiple Gateways LoRaWAN Networks" / ADRopt (IEEE WiMob 2020, DOI 10.1109/WiMob50308.2020.9253425)** in **two independent simulators** (ns-3 + OMNeT++ FLoRa), without forcing/hardcoding results. We implemented **ADRopt** (the paper's ADR algorithm) and an **inter-packet FEC** scheme in both. Deliverable: a three-way comparison (ns-3 vs FLoRa vs paper).

Paper text: `~/dev/documente/adropt_paper.txt` (verified to be the WiMob 2020 paper above — contains "Algorithm 1 ADRopt-Server"); source PDF: `~/dev/documente/ADRopt-Adaptive Data Rate for Multiple Gateways LoRaWAN Networks.pdf`. **Note:** earlier revisions of these docs mislabeled the paper as "Fragmentation and Forward Error Correction for LoRaWAN small MTU networks" (a *different* Coutaud paper on the FEC scheme) — the ADRopt algorithm itself comes from the "Adaptive Data Rate for Multiple Gateways" WiMob paper; the implementation was always faithful to its Algorithm 1.

**Our own article 1 (SIITME 2026, paper ID 54 — accepted, revised 2026-08-24; published in IEEE Xplore on 2026-12-03, pp. 43–50, DOI 10.1109/SIITME71923.2026.11811431):** *„Pre-validare deterministă între simulatoare pentru benchmarking-ul ADR în rețele LoRaWAN”* / EN *“Deterministic Cross-Simulator Pre-Validation for LoRaWAN ADR Benchmarking”* — Puiu & Pop, UTCN. (Submitted as *„Metodologie de validare între simulatoare…”*; the title was changed in rev1 at the reviewers’ invitation — cite the new one.) It proposes the deterministic cross-simulator pre-validation protocol (BASE / COLLISION / CAPTURE) on ns-3 + FLoRa across 2,336 configurations (2,028 BASE / 14 COLLISION / 294 CAPTURE). **This whole ADRopt campaign is its declared follow-up** — the article states the protocol is a preliminary step "pentru evaluarea ulterioară a ADRopt", and its Limitations section lists exactly what an extension needs: fading, shadowing, realistic downlink/duty-cycle, statistical replication, realistic topologies, multi-GW, variable traffic. Every one of those is covered by the studies below. Our 2026-07-20 deterministic re-validation **reproduced article 1's published figures exactly** (BASE byte-exact; the 18 divergent CAPTURE rows we measure *are* its reported 6.1 pp COLLISION-class delta) — the published result is reproducible across all subsequent code churn. PDF: `D:\10_Work\School\Doctorat\anul_3\articol_1\` (rev1 files carry the `- rev1` suffix; the accepted originals sit beside them untouched). Working documents — the response-to-reviewers letter and the verified reference list — are one level up in `articol_1_documente_lucru\`, deliberately outside the submission folder.

This document is a **reference for what is supported** — scenarios, settings, configurations, and how to run them. It is not a change history — see [`ADROPT_CHANGELOG.md`](ADROPT_CHANGELOG.md) for the dated timeline of code changes, campaigns, and outcomes.

---

## 1. Environment & paths

Everything runs in **WSL ubuntu-22.04**; the Windows host sees files via `\\wsl.localhost\ubuntu-22.04\...`. Run Linux commands as `wsl -d ubuntu-22.04 -- bash -c "..."` from PowerShell, or use the Bash tool (note: the Bash tool's bare `python3`/`cd /home/...` resolve to Windows — always wrap in `wsl -d ubuntu-22.04 -- bash -lc '...'`).

| What | Path (WSL) |
|---|---|
| Layout of `~/dev` (since 2026-10-14, one folder per kind) | `~/dev/README.md`: `documente/` (this file and the other documents), `scripturi/`, `rezultate/`, `articol_1/`, `articol_2/`, the simulators `ns3/` and `omnet/`, `_vechi/` |
| ns-3 root | `/home/andrei/dev/ns3/ns-3-dev` |
| ns-3 scenario (single, parameterized) | `scratch/adropt/adropt.cc` |
| ns-3 runners | `scratch/adropt/run_*.sh` |
| Analysis package (single source, both simulators) | `~/dev/scripturi/lora_analysis/` (the ns-3 root and `omnet/flora/simulations/` have links to it): `python3 -m lora_analysis <analysis> [--sim flora]` — analyses `snr`, `ned`, `phy`, `pierderi`, `celula`, `cauze`, `putere`, `campanii`, `repetitii`; comparisons of the two simulators `pasi`, `eta`, `prag`, `prag_fara_codare`, `garda`, `downlink`, `phy_compara`, `phy_rezultate`; one reader per simulator (`ns3.py`, `flora.py`), one set of statistics (`stats.py`); see its `README.md` (also: where every former script went) |
| Historical analyzers (unchanged, not maintained) | `~/dev/scripturi/istoric/` (`README.md`: what each computed, on which data) |
| ns-3 results / plots | `~/dev/rezultate/ns3/results/<run>/` (reduced cells: `results_redus/`), `~/dev/rezultate/analize/ns3/<run>/`; in the ns-3 root, `results`, `results_redus` and `plots` are links to them, so the runners and the `results/<run>` names in this document still work |
| FLoRa root | `/home/andrei/dev/omnet/flora` |
| FLoRa scenario inis | `simulations/examples/adropt_*.ini`, `omnetpp-scenario-{capture,collision}*.ini` |
| FLoRa batch runner | `simulations/run_flora_batch_export_and_analyze.sh` |
| FLoRa analysis | `python3 -m lora_analysis <analysis> --sim flora` (since 2026-10-14; the FLoRa PHY analyzer moved unchanged to `scripturi/lora_analysis/phy/flora/`). `simulations/flora_analysis/` is gone (backup `~/dev/_vechi/comasare_flora_2026-10-14/`) |
| FLoRa results | `~/dev/rezultate/flora/`: `results/` (the batch runner's output), `redus/<set>/` (reduced cells), `json_exports/`, `flora_2609/`, `flora_2809/`, the archives; analyses in `~/dev/rezultate/analize/flora/<export>/`. In `simulations/`, each former folder (`results`, `redus`, `json_exports`, `analysis_results`, …) is a link to its new place, so the inis (`../results/`, `../redus/<set>/`) and the runners are unchanged |
| FLoRa reduced-cell runners | `simulations/ruleaza_redus.sh`, `ruleaza_redus_holdout.sh`, `ruleaza_redus_ned4km.sh`, `ruleaza_redus_snr_prag.sh` (until 2026-10-14 `simulations/redus/ruleaza*.sh`) |
| Cross-sim comparisons | commands of the package (above); `~/dev/scripturi/tools/verifica_regula_putere.py` (it starts two short runs), `~/dev/scripturi/ned_topology/` (`article_figures.py`, `explainer_figures.py`). Scripts whose data are gone (`compare_adropt.py`, `verify_fec_correctness.py`, `compare_simulators.py`) and the August tables of `energy_from_sca.py` are in `~/dev/scripturi/istoric/` |
| Topology / ini generators | `~/dev/scripturi/ned_topology/gen_*.py`, `gen_*.sh` (sim-agnostic) |
| Multi-ED (nED) plots | `~/dev/rezultate/analize/ns3/<run>/` (`python3 -m lora_analysis ned`); the July overlays in `~/dev/rezultate/analize/ned_topology/ned_plots/` |
| OMNeT++ / INET | `~/tools/omnetpp-6.2.0` , `~/dev/omnet/inet4.4` |

The dated sections below name the scripts of their time (`flora_analysis/analyze_dense1k.py`,
`energy_from_sca.py`, `tools/p2_steps.py`, …); `scripturi/lora_analysis/README.md` maps each to its command today
(e.g. `celula --sim flora`, `flora.energy_arms`, `pasi`).

---

## 2. Supported model settings (shared by both simulators)

These are the knobs we support and the values both sims are configured with for the paper replication.

- **Fixed mean SNR per (ED,GW) pair** — bypasses path loss so a target mean Rx SNR is set directly (14 dBm TX, −117 dBm thermal noise floor). ns-3 `--meanSnrDb`; FLoRa `fixedMeanSnrDb`.
- **Fading: i.i.d. Exp(1) Rayleigh** per frame per (ED,GW), paper-faithful. ns-3 uses `NakagamiPropagationLossModel` with m=1 (draws Exp(1)-scaled Rx power; `fadingModel="rayleigh"`); FLoRa uses `10·log10(exponential(1.0))`.
- **ADRopt** params: `historyRange = 20` (shared last-20 NS-received-frame channel window, per-GW max + `sizeS = 20·NbTrans/(1−PER)`), SF×NbTrans[1..3] search, SF floors −7.5…−20 dB, constant PTx, Rayleigh FER model.
- **PER targets:** `0.3` with FEC (`adrOptFecPerTarget`, paper Algo. 1 `PERmax=0.3`), `0.01` without FEC (`adrOptPerTarget`, our modeling choice mirroring the paper's DER<0.01 reliability goal — the paper gives no explicit no-FEC target). Both sims use the same pair.
- **FEC** (inter-packet, GF(256)): window `128` frames, redundancy `2`, payload `15 B`. ⚠️ FLoRa's decoder in `omnet/flora/src` uses at most 32 sources of the window (bug found 2026-10-12); the fixed decoder is in `omnet/flora_fec128/src` (see the 2026-10-12 note at the top). Both ports send separate source and coded frames, unlike the paper's piggybacked redundancy (same note).
- **ADR-TTN** baseline (paper §II): max-SNR over last 20 frames; reduce SF when (SNR−floor)>15 dB; NbTrans 1→3 (PER>0.3 ↑, PER<0.05 ↓); 2 dB power steps. **Note the asymmetry**: ADR-TTN's power control is **always active** (`NetworkServerApp.cc:727-743`) — it raises TP by 2 dB per negative-margin step (up to 14 dBm) and reduces TP by 2 dB per surplus step (down to 2 dBm). ADRopt's power control is off by default (`adrOptEnablePowerControl=false`) to match the paper's fixed-PTx setup. This matters in scenarios where EDs start below max power (e.g., dense1k's TP=2 dBm start); the dense1k `_pow` and `_eta2pow` arms enable it for fair comparison.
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
- **Energie (de la 2026-09-24).** Sumarul are la final `logical_sent, logical_recv, energy_all_eds_J, energy_tx_all_eds_J` (energii **însumate** pe toate dispozitivele), iar `_nodes.csv` are `energyTotalJ, energyTxJ`. Totalul vine din `LoraRadioEnergyModel` (toate stările radio); partea de emisie din `TxEnergyListener`, pe intervalele TX reale, cu același `LinearLoraTxCurrentModel`. Nu consumă numere aleatoare, deci livrarea rămâne identică bit cu bit. Analiză: `lora_analysis/analyze_energy.py`. Rulările de dinainte de această dată **nu** au energie.
- **Jurnal de putere (de la 2026-09-25).** `--edConfigLogFile=path` scrie fiecare schimbare de putere și de rată pe dispozitiv, cu sursa ei (`cmd` = comanda `LinkAdrReq`, `device` = mecanismul ADR din dispozitiv), plus fiecare comandă primită. Implicit oprit; nu schimbă simularea. `run_holdout.sh` îl pornește cu `ED_CONFIG_LOG=1` (și acceptă `ARMS_ONLY`, `RUN_TAG`). Analiză: `lora_analysis/analyze_tp_ratchet.py`.
- **Plasa de siguranță (de la 2026-09-25).** `--adrFallbackKeepTxPower=true` (runner-e: `FALLBACK_KEEP_TP=1`): când nicio configurație nu atinge ținta și controlul de putere e oprit, ADRopt trece pe SF12 / NbTrans maxim **la puterea curentă**, ca în articolul original. Implicit `false` = comportamentul vechi (și puterea la maxim, pe care fără control de putere ADRopt nu o mai coboară). FLoRa n-are o opțiune separată: plasa lui păstrează puterea curentă când `adrOptEnablePowerControl = false` (toate brațele FLoRa fără control de putere) și urcă dispozitivul la 14 dBm când e `true`, implicitul NED (`NetworkServerApp.cc`, pasul 5 și ramura de putere de după el). Corectat 2026-11-18; aici scria că FLoRa are numai comportamentul vechi (vezi §9g.3).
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

**Convenience wrappers (`simulations/`):** `fastrun-adropt.sh`, `fastrun-ned.sh`, `fastrun-no-adr.sh`, `fastrun-dense1k.sh`; `~/dev/scripturi/istoric/chain_ned.sh` (archived 2026-10-14) waited for the ns-3 nED sweep to finish, then launched the FLoRa one. `fastrun-dense1k.sh` defaults to `SIM_JOBS=12`; **for 1000-ED sims use `SIM_JOBS=2`** to avoid OOM on ≤8 GB machines (each 1000-ED sim ~3 GB).

**Analyze manually (when needed), from `simulations/`:**
```bash
python3 -m lora_analysis snr --sim flora --input json_exports/<json_dir> --output analysis_results/<json_dir>
```
(`ned` for multi-device sweeps, `phy --scenario base|collision|capture` for article 1, `celula --sim flora
--results <folder with .sca>` for the dense cell.)

---

## 5. Scenario catalog (purpose of each)

### Why so many scenarios (the study progression)

Each scenario answers a specific question raised by the previous one. Read top-to-bottom, they form a single line of enquiry — from "can we replicate the paper?" to "what does ADRopt still get wrong, and how do we fix it?"

*(Corrected 2026-11-18: the results below are the July values. Wherever they attribute FLoRa's lower delivery **with coding** to downlink starvation, read §7 caveat 6: that gap came mostly from our FLoRa FEC decoder, which used 32 of the 128 sources.)*

1. **Can we replicate the paper?** → **SNR sweep** (Fig 3/4 replication, 1 ED, fixed mean SNR). Establishes the DER<0.01 first-crossing SNR benchmark in both sims. Result in the final campaign (paper cadence, 1 % duty cycle, FLoRa decoder fixed): the sims agree within 0–0.5 dB and sit 1–2.5 dB above the paper's threshold (§8). The June sweep gave 0–2 dB between the sims and ~2–3.5 dB from the paper (corrected 2026-11-18; only the June values were given here). ✓ paper replicated.
2. **What happens when EDs contend?** → **Multi-ED fixed-SNR** (co-located EDs, position irrelevant, N equal contenders). Isolates contention from geometry. Result: DER stays flat up to nED=10 at 300 s intervals — no contention effect at realistic duty cycle. Contention needs many more EDs, so we scale up.
3. **What happens with real distance and real path loss?** → **Multi-ED reference-distance** (drops fixed-SNR; EDs at origin, GW ring at swept distance; each link has its physical SNR from geometry). Adds path loss to the picture without fading noise. Contention first bites at nED=200 where spacing 300s/N < airtime. ✓ contention-under-real-loss characterised.
4. **How does ADRopt handle real channel effects?** → **Channel-effects grid** (Rayleigh / shadowing / both, on the same real-distance setup). Isolates channel physics from everything else. Result: `both > ray > shadow` raw-PLR ordering (physically correct); FEC absorbs it at short/mid distance; **ADRopt overshoots its raw-PER budget under shadowing** (extraction 0.87 vs target ~1.0) — the **shadowing undershoot** discovery.
5. **Does the undershoot survive heterogeneous ED-per-link SNR?** → **Multi-ED spread** (frozen random 200-ED disc; each ED at its own distance from GW). Real-world topology, not co-located. Result: **ADR-TTN beats ADRopt at 1 GW** under realistic channel — the "**headline inversion**" — because blunt margins absorb unmodeled variance better than precise Rayleigh-only optimization. GW diversity (4–8 GW) heals everything.
6. **Adaptive margin fix (§9) — does it close the gap?** → Same spread topology, `both` channel, +`eta=2`. ns-3: 91→99% ✓. FLoRa: only 87→89% — hits a *second* limit, the **FLoRa downlink starvation** (§7 caveat 6) discovered independently on the neddist study. Different problem, same symptom (extraction < target under contention).
7. **What breaks in a real dense-urban regime?** → **Dense urban cell** (1000 EDs, 1 GW, 1 km disc, SF7/TP2 start, realistic channel). This is the algorithm's stress test — the paper never went here. Multiple arms exist because each answers a specific follow-up:
   - `adropt_dense1k.ini` (stock + adrttn) — baseline three-way. Result: ADR-TTN wins again, but stronger (88% vs 83–86%).
   - `adropt_dense1k_eta2.ini` (η=2 alone) — does §9's margin fix help under 1000-ED contention? Only +2 pts. Downlink starvation dominates.
   - `adropt_dense1k_pow.ini` / `_eta2pow.ini` — is the ADR-TTN win an artifact of it silently using TP control while ADRopt has it off? **Hypothesis rejected** (2026-07-15): power *hurts* ADRopt, drops it to 81.8%. Reveals a **cost-function interaction** — TP reduction fires whenever the Rayleigh model deems (SF7,NbTrans=1) feasible at any TP, collapsing all EDs to NbTrans=1 → no temporal diversity → worse under shadowing.
   - `adropt_dense1k_powguard.ini` — fix A (guard TP reduction with measured PER). r ∈ {0.3, 0.5, 0.7} sweep tests the design and finds the sweet spot. Result: guard reverses the collapse cleanly (81.8→85.2% at r=0.3), monotone in ratio, but doesn't close the last 3 pts to ADR-TTN — reveals fix B is still needed (NbTrans floor).
   - `adropt_dense1k_nbfloor.ini` — fix B (raise minimum NbTrans to 2 when measured PER > threshold). t ∈ {0.05, 0.10, 0.20} sweep. Result: t=0.05 aggressive best (87.6% FLoRa, 99.37% ns-3), monotone in threshold. Puts 68% of EDs at N=2 (vs ADR-TTN's 16%). Single best isolated fix; still 0.8 pts short of ADR-TTN in FLoRa (downlink starvation) but at parity in ns-3.
   - `adropt_dense1k_nbeta.ini` — combined algorithmic (η=2 + NbFloor t=0.05). **First arm to match or beat ADR-TTN**: FLoRa 88.4% (tie), ns-3 99.63% (+0.09 vs ADR-TTN). Fixes compose constructively (combined beats either alone) — they cover different failure regimes (η=2 protects far edge, NbFloor protects any measurable loss).
   - `adropt_dense1k_all.ini` — everything on (η=2 + NbFloor + power + guard). ns-3 99.73% (+0.19 vs ADR-TTN) — the biggest margin. FLoRa 88.0% — power's extra downlink commands re-trigger starvation, so `all` is slightly worse than `nbeta` in FLoRa but better in ns-3. Confirms: power control only helps when the downlink budget can afford the extra command traffic.
   - `adropt_dense1k_nofec.ini` — the **real-world configuration** (no inter-packet FEC exists in production; NbTrans is the only recovery). Result: nbeta 88.5%/89.6% (FLoRa/ns-3) vs ADR-TTN 81.8%/79.7% — **+7–10 pts, the campaign's largest margin**. ADRopt reacts to the tightened 0.01 target by escalating SF/NbTrans; ADR-TTN's fixed PER>0.3 rule never fires and it eats the loss.
8. **Cross-sim sanity checks** — `adropt_compare.ini` (2-ED PHY diagnostic), capture/collision-adropt (interference edge cases), FEC sanity, paper-reproduction (100-ED replication of the paper's larger network). These aren't part of the main line of enquiry; they exist to isolate specific sim-level bugs or to make quantitative claims about airtime/energy.

**In short:** the paper replicated a narrow case (1 ED, fixed SNR, fixed PTx, Rayleigh only, ~5-ED contention at most). Each scenario after that opens *one* variable the paper held constant — number of EDs, real distance, shadowing, heterogeneous SNR, dense contention, power control — and asks: does ADRopt still work? What breaks first? What's the fix? The catalog looks large because each variable reveals a new failure mode requiring its own dedicated test.

See [`ADROPT_CHANGELOG.md`](ADROPT_CHANGELOG.md) for the dated timeline of what was discovered when.

### Catalog

| Scenario | Sim | Purpose | Axes |
|---|---|---|---|
| **SNR sweep** (`adropt_snr_sweep.ini` / `run_snr_sweep.sh`) | both | **Primary paper replication** (Fig 3 DER-vs-SNR, Fig 4 ToA-vs-SNR). 1 ED, fixed mean SNR per (ED,GW). | SNR −30…+10 dB @0.5 (81 pts) × GW {1,2,4,8} × {adropt,adrttn} × fec {on,off} × 5 reps = **6,480 runs** |
| **Multi-ED fixed-SNR** (`adropt_ned_fixedsnr.ini` / `run_ned_sweep.sh`) | both | **Contention scaling study.** Co-located EDs (position irrelevant under fixed-SNR → N equal contenders); how DER behaves as contender count grows. | SNR {−16,0} × nED 1..10 × GW {1,2,4,8} × {adropt,adrttn} × fec=true × 5 reps = **800 runs** |
| **Multi-ED reference-distance** (`adropt_ned_dist.ini` / `run_ned_dist_sweep.sh`) | both | **Real-path-loss contention study** (drops fixed-SNR), the "complete ADRopt analysis". EDs co-located at the origin, GW(s) ring at a swept ED-GW distance so every link is exactly `dist` apart and SNR is physical (~+13 dB @500 m to ~−7.5 dB @5000 m). Distance replaces SNR as the conditioning axis. ns-3 via `--edGwDistanceM`. **Fading is OFF** for this study (deterministic SNR per distance; ns-3 `FADING_MODEL=none`, FLoRa `enableRayleighFading=false`) — overrides the §2 global Rayleigh default. **ED timing is deterministic even-spaced** (ED *i* sends at `pktInterval·i/N`, identical in both sims; replaces FLoRa's old random `uniform(0,300)` and ns-3's synchronized start) ⇒ fully reproducible, no RNG in the ED schedule. | dist 500..5000 m @500m × nED {1,2,5,10,20,50,100,200} × GW {1,2,4,8} × {adropt,adrttn} × fec=true × **1 rep** = **640 runs/sim**. Contention emerges at high nED (spacing `300s/N` < frame airtime). Launch: `fastrun-neddist.sh` (each repo) or `~/dev/scripturi/istoric/chain_neddist.sh` (both, sequential; archived 2026-10-14). |
| **Channel-effects grid** (`adropt_ned_chan_{ray,shadow,both}.ini` + shared `adropt_ned_channel_base.ini.inc` / `fastrun-channelgrid.sh` both repos, `~/dev/scripturi/istoric/chain_channelgrid.sh`) | both | **"What is ADRopt missing" study**: same real-distance multi-ED setup swept under stochastic channels — `ray` (i.i.d. Rayleigh), `shadow` (per-frame log-normal σ=3.57 dB), `both` (realistic urban). Baseline `none` = the existing neddist datasets. ns-3 shadowing via new `--shadowingSigmaDb` (per-frame `RandomPropagationLossModel`+normal, mirrors FLoRa's `sigma`); runner envs `SHADOWING_SIGMA`, `RUN_TAG`. Stochastic ⇒ **3 reps**. | per channel: d {1000,2500,4000} × nED {1,10,50,100,200} × GW {1,2,4,8} × {adropt,adrttn} × fec=true × 3 reps = **360 runs/channel/sim** (1080 total per sim) |
| **Multi-ED SPREAD (heterogeneous, frozen random)** (`adropt_ned_spread_{none,both}.ini` + `adropt_ned_spread_base.ini.inc` / ns-3 `run_ned_spread_sweep.sh` via `--topologyFile`) | both | **Heterogeneous-links study**: EDs at RANDOM positions, drawn ONCE (uniform disc R=4000 m, **seed=20260705**, 200 EDs, distances 352–3991 m) and FROZEN — identical in both sims forever. Generator `~/dev/scripturi/ned_topology/gen_spread_topology.py` (refuses to overwrite; outputs `spread_topology.csv` for ns-3, `spread_eds/gws.ini.inc` for FLoRa). nED=k uses the first k EDs. Per-ED SF assignment emerges (verified: SF7/8/9 mix at nED=10). GWs: 1=centre, 2/4/8=ring 2000 m, 15 m mast. | nED {10,50,100,200} × GW {1,2,4,8} × {adropt,adrttn} × fec=true; channels: `none` (1 rep, 32 runs) / `both` σ=3.57+Rayleigh (3 reps, 96 runs) per sim |
| **Multi-ED real-distance (circle)** (`adropt_ned_sweep.ini`) | FLoRa | Earlier real-path-loss variant — EDs added 1-by-1 on a frozen 1000 m circle (link-identical), SNR set by geometry. Topology template in `~/dev/scripturi/ned_topology/`. | nED 1..10 × GW {1,2,4,8} × {adropt,adrttn} × fec=true × 5 reps = **400 runs** |
| **Paper-reproduction sweep** (`adropt_fec_min.ini` / `run_paper_sweep.sh`) | both | Larger-network variant: 100 EDs, 4000 m radius, sweeps sim duration / perMax. | GW {1,3,8} × simHours {1,6,24} × perMax {0.1,0.2,0.3} × fec {on,off} |
| **ADRopt no-FEC compare** (`adropt_compare.ini`) | both | Cross-simulator **diagnostic**: 2 EDs + 1 GW placed identically in both sims to locate where received-frame deltas come from (NoColl = PHY baseline; Coll = capture/power-gap effects). | NoColl, Coll configs |
| **Dense urban cell** (`adropt_dense1k.ini`, `adropt_dense1k_eta2.ini`, `adropt_dense1k_pow.ini`, `adropt_dense1k_eta2pow.ini`, `adropt_dense1k_powguard.ini`, `adropt_dense1k_nbfloor.ini`, `adropt_dense1k_nbeta.ini`, `adropt_dense1k_all.ini`, `adropt_dense1k_nofec.ini` / `fastrun-dense1k.sh`) | FLoRa | **Contention + convergence-from-below study.** 1000 EDs in a 1 km frozen random disc (seed 20260705), 1 GW at centre, SF7/TP2 start (UNDER-provisioned — the edge sits at mean SNR ~−5 dB, below comfort for SF7 under Rayleigh+shadowing). ADR must climb upward while 1000 EDs compete for one GW's downlink. Tests: ADRopt vs ADR-TTN vs ADRopt η=2 vs ADRopt +Power vs ADRopt η=2+Power convergence from a lossy start, per-ED finalSF/TP distribution vs distance, GW downlink queue saturation (GW_droppedDC/GW_forwardedDown), steady-state extraction. Topology: `gen_spread_topology.py --prefix dense1k --n-ed 1000 --r-disc 1000`. **Memory-heavy:** each sim ~3 GB; use `SIM_JOBS=2` on 8 GB, `SIM_JOBS=3` on 12 GB. Channel: real log-distance path loss + Rayleigh fading + log-normal shadowing σ=3.57 (realistic urban). 200 packets/ED, 300 s interval, 3 sub-channels (868.1 MHz base, 125 kHz BW). Arms: `adropt_dense1k.ini` (stock adropt + adrttn), `adropt_dense1k_eta2.ini` (adaptive margin η=2), `adropt_dense1k_pow.ini` (stock + power control), `adropt_dense1k_eta2pow.ini` (both improvements). | base: {adropt, adrttn} × 3 reps = **6 runs**; each variant: adropt × 3 reps = **3 runs** (15 total across all arms) |
| **Held-out validation** (`adropt_holdout_{stock,adrttn,nbeta,all}.ini` / ns-3 `scratch/adropt/run_holdout.sh`) | both | **Overfitting control — the one scenario nothing may be tuned on.** All three fix parameters (η=2, NbTrans floor t=0.05, TP guard r=0.3) were selected by sweeping on dense1k and then reported on dense1k; this applies them **frozen** to a topology they never saw. Frozen topology `holdout_*` (`gen_spread_topology.py --prefix holdout --n-ed 500 --r-disc 2000 --r-gw 2000 --seed 20260721`): **500 EDs** (half dense1k's density), **2 km disc** (double the radius, median link 1415 m vs ~700 m), independent seed. Everything else identical to dense1k (SF7/TP2 start, Rayleigh + σ=3.57, 200 pkts @300 s, 1 GW, duty cycle on) so **topology/density is the only changed variable**. FEC is an axis so both headline claims are tested. ⚠️ **Never sweep a fix parameter here** — doing so destroys its value as held-out evidence. | 4 arms × fec {false,true} × 3 reps = **24 runs/sim** |
| **Capture** (`omnetpp-scenario-capture{,-adropt}.ini`) | FLoRa | 2-ED **capture-effect** study (one ED captures the channel). `-adropt` adds ADRopt+FEC. Needs vector recording. | distance/SF/TP sweep |
| **Collision** (`omnetpp-scenario-collision{,-adropt}.ini`) | FLoRa | 2-ED **collision** study (same-SF mutual loss below capture threshold). `-adropt` adds ADRopt+FEC. | distance/SF/TP sweep |
| **Collision — extended grid** (`omnetpp-scenario-collision-ext.ini` / ns-3 `scratch/collisions_1gw_2eds/run_poc_parallel_extended.sh`) | both | **Capture-threshold bracketing** (added 2026-08-18 for the article-1 revision). The published 14-position grid brackets three of the four capture-threshold crossings; ns-3’s 6 dB rule on the ED1 side (ΔRSSI = +6 dB ⇒ d₁ ≈ 1 544 m) sat below its lower anchor. Seven positions added below 2 000 m so the crossing is **measured, not argued from symmetry**. Result: ns-3 crosses between 1 400 m (+6.88 dB, ED1 captures) and 1 600 m (+5.68 dB, mutual loss); FLoRa captures on ED1 across the whole span. **All 14 published positions return identical outcomes inside the extended grid** — no conclusion changes. FLoRa outputs use a `_collision_ext` suffix so they cannot overwrite the published run. | d₁ ∈ {500, 700, 900, 1100, 1400, 1600, 1800} ∪ the published 14 = **21 positions/sim**, ED2 fixed at 2 000 m, SF12, TP14, no fading |

---

## 6. Analyzers — what they produce

- **`lora_analysis`** — one Python package for both simulators since 2026-10-14 (`--sim flora`; until then the FLoRa side was the parallel `flora_analysis` package). The SNR, multi-device and dense-cell analyses are the same code for both, so their figures are the same; the FLoRa PHY analyzer kept its own code (`scripturi/lora_analysis/phy/flora/`). Produce per-run PNGs + `<scenario>_analysis.csv` + `<scenario>_report.md`. Plot conventions (no-FEC: circle/dashed; FEC: triangle/square/solid; SNR plots (14,6); colors index GW count; one file per algorithm `*_adropt.png` / `*_adrttn.png`).
- **Paper figures** (`scripturi/lora_analysis/snr.py`, both simulators): auto-emitted on every ADRopt SNR sweep. `fig3_der_vs_snr_panels.png` (4 GW panels, ADR-TTN black/ADRopt red, 0.01 line + paper threshold marker), `fig4_toa_overhead_vs_snr.png` (needs `finalSF`/`finalNbTrans` — emitted by **both** sims as of 2026-07-29; ns-3's aggregate CSV now carries the end-of-run mean final SF/NbTrans, so a fresh ns-3 SNR sweep renders Fig 4 too. Pre-2026-07-29 ns-3 sweeps lack the columns and skip it — re-run to populate), and `*_all` uncoupled 4-series variants for our own analysis. 99% Student-t CIs (n=5 FLoRa / n=4 ns-3).
- **Loss / capture / collision breakdowns:** include a conservation check (`total_sent == delivered_ns + Σlosses + redundant`, prints PASS/ANOMALY) and a "Redundant (NbTrans/dedup)" non-loss category. DER labels are disambiguated: `DER_extr` = delivery (received/sent), `DER_err` = paper Fig 3 after-FEC error rate.
- **Multi-ED (nED) analysis — `python3 -m lora_analysis ned [--sim flora]`** (`scripturi/lora_analysis/ned.py`, both simulators; until 2026-10-14 `_analyze_ned` in each package's `core.py`, identical body): the standard adropt analyzer groups by (snr, GW, adr, fec) and so **blends** ED counts. `ned` instead puts **nED on the x-axis** and emits `der_err_vs_ned_*` (log) + `der_extr_vs_ned_*` (extraction rate, the optimization target) per conditioning value, plus `ned_summary.csv`. It auto-picks the conditioning axis: **SNR** when `meanSnrDb`/`snrDb` is populated (fixed-SNR sweeps → `*_snr<v>.png`), else **distance** (`distance_m`, real-path-loss sweeps → `*_d<v>.png`). Styling: each `(GW, algorithm, FEC)` curve gets a **distinct color** (so curves stay separable even with a single GW), plus **linestyle = algorithm** (adropt solid / adrttn dashed) and **marker = FEC** (^ on / o off). The FLoRa reader (`flora.table`) exposes `distance_m` from the `dist` itervar; ns-3 writes `distance_m` directly. The FLoRa batch runner auto-detects `*ned*` scenarios and runs `ned --sim flora` (so a ned sweep produces only the ned plots + `ned_summary.csv`, matching ns-3 — no stray gateway/SNR/paper plots). The older standalone cross-sim overlay `analyze_ned.py` is in `~/dev/scripturi/istoric/ned_topology/` since 2026-10-13. *(Planned: a whole-run aggregate overview for bigger distance×SF×TP×nED sweeps, analogous to the base/collision/capture comparison — not yet built.)*
- **Paper-figure mode — `paper_style()`** (`scripturi/lora_analysis/phy/plots/__init__.py`, added 2026-08-18): a context manager that redraws the analyzers’ *own* plotting functions at journal-column size with proportionate type — `with paper_style(width_in=3.5, height_in=2.6, font_pt=8.0, glossary=False): plot_outcome_distribution(…)`. Motivation: the analyzers draw at `figsize=(12,7)` with 12 pt labels, which in an 8.89 cm column scales to **3.5 pt** (and the 9 pt bar annotations to 2.6 pt) — unreadable in print. Font sizes in `distributions.py` and `lineplots.py` now route through `_fs()`; **screen defaults are unchanged**, so nothing outside the context manager is affected. Use this for any future paper figure rather than writing a parallel plotting script.
- **Two bugs fixed 2026-08-18 — both affect runs analyzed before that date:**
  1. **`plot_der_vs_distance` (BOTH packages).** Without a `tp_filter`, each (SF, distance) cell still held one row per TP setting and nothing aggregated them; since DER is binary in the deterministic scenarios, the line zig-zagged 100 → 0 → 100 at every distance. The top-level `der_vs_distance.png` was wrong in **every** run; the per-TP copies under `tp2/`…`tp14/` were always correct. Now averages over the non-plotted axis before drawing.
  2. **`config_extractor._parse_sensitivity_from_cpp` (ns-3).** The regex ran on raw source and matched the **commented-out SX1301 concentrator array** sitting above the active gateway table in `gateway-lora-phy.cc`, so every `simulation_config.json` recorded `SF7=-130.0` in its extraction notes. The stored `sensitivities` field was right only **by accident** (the end-device parse runs second and overwrites it, and ns-3’s end-device table equals the aligned gateway table) — so no published number was affected, but the notes were misleading and the parse was one deleted comment away from also swallowing the `// NEW: SF7 …` markers’ digits. Comments are now stripped before the search.
- **`compare_simulators.py`** (`~/dev/scripturi/istoric/compare_adropt/` since 2026-10-14, unchanged): ns-3-vs-FLoRa-vs-paper overlays + `comparison_summary.csv` (the threshold-SNR benchmark; paper plateau marked as vertical lines). Its default inputs (the June sweeps) are no longer present, so `--ns3` / `--flora` must be given; its June figures are in `~/dev/_vechi/curatenie_2026-10-14/compare_adropt/plots/`.
- **`analyze_ned.py`** (`~/dev/scripturi/istoric/ned_topology/` since 2026-10-13, unchanged): adds the **nED axis** the standard adropt analyzers lack (they blend ED counts). Per-(snr,GW,adr,fec) DER_err-vs-nED plots + `ned_summary.csv`, plus an ns-3-vs-FLoRa overlay when both `--ns3` and `--flora` are given.
- **Vector verification** (FLoRa): `verify_adropt_vectors.sh` runs ONE config with selective `--**.trace_*.vector-recording=true`; `verify_vec_out/analyze.py` writes `toa_der_summary.csv`. Use for energy/airtime claims (see §7 ToA caveat).
- **Study diagnostics** (July 2026; in `~/dev/scripturi/istoric/` since 2026-10-13, unchanged): `verify_channel_grid.py` (skeptical validation of a channel-grid run: counts, rep stochasticity, channel-applied fingerprints, cross-sim extraction), `diag_undershoot.py` (raw-PLR-vs-PER-target analysis behind §9), `compare_spread.py` (ns-3-vs-FLoRa pivot on the frozen spread topology), `check_legend_parity.py` (asserts both sims' ned plots use identical legend/color/marker mapping).
- **Dense1k analysis — FLoRa** (`python3 -m lora_analysis celula --sim flora --results <folder> [--scenario …] [--etichete-ns3] [--brate …]` from `simulations/`, since 2026-10-14 the same code and figures as ns-3; until then `flora_analysis/analyze_dense1k.py`, same options): reads `.sca` files directly (per-node scalars aren't in the JSON export; `lora_analysis.flora.extract`). Produces: DER_extr/DER_err bar chart (all arms, mean ± std across reps), finalSF histogram, finalNbTrans histogram, finalSF-vs-distance scatter, receivedADRCommands histogram, GW downlink stats, and `dense1k_summary.txt`. Handles all 15 arms (`adropt`, `adrttn`, `_eta2`, `_pow`, `_eta2pow`, `_powguard-r*`, `_nbfloor-t*`, `_nbeta`, `_all`, `_nofec-*`) plus the held-out (`holdout_*`) and real-world (`dense1k_rw_*`) families. For no-FEC runs the after-FEC scalar is absent/0, so delivery falls back to the raw `LoRa_NS_DER` (logical). **`--scenario {dense1k,holdout,rw,all}`** (default `dense1k`, added 2026-07-29) filters which family is plotted and writes to a scenario-specific dir: `dense1k`→`dense1k_plots_flora/`, `holdout`→`holdout_plots_flora/`, `rw`→`dense1k_plots_flora_rw/`, `all`→the legacy blended `dense1k_plots/`. Bare run (`celula --sim flora`) = `dense1k` on `simulations/results`. The summary table keeps the FLoRa columns (raw and decoded delivery, mean SF / NbTrans / commands, gateway downlink). This mirrors the ns-3 layout so **every plot filename is 1:1 across the two simulators** — the simulator is distinguished by the directory (`_flora` vs `_ns3`), never the filename.
- **Dense1k analysis — ns-3** (`python3 -m lora_analysis celula --run <dir> -o <out>`, `~/dev/scripturi/lora_analysis/celula.py`; until 2026-10-13 `lora_analysis/analyze_dense1k.py --run-dir`): parallel to the FLoRa analyzer. Reads two CSV kinds emitted by `scratch/adropt/adropt.cc` — the aggregate row (DER, PLR, mac_sent) and the companion `<name>_nodes.csv` (per-ED positionX/Y, finalSF, finalTP, finalNbTrans, receivedADRCommands, sentPackets). Same 5-plot set as the FLoRa analyzer, and (as of 2026-07-29) **identical plot filenames** — `dense1k_{der_comparison,sf_distribution,nbtrans_distribution,sf_vs_distance,adr_commands}.png` + `dense1k_summary.txt` (the old `dense1k_ns3_*` infix was dropped). Scoping is per-dataset via `--run-dir` (one campaign → one output dir): dense1k auto-picks the latest `run_dense1k_*/` → `dense1k_plots_ns3/`; held-out is `--run-dir results/run_holdout_* -o …/holdout_plots_ns3`; real-world is `--run-dir results/run_dense1k_rw_* -o …/dense1k_plots_ns3_rw`. **Note**: `receivedADRCommands` on ns-3 side comes from the `EndDeviceLorawanMac::LinkAdrReqReceived` trace (fires on every `OnLinkAdrReq` the ED processes — direct FLoRa `receivedADRCommands` parity); commands the ED never receives (e.g. under downlink starvation) don't fire and are correctly excluded.

> **Script location (2026-10-13 / 14): one analysis package.** All analyses of both simulators are in `~/dev/scripturi/lora_analysis/`, one module per analysis (`snr`, `ned`, `phy`, `celula`, `cauze`, `putere`, `campanii`, `repetitii`) and per comparison of the two simulators (`pasi`, `eta`, `prag`, `prag_fara_codare`, `garda`, `downlink`, `phy/compara`, `phy/rezultate`), with one reader per simulator (`ns3.py`, `flora.py`) and one set of statistics (`stats.py`: σ, step, verdict, threshold, CI). `articol_2/date_ue.py` / `date_bilant.py`, the history scripts in `~/dev/scripturi/tools/` and `omnet/flora_fec128/fec128.py` read both simulators through it. The early one-off analyzers are in `~/dev/scripturi/istoric/`, unchanged. The note below describes the layout before that.
>
> **Script location (single source of truth per simulator, 2026-07-21):** the two dense1k analyzers now live *inside* their simulator's analysis package — FLoRa's in `flora_analysis/`, ns-3's in `scripturi/lora_analysis/` — each named `analyze_dense1k.py` (the folder disambiguates). They previously sat together in `~/dev/scripturi/ned_topology/`. All per-simulator analyzers live in that simulator's package; **cross-simulator** scripts (which read *both* sims and therefore belong to neither package) stay in shared locations: `~/dev/scripturi/ned_topology/` (`analyze_ned.py`, `compare_spread.py`, `verify_channel_grid.py`, `check_legend_parity.py`, `ab_verdict.py`, `article_figures.py`, `explainer_figures.py`, plus the `gen_*` topology/ini generators) and `~/dev/scripturi/tools/` (`compare_phy_scenarios.py`, `compare_adropt.py`, `verify_fec_correctness.py`). The `~/dev/ned_topology/diag_undershoot.py` ns-3 diagnostic also moved into `scripturi/lora_analysis/`.

---

## 7. Paper benchmark & known caveats

**The paper's headline metric** is the SNR at which ADRopt+FEC reaches **DER < 0.01** and stays below (§VI: 1 GW ≥ −21.5 dB, 8 GW ≥ −25 dB). 0.01 is a max-acceptable **ceiling**, not a setpoint — at high SNR even the cheapest config (SF7/NbTrans1) is far above the demod floor, so DER → ~0 ("over-satisfied"). Use this threshold benchmark, **not** `COUTAUD_REFERENCE` (a fabricated plateau dict, never used, removed from both `config.py` files on 2026-10-13 / 14).

**Open caveats (not blocking the core result):**
1. **ns-3 collision-ADRopt counter anomaly** — in the 2-ED collision-ADRopt scenario the breakdown does not conserve (`ns_ul_rx_ok_total > mac_ed_ul_tx_req_total`; receive counters count physical receptions across both EDs + NbTrans, sent counter is logical/ED1-centric). A **C++ counter-emission issue** (needs a logical-sent or both-ED physical-TX counter); plain collision + capture + base all conserve. The Python loaders cap `received≤sent`, which masks it.
2. **ToA / Fig 4 from `finalSF` is unreliable** — ADRopt re-issues config ~1000×/run; the end-of-run `finalSF`/`finalNbTrans` scalar can overstate ToA up to ~19% (1 GW −16 dB). Reconstruct ToA from `trace_adropt_sf`/`trace_adropt_nbtrans` vectors for any airtime/energy claim. (DER scalars are exact — verified to machine precision.) *(As of 2026-07-29 ns-3's aggregate CSV emits the same end-of-run mean `finalSF`/`finalNbTrans` scalar FLoRa already had — `WriteCsv` in `adropt.cc`, read from each ED's MAC — so Fig 4 renders in both sims but this caveat applies equally to both.)*
3. **FLoRa residual +1.5 dB multi-GW ADRopt SNR optimism** → small ~1–4% DER wiggles in a narrow transition band. Next lever would be an N-gateway order-statistic correction to `snrApproxMax`. Low priority (qualitative + first-crossing parity already achieved).
4. **ADR-TTN high-SNR depth differs** — ns-3 ≈ paper (~0.29 @ +5 dB/1 GW), FLoRa milder (~0.10), from a second-order PHY reception/censoring difference. Affects ADR-TTN depth only, not ADRopt.
5. **Figs 5 & 6 (real-world PTx replays) — not reproducible.** They need the paper's recorded LoRa traces (refs [6][15][17]) + a PTx-sweep replay scenario; our campaign is synthetic Rayleigh swept over SNR with PTx fixed at 14 dBm.
6. **FLoRa ADRopt downlink starvation under heavy contention** (found 2026-06-29) — in the multi-ED real-distance study, at high nED (≈200) with EDs at the initial SF12, FLoRa's EDs get **locked at SF12** and delivery collapses (~60–74% vs ns-3's ~99%). Root cause: FLoRa sends the ADR SF-lowering downlink on the ED's **uplink channel+SF** (`NetworkServerApp.cc:790–791`) and the GW is duty-cycle limited (`LoRaGWMac.cc`, SF12→14.5 s block), so under SF12 channel saturation the downlink can't get through → EDs never told to drop SF. ns-3 uses a **dedicated RX2 downlink channel** and is unaffected. A **modeling difference, not a bug** (ns-3's is more standards-accurate). **Checked against the FLoRa paper (Slabicki et al., NOMS 2018, 2026-07-20):** the paper never describes RX windows or downlink channel/SF at all ("sending responses to nodes through a single designated gateway" is its entire downlink spec) — the RX1-only, uplink-channel behaviour is an undocumented implementation choice. The authors were aware downlink hurts uplink (they cite Pop et al. on exactly this to argue against per-frame ACKs). Also relevant: FLoRa's node-side ADR (ADR-NODE) only *increases* SF on missed downlinks — it cannot descend, so it cannot rescue the SF12-start real-world scenario. Paper's evaluation enforced 1% duty cycle on nodes+GW (so our `dutyCycleEnabled=true` real-world arms are paper-faithful; the code default `false` diverges from the paper's own setup). Paper scale: 100–700 nodes; our 1000-ED campaign exceeds its tested envelope. Paper's ADR-NET deviceMargin=10 (we use 15 to match Coutaud/ns-3 — deliberate). **AFLoRa check (2026-07-20):** the AFLoRa fork (Casals et al., based on FLoRa 0.8) adds confirmed transmissions, TX queues, and ED+GW duty-cycle control, but its downlink path is UNCHANGED — `setLoRaCF(pkt->getLoRaCF())`, `setLoRaSF(pkt->getLoRaSF())`, single ~1 s window; still no RX2. Its companion paper — **"The SF12 Well in LoRaWAN" (Casals, Gomez, Vidal, Sensors 2021)** — independently documents the exact trap our real-world SF12-start test measured: congestion collapse into SF12, with ADR explicitly called out as "add[ing] more pressure to the downlink bottleneck" and "inefficient in scenarios with high packet losses"; they propose *end-device-based* SF management (up to 4.7× PDR gain) precisely because network-side commands can't be relied on. Prior art directly corroborating our zero-convergence result and the roadmap-#1 ED-side-fallback idea. nED≤100 is unaffected and both sims agree. **SF-sweep result (2026-07-05, nED=200):** the collapse reproduces at **initial SF ≥ 11** (EDs locked at SF12, der ~0.75, GW duty-cycle drops 265–348); initSF ≤ 10 recovers (der ≥ 0.978); initSF=7 immune; **ns-3 ~1.0 at every SF** — a dynamical tipping point (higher start SF → channel saturates before the drop-to-SF7 downlink escapes). Fully documented + one-command reproduction: `~/dev/scripturi/downlink_starvation/` (`README.md`, `reproduce.sh` sweeps nED {1,50,200} × initSF {7..12} for both sims, scenario `flora/simulations/examples/adropt_downlink_starvation.ini`).

   **Corrected 2026-11-18: what this caveat explains, and what it does not.** Until now §5, §8, §9 and the §9g.5 scorecard also used downlink starvation to explain why FLoRa delivered several points less than ns-3 *with coding* in the dense, spread and hold-out cells. That gap came mostly from our FLoRa FEC decoder, which used only 32 of the 128 sources in its window (note of 2026-10-12 at the top):
   - FLoRa was far below ns-3 only with coding (9.5–14.9 pp); without coding it was at most 1 pp below, usually above;
   - it recovered 33–38 % of the lost packets, against 85–95 % in ns-3;
   - with the fixed decoder (`omnet/flora_fec128`, final-campaign sets rerun by 2026-10-19), FLoRa's coded dense-cell delivery is 99.0–99.7 %, and ADRopt + budget vs the standard went from −4.38 to −0.43 pp.

   The July–September coded FLoRa sets were not rerun, so their corrected values are unknown. Downlink loss itself is real and measured, and it explains other results: FLoRa EDs receive only 30–85 % of the commands the GW transmits (D9, final campaign), FLoRa never converges at fleet join (≤ 0.1 commands received per ED), and the isolated blocking reproduces from initial SF 11 (FLoRa 84–89 % at 200 EDs, ns-3 ≥ 98.8 %).
7. **ADRopt shadowing undershoot (found 2026-07-05, BOTH sims — an algorithm limitation, not a sim bug):** under Rayleigh+shadowing (σ=3.57) ADRopt blows through its raw-PER budget (d4000: PLR 0.56 vs target 0.3) because its SNR estimator and FER model are Rayleigh-only → picks too-cheap configs → FEC cliff → extraction ~0.87 co-located / ~0.92 spread at 1 GW, and **ADR-TTN beats ADRopt** there. Masked by GW diversity (4–8 GW ≈ 100%). Root cause + fix design in **§9**; diagnostics `~/dev/scripturi/ned_topology/{diag_undershoot.py, verify_channel_grid.py, compare_spread.py}`.
8. **ED uplink duty-cycle asymmetry (found 2026-07-19):** ns-3's `SetRegion(EU)` enforces the EU868 **1% duty cycle on EDs** (`lorawan-mac-helper.cc:311-315`); FLoRa's ED-side duty cycle is **disabled** (`LoRaMac.ned` `dutyCycleEnabled=default(false)`, never enabled in our inis). **Correction 2026-10-12:** that parameter is OURS. The original FLoRa (`~/original/flora`) has no end-device duty cycle at all, only the gateway's (`LoRaGWMac`). We ported the mechanism from AFLoRa (`~/original/AFLoRa`, lluiscas/AFLoRa v0.9, based on FLoRa 0.8). In AFLoRa it is always on: after every uplink `LoRaMac.cc:513-515` schedules a fixed per-SF time-off from `getTimeOff()`, `:752-766` (1%, 20 B payload). Our port made it optional and off by default. Upstream ns-3 lorawan (`~/original/ns-3-dev/src/lorawan`, clean) enforces it via the default EU region and has no switch to disable it. Generator texts were fixed the same day (article RO/EN, UTCN report, history, status deck). The Oct-6 conference decks (`build_prez_ro.js`, `build_prez_en.py`, exact-string translation keys) still say "FLoRa oprea implicit"; fix them when the documents are regenerated. *(Corrected in the generators on 2026-11-18: the four places, slides 16 and 21 with their notes, now say the ED duty cycle is our addition to FLoRa, off by default; the EN keys come from `_derive`. Probe build clean, `still Romanian: 0`; the user regenerates the decks.)* GW-side downlink duty cycle is enforced in both. At 300 s intervals this is negligible (SF7/N1 ≈ 0.017% duty; even SF10/N3 ≈ 0.33%) — only SF12/N3 devices exceed 1% (≈1.2%), affecting a handful of edge EDs in the no-FEC nbeta arm (ns-3 throttles them, FLoRa doesn't). The bias runs *against* ns-3's nbeta-no-FEC result, which still beat FLoRa's — conclusions safe. Would matter at shorter reporting intervals: enable `dutyCycleEnabled=true` in FLoRa for any future interval sweep.
9. **Capture-threshold divergence (architectural, documented in the benchmark repo — NOT a bug):** the two simulators implement **different same-SF capture models, from different academic sources**:

   | | ns-3 | FLoRa |
   |---|---|---|
   | Same-SF capture (SIR) | **6 dB** | **~1 dB** |
   | Source | Goursaud & Gorce 2015 (theoretical) | Bor et al. 2016, MSWiM (empirical) |
   | Code | `src/lorawan/model/lora-interference-helper.cc:129-137`, `collisionSnirGoursaud` (diagonal = 6) | `src/LoRaPhy/LoRaReceiver.h:62-69`, `nonOrthDelta` (diagonal = 1) |
   | Inter-SF matrix | Goursaud | Croce et al. 2018 (imperfect orthogonality) |

   **Which one matches the hardware? (2026-08-18, from the datasheet.)** Semtech SX1272/73 **Rev. 3.1 (March 2017), Table 10, p. 19** — the same table both simulators take their sensitivities from — also specifies `CCR_LL`, co-channel rejection for an interferer that is *itself a LoRa signal, same BW and same SF*: **−6 dB**. The sign reads against the row above it: for a **CW** interferer, rejection is positive and grows with SF (5 dB at SF7 → 19.5 dB at SF12) because processing gain favours the wanted signal; against a **same-SF LoRa** interferer that advantage disappears and the condition inverts — the wanted signal must be about **6 dB above** the interferer. That is exactly ns-3’s Goursaud diagonal. Our extended COLLISION grid (§5) brackets ns-3 independently at 5.68–6.88 dB. **This does not settle the divergence** — `CCR_LL` is a single value for all SFs at one operating point, it describes the SX1272 transceiver rather than an SX1301 concentrator, and Croce’s ~1 dB is itself a hardware measurement on real gateways. What it does mean: the **direction** is now documented — ns-3’s diagonal agrees with the transceiver spec and FLoRa’s is the more permissive of the two. The operational rule below is unchanged: **never cross-compare collision counts.**

   **Datasheet provenance (verified at source, 2026-08-18).** All 18 sensitivity values (SF7–SF12 × 125/250/500 kHz) were read directly from Rev. 3.1 and are **identical digit for digit in Rev. 4 (January 2019)** — FLoRa’s source comment citing “table 10, Rev 3.1, March 2017” is exact. Conditions attached to those numbers: *highest LNA gain, LNA boost on, split Rx/Tx path*, and they are **Typ** values with Min/Max left blank — a favourable operating point, not an average. Worth stating in any paper that quotes them.

   **Re-validated 2026-07-20 (deterministic: σ=0, no fading, repeat=1, fixed seeds — both sims already default to this).** Fresh runs, both simulators, `full` analyzer profile; comparison via `~/dev/tools/compare_phy_scenarios.py --rows-above-threshold`:

   | scenario | rows matched | rows with \|Δ DER\| > 0.05 | median Δ (all metrics) |
   |---|---|---|---|
   | **BASE** | 2028 / 2028 | **0** | **0.0000** |
   | **COLLISION** | 14 / 14 | 5 (35.7 %) | 0.0000 |
   | **CAPTURE** | 294 / 294 | 18 (6.1 %) | 0.0000 |

   **BASE is byte-exact** — Δ = 0.0000 on sent, received, PLR *and* DER across all 2028 (distance × SF × TP) cells, zero failures. Propagation + sensitivity are the same radio.

   **Every divergent row in COLLISION and CAPTURE has one identical signature, and every one is at SF12:**

   | | sent | received | PLR | DER |
   |---|---|---|---|---|
   | ns-3 | 18 | **0** | 100 % | **0.00** |
   | FLoRa | 18 | **9** | 50 % | **0.50** |

   Two EDs collide at the same SF: FLoRa's ~1 dB threshold lets the stronger capture (exactly half the frames survive — one ED's), ns-3's 6 dB threshold rejects both. Everything outside that band agrees exactly (median Δ = 0). The COLLISION figure reproduces the historical 35.7 % benchmark number precisely. Runs: ns-3 `results/run_base_20260720_225349`, `run_2ed_collision_20260720_225606`, `run_capture_full_20260720_225615`; FLoRa `analysis_results/json_20260720_225704_omnetpp-scenario-{base,collision,capture}_*`.

   **Extended grid (2026-08-18):** ns-3 `results/run_2ed_collision_ext_20260818_222641`
   (the last of three — 215718 and 222114 are aborted earlier attempts, do not use them);
   FLoRa `analysis_results/json_20260818_223655_omnetpp-scenario-collision-ext_1985`.

   ⚠️ **Two collision runs exist for 2026-07-20 and they are NOT interchangeable.**
   `run_2ed_collision_20260720_225606` and `run_2ed_collision_20260720_231518` differ in exactly
   one setting — `fadingModel` **none** vs **rayleigh**. Every cross-simulator claim and every
   published figure uses the **deterministic** one (`225606`); the protocol's whole premise is
   that an outcome difference must be attributable to a model difference, which fading destroys.
   The Rayleigh run exists only as a sanity check that the divergence signature survives noise.

   **Historical figures** (`~/repos/lorawan-adr-benchmark/docs/`, Feb 2026): BASE perfect match; COLLISION 35.7 % DER difference; CAPTURE ns-3 59.9 % BOTH_OK vs FLoRa 92.2 % BOTH_LOST (an outcome-classification aggregate, not the row-level Δ measured above). **This is the foundation that licenses every "the simulators agree" claim in this project**: because BASE proves path loss + sensitivity are identical and COLLISION/CAPTURE quantify exactly where the interference models diverge and why, any *residual* cross-sim gap in the ADR studies is attributable to higher layers (i.e. the downlink model, caveat 6; with coding, until 2026-10-12, mostly our FLoRa FEC decoder — corrected 2026-11-18) rather than PHY. FLoRa's lower threshold makes it more permissive in same-SF overlaps — relevant when reading dense1k collision counts across sims (they are NOT directly comparable). Methodology + regeneration scripts: `~/repos/lorawan-adr-benchmark/docs/` (`create_comparisons.py`, plots under `plots/{base,collision,capture}/`); pre-validation pass criteria in the `cross-simulator-comparison` skill (BASE ±0.005 DER, COLLISION both-report-collision, CAPTURE qualitative curve agreement). **Note:** the two detailed reports referenced by that README (`reports/visual_comparison_report.md`, `reports/technical_analysis_capture_models.md`) are not present on disk as of 2026-07-20.

---

## 8. Current canonical datasets & status

*(Corrected 2026-11-18. This section holds the June–July datasets of the initial campaigns, before the paper's cadence, the 1 % duty cycle and the FLoRa decoder fix. The final campaign's numbers come from `articol_2/date_ue.py` and `python3 ~/dev/scripturi/tools/articol_2/cifre.py` (`ARTICOL_2_HANDOFF.md` §3–4). Every attribution below of FLoRa's lower delivery **with coding** to downlink starvation is superseded by §7 caveat 6. The hold-out verdict is corrected in its own subsection.)*

| Dataset | Path |
|---|---|
| ns-3 SNR sweep | `results/run_snr_20260621_191821` (6,480 rows) |
| FLoRa SNR sweep | `json_exports/json_20260622_074328_adropt_snr_sweep_7856` (6,480 rows) |
| ns-3 multi-ED (nED) | `results/run_ned_20260628_110554` (800 rows) |
| FLoRa multi-ED (nED) | `json_exports/json_20260628_120003_adropt_ned_fixedsnr_0660` (800 rows) |
| nED analysis output | `~/dev/rezultate/analize/ned_topology/ned_plots/{ns3,flora,overlay}/` |
| ns-3 real-distance baseline (`none`) | `results/run_neddist_20260629_090252` (640 rows) |
| FLoRa real-distance baseline (`none`) | `json_exports/json_20260629_095839_adropt_ned_dist_4928` (640 rows) |
| ns-3 channel grid (ray/shadow/both) | `results/run_neddist_{ray_20260705_080303, shadow_20260705_081749, both_20260705_083056}` (360 rows each) |
| FLoRa channel grid | `json_exports/json_20260705_091125_adropt_ned_chan_{ray_2329, shadow_8745, both_9356}` (360 each) |
| ns-3 spread (frozen random topo) | `results/run_nedspread_{spreadnone_20260705_133513 (32), spreadboth_20260705_133712 (96)}` |
| FLoRa spread | `json_exports/json_20260705_134158_adropt_ned_spread_{none_0257 (32), both_5736 (96)}` |
| FLoRa dense1k (COMPLETE — fifteen-way) | `results/dense1k-"adropt"-rep{0,1,2}.sca`, `dense1k-"adrttn"-rep{0,1,2}.sca`, `dense1k_eta2-rep{0,1,2}.sca`, `dense1k_pow-rep{0,1,2}.sca`, `dense1k_eta2pow-rep{0,1,2}.sca`, `dense1k_powguard-r{0.3,0.5,0.7}-rep{0,1,2}.sca`, `dense1k_nbfloor-t{0.05,0.10,0.20}-rep{0,1,2}.sca`, `dense1k_nbeta-rep{0,1,2}.sca`, `dense1k_all-rep{0,1,2}.sca`, `dense1k_nofec-"{adropt,adrttn}"-rep{0,1,2}.sca` (45 runs; backups in `results/saved_dense1k/`) |
| ns-3 dense1k (COMPLETE — fifteen-way, per-ED CSVs, corrected metrics) | `~/dev/rezultate/ns3/results/run_dense1k_20260718_223159/summaries/` (45 aggregate + 45 `_nodes.csv`; supersedes the 07-16/07-17 runs — those predate the LinkAdrReqReceived trace and logical no-FEC DER) |
| FLoRa dense1k real-world (COMPLETE — 4 arms × GW {1,2,4}) | `results/dense1k_rw_{stock,nbeta,all,adrttn}-gw{1,2,4}-rep{0,1,2}.sca` (36 runs; backups in `saved_dense1k/`) |
| ns-3 dense1k real-world (COMPLETE) | `~/dev/rezultate/ns3/results/run_dense1k_rw_20260720_133019/summaries/` (36 + 36 `_nodes.csv`; the earlier `_124255` dir is partial — 12 runs lost to the multi-GW segfault, superseded) |
| FLoRa held-out validation (COMPLETE) | `results/holdout_{stock,adrttn,nbeta,all}-fec{true,false}-rep{0,1,2}.sca` (24 runs; backups in `saved_dense1k/`) |
| ns-3 held-out validation (COMPLETE) | `~/dev/rezultate/ns3/results/run_holdout_20260723_013222/summaries/` (24 + 24 `_nodes.csv`) |
| Held-out frozen topology | `~/dev/scripturi/ned_topology/holdout_{topology.csv,topology.json,eds.ini.inc,gws.ini.inc}` (500 EDs, 2 km disc, seed 20260721) |
| Dense1k analysis (FLoRa) | `~/dev/rezultate/analize/ned_topology/dense1k_plots_flora/` (dense1k), `holdout_plots_flora/`, `dense1k_plots_flora_rw/`; legacy blended `dense1k_plots/` |
| Dense1k analysis (ns-3) | `~/dev/rezultate/analize/ned_topology/dense1k_plots_ns3/` (dense1k), `holdout_plots_ns3/`, `dense1k_plots_ns3_rw/` |
| Dense1k plots — cross-sim parity | filenames are 1:1 across sims (`dense1k_{der_comparison,sf_distribution,nbtrans_distribution,sf_vs_distance,adr_commands}.png` + `dense1k_summary.txt`); sim = directory (`_flora`/`_ns3`) |

**Headline result — ADRopt+FEC DER<0.01 first-crossing SNR** (the paper's main metric), in dB. Corrected 2026-11-18: this table used to show only the June sweep, with 0–2 dB between the simulators.

| GW | ns-3, final | FLoRa, final | ns-3, June | FLoRa, June | Paper |
|---|---|---|---|---|---|
| 1 | −19.0 | −19.0 | −18.0 | −18.0 | −21.5 |
| 2 | −21.0 | −20.5 | −21.0 | −20.5 | −22.5 |
| 4 | −22.5 | −22.0 | −22.5 | −20.5 | −24.0 |
| 8 | −24.0 | −23.5 | −24.0 | −23.5 | −25.0 |

- **Final** = the final campaign: paper cadence, 1 % duty cycle on every ED, ADRopt + budget, FLoRa decoder fixed (`cifre.py`). The two independent simulators agree within **0–0.5 dB** (the core replication goal) and sit **1–2.5 dB** above the paper's threshold (0.5–2 dB without the 1 % duty cycle). With coding for both methods, the standard reaches the same threshold or a 0.5–1 dB better one: ns-3 −19.5 / −22.0 / −23.5 / −24.5, FLoRa −19.5 / −20.5 / −22.0 / −23.5.
- **June** = the two datasets in the table above: initial cadence, no 1 % budget in ADRopt, no ED duty cycle in FLoRa, and the FLoRa decoder limited to 32 sources. They agreed within 0–2 dB and were ~2–3.5 dB more conservative than the paper. That gap was then put down to a shared modeling difference (FEC decoder strength / SNR estimate), not a sim-specific bug.

**Multi-ED scaling — flat.** After-FEC DER_err stays ~0 across nED 1..10 at both SNRs in both sims (10 co-located EDs at the realistic 300 s interval is far below saturation). FLoRa sits at a steady ~2% floor, ns-3 at ~0.06% mean — the same residual sim offset, no nED trend. Contention only appears at a much lower inter-packet interval (>duty cycle) or hundreds of EDs.

**Channel-effects grid results (2026-07-05).** With fading off, both sims ~100% everywhere up to nED=100 (contention first bites at nED=200 where spacing 300s/N < airtime). Under stochastic channels the raw-PLR degradation ordering is `both > ray > shadow` (physically correct), FEC+NbTrans absorb it at short/mid distance, and reps genuinely vary (verified: `~/dev/ned_topology/verify_channel_grid.py`). **The key negative finding is the ADRopt shadowing undershoot — see §7 caveat 7 / §9.**

**Spread-topology results (2026-07-05, frozen random 200-ED disc, seed 20260705).** Heterogeneous per-ED SF assignment works in both sims (SF7/8/9 mix at nED=10). Cross-sim: agreement everywhere except the two known mechanisms — (a) `none`/nED=200: FLoRa 83% vs ns-3 100% at 1 GW = the **downlink starvation** (§7 caveat 6) in heterogeneous form; (b) `both`/1 GW: both sims lose 7–13% = the **shadowing undershoot** (§7 caveat 7). **Headline inversion:** at 1 GW under the realistic channel, ns-3's ADR-TTN baseline (96.3%) *beats* ADRopt (~92%) — the paper's algorithm loses to its own baseline; blunt margins absorb unmodeled variance better than precise Rayleigh-only optimization. GW diversity (4–8 GW) heals everything to ~99–100% in both sims. Comparison script: `~/dev/ned_topology/compare_spread.py`.

**Dense1k results (2026-07-13, FLoRa, COMPLETE three-way comparison).** 1000 EDs, 1 GW, 1 km frozen random disc (seed 20260705), SF7/TP2 start (under-provisioned), realistic urban channel (Rayleigh + log-normal shadowing σ=3.57), 200 packets/ED, 300 s interval, 3 sub-channels. Three ADR arms: stock ADRopt (eta=0), ADRopt η=2 (adaptive margin), ADR-TTN baseline. WSL memory raised to 12 GB (`~/.wslconfig`) to allow `--sim-jobs 3` (3 × ~3 GB).

**Goal:** test whether the adaptive-margin fix (§9) helps ADRopt in the most challenging regime — 1000 EDs saturating a single GW's downlink — and compare all three ADR strategies under identical conditions.

| Metric | ADRopt (stock) | ADRopt η=2 | ADR-TTN |
|---|---|---|---|
| DER raw (mean) | **75.1%** | **77.6%** | **81.1%** |
| DER after FEC (mean) | **83.3%** | **85.7%** | **88.4%** |
| mean finalSF | 7.62 | 7.82 | 7.01 |
| mean finalNbTrans | 1.25 | 1.50 | 1.17 |
| mean ADR cmds/ED | 4.1 | 4.5 | 6.8 |
| GW_forwardedDown | 4,639 | 7,095 | 7,055 |
| GW_droppedDC | 634 | 1,380 | 602 |
| collisions | 4,617 | 8,241 | 9,410 |
| SF distribution | 64% SF7, 10% SF8, 26% SF9 | 52% SF7, 18% SF8, 27% SF9, 2% SF10 | 99% SF7 |

**Headline finding — ADR-TTN beats both ADRopt variants (88.4% vs 85.7% vs 83.3%).** This is the same inversion seen on the spread topology (§8) but more pronounced. Root cause analysis:

**(1) ADR-TTN wins by doing less.** It keeps 99% of EDs at SF7 (cheapest airtime, lowest channel occupancy). Its blunt max-SNR heuristic with a fixed 15 dB margin sees enough headroom from SF7/TP2 at most distances and never escalates. Fewer SF changes → fewer ADR downlinks needed → less GW duty-cycle pressure (only 602 drops vs 634–1380).

**(2) ADRopt's Rayleigh-only model over-prescribes.** Stock ADRopt pushes 36% of EDs above SF7 (10% SF8, 26% SF9); η=2 pushes 48% above SF7. Each SF increase multiplies airtime (~2× per SF step), increasing collisions (4,617 → 8,241) and GW downlink load. The margin controller correctly identifies that edge EDs need more protection, but the *commands can't get through* — GW drops double from 634 to 1,380 with η=2.

**(3) Downlink starvation is the dominant bottleneck, not the margin.** The η=2 fix improves extraction by only +2.4 pts over stock ADRopt (83.3% → 85.7%), far less than the +7 pts it achieved on the 200-ED spread topology (§9). At 1000 EDs the GW downlink budget is saturated: ADR commands queue behind each other, higher-SF commands block the channel longer, and a positive feedback loop forms (more SF escalation → more airtime → more drops → EDs stuck). ADR-TTN avoids this loop entirely by rarely issuing SF-change commands.

**(4) ADR-TTN delivers more commands despite fewer changes.** ADR-TTN averages 6.8 ADR commands/ED vs ADRopt's 4.1–4.5. Its commands are mostly NbTrans adjustments (cheap, no SF change needed), which get through because they don't increase channel occupancy. ADRopt's SF-raising commands are self-defeating: they increase the very congestion that blocks their delivery.

**Implication for the improvement roadmap (§10):** this result elevates **downlink-budget awareness (#1)** from "highest impact" to "blocking prerequisite." The adaptive margin (§9) is necessary but insufficient — without downlink scheduling that prioritizes the most-needed commands and avoids the SF-escalation feedback loop, ADRopt cannot outperform ADR-TTN's do-nothing strategy at urban cell density. Plots: `~/dev/rezultate/analize/ned_topology/dense1k_plots/`.

**Power-control follow-up (2026-07-15, dense1k five-way).** After identifying the ADR-TTN power-control asymmetry (§9b hypothesis: enabling ADRopt's TP control would close the gap), we ran the `_pow` and `_eta2pow` arms. **The hypothesis was wrong** — power control *hurt* ADRopt.

| Metric | ADRopt | ADRopt η=2 | ADRopt +Pow | ADRopt η=2 +Pow | ADR-TTN |
|---|---|---|---|---|---|
| DER raw (mean) | 75.1% | 77.6% | **73.6%** | **74.9%** | 81.1% |
| DER after FEC | 83.3% | 85.7% | **81.8%** | **83.2%** | 88.4% |
| mean finalNbTrans | 1.25 | 1.50 | **1.00** | **1.13** | 1.17 |
| collisions | 4,617 | 8,241 | **214** | 2,030 | 9,410 |
| GW_droppedDC | 634 | 1,380 | 1,142 | 2,319 | 602 |

**Answers to the plan's Q1/Q2 (§9b):**
- **Q1 — Is ADR-TTN's win a power-control artifact?** **No.** ADRopt +Pow drops to 81.8% (–1.5 pts vs stock, –6.6 pts vs ADR-TTN). Enabling TP control does not close the gap; it makes ADRopt worse.
- **Q2 — Does η help under power?** Yes, +1.4 pts (81.8 → 83.2%), but both power arms are below their no-power counterparts. The margin fix cannot compensate for what power control breaks.

**Root cause — verified in code, not speculation** (`NetworkServerApp.cc:942-1029`):

1. **The cost function is `ToA = 2^(SF−7)·NbTrans`** (line 997). TX power is not in the ToA formula. The enumerator picks minimum ToA; among ties, it picks *lower TP* (line 1001). NbTrans=2 always has 2× the ToA of NbTrans=1, so the algorithm never picks NbTrans=2 if any (SF7, NbTrans=1, TP) triple meets the modeled PER target.

2. **The Rayleigh-only model is optimistic under shadowing** (§7 caveat 7). It says "SF7/NbTrans=1 at TP=14 dBm meets `PER < 0.3` for most EDs" — but under real Rayleigh+shadowing that's not true. The FER model doesn't see the log-normal tail.

3. **Once NbTrans=1 wins, TP reduction kicks in** (line 1017): "TxPower is only reduced once the picked (SF, NbTrans) == (7, 1)". The result is **100% of EDs at NbTrans=1** with reduced TP. Actual PER is worse than the model predicts, but no temporal diversity exists to catch fades — every single-frame loss is permanent.

4. **Collisions drop 20× (4,617 → 214)** because radios shout at lower power → less mutual interference. But GW drops nearly double (634 → 1,142) because more downlinks are issued (ADRopt keeps tweaking TP), and each is spent on a TP change that reduces reliability rather than a NbTrans change that would improve it.

**Can we get "TP down AND NbTrans up"?** Not with the current algorithm. The cost function makes them mutually exclusive:
- NbTrans=2 costs 2× ToA.
- Lower TP costs 0 extra ToA (it's not in the formula).
- The optimizer will always prefer "same NbTrans, less TP" over "more NbTrans, same TP" when both meet the modeled PER.

**How to fix (three options, ordered by minimality):**

- **(A) Guard TP reduction with measured PER.** Reduce TP only when the ED's *observed* PER (from FCnt gaps, already tracked in the adaptive-margin path) is comfortably below the target — e.g., `< 0.5·PERmax` over the last window. Currently TP is reduced based on the model's prediction, which is the exact quantity that's wrong under shadowing. Minimal C++ change (~5 lines around line 1021–1029).
- **(B) NbTrans floor when high raw loss.** Enforce `NbTrans ≥ 2` whenever raw measured PER > 0.1 (or another threshold). Skips the modeled cost function entirely for the reliability decision. Trades: extra airtime for every edge ED even if the model thinks it's fine.
- **(C) Add measured-PER penalty to the cost function.** Change ToA cost to `ToA·(1 + λ·max(0, PER_measured − PERmax))`. Makes the algorithm aware that its model can be wrong. More principled than A/B but adds a tuning parameter (λ).

**Recommended: (A) first.** It's the smallest change, it directly addresses the mechanism, and it degrades gracefully to stock behavior when the model *is* right (pure Rayleigh channels). If (A) alone doesn't recover the missing NbTrans=2 usage, add (B) as a safety net.

**Cross-simulator confirmation.** Same code pattern in ns-3 `adr-opt-component.cc:356-389` — sort by (toa, ptxDbm, per), then only allow TP reduction if picked config is (SF7, NbTrans=1) with `m_allowTxPowerReduction`. Identical bug; both sims inherit the same design choice from the FLoRa/paper lineage. Fix must be applied in both.

### Fix A — IMPLEMENTED 2026-07-15

New parameter `adrOptTxPowerPerRatio` (FLoRa) / `TxPowerPerRatio` (ns-3), tunable in [0, 1]. Default **1.0** = disabled (stock behaviour untouched, all paper replications unaffected). Semantics: when ADRopt picks (SF7, NbTrans=1) and would reduce TX power, only allow it if `perCurrent < ratio * PERmax`. Anything else defers to the existing "hold current TP" branch.

- FLoRa: `NetworkServerApp.ned:88+`, `NetworkServerApp.cc:1017-1036` (guard after best-candidate selection). Reuses the `perCurrent` already computed for the adaptive margin (line 891-896) — zero extra state.
- ns-3: `adr-opt-component.h:110`, `adr-opt-component.cc:376-395` (folded into the existing `holdCurrentPtx` branch that reverts to the current-TP candidate).

Both simulators built cleanly. Ratio is a real parameter, not hard-coded; the recommended starting range is 0.3–0.7 (0.5 = half-target headroom, the theoretical sweet spot; 0.3 = conservative, only reduces TP with 70% headroom; 0.7 = mild guard).

**A/B testbed (FLoRa):** `adropt_dense1k_powguard.ini` — sweeps ratio ∈ {0.3, 0.5, 0.7} × 3 reps = 9 runs, adropt-only. Everything else identical to `adropt_dense1k_pow.ini`. Success criterion: DER_extr ≥ 85% (recovers the ground lost vs the no-power stock arm), with meanNbTrans > 1.0 (verifies the temporal-diversity mechanism is restored). Ideal: ≥ 88.4% (matches ADR-TTN) at some ratio.

Run FLoRa:
```bash
cd ~/dev/omnet/flora/simulations && bash run_flora_batch_export_and_analyze.sh --no-analyze --sim-jobs 3 examples/adropt_dense1k_powguard.ini
```
9 runs, `--sim-jobs 3`, ~4 hours (3 batches of 3). Then `python3 ~/dev/omnet/flora/simulations/flora_analysis/analyze_dense1k.py` — analyzer already recognizes the `dense1k_powguard-r<ratio>-rep<N>.sca` pattern (updated 2026-07-15).

**Fix A guard sweep result (2026-07-15, dense1k eight-way, FLoRa).** Guard swept over r ∈ {0.3, 0.5, 0.7}; ~3 h wall time on `--sim-jobs 3`. Monotone ordering matches prediction:

| Arm | DER_extr | mean NbTrans | Collisions | GW_drop |
|---|---|---|---|---|
| ADRopt +Pow (r=1.0, control) | 81.8% | 1.00 | 214 | 1,142 |
| ADRopt +Pow guard **r=0.7** | 83.4% | 1.01 | 239 | 868 |
| ADRopt +Pow guard **r=0.5** | 83.9% | 1.00 | 237 | 777 |
| ADRopt +Pow guard **r=0.3** | **85.2%** | 1.00 | 197 | 658 |
| ADRopt (stock, no pow) | 83.3% | 1.25 | 4,617 | 634 |
| ADRopt η=2 (no pow) | 85.7% | 1.50 | 8,241 | 1,380 |
| ADR-TTN | 88.4% | 1.17 | 9,410 | 602 |

**Verdict — mechanism confirmed, half-fix:** the guard cleanly reverses the `_pow` regression (+3.4 pts at r=0.3) and produces a monotone ratio → extraction curve exactly as the mechanism predicts. But **mean NbTrans stays at 1.00 across all ratios** — the guard blocks TP collapse but doesn't restore NbTrans diversity, because ADRopt's Rayleigh model still predicts NbTrans=1 is feasible at the held-current TP. The remaining ~3 pt gap to ADR-TTN is the missing NbTrans>1 usage; closing it requires **fix (B)** — hard NbTrans ≥ 2 floor when raw measured PER > 0.1 (or an equivalent measured-PER-driven NbTrans lever). Fix (B) not yet implemented.

**ns-3 dense1k eight-way result (2026-07-16, 24 runs, no downlink starvation).** All 8 arms run identically in ns-3 via `scratch/adropt/run_dense1k_sweep.sh` on the byte-identical `dense1k_topology.csv`. Per-ED CSVs now emitted (`<outputFile>_nodes.csv`) matching FLoRa's `.sca` scalars. Analyzer: `~/dev/ns3/ns-3-dev/lora_analysis/analyze_dense1k.py` (5 plots parity with FLoRa).

| Arm | DER_extr (ns-3) | Δ vs FLoRa | %EDs at NbTrans≥2 |
|---|---|---|---|
| ADRopt (stock) | 98.26% | +15 pts | 6% |
| ADRopt η=2 | **99.43%** | +14 pts | **13%** |
| ADRopt +Pow | 96.87% | +15 pts | 0% |
| ADRopt η=2 +Pow | 98.20% | +15 pts | 2% |
| ADRopt +Pow guard r=0.3 | 98.80% | +14 pts | 0% |
| ADRopt +Pow guard r=0.5 | 98.77% | +14 pts | 0% |
| ADRopt +Pow guard r=0.7 | 98.61% | +15 pts | 0% |
| **ADR-TTN** | **99.54%** | +11 pts | **41%** (26% at N=3) |

**Cross-simulator interpretation:**

1. **The FLoRa "ADR-TTN beats ADRopt by 5 pts" result was mostly downlink starvation, not algorithm.** In ns-3 (dedicated RX2 downlink, §7 caveat 6) the gap shrinks from 5.1 pts to **0.1 pts**. ADRopt η=2 essentially matches ADR-TTN (99.43% vs 99.54%).
2. **The `_pow` regression is universal**, but 3× larger in FLoRa (−1.5 pts) than ns-3 (−0.6 pts). Same cost-function bug (Rayleigh model → 100% NbTrans=1 collapse); FLoRa amplifies via downlink pressure.
3. **Fix A works identically in both sims** — monotone in guard ratio (r=0.3 > r=0.5 > r=0.7 > r=1.0), same +2 pt lift over `_pow` in ns-3. Guard mechanism is correct.
4. **The NbTrans distribution is the key diagnostic** (only visible in ns-3 per-ED plots so far — FLoRa `.sca` already showed the same pattern). ADR-TTN puts **41%** of EDs at NbTrans≥2 (26% at N=3); best ADRopt variant (η=2) only gets **13%** to N≥2. All five power-control variants collapse to **100% N=1** — visual confirmation that the cost function suppresses NbTrans selection whenever the Rayleigh model deems N=1 feasible.

**Implication for the next fix:** confirmed that Fix A (guard TP) alone can't close the last 1 pt to ADR-TTN in ns-3, because the missing mechanism is NbTrans diversity, not TX power. Roadmap item is **fix B** — hard NbTrans ≥ 2 floor when raw measured PER > 0.1 (mirrors ADR-TTN's own rule PER>0.3 → NbTrans↑, but with a lower threshold since ADRopt's PER target is 0.3 with FEC). Alternative from the math analysis (§ proposals): change the cost function from ToA to `ToA·(1+λ·PER)` or `ToA/log₂(1/PER)` — makes NbTrans strictly preferred over SF-step at high PER regimes.

### Fix B — IMPLEMENTED + validated 2026-07-16..17

New parameter `adrOptNbTransFloorPer` (FLoRa) / `NbTransFloorPer` (ns-3), threshold in [0, 1]. Default **1.0** = disabled (stock behaviour untouched; paper replications unaffected). Semantics: when the ED's measured PER (from FCnt gaps — same signal used by fix A and §9's adaptive margin) exceeds the threshold, the (SF, NbTrans) enumerator's minimum NbTrans is raised to 2. Forces temporal diversity that the airtime-only cost function otherwise suppresses.

- FLoRa: NED param `adrOptNbTransFloorPer` (`NetworkServerApp.ned`), read at `NetworkServerApp.cc:114`, used at line ~978 to compute `effectiveMinNbTrans` before the (SF, NbTrans) loop.
- ns-3: attribute `NbTransFloorPer` on `AdrOptComponent` (`adr-opt-component.cc/.h`), CLI arg `--adrNbTransFloorPer` exposed on `scratch/adropt/adropt.cc`. Same `effectiveMinNbTrans` pattern applied before the search loop.

Both simulators built cleanly. Zero interaction with fix A — the two are orthogonal. All existing runs and paper replications produce byte-identical results.

**A/B testbed (FLoRa):** `adropt_dense1k_nbfloor.ini` — sweeps threshold ∈ {0.05, 0.10, 0.20} × 3 reps = 9 runs. Adropt-only, power control OFF (isolates fix B from fix A). Success criterion: DER_extr ≥ 88% (matches ADR-TTN) at some threshold, with mean NbTrans strictly greater than 1.0 (verifies the mechanism took effect).

Run FLoRa:
```bash
cd ~/dev/omnet/flora/simulations && bash run_flora_batch_export_and_analyze.sh --no-analyze --sim-jobs 3 examples/adropt_dense1k_nbfloor.ini
```

**A/B testbed (ns-3):** the dense1k runner (`scratch/adropt/run_dense1k_sweep.sh`) now iterates 11 arms including three `adropt_nbfloor_t{0.05,0.10,0.20}` variants — 33 runs total.

Run ns-3:
```bash
cd ~/dev/ns3/ns-3-dev && bash scratch/adropt/run_dense1k_sweep.sh
```

Analyzers (both `analyze_dense1k.py` and `analyze_dense1k_ns3.py`) already recognize the `dense1k_nbfloor-t<thr>-rep<N>` pattern and emit one distinct-colour bar per threshold.

**Rationale for the threshold values:**
- `0.05` — very aggressive (any measurable loss triggers N=2). Should reduce single-frame-fade losses to near-zero at the cost of ~2× airtime for those EDs.
- `0.10` — recommended starting point. Below ADRopt's FEC target of 0.3, but well above the "healthy channel" noise floor. Trades airtime only for the edge EDs.
- `0.20` — moderate. Fires only when the ED is close to its PER budget.

**Prediction (from 2026-07-16, verified):** aggressive threshold (0.05) should push extraction toward ADR-TTN's 88.4% in FLoRa / 99.54% in ns-3 by mimicking ADR-TTN's blunt NbTrans↑ rule. Threshold 0.20 may under-shoot because edge EDs whose PER lands between 0.10 and 0.20 wouldn't be protected. Moderate 0.10 should be the sweet spot.

**Results (2026-07-17, both sims):**

| Arm | FLoRa DER_extr | ns-3 DER_extr | FLoRa %N=2 | FLoRa %N=3 |
|---|---|---|---|---|
| ADRopt (stock) | 83.3% | 98.26% | 20 | 2 |
| ADRopt η=2 | 85.7% | 99.43% | 30 | 10 |
| **ADRopt NbFloor t=0.05** | **87.6%** | **99.37%** | **68** | 2 |
| **ADRopt NbFloor t=0.10** | **86.7%** | **99.37%** | **63** | 2 |
| ADRopt NbFloor t=0.20 | 85.1% | 99.27% | 50 | 3 |
| ADR-TTN | 88.4% | 99.54% | 16 | 0 |

Threshold sweep monotone as predicted (t=0.05 > t=0.10 > t=0.20). Mean NbTrans rises from stock's 1.25 → t=0.05's **1.72** — the mechanism triggered on virtually every edge ED. Fix B pushes N=2 usage to **68%** — well above ADR-TTN's 16%, showing ADRopt with fix B is *more* aggressive on NbTrans than ADR-TTN, not less.

**Fix B is the best isolated single fix** at closing the ADR-TTN gap:
- FLoRa: +4.3 pts vs stock (83.3 → 87.6), remaining 0.8 pt gap to ADR-TTN is the downlink starvation ceiling.
- ns-3 (no starvation): +1.11 pts vs stock (98.26 → 99.37), remaining 0.17 pt gap essentially at parity with ADR-TTN.

**Combined-fix arms (IMPLEMENTED + validated 2026-07-17):**
- `adropt_dense1k_nbeta.ini` — η=2 + NbFloor t=0.05, no power. Algorithmic-only combination.
- `adropt_dense1k_all.ini` — η=2 + NbFloor t=0.05 + power on + guard r=0.3. All fixes on.

**Combined results — ADRopt now beats ADR-TTN:**

| Arm | FLoRa | ns-3 |
|---|---|---|
| ADRopt (stock, paper) | 83.3% | 98.26% |
| ADRopt η=2 | 85.7% | 99.43% |
| ADRopt NbFloor t=0.05 | 87.6% | 99.37% |
| **ADRopt η=2 + NbFloor (`nbeta`)** | **88.4%** | **99.63%** |
| **ADRopt ALL fixes (`all`)** | **88.0%** | **99.73%** |
| ADR-TTN | 88.4% | 99.54% |

`nbeta` ties ADR-TTN in FLoRa and beats it in ns-3 by +0.09 pts. `all` beats ADR-TTN in ns-3 by +0.19 pts. **First time in the entire campaign** that an ADRopt variant is at parity with or above ADR-TTN under real dense-urban conditions. FLoRa's residual ~0.4 pt gap between `nbeta` (88.4%) and `all` (88.0%) is downlink starvation re-triggered by the extra power-control commands — confirms power control only helps when the downlink budget can afford the extra command traffic.

**Fixes compose constructively in ns-3** (combined beats either alone, sub-additively near the 100% ceiling): isolated NbFloor +1.11, isolated η=2 +1.17, combined nbeta +1.37 pts — the mechanisms cover different failure regimes (η=2 protects far-edge EDs via SNR-estimate shift; NbFloor protects any ED with measurable loss). Ceiling in FLoRa is downlink starvation (§7 caveat 6), not the algorithm.

### No-FEC study — the real-world configuration (2026-07-18..19)

Inter-packet FEC has no production deployments (§9b), so the operator-relevant comparison is FEC OFF with NbTrans as the only recovery mechanism (PER target auto-drops to 0.01). Arms: `nbeta_nofec` vs `adrttn_nofec` — FLoRa `adropt_dense1k_nofec.ini`, ns-3 via the main sweep runner (now 15 arms / 45 runs, per-arm `fec` field).

| | FLoRa | ns-3 | ns-3 frames |
|---|---|---|---|
| **ADRopt nbeta, no FEC** | **88.5%** | **89.6%** | 372k |
| ADR-TTN, no FEC | 81.8% | 79.7% | 278k |

**ADRopt+fixes beats ADR-TTN by +6.7 (FLoRa) / +9.9 pts (ns-3) — the campaign's largest margin, with excellent cross-sim agreement.** Mechanism: with the 0.01 target and no FEC, ADRopt escalates (FLoRa mean SF 7.2→10.15, NbTrans→2.92) and holds ~88–90%, substituting airtime for coding automatically. ADR-TTN's NbTrans rule only fires at PER > 0.3 — its raw PER (~18–28%) sits below that, so it never reacts and drops 88.4→81.8%. Cost caveat: nbeta-no-FEC pays ~8× TTN's airtime; the 0.01 target is aggressive and a real deployment would tune between these operating points.

**Energy frontier (FEC arms, ns-3 frame counts)** — ⚠️ superseded 2026-09-24 by the energy metric (§9g.2): measured in energy, η=2 alone is −29.6% vs TTN in ns-3 but +16.2% in FLoRa, so the "efficient ADRopt" reading is ns-3-only. Original note: η=2 alone is the *efficient* ADRopt — 233k frames (17% fewer than TTN's 280k) at 99.43% vs 99.54%. The NbFloor arms buy DER with airtime (nbeta/all 344k, 23% more than TTN); the nbfloor threshold is a direct energy↔reliability dial (t=0.20 → TTN-level airtime 281k at 99.27%).

### Held-out validation study — 2026-07-23 (DONE; verdict corrected 2026-11-18: the fixes generalise with coding only)

**Corrected 2026-11-18** (ADROPT_HISTORY S9 and 5.7, changelog 2026-09-25 … 28). This subsection used to declare both criteria passed and the overfitting objection closed. Two defects in these runs were found later:
- the ns-3 arms used the old fallback, which raised power to 14 dBm (§9g.3);
- the FLoRa runs never sent an NbTrans repetition, because our ED duty cycle dropped them (fixed 2026-09-28).

Rerun with the faithful fallback in ns-3 and with repetitions in FLoRa (`flora_2809/verificare/`), ns-3 / FLoRa:
- **(a)** η + t vs stock ADRopt: with FEC +12.10 / +4.06 pp, it holds. **Without FEC −6.89 / −1.53 pp, so it fails in both.**
- **(b)** η + t vs ADR-TTN without FEC: +2.25 / +3.11 pp, it holds.

So the fixes generalise with coding only, and the PASS of (a) below is withdrawn. The final campaign gives the same picture (EU conditions, η = 8, `cifre.py`):
- margin + threshold over ADRopt + budget: +7.39 / +1.94 pp with coding, −4.28 / −3.81 pp without (the margin adds collisions);
- ADRopt + budget + margin + threshold stays above the standard without coding: +4.84 / +3.17 pp.

The table and the "Nuance" paragraph below are the original July values. Their FLoRa coded numbers also carry the decoder bug (§7 caveat 6).

**Result as recorded on 2026-07-23 (both criteria pre-registered below PASS in both simulators).** Frozen fix parameters on the untuned topology (500 EDs, 2 km disc, seed 20260721):

| arm | FLoRa FEC-on | FLoRa no-FEC | ns-3 FEC-on | ns-3 no-FEC |
|---|---|---|---|---|
| stock | 52.2 | 56.8 | 67.5 | 65.7 |
| adrttn | 60.6 | 57.3 | 74.3 | 56.5 |
| **nbeta** | 56.8 | **61.3** | 80.8 | **69.1** |
| **all** | **64.4** | **68.8** | 77.7 | 69.4 |

- **(a) nbeta ≥ stock, clear margin, both modes — PASS both sims:** FLoRa +4.6/+4.6, ns-3 +13.3/+3.4.
- **(b) no-FEC nbeta > adrttn — PASS both sims:** FLoRa +4.0, ns-3 **+12.6** (larger than dense1k's +9.9). **The headline no-FEC claim generalises to a topology never tuned on.**

**The overfitting objection is closed.** Parameters chosen on 1000 EDs/1 km hold unchanged on 500 EDs/2 km with an independent seed and ~2× longer median links. *(Withdrawn 2026-11-18 for the configuration without coding, where the margin and threshold lower delivery on this topology; see the correction at the top of this subsection.)*

**Nuance (report it — it strengthens the story):** with **FEC on**, the sims disagree on nbeta-vs-ADR-TTN — ns-3 nbeta wins (80.8 vs 74.3), FLoRa nbeta loses (56.8 vs 60.6). This is the **downlink-starvation mechanism** (§7 caveat 6), not a contradiction: on the sparser/farther topology nbeta needs more SF-raising commands, FLoRa's shared-channel downlink can't deliver them all, ADR-TTN's do-less strategy wins there; ns-3's clean RX2 lets nbeta's decisions through. The **full `all` stack beats ADR-TTN in both sims and both modes** (FLoRa 64.4 > 60.6) — on longer links, power control now *helps* (more TP headroom; 500 EDs less downlink-saturated than 1000), the opposite of dense1k's FLoRa result and consistent with "power helps when the downlink can afford it." Runs: FLoRa `saved_dense1k/holdout_*`; ns-3 `run_holdout_20260723_013222/`. Absolute DER is lower than dense1k (2 km disc → farther devices, worse links); relative orderings are what the criterion tests, and they hold.

---

### Held-out validation study — DESIGN (pre-registered 2026-07-22)

**Why it exists.** Every fix parameter was chosen by sweeping on dense1k and then reported on dense1k — η=2 (partly mitigated: it was A/B'd on the spread topology first), NbTrans floor t=0.05, TP guard r=0.3. There is no held-out scenario in the campaign, which is the single most likely reviewer objection to the improvement claims ("you tuned and evaluated on the same data"). This study closes it.

**Design.** Apply the three parameters **frozen — no sweeping** to a topology they were never tuned on:

| | dense1k (tuning) | holdout (validation) |
|---|---|---|
| EDs | 1000 | **500** |
| Disc radius | 1 km | **2 km** |
| Median link | ~700 m | **1415 m** |
| Seed | 20260705 | **20260721** |
| Everything else | — | identical (SF7/TP2, Rayleigh+σ3.57, 200 pkts @300 s, 1 GW, duty cycle on) |

Half the density and double the radius, so *both* the contention level and the link-distance distribution differ. Arms: `stock`, `adrttn`, `nbeta` (η=2 + floor), `all` (+ guard + power); FEC as an axis so the FEC-on ("combined beats ADR-TTN") and no-FEC ("+6.7/+9.9 pts") claims are both tested. 24 runs per simulator.

**Success criterion (state before running, judge after).** The fixes generalise if, on this untuned topology: (a) `nbeta` ≥ `stock` by a clear margin in both FEC modes, and (b) the no-FEC ordering `nbeta` > `adrttn` is preserved. Partial generalisation (smaller margin) is a legitimate, reportable result — a *reversal* would mean the dense1k gains were topology-specific and the improvement claims must be narrowed accordingly.

**Discipline.** ⚠️ If the result disappoints, do **not** tune on this scenario and re-report — that reintroduces exactly the flaw it exists to rule out. Report what it shows; if new tuning is warranted, generate a *further* held-out topology.

Run (FLoRa ~2–3 h at `--sim-jobs 3`; ns-3 ~20 min):
```bash
cd ~/dev/omnet/flora/simulations && bash run_flora_batch_export_and_analyze.sh --no-analyze --sim-jobs 3 \
  examples/adropt_holdout_stock.ini examples/adropt_holdout_adrttn.ini \
  examples/adropt_holdout_nbeta.ini examples/adropt_holdout_all.ini
cd ~/dev/ns3/ns-3-dev && bash scratch/adropt/run_holdout.sh
```
Analyzers already recognise the patterns (`holdout_<arm>-fec<b>-rep<N>.sca` → method `ho_<arm>_{fec,nofec}`; ns-3 `<arm>_fec<b>_rep<N>.csv` → same label).

### Real-world (join-defaults) study — 2026-07-20

Production-like configuration: **SF12/14 dBm start** (join defaults — ADR must *descend*), no FEC, ED duty cycle enforced in both sims (closes caveat 8), GW {1,2,4}. Arms `rw_{stock,nbeta,all,adrttn}` (FLoRa inis via `~/dev/scripturi/ned_topology/gen_rw_inis.sh`; ns-3 `scratch/adropt/run_dense1k_realworld.sh`).

| DER_extr | FLoRa gw1/2/4 | ns-3 gw1/2/4 |
|---|---|---|
| rw_stock | 21.7 / 35.5 / 55.3 | 56.4 / 70.8 / 87.1 |
| rw_nbeta | 21.4 / 37.0 / 57.3 | 54.9 / 70.6 / 87.4 |
| rw_all | 21.1 / 36.9 / 57.4 | 52.8 / 70.9 / 86.6 |
| rw_adrttn | 22.6 / 37.6 / 59.1 | 49.7 / 55.5 / 68.8 |

**FLoRa: total bootstrap failure for every algorithm** — mean received ADR commands per ED is **0.0** across all 12 cells; devices stay at SF12 forever (mean final SF ≈ 12). 1,000 EDs at SF12 offer >130% channel load on 3 channels, so every RX1 downlink drowns; even 4 GWs only help via uplink macrodiversity. Arm differences are noise. **ns-3: descent works and ADRopt beats ADR-TTN by 15–19 pts at 2–4 GW** — a *new* advantage, descent economy: ADRopt jumps to the computed final config in one command, ADR-TTN steps one SF per 20-frame window (~5× slower through the collision storm). The steady-state fixes are irrelevant to bootstrap (stock ≈ nbeta ≈ all); the NbTrans floor mildly backfires at 1 GW (contention loss misread as link loss — roadmap #2 evidence).

**Headline:** the two downlink models disagree **qualitatively** (never-converges vs converges) — at fleet-join density, downlink delivery is the deployment feasibility boundary, not an optimization target. Deployment guidance: join at lower SF where permitted, stage rollouts, provision GWs before fleet joins; prefer direct-jump ADR logic on the NS.

**ns-3 metric fixes (2026-07-18, `run_dense1k_20260718_223159` supersedes earlier ns-3 dense1k runs):** (1) new `LinkAdrReqReceived` TraceSource on `EndDeviceLorawanMac` — true FLoRa `receivedADRCommands` parity (the old `DataRate`-trace proxy only counted SF changes); corrected cmds/ED: adrttn 10.5 (most command-hungry; FLoRa clamps it to 6.8 via starvation), nbeta≈all≈8.9, eta2 3.6, stock 1.1. (2) logical DER for no-FEC runs in `adropt.cc` — dedup by (devAddr, FCnt) on TX and RX; the physical `received/sent` ratio understates delivery whenever NbTrans > 1. FEC arms verified byte-identical.

**Full dense1k parity in ns-3 (2026-07-15).** Previously the dense1k study was FLoRa-only. To let us verify each ADRopt improvement (§9 margin, §8 fix A guard) in a simulator without FLoRa's downlink-starvation bug (§7 caveat 6), all 8 dense1k arms now exist in ns-3:

- CLI knobs exposed on `scratch/adropt/adropt.cc`: `--optimizeTxPower` (existed), `--adrMarginEta` (existed), `--adrTxPowerPerRatio` (new, added 2026-07-15).
- Frozen topology `~/dev/scripturi/ned_topology/dense1k_topology.csv` — byte-identical positions to FLoRa (generated once by `gen_spread_topology.py`).
- New runner `scratch/adropt/run_dense1k_sweep.sh` — iterates all 8 arms × 3 reps = 24 runs, parallel via `--sim-jobs` (defaults to `nproc`). Runs the frozen topology with SF7/TP2 start, Rayleigh + shadowing σ=3.57, 200 packets/ED, 300 s interval — same knobs as FLoRa's dense1k inis.

Run ns-3:
```bash
cd ~/dev/ns3/ns-3-dev && bash scratch/adropt/run_dense1k_sweep.sh
```
24 runs total. Analyze with the standard adropt analyzer: `python3 -m lora_analysis -i results/run_dense1k_* -s adropt -p adropt -o plots/dense1k_ns3`. This lets us compare ns-3 vs FLoRa on every arm to isolate FLoRa-specific bottlenecks (downlink starvation) from algorithm properties (the guard's effect).

**Cross-simulator prediction.** If fix A works algorithmically, ns-3 should show a monotone extraction improvement from `adropt_pow` (worst) → guard r=0.7 → r=0.5 → r=0.3 (best), with NbTrans distribution shifting away from 100% NbTrans=1. If FLoRa shows a smaller effect than ns-3, the residual gap is downlink-starvation, not the algorithm.

---

## 9. Improvement — adaptive-margin ADRopt (IMPLEMENTED + A/B-validated 2026-07-05)

> **Design correction:** the originally proposed OPEN-LOOP variance estimator
> (σ_extra from the SNR window) was implemented first and **failed** — the
> window holds received frames only, so even mild loss censors the deep-fade
> tail and pushes the observed std below the 5.57 dB Rayleigh reference
> (probe: raw≈0 throughout). Probing also revealed stock ADRopt's failure mode
> is a **limit cycle** (PER spike → perTarget tighten → recover → Rayleigh
> model re-approves the cheap config → spike). The shipped fix is CLOSED-LOOP:
> `margin += eta·(PER_measured − PERmax)`, clamped [0,12] dB, subtracted from
> snrHat — PER comes from FCnt gaps, hence **censoring-immune**, and the
> integral state breaks the cycle. `eta=0` (default) = stock ADRopt.
> Implemented identically: ns-3 `AdrOptComponent::AdaptiveMarginEta`
> (`--adrMarginEta`, runner env `ADR_MARGIN_ETA`); FLoRa `adrOptMarginEta`
> (NED param, per-node margin in `NetworkServerApp`). A/B arm ini:
> `adropt_ned_spread_bothvar.ini` (eta=2, adropt-only, 48 runs).
>
> **A/B result (frozen spread, `both` channel, 3 reps; datasets
> `run_nedspread_spreadbothvar_20260705_192504` / FLoRa `json_…192857…bothvar`):**
> ns-3 1 GW extraction **91–93% → ~99.0%** (≈ the ≥0.99 criterion), beats
> ADR-TTN at every cell (TTN 94–98%) with fewer tx/frame (1.50 vs 1.51, and
> TTN's frames ride higher SFs → larger true-ToA advantage); no regression at
> 2–8 GW. FLoRa improves only ~+2 pts (87→89%) — its bottleneck is the
> documented **downlink starvation** (§7 caveat 6): the margin's config
> commands don't reliably reach the EDs, i.e. command *delivery*, not command
> *choice*. (FLoRa airtime note: FLoRa `mac_sent` is app-level = logical
> frames, blind to NbTrans — do not compare tx/frame across sims.)
>
> **Dense1k confirmation (2026-07-13, FLoRa, 1000 EDs, 1 GW):** the
> downlink starvation effect dominates at urban density. ADRopt η=2
> improves only +2.4 pts over stock (83.3% → 85.7%), while ADR-TTN
> reaches **88.4%** — beating both ADRopt variants. At 1000 EDs the
> margin controller's SF escalation creates a positive feedback loop
> (more airtime → more GW drops → commands blocked), making the fix
> counterproductive vs ADR-TTN's do-nothing strategy. See §8 dense1k
> results for full analysis.
>
> *(Corrected 2026-11-18: both FLoRa results above are coded runs made with
> our FEC decoder limited to 32 sources. The "downlink starvation" reading
> of FLoRa's smaller gain is superseded by §7 caveat 6: the coded gap came
> mostly from the decoder. In the final campaign, with the decoder fixed,
> η = 8 adds +1.91 / +0.19 pp with coding in the dense cell, ns-3 / FLoRa.)*
>
> **Where each fix parameter's value comes from (audited 2026-08-24).** The three corrections are *not* in the same evidential category, and one document previously said they were. Verified against the code, every scenario ini, the UTCN report and article 2:
>
> | Symbol | What it is | How the value was chosen | Status |
> |---|---|---|---|
> | **N = 2** | the NbTrans *floor*, not a target | **hardcoded constant**, never a parameter, never swept | justified from first principles |
> | **t = 0.05** | PER threshold that arms the floor | **swept** {0.05, 0.10, 0.20} × 3 reps on dense1k | swept, but see the caveat below |
> | **r = 0.3** | TP-reduction guard ratio | **swept** {0.3, 0.5, 0.7} × 3 reps on dense1k | swept; won at the aggressive edge |
> | **η = 2** | integral gain of the adaptive margin | ~~never swept~~ — **SWEPT 2026-08-27**, no-FEC, η ∈ {0, 0.5, 1, 2, 4, 8, 16} × 3 reps (`run_nofec_sweep_20260827_113103`). Correction filed 2026-09-15 | value now supported |
>
> **N = 2** is `std::min<uint8_t>(2, m_maxNbTrans)` at `adr-opt-component.cc:340` (FLoRa `NetworkServerApp.cc:984`). It is a floor: the loop runs from it up to `maxNbTrans`, so the cost function can still choose 3, and does for ~2% of EDs. Two is simply the smallest value at which temporal diversity exists. Report §4.2 already documents that the two implementations are written differently — ns-3 starts from the literal 1, FLoRa from `adrOptMinNbTrans` — and that they coincide for every campaign configuration.
>
> **The `[0, 12] dB` clamp IS documented** — in UTCN report §4.2 and article 2 §VII, eq. (5) (§IV in the article's numbering when this note was written; the 12 dB sentence quoted below is the report's), not in these two files, which is why an earlier pass of this note wrongly called it underived. The recorded rationale: the **lower** bound stops the margin turning negative, i.e. adding optimism instead of removing it; the **upper** bound is anti-windup for losses that do not come from the radio link — the downlink-starvation case (§7 caveat 6) — where no margin can help and an unbounded one would grow forever to no effect. The number itself: *„Cei 12 dB corespund rezervei de putere disponibile în scenariile noastre”* — the TX-power span of our scenarios, **14 − 2 = 12 dB**. A margin exceeding the total power the algorithm could ever deploy is not actionable. ⚠️ **Note the coupling:** that rationale is tied to the *scenario's* TP range, but 12.0 is **hardcoded** in both simulators. Under a different power range (a 0 dBm floor, or EU868's 16 dBm ceiling) the stated justification implies a different bound. Either make it a parameter or state in the report that the value is scenario-specific.
>
> **~~η = 2 is the real gap.~~ CORRECTED 2026-09-15 — this paragraph was stale for two and a half
> weeks.** The sweep exists: `run_nofec_sweep.sh` carries arms `eta0.5 … eta16` and they were run
> on 2026-08-27 (`run_nofec_sweep_20260827_113103`, no FEC, PERmax 0.01, n = 3):
>
> | η | 0 | 0.5 | **1** | 2 | 4 | 8 | 16 |
> |---|---|---|---|---|---|---|---|
> | delivery % | 87.192 | 89.264 | **89.543** | 89.396 | 89.162 | 88.806 | 88.564 |
>
> η = 1 beats η = 0 by **+2.35 pp at 10.89 σ**; η = 2 by +2.20 pp at 8.35 σ. The peak at η = 1 is
> **not resolved** against η = 2 (+0.146 pp, 0.76 σ), so η = 2 is defensible — but the claim that
> it rests on an A/B alone is wrong. Degradation becomes significant by η = 8 (−0.591 pp vs
> η = 2, 2.57 σ), which **corroborates D4**: the stability bound predicted the reversal near 6.25.
> What remains genuinely untested is the η sweep **with FEC**. The original text follows for the
> record: the ini files contain only `0` and `2.0`, and ns-3's `ADR_MARGIN_ETA` runner variable
> defaults to 0. The report, the article and both code comments all say only *„folosim η = 2"* / "0 disables". What exists is an **A/B** (η=0 vs η=2 on the frozen spread topology, 3 reps), which answers *does it help* — ns-3 91→99% — not *why 2*. Dimensionally it is dB per unit PER error, so at the case that motivated the fix (PLR 0.56 vs target 0.30 at 4 km) it adds ~0.52 dB per update, and ADRopt re-issues configuration ~1000× per run, so it converges in tens of updates. Plausible; unrecorded. **Do not paper over this** — because η was never tuned, it is the *least* overfittable of the three, and saying so is stronger than implying a sweep that does not exist. ⚠️ `SCENARIOS_CATALOG.md` (held-out section) claimed *"every fix parameter (η=2, t=0.05, r=0.3) was chosen by sweeping on dense1k"* — **wrong for η**, and precisely the sentence a reviewer probing the overfitting argument would check. Corrected 2026-08-24.
>
> **t = 0.05 was selected on the simulator where the metric is contaminated.** The sweep is monotone and well separated in FLoRa (87.58 / 86.69 / 85.12 %, σ ≈ 0.15–0.22, so >4σ apart) — but FLoRa's dense1k delivery is capped by downlink starvation (2026-10-12: with FEC this was mostly the FLoRa FEC window bug — with the fixed decoder, at 100 devices FLoRa recovers 96–98% of lost packets like ns-3; see the note at the top), and the arms differ in how much downlink they consume (GW\_drop 670 / 822 / 1055 across the sweep). In **ns-3**, which has no starvation, the top of the sweep is a **plateau, not a slope**:
>
> | t | ns-3 DER\_extr (n=3) | frames | verdict |
> |---|---|---|---|
> | 0.05 | 99.367 ± 0.122 % | 341,794 | **dominated** |
> | 0.10 | 99.373 ± 0.040 % | 323,425 | same delivery, **5.7% fewer frames** |
> | 0.20 | 99.270 ± 0.160 % | 280,993 | −0.10 pp (≈0.6σ) for **18% fewer frames** |
>
> t = 0.10 is nominally *higher* than t = 0.05 and costs less airtime; the 0.006 pp difference is far inside the run-to-run spread. **On the ns-3 evidence alone the default should be t = 0.10.** The value 0.05 is justified only by FLoRa, where the ranking is confounded. This does **not** threaten any published claim — the held-out headline (`nbeta` 80.79 ± 0.90 % vs ADR-TTN 74.31 ± 0.28 %, +6.5 pp) has ~7× the margin of the whole t effect — and report §7 already tabulates the three operating points honestly, including the two identical 99.37% rows. It matters for *parsimony*: we are paying 5.7% more airtime than the ns-3 data asks for. Note also that both swept parameters (t and r) won at the **aggressive edge of their grid**, so neither grid bracketed an optimum.
>
> **Still worth doing:** check whether the margin ever actually reaches the 12 dB ceiling in the shadowing campaign. If it never does, the clamp is an inactive safety net — a stronger statement than any derivation.

---

## 9a. Parameter reference — every symbol, and what it is in the code

⚠️ **`k` has been used for two different things** in notes and conversation, which is the main
source of confusion. They are unrelated:

- **k = the loss count.** How many frame counters are missing from the history window. It is a
  *measurement*, an integer, not a setting. Sweep arms named `t_k1`…`t_k6` mean "the value of `t`
  that makes the floor fire at ≥1…≥6 lost frames".
- **the floor value = 2.** How many transmissions the floor forces. It is a hardcoded literal,
  never a parameter. Earlier notes sometimes called this `N`.

### The settings

| symbol | ns-3 attribute (member) | FLoRa NED param | what it does | default |
|---|---|---|---|---|
| **η** | `AdaptiveMarginEta` (`m_adaptiveMarginEta`) | `adrOptMarginEta` | integral gain of the adaptive margin, dB per unit PER error | **0** = off |
| **t** | `NbTransFloorPer` (`m_nbTransFloorPer`) | `adrOptNbTransFloorPer` | measured-PER threshold above which NbTrans=1 is removed from the search | **1.0** = off |
| **r** | `TxPowerPerRatio` (`m_txPowerPerRatio`) | `adrOptTxPowerPerRatio` | fraction of the PER target below which TX power may be reduced | **1.0** = off |
| **PERmax** | `PERmax` (`m_perMax`) | `adrOptPerTarget` / `adrOptFecPerTarget` | the algorithm's own error target | 0.3 with FEC, 0.01 without |
| **budget** (2026-10-03) | `DutyCycleAirtimeBudget` (`m_dutyCycleBudgetS`), `DutyCyclePayloadBytes` (`m_dutyCyclePayloadBytes`) | `adrOptDutyCycleBudget` (s), `adrOptDutyCyclePayload` (B) | the search admits only (SF, NbTrans) with ToA(SF, payload) · NbTrans ≤ budget (Semtech AN1200.13 ToA); the fallback becomes the admitted config with the lowest predicted PER. EU runs: 3 s = 1% × 300 s, payload 28 B → excludes only SF12 with NbTrans 2–3 | **0** = off (bit-identical to before); payload 28 B |
| **power rule** (2026-10-05) | `TxPowerPaperRule` (`m_txPowerPaperRule`) | `adrOptTxPowerPaperRule` | with power optimisation on: (SF, NbTrans) chosen at maximum power (min ToA, then lower PER, then lower SF); maximum power for every config except (SF7, 1); there the lowest feasible power unless the guard r blocks a reduction below the current power. Replaces two port-specific rules (ns-3 held the current power, FLoRa ratcheted up) | **false** = old per-port rules; `MOD=ue` sets it true |

All corrections, and the budget, are **off by default**, so a stock ADRopt replication is unaffected by
their presence. ns-3 CLI: `--adrMarginEta`, `--adrNbTransFloorPer`, `--adrTxPowerPerRatio`,
`--adrDutyCycleBudget`, `--adrDutyCyclePayload` (summary column `adrDutyCycleBudget_s`).

### Two measured quantities they are compared against

| symbol | code | what it is |
|---|---|---|
| **PER_measured** | `perCurrent`, from `GetCurrentPer()` | `1 − received/expected` over the last `historyRange` received frames, derived from FCnt gaps |
| **R** | `m_historyRange` / `adrOptHistoryRange` | length of that window, **20** frames |

`perCurrent` is **quantised**: with R = 20 it can only take the values k/(20+k) — 0, 0.0476,
0.0909, 0.1304, 0.1667, 0.2000, … So `t` has no continuous meaning; it only selects an integer
`k`, and every `t` inside one interval is the same experiment. **The resolution is set by R,
not by t.**

### Where each one enters a decision

One ADR evaluation, in `adr-opt-component.cc`:

```
:240  perCurrent = GetCurrentPer(packetList, m_historyRange)   <- the measurement

:303  effectivePerMax = fec ? m_perMax : min(m_perMax, 0.1)    <- 0.3 with FEC, 0.01 without
:304  perTarget = effectivePerMax
:307  if (perCurrent > effectivePerMax)                        <- stock ADRopt already reacts here
          perTarget = max(0.01, effectivePerMax - (perCurrent - effectivePerMax))

:540  margin += m_adaptiveMarginEta * (perCurrent - m_perMax)  <- ETA. clamped [0,12], then
                                                                  subtracted from snrHat
:339  if (perCurrent > m_nbTransFloorPer)                      <- T
:340      effectiveMinNbTrans = min(2, m_maxNbTrans)               removes NbTrans=1 from the search

      for sf 7..12, for nbTrans effectiveMinNbTrans..max, for ptx:
          per = product over gateways of FER(snrHat, sf)^nbTrans
          feasible if per <= perTarget                         <- PERmax decides feasibility
      pick the feasible candidate with the lowest ToA = 2^(sf-7) * nbTrans

:407  && (perCurrent >= m_txPowerPerRatio * effectivePerMax)   <- R. blocks a TP reduction
                                                                  unless measured PER is
                                                                  comfortably below target
```

FLoRa mirrors all of it: `NetworkServerApp.cc:907` (η), `:983` (t), and the NED defaults at
`NetworkServerApp.ned:88, 99, 110`.

**The distinction that matters:** `PERmax`/`perTarget` filter candidate configurations using the
model's *predicted* error; `t` and `r` act on the *measured* error. That is the whole point of
the corrections — the Rayleigh-only model is optimistic, so a prediction-based test passes when
the device is demonstrably losing frames. `η` is the third route: it leaves both tests alone and
biases the SNR estimate they are computed from.

### What the sweeps settled, and what they did not

Measured no-FEC, ns-3, `run_nofec_sweep_20260827_113103` (see changelog 2026-08-27):

| symbol | swept? | outcome |
|---|---|---|
| **t** | yes, k = 1…6 | **no effect on delivery at any threshold** (ANOVA p = 0.671); costs +1…+9 % frames. Without FEC the right setting is *off* |
| **η** | yes, 0…16 | works over **[0.5, 4]**, best around 1.1; 16 clearly worse; 0 much worse. η = 1 vs 2 is inside the noise at n = 3 |
| floor value (2) | no | hardcoded; untestable while the floor itself is inert |
| **r** | no | power control is off in these no-FEC arms, so r never fires *here*. ⚠️ Corrected 2026-09-27: r = 0.3 **did** run without FEC elsewhere — hold-out `all_fecfalse` and real-world `rw_all_gw*` (both sims), bundled with power control; isolated 2026-09-24/25 by the `pow` arms: guard +0.03 (ns-3) / +0.21 pp (FLoRa), noise. With FEC the guard is bit-identical-inert (§9g.4) |

To close the last two, the missing campaign is **FEC-on**, where the floor is not inert:
floor value ∈ {2, 3} × r ∈ {0.3, 0.5, 0.7, 1.0} with η fixed. Under three hours in ns-3.
**The t half of that campaign was run 2026-08-29 — see §9c.**

---

## 9b. Real-world-relevant experiments plan (2026-07-14, COMPLETED 2026-07-15)

> **Outcome (2026-07-15):** hypothesis rejected. Enabling ADRopt's power control
> *hurt* extraction (83.3% → 81.8%). Root cause is a cost-function interaction
> that suppresses NbTrans=2 selection. Full analysis in §8 "Power-control
> follow-up" block; three concrete fix options proposed (A/B/C). Recommended
> next: implement fix (A) — guard TP reduction with measured PER.



**Motivation.** The dense1k three-way result (§8) showed ADR-TTN beating both ADRopt variants at 1 GW / 1000 EDs. Deeper analysis uncovered two structural issues that make that comparison an incomplete assessment of ADRopt's real-world potential:

1. **ADR-TTN uses TX power control; ADRopt does not** (§2 note). In the dense1k scenario EDs start at TP=2 dBm with +12 dB of headroom unused. ADR-TTN silently raises TP for negative-margin EDs (`NetworkServerApp.cc:727-743`); ADRopt is stuck at whatever TP the ED has (`adrOptEnablePowerControl=false`). This is a paper-faithful choice but not a real-world-comparable one.
2. **FEC is a research proposal, not standard LoRaWAN** (verified via web search 2026-07-14 — DaRe, LoRaFFEC, this paper's scheme all remain academic; no production deployments). The realistic baseline needs NbTrans as the primary reliability lever, not window-based application-layer FEC (which also has a ~10.7 h recovery latency + cliff at ~50% loss).

**Planned arms (implemented today, not yet run):**

| Arm | ini | Power control | Margin | Runs |
|---|---|---|---|---|
| ADRopt +Power | `adropt_dense1k_pow.ini` | ON | eta=0 | 3 |
| ADRopt η=2 +Power | `adropt_dense1k_eta2pow.ini` | ON | eta=2 | 3 |

Both arms have FEC=true (matching the other dense1k arms) so the incremental effect of power control is isolated. All other parameters — topology, channel, start conditions, packet count, sub-channels — are byte-identical to the existing dense1k arms.

**Hypothesis.** With power control enabled, ADRopt should close most of the ~5 pt gap to ADR-TTN by using the +12 dB TP headroom instead of escalating SF (which drives the downlink-starvation feedback loop). Predicted ordering: `ADRopt η=2 +Pow ≥ ADR-TTN > ADRopt +Pow > ADR-TTN (baseline) > ADRopt η=2 > ADRopt stock`.

**Run command:**
```bash
cd ~/dev/omnet/flora/simulations && bash run_flora_batch_export_and_analyze.sh --no-analyze --sim-jobs 3 examples/adropt_dense1k_pow.ini examples/adropt_dense1k_eta2pow.ini
```
6 runs, `--sim-jobs 3` (requires the 12 GB `.wslconfig`), ~2.5 h expected.

**Post-run:**
```bash
cp results/dense1k_pow-rep*.sca results/dense1k_eta2pow-rep*.sca results/saved_dense1k/
python3 ~/dev/omnet/flora/simulations/flora_analysis/analyze_dense1k.py
```
The analyzer already handles both new naming patterns (updated 2026-07-14) and will emit a 5-way comparison chart.

**Success criteria.** Two questions to answer:
- **Q1 — Is ADR-TTN's win a power-control artifact?** If ADRopt +Power reaches ≥ ADR-TTN's 88.4%, then yes: the dense1k result reflects the ADRopt experimental setup, not the algorithm.
- **Q2 — Does the adaptive margin still help under power control?** If ADRopt η=2 +Power > ADRopt +Power, then eta remains a useful lever even when power control absorbs the easy gains.

**Follow-up (roadmap-only, not in this experiment).** If both improvements together still fall short of ~92%, the real bottleneck is downlink budget under 1000-ED contention — see §10 item #1. Contention-aware SF assignment (#3) and per-ED PER-driven NbTrans (§10 discussion) become the next levers.

---

## 9c. Deriving t instead of picking it (2026-08-29, FEC-on, ns-3)

`t = 0.05` was never derived. §9a shows it was swept on FLoRa dense1k, where the ranking is
confounded by downlink starvation, and that on ns-3 evidence alone `t = 0.10` was already the
better default. This section replaces the choice with a **formula that has no free parameter**,
and reports the campaign that tested it.

### The two exact relations everything follows from

Measured PER is `1 − received/expected` over a window of `R` received frames, so it can only
take the values `k/(R+k)` for integer `k` (the loss count). Both thresholds that act on it
therefore reduce to integer comparisons:

```
k_t = ⌊ R*t      / (1-t)      ⌋ + 1    the NbTrans lower bound engages  (t = NbTransFloorPer)
k_P = ⌊ R*PERmax / (1-PERmax) ⌋ + 1    perTarget tightens (line :307)
```

Verified against every deployed arm at R = 20: t = 0.05 → k_t = 2, t = 0.10 → 3, t = 0.20 → 6;
PERmax = 0.3 → k_P = 9. (R = 40: k_P = 18.)

**The lower bound has *exclusive* work in the window `k ∈ [k_t, k_P)`** — above `k_P` the
algorithm's own target tightening reacts too. Hence the derived bound:

⚠️ **Do not read this as an optimality bound.** An earlier version of this section claimed the
lower bound "adds nothing" above `k_P`, and the R = 40 campaign refuted it (see *Result*). The
two mechanisms are not interchangeable: tightening `perTarget` lowers the feasibility ceiling,
which the algorithm can satisfy by raising SF *or* NbTrans, while the lower bound forces NbTrans
specifically. Both engaging together still leaves the lower bound constraining *which way* the
algorithm escalates. `[k_t, k_P)` bounds exclusivity, not usefulness.

> **t < PERmax**, i.e. `k_t < k_P`.

This *proves* the no-FEC result rather than merely measuring it: PERmax = 0.01 gives `k_P = 1`,
so the window is empty for every `k_t ≥ 1`. The lower bound is **structurally inert without FEC**, not
just ineffective — a stronger claim than the ANOVA (F = 0.644, p = 0.671) of 2026-08-27, and it
should be stated that way in the article. With FEC, `k_P = 9` leaves a seven-level window.

### The selection rule inside the window

For one ED with true frame loss `p`, at fixed SF: NbTrans 1→2 costs one extra frame per logical
packet and changes loss `p → p²`, so the delivery gain is `p(1−p)`. Accepting at most `Λ` extra
frames per additional packet delivered gives

```
t = (1 - sqrt(1 - 4/Lambda)) / 2  ~=  1/Lambda
```

Λ = 20 → t = 0.053; Λ = 10 → 0.113; Λ = 5 → 0.276 — i.e. the three swept values were implicitly
airtime budgets of ~20, ~10 and ~5 frames per packet. **t is an exchange rate, not a physical
constant**, which is exactly what the presentation already claims the contribution to be
("nu o dominanță, ci un compromis... regula de selecție pe curbă", slide 13). The naive form
understates the measured price by ~5x because FEC recovers most of what the lower bound would buy;
the FEC-dependent factor is the one quantity the campaign has to supply.

### Campaign `run_fec_t_sweep_20260829_212541`

`scratch/adropt/run_fec_t_sweep.sh`, 9 arms x 3 reps = 27 runs, 146 min at NUM_JOBS=6.
1000 EDs (dense1k frozen topology), 1 GW, SF7/TP2 start, Rayleigh + shadowing σ=3.57,
`simTime=150000` → ~250 SOURCE packets/ED, FEC on (window 128, redundancy 2), PERmax = 0.3,
**η = 0 so the lower bound is isolated**, R = 20, k = 1…8 plus a lower-bound-disabled baseline.

| arm | k | mac_sent | DER_extr % | sd (pp) | mean NbTrans |
|---|---|---|---|---|---|
| `R20_base` | off | 523,027 | 98.9972 | 0.025 | 1.074 |
| `R20_k1` | 1 | 855,793 | 99.7292 | 0.082 | 1.728 |
| `R20_k2` | 2 | 804,855 | 99.6513 | 0.183 | 1.637 |
| `R20_k3` | 3 | 763,258 | 99.5991 | 0.009 | 1.558 |
| `R20_k4` | 4 | 729,582 | 99.6063 | 0.106 | 1.489 |
| `R20_k5` | 5 | 696,309 | 99.5772 | 0.127 | 1.445 |
| `R20_k6` | 6 | 671,481 | 99.5573 | 0.016 | 1.401 |
| `R20_k7` | 7 | 650,697 | 99.5466 | 0.181 | 1.357 |
| `R20_k8` | 8 | 629,566 | 99.5703 | 0.171 | 1.319 |

**Airtime — the identified curve.** Fitted on k = 1…8 *without* being given the baseline:

```
frames(k) = 522,237 + 389,7xx * exp(-0.1605*k)      R^2 = 0.99981  (least squares, all 8 points)
```

The free asymptote (522,237) reproduces the independently measured lower-bound-disabled arm
(523,027 ± 2,941) to **0.27 σ**.

⚠️ **A figure of 0.011 σ appeared here until 2026-09-04 and was flattering.** It came from an
*exact three-point solve* (k = 2, 5, 8) rather than a least-squares fit over all eight: three
points determine three parameters exactly, so there is no residual and the asymptote happened to
land closer. The honest figure from the full fit is **0.27 σ**, still an excellent agreement, and
it is the one to quote. Same correction applies to the 2026-08-29 changelog entry.

The 2026-08-27 no-FEC campaign passed the same test at 0.18 σ;
the exponential *form* transfers between FEC modes, the decay constant does not
(c = 0.162 with FEC vs 0.409 without). The mechanism the form encodes: each unit increase in k
removes a roughly constant *fraction* of EDs from the lower bound's reach.

**Delivery — one plateau.** One-way ANOVA over k = 1…8: **F = 0.67, p ≈ 0.70** — no threshold
differs from any other. But baseline vs any lower-bound arm is **+0.6 pp at 8.0 σ**. So:

> **With FEC the lower bound matters a great deal; its threshold does not matter at all.**

Note the near-identical ANOVA numbers to the no-FEC campaign (F = 0.644, p = 0.671) and the
opposite meaning: there the step up from baseline was also null.

### Result — direction confirmed, closed form REFUTED (R = 40, 2026-09-04)

Delivery is flat across every threshold tested, at both window lengths, so the rule is forced:
take the **largest** k that keeps delivery on the plateau, because it is the cheapest. That much
is solid and replicated. **Where the plateau ends is not known**, and the closed form proposed
here on 2026-08-29 got it wrong.

`run_fec_t_sweep_20260903_230548` (48 runs, 203 min, R = 40, everything else identical to the
R = 20 campaign) tested the proposed bound directly. At R = 40, `k_P = 18`, so the form predicted
`k_opt = 17` and predicted that k = 18 — the first level outside the exclusive window — would be
pointless:

| arm | k | frames | DER_extr % | verdict |
|---|---|---|---|---|
| `R40_k17` | 17 | 596,103 | 99.3952 ± 0.103 | predicted optimum |
| `R40_k18_outside` | 18 | 588,213 | 99.4312 ± 0.029 | **+0.036 pp (0.58 σ) and 1.3 % cheaper** |

k = 18 is statistically identical and cheaper, so the selection rule picks **18, not 17**.
`k_opt = k_P − 1` is refuted. Mechanism for why (see the warning above): the target tightening and
the lower bound are not interchangeable, so the lower bound keeps contributing past `k_P`.

**Both campaigns won at the aggressive edge of their own grid** — R = 20 stopped at k = 8, R = 40
at k = 18, neither found a downturn. This is precisely the flaw §9a criticises in the original
t and r sweeps, reproduced here. **Neither grid brackets an optimum.**

**ANOVA over the admissible range k = 1…17 at R = 40: F = 1.541, df (13, 28), p ≈ 0.17** —
no threshold differs from any other, replicating the R = 20 result (F = 0.67, p ≈ 0.70).
Pooled sd 0.105 pp, se of a mean at n = 3 is 0.061 pp.

**What is solid, and it is worth a lot.** Across the full R = 40 sweep, k = 1 → k = 18 is
**32.9 % fewer frames** (876,159 → 588,213) for a delivery difference of −0.082 pp at **1.0 σ**.
Loosening the threshold buys back a third of the airtime at no measurable cost. Same direction at
R = 20: t = 0.05 (k=2) sends 804,855 frames against 629,566 at k = 8, i.e. **21.8 % fewer for
0.081 pp at 0.56 σ**. The deployed t = 0.05 pays a large fraction of its energy for nothing —
that conclusion survives the refutation intact, because it only needs the direction.

**Window length is not free.** `R40_base` 98.7360 ± 0.1037 % against `R20_base`
98.9972 ± 0.0248 %, i.e. **−0.261 pp at 4.2 σ**, with mean NbTrans 1.037 against 1.074. The
longer window delays every decision (warm-up 8 % of the run against 4 %), so absolute values do
not transfer between R values — **only curve shapes do.**

**The cost curve's form survives at both window lengths — this is the durable result.** Fitted on
the sweep alone, with the lower-bound-disabled arm withheld:

| | fit | R² | free asymptote vs measured baseline |
|---|---|---|---|
| R = 20 | `522,237 + 389,7xx·e^(−0.1605k)` | 0.99981 | 522,237 vs 523,027 ± 2,941 → **0.27 σ** |
| R = 40 | `508,123 + 401,227·e^(−0.0896k)` | 0.99979 | 508,123 vs 510,003 ± 1,979 → **0.95 σ** |

The mechanism — each unit of k removing a roughly constant *fraction* of EDs from the lower
bound's reach — is therefore confirmed independently at two window lengths.

**But the t-space / k-space dichotomy this campaign was designed around is a false one.** Two
nested-model tests, both negative:

- *pure k-space* would need `c` constant: it is 0.1605 vs 0.0896. Rejected outright.
- *pure loss-fraction space* would need `c·R` constant: it is 3.210 vs 3.584. Tying the two
  campaigns to one shared `C` with `c = C/R` gives **F(1,17) = 5.347, p ≈ 0.034**, and — the
  stronger evidence, because it is not a fitting artefact — it **breaks the R = 20 asymptote
  check**, pushing the fitted asymptote to 538,852 against the measured 523,027 ± 2,941, i.e.
  **5.4 σ**. Rejected.

The ratio gives the actual scaling: `0.1605/0.0896 = 1.791 = 2^0.841`, so

```
c ∝ R^(-0.84)        between the two candidate descriptions, 84 % of the way
                     toward fraction-driven, but not all the way there
```

This is why the discriminating test could not discriminate: neither matching (k-matched or
t-matched) could come out cleanly better, because neither pure description is right. Any future
closed form for t has to account for this residual R-dependence, which nothing in §9c predicts.
Reproduce with `~/dev/scripturi/istoric/fit_r40.sh` and `~/dev/scripturi/istoric/collapse_test.sh` (unchanged).

### What is NOT settled — do not change a default on this alone

1. ~~**The upper end of the plateau has never been reached.**~~ **CLOSED 2026-09-04** by
   `run_fec_t_sweep_20260904_071341` (`R_LIST=40tail`, 12 runs, 42 min). The plateau
   (99.4596 ± 0.1021 %, k = 1…18) extends through k = 20, 24 and 30 — all within ±0.4 σ — and
   **breaks at k = 40, at −5.75 σ**. So:

   | k | frames | delivery | vs plateau |
   |---|---|---|---|
   | 17 | 596,103 | 99.3952 | −1.06 σ |
   | 20 | 571,694 | 99.4641 | +0.07 σ |
   | 24 | 549,301 | 99.4347 | −0.41 σ |
   | **30** | **528,642** | **99.4561** | **−0.06 σ** ← cheapest still on the plateau |
   | 40 | 513,836 | 99.1095 | **−5.75 σ** |

   **The optimum at R = 40 is k = 30, not the predicted 17.** It sends **11.3 % fewer frames**
   than the formula's own answer, at indistinguishable delivery. And the threshold that selects it
   is `t = 0.424` against `PERmax = 0.30`:

   ```
   t_opt / PERmax = 1.41        k_opt / k_P = 30/18 = 1.67
   ```

   **The optimum sits ABOVE PERmax, not below it.** §9c derived `t < PERmax`; the measurement
   inverts that. This is an error in the *direction* of the reasoning, not the magnitude — the
   necessary condition was mistaken for the optimality condition twice over (first at `k_P − 1`,
   now shown to be well past `k_P` itself). Plausible mechanism, stated as a hypothesis: forcing
   redundancy is worth it only once a device loses **more than the FEC layer can recover**
   (PERmax *is* that capability, per the ADRopt paper §IV), because below that point the code
   already covers the loss and the extra transmission is waste.

   **The cost curve's form is now validated out of sample.** The exponential fitted on k = 1…18
   alone predicts all four unseen tail points to within **1.28 %** (k=20: 574,978 vs 571,694;
   k=24: 554,841 vs 549,301; k=30: 535,413 vs 528,642; k=40: 519,263 vs 513,836). The cost side
   is understood; it was the reliability side that was not.

   **Still open, and it is the natural replication:** the R = 20 tail. `k_P = 9` there, so if
   `k_opt ≈ 1.7 k_P` transfers, the optimum should be near k = 15. `R_LIST=20tail` already
   carries k = 9, 10, 12, 15, 20 and brackets it — 15 runs, and `R20_k9_atkP` (k_P itself) has
   never been measured at R = 20.

2. **THE RULE — SCOPE CORRECTED 2026-09-15, READ THIS FIRST.** What follows was measured at
   `simTime = 150,000 s` (corrected 2026-11-18: this said 260,000 s, which is the duration of the
   separate `--derSeriesFile` run of §9f; every `run_fec_t_sweep_*` summary has `simTime_s = 150000`,
   123 runs at 1000 EDs, ADROPT_HISTORY 3.4). **It does not transfer to the 65,000 s scenarios the article reports**,
   and the transfer was tested rather than assumed (see §9f). At the article's operating point
   `t = 0.49` *loses* delivery: −0.647 pp at 6.20 σ (isolated floor), −0.199 pp at 2.87 σ (margin
   + floor), −0.287 pp at 7.94 σ (all corrections), while saving 32–36 % of frames. The cause is
   that `der_extr` is **cumulative**, summing the ADR convergence transient with steady state,
   and `t` moves the two in opposite directions. Everything below is therefore true *of the long
   campaign* and is not a deployment recommendation.

   **(2026-09-04, R = 20 taken to degeneration.)**
   `run_fec_t_sweep_20260904_115402` pushed R = 20 past the point where the mechanism can act.
   The plateau (99.6197 ± 0.1177 %, k = 1…20) **breaks between k = 20 and k = 25**:

   | k | p̂ = k/(R+k) | frames | delivery | vs plateau | cost vs baseline | frames per extra packet |
   |---|---|---|---|---|---|---|
   | 10 | 0.3333 | 600,120 | 99.6926 | +1.03 σ | +14.74 % | 44.3 |
   | 15 | 0.4286 | 547,533 | 99.6536 | +0.48 σ | +4.69 % | 14.9 |
   | **20** | **0.5000** | **526,448** | **99.5253** | **−1.34 σ** | **+0.65 %** | **2.6** |
   | 25 | 0.5556 | 521,527 | 99.2115 | **−5.79 σ** | −0.29 % | loses delivery for nothing |
   | 60 | 0.7500 | 523,027 | 98.9972 | −8.83 σ | +0.00 % | — |

   Since `p̂ = k/(R+k)`, a threshold of `p̂ = 0.5` is exactly `k = R`. Hence the candidate rule,
   which came out of the measurement rather than out of a derivation:

   ```
   k_opt ≈ R        <=>        p̂_opt ≈ 0.5
   ```

   **Engage the lower bound once the device has lost about half its frames.** Interpretation:
   at `p̂ = 0.5`, doubling transmissions takes per-packet loss from 0.5 to 0.25 — that is where
   redundancy starts paying for itself. Note this is **1.67 × PERmax**, so §9c's derived
   `t < PERmax` was not merely mis-calibrated, it pointed at the wrong region entirely.

   **SETTLED at both window lengths (`R_LIST=40fine`, `run_fec_t_sweep_20260904_152653`).** The
   R = 40 break sits between k = 35 (−0.99 σ, on) and k = 37 (−2.41 σ, off):

   | k | p̂ | frames | delivery | vs plateau | cost vs baseline | frames per extra packet |
   |---|---|---|---|---|---|---|
   | 30 | 0.4286 | 528,642 | 99.4561 | −0.03 σ | +3.65 % | 10.4 |
   | 32 | 0.4444 | 524,269 | 99.4882 | +0.40 σ | +2.80 % | 7.6 |
   | **35** | **0.4667** | **520,429** | **99.3843** | **−0.99 σ** | **+2.04 %** | **6.4** |
   | 37 | 0.4805 | 518,142 | 99.2788 | **−2.41 σ** | +1.60 % | 6.0 |
   | 40 | 0.5000 | 513,836 | 99.1095 | −4.68 σ | +0.75 % | 4.1 |

   | | k_opt | R | **p̂_opt** | k_opt/R |
   |---|---|---|---|---|
   | R = 20 | 20 | 20 | **0.500** | 1.00 |
   | R = 40 | 35 | 40 | **0.4667** | 0.88 |

   **The rule holds in p̂-space, not in k-space.** `p̂_opt` agrees to 7 % across the two window
   lengths (0.500 vs 0.4667) while `k_opt/R` differs by 12 %, so the loss-*fraction* formulation
   is the robust one and `k ≈ R` is only its convenient integer shorthand at a given R.

   **Cost at the optimum, both windows:**

   | | frames vs baseline | delivery vs baseline | significance |
   |---|---|---|---|
   | R = 20, k = 20 | **+0.65 %** | +0.528 pp | 6.7 σ |
   | R = 40, k = 35 | **+2.04 %** | +0.648 pp | 8.8 σ |

   The marginal price falls monotonically from 188.4 frames per extra packet at k = 1 to **6.4 at
   k = 35** (R = 40; 181.8 → 2.6 at R = 20), i.e. a 29–70× efficiency gain from loosening alone.

   ⚠️ **One honest caveat: the break intervals do not quite overlap.** R = 20 puts it in
   p̂ ∈ (0.500, 0.556), R = 40 in (0.4667, 0.4805). The R = 20 grid is coarse there — k = 20 then
   k = 25 is a 0.056 jump in p̂ — so this is a near-miss from resolution, not a contradiction, but
   **no single value of p̂_opt can be claimed.** The defensible statement is the interval
   **p̂_opt ≈ 0.47–0.50**, replicated at two window lengths, which is 1.56–1.67 × PERmax.

   **`R20_k60` is a determinism check, not an approximation.** It returns 523,027 frames and
   98.9972 ± 0.0248 % — *identical to the baseline in every digit*. With `t = 0.748` the threshold
   demands a 75 % loss, no device reaches it, `effectiveMinNbTrans` stays 1 on every decision, and
   the run reproduces the baseline bit for bit under the same seeds. Confirms both the model of the
   mechanism and the simulator's determinism.

3. **THE REFRAMING — the trade-off curve is violently asymmetric, and this
   supersedes the search for a closed form.** The R = 20 tail
   (`run_fec_t_sweep_20260904_085211`) ran out of grid too — k = 20, the largest tested, is still
   on the plateau at −1.46 σ — so `k_opt` at R = 20 is only bounded from below. The ratios do
   **not** replicate: `k_opt/k_P` = 2.22 against R = 40's 1.67, `t_opt/PERmax` = 1.67 against
   1.41. There is no simple closed form, and chasing one was the wrong objective. What the same
   data shows instead is far more useful:

   | | frames | delivery |
   |---|---|---|
   | `R20_base` (lower bound off) | 523,027 | 98.9972 % |
   | `R20_k20` | 526,448 (**+0.65 %**) | 99.5253 % (**+0.53 pp**, 6.7 σ) |

   **+0.65 % of airtime buys +0.53 pp of delivery** — a marginal price of **2.6 frames per extra
   packet delivered**. Tightening the rest of the way, k = 20 → k = 1, costs 329,345 frames for
   0.204 pp, i.e. **646 frames per packet: 250× worse.**

   Mechanism, and it is visible in the data: mean NbTrans at k = 20 is 1.089 against the
   baseline's 1.037, so the lower bound engages for very few devices — but those few are exactly
   the ones losing ~50 % of their frames, and they carry a disproportionate share of the network's
   total loss. **Helping only the genuinely failing devices is nearly free.**

   Consequence for the article: the "continuous dial along the frontier" framing is true but
   misleading, because **almost the entire benefit sits in the first ~1 % of the cost**. The
   operational recommendation is not a computed t but a shape: *set t very loose*. That claim
   needs no closed form, rests on a 6.7 σ measurement, and is much harder to attack than the
   formula it replaces.

4. **Grid anchoring — a defect of ours, committed three times.** R = 20 ended at k = 8, R = 40 at
   k = 18, R = 20 again at k = 20, every time with delivery still on the plateau. Each grid was
   anchored to a theory that predicted too tight a value. §9a makes exactly this criticism of the
   original t and r sweeps; these campaigns, designed to be better than them, reproduced it.
   **Anchor grids to degeneration, not to theory:** push the parameter until the mechanism
   provably stops acting. `R_LIST=20far` does that — k = 25/30/40/60, i.e. p̂ = 0.556…0.750
   against a measured typical loss of plr ≈ 0.24 (k ≈ 6). If `R20_k60` does not collapse onto the
   baseline in *both* cost and delivery, the model of the mechanism is wrong, and that is the
   finding.

5. **n = 3 cannot resolve the plateau.** The honest claim is "indistinguishable", not "equal".
   Resolving 0.05 pp at σ ≈ 0.13 would need ~45 reps/arm; that is why the selection rule is
   formulated on the airtime axis (16 σ) rather than on delivery.
6. **One topology and density.** Confirm on the held-out scenario before touching any `.ini`.
7. **Density is not neutral, and thinning is not an option.** At 200 EDs the scenario saturates:
   baseline 99.947 ± 0.025 % against 99.966 % with the lower bound on — 0.019 pp, **0.8 σ**, nothing
   measurable. At 500 EDs the total headroom is only 0.238 pp. The effect needs dense1k's
   contention to exist at all, which also means contention loss is part of what the lower bound reacts
   to (roadmap #2). Diagnostics: `/tmp/base200.csv`, `/tmp/base500.csv` (single runs).
8. **The baseline is not a strict replication** of dense1k's stock arm (98.997 % here vs
   98.257 % there). Cause: dense1k ran `simTime=65000` → ~108 *source* packets/ED after the FEC
   halving, against ~250 here. More convergence time, better steady state. Consistent in
   direction and magnitude, but not a validation — every claim above is a within-campaign
   comparison where only k changes.

**Runtime scaling, for planning.** Per-run cost grows faster than linearly in ED count and the
exponent itself grows with density: N^1.39 between 200 and 500 EDs, N^2.19 between 500 and 1000.
Cause is contention — more EDs → more collisions → ADR raises SF → longer airtime → more
interference events per transmission. Memory is not the constraint (~500 MB/process at 1000 EDs,
not the 1.1 GB assumed), so NUM_JOBS=10 is safe on 12 GB and would nearly halve the wall time.

---

## 9d. Code-to-math audit (2026-09-04) — every formula in the write-ups, traced to a line

Requested check: do the documents contain more mathematics than the implementation actually has?
**No.** The code carries fourteen distinct formulas, all of them present in *both* simulators; the
write-ups mostly transcribe those, and add four results that are explicitly derived. Every row
below was read out of the source, not from memory.

### A. Formulas that are literally in the code

| # | formula | ns-3 `adr-opt-component.cc` | FLoRa `NetworkServerApp.cc` |
|---|---|---|---|
| 1 | `p̂ = 1 − received/expected = k/(R+k)` | :466–468 | :887–895 |
| 2 | `p̂` clamped to 0.99 | :255, :473–476 | :896–897 |
| 3 | `sizeS = R/(1−p̂)·NbTrans`, floor 2 | :262–267 | :914 |
| 4 | `snrApproxMax = [10log₁₀(−ln(1−0.95^(1/S))) + 10log₁₀(−ln(1−0.05^(1/S)))]/2` | :562–564 | :915–917 |
| 5 | `snrHat = maxSnr − snrApproxMax − M` | :289 | :939 |
| 6 | `M ← clamp(M + η(p̂ − PERmax), 0, 12)` | :540–547 | :907–909 |
| 7 | `perTarget = max(0.01, PERmax − (p̂ − PERmax))` | :307 | :946–948 |
| 8 | `if p̂ > t: minNbTrans = min(2, maxNbTrans)` | :338–340 | :983–984 |
| 9 | `snrFloor(SF) = −20 + (12−SF)·2.5` dB | :134–139 (as six constants) | :951–952 (closed form) |
| 10 | `FER = 1 − exp(−10^((snrFloor−snrHat)/10))` | :595–596 | :997–998 |
| 11 | `PER_pred = ∏_gw FER^NbTrans` | :348–353 | :994–1001 |
| 12 | `ToA ∝ 2^(SF−7)·NbTrans` | :362–363 | :1007 |
| 13 | `snrAtTp = snrHat + (ptx − ptxRef)` | :351 | :994 |
| 14 | guard: block TP cut if `p̂ ≥ r·PERmax` | :407 | :1042 |

Row 4 is byte-for-byte the same expression in both. Row 9 differs only in form — ns-3 stores the
six floors as constants (−7.5 … −20.0), FLoRa computes them; the values coincide, which is what
makes ΔSNR_SF = 2.5 dB usable in the η derivation.

### B. Two places where the audit had to go outside ADRopt to confirm a formula

**Row 1 needed the deduplication checked, and it is the load-bearing formula.** The write-ups state
`p̂ = k/(R+k)`, which requires `received` to equal the window length R exactly. The code computes
`received = unique.size()`, so this only holds if the window never contains a repeated counter —
and NbTrans repetitions *repeat a counter*. In FLoRa a repetition keeps its own packet's sequence number.
In ns-3 it carries the **next** packet's FCnt: upstream v0.3.5 `DoSend` re-stamps a retransmission after
incrementing the counter (corrected 2026-11-17; this paragraph used to say both reuse the same counter;
`AUDIT_MODIFICARI.md` 2.1, C3). Both simulators deduplicate before the window:

- ns-3 — `end-device-status.cc:282`: on an FCnt match, `InsertReceivedPacket` adds the gateway to
  the existing entry's `gwList` instead of appending a new entry. So the list holds one entry per
  distinct FCnt, and the `std::set unique` inside `GetCurrentPer` is belt-and-braces. The repetitions
  of packet k land in packet k+1's entry.
- FLoRa — `isPacketProcessed` (:313) rejects any frame whose sequence number is ≤ the per-node
  watermark, and `updateKnownNodes` (which pushes to `adroptSeqWindow`) runs only for accepted
  frames. The code comment records that the earlier strict `>` counted every repetition as new and
  fed ADR duplicate history.

**Verified in both. `p̂ = k/(R+k)` stands**, and with it `k_t`, `k_P` and everything in §9c.

**Row 7's target selection is structurally different between the simulators, numerically identical
in every campaign.** ns-3 clamps: `effectivePerMax = fec ? PERmax : min(PERmax, 0.1)` (:303).
FLoRa selects from two NED parameters: `adroptPerMax = enableFEC ? adrOptFecPerTarget :
adrOptPerTarget` (:109), whose NED defaults are 0.30 and **0.10**. A 0.10 no-FEC target would give
`k_P = 3` instead of 1 and would break §9c's "structurally inert without FEC" argument for FLoRa
only. It does not, because the no-FEC sweeps set 0.01 explicitly — but **in a shared
`adropt_dense1k_nofec_sweep_base.ini.inc:93`, not in the sweep `.ini` files themselves**, so a
`grep adrOptPerTarget *.ini` wrongly suggests it is unset. Worth knowing before trusting such a
grep. (ns-3's 0.1 clamp is a no-op in every campaign, since the scenarios pass 0.01 or 0.3.)

### C. Results derived in the write-ups — consequences of the above, not code

| | result | derived from | strength |
|---|---|---|---|
| D1 | `k_t = ⌊R·t/(1−t)⌋ + 1` | inverting row 1 against row 8 | exact algebra |
| D2 | `k_P = ⌊R·PERmax/(1−PERmax)⌋ + 1` | inverting row 1 against row 7 | exact algebra |
| D3 | `r = 10^(−ΔTP/10)` | row 10 linearised for γ≪1, into row 14 | approximation, valid where the guard fires. **Dropped 2026-10-06** (corrected here 2026-11-18): it assumes one-step power cuts, but at (SF7, 1) both ports jump to the lowest feasible power (ns-3 P6: 32 % of the cuts are one step, 15 % are 12 dB); r = 0.3 is an empirical choice |
| D4 | `η < ΔSNR_SF/(R·ē)` | row 6 + row 9 + the R-frame dead time | order of magnitude; **swept in ns-3 in both regimes** (no FEC 2026-08-27, FEC 2026-09-15). Peak η = 1 without FEC, η = 2 with; lower from η = 8 in both — with FEC by only 0.19 pp (99.43 → 99.24 %, still +0.98 pp over η = 0), the same numbers §9e C calls a plateau. The predicted widening of the tolerable band under FEC is confirmed (η = 4 goes 3.1 σ → 1.1 σ) but it does **not** extend past 8, as had been predicted. FLoRa with FEC rose to η = 16. Final campaign: §9e C (corrected 2026-11-18: this row said "in both" without naming the simulator or the size of the decline) |

D1 and D2 are verified against every deployed arm label (§9c step A.1). **Both D3 and D4 are now
partly measured** (status as of 2026-09-15): D3's guard is swept at three values of `r` (§9e D)
but its ΔTP scaling is not; D4's bound of 6.25 is corroborated by the no-FEC η sweep, where
degradation becomes significant at η = 8 (2.57 σ), but the sweep with FEC is missing (it ran
later: ns-3 2026-09-15, FLoRa 2026-09-26, final campaign 2026-10-03; §9e C, corrected 2026-11-18). What
follows was written before either was checked and is corrected there: D3 and D4 were called untested
by measurement.

### D. Claims that are neither code nor derivation

| | claim | status |
|---|---|---|
| R1 | `t < PERmax` as an *optimality* bound | **REFUTED** 2026-09-04 — it bounds exclusivity only |
| R2 | `k_opt = k_P − 1` | **REFUTED** — k = 18 beat k = 17 at R = 40 |
| E1 | `frames(k) = a + b·e^(−ck)` | empirical; asymptote validated at 0.27 σ (R=20) and 0.95 σ (R=40), and out-of-sample to 1.28 % |
| E2 | `p̂_opt ≈ 0.47–0.50` | empirical; replicated at two window lengths **at simTime 150,000 s only** (corrected 2026-11-18; this said 260,000 s) — transfer to 65,000 s tested 2026-09-15 and **refuted** (§9f). `t` trades convergence speed against steady-state cost; no single optimum |

**Bottom line for a reviewer:** nothing in the write-ups invents mathematics the implementation
does not have. Fourteen formulas are transcription with line citations; four are labelled
derivations, two of which are untested; two earlier derived claims are marked refuted; two results
are explicitly empirical. Reproduce this audit against the sources listed in the tables.

---

## 9e. One selection formula per parameter (2026-09-13)

§9d asks "does the code contain the mathematics the write-ups claim?" — it audits the
**operational** formulas, the ones evaluated at run time. This section answers the complementary
question, which is the one a reader implementing ADRopt actually needs: **for every quantity we
set or sweep, what fixes its value?** Every free parameter below gets one closed expression, a
provenance tag, and the domain where it holds. Nothing here is a run-time computation; those are
in §9d table A and are referenced by row number as `A-n`.

### Notation — one symbol, one meaning

Fixed 2026-09-13 after `ΔP` was read as a packet-error quantity in review. The power step is now
**`ΔTP`** everywhere in this document, the changelog and `build_derivare.js`; lowercase `p` is only
ever a loss fraction.

| symbol | meaning | source |
|---|---|---|
| `p`, `PER` | measured loss fraction of one device | counted by the server from frame counters |
| `p̂` | the same, written so when the point is that it is a finite-window estimate | `p̂ = k/(R+k)` |
| | **One quantity, three spellings.** `p̂` here = `PER_măs` in the Romanian report and article = `PER_meas` in the English article = `perCurrent` in the code. The hat marks an estimate from a finite window, nothing more. Each document is internally consistent; the spellings differ only across documents. | |
| `k` | frames missing from the window | counter |
| `R` | window length in frames | `HistoryRange`, default 20 |
| `PERmax` | the loss target the algorithm accepts | 0.3 with FEC (paper) |
| `ΔTP` | transmit-power step, dB | `TxPowerStepDbm`, default 2.0 |
| `ΔSNR_SF` | spacing between adjacent SF thresholds, dB | 2.5, exact by A-9 |
| `γ` | per-frame error in the linearised FER model | `10^((floor−snrHat)/10)` |
| `M` | adaptive margin, dB | A-6 |
| `ē` | typical residual PER error, `p − PERmax` | estimated, not measured |

`ΔTP` and `p` are different quantities that once shared a letter. `ΔTP` is a power step in dB;
`p` is a fraction between 0 and 1.

Provenance tags, and they are not decoration — they say what happens if the number is wrong:

| tag | meaning |
|---|---|
| **SPEC** | fixed outside ADRopt (LoRaWAN, the radio, the paper). Not ours to choose. |
| **EXACT** | algebra on A-rows. Wrong only if the code changes. |
| **APPROX** | derived under a stated linearisation. Degrades gracefully outside it. |
| **EMPIRICAL** | measured. Carries an interval and a validity domain, never a point value. |
| **CONJECTURE** | derived but never measured. Do not put in a paper as a result. |

### A. The quantization lattice — three of the rows below depend on it

`p̂ = k/(R+k)` (A-1) is the only error rate the algorithm can observe, because both simulators
deduplicate before the window (§9d B). Every threshold compared against `p̂` is therefore a
**lattice selector**, not a continuous knob: two thresholds that select the same `k` are the same
configuration. Differentiating A-1 with respect to the integer index,

```
dp̂/dk = R/(R+k)²                     and since  R+k = R/(1−p̂),

    Δp̂ = (1−p̂)²/R                                                    (Q1)
```

Q1 is the smallest difference in error rate the algorithm can distinguish near a working point
`p̂`. It is the reason a threshold cannot be specified more precisely than the window allows, and
it converts directly into a requirement on `R` (row R below). Q1 is the differential; the exact
step between adjacent lattice points is `R/((R+k)(R+k+1))`, which at `p̂ = 0.5, R = 20` is 0.01220
against Q1's 0.01250 — Q1 overstates the resolution by 2.4 %% there, so use it for sizing and the
exact form for arm labels.

Inverting A-1 in the direction used by every arm label:

```
    k(p̂) = R·p̂/(1−p̂)                                                 (Q2)
```

and for a threshold `θ` compared with a strict `>` (A-8 uses `p̂ > t`; A-14 uses `p̂ ≥ r·PERmax`,
so it takes the non-strict variant), the first index that trips it is

```
    k_θ = ⌊R·θ/(1−θ)⌋ + 1                                              (Q3)
```

Q3 is D1/D2 of §9d, stated once for any threshold instead of twice for `t` and `PERmax`.

### B. The selection table

| parameter | code | selection formula | provenance | domain |
|---|---|---|---|---|
| `R` | `HistoryRange` = 20 | `R ≥ (1−p̂*)²/δ` — invert Q1 for the resolution δ wanted at the working point p̂* | **EXACT** | necessary, not sufficient: R also sets dead time (row below) |
| `PERmax` | `PERmax` = 0.3 | = the loss fraction the FEC layer reconstructs (paper §IV) | **SPEC** | FEC on. With FEC off the paper specifies nothing; campaigns set 0.01 to match FLoRa |
| `MaxNbTrans` | = 3 | LoRaWAN `NbTrans` field range used by the paper | **SPEC** | — |
| `ΔTP` | `TxPowerStepDbm` = 2 dB | radio's power-control granularity | **SPEC** | — |
| `t` | `NbTransFloorPer` = 1.0 (off) | `t ∈ [0.47, 0.50]`, equivalently `k_opt ≈ 0.88R … R` via Q2 | **EMPIRICAL** (E2) | FEC on, dense1k, 123 runs at 150,000 s (corrected 2026-11-18; this said 114 runs), R ∈ {20,40}, one topology. Does not transfer to the 65,000 s scenarios the article reports (§9f, 2026-09-15); the documents keep t = 0.05 |
| `t`, realizable form | — | having picked `k_opt`, any `t ∈ [ (k_opt−1)/(R+k_opt−1), k_opt/(R+k_opt) )` selects it | **EXACT** (from Q3) | — |
| `r` | `TxPowerPerRatio` = 1.0 (off) | **r = 0.3**, picked from the sweep r ∈ {0.3, 0.5, 0.7}. The formula `r = 10^(−ΔTP/10)` → 0.631 at ΔTP = 2 dB (D3) was **dropped on 2026-10-06** | **EMPIRICAL** | corrected 2026-11-18: this row gave D3 as the selection formula, tagged APPROX. D3 assumes one-step power cuts; at (SF7, 1) both ports jump to the lowest feasible power (ns-3 P6: 32 % of the cuts are one step, 15 % are 12 dB). Measured: the guard in both simulators; the ΔTP scaling in ns-3 only (2026-09-15: direction confirmed, 1.24/1.41 σ); FLoRa at 2 dB degrades already between r = 0.3 and 0.5 (16.7 σ), below 0.631 |
| `η` | `AdaptiveMarginEta` = 0.0 (off) | fixed point is η-independent (see C); stability gives `η < ΔSNR_SF/(R·ē)` → **η < 6.3** at ΔSNR_SF = 2.5 dB, R = 20, ē ≈ 0.02 | **CONJECTURE** (D4) | order of magnitude. Swept since: ns-3 without FEC (2026-08-27) and with FEC (2026-09-15), FLoRa with FEC (2026-09-26), and in the final campaign at 500 EDs, η ∈ {2, 8, 16, 32}. **η = 8** is the only value positive and significant in both simulators, with and without FEC, and the documents use it (C). Corrected 2026-11-18: this cell said η = 2 was the only value A/B-validated |

### C. Why η's selection formula is a bound and not a value — this is a real result, not a gap

A-6 is `M ← clamp(M + η(p̂ − PERmax), 0, 12)`: pure integral feedback. Its fixed point is the
margin at which `p̂ = PERmax`, and that margin is a property of the channel, **not of η**. So:

```
    M_∞  is independent of η;   η sets only the approach rate and the stability limit.
```

There is consequently no "optimal η" in the sense `t` has one — only a range that converges
without oscillating. The upper bound comes from the dead time: a decision is taken on R frames, so
the margin cannot be corrected more often than every R frames; if one correction can move `snrHat`
by more than one SF step (`ΔSNR_SF = 2.5 dB`, exact by A-9), the search hops SF and rings.

```
    η·ē·R < ΔSNR_SF        ⇒     η < ΔSNR_SF/(R·ē)                     (D4)
```

with `ē` the typical steady-state PER error. The lower bound is the mirror image — the margin must
reach `M_∞` within the run — and is scenario-specific, which is why only the upper bound is
written. **Test that closes this:** sweep η ∈ {0.5, 1, 2, 4, 6, 8, 12} with FEC on and check where
the delivery gain reverses; D4 predicts the reversal near 6. **Partly answered 2026-09-15:** the
no-FEC sweep of 2026-08-27 (η ∈ {0, 0.5, 1, 2, 4, 8, 16}) peaks at η = 1, is flat to η = 2
(0.76 σ), and degrades significantly by η = 8 (2.57 σ) — consistent with the bound. **Answered
2026-09-15 / 09-26, with FEC, in both simulators (§9g.5):** ns-3 plateaus from η = 1 (0.19 pp span over
[0.5, 16], no clean reversal); FLoRa rises monotonically to η = 16 (+0.75 → +5.50 pp over η = 0, energy
+5% → +119%), no sign of instability. The reversal D4 predicts is not observed in delivery; the shape of
the curve is simulator-dependent, so η = 2 is a choice, not an optimum.

**The final campaign changes this (corrected 2026-11-18; until now this section stopped at the initial
campaigns).** Paper cadence, EU conditions, 500 EDs, FLoRa decoder fixed; ns-3 / FLoRa, against η = 0
(ADROPT_HISTORY S13 and S17, `ARTICOL_2_HANDOFF.md` §4):
- **with FEC the curve rises in both:** η = 8 +0.97 / +0.26 pp, η = 16 +1.30 / +0.31, η = 32 +1.62 /
  +0.41. Its shape now reproduces. The ns-3 coded arms at η = 16 / 32 still use the old fallback,
  which the documents declare;
- **without FEC it peaks at η = 8** (+4.14 / +0.91 pp), is not significant at 16 in either, and turns
  into a loss at η = 32 (−6.18 / −5.21). So the reversal D4 predicts does appear, without coding only.

η = 8 is the only value positive and significant in both simulators with and without FEC, and the
documents use it. Still a choice, not an optimum. The ns-3 decline at η = 8 in the initial FEC sweep
(§9d C, D4) is the 0.19 pp span this section calls a plateau: same numbers, two readings.

### D. Derivation of r (D3), in full, because it was previously one line

**Dropped on 2026-10-06; marked here on 2026-11-18** (header note of 2026-10-05, evening). The
derivation assumes a power cut of exactly one step ΔTP. At (SF7, NbTrans = 1) both ports jump straight
to the lowest feasible power: in ns-3 P6, 32 % of the cuts are one step and 15 % are 12 dB. So
`r = 10^(−ΔTP/10)` does not describe the cut the guard actually sees, and r = 0.3 is an empirical
choice. What follows is kept for the record.

The guard (A-14) blocks a power cut when the cut would push predicted PER past the target. Write
the current per-frame error as γ. For γ ≪ 1 the Rayleigh FER (A-10) linearises:

```
    FER = 1 − exp(−10^((floor−snrHat)/10)) ≈ 10^((floor−snrHat)/10) = γ
```

Cutting transmit power by ΔTP lowers `snrHat` by exactly ΔTP (A-13), so `γ → γ·10^(ΔTP/10)`. The cut
is safe only if the post-cut error still meets the target:

```
    p̂·10^(ΔTP/10) ≤ PERmax     ⇔     p̂ ≤ PERmax·10^(−ΔTP/10)
```

Comparing with the code's test `p̂ < r·PERmax` gives `r = 10^(−ΔTP/10)`, i.e. **0.631** at the
default 2 dB step. Note it depends on the power step alone, not on `PERmax` or `R` — which is the
claim to falsify: a run at `TxPowerStepDbm = 4` should move the optimum to `10^(−0.4) = 0.398`.
**Correction, 2026-09-14 — the earlier "untested" claim in this section was wrong.** Three
dedicated arms sweep the guard with `OptimizeTxPower=true`: `adropt_powguard_r0.3/0.5/0.7` in the
dense1k campaign, plus `adropt_all`, `rw_all` and `all` which bundle it. ns-3, one gateway, FEC on,
everything else held fixed:

| arm | delivery | frames | vs no power control |
|---|---|---|---|
| `adropt` (no TP control) | 98.2561 | 222,406 | — |
| `adropt_pow` (TP control, guard off) | 96.8712 | 216,415 | **−1.38 pp, 7.9 σ** |
| `adropt_powguard_r0.7` | 98.6117 | 216,374 | +0.36 pp, 2.30 σ |
| `adropt_powguard_r0.5` | 98.7708 | 216,312 | +0.51 pp, 4.73 σ |
| `adropt_powguard_r0.3` | 98.7987 | 216,360 | **+0.54 pp, 6.08 σ** |

So the guard does not merely undo the damage — **it makes power control a net win on both axes**:
+0.54 pp delivery *and* 2.72 % fewer frames than not reducing power at all. FLoRa agrees in
direction (85.2 / 83.9 / 83.4 % against 81.8 % unguarded, §3.4 of the report) — **but not on the
boundary** (checked 2026-09-27): in FLoRa every step is significant, 0.3→0.5 −1.30 pp (16.7 σ),
0.5→0.7 −0.48 pp (7.2 σ), 0.7→1.0 −1.60 pp (18.6 σ), so degradation starts below 0.631 there,
not around it. Same sense as ns-3 (tighter than derived). FLoRa energy: r = 0.3 costs +1.4 % per
ED over r = 1.

**What the sweep does not settle is which r.** r = 0.3 against r = 0.7 is only **1.18 σ** in ns-3,
though monotone, and the derived 0.631 was never run — it falls between two values that both work.
Note the direction: measurement prefers *tighter* than the derivation. That is expected rather than
troubling, because D3 linearises the **Rayleigh** FER — the very model §9c documents as optimistic
under shadowing. Under a model that underestimates loss, the true headroom needed is larger, so the
ratio must be smaller. **D3 therefore gives the lower bound on headroom under a correct model, not
the value to configure under an optimistic one.**

**Tested 2026-09-15 — direction confirmed, not resolved.** `--adrTxPowerStepDbm` was added to
`adropt.cc` (it had never been exposed, which is why this stayed untestable), and `r` was swept at
both steps. D3 predicts a **boundary**, not an optimum — the largest `r` still safe — so the right
test is where delivery starts to degrade, not where it peaks:

| ΔTP | r=0.3 | r=0.4 | r=0.5 | r=0.7 | largest drop between | D3 predicts |
|---|---|---|---|---|---|---|
| 2 dB | 98.7987 | — | 98.7708 | 98.6117 | **0.5 and 0.7** | 0.631 ✔ inside |
| 4 dB | 98.9688 | 98.9211 | 98.7791 | 98.7069 | **0.4 and 0.5** | 0.398 ✘ just below |

The onset **moves down** as the step grows, as D3 requires, and by the right order. It is not
resolved statistically at n = 3 (pooled 1.24 σ and 1.41 σ), and at 4 dB the predicted value falls
just below the measured bracket.

⚠️ **A limitation of the cost axis, found here and applying to every `r` statement in the project.**
Frames are essentially identical across all `r` (216,312–216,374, a 0.03 % spread) while mean TX
power rises from **2.19 dBm** (guard off) to **3.14 dBm** (tightest). The guard trades delivery
against *power*, and `mac_sent` cannot see power. Any `r` sweep scored on frames will therefore
always favour the tightest value — it measures the benefit and is blind to the cost. A complete
evaluation needs an energy metric including TX power, not just time on air. **Added 2026-09-24 (§9g.2);
the r sweeps themselves predate it and were not re-run.**

### E. What this table does NOT give, and why that is a property of the system

Two parameters have selection formulas that are measured intervals rather than derived points
(`t`) or bounds rather than optima (`η`). That is not missing work — it is the shape of the
objective. `t` sits at the edge of a feasible region (delivery flat to 0.70 ANOVA p-value, then a
cliff), and edges are located by bracketing, not by differentiation; `η` sits on a fixed point that
does not depend on it. **A closed form exists wherever the mechanism is deterministic algebra
(Q1–Q3; r was listed here until its derivation was dropped on 2026-10-06, corrected 2026-11-18) and does not exist wherever the answer is set by a population response measured through
noise (t) or by a channel property (η).** Attempting a closed form in the second class is how
§9c's `t < PERmax` came to be refuted twice.

The one closed form in the second class that is genuinely reachable, and is not yet attempted:
deriving `b` and `c` of E1 (`frames(k) = a + b·e^(−ck)`) from the population loss distribution
instead of fitting them. The mechanism is known — each unit of `k` removes a roughly constant
*fraction* of EDs from the lower bound's reach — and it would also explain the measured
`c ∝ R^(−0.84)`, which at two values of R is arithmetic, not a law.

### F. Reproduce this section

`chk_9e.py` (alongside `fit_r40.sh` / `collapse_test.sh`, all in `~/dev/scripturi/istoric/`) re-derives Q1 against brute force,
re-evaluates Q3 on every deployed arm label, and confirms the realizable-`t` interval by
construction. Expected output includes `k_t(20, 0.05)=2`, `k_P(20)=9`, `k_P(40)=18`,
`k_t(20, 0.27)=8`, `k_t(20, 0.748)=60` — the five labels used across the five campaigns.


---

## 9f. The transfer test that closed the t question (2026-09-15)

**What was asked:** we had claimed `t = 0.05`, refuted it, claimed `p̂_opt ≈ 0.5`, and then found
that refuted too. The question was not "which value" but "how do we stop doing this".

**The diagnosis is not carelessness in measuring — it is unscoped claiming.** Each campaign
measured something true under its conditions and then stated it without them. Round 3 was worse
than the others: a clean theoretical argument (`p − p²` is maximal at 0.5, hence scenario-
independent) appeared to license the generalisation. But `p − p²` describes **steady-state
per-device benefit**, while every campaign reports **cumulative delivery**. The theory answered a
different question from the one the measurement was being used for, and that mismatch is what gave
the generalisation unearned confidence.

**A first explanation, and its refutation.** The initial diagnosis was that `der_extr`, being
cumulative, confounds the ADR convergence transient with steady state, and that `t` moves the two
in opposite directions. **That was wrong, and instrumenting for it is what disproved it.** The
`--derSeriesFile` run at 260,000 s shows the two thresholds' steady-state curves **never converge**:
the loose threshold delivers 78.3 % raw against 83.5 %, a **permanent** 5.1 pp deficit at 23 σ.
Recorded because the correct mechanism is only visible once this is cleared away.

**The real mechanism is the window `k_t … k_P`, and it is gated by `PERmax`.** The floor raises the
search's lower bound only between `k_t` (first index above the threshold) and `k_P` (index at which
`perTarget` itself tightens). Past `k_P`, the target demands a lower predicted error anyway and
drives redundancy on its own. Whether the floor still adds something there depends on how that
tightening is met:
- without FEC (PERmax 0.01) the target already pushes NbTrans to ~2.5, above the floor, so the floor
  adds nothing;
- with FEC the target can be met by raising SF instead, and the floor keeps contributing. At R = 40
  (§9c *Result*), thresholds that engage only at or past `k_P = 18` still beat the floor-off arm:
  k = 35 by +0.65 pp at 8.8 σ.

*(Corrected 2026-11-18: this paragraph used to say that past `k_P` the floor adds nothing in
general, which §9c's R = 40 data refute.)*

| | `PERmax` | `k_P` | window | NbTrans @ t=0.05 | @ t=0.49 | Δ |
|---|---|---|---|---|---|---|
| with FEC | 0.30 | 9 | `k = 2…8`, wide | 1.693 | 1.164 | **0.529** |
| without FEC | 0.01 | 1 | **empty** | 2.491 | 2.468 | **0.023** |

**Without FEC the threshold is nearly inert** — measured 2026-09-15, 6 runs: delivery −0.144 pp at
**0.62 σ** (not significant), frames −3.3 % against −32 % with FEC. Corroborated by an independent
earlier campaign that nobody had read this way: `run_nofec_sweep_20260827_113103` sweeps six
thresholds without FEC and gives −0.223 pp at 0.81 σ, frames −7.3 %. **That data had been sitting
there since August.**

**Why the loose threshold looks cheap under FEC.** It does not become free — the code pays for it.
At 260,000 s the loose floor's coding layer recovers **21.6 pp instead of 16.5**, bringing reported
delivery within 0.05 pp of the tight threshold. The longer the run, the more complete the
compensation, which explains −0.199 pp at 65,000 s against −0.050 pp at 260,000 s: at the short
duration each device sends ~216 packets against a 128-packet FEC window, so a large fraction sits
in incomplete windows. **That last link is a hypothesis consistent with the data, not verified** —
it needs the FEC window varied.

**The conclusion is one of scope, not a value.** `t` matters only where `k_t … k_P` is non-empty,
i.e. only with inter-packet FEC — which article 2 (§VII since 2026-10-29) argues has no commercial
implementations. In the practically relevant configuration the choice changes nothing measurable.
Every reversal in this parameter's history is explained retrospectively by the same thing: each
campaign measured the FEC regime and stated the result without that condition.

**The transfer test (12 runs, `run_dense1k_sweep.sh` with `ARMS_ONLY`).** Article arms re-run at
`t = 0.49` in the reported configuration — same 1000 devices, topology, channel, seeds,
`simTime = 65,000 s`, only the threshold differs:

| arm | t = 0.05 | t = 0.49 | Δ | σ | Δ frames |
|---|---|---|---|---|---|
| isolated floor | 99.3666 | 98.7194 | −0.647 pp | 6.20 | −34.7 % |
| margin + floor | 99.6258 | 99.4269 | −0.199 pp | 2.87 | −32.0 % |
| all corrections | 99.7258 | 99.4391 | −0.287 pp | 7.94 | −36.5 % |

Against `adrttn` (99.5355): margin+floor goes from **+0.090 pp** at t = 0.05 to **−0.109 pp** at
t = 0.49. **The article's central claim depends on the tight threshold.** Mean NbTrans confirms the
mechanism: 1.06 at t = 0.49 against 1.67 at t = 0.05 for the isolated floor — at the loose
threshold the floor barely acts.

**Instrumentation added so this is measurable rather than inferred.** `adropt.cc` gained
`--derSeriesFile` / `--derSeriesBin`: `g_logicalSent` became a map to first-send time, so logical
delivery can be bucketed by time after the run. `der_bin` is steady state, `der_cum` is what the
campaigns report, and their divergence **is** the transient. `run_dense1k_sweep.sh` exposes it as
`DER_SERIES=1`. Note it stays the *logical* DER: the physical ratio understates delivery when
NbTrans > 1, which is exactly where the thresholds differ.

**Two rules adopted, both checkable:**

1. **A parameter value does not enter a document until it has been measured in the configuration
   that document reports.** This test cost one hour. Run before publication it would have
   prevented the whole sequence.
2. **A claim carries its scope clause or it is not stated.** Not `p̂_opt ≈ 0.5` but
   `p̂_opt ≈ 0.5 for cumulative delivery over 150,000 s runs, FEC on, η disabled`. Written that
   way, round 4 is a predictable extension rather than a refutation. *(Corrected 2026-11-18: the
   example said 260,000 s. The threshold campaign ran 150,000 s; only the `--derSeriesFile` run below
   ran 260,000 s.)*

**Answered, and the question dissolved.** The `--derSeriesFile` run (4 arms × 3 reps at
260,000 s) showed the `der_bin` curves **never** converge, which killed the run-length framing
and led to the `k_t…k_P` mechanism above. There is no crossover to find: the threshold's effect
is gated by `PERmax`, not by duration.

**Two mechanisms proposed for the residual duration dependence, both refuted.** The reported
penalty does shrink with run length (−0.199 pp at 65,000 s, −0.050 pp at 260,000 s) and that fact
still stands. The convergence-transient explanation died with the `der_bin` curves. The
FEC-window-coverage explanation was tested directly on 2026-09-15 by rerunning both thresholds at
`fecWindow = 32` instead of 128: the penalty is **−0.638 pp against −0.647 pp**, i.e. unchanged by a
fourfold reduction in window size. **No third explanation is offered here** — two have already been
proposed and refuted, each at the cost of a campaign, and the measured facts stand without one.

**What remains open on `t`:** nothing that changes a recommendation. The parameter is inert in
the no-FEC configuration, which article 2 (§VII since 2026-10-29) argues is the practically relevant one, and the FEC regime
is characterised at two durations and two window lengths.

---

## 9g. Energy, the fallback ratchet and the FLoRa verification campaign (2026-09-24 … 27)

Everything below is reproducible from the files named; dated history is in the changelog entries of
2026-09-24 … 2026-09-26.

### 9g.1 What was added (code, all default-off)

| where | what | switch |
|---|---|---|
| `scratch/adropt/adropt.cc` | per-device energy: total from `LoraRadioEnergyModel`, TX-only from `TxEnergyListener` (exact PHY TX intervals, same `LinearLoraTxCurrentModel`); summary columns `logical_sent, logical_recv, energy_all_eds_J, energy_tx_all_eds_J`, `_nodes.csv` columns `energyTotalJ, energyTxJ` | always on (consumes no RNG; 57/57 repeated runs bit-identical) |
| `scratch/adropt/adropt.cc` | per-device TP/DR change log with source (`cmd` = LinkAdrReq, `device` = LoRaWAN ADR backoff) | `--edConfigLogFile` / `ED_CONFIG_LOG=1` |
| `src/lorawan/model/adr-opt-component.{h,cc}` | fallback keeps current TP when power control is off (paper-faithful) | `FallbackKeepTxPower` / `--adrFallbackKeepTxPower` / `FALLBACK_KEEP_TP=1` |
| `run_dense1k_sweep.sh` | arm field 10 = `perMax`; arms `adropt_nbeta_pow`, the no-FEC chain, `*_pm0.03/0.05/0.10/0.25` | `ARMS_ONLY`, `DRY_RUN` |
| `run_holdout.sh` | arm `pow` (power, no guard) | `ARMS_ONLY`, `RUN_TAG`, `DRY_RUN` |
| FLoRa `examples/` | `adropt_holdout_pow.ini` (via `scripturi/ned_topology/gen_holdout_inis.sh`), `adropt_dense1k_nbeta_pow.ini`, `adropt_dense1k_nofec_{stock,eta2}.ini`, `adropt_dense1k_nofec_{eta2,nbeta}_pm0.25.ini`, `adropt_dense1k_eta{0.5,1,4,8,16}.ini` | one ini per arm → seeds 0..2 paired with the archive |

Analyzers: `lora_analysis/analyze_energy.py` (regression + attribution + PERmax), `lora_analysis/analyze_tp_ratchet.py`,
`lora_analysis/compare_campaigns.py`, FLoRa `flora_analysis/energy_from_sca.py` (reads `full_rerun_archive_clean`
+ `flora_2609`, refuses arms without exactly 3 reps, prints the guard identity test). Single source for every
number in the documents: **`articol_2/date_bilant.py`**; figures from it: `articol_2/build_fig_bilant.py`.

### 9g.2 Energy: method and the cost verdict

ns-3's linear PA model gives 4.9 mA at 2 dBm and 76 mA at 14 dBm (×15.5); FLoRa's table 24 and 44 mA (×1.8,
datasheet-like). ns-3 energy is therefore **recomputed with FLoRa's table**: exact for devices that kept one
power all run (≥ 92% in every dense arm), final-power approximation for the rest. Absolute levels differ ~7×
(FLoRa 14–25 J/ED, ns-3 1.6–6.4 J/ED), cause unverified → compare relative differences only.

Dense1k with FEC, ns-3 / FLoRa (Δ delivery pp, Δ energy): ADRopt vs standard −1.28 / −37.5% | −5.11 / −2.5%;
+margin +1.18 / +12.6% | +2.28 / +19.2%; +threshold +0.19 / +39.9% | +2.90 / +20.9%; +power +0.10 / 0% | −0.56 /
−6.6%; +guard 0 / 0 | 0 / 0. **Corrected vs standard: +0.19 pp at −1.5% energy (ns-3) despite +22.7% frames**;
FLoRa −0.49 pp at +31.2%. Frame counts are blind to TX power and reverse the verdict.

### 9g.3 The fallback ratchet (shared-code deviation)

When no config meets the target, ADRopt → (SF12, NbTrans max). The paper defines that at **constant power**;
our code (both sims: ns-3 `feasible.empty()` / `gws.empty()`, FLoRa `NetworkServerApp.cc` step 5) also set
**max TP**. With power control off, ADRopt reuses the current TP, so power never comes down again. ns-3 hold-out,
no FEC, margin+threshold: 73.3% of devices ended at 14 dBm (70% via the fallback, 30% via LoRaWAN device
backoff), 97% of TX energy. Fixed as the option `FallbackKeepTxPower` (default off, results reproducible):

| arm (ns-3) | old fallback | faithful | Δ |
|---|---|---|---|
| dense, margin, no FEC | 89.40% | 89.46% | +0.06 (noise), −10% energy |
| **hold-out, margin+threshold, no FEC** | 69.06% | **58.74%** | **−10.32 pp (21 σ)**, 64% of devices stuck at SF12/NbTrans 3 at 2 dBm |
| hold-out, margin+threshold, FEC | 80.79% | 79.63% | −1.16 (2.1 σ) |

**Corrected 2026-11-17** (`AUDIT_MODIFICARI.md` 1.3 point 7 and 1.4 A2). This paragraph used to say that FLoRa
has no device-side ADR backoff and that its fallback never raised a device to 14 dBm. Both claims are wrong in
general:
- FLoRa has a backoff (`SimpleLoRaApp`): ADRACKReq after 64 uplinks without a downlink, then SF + 1 after
  64 + 32, never TP. The constants are the same in FLoRa 1.3.2 and AFLoRa (D8).
- Its ADRopt fallback also sets 14 dBm whenever `adrOptEnablePowerControl = true`, the NED default. It keeps the
  current power only with `false`, which every non-power FLoRa arm of the final campaign sets.

So the ratchet sits in the shared algorithm, and each port has its own switch: ns-3 `FallbackKeepTxPower`,
FLoRa `adrOptEnablePowerControl`. The FLoRa code was left unchanged. Documents now use the faithful fallback for
ns-3 arms without power control. Lesson: agreement between simulators cannot see a bug in
code written for both — the energy measurement found it.

### 9g.4 The guard is inert whenever t < r·PERmax

The guard can block a TP reduction only at (SF7, NbTrans = 1) and only if `PER ≥ r·PERmax`; the threshold forbids
NbTrans = 1 as soon as `PER > t`. With FEC, `t = 0.05 < 0.3·0.3 = 0.09`, so the guard's region lies inside the
threshold's. Predicted before running, confirmed **bit-identical** (delivery, frames, per-device configs; FLoRa:
delivery and energy): ns-3 `adropt_nbeta_pow ≡ adropt_all`, hold-out `pow ≡ all` (FEC); FLoRa the same two pairs.
Without FEC (`r·PERmax = 0.003 < t`) the guard is live but its effect is noise (+0.03 / +0.21 pp). Without the
threshold (η = 0) the guard helps in both: power alone −1.38 / −1.50 pp, guard +1.93 / +3.39 pp.

### 9g.5 The FLoRa verification campaign (`rezultate/flora/flora_2609/`)

| group | arms | runs | wall time |
|---|---|---|---|
| `putere_garda` | hold-out `pow` ×2 FEC modes; dense `nbeta_pow` | 9 | 6 h (1 job, to leave RAM free) |
| `fara_codare` | dense no-FEC `stock`, `eta2` | 6 | 5.6 h |
| `permax` | dense no-FEC, PERmax 0.25, `eta2` / `nbeta` | 6 | 3.4 h |
| `eta_codare` | dense FEC, η ∈ {0.5, 1, 4, 8, 16} | 15 | 8.0 h |

Driver: `~/dev/scripturi/istoric/flora_2609/noapte.sh`, in the set folder until 2026-10-14 (waits for the previous batch, analysis after each group into
`flora_2609/analiza_*.txt`, resumable, incomplete groups go to `flora_2609_incomplet/`). FLoRa binary unchanged
since 2026-07-16, so arms are directly comparable with `full_rerun_archive_clean`. Measured FLoRa costs:
dense FEC ~1.3–1.9 h per run, dense no-FEC ~2.8 h per run (3 parallel), hold-out ~10–20 min; ~1.6 GB RAM per
1000-ED run.

**The scorecard (delivery pp, ns-3 / FLoRa):**

| effect | ns-3 | FLoRa | belongs to |
|---|---|---|---|
| ADRopt vs standard, no FEC | +7.51 | +8.77 | algorithm |
| margin η = 2, FEC | +1.18 | +2.28 | algorithm |
| threshold t = 0.05, FEC | +0.19 | +2.90 | algorithm |
| threshold at PERmax 0.01 / 0.25 (window closed / `{2..6}`) | +0.14 / +5.05 | −0.13 / +3.16 | algorithm |
| guard with threshold active | identical | identical | algorithm |
| guard without threshold (η = 0) | +1.93 | +3.39 | algorithm |
| margin η = 2, **no FEC** | +2.27 | **−1.88** | simulator |
| η curve over [0.5, 16], FEC | flat | rising (+5.50 at 16) | simulator |
| power control, hold-out, FEC | −1.95 | +7.74 | simulator (likely device backoff) |
| corrected vs standard, dense, FEC | +0.19 | −0.49 | simulator (FLoRa downlink) |

**Superseded; corrected 2026-11-18.** This is the scorecard of the initial campaigns as of 2026-09-27:
initial cadence, the FLoRa decoder limited to 32 sources, and FLoRa hold-out runs without NbTrans
repetitions. The current one is article 2's Table III: the final campaign, where 15 effects reproduce
and 7 do not (`ARTICOL_2_HANDOFF.md` §4, `cifre.py`). Three rows changed verdict:
- **power control, hold-out, FEC:** the FLoRa +7.74 came from the runs without repetitions. The
  2026-09-28 rerun gave −1.95 / +1.63. In the final campaign (paper power rule, after margin + threshold)
  it is +1.21 / −1.68, not significant in either. The device-backoff explanation was never verified.
- **η curve with FEC:** in the final campaign (500 EDs) it rises in both, +1.62 / +0.41 pp at η = 32
  (§9e C).
- **corrected vs standard, dense, FEC:** final campaign −0.46 / +0.30 pp (98.12 vs 98.58 %; 99.71 vs
  99.41 %), opposite signs and both small. The FLoRa −0.49 here came mostly from the decoder bug, not
  from the downlink (§7 caveat 6).

The margin without FEC still does not reproduce in the dense cell (final campaign, η = 8: +3.02 / +0.23
pp).

ns-3 PERmax sweep (faithful fallback): threshold effect +0.14 / +0.20 / +0.35 / +1.36 / +5.05 pp at PERmax
0.01 / 0.03 / 0.05 / 0.10 / 0.25 — monotone in the window width, as `[k_t, k_P)` predicts.

### 9g.6 Reproduce

```bash
# ns-3 energy + PERmax (dense1k) and hold-out, as run 2026-09-24
cd ~/dev/ns3/ns-3-dev && NUM_JOBS=12 RUN_TAG=energie ARMS_ONLY='…see changelog 2026-09-24…' bash scratch/adropt/run_dense1k_sweep.sh
python3 lora_analysis/analyze_energy.py --dense results/run_dense1k_energie_20260924_205132 --holdout results/run_holdout_20260924_225801
# faithful fallback A/B
python3 lora_analysis/compare_campaigns.py --a results/run_holdout_20260924_225801 --b results/run_holdout_plasa_20260925_161345
python3 lora_analysis/analyze_tp_ratchet.py results/run_holdout_edcfg_20260925_001045
# FLoRa energy + verification (no new runs needed to read it)
cd ~/dev/omnet/flora/simulations && python3 -m flora_analysis.energy_from_sca
# every number in the documents
cd ~/dev/articol_2 && python3 date_bilant.py
```

---

## 10. Proposed further ADRopt improvements (roadmap, NOT implemented)

Evidence-ranked; each has an existing testbed. Discovery context: the shadowing
undershoot was FOUND on the channel-effects grid (`both` @ d=4000, ns-3
extraction 0.87 < target) and CONFIRMED on the frozen spread topology (1 GW
91–93%, ADR-TTN beating ADRopt) — see §8/§9.

1. **Downlink-budget awareness (highest impact).** ADRopt assumes its config
   command arrives; under congestion it doesn't (FLoRa: EDs locked at initial
   SF12 — and this is what caps FLoRa at ~89% AFTER the §9 margin fix; real
   gateways genuinely have downlink duty-cycle limits). Ideas: NS-side command
   **prioritization** (largest-predicted-gain EDs first, e.g. stuck-at-SF12),
   retry/rate-limit of re-issues, ED-side safe fallback (probe one SF down if
   no downlink over N uplinks). Testbeds: `~/dev/scripturi/downlink_starvation/` repro +
   the spread scenario; metrics: `GW_droppedDC`, extraction at nED=200.
2. **Contention awareness.** ADRopt's PER conflates collision loss with link
   loss → under load it escalates NbTrans/SF → more airtime → more collisions
   (positive feedback; nED=200 long-distance collapse ~65–85% in BOTH sims).
   The NS sees all traffic: estimate per-SF offered load, subtract expected
   collision probability from PER before selection; cap NbTrans under high
   load. Natural refinement of the §9 controller: integrate only LINK loss
   into the margin.
3. **Network-level SF diversification.** Identical EDs get identical configs →
   all contend in one quasi-orthogonal SF; spread co-located EDs across
   feasible SFs/channels (individual-optimal ≠ network-optimal). Clean test:
   co-located neddist scenario at nED=200.
4. **FEC redundancy co-optimization.** Redundancy is fixed at 2 and every
   extraction collapse happens at its ~50% recovery cliff; near the cliff +1
   redundancy is often cheaper in ToA than +1 SF. Search (SF, NbTrans,
   redundancy) jointly.
5. **Smaller:** proportional term on the adaptive margin (faster convergence);
   FLoRa +1.5 dB multi-GW order-statistic bias (N-aware correction of
   `snrApproxMax`); re-enable TX-power control only WITH closed-loop
   protection (the historic ADR-TTN censoring-driven power runaway, §11b-era
   finding, is the same open-loop disease §9 fixed for SF).

**Recommended next: #1** — it blocks the cross-sim confirmation of the ~99%
result, is physically real, and its scenario + metrics already exist.

**Motivation (measured):** stock ADRopt violates its own raw-PER contract (PERmax=0.3 with FEC) as channel variance grows beyond its model. ns-3, d=4000, raw PLR: none 0.087 ✓ → ray 0.393 → shadow 0.424 → **both 0.559 (97% of rows over target)** → past the redundancy-2 FEC ~50% recovery cliff → extraction 0.87 (flat in nED ⇒ link-model failure, not contention). Diagnostic: `~/dev/ns3/ns-3-dev/lora_analysis/diag_undershoot.py`.

**Root cause (code):** two Rayleigh-only assumptions in `src/lorawan/model/adr-opt-component.cc` — (1) `ComputeSnrApproxMax` (~line 476) corrects the max-of-20 SNR window using the **Exp(1) order statistic**; with extra shadowing variance the observed max overshoots more than the correction assumes → snrHat biased high; (2) the FER model (~line 510) `FER = 1 − exp(−10^((floor−snrHat)/10))` is the **pure-Rayleigh closed form**; the Rayleigh×log-normal composite has a heavier low tail. Both biases are optimistic and compound. (FLoRa's ADRopt shares the same structure.)

**Design:** self-calibrating variance margin. ADRopt already holds 20 per-frame SNRs — use their spread: observed std `s`; pure Rayleigh implies std(10·log10 Exp(1)) ≈ **5.57 dB**; `σ_extra = sqrt(max(0, s² − 5.57²))`; subtract `k·σ_extra` (k≈1.3, tunable) from snrHat before the SF×NbTrans search. No new radio knobs; **zero effect on a pure-Rayleigh channel** (σ_extra≈0 ⇒ paper replication untouched). Implement identically in both sims (~15 lines each).

**A/B testbed & success criteria:** the frozen spread topology (`both` channel, 1 GW): extraction ≥ 0.99 (from ~0.92 ns-3 / ~0.87 FLoRa) while remaining cheaper in ToA than ADR-TTN; regression: unchanged paper SNR-sweep thresholds (§8 headline table).

---

## 11. Deliverables (documents) — 2026-08-24

*(Corrected 2026-11-18. The table below was a snapshot of 2026-08-24 and is now brought up to date;
for article 2 and its deck the current source is `ARTICOL_2_HANDOFF.md` §1–2. This paragraph used to
say that the presentation had no builder and was edited by hand.)*

All of them are generated by scripts, the presentation included (`build_prez_ro.js`, then
`build_prez_en.py`), so they can be rebuilt after any data change. Rebuild = run the builder; do not
hand-edit the .docx / .pptx files, because the next rebuild overwrites them. The user regenerates them
(commands in `ARTICOL_2_HANDOFF.md` §2).

| Document | Fisier | Builder | Continut |
|---|---|---|---|
| Articol 2 (RO, IEEE) | **articol_2/**Articol2_ADRopt_IEEE_RO.docx | **articol_2/**build_article2_ieee.py | 13 pagini, 12.084 de cuvinte, 12 figuri, 3 tabele, 30 de referințe (surse Word); refăcut de utilizator pe 2026-11-16 |
| Articol 2 (EN, IEEE) | **articol_2/**Articol2_ADRopt_IEEE_EN.docx | **articol_2/**build_article2_ieee_en.py | 13 pagini, 12.340 de cuvinte, aceeași structură |
| Abstract SIITME 2026 (EN) | **articol_2/**I_O_Puiu_Abstract_SIITME2026_EN.docx | **articol_2/**build_siitme_abstract.py | 2 pagini, 2 figuri; refăcut pe 2026-11-16; nu e stabilit dacă se mai folosește |
| Raport tehnic (RO, UTCN) | **documente/**RAPORT_ADRopt_UTCN.docx | **documente/**build_raport_utcn.py | ~90 de pagini; subcapitolul 6.12 nou din 2026-10-24; refăcut pe 2026-11-17, cu corecturile auditului |
| Catalog scenarii | **documente/**SCENARIOS_CATALOG.md | manual + SCENARIOS_CATALOG_figs/ | toate scenariile: scop / de ce / rezultat / figura. **§14 adăugat 2026-09-04** (campania pe prag; catalogul scrie 114 rulări, pe disc sunt 123, la 150.000 s) |
| Derivarea corecțiilor (RO) | **documente/**Derivarea_corectiilor_ADRopt.docx | **documente/**build_derivare.js (`npm i docx`) | 17 pagini: notație, derivări pas cu pas, exemple numerice, **auditul cod↔matematică**; versiunea din august, cu nota din 2026-10-24 (valorile FLoRa cu codare sunt din campaniile inițiale); refăcută pe 2026-11-17 |
| Prezentare susținere (RO) | **articol_2/prezentare/**Prezentare_ADRopt_RO.pptx | **articol_2/prezentare/**build_prez_ro.js (pptxgenjs) | 21 de slide-uri + note de prezentator, 16:9; la zi din 2026-10-24 |
| Prezentare susținere (EN) | **articol_2/prezentare/**Prezentare_ADRopt_EN.pptx | **articol_2/prezentare/**build_prez_en.py | 21 de slide-uri, derivată din cea RO prin dicționarul `TR`, cu figurile EN găsite după SHA-256; raportul de fragmente netraduse trebuie să fie 0 |

**Ediții în engleză (2026-09-12).** Articolul și prezentarea au acum variante EN, ambele
**generate**, nu întreținute manual în paralel:

- `articol_2/build_article2_ieee_en.py` — duplicat al builder-ului RO, aceeași structură (108
  paragrafe, 11 figuri, aceeași numerotare de ecuații), doar proza diferă. Cele două trebuie
  ținute în pas: o schimbare de argument într-unul aparține și celuilalt.
- `build_prez_en.py` — **derivă** deck-ul EN din cel RO, înlocuind conținutul fiecărui `<a:t>`
  după un dicționar. Deck-ul RO rămâne sursa editată manual; EN se regenerează dintr-o comandă,
  deci nu pot diverge. Scriptul raportează orice fragment rămas netradus, iar `SKIP` listează ce
  e identic în ambele limbi (cifre, nume de produs, simboluri) — dacă raportul nu e gol, ceva a
  fost ratat.

**Figurile au două seturi, ambele în `articol_2/` (mutate 2026-09-13).** Aceleași nume de fișier
în două directoare, deci un document schimbă limba doar arătând spre alt director:

| director | limbă | folosit de |
|---|---|---|
| `articol_2/figuri/` | RO | articolul RO, raportul UTCN, prezentarea RO |
| `articol_2/figuri_en/` | EN | articolul EN, abstractul SIITME, prezentarea EN |

Se numeau `ARTICLE_A_figs` / `ARTICLE_A_figs_en` — nume moștenit de când articolul 2 se chema
„Article A". Sunt figurile articolului 2, deci stau cu el. **Raportul UTCN citește din
`articol_2/figuri/`**, adică peste granița de folder: e o dependență reală și declarată, nu o
scăpare — raportul refolosește figurile articolului.

Regenerare: **`articol_2/build_figs_all.sh`** rulează ambele seturi și verifică acoperirea;
`articol_2/build.sh` face figurile și apoi documentele (`SKIP_FIGS=1` sare peste figuri).
Perechile de generatoare — `build_figures_ro.py` / `build_figures_en.py`,
`build_fig_threshold.py` / `build_fig_threshold_en.py`, `gen_fig3.py` / `gen_fig3_en.py`, toate
acum în `articol_2/` — trebuie ținute în pas: o schimbare de sursă de date sau de aranjare
într-unul aparține și celuilalt. Doar etichetele și separatorul zecimal diferă.

`build_prez_en.py` schimbă și imaginile din deck, nu doar textul: fiecare imagine încorporată e
identică la nivel de octeți cu un fișier din setul RO, deci e găsită după amprentă SHA-256 și
înlocuită cu omonimul din setul EN. O imagine care încetează să se potrivească (redimensionată
sau recomprimată la inserare) e **raportată**, nu lăsată tacit în română.

**`fig8_downlink_starvation.png` are generator din 2026-10-05:** `articol_2/build_fig_bilant.py`, rulat
de `build_figs_all.sh` (`both`), în română și în engleză. În articol e acum Fig. 12. Corectat
2026-11-18; aici scria că figura nu are generator și că setul EN poartă originalul românesc.

`figR1_paper_repro.png` și `figR2_sf_distribution.png` există numai în RO, corect: sunt folosite
exclusiv de raportul UTCN, care nu are ediție engleză.

⚠️ **Nu repachetați un .pptx cu `ZipFile.CreateFromDirectory` de pe Windows.** Scrie separatorul
de cale al sistemului, iar pachetul rezultat are backslash în numele intrărilor — OOXML cere
slash. PowerPoint tolerează, dar `unzip` avertizează și `zipfile.extractall()` din Python creează
fișiere cu backslash în nume în loc de arbore, deci orice unealtă ulterioară se rupe. Deck-ul RO
a fost afectat între 2026-09-03 și 2026-09-12 și a fost reparat; `build_prez_en.py` scrie corect,
cu `[Content_Types].xml` prima intrare.

**Unde stau fișierele (reorganizat 2026-09-12).** Articolul 2 e izolat în `articol_2/`, ca să nu se
amestece cu articolul 1:

```
~/dev/articol_2/
    build_article2_ieee.py        build.sh regenerează ambele
    build_siitme_abstract.py
    Articol2_ADRopt_IEEE_RO.docx
    I_O_Puiu_Abstract_SIITME2026_EN.docx
    _vechi/   build_article2_ro.py, Articol2_…_cross-simulator….docx,
              ARTICLE_A.md, ADROPT_ARTICLE.md   (înlocuite, păstrate ca referință)
```

Două dependențe ies din folder și **trebuie să rămână așa**:

- **Figurile** stau în `articol_2/figuri/` și `articol_2/figuri_en/`, alături de generatoarele
  lor (mutate acolo 2026-09-13, vezi mai jos). Raportul UTCN le citește peste granița de folder.
- **Stilurile IEEE** sunt moștenite din fișierul articolului 1, de pe
  `/mnt/d/10_Work/School/Doctorat/anul_3/articol_1/` — calea aceea trebuie să fie accesibilă la
  build, altfel `Document(BASE)` eșuează.

**Fișiere care NU mai sunt livrabile** (revizuit 2026-09-13): `build_raport.py` — înlocuit de
`build_raport_utcn.py`, mutat în `_vechi/` din rădăcină — plus tot ce e în `articol_2/_vechi/`,
`articol_1/_vechi/` și `articol_2/prezentare/_vechi/`.

**Două corecturi față de ce scria aici până acum.** `prez/build_prez.js` **era** builderul
prezentării RO, nu un fișier mort: scrie `Prezentare_ADRopt_RO.pptx` prin pptxgenjs. Arăta rupt
fiindcă `const FIG` încă indica `ARTICLE_A_figs`, folder dispărut la redenumire. E acum
`articol_2/prezentare/build_prez_ro.js`, cu calea corectată. Iar `build_article1_*` și
`article1_rev1_figs/` **nu mai sunt în rădăcină** — au trecut în `articol_1/`, cu figurile
redenumite `figuri/` și `figuri_en/` ca la articolul 2.

**Editing the deck.** *(Corrected 2026-11-18: today the RO deck is changed in `build_prez_ro.js` and
regenerated, and the EN deck is derived from it by `build_prez_en.py`, with new entries in `TR` for
changed text; `ARTICOL_2_HANDOFF.md` §7. The hand-editing recipe below is kept for the record.)*
python-pptx, always against a `.pptx.bak` copy: clone an existing shape and
overwrite `run.text` rather than `text_frame.text` (which flattens the paragraph to one unstyled
run), and give the clone a fresh `cNvPr/@id`. Saving re-zips the package — expect ~949 KB → ~619 KB
with `ppt/media/` byte-identical; that is compression, not loss. There is no LibreOffice in this
WSL, so render for QA through PowerPoint COM from PowerShell (`SaveAs(path, 32)`) and `pdftoppm`.
Note text lives as literal `\n` inside a single `<a:t>`, so edit that element directly — the
python-pptx text setter rewrites the breaks as `<a:br/>`. The deck is mirrored to
`D:\10_Work\School\Doctorat\anul_3\articol_2\`; sync after every change.

**Layout inheritance (important).** The article and the abstract are built **on top of an existing
.docx** — `Document(template)`, body stripped, styles kept — not styled by hand:

- article 2 -> article 1's own file, inheriting the Author / Abstract / Keywords / Body Text /
  Caption styles and its 1-column-title + 2-column-body IEEE section structure;
- SIITME abstract -> the official template, inheriting Title1 / Authors / Stilus2 / normal text /
  Heading 1 / Stilus1 / figure caption / references.

The UTCN report is styled explicitly from the writing guide (FL-ghid-redactare-licenta-disertatie.pdf):
Times New Roman; margins L2.5 / R2 / T2 / B2; chapter titles 16 bold centred with Roman numerals;
subchapters 14 bold italic with arabic numbering (X.Y.); body 12 justified, first-line indent 1 cm,
line spacing 1.5; **figure captions below**, **table captions above**, both 11 pt centred and
numbered per chapter; bibliography 11 pt; page number centred in the footer. Structure follows §1 of
the guide: title page -> Cuprins -> Argument (unnumbered) -> chapters -> Concluzii (unnumbered) ->
Bibliografie.

**Figure sets.**

- `articol_2/figuri/` — article and report figures: Romanian labels, and **both simulators in every
  figure** where the metric is comparable across them. Rebuild with build_figures_ro.py and
  build_extra_figs.py.
- `SCENARIOS_CATALOG_figs/` — 18 png, one or two per scenario, for the catalog.
- `paper_figs/` — pages rendered from the ADRopt PDF with pdftoppm, used for the side-by-side
  "original paper vs our reproduction" comparison.

⚠️ **Two rules that must not be broken when editing these documents.**

1. **The energy figure is ns-3 only, deliberately.** FLoRa counts frames at application level and
   does not see retransmissions, so frame counts are not comparable across simulators. Do not
   "fix" this by adding a FLoRa series.
2. **The energy result is a trade-off, not Pareto dominance.** Adaptive margin = 99.43% at 232.8k
   frames vs ADR-TTN 99.54% at 280.0k: *lower* delivery (−0.11 pp) for 17% fewer frames. An earlier
   draft called it dominance; that was wrong and was corrected throughout the article, the report
   and the figure annotation.

**Related-work item to keep citing.** de Jesus, Souza, Montez, Hoeller, "LoRaWAN Adaptive Data Rate
With Flexible Link Margin", IEEE Internet of Things Journal 8(7):6053–6061, 2021 — the nearest prior
art to fix (A). It also selects the link margin at runtime, but driven by *application requirements*;
ours closes the loop on *measured PER* to correct a model bias. The article carries a sentence making
this distinction explicit; keep it, because it pre-empts the most likely reviewer objection.

### 11b. Article 1 — SIITME 2026, paper ID 54 (rev1, 2026-08-24)

Separate from the four documents above: article 1 is the **pre-validation protocol** paper
(BASE / COLLISION / CAPTURE), the declared parent of this whole campaign. It was accepted with
**10 required modifications + 3 recommendations** and revised on 2026-08-24. Unlike the article-2
family it is **not** generated from scratch — the builders edit a **copy of the accepted .docx**,
so the reviewers' own formatting, styles and bibliography survive. **Published** in IEEE Xplore on 2026-12-03
(document 11811431; *2026 IEEE 32nd International Symposium for Design and Technology in Electronic Packaging
(SIITME)*, Târgoviște, 28–31 Oct. 2026, pp. 43–50, DOI 10.1109/SIITME71923.2026.11811431); since 2026-12-04 that
full reference is used in article 2 ([7]), the UTCN report, the article-2 SIITME abstract and article 3.

| Document | Fișier | Builder |
|---|---|---|
| Articol 1 rev1 (RO, IEEE) | `Pre-validare deterministă între simulatoare … - rev1.docx` | `build_article1_ro_rev1.py` |
| Articol 1 camera-ready (EN, IEEE), versiunea trimisă | `Deterministic Cross-Simulator Pre-Validation for LoRaWAN ADR Benchmarking.docx` / `.pdf` | `build_article1_en.py` (pornește de la ieșirea RO). Corectat 2026-11-18: rândul lipsea. .docx-ul a fost editat de mână pe 2026-10-14 (ortografie americană, mulțumirile UTCN), deci generatorul e în urma lui |
| Abstract SIITME rev1 (EN) | `I_O_Puiu_Abstract_SIITME2026_EN_rev1.docx` | `build_article1_abstract_rev1.py` |
| Figuri articol (coloană) | `articol_1/figuri_rev1/` (+ `figuri_rev1/analizor/`) | `build_article1_ro_figs.py` |
| Figuri abstract (lățime) | `~/dev/articol_1/figuri/` | `articol_1/build_article1_rev1_figs.py` |

**Title changed** (required modification 7, at the reviewers' invitation):
*Pre-validare deterministă între simulatoare pentru benchmarking-ul ADR în rețele LoRaWAN* /
EN *Deterministic Cross-Simulator Pre-Validation for LoRaWAN ADR Benchmarking*. Paper ID and
authors unchanged. **The organisers still need to be told.** Size: 7 → 11 pages (12 tables,
8 figures); the EN abstract 2 → 3 pages, since ten substantive additions do not fit in two.
*(Corrected 2026-11-18: those were the sizes on 2026-08-24. The camera-ready is the English version,
8 pages, the conference limit, with 27 references; the RO rev1 PDF has 9 pages (`pdfinfo`,
2026-11-18). This document does not record whether the organisers were told about the new title.)*

**Two errors in the *accepted* text were found while documenting the parameters** — both now
corrected, and both worth remembering because they are the kind that survive review:

1. Payload was stated as **50 B**; both simulators actually send **15 B** (`base.cc:48`,
   `omnetpp-scenario-base.ini` `dataSize = 15B`). The `payload_bytes: 50` in
   `simulation_config.json` is a **config-extractor default**, not a simulation value — never
   quote that field without checking the scenario source.
2. The sensitivity table's column labelled "ns-3 original **(SX1272)**" is in fact the **SX1301
   concentrator** table {−130, −132.5, −135, −137.5, −140, −142.5}. The mislabel hid the actual
   finding: the pre-alignment BASE mismatch was a **device-class** mismatch (concentrator vs
   transceiver), not a disagreement about physics.

**Verification tooling (`~/dev/scripturi/tools/`) — reusable on article 2.** These were built for article 1
but none of them is article-1-specific in principle:

- **`audit_article_figs.py`** — 13 provenance checks over every quantity plotted. Two findings
  carry beyond this paper: (a) **ΔRSSI is computed from the path-loss formula, never measured**
  in any of the four loaders (`collision_loader.py:390`, `capture_loader.py:357` + FLoRa mirrors).
  It is exact here only because the scenarios are deterministic — checked against ns-3's recorded
  RSSI on the 1,206 BASE cells that decoded at least one frame: **max deviation 0.0005 dB**, which
  is just the three-decimal rounding in the output files. **Under fading it would have to be read
  from traces.** (b) No raw row in BASE/COLLISION/CAPTURE has `received > sent`, so the loaders'
  `received≤sent` capping never fires on these datasets (see §7 caveat 1 — it *does* mask the
  collision-ADRopt counter anomaly elsewhere).
- **`paper1_numbers.py`** — regenerates every quantitative claim in the paper from the datasets,
  and self-validates its closed-form BASE model against both measured datasets (2028/2028 cells,
  zero mismatches) before any derived number is trusted.
- **`fix_bibliography.py`** / **`ref_report.py`** — rewrite `customXml/item1.xml` in the .docx and
  emit the verified reference list. **Every DOI was resolved through CrossRef and title-matched.**
  Five real errors: four DOIs pointed at **entirely different papers** and one did not exist —
  all four had been inferred from the conference DOI pattern, and **all four resolved over HTTP**,
  so a link-checker would have passed them. Title-matching is the only check that catches this.
  Also fixed: [7] had five authors where the paper has three, [9] had malformed author XML, [11]
  had no journal name, [20] had a date range in the Year field. **Note:** Word's IEEE style
  (`IEEE2006OfficeOnline.xsl`) prints neither DOI nor URL for journal/conference entries — tested
  and confirmed — which is why the verified list is a separate markdown file.
- **`python3 -m lora_analysis phy_rezultate`** (formerly `tools/compare_outcome_figs.py`) / **`scripturi/tools/compose_analyzer_figs.py`** — build paper figures by calling
  the analyzers' own plotting functions inside `paper_style()` (§6), stacking ns-3 above FLoRa.
  **Do this rather than writing a parallel figure script**; six of the paper's eight figures are
  analyzer output.

⚠️ **Word downsamples images to 200 ppi + JPEG on PDF export.** `OptimizeFor := print` does not
help and no COM property overrides it. Before the final export, set *File → Options → Advanced →
Image Size and Quality* → **"Do not compress images in file"** + **High fidelity**, by hand.

**Where the code changes are documented.** Report §4 presents each of the three corrections as
problem -> formula that causes it -> measured consequence -> fix -> its formula -> **code in both
simulators** (file + line numbers). Report §6.7 lists every change made to **only one** simulator:
FLoRa's true-SNR calibration (the only one-sided change that affects algorithm decisions) and ns-3's
four instrumentation changes (multi-GW segfault guard, LinkAdrReqReceived trace, logical DER dedup,
CSV columns).
