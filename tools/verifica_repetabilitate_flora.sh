#!/usr/bin/env bash
# Repetabilitatea FLoRa (2026-10-05). Cu pragul activ, garda nu poate schimba nicio decizie in FLoRa
# (NetworkServerApp.cc: pragul cere NbTrans >= 2 cand PER > 0,05; garda actioneaza numai la SF7 cu
# NbTrans = 1, deci la PER <= 0,05, si numai de la r · PERmax = 0,09), deci "+ marja + prag + putere"
# fara garda si cu garda trebuie sa iasa identic. Pe celula densa rep1 si rep2 ies identice, iar rep0
# difera la toate cele 1000 de dispozitive (python3 -m lora_analysis garda).
#
# Testul reia rep0 al ambelor brate, cu aceleasi ini-uri si acelasi binar, in redus/repetabilitate/,
# si compara fiecare rulare cu rularea ei anterioara din redus/n1000_ue/:
#   - daca o configuratie nu se reproduce pe ea insasi, FLoRa nu e determinist aici, iar diferenta
#     de la rep0 nu tine de garda;
#   - daca amandoua se reproduc, diferenta de la rep0 ramane de explicat.
# Porneste singur dupa campania PERmax (memoria: 2 rulari x ~2 GB); durata ~1,5-2 h.
#
# Folosire:  bash ~/dev/scripturi/tools/verifica_repetabilitate_flora.sh   (jurnal: redus/repetabilitate.log)
#   DRY_RUN=1 ...   verifica intrarile, arata ce s-ar rula si iese
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
SIM=/home/andrei/dev/omnet/flora/simulations
R=$SIM/redus
OUT=$R/repetabilitate
REF=$R/n1000_ue
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
FLORA_SRC=/home/andrei/dev/omnet/flora/src
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
NED_PATH=".:..:$FLORA_SRC:$INET_SRC"
BRATE="pow powguard"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
cmp_sca() { diff <(grep "^scalar" "$1" | sort) <(grep "^scalar" "$2" | sort) | grep -c "^<"; }

[[ "${DRY_RUN:-0}" != "1" ]] && { mkdir -p "$OUT"; exec > >(tee -a "$R/repetabilitate.log") 2>&1; }
log "repetabilitatea FLoRa: rep0, bratele {$BRATE}, DRY_RUN=${DRY_RUN:-0}"
for b in $BRATE; do
  ini=$SIM/examples/redus_n1000_ue_adropt_dense1k_eta8_t0.05_$b.ini
  ref=$REF/dense1k_eta8_t0.05_$b-rep0.sca
  [[ -f "$ini" && -f "$ref" ]] || { log "EROARE: lipseste $ini sau $ref"; exit 1; }
  # acelasi binar: biblioteca FLoRa trebuie sa fie mai veche decat rularea de referinta
  [[ "$FLORA_SRC/libflora.so" -ot "$ref" ]] \
    || { log "EROARE: libflora.so e mai noua decat $(basename "$ref"); testul n-ar mai compara acelasi binar"; exit 1; }
done
log "binarul: libflora.so din $(date -r "$FLORA_SRC/libflora.so" '+%d.%m %H:%M'), neschimbat de la rularile de referinta"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  for b in $BRATE; do echo "  opp_run ... -r 0 -f redus_n1000_ue_adropt_dense1k_eta8_t0.05_$b.ini -> redus/repetabilitate/"; done
  log "DRY_RUN: gata"
  exit 0
fi

if pgrep -f "[r]uleaza_putere_permax.sh" >/dev/null; then
  log "astept sa se termine campania PERmax (memoria)"
  while pgrep -f "[r]uleaza_putere_permax.sh" >/dev/null; do sleep 60; done
fi
cd "$SIM/examples" || exit 1
PIDS=()
for b in $BRATE; do
  ( opp_run -u Cmdenv -c General -r 0 -f "redus_n1000_ue_adropt_dense1k_eta8_t0.05_$b.ini" -n "$NED_PATH" \
      -l "$FLORA_SRC/flora" -l "$INET_SRC/INET" \
      --output-scalar-file="$OUT/dense1k_eta8_t0.05_$b-rep0.sca" \
      --output-vector-file="$OUT/dense1k_eta8_t0.05_$b-rep0.vec" > "$OUT/$b-run0.log" 2>&1 \
    && log "ok   $b rep0" || log "ESEC $b rep0 (jurnal: redus/repetabilitate/$b-run0.log)" ) &
  PIDS+=($!)
done
log "2 rulari pornite (rep0: $BRATE)"
# 2026-10-06: numai rularile; un wait fara argumente astepta si procesul tee al jurnalului (blocaj)
wait "${PIDS[@]}"

for b in $BRATE; do
  log "$b rep0, reluat fata de rularea anterioara: $(cmp_sca "$OUT/dense1k_eta8_t0.05_$b-rep0.sca" "$REF/dense1k_eta8_t0.05_$b-rep0.sca") scalari diferiti"
done
log "pow fata de powguard, ambele reluate acum: $(cmp_sca "$OUT/dense1k_eta8_t0.05_pow-rep0.sca" "$OUT/dense1k_eta8_t0.05_powguard-rep0.sca") scalari diferiti"
log "gata (0 peste tot = FLoRa se reproduce; altfel, vezi mai sus care rulare nu se reproduce)"
