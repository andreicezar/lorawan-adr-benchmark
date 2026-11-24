# Plasa de siguranta ADRopt in bratele fara control de putere (pornire la 2 dBm): cati ED termina la 14 dBm,
# ns-3 fata de FLoRa, media pe repetitii. ns-3 ridica puterea la 14 dBm in plasa veche (bratele cu codare,
# FALLBACK_KEEP_TP=0); FLoRa pastreaza puterea curenta (adrOptEnablePowerControl=false).
import csv
import glob
import statistics as st

NS = "/home/andrei/dev/rezultate/ns3/results_redus/"
FL = "/home/andrei/dev/rezultate/flora/redus/"


def ns3(folder, arm):
    v = []
    for p in sorted(glob.glob(NS + folder + "/summaries/%s_rep?_nodes.csv" % arm)):
        rows = list(csv.DictReader(open(p)))
        v.append(100.0 * sum(1 for r in rows if float(r["finalTP_dBm"]) >= 14) / len(rows))
    return v


def flora(folder, pat):
    v = []
    for p in sorted(glob.glob(FL + folder + "/" + pat)):
        tp = [float(l.split()[3]) for l in open(p, errors="replace")
              if l.startswith("scalar ") and " finalTP " in l and ".loRaNodes[" in l]
        if tp:
            v.append(100.0 * sum(1 for x in tp if x >= 14) / len(tp))
    return v


def fmt(v):
    return "%5.1f%% (%d rep)" % (st.mean(v), len(v)) if v else "      -      "


GRUPURI = [
    ("celula densa, 1000 ED, cu codare (plasa veche in ns-3)", "run_dense1k_n1000_ue_plflora_final_20261003_125429",
     "n1000_ue_fec128", [("adropt", 'dense1k-"adropt"-rep?.sca'), ("adropt_eta8", "dense1k_eta8-rep?.sca"),
                         ("adropt_eta8_t0.05", "dense1k_eta8_t0.05-rep?.sca"), ("adrttn", 'dense1k-"adrttn"-rep?.sca')]),
    ("celula densa, 1000 ED, fara codare (plasa fidela)", "run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746",
     "n1000_ue", [("adropt_nofec", "dense1k_nofec_stock-rep?.sca"), ("adropt_eta8_nofec", "dense1k_nofec_eta8-rep?.sca"),
                  ("adropt_eta8_t0.05_nofec", "dense1k_nofec_eta8_t0.05-rep?.sca")]),
    ("P1, 500 ED, cu codare (plasa veche)", "run_dense1k_n500_ue_plflora_eta_20261003_112523", "n500_ue_fec128",
     [("adropt", 'dense1k-"adropt"-rep?.sca'), ("adropt_eta2", "dense1k_eta2-rep?.sca"),
      ("adropt_eta8", "dense1k_eta8-rep?.sca"), ("adropt_eta16", "dense1k_eta16-rep?.sca"),
      ("adropt_eta32", "dense1k_eta32-rep?.sca")]),
    ("verificare, 500 ED, cu codare, cu limita (plasa veche)", "run_holdout_dc_plflora_20261002_195700",
     "holdout_nou_fec128", [("stock_dc_fectrue", "holdout_stock_dc-fectrue-rep?.sca"),
                            ("eta8_dc_fectrue", "holdout_eta8_dc-fectrue-rep?.sca"),
                            ("eta8_t0.05_dc_fectrue", "holdout_eta8_t0.05_dc-fectrue-rep?.sca")]),
    ("verificare, cu codare, plasa fidela (run_holdout_plasacod, 2026-10-12)", "run_holdout_plasacod_20261012_222550",
     "holdout_nou_fec128", [("stock_dc_fectrue", "holdout_stock_dc-fectrue-rep?.sca"),
                            ("eta8_dc_fectrue", "holdout_eta8_dc-fectrue-rep?.sca"),
                            ("eta8_t0.05_dc_fectrue", "holdout_eta8_t0.05_dc-fectrue-rep?.sca")]),
    ("verificare, fara codare, cu limita (plasa fidela)", "run_holdout_dc_plflora_plasa_20261002_194941",
     "holdout_nou", [("stock_dc_fecfalse", "holdout_stock_dc-fecfalse-rep?.sca"),
                     ("eta8_dc_fecfalse", "holdout_eta8_dc-fecfalse-rep?.sca")]),
]
print("ED la 14 dBm la sfarsitul rularii (media pe repetitii)")
for titlu, dn, df, brate in GRUPURI:
    print(titlu)
    for arm, pat in brate:
        print("  %-26s ns-3 %s   FLoRa %s" % (arm, fmt(ns3(dn, arm)), fmt(flora(df, pat))))
