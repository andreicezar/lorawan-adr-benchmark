#!/usr/bin/env bash
# Scenariul agricol, noaptea: asteapta sa se termine simularile pornite acum, ruleaza etapele cerute in FLoRa si
# apoi in ns-3 (toate cu REIA=1: ce e terminat se sare), scrie analizele in fisiere si, la cerere, opreste laptopul.
#   1. asteapta pana nu mai merge nicio simulare: opp_run (FLoRa), adropt (ns-3) sau un rulator ruleaza_*.sh /
#      run_*.sh; verifica la 60 s si porneste dupa doua verificari la rand fara nimic
#   2. FLoRa: ruleaza_agricol.sh ETAPA=<etapa> REIA=1, pe rand, pentru fiecare etapa din ETAPE_FLORA
#   3. ns-3: scratch/adropt/run_agricol.sh ETAPA=<etapa> REIA=1, pentru fiecare etapa din ETAPE_NS3 (dupa FLoRa,
#      pentru ca ns-3 ia campurile din rularile FLoRa fara ADR)
#   4. analizele, si in fisiere (raman dupa oprire), in ~/dev/rezultate/analize/agricol/<etapa>/:
#        raport_flora.txt   python3 -m lora_analysis agricol --etapa <etapa>      (etapele FLoRa)
#        raport_ns3.txt     python3 -m lora_analysis agricol_ns3 --etapa <etapa>  (etapele cu rulari ns-3)
#   5. cu OPRESTE=1: asteapta iar sa nu mai mearga nicio simulare, apoi opreste Windows peste INTARZIERE secunde
#      (implicit 300). Anulare, in PowerShell: shutdown /a. Windows inchide fortat aplicatiile deschise (/t > 0
#      implica /f): ce nu e salvat se pierde.
# Variabile (NUME=valoare):
#   ETAPE_FLORA  etapele FLoRa, in ordine, cu virgule (implicit validare,pristin, ca in 2026-10-17 noaptea)
#   ETAPE_NS3    etapele ns-3, cu virgule (implicit niciuna)
#   OPRESTE=1    opreste laptopul la sfarsit; INTARZIERE (s, implicit 300)
#   DRY_RUN=1    arata ce ar face (rulatoarele in DRY_RUN), fara asteptare, rulari, analize sau oprire
# Jurnalul: ~/dev/rezultate/flora/agricol/continua.log (si in terminal).
#
# Folosire (merge si din PowerShell; intr-un terminal separat de rularea curenta, lasat deschis):
#   bash ~/dev/scripturi/tools/agricol_continua.sh ETAPE_FLORA=exemple,articol ETAPE_NS3=exemple,articol OPRESTE=1
#   bash ~/dev/scripturi/tools/agricol_continua.sh OPRESTE=1          # validare si pristin in FLoRa
#   bash ~/dev/scripturi/tools/agricol_continua.sh ETAPE_FLORA=exemple DRY_RUN=1
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
OPRESTE=${OPRESTE:-0}
INTARZIERE=${INTARZIERE:-300}
ETAPE_FLORA=${ETAPE_FLORA-validare,pristin}; ETAPE_FLORA=${ETAPE_FLORA//,/ }
ETAPE_NS3=${ETAPE_NS3:-}; ETAPE_NS3=${ETAPE_NS3//,/ }
FLORA=/home/andrei/dev/omnet/flora/simulations/ruleaza_agricol.sh
NS3=/home/andrei/dev/ns3/ns-3-dev/scratch/adropt/run_agricol.sh
AN=/home/andrei/dev/rezultate/analize/agricol
REZ_NS3=/home/andrei/dev/rezultate/ns3/agricol
LOG=/home/andrei/dev/rezultate/flora/agricol/continua.log
SHUTDOWN=/mnt/c/Windows/System32/shutdown.exe
CRON_DIR=/home/andrei/dev/rezultate/flora/agricol
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

simulari() { pgrep -af "[o]pp_run|[a]dropt-optimized|[r]uleaza_[a-z0-9_]*\.sh|[r]un_[a-z0-9_]*\.sh"; }
asteapta() {   # pana cand doua verificari la rand, la 60 s una de alta, nu gasesc nicio simulare
  local libere=0
  while (( libere < 2 )); do
    if simulari > /dev/null; then libere=0; else libere=$((libere + 1)); fi
    if (( libere < 2 )); then sleep 60; fi
  done
}
analiza() {    # <fisier> <argumentele lora_analysis>: rezultatul in fisier si in jurnal
  local f=$1
  shift
  mkdir -p "$(dirname "$f")"
  ( cd /home/andrei/dev/scripturi && python3 -m lora_analysis "$@" ) 2>&1 | tee "$f"
  log "  -> $f (cod ${PIPESTATUS[0]})"
}

case "$OPRESTE" in 0|1) ;; *) log "EROARE: OPRESTE=$OPRESTE (0 sau 1)"; exit 2 ;; esac
[[ "$INTARZIERE" =~ ^[0-9]+$ ]] || { log "EROARE: INTARZIERE=$INTARZIERE (secunde)"; exit 2; }
[[ $OPRESTE == 0 || -x $SHUTDOWN ]] || { log "EROARE: lipseste $SHUTDOWN"; exit 1; }
for e in $ETAPE_FLORA; do
  case $e in calibrare|proba|diag|validare|pristin|articol|exemple) ;; *) log "EROARE: etapa FLoRa $e"; exit 2 ;; esac
done
for e in $ETAPE_NS3; do
  case $e in proba|validare|articol|exemple) ;; *) log "EROARE: etapa ns-3 $e"; exit 2 ;; esac
done
[[ -n "$ETAPE_FLORA$ETAPE_NS3" ]] || { log "EROARE: nicio etapa (ETAPE_FLORA / ETAPE_NS3)"; exit 2; }
mkdir -p "$(dirname "$LOG")"
[[ ${DRY_RUN:-0} == 1 ]] || exec > >(tee -a "$LOG") 2>&1

log "agricol_continua: FLoRa {$ETAPE_FLORA}, ns-3 {$ETAPE_NS3}, OPRESTE=$OPRESTE, INTARZIERE=$INTARZIERE s${DRY_RUN:+, DRY_RUN=$DRY_RUN}"
if simulari > /dev/null; then
  log "astept sa se termine:"
  simulari | cut -c1-150 | sed 's/^/    /'
fi
if [[ ${DRY_RUN:-0} != 1 ]]; then
  asteapta
  log "nu mai merge nicio simulare"
fi

for e in $ETAPE_FLORA; do
  log "FLoRa, etapa $e (ce a ramas)"
  bash "$FLORA" ETAPA="$e" REIA=1
done
for e in $ETAPE_NS3; do
  log "ns-3, etapa $e (ce a ramas)"
  bash "$NS3" ETAPA="$e" REIA=1
done

if [[ ${DRY_RUN:-0} == 1 ]]; then
  log "DRY_RUN: fara analize si fara oprire"
  exit 0
fi
log "analizele"
for e in $ETAPE_FLORA; do
  [[ $e == diag ]] && continue   # diag are analizorul lui (downlink_diag)
  analiza "$AN/$e/raport_flora.txt" agricol --etapa "$e"
done
for e in $(printf '%s\n' $ETAPE_FLORA $ETAPE_NS3 | awk '!v[$0]++'); do   # unde exista rulari ns-3
  case $e in proba|validare|articol|exemple) ;; *) continue ;; esac
  compgen -G "$REZ_NS3/$e/*.csv" > /dev/null || continue
  analiza "$AN/$e/raport_ns3.txt" agricol_ns3 --etapa "$e"
done

if [[ $OPRESTE == 1 ]]; then
  asteapta   # nimic altceva pornit intre timp
  log "opresc laptopul peste $INTARZIERE s (anulare, in PowerShell: shutdown /a)"
  "$SHUTDOWN" /s /t "$INTARZIERE" /c "Simularile agricole s-au terminat. Anulare: shutdown /a" \
    || log "EROARE: shutdown.exe a esuat"
else
  log "gata (cu OPRESTE=1 as fi oprit laptopul)"
fi
