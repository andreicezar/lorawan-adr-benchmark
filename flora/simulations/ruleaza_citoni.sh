#!/usr/bin/env bash
# Citoni et al., IEEE Sensors J. 22(17), 2022 (Glasgow, 20 ED, 15 GW, ~3,5 saptamani) in FLoRa: perechile
# rularilor ns-3 xflora / xfaraadr din ~/dev/ns3/ns-3-dev/scratch/reale/run_citoni.sh (aceeasi topologie
# reconstruita, acelasi trafic al fiecarui ED din Tabelul I, acelasi canal: log-distance de regresie, Rayleigh pe
# cadru, umbrirea corelata sigma 4 dB cu aceeasi realizare, samanta = repetitia + 1).
# Biblioteca: ~/dev/omnet/flora_reala/src (copia furcii cu traficul pe grupuri si umbrirea corelata;
# flora_fec128 ramane a campaniei). Ini-urile: scripturi/ned_topology/gen_citoni.py (rulat aici, la fiecare
# pornire); iesirile in ~/dev/rezultate/flora/citoni/<etapa>/; analiza:
#   bash -c "cd ~/dev/scripturi && python3 -m lora_analysis citoni --etapa <etapa>"
#
# Brate (ARME=..., cu virgule; implicit toate):
#   xflora      ADR-ul serverului FLoRa (adrMethod "flora", maxim, marja 15 dB) + revenirea din ED
#   xfaraadr    ADR oprit (SF12, 14 dBm)
#   xflorac1    xflora cu coada ED-ului de un pachet (LoRaNic.queue.packetCapacity = 1), perechea ns-3 xflora
#   xfaraadrc1  xfaraadr cu coada de un pachet, perechea ns-3 xfaraadr
#   (coada nelimitata a furcii, D10 / D11 in documente/DIFERENTE_DE_MODEL_DOWNLINK.md, nu are pereche in ns-3)
# Etape (ETAPA=...; implicit proba):
#   proba     repetitia 0, prima zi (sim-time-limit 86400 s)
#   complet   5 repetitii, toata durata (~25 de zile simulate pe rulare)
#   diag      ca proba, numai xflora, cu toti vectorii ED 7 si ED 17 (SF, TP, starile radio / MAC): de ce FLoRa
#             le pierde pachetele inainte de transmisie (2026-10-18)
#   eroare    xflora repetitia 2 a etapei complete (se opreste determinist la t = 8766,2 s, D11), pana la
#             8767 s, cu jurnalul ED 9 (evenimentul, timpul, modulul pe fiecare linie); cateva secunde
#
# Variabile (NUME=valoare, merge si din PowerShell):
#   JOBS        procese in paralel (implicit 5)
#   ARME        numai aceste brate, cu virgule
#   REPS        numai aceste repetitii, cu virgule (etapa eroare: implicit 2)
#   REIA=1      sare peste rularile terminate (jurnal cu "Calling finish()" si fara SIGTERM)
#   DRY_RUN=1   arata rularile si iese
# Fiecare rulare are jurnalul ei in rezultate/flora/citoni/<etapa>/logs/; durata etapei si a fiecarei rulari:
# <etapa>/durate.tsv si joblog_*.tsv (cronometru.sh).
#
# Folosire:
#   bash ~/dev/omnet/flora/simulations/ruleaza_citoni.sh ETAPA=proba
#   bash ~/dev/omnet/flora/simulations/ruleaza_citoni.sh ETAPA=complet REIA=1
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
SIM=/home/andrei/dev/omnet/flora/simulations
FLORA_SRC=/home/andrei/dev/omnet/flora_reala/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
REZ=/home/andrei/dev/rezultate/flora/citoni
INI_DIR=$SIM/examples
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
ETAPA=${ETAPA:-proba}
JOBS=${JOBS:-5}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

case "$ETAPA" in proba|complet|diag|eroare) ;; *) log "EROARE: ETAPA=$ETAPA (proba, complet, diag sau eroare)"; exit 1 ;; esac
[[ "$ETAPA" == eroare ]] && REPS=${REPS:-2}
command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
[[ -f "$FLORA_SRC/libflora.so" ]] || { log "EROARE: lipseste $FLORA_SRC/libflora.so (cd $FLORA_SRC && make MODE=release -j4)"; exit 1; }
for f in LoRaApp/SimpleLoRaApp.cc LoRaApp/SimpleLoRaApp.h LoRaPhy/LoRaLogNormalShadowing.cc \
         LoRaPhy/LoRaLogNormalShadowing.h LoRa/NetworkServerApp.cc LoRa/LoRaMac.cc; do
  [[ "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/$f" ]] || { log "EROARE: $f e mai nou decat libflora.so; reconstruiti biblioteca"; exit 1; }
done

python3 /home/andrei/dev/scripturi/ned_topology/gen_citoni.py > /dev/null || exit 1
mapfile -t INIS < <(grep -v '^$' "$INI_DIR/citoni_$ETAPA.lista")
if [[ -n ${ARME:-} ]]; then
  mapfile -t INIS < <(printf '%s\n' "${INIS[@]}" | grep -E "_($(echo "$ARME" | tr ',' '|'))\.ini$")
fi
[[ ${#INIS[@]} -gt 0 ]] || { log "EROARE: niciun ini pentru ARME=${ARME:-}"; exit 1; }

run_one() {
  local ini=$1 r=$2 lf
  lf="$REZ/$ETAPA/logs/${ini%.ini}-run$r.log"
  if [[ "${REIA:-0}" == "1" ]] && grep -qs "Calling finish()" "$lf" && ! grep -qs "SIGINT or SIGTERM received" "$lf"; then
    return 0
  fi
  if opp_run -u Cmdenv -c General -r "$r" -f "$INI_DIR/$ini" -n "$NED_PATH" \
       -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" > "$lf" 2>&1; then
    echo "[$(date '+%H:%M:%S')] ok   $ini run $r"
  else
    echo "[$(date '+%H:%M:%S')] ESEC $ini run $r (jurnal: $lf)"
  fi
}
export -f run_one
export FLORA_SRC INET_SRC NED_PATH REZ ETAPA REIA INI_DIR

mkdir -p "$REZ/$ETAPA/logs"
CRON_DIR=$REZ/$ETAPA    # durata etapei si a fiecarei rulari (joblog_*.tsv) langa rezultate
cd "$INI_DIR" || exit 1
lista=$(mktemp)
cron_la_iesire 'rm -f "$lista"'
for ini in "${INIS[@]}"; do
  [[ -f "$INI_DIR/$ini" ]] || { log "EROARE: lipseste examples/$ini"; exit 1; }
  opp_run -s -u Cmdenv -c General -f "$INI_DIR/$ini" -n "$NED_PATH" -q runnumbers 2>/dev/null \
    | tr ' ' '\n' | grep -E '^[0-9]+$' | sed "s|^|$ini |" >> "$lista"
done
if [[ -n ${REPS:-} ]]; then
  awk -v r=",${REPS}," 'index(r, "," $2 ",")' "$lista" > "$lista.r" && mv "$lista.r" "$lista"
fi
[[ -s "$lista" ]] || { log "EROARE: nicio rulare (opp_run -q runnumbers, REPS=${REPS:-})"; exit 1; }
log "citoni FLoRa $ETAPA: $(wc -l < "$lista") rulari ($JOBS in paralel), REIA=${REIA:-0}, biblioteca $FLORA_SRC"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  awk '{print "  " $1 " run " $2}' "$lista"
  exit 0
fi
parallel -j "$JOBS" --no-notice --joblog "$(cron_joblog rulari)" --colsep ' ' run_one {1} {2} :::: "$lista"
log "terminat (rularile esuate apar mai sus cu ESEC)"
if [[ "$ETAPA" == eroare ]]; then
  log "jurnalul ED 9 (evenimentul, timpul, modulul pe fiecare linie; oprirea la sfarsit): $REZ/eroare/logs/"
else
  log "analiza: bash -c \"cd ~/dev/scripturi && python3 -m lora_analysis citoni --etapa $ETAPA\""
fi
