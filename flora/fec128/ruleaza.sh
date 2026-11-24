#!/usr/bin/env bash
# Rularile FLoRa cu fereastra FEC corectata (2026-10-12, ADROPT_HISTORY.md S15), cu biblioteca din
# ~/dev/omnet/flora_fec128/src. Ruleaza ini-urile deja generate din simulations/examples/ si scrie in
# redus/<set>_fec128/ (folderul de iesire al ini-ului + sufixul _fec128), deci rezultatele vechi raman.
#
# Parti (PARTI="..."; implicit "snr_ue scurte n100"):
#   snr_ue     baleiajele SNR ale campaniei finale: ADRopt + limita si standard (2 x 580 rulari, un disp.)
#   scurte     4 km (30 de rulari) si blocarea downlink-ului (18)
#   n100       campania finala cu 100 de dispozitive: celula (P1 + P2 + putere + garda + PERmax +
#              pornirea flotei) si topologia de verificare; ini-urile din ned_topology/gen_n100_inis.py
#              (rulat aici); perechea ns-3: tools/ruleaza_n100.sh
#   snr_ref    baleiajele SNR de referinta, fara limita (2 x 580)
#   dense1000  seturile cu codare de 1000 / 500 de dispozitive inca nereluate: n1000_ue (24 de rulari),
#              n500_ue (18), holdout_nou (27, numai cu FEC); ~57 h de calcul, ~10 h cu 6 procese
#              (1000 de dispozitive cu FEC: pana la ~2 GB pe proces)
#
# Variabile:
#   JOBS       procese in paralel pentru partile mici (implicit 10)
#   JOBS_MARI  procese in paralel pentru dense1000 (implicit 6; 6 incap in 11 GB)
#   REIA=1     sare peste rularile terminate (jurnalul lor are "Calling finish()" si nu are
#              "SIGINT or SIGTERM received": o rulare oprita isi scrie totusi rezultatele partiale)
#   DRY_RUN=1  numara rularile pe ini si iese
#
# Folosire (variabilele ca argumente NUME=valoare, merge si din PowerShell; din 2026-10-18, inainte numai
# ca variabile de mediu, iar argumentele erau ignorate):
#   bash ~/dev/omnet/flora_fec128/ruleaza.sh PARTI="snr_ue scurte n100" 2>&1 | tee -a ~/dev/rezultate/flora/redus/fec128.log
#   bash ~/dev/omnet/flora_fec128/ruleaza.sh PARTI=snr_ue REIA=1      # continua ce a ramas
#   bash ~/dev/omnet/flora_fec128/ruleaza.sh PARTI=dense1000 REIA=1 DRY_RUN=1
set -uo pipefail
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
SIM=/home/andrei/dev/omnet/flora/simulations
FLORA_SRC=/home/andrei/dev/omnet/flora_fec128/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
PARTI=" ${PARTI:-snr_ue scurte n100} "
JOBS=${JOBS:-10}; JOBS_MARI=${JOBS_MARI:-6}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }

command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH"; exit 1; }
command -v parallel >/dev/null || { log "EROARE: GNU parallel lipseste"; exit 1; }
[[ -f "$FLORA_SRC/libflora.so" ]] || { log "EROARE: lipseste $FLORA_SRC/libflora.so (cd $FLORA_SRC && make MODE=release -j12)"; exit 1; }
for f in LoRa/FecDecoder.cc LoRa/NetworkServerApp.cc LoRaApp/SimpleLoRaApp.cc; do
  [[ "$FLORA_SRC/libflora.so" -nt "$FLORA_SRC/$f" ]] || { log "EROARE: $f e mai nou decat libflora.so; reconstruiti biblioteca"; exit 1; }
done

# o rulare: iesirile ini-ului mutate din ../redus/<set>/ in ../redus/<set>_fec128/
run_one() {
  local ini=$1 r=$2 sca vec d lf
  sca=$(sed -nE 's/^output-scalar-file *= *([^ ]+).*$/\1/p' "$ini" | head -1)
  vec=$(sed -nE 's/^output-vector-file *= *([^ ]+).*$/\1/p' "$ini" | head -1)
  sca=$(sed -E '/^\.\.\/redus\/[^/]*_fec128\//! s#^\.\./redus/([^/]+)/#../redus/\1_fec128/#' <<< "$sca")
  vec=$(sed -E '/^\.\.\/redus\/[^/]*_fec128\//! s#^\.\./redus/([^/]+)/#../redus/\1_fec128/#' <<< "$vec")
  d=$(sed -E 's#^\.\./redus/([^/]+)/.*#\1#' <<< "$sca")
  mkdir -p "$SIM/redus/$d/logs"
  lf="$SIM/redus/$d/logs/${ini%.ini}-run$r.log"
  # terminata = finish() fara oprire: la SIGINT/SIGTERM OMNeT++ apeleaza totusi finish() si scrie
  # rezultatele de la momentul opririi (2026-10-12: 7 rulari oprite pareau terminate)
  if [[ "${REIA:-0}" == "1" ]] && grep -qs "Calling finish()" "$lf" && ! grep -qs "SIGINT or SIGTERM received" "$lf"; then
    return 0
  fi
  for attempt in 1 2; do
    if opp_run -u Cmdenv -c General -r "$r" -f "$ini" -n "$NED_PATH" \
         -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" \
         "--output-scalar-file=$sca" "--output-vector-file=$vec" > "$lf" 2>&1; then
      echo "[$(date '+%H:%M:%S')] ok   $ini run $r"
      return 0
    fi
  done
  echo "[$(date '+%H:%M:%S')] ESEC $ini run $r (jurnal: $lf)"
}
export -f run_one
export SIM FLORA_SRC INET_SRC NED_PATH REIA

# parte <nume> <procese> <filtru de rulari (gol = toate; "fec" = numai $fec=true)> <ini...>
parte() {
  local nume=$1 j=$2 filtru=$3; shift 3
  local jl; jl=$(mktemp)
  cd "$SIM/examples"
  for ini in "$@"; do
    [[ -f "$ini" ]] || { log "EROARE: lipseste examples/$ini"; rm -f "$jl"; return 1; }
    if [[ "$filtru" == "fec" ]]; then
      opp_run -s -u Cmdenv -c General -f "$ini" -n "$NED_PATH" -q runs 2>/dev/null \
        | sed -nE 's/^Run ([0-9]+):.*\$fec=true.*/\1/p' | sed "s|^|$ini |" >> "$jl"
    else
      opp_run -s -u Cmdenv -c General -f "$ini" -n "$NED_PATH" -q runnumbers 2>/dev/null \
        | tr -cs '0-9' '\n' | grep -v '^$' | sed "s|^|$ini |" >> "$jl"
    fi
  done
  log "$nume: $(wc -l < "$jl") rulari din $# ini-uri, $j in paralel (REIA=${REIA:-0})"
  if [[ "${DRY_RUN:-0}" == "1" ]]; then cut -d' ' -f1 "$jl" | sort | uniq -c; rm -f "$jl"; return 0; fi
  cron_pas "fec128 $nume" \
    parallel --joblog "$(cron_joblog "fec128_$nume")" -j "$j" --no-notice --colsep ' ' run_one {1} {2} :::: "$jl"
  rm -f "$jl"
  log "$nume: gata"
}

log "FLoRa cu fereastra FEC corectata: parti {${PARTI# }}"
are snr_ue && parte snr_ue "$JOBS" "" redus_snr_prag_ue.ini redus_snr_prag_adrttn_ue.ini
are scurte && parte scurte "$JOBS" "" redus_ned4km_ue.ini redus_dlstarv_ue.ini
if are n100; then
  python3 /home/andrei/dev/scripturi/ned_topology/gen_n100_inis.py || exit 1
  mapfile -t N100 < <(grep -v '^$' "$SIM/examples/n100.lista")
  parte n100 "$JOBS" "" "${N100[@]}"
fi
are snr_ref && parte snr_ref "$JOBS" "" redus_snr_prag.ini redus_snr_prag_adrttn.ini
if are dense1000; then
  parte dense1000_n1000 "$JOBS_MARI" "" \
    redus_n1000_ue_adropt_dense1k.ini redus_n1000_ue_adropt_dense1k_eta8_t0.05.ini redus_n1000_ue_adropt_dense1k_eta8.ini \
    redus_n1000_ue_adropt_dense1k_pow.ini redus_n1000_ue_adropt_dense1k_powguard_r0.3.ini \
    redus_n1000_ue_adropt_dense1k_eta8_t0.05_powguard.ini redus_n1000_ue_adropt_dense1k_eta8_t0.05_pow.ini
  parte dense1000_n500 "$JOBS_MARI" "" \
    redus_n500_ue_adropt_dense1k.ini redus_n500_ue_adropt_dense1k_eta2.ini redus_n500_ue_adropt_dense1k_eta8.ini \
    redus_n500_ue_adropt_dense1k_eta16.ini redus_n500_ue_adropt_dense1k_eta32.ini
  parte dense1000_verificare "$JOBS_MARI" fec \
    holdout_nou_adrttn.ini holdout_nou_stock.ini holdout_nou_eta8.ini holdout_nou_eta8_t0.05.ini \
    holdout_nou_stock_dc.ini holdout_nou_eta8_dc.ini holdout_nou_eta8_t0.05_dc.ini \
    holdout_nou_eta8_t0.05_pow_dc.ini holdout_nou_eta8_t0.05_powguard_dc.ini
fi
log "terminat (rularile esuate apar mai sus cu ESEC)"
