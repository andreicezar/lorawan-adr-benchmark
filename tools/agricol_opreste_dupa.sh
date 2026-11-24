#!/usr/bin/env bash
# Opreste curat etapa FLoRa in curs (ruleaza_agricol.sh) dupa ce au PORNIT toate rularile cu N dat:
# trimite SIGHUP procesului GNU parallel al listei „mari”. GNU parallel nu mai porneste rulari noi si le
# asteapta pe cele pornite (SIGTERM le-ar omori), ruleaza_agricol.sh se termina normal, iar
# agricol_continua.sh trece mai departe (ns-3 sare singur rularile fara camp FLoRa, deci N-urile neincepute).
# Lista „mari” e sortata descrescator dupa N, deci N = 1000 porneste primul si nimic din N = 600-900 nu
# incepe daca semnalul pleaca imediat dupa pornirea ultimei rulari cu N = 1000.
#
# Folosire (2026-10-17: etapa articol, pastram N = 100 pe grila, 200-500 si 1000; sarim 600-900):
#   bash ~/dev/scripturi/tools/agricol_opreste_dupa.sh                 # asteapta si trimite SIGHUP
#   bash ~/dev/scripturi/tools/agricol_opreste_dupa.sh DRY_RUN=1       # doar numara, nu trimite nimic
#   bash ~/dev/scripturi/tools/agricol_opreste_dupa.sh ETAPA=articol N=1000
# Anulare inainte de semnal: Ctrl+C (sau inchiderea terminalului).
set -uo pipefail
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
ETAPA=${ETAPA:-articol}
N=${N:-1000}
REZ=/home/andrei/dev/rezultate/flora/agricol/$ETAPA
JOBLOG=$REZ/joblog_mari.tsv
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

# N -> rularile din ini-urile etapei: N = 200 + 100 * (r / 5) la articol (repetitiile 0-4 ale fiecarui N)
case $ETAPA in
  articol) idx=$(( (N - 200) / 100 )) ;;
  *) log "EROARE: ETAPA=$ETAPA (numai articol)"; exit 1 ;;
esac
(( idx >= 0 )) || { log "EROARE: N=$N"; exit 1; }
R0=$((idx * 5)); R1=$((R0 + 4))

pid=$(pgrep -f "parallel -j .*$REZ/joblog_mari.tsv" | head -1)
[[ -n $pid ]] || { log "nu gasesc procesul GNU parallel al listei mari din $ETAPA (s-a terminat deja?)"; exit 1; }
lista=$(tr '\0' ' ' < /proc/$pid/cmdline | grep -o '/tmp/tmp\.[A-Za-z0-9]*' | tail -1)
[[ -s $lista ]] || { log "nu gasesc lista rularilor procesului $pid"; exit 1; }
total=$(awk -v a=$R0 -v b=$R1 '$2 >= a && $2 <= b' "$lista" | wc -l)
primele=$(head -n "$total" "$lista" | awk -v a=$R0 -v b=$R1 '$2 >= a && $2 <= b' | wc -l)
log "etapa $ETAPA, N = $N (rularile $R0-$R1): $total in lista procesului $pid; primele $primele din lista sunt ale lor"
(( primele == total )) || { log "EROARE: rularile cu N = $N nu sunt la inceputul listei; nu trimit nimic"; exit 1; }

numara() {   # pornite = terminate (joblog) + in lucru (opp_run cu -r intre R0 si R1, pe ini-urile etapei)
  local term lucru
  term=$(awk -F'\t' -v a=$R0 -v b=$R1 'NR > 1 { split($9, c, " "); if (c[3] + 0 >= a && c[3] + 0 <= b) n++ } END { print n + 0 }' "$JOBLOG" 2>/dev/null)
  lucru=$(pgrep -af "opp_run .* -r [0-9]+ -f .*agricol_${ETAPA}_" | grep -o -- '-r [0-9]*' | awk -v a=$R0 -v b=$R1 '$2 >= a && $2 <= b' | wc -l)
  echo "$term $lucru"
}
read -r term lucru <<< "$(numara)"
log "acum: $term terminate, $lucru in lucru, $((total - term - lucru)) neincepute"
[[ "${DRY_RUN:-0}" == "1" ]] && exit 0

while true; do
  read -r term lucru <<< "$(numara)"
  if (( term + lucru >= total )); then
    kill -HUP "$pid" && log "toate cele $total rulari cu N = $N au pornit ($term terminate, $lucru in lucru): SIGHUP" \
      "trimis lui GNU parallel ($pid); nu mai porneste nimic, asteapta rularile in lucru"
    exit 0
  fi
  if ! kill -0 "$pid" 2>/dev/null; then
    log "procesul $pid s-a terminat inainte; nu trimit nimic"
    exit 0
  fi
  sleep 1
done
