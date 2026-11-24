#!/usr/bin/env bash
# Opreste curat lantul agricol_continua.sh in curs, fara sa omoare vreo simulare, ca sa-l pornesti din nou cu
# alte variabile (de exemplu mai multe joburi: JOBS_MARI=11, sau numai unele N: NS=...):
#   1. TERM lantului (agricol_continua.sh): cronometrul lui amana semnalul pana se termina rulatorul din prim-plan
#      (ruleaza_agricol.sh), apoi lantul iese, in loc sa treaca la ns-3 si la analize;
#   2. HUP lui GNU parallel din rulatorul FLoRa: nu mai porneste rulari noi si le asteapta pe cele in lucru (TERM
#      le-ar omori); rulatorul se termina normal.
# Apoi pornesti lantul din nou. El asteapta singur sa nu mai mearga nicio simulare si reia, cu REIA=1, numai
# rularile care lipsesc (cele terminate au "Calling finish()" in jurnal).
#
# Folosire:
#   bash ~/dev/scripturi/tools/agricol_reporneste.sh DRY_RUN=1      # arata ce ar face
#   bash ~/dev/scripturi/tools/agricol_reporneste.sh
#   bash ~/dev/scripturi/tools/agricol_continua.sh ETAPE_FLORA=exemple,articol ETAPE_NS3=exemple,articol JOBS_MARI=11
set -uo pipefail
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

# lantul: procesul principal agricol_continua.sh (cel al carui parinte nu e tot agricol_continua.sh)
lant=""
for p in $(pgrep -f "[a]gricol_continua\.sh"); do
  pp=$(ps -o ppid= -p "$p" | tr -d ' ')
  if ! tr '\0' ' ' < "/proc/$pp/cmdline" 2>/dev/null | grep -q "agricol_continua\.sh"; then lant=$p; fi
done
rulator=$(pgrep -f "[r]uleaza_agricol\.sh" | head -1)
par=""
[[ -n $rulator ]] && par=$(pgrep -P "$rulator" -f "parallel -j" | head -1)
log "lantul: ${lant:-niciunul}; rulatorul FLoRa: ${rulator:-niciunul}; GNU parallel al lui: ${par:-niciunul}"
[[ -n $lant ]] && ps -o pid,args -p "$lant" | tail -1 | cut -c1-160
[[ -n $rulator ]] && ps -o pid,args -p "$rulator" | tail -1 | cut -c1-160
[[ -n $par ]] && ps -o pid,args -p "$par" | tail -1 | cut -c1-160
log "rulari in lucru: $(pgrep -c opp_run)"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  log "DRY_RUN: as trimite TERM lantului ${lant:-?} si HUP lui GNU parallel ${par:-?}; nu trimit nimic"
  exit 0
fi
if [[ -n $lant ]]; then
  kill -TERM "$lant" && log "TERM trimis lantului $lant: iese dupa ce se termina rulatorul din prim-plan"
else
  log "niciun lant agricol_continua.sh nu merge"
fi
if [[ -n $par ]]; then
  kill -HUP "$par" && log "HUP trimis lui GNU parallel $par: nu mai porneste rulari noi, asteapta cele $(pgrep -c opp_run) in lucru"
else
  log "niciun GNU parallel al unui rulator FLoRa nu merge"
fi
log "porneste acum lantul din nou (asteapta singur sa se termine rularile in lucru), de exemplu:"
log "  bash ~/dev/scripturi/tools/agricol_continua.sh ETAPE_FLORA=exemple,articol ETAPE_NS3=exemple,articol JOBS_MARI=11"
