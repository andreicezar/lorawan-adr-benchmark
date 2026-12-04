#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export the data behind article 2's figures and tables as CSV files, for publication with the code.

The final campaign is read exactly as the article reads it: ~/dev/articol_2/date_ue.py with the two overlays the
documents apply (date_fec128: the FLoRa runs with the corrected FEC decoder; date_plasa: on the verification
topology, the ns-3 coded arms rerun with the faithful fallback). Fig. 1 comes from article 1 and the 2026-08/09
retransmission-threshold campaign (ns-3 only; cited in Section VII.A, the article's Fig. 9 until 2026-12-03, when
the figure left the article) from its own figure script; their numbers are taken from the figure scripts' own
constants, parsed without running the scripts. Read-only on the results; writes only into OUT: the CSV files,
README.md and SHA256SUMS.

    python3 ~/dev/scripturi/tools/articol_2/exporta_date.py [OUT]    # default ~/dev/articol_2/trimitere/date
"""
import ast
import csv
import datetime
import hashlib
import os
import sys

A2 = "/home/andrei/dev/articol_2"
REZ = "/home/andrei/dev/rezultate"
sys.path.insert(0, A2)
sys.path.insert(0, "/home/andrei/dev/scripturi")
import date_ue as U  # noqa: E402
import date_fec128  # noqa: E402
import date_plasa  # noqa: E402
from lora_analysis import ns3 as N3  # noqa: E402

date_fec128.aplica()
date_plasa.aplica()

OUT = sys.argv[1] if len(sys.argv) > 1 else A2 + "/trimitere/date"
SIMS = ("ns3", "flora")
SCENARIOS = ("P1", "P2", "RW", "HO")
WRITTEN = []


# ------------------------------------------------------------------ writing
def fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return "" if v != v else repr(v)
    return str(v)


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow([fmt(x) for x in r])
    WRITTEN.append((name, len(rows)))
    print("  %-30s %6d rows" % (name, len(rows)))


def literals(path, names):
    """Module-level literal assignments of a script, without running it (also `a, b = [..], [..]`)."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = {}
    for node in tree.body:                      # the first literal assignment of each name wins
        if not isinstance(node, ast.Assign):
            continue
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            continue
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id in names:
                out.setdefault(t.id, value)
            elif isinstance(t, ast.Tuple) and all(isinstance(e, ast.Name) for e in t.elts):
                for e, v in zip(t.elts, value):
                    if e.id in names:
                        out.setdefault(e.id, v)
    missing = set(names) - set(out)
    if missing:
        raise SystemExit("%s: missing %s" % (path, sorted(missing)))
    return out


# ------------------------------------------------------------------ runs.csv (P1, P2, RW, HO)
RUN_COLS = [  # (column, ns-3 key, FLoRa key)
    ("n_ed", "nDev", "nDev"), ("n_gw", "nGW", "nGW"), ("delivery_pct", "der", "der"), ("frames", "tx", "tx"),
    ("nbtrans_mean", "nb", "nb"), ("sf_mean", "sf", "sf"), ("tp_mean_dbm", "tp", "tp"),
    ("ed_at_14dbm_pct", "at14", "at14"), ("adr_commands_mean", "cmds", "cmds"),
    ("energy_j_per_ed", "e_fl", "e_ed"),
    ("ns3_energy_native_j_per_ed", "e_ns3", None), ("ns3_mac_sent", "mac_sent", None),
    ("ns3_adr_type", "adrType", None), ("ns3_fec", "fec", None), ("ns3_permax", "perMax", None),
    ("ns3_history_range", "R", None), ("ns3_sim_time_s", "simTime", None),
    ("ns3_gw_received_pct", "gw_received", None), ("ns3_gw_interfered_pct", "gw_interfered", None),
    ("ns3_gw_no_more_rx_pct", "gw_no_more_rx", None), ("ns3_gw_under_sens_pct", "gw_under_sens", None),
    ("ns3_gw_lost_tx_pct", "gw_lost_tx", None),
    ("flora_gw_collisions_pct", None, "coll"), ("flora_gw_below_sens_pct", None, "sens"),
    ("flora_gw_rx_ok_pct", None, "rxok"), ("flora_gw_commands_sent", None, "down"),
    ("flora_gw_commands_dropped_dc", None, "dropDC"),
]


def ns3_paths(scen):
    """{(arm, rep): summary path} as date_ue.reps() resolves them (whole arms from NS3_INLOCUIRI first)."""
    repl = {}
    for d in U.NS3_INLOCUIRI.get(scen, ()):
        for arm, rep, p in N3.summary_paths(d):
            repl[(arm, rep)] = p
    repl_arms = {a for a, _ in repl}
    out = dict(repl)
    for d in U.DIRS[scen][0]:
        for arm, rep, p in N3.summary_paths(d):
            if arm in repl_arms:
                continue
            if (arm, rep) in out:
                raise SystemExit("ns-3 %s: %s rep %d in two run folders" % (scen, arm, rep))
            out[(arm, rep)] = p
    return out


def ns3_energy_exact(path, row):
    """True if the energy uses each transmission's power (energyTxFloraJ, or the exact-energy rerun)."""
    if row.get("e_exact"):
        return True
    devs = N3.nodes(path)
    return bool(devs) and all(q.get("energyTxFloraJ") not in (None, "") for q in devs)


def runs_csv():
    rows = []
    for scen in SCENARIOS:
        paths = ns3_paths(scen)
        for sim in SIMS:
            arms = sorted(U._load(scen, sim) if not (sim == "ns3" and scen in U.NS3_INLOCUIRI)
                          else set(U._load(scen, sim)) | {a for a, _ in paths})
            for arm in arms:
                rr = sorted(U.reps(scen, sim, arm), key=lambda r: r["rep"])
                if len({r["rep"] for r in rr}) != len(rr):
                    raise SystemExit("%s %s %s: repeated rep numbers" % (scen, sim, arm))
                for r in rr:
                    if sim == "ns3":
                        p = paths[(arm, r["rep"])]
                        src = os.path.relpath(p, REZ)
                        exact = ns3_energy_exact(p, r)
                    else:
                        src = r.get("src")
                        exact = True
                    vals = [r.get(k3 if sim == "ns3" else kf) if (k3 if sim == "ns3" else kf) else None
                            for _, k3, kf in RUN_COLS]
                    rows.append([scen, sim, arm, r["rep"], src] + vals[:10] + [exact] + vals[10:])
    header = ["scenario", "simulator", "arm", "rep", "source"] + [c for c, _, _ in RUN_COLS[:10]] + \
             ["energy_exact"] + [c for c, _, _ in RUN_COLS[10:]]
    write("runs.csv", header, rows)
    return rows


# ------------------------------------------------------------------ the other data sets
def snr_csvs():
    curves, thr = [], []
    for method, camp in sorted(U.SNR):
        for sim in SIMS:
            for g in U.GWS:
                for snr, der in U.snr_curve(method, camp, sim, g):
                    curves.append((method, camp, sim, g, snr, der))
                thr.append((method, camp, sim, g, U.threshold(method, camp, sim, g),
                            U.PAPER.get(g) if method == "adropt" else None))
    write("snr_threshold_curves.csv",
          ["method", "campaign", "simulator", "gateways", "snr_db", "delivery_mean"], curves)
    write("snr_thresholds.csv",
          ["method", "campaign", "simulator", "gateways", "threshold_snr_db", "original_paper_db"], thr)
    rows = []
    for method in ("adropt", "adrttn"):
        for sim in SIMS:
            t, err, n = U.snr_fara_fec(method, sim)
            rows.append((method, sim, t, err, n))
    write("snr_no_coding.csv",
          ["method", "simulator", "threshold_snr_db", "mean_error_at_snr_ge_0db", "runs"], rows)


def ned4km_csv():
    rows = []
    for sim in SIMS:
        data = U.ned4km(sim)
        for alg, n in sorted(data):
            for i, (der, loss) in enumerate(data[(alg, n)]):
                rows.append((sim, alg, n, i, der, loss))
    write("ned4km_runs.csv",
          ["simulator", "algorithm", "n_ed", "run", "delivery_after_coding_pct", "loss_before_coding"], rows)


def dlstarv_csv():
    rows = []
    for sim in SIMS:
        d = U.dlstarv(sim)
        for n, sf in sorted(d):
            v = d[(n, sf)]
            rows.append((sim, n, sf, v.get("der"), v.get("sf"), v.get("drop")))
    write("downlink_starvation.csv",
          ["simulator", "n_ed", "initial_sf", "delivery_pct", "final_sf_dominant", "gw_commands_dropped"], rows)


def threshold_campaign_csv():
    c = literals(A2 + "/build_fig_threshold.py", ["RES", "R", "TOTAL_PACKETS", "ARMS_R20"])
    rows = []
    for d, label, k in c["ARMS_R20"]:
        found = 0
        for rep in range(3):
            p = os.path.join(c["RES"], d, "summaries", "%s_rep%d.csv" % (label, rep))
            if not os.path.exists(p):
                continue
            rr = N3.read(p)
            if not rr:
                continue
            found += 1
            rows.append((label, k, None if k is None else k / (c["R"] + k), rep,
                         float(rr[0]["mac_sent"]), 100.0 * float(rr[0]["der_extr"]), d))
        if not found:
            raise SystemExit("threshold campaign: no data for %s in %s" % (label, d))
    write("threshold_campaign_ns3.csv",
          ["arm", "k", "p_hat", "rep", "frames_mac_sent", "delivery_pct", "run_folder"], rows)
    return c


def phy_validation_csv():
    c = literals(A2 + "/build_figures_ro.py", ["tot", "div"])
    names = ["BASE (path loss + sensitivity)", "COLLISION (same SF)", "CAPTURE (power difference)"]
    rows = [(nm, t, d, 100.0 * (t - d) / t) for nm, t, d in zip(names, c["tot"], c["div"])]
    write("phy_validation.csv", ["scenario", "configurations", "divergent", "agreement_pct"], rows)


# ------------------------------------------------------------------ README + checksums
README = """# Data behind article 2: ADRopt in ns-3 and FLoRa

Per-run results behind every figure and table of the article *Structural Limitations of the ADRopt Algorithm and
Their Corrections, Tested in Two Independent LoRaWAN Simulators*. They were exported on {date} by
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
{files}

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
- `threshold_campaign_ns3.csv`: ns-3 only, 1000 EDs, R = {R}, the retransmission threshold k (`p_hat` = k / (R + k)),
  per repetition, behind the longer threshold campaign cited in Section VII.A (means over repetitions; the price
  per extra delivered packet is computed with {total} source packets). Its frames are ns-3's `mac_sent`.
- `phy_validation.csv`: from article 1, the configurations in which ns-3 and FLoRa agree at the physical layer.
"""

FILES = [  # (file, content, figures / tables)
    ("runs.csv", "per-run results of the final campaign, P1 / P2 / RW / HO, both simulators",
     "Figs. 4-10; Tables I-III"),
    ("snr_threshold_curves.csv", "delivery against SNR, single ED, 1/2/4/8 GWs", "Fig. 2"),
    ("snr_thresholds.csv", "SNR threshold (delivery >= 0.99) and the original paper's", "Fig. 2; Table I"),
    ("snr_no_coding.csv", "threshold and error without coding", "Table I"),
    ("ned4km_runs.csv", "one GW at 4 km, 1-200 EDs", "Fig. 3"),
    ("downlink_starvation.csv", "downlink starvation, 500 m, 1/50/200 EDs", "Fig. 11"),
    ("threshold_campaign_ns3.csv", "retransmission-threshold campaign, ns-3", "Section VII.A"),
    ("phy_validation.csv", "physical-layer agreement (article 1)", "Fig. 1"),
]


def readme(c9):
    counts = dict(WRITTEN)
    files = "\n".join("| `%s` | %d | %s | %s |" % (f, counts[f], what, where) for f, what, where in FILES)
    text = README.format(date=datetime.date.today().isoformat(), files=files,
                         R=c9["R"], total="{:,}".format(c9["TOTAL_PACKETS"]))
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(OUT, "SHA256SUMS"), "w", encoding="utf-8") as f:
        for name, _ in WRITTEN:
            h = hashlib.sha256(open(os.path.join(OUT, name), "rb").read()).hexdigest()
            f.write("%s  %s\n" % (h, name))


def main():
    os.makedirs(OUT, exist_ok=True)
    print("-> %s" % OUT)
    runs_csv()
    snr_csvs()
    ned4km_csv()
    dlstarv_csv()
    c9 = threshold_campaign_csv()
    phy_validation_csv()
    if sorted(f for f, _ in WRITTEN) != sorted(f for f, _, _ in FILES):
        raise SystemExit("README file list out of date")
    readme(c9)
    print("  README.md, SHA256SUMS")


if __name__ == "__main__":
    main()
