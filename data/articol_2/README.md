# Data behind article 2: ADRopt in ns-3 and FLoRa

Per-run results behind every figure and table of the article *Structural Limitations of the ADRopt Algorithm and
Their Corrections, Tested in Two Independent LoRaWAN Simulators*. They were exported on 2026-12-03 by
`tools/articol_2/exporta_date.py` from the raw simulator outputs (ns-3 summary CSV files and FLoRa `.sca` scalar
files). The raw outputs are not in this repository; they are available from the authors on request. The code that
produced them is in this repository; `VERSIONS.md` gives the simulator versions.

The data are the final campaign as the article reads it, with two overlays that the article declares:
the FLoRa runs with inter-packet coding come from the reruns with the corrected FEC decoder (window 128 instead
of 32), and on the verification topology the ns-3 coded arms without power control come from the rerun with the
faithful fallback (the device keeps its current power, as in FLoRa and in the original paper).

## Files

| file | rows | content | in the article |
|---|---:|---|---|
| `runs.csv` | 306 | per-run results of the final campaign, P1 / P2 / RW / HO, both simulators | Figs. 4-10; Tables I-III |
| `snr_threshold_curves.csv` | 928 | delivery against SNR, single ED, 1/2/4/8 GWs | Fig. 2 |
| `snr_thresholds.csv` | 32 | SNR threshold (delivery >= 0.99) and the original paper's | Fig. 2; Table I |
| `snr_no_coding.csv` | 4 | threshold and error without coding | Table I |
| `ned4km_runs.csv` | 60 | one GW at 4 km, 1-200 EDs | Fig. 3 |
| `downlink_starvation.csv` | 36 | downlink starvation, 500 m, 1/50/200 EDs | Fig. 11 |
| `threshold_campaign_ns3.csv` | 54 | retransmission-threshold campaign, ns-3 | Section VII.A |
| `phy_validation.csv` | 3 | physical-layer agreement (article 1) | Fig. 1 |

`SHA256SUMS` holds the checksum of every CSV file.

## runs.csv

One row per run (one repetition of one arm in one simulator). Steps between arms, their significance z (the
difference of the means in standard errors, as in the article) and the two-simulator verdicts of Tables II and III
are computed from these rows with `lora_analysis/stats.py` (`step`, `sigma` for z, `verdict`).

Scenarios:

- `P1`: dense cell, 500 EDs, one GW; the adaptive margin eta = 0 / 2 / 8 / 16 / 32, with and without coding.
- `P2`: dense cell, 1000 EDs, one GW; the standard algorithm, ADRopt and each correction, with and without coding.
- `RW`: fleet joining, 1000 EDs starting at SF12 / 14 dBm without coding, 1, 2 or 4 GWs (`_gw<g>`).
- `HO`: verification topology, 500 EDs over twice the radius; arms end in `_fectrue` / `_fecfalse` (coding on/off).

Arms. In P1 and P2:
- `adrttn` is the standard algorithm;
- `adropt` is ADRopt with the 1 % duty-cycle budget enforced inside its search;
- `_eta<n>` adds the adaptive margin eta = n dB;
- `_t0.05` adds the retransmission threshold t = 0.05;
- `_pow` uses the original paper's power rule;
- `_powguard` (and `_powguard_r0.3`) adds the power guard r = 0.3;
- `_pm0.25` relaxes the error target PER_max to 0.25;
- `_nofec` means without inter-packet coding.

In RW, `rw_<arm>_gw<g>` with arm `adrttn` (standard), `stock` (ADRopt with the budget) or `eta8_t0.05` (with
margin and threshold).

In HO:
- `stock` is ADRopt without the budget and `_dc` adds the budget;
- `eta8`, `eta8_t0.05`, `_pow_dc` and `_powguard_dc` are as above;
- `adrttn` is the standard algorithm.

Columns:

| column | meaning |
|---|---|
| `scenario`, `simulator`, `arm`, `rep` | the run (simulator `ns3` or `flora`; `rep` = repetition, its seed) |
| `source` | the raw file, relative to the results folder of the authors' working tree |
| `n_ed`, `n_gw` | end devices and gateways |
| `delivery_pct` | application packets delivered to the network server, % of those sent; after decoding when coding is on (ns-3 `der_extr`; FLoRa `LoRa_NS_DER_after_FEC_gf256`, or `LoRa_NS_DER` without coding) |
| `frames` | physical frames sent by all EDs, repetitions included (ns-3: sum of `sentPackets` per ED; FLoRa: sum of the MAC `numSent`) |
| `nbtrans_mean`, `sf_mean`, `tp_mean_dbm` | final NbTrans, SF and transmit power, averaged over the EDs |
| `ed_at_14dbm_pct` | EDs that end at 14 dBm or more, % |
| `adr_commands_mean` | ADR commands received per ED |
| `energy_j_per_ed` | energy per ED (J). ns-3: its energy model with the transmit current of FLoRa's table; FLoRa: `totalEnergyConsumed` |
| `energy_exact` | `true` if the energy follows each transmission's power (ns-3: `energyTxFloraJ` in the run, or, in P2, the exact-energy rerun of the same seed, which reproduces the delivery bit for bit); `false` (older ns-3 runs) if it was converted from each ED's final power, exact only when the power did not change during the run |
| `ns3_energy_native_j_per_ed` | ns-3 only: energy per ED with ns-3's own transmit currents |
| `ns3_mac_sent` | ns-3 only: MAC frames as counted by ns-3; counts at most two transmissions per packet, so `frames` is the physical count |
| `ns3_adr_type`, `ns3_fec`, `ns3_permax`, `ns3_history_range`, `ns3_sim_time_s` | ns-3 only: the run's parameters |
| `ns3_gw_*_pct` | ns-3 only: outcome of every uplink reception at the GWs (received, interfered, no free receive path, under sensitivity, lost because the GW was transmitting), % of all |
| `flora_gw_collisions_pct`, `flora_gw_below_sens_pct`, `flora_gw_rx_ok_pct` | FLoRa only: GW collisions, receptions below sensitivity and correct receptions, % of the frames sent |
| `flora_gw_commands_sent`, `flora_gw_commands_dropped_dc` | FLoRa only: downlink commands forwarded by the GWs, and those dropped by the GW duty cycle |

## Other files

- `snr_threshold_curves.csv`: single ED, mean delivery (0..1) against SNR for ADRopt (`adropt`) and the standard
  algorithm (`adrttn`), 1/2/4/8 GWs. Campaign `ue` is the final one (1 % duty cycle, ADRopt with the budget);
  `ref` is the same cadence without them.
- `snr_thresholds.csv`: from these curves, the first SNR at which the mean delivery reaches 0.99. Next to it, the
  original paper's thresholds for ADRopt.
- `snr_no_coding.csv`: the same threshold without coding, with the mean error at SNR >= 0 dB.
- `ned4km_runs.csv`: one GW at 4 km, 1 to 200 EDs, Rayleigh fading and shadowing, with coding. Delivery after
  decoding (%) and the loss before decoding (0..1), one row per run.
- `downlink_starvation.csv`: EDs at 500 m from one GW, 1 / 50 / 200 EDs and initial SF 7..12, ADRopt with coding.
  FLoRa also gives the dominant final SF and the downlink commands its GW dropped.
- `threshold_campaign_ns3.csv`: ns-3 only, 1000 EDs, R = 20, the retransmission threshold k (`p_hat` = k / (R + k)),
  per repetition, behind the longer threshold campaign cited in Section VII.A (means over repetitions; the price
  per extra delivered packet is computed with 250,000 source packets). Its frames are ns-3's `mac_sent`.
- `phy_validation.csv`: from article 1, the configurations in which ns-3 and FLoRa agree at the physical layer.
