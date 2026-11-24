#!/usr/bin/env bash
# Scenariul Garlisi et al., IEEE Trans. Wireless Commun. 20(3), 2021 (268 de contoare de apa, un GW), in FLoRa.
# Specificatia: ~/dev/documente/SCENARIU_GARLISI.md (aprobata 2026-11-17). Pereche ns-3:
# ~/dev/ns3/ns-3-dev/scratch/adropt/run_garlisi.sh, cu aceleasi nume de rulari si aceleasi cifre.
#
# Ini-urile: scripturi/ned_topology/gen_garlisi.py (rulat aici, la fiecare pornire): fiecare parametru al
# modelului scris explicit; restul se verifica dupa rulare din liniile „par” ale .sca, fata de lista
# implicitelor revazute (scripturi/tools/verifica_parametri). Biblioteca: ~/dev/omnet/flora_fec128/src (a
# campaniei; codarea e oprita aici; cu parametrul minIntervalPerSF din 2026-11-17), INET 4.4. A doua jumatate a
# rularii: vectorii LoRa_AppPacketSent si LoRa_ServerPacketReceived, inregistrati numai de la D/2 (contorii FLoRa
# sar peste warmup-period).
#
# Etape (ETAPA=...; implicit proba):
#   proba     16 rulari: toate bratele ambelor regimuri, ratele 18 si 8000 de pachete pe zi pe ED, o repetitie
#   lucrare   regimul „ca in lucrare” (fara ciclu de functionare, un canal): alocarea statica, 9 rate x 3 = 27
#   ue        regimul UE (1 %, trei canale): 7 brate x 9 rate x 3 repetitii = 189
# Traficul (TRAFIC=...; implicit poisson; G9, hotararea din 2026-11-17):
#   poisson   ca lucrarea: intervale exponential(T) fara minim (minIntervalPerSF = false)
#   flora     minimul pe SF al SimpleLoRaApp, 7,808 ... 171,2128 s (minIntervalPerSF = true, comportamentul FLoRa)
# Numele unei rulari: <regim>_<brat>_r<rata>; ini-ul: examples/garlisi_<etapa>[_traficflora]_<nume>.ini;
# repetitia k = run k.
#
# Memoria (2026-11-18): o rulare FLoRa tine memoria fiecarei transmisii pana la sfarsit (etapa lucrare: 157 MB la
# 805 transmisii, 3563 MB la 334 506, deci 3,6 GB la 8000 de pachete pe zi in 4 h). Zece astfel de rulari au trecut
# de cei 12 GB ai WSL (oom-killer). Rularile pornesc deci prin scripturi/tools/planificator_memorie.py: cea mai
# grea intai, cat timp suma varfurilor incape in MEM_MB. Varful dinainte: 150 + 5 N + 0,0175 N^2 MB, cu N mii de
# transmisii asteptate = pachetele generate (268 x D / T) x 1 la bratul static, x 1,3 la cele dinamice (NbTrans;
# ns-3 ue: 0,96 ... 1,85 transmisii pe pachet); formula trece cu 3 ... 35 % peste toate varfurile etapei lucrare.
# Planificatorul urmareste apoi memoria si progresul fiecarei rulari (jurnalul Cmdenv), ii proiecteaza varful si
# amana (opreste si reporneste mai tarziu) rularea pornita cel mai recent daca suma ar trece de buget. Varful
# masurat al fiecarei rulari (GNU time) ramane in logs/<nume>-rep<k>.mem, in KB.
#
# Variabile (NUME=valoare, merge si din PowerShell):
#   JOBS       procese in paralel, cel mult (implicit 10)
#   MEM_MB     bugetul de memorie al rularilor, in MB (implicit memoria WSL minus 2500 MB: sistemul si, langa,
#              ns-3 cu JOBS=2)
#   NUME       numai aceste rulari, cu virgule (de ex. NUME=lucrare_static_r18)
#   REPETITII  numai primele k repetitii ale fiecarei rulari (implicit toate, din garlisi_rulari.tsv); de ex.
#              ETAPA=ue REPETITII=1 intr-o noapte (~6,7 h), apoi ETAPA=ue REIA=1 completeaza repetitiile 1-2
#   REIA=1     sare peste rularile terminate (jurnalul are "Calling finish()" si nu are
#              "SIGINT or SIGTERM received": o rulare oprita isi scrie totusi rezultatele partiale)
#   DRY_RUN=1  scrie ini-urile, numara rularile si iese
# Iesirile: ~/dev/rezultate/flora/garlisi/<etapa>[_traficflora]/<nume>-rep<k>.sca / .vec; jurnalele in logs/;
# durata etapei si a fiecarei rulari: durate.tsv si joblog_*.tsv (cronometru.sh).
# Dupa rulari: verificarea parametrilor si analiza:
#   bash -c "cd ~/dev/scripturi && python3 -m lora_analysis garlisi --etapa <etapa> --trafic <trafic>"
#
# Folosire (si din PowerShell):
#   bash ~/dev/omnet/flora/simulations/ruleaza_garlisi.sh ETAPA=proba DRY_RUN=1
#   bash ~/dev/omnet/flora/simulations/ruleaza_garlisi.sh ETAPA=proba
#   bash ~/dev/omnet/flora/simulations/ruleaza_garlisi.sh ETAPA=proba TRAFIC=flora
#   bash ~/dev/omnet/flora/simulations/ruleaza_garlisi.sh ETAPA=lucrare
#   bash ~/dev/omnet/flora/simulations/ruleaza_garlisi.sh ETAPA=ue REIA=1
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
SIM=/home/andrei/dev/omnet/flora/simulations
FLORA_SRC=/home/andrei/dev/omnet/flora_fec128/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
TOPO_DIR=/home/andrei/dev/scripturi/ned_topology
RULARI=$TOPO_DIR/garlisi_rulari.tsv
REZ=/home/andrei/dev/rezultate/flora/garlisi
INI_DIR=$SIM/examples   # ini-urile generate; opp_run porneste de aici (NED_PATH relativ la el)
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
ETAPA=${ETAPA:-proba}
TRAFIC=${TRAFIC:-poisson}
JOBS=${JOBS:-10}
MEM_MB=${MEM_MB:-$(( $(awk '/MemTotal/ { print int($2 / 1024) }' /proc/meminfo) - 2500 ))}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$ETAPA" in proba|lucrare|ue) ;; *) log "EROARE: ETAPA=$ETAPA (proba, lucrare sau ue)"; exit 1 ;; esac
[[ -z ${REPETITII:-} || $REPETITII =~ ^[1-9][0-9]*$ ]] || { log "EROARE: REPETITII=$REPETITII (un numar >= 1)"; exit 1; }
case "$TRAFIC" in poisson) DOSAR=$ETAPA ;; flora) DOSAR=${ETAPA}_traficflora ;;
  *) log "EROARE: TRAFIC=$TRAFIC (poisson sau flora)"; exit 1 ;; esac
command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
[[ -f "$FLORA_SRC/libflora.so" ]] || { log "EROARE: lipseste $FLORA_SRC/libflora.so (cd $FLORA_SRC && make MODE=release -j12)"; exit 1; }
for f in LoRa/NetworkServerApp.cc LoRa/LoRaMac.cc LoRa/LoRaGWMac.cc LoRa/LoRaRadio.cc LoRa/LoRaGWRadio.cc LoRaApp/SimpleLoRaApp.cc LoRaApp/SimpleLoRaApp.h; do
  [[ "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/$f" ]] || { log "EROARE: $f e mai nou decat libflora.so; reconstruiti biblioteca"; exit 1; }
done
grep -q "minIntervalPerSF" "$FLORA_SRC/LoRaApp/SimpleLoRaApp.ned" \
  || { log "EROARE: biblioteca nu are parametrul minIntervalPerSF (SimpleLoRaApp.ned)"; exit 1; }
grep -q "deferFsmEntryActions" "$FLORA_SRC/LoRa/LoRaMac.ned" \
  || { log "EROARE: biblioteca nu are parametrul deferFsmEntryActions (LoRaMac.ned)"; exit 1; }
[[ "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/LoRa/LoRaMac.h" ]] \
  || { log "EROARE: LoRa/LoRaMac.h e mai nou decat libflora.so; reconstruiti biblioteca"; exit 1; }

python3 "$TOPO_DIR/gen_garlisi.py" || exit 1

run_one() {
  local nume=$1 r=$2 ini lf
  ini="garlisi_${DOSAR}_${nume}.ini"
  lf="$REZ/$DOSAR/logs/${nume}-rep$r.log"
  if [[ "${REIA:-0}" == "1" ]] && grep -qs "Calling finish()" "$lf" && ! grep -qs "SIGINT or SIGTERM received" "$lf"; then
    return 0
  fi
  rm -f "$REZ/$DOSAR/${nume}-rep$r.sca" "$REZ/$DOSAR/${nume}-rep$r.vec" "$REZ/$DOSAR/${nume}-rep$r.vci"
  # GNU time: varful de memorie (KB) in logs/<nume>-rep<k>.mem, pentru planificarea urmatoarelor etape
  if /usr/bin/time -f "%M" -o "${lf%.log}.mem" opp_run -u Cmdenv -c General -r "$r" -f "$INI_DIR/$ini" \
       -n "$NED_PATH" -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" > "$lf" 2>&1; then
    echo "[$(date '+%H:%M:%S')] ok   $nume rep $r"
  else
    echo "[$(date '+%H:%M:%S')] ESEC $nume rep $r (jurnal: $lf)"
  fi
}
export -f run_one
export FLORA_SRC INET_SRC NED_PATH REZ ETAPA TRAFIC DOSAR REIA INI_DIR

# lista rularilor etapei si a traficului: "<nume> <rep>", cele mai lungi (D / T, pachete pe ED) intai; fiecare
# ini trebuie sa aiba exact numarul de repetitii din garlisi_rulari.tsv (opp_run -q runs)
cd "$INI_DIR" || exit 1
joburi=$(mktemp); tot=$(mktemp)
cron_la_iesire 'rm -f "$joburi" "$tot"'
# (bucla scrie intr-un fisier, nu intr-un pipe: altfel exit-ul din ea n-ar opri scriptul)
while IFS=$'\t' read -r etapa trafic dosar nume regim brat rata T D B reps; do
  [[ "$etapa" == "$ETAPA" && "$trafic" == "$TRAFIC" ]] || continue
  if [[ -n ${NUME:-} && ",$NUME," != *",$nume,"* ]]; then continue; fi
  ini="garlisi_${dosar}_${nume}.ini"
  [[ -f "$ini" ]] || { log "EROARE: lipseste examples/$ini"; exit 1; }
  n=$(opp_run -s -u Cmdenv -c General -f "$ini" -n "$NED_PATH" -q runs 2>/dev/null | grep -c '^Run [0-9]')
  [[ "$n" == "$reps" ]] || { log "EROARE: $ini are $n rulari, nu $reps"; exit 1; }
  nrep=$reps
  [[ -n ${REPETITII:-} ]] && (( REPETITII < reps )) && nrep=$REPETITII
  for ((r = 0; r < nrep; r++)); do   # varful estimat (antetul): N mii de transmisii, 150 + 5 N + 0,0175 N^2 MB
    awk -v d="$D" -v t="$T" -v b="$brat" -v n="$nume" -v r="$r" 'BEGIN {
      N = 268 * d / t / 1000 * (b == "static" ? 1 : 1.3)
      printf "%.0f %s %s %d\n", 150 + 5 * N + 0.0175 * N * N, d, n, r }'
  done
done < <(tail -n +2 "$RULARI") > "$tot"
sort -k1,1nr "$tot" > "$joburi"   # "<varf_mb> <durata_s> <nume> <rep>", cea mai grea intai
[[ -s "$joburi" ]] || { log "EROARE: nicio rulare pentru ETAPA=$ETAPA TRAFIC=$TRAFIC${NUME:+ NUME=$NUME}"; exit 1; }

log "garlisi $ETAPA, trafic $TRAFIC (FLoRa): $(wc -l < "$joburi") rulari, cel mult $JOBS in paralel, bugetul de" \
    "memorie $MEM_MB MB, iesiri in $REZ/$DOSAR, REIA=${REIA:-0}${NUME:+, NUME=$NUME}${REPETITII:+, REPETITII=$REPETITII}"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  awk '{ n[$3]++; m[$3] = $1 } END { for (k in n) printf "%7d %4d MB varf estimat  %s\n", n[k], m[k], k }' "$joburi" \
    | sort -k2,2nr
  exit 0
fi
mkdir -p "$REZ/$DOSAR/logs"
CRON_DIR=$REZ/$DOSAR    # durata etapei si a fiecarei rulari (joblog_*.tsv) langa rezultate
python3 /home/andrei/dev/scripturi/tools/planificator_memorie.py --jobs "$JOBS" --mem-mb "$MEM_MB" \
  --joblog "$(cron_joblog rulari)" --comanda 'run_one {1} {2}' --jurnal "$REZ/$DOSAR/logs/{1}-rep{2}.log" \
  < "$joburi"
# varful masurat al fiecarei rulari terminate, langa estimare
for f in "$REZ/$DOSAR"/logs/*.mem; do
  [[ -s $f ]] && printf '%s\t%s\n' "$(basename "${f%.mem}")" "$(( $(tail -1 "$f") / 1024 ))"
done > "$REZ/$DOSAR/memorie_mb.tsv" 2>/dev/null
log "terminat (rularile esuate apar mai sus cu ESEC)"
python3 /home/andrei/dev/scripturi/tools/verifica_parametri/verifica.py garlisi --sim flora --etapa "$ETAPA" \
  --trafic "$TRAFIC" || log "ATENTIE: verificarea parametrilor a gasit probleme (raportul de mai sus)"
log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis garlisi --etapa $ETAPA --trafic $TRAFIC\""
