# -*- coding: utf-8 -*-
"""Singurul cititor al rezultatelor ns-3 (scratch/adropt/adropt.cc si rulatoarele din scratch/).

Ce scrie o rulare a campaniilor ADRopt, in <folder>/summaries/:
  <brat>_rep<N>.csv          un rand: parametrii (nDevices, nGateways, fec, perMax, ...), livrarea
                             (der_extr), cadrele MAC, rezultatele la poarta (gw_*), energia totala
  <brat>_rep<N>_nodes.csv    un rand pe dispozitiv: pozitia, SF / putere / NbTrans finale, comenzile ADR
                             primite, transmisiile fizice (sentPackets), energia (energyTxJ, energyTotalJ;
                             din 2026-10-05 si energyTxFloraJ)
  <folder>/edcfg/<brat>_rep<N>.csv   cu ED_CONFIG_LOG=1: fiecare schimbare de SF / putere / NbTrans
Alte formate:
  baleiajele SNR          <metoda>_snr<s>_gw<g>_<fec|nofec>[_r<k>].csv (metoda adropt_ sau adr_, ADR
                          standard), cu _nodes.csv alaturi, si frame_logs/*_frames.csv
  baleiajele multi-disp.  <metoda>_ned<n>_d<m>_gw<g>_<fec|nofec>_r<k>.csv
  blocarea downlink-ului  ns3_n<n>_sf<sf>.csv (downlink_starvation/reproduce_ue.sh)

Conventiile, aceleasi in toate analizele:
  livrare  der_extr, calculata in simulator (cu codare: pachete-sursa refacute de decodor / trimise)
  cadre    transmisiile fizice = suma sentPackets din _nodes.csv. NU mac_sent: trackerul retine
           pachetul dupa pointer, iar repetitiile 2..NbTrans folosesc aceeasi copie, deci mac_sent
           numara cel mult doua transmisii per pachet (verificat 2026-09-27)
  energie  J pe dispozitiv, cu curentul de emisie din tabelul FLoRa: exacta din energyTxFloraJ, altfel
           convertita dupa puterea finala (exacta numai daca puterea nu s-a schimbat in rulare)
  identic  doua rulari cu aceleasi seminte dau aceleasi der_extr, mac_sent si mac_received
"""
import csv
import glob
import os
import re

from . import lora

SUMMARY = re.compile(r"(.+)_rep(\d+)\.csv$")
NED = re.compile(r"_ned(\d+)_d(\d+)_gw(\d+)_(fec|nofec)_r\d+\.csv$")
IDENTIC = ("der_extr", "mac_sent", "mac_received")
GW_OUTCOMES = ["gw_received", "gw_interfered", "gw_no_more_rx", "gw_under_sens", "gw_lost_tx"]
SNR_PREFIX = {"adropt": "adropt_", "adrttn": "adr_"}   # run_snr_sweep.sh: ns3::AdrComponent -> adr_


# ------------------------------------------------------------------ fisiere
def read(path):
    """Toate randurile unui CSV, ca dictionare de siruri."""
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def summary(path):
    """Randul de date al rezumatului unei rulari; None daca fisierul nu are date."""
    rows = read(path)
    return rows[0] if rows else None


def nodes_path(path):
    return path[:-len(".csv")] + "_nodes.csv"


def nodes(path):
    """Randurile din _nodes.csv ale rularii, un dispozitiv pe rand; [] daca rularea nu le are."""
    p = nodes_path(path)
    return read(p) if os.path.exists(p) else []


def summary_path(run_dir, arm, rep):
    return os.path.join(run_dir, "summaries", "%s_rep%d.csv" % (arm, rep))


def summary_paths(run_dir, arm=None):
    """[(brat, repetitie, cale)] pentru <run_dir>/summaries/<brat>_rep<N>.csv, in ordinea cailor;
    cu arm, numai bratul acela."""
    pat = os.path.join(run_dir, "summaries", (glob.escape(arm) if arm else "*") + "_rep*.csv")
    out = []
    for p in sorted(glob.glob(pat)):
        m = SUMMARY.match(os.path.basename(p))
        if m and (arm is None or m.group(1) == arm):
            out.append((m.group(1), int(m.group(2)), p))
    return out


def summaries(run_dir):
    """{brat: [randul rezumatului, cu "_rep"]} ordonat dupa repetitie; rezumatele goale lipsesc."""
    arms = {}
    for arm, rep, p in summary_paths(run_dir):
        r = summary(p)
        if r:
            r["_rep"] = rep
            arms.setdefault(arm, []).append(r)
    for v in arms.values():
        v.sort(key=lambda r: r["_rep"])
    return arms


def identical(a, b, keys=IDENTIC):
    """Doua randuri de rezumat (siruri) au aceeasi livrare si aceleasi cadre MAC."""
    return all(a[k] == b[k] for k in keys)


# ------------------------------------------------------------------ cifrele unei rulari
def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def physical_tx(path):
    """Transmisiile fizice ale rularii: suma sentPackets pe dispozitive (fiecare repetitie NbTrans)."""
    return sum(int(float(q["sentPackets"])) for q in nodes(path))


def energy_per_device(row, devs):
    """Energia totala pe dispozitiv (J), cu emisia recalculata la curentii FLoRa; None fara _nodes.csv
    sau fara energia in rezumat."""
    if not devs or "energy_all_eds_J" not in row:
        return None
    cur = lora.flora_tx_currents()
    tot = 0.0
    for q in devs:
        etx = float(q["energyTxJ"])
        if q.get("energyTxFloraJ") not in (None, ""):
            etx_fl = float(q["energyTxFloraJ"])      # fiecare cadru cu curentul din tabel (2026-10-05)
        else:
            tp = int(round(float(q["finalTP_dBm"])))
            etx_fl = etx * cur[tp] / lora.ns3_tx_current(tp)
        tot += float(q["energyTotalJ"]) - etx + etx_fl
    return tot / len(devs)


def energy(path):
    """energy_per_device pentru rularea data prin rezumat."""
    return energy_per_device(summary(path), nodes(path))


def run(path):
    """Cifrele unei rulari: livrarea (%), parametrii, cadrele fizice si NbTrans / SF / comenzi ADR /
    putere medii pe dispozitiv (din _nodes.csv), energia pe dispozitiv (cu curentii FLoRa si nativa
    ns-3) si rezultatele la poarta, in % din total."""
    r = summary(path)
    devs = nodes(path)
    out = {
        "der": 100.0 * float(r["der_extr"]),
        "mac_sent": _num(r.get("mac_sent")),
        "fec": r.get("fec"), "perMax": _num(r.get("perMax")), "simTime": _num(r.get("simTime_s")),
        "nDev": int(r["nDevices"]), "nGW": int(r["nGateways"]), "adrType": r.get("adrType"),
        "R": _num(r.get("historyRange")),
    }
    if devs:
        n = len(devs)
        out["tx"] = sum(int(float(q["sentPackets"])) for q in devs)
        out["nb"] = sum(float(q["finalNbTrans"]) for q in devs) / n
        out["sf"] = sum(float(q["finalSF"]) for q in devs) / n
        out["cmds"] = sum(float(q["receivedADRCommands"]) for q in devs) / n
        tpk = "finalTP_dBm" if "finalTP_dBm" in devs[0] else ("finalTP" if "finalTP" in devs[0] else None)
        if tpk:
            out["at14"] = 100.0 * sum(float(q[tpk]) >= 14 for q in devs) / n
            out["tp"] = sum(float(q[tpk]) for q in devs) / n
    try:
        out["e_fl"] = energy_per_device(r, devs)
    except Exception:          # _nodes.csv fara coloanele de energie (rulari vechi)
        out["e_fl"] = None
    if "energy_all_eds_J" in r:
        out["e_ns3"] = float(r["energy_all_eds_J"]) / out["nDev"]
    if "gw_received" in r:
        tot = sum(int(r[k]) for k in GW_OUTCOMES)
        out.update({k: 100.0 * int(r[k]) / tot for k in GW_OUTCOMES})
    return out


def arms(dirs):
    """{brat: [run() cu "rep"]} din unul sau mai multe foldere de rulare."""
    out = {}
    for d in dirs:
        for arm, rep, p in summary_paths(d):
            out.setdefault(arm, []).append(dict(run(p), rep=rep))
    return out


# ------------------------------------------------------------------ pe dispozitive
def nodes_by_device(run_dir, arm):
    """{(repetitie, nodeId): randul din _nodes.csv} pentru toate repetitiile bratului."""
    out = {}
    for _, rep, p in summary_paths(run_dir, arm):
        for q in nodes(p):
            out[(rep, int(q["nodeId"]))] = q
    return out


def config_log(run_dir, arm):
    """{(repetitie, nodeId): [evenimente]} din <run_dir>/edcfg/<brat>_rep<N>.csv (ED_CONFIG_LOG=1)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(run_dir, "edcfg", glob.escape(arm) + "_rep*.csv"))):
        m = re.search(r"_rep(\d+)\.csv$", p)
        if not m:
            continue
        for e in read(p):
            out.setdefault((int(m.group(1)), int(e["nodeId"])), []).append(e)
    return out


def config_log_arms(run_dir):
    """Bratele care au jurnal edcfg."""
    return sorted({re.sub(r"_rep\d+\.csv$", "", os.path.basename(p))
                   for p in glob.glob(os.path.join(run_dir, "edcfg", "*.csv"))})


# ------------------------------------------------------------------ baleiaje
def snr_runs(run_dirs, method, gw=None, fec=True):
    """Rezumatele baleiajelor SNR din folderele date, pentru o metoda (adropt / adrttn), cu sau fara
    codare si, optional, un numar de porti; fara _nodes.csv; ordonate dupa cale."""
    pref = SNR_PREFIX[method]
    out = []
    for d in run_dirs:
        for p in sorted(glob.glob(os.path.join(d, "summaries", "*.csv"))):
            b = os.path.basename(p)
            if not b.startswith(pref) or b.endswith("_nodes.csv") or ("nofec" in b) == fec:
                continue
            if gw is not None and "gw%d_" % gw not in b:
                continue
            out.append(p)
    return out


def snr_points(paths):
    """{SNR mediu (dB): [livrarea fiecarei rulari, 0..1]} din rezumatele date."""
    a = {}
    for p in paths:
        for r in read(p):
            a.setdefault(float(r["meanSnrDb"]), []).append(float(r["der_extr"]))
    return a


def ned_runs(run_dir, distance=None, gw=None, fec=True):
    """[(numarul de dispozitive, cale)] din baleiajele multi-dispozitiv, filtrate dupa distanta,
    porti si codare."""
    out = []
    for p in sorted(glob.glob(os.path.join(run_dir, "summaries", "*.csv"))):
        m = NED.search(os.path.basename(p))
        if not m or (m.group(4) == "fec") != fec:
            continue
        if distance is not None and int(m.group(2)) != distance:
            continue
        if gw is not None and int(m.group(3)) != gw:
            continue
        out.append((int(m.group(1)), p))
    return out


def dlstarv_der(run_dir, n, sf):
    """Livrarea (0..1) din ultimul rand al ns3_n<n>_sf<sf>.csv; None daca rularea lipseste."""
    p = os.path.join(run_dir, "ns3_n%d_sf%d.csv" % (n, sf))
    rows = read(p) if os.path.exists(p) else []
    return float(rows[-1]["der_extr"]) if rows else None


# ------------------------------------------------------------------ tabele (pandas)
def table(run_dir):
    """Toate rezumatele unui baleiaj (SNR, multi-dispozitiv) intr-un DataFrame, un rand pe rulare, cu
    coloanele normalizate: tipurile numerice, fec boolean, adr_type = adropt / adrttn, rep din sufixul
    _r<k> al numelui. Rezumatele vin din summaries/ (fara _nodes.csv); fara ele, din fisierele agregate
    (adropt_summary.csv, snr_sweep.csv, ttn_sweep.csv)."""
    import pandas as pd

    run_dir = os.fspath(run_dir)
    frames = []
    sdir = os.path.join(run_dir, "summaries")
    if os.path.isdir(sdir):
        # Numarul repetitiei e in sufixul "_r<k>" (fara sufix: 0); randurile nu au coloana repetitiei,
        # deci nu se amesteca cu fisierele agregate (repetitiile n-ar mai putea fi deosebite).
        for f in sorted(glob.glob(os.path.join(sdir, "*.csv"))):
            if f.endswith("_nodes.csv"):
                continue
            try:
                df = pd.read_csv(f)
            except Exception as e:
                print(f"[ns3.table] Could not read {os.path.basename(f)}: {e}")
                continue
            if df.empty:
                continue
            m = re.search(r"_r(\d+)$", os.path.splitext(os.path.basename(f))[0])
            df["rep"] = int(m.group(1)) if m else 0
            frames.append(df)
    if frames:
        combined = pd.concat(frames, ignore_index=True)
        # Baleiajele dinainte de corectie (de ex. run_snr_20260608_163622) aveau rngRun decalat cu unu:
        # repetitia 1 relua fluxul repetitiei 0. Un rand rep 1 identic cu randul rep 0 al configuratiei
        # e deci o reluare, nu o proba noua; numai acelea se scot (in zonele saturate, repetitii
        # independente pot iesi identice si raman).
        data_cols = [c for c in combined.columns if c != "rep"]
        keys = combined[data_cols].astype(str).agg("|".join, axis=1)
        rep0_keys = set(keys[combined["rep"] == 0])
        rng_bug_mask = combined["rep"].eq(1) & keys.isin(rep0_keys)
        if rng_bug_mask.any():
            print(f"[ns3.table] Dropped {int(rng_bug_mask.sum())} rep-1 rows identical to their rep-0 "
                  "row (known rngRun off-by-one in pre-fix sweep runs; such repeats are re-runs, not samples)")
            combined = combined[~rng_bug_mask].reset_index(drop=True)
    else:
        for agg_name in ("adropt_summary.csv", "snr_sweep.csv", "ttn_sweep.csv"):
            agg = os.path.join(run_dir, agg_name)
            if os.path.exists(agg):
                try:
                    df = pd.read_csv(agg)
                    if not df.empty:
                        frames.append(df)
                except Exception as e:
                    print(f"[ns3.table] Could not read {agg_name}: {e}")
        if not frames:
            print("[ns3.table] No data files found.")
            return pd.DataFrame()
        combined = pd.concat(frames, ignore_index=True)
        # fara coloana repetitiei, randurile identice nu se pot deosebi de dublurile intre fisiere
        n_before = len(combined)
        combined = combined.drop_duplicates()
        if len(combined) < n_before:
            print(f"[ns3.table] WARNING: dropped {n_before - len(combined)} duplicate rows from aggregate "
                  "files (no repeat column; may include identical independent repeats)")

    # rularile vechi aveau o singura coloana "der"
    if "der_extr" not in combined.columns and "der" in combined.columns:
        combined = combined.rename(columns={"der": "der_extr"})
    if "der_err" not in combined.columns and "der_extr" in combined.columns:
        combined["der_err"] = 1.0 - pd.to_numeric(combined["der_extr"], errors="coerce")

    # der_extr / der_err / source_sent vin din simulator, cu definitia corecta (cu codare:
    # der_extr = fec_recovered / source_sent); nu se recalculeaza. Numai rularile dinaintea coloanei
    # source_sent primesc o estimare: un cadru CODED la (fecRedundancy - 1) cadre SOURCE.
    if "source_sent" not in combined.columns and {
            "fecWindow", "fecRedundancy", "mac_sent", "fec"}.issubset(combined.columns):
        fw = pd.to_numeric(combined["fecWindow"], errors="coerce")
        fr = pd.to_numeric(combined["fecRedundancy"], errors="coerce")
        ms = pd.to_numeric(combined["mac_sent"], errors="coerce")
        fec_mask = combined["fec"].astype(str).str.lower().isin(("true", "1"))
        combined["source_sent"] = ms
        valid = fec_mask & (fw > 0) & (fr > 0)
        combined.loc[valid, "source_sent"] = (
            ms[valid] * (fr[valid] - 1).clip(lower=0) / fr[valid]).round().astype("Int64")

    required = {"nDevices", "nGateways", "mac_sent", "mac_received", "plr", "der_extr", "der_err"}
    missing = required - set(combined.columns)
    if missing:
        print(f"[ns3.table] Warning: missing expected columns: {missing}")

    for col in ("nDevices", "nGateways", "fecRedundancy", "fecWindow", "historyRange", "mac_sent",
                "mac_received", "fec_recovered", "source_sent"):
        if col in combined.columns:
            combined[col] = pd.to_numeric(combined[col], errors="coerce").astype("Int64")
    for col in ("distance_m", "simTime_s", "perMax", "plr", "der_extr", "der_err"):
        if col in combined.columns:
            combined[col] = pd.to_numeric(combined[col], errors="coerce")
    if "fec" in combined.columns:
        combined["fec"] = combined["fec"].astype(str).str.lower().map(
            {"true": True, "false": False, "1": True, "0": False}).fillna(False)

    # adr_type: eticheta scurta, aceeasi in ambele simulatoare; rularile fara adrType sunt ADRopt
    if "adrType" not in combined.columns:
        combined["adrType"] = "ns3::AdrOptComponent"
    else:
        combined["adrType"] = combined["adrType"].astype(str).str.strip()
    adr_map = {"ns3::adroptcomponent": "adropt", "ns3::adrcomponent": "adrttn",
               "ns3::adrttncomponent": "adrttn", "adropt": "adropt", "adrttn": "adrttn"}
    mapped = combined["adrType"].astype(str).str.strip().str.lower().map(adr_map)
    unmapped = combined.loc[mapped.isna() & combined["adrType"].notna(), "adrType"].unique()
    if len(unmapped):
        print(f"[ns3.table] WARNING: unmapped adr_type values defaulting to 'adropt': {unmapped.tolist()}")
    combined["adr_type"] = mapped.fillna("adropt")
    return combined


def frame_log(run_dir):
    """Jurnalele pe cadre (adropt.cc --frameLogFile, frame_logs/*_frames.csv) intr-un DataFrame, cu
    nGateways / simHours / fec / initialTP din numele fisierului; gol daca nu exista."""
    import pandas as pd

    frames = []
    for f in sorted(glob.glob(os.path.join(os.fspath(run_dir), "frame_logs", "*_frames.csv"))):
        try:
            df = pd.read_csv(f)
            if df.empty:
                continue
            df["_source"] = os.path.splitext(os.path.basename(f))[0]
            frames.append(df)
        except Exception as e:
            print(f"[ns3.frame_log] Could not read {os.path.basename(f)}: {e}")
    if not frames:
        print("[ns3.frame_log] No frame log files found.")
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True)
    missing = {"time_s", "deviceId", "sf", "txPower_dBm", "received"} - set(combined.columns)
    if missing:
        print(f"[ns3.frame_log] Warning: missing columns: {missing}")
    for col in ("deviceId", "sf", "received", "nGwReceived", "nGwTotal"):
        if col in combined.columns:
            combined[col] = pd.to_numeric(combined[col], errors="coerce").astype("Int64")
    for col in ("time_s", "txPower_dBm"):
        if col in combined.columns:
            combined[col] = pd.to_numeric(combined[col], errors="coerce")
    # numele: adropt_gw{NGW}_h{ORE}_per{PMAX}_fec|nofec_tp{TXP}_frames
    combined["nGateways"] = combined["_source"].str.extract(r"gw(\d+)").astype("Int64")
    combined["simHours"] = combined["_source"].str.extract(r"_h(\d+)_").astype("Int64")
    combined["fec"] = combined["_source"].str.contains("_fec_")
    tp_match = combined["_source"].str.extract(r"_tp(\d+)")
    if not tp_match.isna().all().all():
        combined["initialTP"] = tp_match.astype("Int64")
    return combined


def fer_bursts(run_dir):
    """(FER pe (SF, putere) in %, coloanele sf / tp / fer; lungimile rafalelor de cadre pierdute
    consecutiv, pe dispozitiv) din jurnalele pe cadre; (None, []) fara jurnale."""
    fl_df = frame_log(run_dir)
    if fl_df.empty or "sf" not in fl_df.columns or "received" not in fl_df.columns:
        return None, []
    n_dev = int(fl_df["deviceId"].nunique()) if "deviceId" in fl_df.columns else 0
    print(f"Frame log: {len(fl_df)} frames from {n_dev} devices")
    fer = fl_df.groupby(["sf", "txPower_dBm"]).agg(
        total=("received", "count"), lost=("received", lambda x: (x == 0).sum())).reset_index()
    fer["fer"] = fer["lost"] / fer["total"] * 100
    bursts = []
    for _, grp in fl_df.sort_values("time_s").groupby("deviceId"):
        lost_streak = 0
        for received in grp["received"].values:
            if received == 0:
                lost_streak += 1
            else:
                if lost_streak > 0:
                    bursts.append(lost_streak)
                lost_streak = 0
        if lost_streak > 0:
            bursts.append(lost_streak)
    return fer.rename(columns={"txPower_dBm": "tp"})[["sf", "tp", "fer"]], bursts
