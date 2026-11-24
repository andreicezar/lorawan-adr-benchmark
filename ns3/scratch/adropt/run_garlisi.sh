#!/usr/bin/env bash
# Scenariul Garlisi et al., IEEE Trans. Wireless Commun. 20(3), 2021 (268 de contoare de apa, un GW), in ns-3.
# Specificatia: ~/dev/documente/SCENARIU_GARLISI.md (aprobata 2026-11-17). Pereche FLoRa:
# ~/dev/omnet/flora/simulations/ruleaza_garlisi.sh, cu aceleasi nume de rulari si aceleasi cifre.
#
# Regula scenariului: fiecare optiune a lui adropt.cc e data explicit, nu numai cele schimbate. La pornire,
# rulatorul compara lista lui cu optiunile din sursa (cmd.AddValue) si se opreste daca lipseste vreuna, apoi
# trece prima linie de comanda a fiecarui brat prin binar cu --PrintHelp la sfarsit: ns-3 citeste si verifica
# toate optiunile, apoi iese fara sa simuleze. Raman nedate, cu implicitul lor stiut: --meanSnrDb si
# --edGwDistanceM (NaN = modul oprit; linia de comanda ns-3 nu primeste „nan”) si optiunile al caror implicit e
# gol, cand vrem gol: --fecDropPattern, --frameLogFile, --attributeDumpFile in afara probei (ns-3 respinge
# „--optiune=” fara valoare; proba din 2026-11-17 s-a oprit asa). Atributele care nu sunt optiuni se salveaza in
# proba (--attributeDumpFile, ConfigStore) si se verifica cu scripturi/tools/verifica_parametri.
#
# Rularile vin din scripturi/ned_topology/garlisi_rulari.tsv (gen_garlisi.py, rulat aici): numele
# <regim>_<brat>_r<rata>, intervalul mediu T, durata D si bugetul ADRopt 0,01 x T, aceleasi cifre ca in
# ini-urile FLoRa. Topologia: scripturi/ned_topology/garlisi_topologie.csv (pozitiile, SF-ul P1, 14 dBm).
#
# Etape (ETAPA=...; implicit proba):
#   proba     16 rulari: toate bratele, ratele 18 si 8000 de pachete pe zi pe ED, o repetitie; cu salvarea
#             atributelor (<nume>-rep0_atribute.txt)
#   lucrare   regimul „ca in lucrare” (fara ciclu de functionare, un canal): alocarea statica, 9 rate x 3 = 27
#   ue        regimul UE (1 %, trei canale): 7 brate x 9 rate x 3 repetitii = 189
# Traficul (TRAFIC=...; implicit poisson; G9, hotararea din 2026-11-17):
#   poisson   ca lucrarea: intervale exponential(T) fara minim (--traffic=poisson; FLoRa minIntervalPerSF = false)
#   flora     minimul pe SF al SimpleLoRaApp din FLoRa, 7,808 ... 171,2128 s (--traffic=flora)
# Bratele (P5): static, adrstd (ADR-TTN, 15 dB, NbTrans 1-3), adropt_limita (PERmax 0,01), adropt_limita_marja
# (+ eta 8), adropt_limita_putere (+ puterea, garda r 0,3, regula lucrarii), adropt_limita_per03 (PERmax 0,3),
# adropt_limita_per03_prag (+ t 0,05). Bratul static are bitul ADR al ED-urilor oprit (--edAdrBit=false, G10:
# fara ADRACKReq si fara revenire, ca FLoRa cu evaluateADRinNode = false); bratele dinamice il au si au revenirea
# ADR din ED ca in FLoRa (--floraAdrBackoff, pereche cu evaluateADRinNode = true). Repetitia k: rngRun = k + 1.
#
# Variabile (NUME=valoare, merge si din PowerShell):
#   JOBS        procese in paralel (implicit 8)
#   NUME        numai aceste rulari, cu virgule (de ex. NUME=lucrare_static_r18)
#   REIA=1      sare peste rularile care au deja CSV-ul
#   DRY_RUN=1   arata rularile si prima linie de comanda, apoi iese
#   SKIP_BUILD=1  nu mai compileaza (./ns3 build adropt)
# Iesirile: ~/dev/rezultate/ns3/garlisi/<etapa>[_traficflora]/<nume>-rep<k>.csv (+ _nodes.csv, _der.csv cu cele
# doua jumatati si pachetele generate, _edcfg.csv cu schimbarile de SF / putere, .cmd cu linia de comanda);
# jurnalele in logs/; durata etapei si a fiecarei rulari: durate.tsv si joblog_*.tsv (cronometru.sh).
# Dupa rulari: verificarea parametrilor (scripturi/tools/verifica_parametri) si analiza:
#   bash -c "cd ~/dev/scripturi && python3 -m lora_analysis garlisi --etapa <etapa> --trafic <trafic>"
#
# Folosire:
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_garlisi.sh ETAPA=proba DRY_RUN=1
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_garlisi.sh ETAPA=proba
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_garlisi.sh ETAPA=proba TRAFIC=flora
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_garlisi.sh ETAPA=lucrare
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_garlisi.sh ETAPA=ue REIA=1
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
NS3=/home/andrei/dev/ns3/ns-3-dev
TOPO_DIR=/home/andrei/dev/scripturi/ned_topology
RULARI=$TOPO_DIR/garlisi_rulari.tsv
TOPO=$TOPO_DIR/garlisi_topologie.csv
REZ=/home/andrei/dev/rezultate/ns3/garlisi
ETAPA=${ETAPA:-proba}
TRAFIC=${TRAFIC:-poisson}
JOBS=${JOBS:-8}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$ETAPA" in proba|lucrare|ue) ;; *) log "EROARE: ETAPA=$ETAPA (proba, lucrare sau ue)"; exit 1 ;; esac
case "$TRAFIC" in poisson) DOSAR=$ETAPA ;; flora) DOSAR=${ETAPA}_traficflora ;;
  *) log "EROARE: TRAFIC=$TRAFIC (poisson sau flora)"; exit 1 ;; esac
# generatorul scrie numai ce s-a schimbat, printr-un fisier temporar: merge si cat ruleaza FLoRa
python3 "$TOPO_DIR/gen_garlisi.py" > /dev/null || { log "EROARE: gen_garlisi.py"; exit 1; }
for f in "$RULARI" "$TOPO"; do
  [[ -s "$f" ]] || { log "EROARE: lipseste $f (cd $TOPO_DIR && python3 gen_garlisi.py)"; exit 1; }
done

# Optiunile date de rulator (46 comune + 10 pe brat) si cele doua lasate nedate; trebuie sa fie exact cele din sursa.
OPT_COMUNE="nDevices nGateways distanceBetweenNodes simTime pktInterval pktSize initialSF initialTP
pathLossExponent refDistance refLoss fadingModel rayleighDopplerHz rayleighOscillators useNakagami historyRange
deviceMargin fec fecRedundancy fecWindow fecDropPattern outputFile frameLogFile derSeriesFile derSeriesBin
edConfigLogFile shadowingSigmaDb topologyFile adrTxPowerStepDbm adrFallbackKeepTxPower adrDecisionPeriod
adrAlwaysSendDecision adrDutyCycleBudget adrDutyCyclePayload adrTtnCadence traffic singleChannel noDutyCycle
gwHeight floraTxPowerTable floraAdrAverage codingRate autoLdro attributeDumpFile rngSeed rngRun"
OPT_BRAT="enableAdr adrType perMax optimizeTxPower adrMarginEta adrTxPowerPerRatio adrNbTransFloorPer
adrTxPowerPaperRule floraAdrBackoff edAdrBit"
OPT_NEDATE="meanSnrDb edGwDistanceM"
sursa=$(grep -oE 'cmd\.AddValue\("[A-Za-z0-9_]+"' "$NS3/scratch/adropt/adropt.cc" | sed -E 's/.*"([^"]+)"/\1/' | sort)
lista=$(echo $OPT_COMUNE $OPT_BRAT $OPT_NEDATE | tr ' ' '\n' | sort)
if [[ "$sursa" != "$lista" ]]; then
  log "EROARE: optiunile rulatorului difera de cele din adropt.cc:"
  diff <(echo "$lista") <(echo "$sursa") | sed 's/^</  numai in rulator:/; s/^>/  numai in adropt.cc:/' | grep -v '^[0-9]'
  exit 1
fi

cd "$NS3" || exit 1
if [[ "${SKIP_BUILD:-0}" != "1" && "${DRY_RUN:-0}" != "1" ]]; then
  ./ns3 build adropt > "$NS3/build_adropt.log" 2>&1 || { log "EROARE: compilarea a esuat ($NS3/build_adropt.log)"; exit 1; }
fi
BIN=$(find "$NS3/build/scratch/adropt" -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -x "$BIN" ]] || { log "EROARE: lipseste binarul adropt (./ns3 build adropt)"; exit 1; }
[[ "$BIN" -nt "$NS3/scratch/adropt/adropt.cc" ]] || { log "EROARE: binarul e mai vechi decat adropt.cc (fara SKIP_BUILD=1)"; exit 1; }

# Optiunile unui brat (P5). Implicitele lui adropt.cc sunt scrise explicit acolo unde bratul nu le foloseste.
opt_brat() {
  local s="--perMax=0.01 --optimizeTxPower=false --adrMarginEta=0 --adrTxPowerPerRatio=1 --adrNbTransFloorPer=1"
  s="$s --adrTxPowerPaperRule=false"
  local d="--enableAdr=true --floraAdrBackoff=true --edAdrBit=true"
  case $1 in
    static) echo "--enableAdr=false --adrType=ns3::AdrOptComponent --floraAdrBackoff=false --edAdrBit=false $s" ;;
    adrstd) echo "$d --adrType=ns3::AdrComponent $s" ;;
    adropt_limita) echo "$d --adrType=ns3::AdrOptComponent $s" ;;
    adropt_limita_marja) echo "$d --adrType=ns3::AdrOptComponent --perMax=0.01 --optimizeTxPower=false
      --adrMarginEta=8 --adrTxPowerPerRatio=1 --adrNbTransFloorPer=1 --adrTxPowerPaperRule=false" ;;
    adropt_limita_putere) echo "$d --adrType=ns3::AdrOptComponent --perMax=0.01 --optimizeTxPower=true
      --adrMarginEta=0 --adrTxPowerPerRatio=0.3 --adrNbTransFloorPer=1 --adrTxPowerPaperRule=true" ;;
    adropt_limita_per03) echo "$d --adrType=ns3::AdrOptComponent --perMax=0.3 --optimizeTxPower=false
      --adrMarginEta=0 --adrTxPowerPerRatio=1 --adrNbTransFloorPer=1 --adrTxPowerPaperRule=false" ;;
    adropt_limita_per03_prag) echo "$d --adrType=ns3::AdrOptComponent --perMax=0.3 --optimizeTxPower=false
      --adrMarginEta=0 --adrTxPowerPerRatio=1 --adrNbTransFloorPer=0.05 --adrTxPowerPaperRule=false" ;;
    *) return 1 ;;
  esac
}

# Linia de comanda a unei rulari, o optiune pe linie (scrisa in <nume>-rep<k>.cmd)
comanda() {
  local nume=$1 regim=$2 brat=$3 T=$4 D=$5 B=$6 rep=$7
  local out="$REZ/$DOSAR/$nume-rep$rep" unul="false" atr=""
  [[ $regim == lucrare ]] && unul="true"
  [[ $ETAPA == proba ]] && atr="${out}_atribute.txt"
  local jum
  jum=$(python3 -c "print('%.10g' % ($D / 2.0))")
  printf '%s\n' \
    --nDevices=268 --nGateways=1 --distanceBetweenNodes=4000 --simTime="$D" --pktInterval="$T" --pktSize=11 \
    --initialSF=12 --initialTP=14 --pathLossExponent=2.9 --refDistance=40 --refLoss=66 --fadingModel=none \
    --rayleighDopplerHz=80 --rayleighOscillators=20 --useNakagami=false --historyRange=20 --deviceMargin=15 \
    --fec=false --fecRedundancy=2 --fecWindow=32 --fecDropPattern= --outputFile="$out.csv" --frameLogFile= \
    --derSeriesFile="${out}_der.csv" --derSeriesBin="$jum" --edConfigLogFile="${out}_edcfg.csv" \
    --shadowingSigmaDb=2.449 --topologyFile="$TOPO" --adrTxPowerStepDbm=2 --adrFallbackKeepTxPower=true \
    --adrDecisionPeriod=20 --adrAlwaysSendDecision=true --adrDutyCycleBudget="$B" --adrDutyCyclePayload=20 \
    --adrTtnCadence=true --traffic="$TRAFIC" --singleChannel="$unul" --noDutyCycle="$unul" --gwHeight=0 \
    --floraTxPowerTable=false --floraAdrAverage=false --codingRate=1 --autoLdro=true --attributeDumpFile="$atr" \
    --rngSeed=1 --rngRun=$((rep + 1)) | grep -v -E '^--[A-Za-z0-9_]+=$'   # goale = implicitul gol, nedate
  # shellcheck disable=SC2046
  printf '%s\n' $(opt_brat "$brat")
}

run_one() {
  local nume=$1 regim=$2 brat=$3 T=$4 D=$5 B=$6 rep=$7
  local out="$REZ/$DOSAR/$nume-rep$rep" lf="$REZ/$DOSAR/logs/$nume-rep$rep.log"
  if [[ "${REIA:-0}" == "1" && -s "$out.csv" ]]; then
    return 0
  fi
  rm -f "$out.csv" "${out}_nodes.csv" "${out}_der.csv" "${out}_edcfg.csv" "${out}_atribute.txt"
  comanda "$@" > "$out.cmd"
  local -a args
  mapfile -t args < "$out.cmd"
  if "$BIN" "${args[@]}" > "$lf" 2>&1 && [[ -s "$out.csv" ]]; then
    echo "[$(date '+%H:%M:%S')] ok   $nume rep $rep"
  else
    echo "[$(date '+%H:%M:%S')] ESEC $nume rep $rep (jurnal: $lf)"
  fi
}
export -f run_one comanda opt_brat
export BIN REZ ETAPA TRAFIC DOSAR TOPO REIA

# lista rularilor etapei si a traficului: "<nume> <regim> <brat> <T> <D> <B> <rep>", cele mai lungi (D / T) intai
# (coloanele tsv: etapa trafic dosar nume regim brat rata T_s durata_s buget_s repetitii)
joburi=$(mktemp)
cron_la_iesire 'rm -f "$joburi"'
awk -F'\t' -v e="$ETAPA" -v t="$TRAFIC" -v n="${NUME:-}" '
  BEGIN { k = split(n, a, ","); for (i = 1; i <= k; i++) vrem[a[i]] = 1 }
  NR > 1 && $1 == e && $2 == t && (k == 0 || ($4 in vrem)) {
    for (r = 0; r < $11; r++) printf "%.0f %s %s %s %s %s %s %d\n", $9 / $8, $4, $5, $6, $8, $9, $10, r
  }' "$RULARI" | sort -k1,1nr | cut -d' ' -f2- > "$joburi"
[[ -s "$joburi" ]] || { log "EROARE: nicio rulare pentru ETAPA=$ETAPA TRAFIC=$TRAFIC${NUME:+ NUME=$NUME}"; exit 1; }
for b in $(cut -d' ' -f3 "$joburi" | sort -u); do
  opt_brat "$b" > /dev/null || { log "EROARE: bratul $b nu are optiuni in rulator"; exit 1; }
done
# ns-3 citeste toata linia de comanda a primei rulari din fiecare brat si regim; --PrintHelp la sfarsit il face
# sa iasa fara sa simuleze, dupa ce a verificat fiecare optiune (o optiune respinsa opreste totul aici)
while read -r linie; do
  # shellcheck disable=SC2046
  mapfile -t args < <(comanda $linie)
  if ! "$BIN" "${args[@]}" --PrintHelp > /tmp/garlisi_cmdline_$$.txt 2>&1 \
      || grep -q "Invalid command-line argument" /tmp/garlisi_cmdline_$$.txt; then
    log "EROARE: ns-3 respinge linia de comanda pentru ${linie%% *}: $(grep -m1 -i invalid /tmp/garlisi_cmdline_$$.txt)"
    rm -f /tmp/garlisi_cmdline_$$.txt; exit 1
  fi
done < <(awk '!vazut[$2 " " $3]++' "$joburi")
rm -f /tmp/garlisi_cmdline_$$.txt
log "liniile de comanda: citite si acceptate de ns-3 (--PrintHelp, fara simulare)"
log "garlisi $ETAPA, trafic $TRAFIC (ns-3): $(wc -l < "$joburi") rulari, $JOBS in paralel, iesiri in $REZ/$DOSAR," \
    "REIA=${REIA:-0}${NUME:+, NUME=$NUME}"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  cut -d' ' -f1,3 "$joburi" | sort | uniq -c
  log "prima linie de comanda ($(head -1 "$joburi" | cut -d' ' -f1), rep 0):"
  # shellcheck disable=SC2046
  comanda $(head -1 "$joburi") | tr '\n' ' '; echo
  n=$(comanda $(head -1 "$joburi") | sed -E 's/^--([^=]+)=.*/\1/' | sort -u | wc -l)
  log "optiuni date: $n din $(echo "$sursa" | wc -l) (nedate: $OPT_NEDATE, NaN; si cele cu implicitul gol, cand vrem gol)"
  exit 0
fi
mkdir -p "$REZ/$DOSAR/logs"
CRON_DIR=$REZ/$DOSAR    # durata etapei si a fiecarei rulari (joblog_*.tsv) langa rezultate
parallel -j "$JOBS" --no-notice --joblog "$(cron_joblog rulari)" --colsep ' ' \
  run_one {1} {2} {3} {4} {5} {6} {7} :::: "$joburi"
log "terminat (rularile esuate apar mai sus cu ESEC)"
python3 /home/andrei/dev/scripturi/tools/verifica_parametri/verifica.py garlisi --sim ns3 --etapa "$ETAPA" \
  --trafic "$TRAFIC" || log "ATENTIE: verificarea parametrilor a gasit probleme (raportul de mai sus)"
log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis garlisi --etapa $ETAPA --trafic $TRAFIC\""
