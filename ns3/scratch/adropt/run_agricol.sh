#!/usr/bin/env bash
# Scenariul agricol din Yascaribay et al., Agriculture 12(6):786, 2022, in ns-3, fata de FLoRa pe acelasi camp:
#   - campul (pozitiile ED, SF / TP initiale) e cel al rularii FLoRa fara ADR cu acelasi caz si N, exportat de
#     python3 -m lora_analysis agricol_ns3 --camp (rulat aici; rularile FLoRa fara ADR trebuie sa existe);
#   - canalul e determinist, ca in FLoRa (decizia utilizatorului 2026-10-16): pierdere dupa distanta, fara
#     umbrire si fara fading; formula FLoRa scrisa ca log-distance cu d0 = 1 m, pentru ca ns-3 nu mai atenueaza
#     sub d0 (Oulu sigma 0: 57,35 dB la 1 m, n 2,32; Hata: 21,9 dB la 1 m, n 3,52); GW la sol (FLoRa e in plan);
#   - traficul FLoRa (exponential(1000 s), retras sub intervalul minim al SF-ului), un canal, fara ciclu de
#     functionare la ED (902-928 MHz), durata cadrului ca in FLoRa (14 B aplicatie + 13 B LoRaWAN = 27 B =
#     17 B antet FLoRa + 10 B; CR 4/8; fara LDRO);
#   - ADR-ul din articol: ns3::FloraAdrComponent (ADR-ul serverului FLoRa 1.0.0, max / avg), puterile pe grila
#     FLoRa {14, 11, 8, 5, 2} dBm, revenirea din ED ca in FLoRa (FloraAdrBackoff); SNIR-ul ca SNIR-ul minim
#     FLoRa: zgomot = sensibilitatea SF + interferenta maxima pe canal, de orice SF, masurata la GW.
# Raman ale ns-3: captura si interferenta (articolul 1), calea comenzii si ferestrele RX (D1-D9 din
# documente/DIFERENTE_DE_MODEL_DOWNLINK.md), modelul de energie.
#
# Etape (ETAPA=...; implicit proba); fiecare cere intai rularile FLoRa fara ADR ale etapei (campurile):
#   proba     N = 100: 3 rulari pe caz, cateva secunde
#   validare  N = 100 ... 1000 (pas 100): 30 de rulari pe caz
#   articol   scenariul articolului: N = 100 (grila din Fig. 9) ... 1000, 5 repetitii, toate cele trei cazuri
#             = 450 de rulari (~1,5 h, estimat din validare); proba: NS=100
#   exemple   exemplele FLoRa 1.0.0 (pozitiile, SF / TP si GW-urile lor), N = 100 si 1000 (cu 2 GW numai 1000),
#             5 repetitii = 90 de rulari; propagarea lor, LoRaLogNormalShadowing (127,41 dB la 40 m, gamma 2,08),
#             scrisa ca log-distance cu d0 = 1 m (94,087 dB), cu umbrirea lor (sigma 3,57 dB, trasa pe cadru)
#             sau fara; proba: NS=100
# Cazuri (CAZURI=..., cu virgule): ideal = oulu0_gw1, rural = hata_gw1, rural2 = hata_gw2a (implicit ideal;
#   articol: toate trei); exemple: ex357 = lns357_gw1e, ex0 = lns0_gw1e, ex357gw2 = lns357_gw2e, ex0gw2 =
#   lns0_gw2e (implicit toate patru)
# Brate: faraadr, adrflora (ADR FLoRa max), adrfloraavg (ADR FLoRa avg). Bitul ADR al ED-urilor e dat explicit
#   (--edAdrBit): oprit in faraadr, ca FLoRa cu evaluateADRinNode = false, pornit in celelalte (2026-12-04)
# Repetitii (REPS=..., cu virgule): campurile FLoRa rep<k>, cu rngRun = k + 1; implicit 0 (proba, validare)
#   sau 0..4 (articol, exemple). Rularile fara camp FLoRa se sar si se numara.
#
# Variabile (NUME=valoare, merge si din PowerShell):
#   JOBS        procese in paralel (implicit 6)
#   NS          numai aceste N, cu virgule (de ex. NS=100)
#   REIA=1      sare peste rularile care au deja CSV-ul
#   DRY_RUN=1   exporta campurile, arata comenzile si iese
#   SKIP_BUILD=1  nu mai compileaza (./ns3 build adropt)
# Iesirile: ~/dev/rezultate/ns3/agricol/<etapa>/<prop>_<gw>_<adr>-n<N>-rep<k>.csv (+ _nodes.csv), jurnalele in
# logs/; durata etapei si a fiecarei rulari: durate.tsv si joblog_*.tsv (cronometru.sh).
# Analiza: bash -c "cd ~/dev/scripturi && python3 -m lora_analysis agricol_ns3 --etapa <etapa>"
#
# Folosire:
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_agricol.sh ETAPA=proba
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_agricol.sh ETAPA=validare REIA=1
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_agricol.sh ETAPA=articol NS=100
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/run_agricol.sh ETAPA=exemple
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
NS3=/home/andrei/dev/ns3/ns-3-dev
REZ=/home/andrei/dev/rezultate/ns3/agricol
ETAPA=${ETAPA:-proba}
JOBS=${JOBS:-6}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$ETAPA" in
  proba) NLISTA="100"; CAZ_IMPLICIT=ideal; REPS_IMPLICIT=0 ;;
  validare) NLISTA="100 200 300 400 500 600 700 800 900 1000"; CAZ_IMPLICIT=ideal; REPS_IMPLICIT=0 ;;
  articol) NLISTA="100 200 300 400 500 600 700 800 900 1000"; CAZ_IMPLICIT=ideal,rural,rural2; REPS_IMPLICIT=0,1,2,3,4 ;;
  exemple) NLISTA="100 1000"; CAZ_IMPLICIT=ex357,ex0,ex357gw2,ex0gw2; REPS_IMPLICIT=0,1,2,3,4 ;;
  *) log "EROARE: ETAPA=$ETAPA (proba, validare, articol sau exemple)"; exit 1 ;;
esac
CAZURI=${CAZURI:-$CAZ_IMPLICIT}; CAZURI=${CAZURI//,/ }
REPS=${REPS:-$REPS_IMPLICIT}; REPS=${REPS//,/ }
[[ -n ${NS:-} ]] && NLISTA=${NS//,/ }
caz_of() {
  case $1 in
    ideal) echo "oulu0 gw1" ;; rural) echo "hata gw1" ;; rural2) echo "hata gw2a" ;;
    ex357) echo "lns357 gw1e" ;; ex0) echo "lns0 gw1e" ;; ex357gw2) echo "lns357 gw2e" ;; ex0gw2) echo "lns0 gw2e" ;;
  esac
}
for c in $CAZURI; do
  [[ -n "$(caz_of "$c")" ]] || { log "EROARE: cazul $c (ideal, rural, rural2; ex357, ex0, ex357gw2, ex0gw2)"; exit 1; }
done
pl_of() {   # propagarea FLoRa ca log-distance cu d0 = 1 m: PL(d) = L0 + 10 n log10(d / 1 m), plus umbrirea pe cadru
  case $1 in
    oulu0) echo "--pathLossExponent=2.32 --refDistance=1 --refLoss=57.35 --shadowingSigmaDb=0" ;;  # 128,95 + 23,2 log10(d/1 km) - 2
    hata) echo "--pathLossExponent=3.52 --refDistance=1 --refLoss=21.9 --shadowingSigmaDb=0" ;;    # 127,5 + 35,2 log10(d/1 km)
    # exemplele FLoRa: 127,41 + 20,8 log10(d / 40 m) = 94,087 + 20,8 log10(d / 1 m); sigma 3,57 dB ca in ele, sau 0
    lns357) echo "--pathLossExponent=2.08 --refDistance=1 --refLoss=94.087 --shadowingSigmaDb=3.57" ;;
    lns0) echo "--pathLossExponent=2.08 --refDistance=1 --refLoss=94.087 --shadowingSigmaDb=0" ;;
  esac
}
adr_of() {
  case $1 in
    faraadr) echo "--enableAdr=false --edAdrBit=false" ;;
    adrflora) echo "--enableAdr=true --edAdrBit=true --adrType=ns3::FloraAdrComponent --floraAdrAverage=false --floraAdrBackoff=true --deviceMargin=15" ;;
    adrfloraavg) echo "--enableAdr=true --edAdrBit=true --adrType=ns3::FloraAdrComponent --floraAdrAverage=true --floraAdrBackoff=true --deviceMargin=15" ;;
  esac
}
COMUN="--simTime=86400 --pktInterval=1000 --pktSize=14 --traffic=flora --singleChannel=true --noDutyCycle=true"
COMUN="$COMUN --gwHeight=0 --floraTxPowerTable=true --codingRate=4 --autoLdro=false --fec=false"
COMUN="$COMUN --fadingModel=none"
BRATE="faraadr adrflora adrfloraavg"

cd "$NS3" || exit 1
if [[ "${SKIP_BUILD:-0}" != "1" && "${DRY_RUN:-0}" != "1" ]]; then
  ./ns3 build adropt > "$NS3/build_adropt.log" 2>&1 || { log "EROARE: compilarea a esuat ($NS3/build_adropt.log)"; exit 1; }
fi
BIN=$(find "$NS3/build/scratch/adropt" -maxdepth 1 -type f -name 'ns*-adropt-optimized' | head -1)
[[ -x "$BIN" ]] || { log "EROARE: lipseste binarul adropt (./ns3 build adropt)"; exit 1; }
( cd /home/andrei/dev/scripturi && python3 -m lora_analysis agricol_ns3 --camp --etape "$ETAPA" ) || exit 1

run_one() {   # repetitia k: campul FLoRa rep<k>, rngRun = k + 1 (repetitia 0 = rularile de pana acum)
  local prop=$1 gw=$2 adr=$3 n=$4 rep=$5
  local nume="${prop}_${gw}_${adr}-n${n}-rep${rep}"
  local out="$REZ/$ETAPA/$nume.csv" lf="$REZ/$ETAPA/logs/$nume.log"
  local topo="$REZ/campuri/$ETAPA/${prop}_${gw}-n${n}-rep${rep}.csv"
  if [[ "${REIA:-0}" == "1" && -s "$out" ]]; then
    return 0
  fi
  if [[ ! -f "$topo" ]]; then
    echo "[$(date '+%H:%M:%S')] ESEC $nume: lipseste campul $topo (rularea FLoRa fara ADR)"
    return 0
  fi
  local ngw
  ngw=$(awk -F, '$1 == "GW" { c++ } END { print c + 0 }' "$topo")
  rm -f "$out" "${out%.csv}_nodes.csv"
  # shellcheck disable=SC2046,SC2086
  if "$BIN" --nDevices="$n" --nGateways="$ngw" --topologyFile="$topo" $(pl_of "$prop") $(adr_of "$adr") \
       $COMUN --rngRun=$((rep + 1)) --outputFile="$out" > "$lf" 2>&1 && [[ -s "$out" ]]; then
    echo "[$(date '+%H:%M:%S')] ok   $nume"
  else
    echo "[$(date '+%H:%M:%S')] ESEC $nume (jurnal: $lf)"
  fi
}
export -f run_one pl_of adr_of
export BIN REZ ETAPA COMUN REIA

lista=$(mktemp)
cron_la_iesire 'rm -f "$lista"'
fara_camp=0
for c in $CAZURI; do
  read -r prop gw <<< "$(caz_of "$c")"
  for adr in $BRATE; do
    for n in $NLISTA; do
      for rep in $REPS; do   # numai unde exista campul FLoRa (exemple: 2 GW numai la N = 1000)
        if [[ -f "$REZ/campuri/$ETAPA/${prop}_${gw}-n${n}-rep${rep}.csv" ]]; then
          echo "$prop $gw $adr $n $rep" >> "$lista"
        else
          fara_camp=$((fara_camp + 1))
        fi
      done
    done
  done
done
sort -k4,4nr -o "$lista" "$lista"
mkdir -p "$REZ/$ETAPA/logs"
CRON_DIR=$REZ/$ETAPA    # durata etapei si a fiecarei rulari (joblog_*.tsv) langa rezultate
log "agricol ns-3 $ETAPA: cazuri {$CAZURI}, repetitiile {$REPS}, $(wc -l < "$lista") rulari ($JOBS in paralel)," \
    "REIA=${REIA:-0}${NS:+, NS=$NS}; $fara_camp sarite fiindca lipseste campul FLoRa"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  while read -r prop gw adr n rep; do
    topo="$REZ/campuri/$ETAPA/${prop}_${gw}-n${n}-rep${rep}.csv"
    echo "  $BIN --nDevices=$n --nGateways=$(awk -F, '$1 == "GW" { c++ } END { print c + 0 }' "$topo" 2>/dev/null)" \
         "--topologyFile=$topo $(pl_of "$prop") $(adr_of "$adr") $COMUN --rngRun=$((rep + 1))" \
         "--outputFile=$REZ/$ETAPA/${prop}_${gw}_${adr}-n${n}-rep${rep}.csv"
  done < "$lista"
  exit 0
fi
parallel -j "$JOBS" --no-notice --joblog "$(cron_joblog rulari)" --colsep ' ' run_one {1} {2} {3} {4} {5} :::: "$lista"
log "terminat (rularile esuate apar mai sus cu ESEC)"
log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis agricol_ns3 --etapa $ETAPA\""
