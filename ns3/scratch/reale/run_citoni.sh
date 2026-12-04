#!/usr/bin/env bash
# Citoni et al., IEEE Sensors J. 22(17), 2022: desfasurarea reala din Glasgow (20 ED, 15 GW, ~3,5 saptamani,
# Tabelele I-II) reprodusa in ns-3 cu scratch/reale/reale.cc. Topologia e reconstruita (harta autorilor nu mai
# exista): scripturi/ned_topology/gen_citoni.py scrie citoni/topologie_{grupuri,tabel}.csv (documente/CITONI_RECONSTRUCTIE.md).
# Canalul celui mai bun lant din Tabelul III: log-distance de regresie (gamma 1,819, PL0 79,063 dB la 1 m, din
# receptiile GW 11), Rayleigh pe cadru (Nakagami m = 1), umbrirea corelata a modulului lorawan cu sigma 4 dB
# (varfurile trase determinist, samanta = repetitia + 1: aceeasi realizare ca in FLoRa, omnet/flora_reala).
#
# Brate (ARME=..., cu virgule; implicit toate):
#   citoni    simularea autorilor cat se poate de exact: traficul grupurilor literal (oprit dupa orele din
#             Tabelul I), sensibilitatea GW SX1301 a ns-3 original (-130 ... -142,5 dBm), AdrComponent ns-3
#             (maximul SNR pe 20 de cadre, fara marja, cadenta originala), 8 canale, 1 % pe subbanda; dupa prima
#             LinkAdrReq ED-ul ramane pe canalele 0-2 (masca ns-3). Tinta: Fig. 5 si 21,3 % din Tabelul III
#   citonitabel  la fel, cu traficul real al fiecarui ED (Tabelul I: ritmul si numarul de pachete)
#   real      cel mai aproape de desfasurare: traficul Tabelului I, 0,125 % pe fiecare canal (biblioteca TTN a
#             The Things Uno), serverul pastreaza toate cele 8 canale
#   zero      citoni fara pierderi de propagare (Tabelul III: 25,14 %)
#   regfara   citoni fara fading si fara umbrire (Tabelul III: 37,13 %)
#   faraadr   real fara ADR (SF12, 14 dBm tot timpul; autorii recomanda comparatia fara ADR)
#   xflora    perechea rularii FLoRa xflora: traficul Tabelului I, sensibilitatea FLoRa (-124 ... -137 dBm),
#             ADR-ul serverului FLoRa (FloraAdrComponent, max, marja 15 dB) si revenirea din ED a FLoRa, fara LDRO
#   xfaraadr  perechea rularii FLoRa xfaraadr (ADR oprit)
# Etape (ETAPA=...; implicit proba):
#   proba     toate bratele, repetitia 0, prima zi (--durata=86400): cateva secunde pe brat
#   complet   toate bratele, 5 repetitii (rngRun si samanta umbririi = repetitia + 1), toata durata (~25 de zile)
#
# Variabile (NUME=valoare, merge si din PowerShell):
#   JOBS        procese in paralel (implicit 6)
#   ARME        numai aceste brate, cu virgule
#   REPS        repetitiile, cu virgule (implicit 0 la proba, 0..4 la complet)
#   REIA=1      sare peste rularile care au deja <brat>-rep<k>_ed.csv
#   DRY_RUN=1   arata comenzile si iese
#   SKIP_BUILD=1  nu mai compileaza (./ns3 build reale)
# Iesirile: ~/dev/rezultate/ns3/citoni/<etapa>/<brat>-rep<k>_{ed,gw_ed,gw,parametri}.csv, jurnalele in logs/;
# durata etapei si a fiecarei rulari: durate.tsv si joblog_*.tsv (cronometru.sh).
# Analiza: bash -c "cd ~/dev/scripturi && python3 -m lora_analysis citoni --etapa <etapa>"
#
# Folosire:
#   bash ~/dev/ns3/ns-3-dev/scratch/reale/run_citoni.sh ETAPA=proba
#   bash ~/dev/ns3/ns-3-dev/scratch/reale/run_citoni.sh ETAPA=complet REIA=1
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
NS3=/home/andrei/dev/ns3/ns-3-dev
TOPO=$NS3/scratch/reale/citoni
REZ=/home/andrei/dev/rezultate/ns3/citoni
ETAPA=${ETAPA:-proba}
JOBS=${JOBS:-6}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$ETAPA" in
  proba) REPS_IMPLICIT=0; DURATA=86400 ;;
  complet) REPS_IMPLICIT=0,1,2,3,4; DURATA=0 ;;
  *) log "EROARE: ETAPA=$ETAPA (proba sau complet)"; exit 1 ;;
esac
TOATE="citoni citonitabel real zero regfara faraadr xflora xfaraadr"
ARME=${ARME:-$TOATE}; ARME=${ARME//,/ }
REPS=${REPS:-$REPS_IMPLICIT}; REPS=${REPS//,/ }

brat_of() {
  local citoni="--pierdere=logdist --exponent=1.819 --L0=79.063 --rayleigh=true --umbrire=4"
  citoni="$citoni --sensibilitateGw=sx1301 --adr=ns3 --marjaAdr=0 --cadentaTtn=false"
  citoni="$citoni --canale=8 --ciclu=subbanda --pastreazaCanale=false"
  local real="--topologie=$TOPO/topologie_tabel.csv ${citoni/--pastreazaCanale=false/--pastreazaCanale=true}"
  real=${real/--ciclu=subbanda/--ciclu=canal}
  local xflora="--topologie=$TOPO/topologie_tabel.csv --pierdere=logdist --exponent=1.819 --L0=79.063"
  xflora="$xflora --rayleigh=true --umbrire=4 --sensibilitateGw=flora --adr=flora --marjaAdr=15"
  xflora="$xflora --backoffFlora=true --canale=8 --ciclu=canal --pastreazaCanale=true --ldroAuto=false"
  case $1 in
    citoni) echo "--topologie=$TOPO/topologie_grupuri.csv $citoni" ;;
    citonitabel) echo "--topologie=$TOPO/topologie_tabel.csv $citoni" ;;
    real) echo "$real" ;;
    zero) local z=${citoni/--pierdere=logdist/--pierdere=zero}; echo "--topologie=$TOPO/topologie_grupuri.csv ${z/--rayleigh=true --umbrire=4/--rayleigh=false --umbrire=0}" ;;
    regfara) echo "--topologie=$TOPO/topologie_grupuri.csv ${citoni/--rayleigh=true --umbrire=4/--rayleigh=false --umbrire=0}" ;;
    faraadr) echo "${real/--adr=ns3/--adr=fara}" ;;
    xflora) echo "$xflora" ;;
    xfaraadr) echo "${xflora/--adr=flora/--adr=fara}" ;;
  esac
}
for b in $ARME; do
  [[ -n "$(brat_of "$b")" ]] || { log "EROARE: bratul $b ($TOATE)"; exit 1; }
done
COMUN="--sarcina=10 --sfInitial=12 --tpInitial=14 --codingRate=1 --durata=$DURATA"
for f in topologie_grupuri.csv topologie_tabel.csv; do
  [[ -s "$TOPO/$f" ]] || { log "EROARE: lipseste $TOPO/$f (python3 ~/dev/scripturi/ned_topology/gen_citoni.py)"; exit 1; }
done

cd "$NS3" || exit 1
if [[ "${SKIP_BUILD:-0}" != "1" && "${DRY_RUN:-0}" != "1" ]]; then
  ./ns3 build reale > "$NS3/build_reale.log" 2>&1 || { log "EROARE: compilarea a esuat ($NS3/build_reale.log)"; exit 1; }
fi
BIN=$(find "$NS3/build/scratch/reale" -maxdepth 1 -type f -name 'ns*-reale-optimized' | head -1)
[[ -x "$BIN" ]] || { log "EROARE: lipseste binarul reale (./ns3 build reale)"; exit 1; }

run_one() {   # repetitia k: rngRun = samanta umbririi = k + 1
  local brat=$1 rep=$2
  local pref="$REZ/$ETAPA/${brat}-rep${rep}" lf="$REZ/$ETAPA/logs/${brat}-rep${rep}.log"
  if [[ "${REIA:-0}" == "1" && -s "${pref}_ed.csv" ]]; then
    return 0
  fi
  rm -f "${pref}"_{ed,gw_ed,gw,parametri}.csv
  # shellcheck disable=SC2046,SC2086
  if "$BIN" $(brat_of "$brat") $COMUN --rngRun=$((rep + 1)) --samantaUmbrire=$((rep + 1)) --iesire="$pref" \
       > "$lf" 2>&1 && [[ -s "${pref}_ed.csv" ]]; then
    echo "[$(date '+%H:%M:%S')] ok   ${brat}-rep${rep}: $(grep '^reale:' "$lf" | cut -d';' -f2-)"
  else
    echo "[$(date '+%H:%M:%S')] ESEC ${brat}-rep${rep} (jurnal: $lf)"
  fi
}
export -f run_one brat_of
export BIN REZ ETAPA COMUN REIA TOPO

lista=$(mktemp)
cron_la_iesire 'rm -f "$lista"'
for b in $ARME; do
  for rep in $REPS; do
    echo "$b $rep" >> "$lista"
  done
done
mkdir -p "$REZ/$ETAPA/logs"
CRON_DIR=$REZ/$ETAPA    # durata etapei si a fiecarei rulari (joblog_*.tsv) langa rezultate
log "citoni ns-3 $ETAPA: bratele {$ARME}, repetitiile {$REPS}, $(wc -l < "$lista") rulari ($JOBS in paralel)," \
    "REIA=${REIA:-0}, durata ${DURATA} s (0 = toata)"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  while read -r b rep; do
    echo "  $BIN $(brat_of "$b") $COMUN --rngRun=$((rep + 1)) --samantaUmbrire=$((rep + 1))" \
         "--iesire=$REZ/$ETAPA/${b}-rep${rep}"
  done < "$lista"
  exit 0
fi
parallel -j "$JOBS" --no-notice --joblog "$(cron_joblog rulari)" --colsep ' ' run_one {1} {2} :::: "$lista"
log "terminat (rularile esuate apar mai sus cu ESEC)"
log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis citoni --etapa $ETAPA\""
