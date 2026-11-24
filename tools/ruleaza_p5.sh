#!/usr/bin/env bash
# P5 (2026-10-02): ADRopt cu limita ciclului de 1% in cautare (adrDutyCycleBudget = 3 s, adica
# 1% x 300 s), pe topologia de verificare, in ambele simulatoare, cu aceleasi setari ca P3; apoi
# comparatia cu bratele P3 -> rezultate/flora/redus/comparatie_p5.md.
#
# Pasii (scriptul se opreste la prima eroare):
#   1. rulari scurte de referinta cu binarele VECHI (ADRopt fara limita, fara FEC, 10 000 s);
#   2. compileaza ns-3 (./ns3 build adropt) si FLoRa (make);
#   3. aceleasi rulari cu binarele NOI: trebuie identice, fiindca limita e oprita implicit;
#   4. proba cu limita pornita (ADRopt + eta 8, 20 000 s): niciun dispozitiv la SF12 cu NbTrans > 1
#      (la SF12 un cadru de 28 de octeti dureaza 1,65 s, deci incape o singura transmisie in 3 s);
#   5. P5: ns-3 (18 rulari) si FLoRa (18 rulari, 6 in paralel);
#   6. comparatia.
# Verificarile se scriu in rezultate/flora/redus/p5_verificare/.
#
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_p5.sh 2>&1 | tee -a ~/dev/rezultate/flora/redus/p5.log
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
NS=/home/andrei/dev/ns3/ns-3-dev
SIM=/home/andrei/dev/omnet/flora/simulations
FS=/home/andrei/dev/omnet/flora/src
IS=/home/andrei/dev/omnet/inet4.4/src
CHK=$SIM/redus/p5_verificare
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
PL="--pathLossExponent=2.08 --refDistance=100 --refLoss=103.139"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
die() { log "EROARE: $*"; exit 1; }

# o rulare scurta fara FEC in ambele simulatoare: ref <folder> <brat ns-3> <ini FLoRa> <secunde>
ref() {
  local dir=$CHK/$1 arm=$2 ini=$3 t=$4
  mkdir -p "$dir"
  (cd "$NS" && SIM_TIME=$t REPEAT=1 FEC_MODES=false ARMS_ONLY=$arm FALLBACK_KEEP_TP=1 EXTRA_ARGS="$PL" \
     RESULTS_DIR=$dir SKIP_BUILD=1 NUM_JOBS=1 bash scratch/adropt/run_holdout.sh > "$dir/ns3.out" 2>&1) || return 1
  grep -q SUCCESS "$dir/ns3.out" || return 1
  (cd "$SIM/examples" && opp_run -u Cmdenv -c General -r 0 -f "$ini" -n ".:..:$FS:$IS" -l "$FS/flora" -l "$IS/INET" \
     --sim-time-limit=${t}s --output-scalar-file="$dir/fl.sca" --output-vector-file="$dir/fl.vec" > "$dir/fl.log" 2>&1)
}

log "1/6 referinta cu binarele vechi"
python3 /home/andrei/dev/scripturi/ned_topology/gen_holdout_nou_inis.py > /dev/null || die "generatorul P3"
python3 /home/andrei/dev/scripturi/ned_topology/gen_holdout_nou_inis.py --set dc > /dev/null || die "generatorul P5"
rm -rf "$CHK"; mkdir -p "$CHK"
ref inainte stock holdout_nou_stock.ini 10000 || die "referinta veche, vezi $CHK/inainte/"

log "2/6 compilez ns-3 si FLoRa"
(cd "$NS" && ./ns3 build adropt > "$CHK/build_ns3.log" 2>&1) || die "ns-3 nu compileaza, vezi $CHK/build_ns3.log"
(cd /home/andrei/dev/omnet/flora && make > "$CHK/build_flora.log" 2>&1) || die "FLoRa nu compileaza, vezi $CHK/build_flora.log"
[[ "$FS/libflora.so" -nt "$FS/LoRa/NetworkServerApp.cc" ]] || die "libflora.so nu s-a recompilat"

log "3/6 aceleasi rulari cu binarele noi (trebuie identice)"
ref dupa stock holdout_nou_stock.ini 10000 || die "referinta noua, vezi $CHK/dupa/"
python3 - "$CHK" <<'PY' || die "cu limita oprita rezultatele s-au schimbat"
import csv, glob, sys
c = sys.argv[1]
def ns3(d):
    s = glob.glob(c + "/" + d + "/run_holdout_*/summaries/stock_fecfalse_rep0.csv")[0]
    row = list(csv.DictReader(open(s)))[0]
    row.pop("adrDutyCycleBudget_s", None)          # coloana noua
    return row, open(s.replace(".csv", "_nodes.csv")).read()
def flora(d):
    return sorted(l for l in open(c + "/" + d + "/fl.sca") if l.startswith("scalar "))
same3, samef = ns3("inainte") == ns3("dupa"), flora("inainte") == flora("dupa")
print("ns-3 identic: %s; FLoRa identic: %s (%d scalari)" % (same3, samef, len(flora("dupa"))))
sys.exit(0 if same3 and samef else 1)
PY

log "4/6 proba cu limita pornita (ADRopt + eta 8, 20 000 s)"
ref limita eta8_dc holdout_nou_eta8_dc.ini 20000 || die "proba cu limita, vezi $CHK/limita/"
python3 - "$CHK" <<'PY' || die "limita nu e respectata"
import csv, glob, re, sys
c = sys.argv[1]
s = glob.glob(c + "/limita/run_holdout_*/summaries/eta8_dc_fecfalse_rep0_nodes.csv")[0]
nodes = list(csv.DictReader(open(s)))
n12 = sum(float(q["finalSF"]) >= 12 for q in nodes)
bad3 = sum(float(q["finalSF"]) >= 12 and float(q["finalNbTrans"]) > 1 for q in nodes)
sf, nb = {}, {}
for l in open(c + "/limita/fl.sca"):
    m = re.match(r"scalar \S*loRaNodes\[(\d+)\]\.app\[0\] (finalSF|finalNbTrans) (\S+)", l)
    if m:
        (sf if m.group(2) == "finalSF" else nb)[m.group(1)] = float(m.group(3))
f12 = sum(v >= 12 for v in sf.values())
badf = sum(sf[k] >= 12 and nb.get(k, 1) > 1 for k in sf)
print("ns-3: %d dispozitive la SF12, %d dintre ele cu NbTrans > 1; FLoRa: %d la SF12, %d cu NbTrans > 1"
      % (n12, bad3, f12, badf))
sys.exit(0 if bad3 == 0 and badf == 0 and sf else 1)
PY

log "5/6 P5 ns-3 (18 rulari)"
(cd "$NS" && SET=dc NUM_JOBS=6 bash scratch/adropt/run_holdout_nou.sh) || die "P5 ns-3"
log "5/6 P5 FLoRa (18 rulari, 6 in paralel)"
(cd "$SIM" && SET=dc JOBS=6 bash ruleaza_redus_holdout.sh) || die "P5 FLoRa"

log "6/6 comparatia -> redus/comparatie_p5.md"
cd /home/andrei/dev && python3 -m lora_analysis pasi --set p5 \
  --ns3 rezultate/ns3/results_redus/run_holdout_nou_plflora_* rezultate/ns3/results_redus/run_holdout_dc_plflora_* \
  --flora rezultate/flora/redus/holdout_nou > "$SIM/redus/comparatie_p5.md" 2>&1
cat "$SIM/redus/comparatie_p5.md"
log "gata"
