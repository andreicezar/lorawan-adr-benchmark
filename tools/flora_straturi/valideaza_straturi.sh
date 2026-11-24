#!/usr/bin/env bash
# Validarea straturilor ramurii flora-1.3.2-straturi (omnet/flora132, 2026-10-15).
#
# Ruleaza exemplele FLoRa 1.3.2 in trei variante:
#   baza     FLoRa 1.3.2 neschimbat (eticheta v1.3.2)
#   aflora0  ramura (stratul AFLoRa si, de la 783e3ea, stratul nostru) cu valorile implicite:
#            trebuie sa dea aceleasi scalari ca baza (in plus apar doar statisticile AFLoRa)
#   aflora   ramura cu simulations/aflora.ini: comportamentul AFLoRa
# pe doua scenarii:
#   unu      simulations/omnetpp.ini (1 ED, 1 GW, o zi, ADR pe server si pe ED): se reproduce bit cu bit
#   n100     simulations/examples/n100-gw1.ini (100 ED-uri, 1 GW, o zi)
# Ambele exemple sunt stocastice (trafic exponential, umbrire sigma = 3,57 dB, n100 si pozitii
# aleatoare): fiecare repetare e alta realizare. Pentru identitatea baza / aflora0 ajunge una, pentru
# ca acelasi cod cu aceeasi samanta da aceleasi numere; repetarile in plus doar acopera alte
# succesiuni de evenimente (REPETARI=0..4).
#
# Codul fiecarei variante e un worktree git separat, compilat aici, in omnet/flora132_validare/
# (baza = v1.3.2, strat = ramura); rezultatele merg in rezultate/flora/validare_straturi/<varianta>/<scenariu>/.
# Comparatia: python3 -I ~/dev/scripturi/tools/flora_straturi/compara_straturi.py
#
# Folosire (ruleaza doar utilizatorul):
#   bash ~/dev/scripturi/tools/flora_straturi/valideaza_straturi.sh
#   bash ... SCENARII=unu                   mai putin
#   bash ... REPETARI=0..4                  cinci realizari in loc de una
#   bash ... VARIANTE=baza,aflora0          doar verificarea valorilor implicite
#   bash ... DRY_RUN=1                      arata ce s-ar rula si iese
# Variabilele se dau ca argumente NUME=valoare (merge si din PowerShell) sau, in bash, ca
# NUME=valoare bash ...; listele pot folosi virgula in loc de spatiu.
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
REPO=/home/andrei/dev/omnet/flora132
INET=/home/andrei/dev/omnet/inet4.6
OPP=${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}
WT=/home/andrei/dev/omnet/flora132_validare
OUT=/home/andrei/dev/rezultate/flora/validare_straturi
CRON_DIR=$OUT   # cronometru: duratele si in $OUT/durate.tsv
REF_BAZA=${REF_BAZA:-v1.3.2}
REF_STRAT=${REF_STRAT:-flora-1.3.2-straturi}
REPETARI=${REPETARI:-0}
SCENARII=${SCENARII:-"unu n100"}
VARIANTE=${VARIANTE:-"baza aflora0 aflora"}
VARIANTE=${VARIANTE//,/ }; SCENARII=${SCENARII//,/ }
JOBS=${JOBS:-8}
export PATH=$OPP/bin:$PATH
export LD_LIBRARY_PATH=$OPP/lib:$INET/src:${LD_LIBRARY_PATH:-}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
ruleaza_in() {  # <folder> <jurnal> <comanda...>: comanda pornita din folder, cu iesirea in jurnal
  local d=$1 j=$2; shift 2
  ( cd "$d" && "$@" > "$j" 2>&1 )
}

[[ -f "$INET/src/libINET.so" ]] || { log "EROARE: lipseste $INET/src/libINET.so"; exit 1; }
command -v opp_run >/dev/null || { log "EROARE: opp_run lipseste din PATH ($OPP/bin)"; exit 1; }

# varianta -> worktree
wt_of() { case $1 in baza) echo baza ;; *) echo strat ;; esac; }
ref_of() { case $1 in baza) echo "$REF_BAZA" ;; *) echo "$REF_STRAT" ;; esac; }

# scenariu -> director de lucru si ini (relative la worktree)
dir_of() { case $1 in unu) echo simulations ;; n100) echo simulations/examples ;; esac; }
ini_of() { case $1 in unu) echo omnetpp.ini ;; n100) echo n100-gw1.ini ;; esac; }

if [[ "${DRY_RUN:-0}" == "1" ]]; then
  for v in $VARIANTE; do
    w=$(wt_of "$v"); log "worktree $WT/$w <- $(ref_of "$v") ($(git -C "$REPO" rev-parse --short "$(ref_of "$v")^{commit}"))"
    for s in $SCENARII; do
      extra=""; [[ $v == aflora ]] && extra=" + aflora.ini"
      echo "  opp_run -c General -r $REPETARI $(ini_of "$s")$extra  ->  $OUT/$v/$s/"
    done
  done
  log "DRY_RUN: gata"
  exit 0
fi

mkdir -p "$OUT"
exec > >(tee -a "$OUT/valideaza.log") 2>&1
log "validarea straturilor: variante {$VARIANTE}, scenarii {$SCENARII}, repetari $REPETARI"

# worktree-urile si compilarea (o data per worktree)
for w in $(for v in $VARIANTE; do wt_of "$v"; done | sort -u); do
  v=baza; [[ $w == strat ]] && v=aflora0
  d=$WT/$w; ref=$(ref_of "$v")
  if [[ ! -d "$d" ]]; then
    git -C "$REPO" worktree add --detach -q "$d" "$ref" || { log "EROARE: worktree $d"; exit 1; }
  else
    git -C "$d" checkout --detach -q "$ref" || { log "EROARE: checkout $ref in $d"; exit 1; }
  fi
  ( cd "$d" && { [[ -f src/Makefile ]] || make makefiles INET_DIR=../../inet4.6 > /dev/null; } \
      && make MODE=release -j"$JOBS" > "$OUT/compilare_$w.log" 2>&1 ) \
    || { log "EROARE: compilarea $w (jurnal: $OUT/compilare_$w.log)"; exit 1; }
  log "compilat $w: $(git -C "$d" log --oneline -1)"
done

for v in $VARIANTE; do
  d=$WT/$(wt_of "$v")
  for s in $SCENARII; do
    res=$OUT/$v/$s
    mkdir -p "$res"
    dir=$d/$(dir_of "$s"); ini=$dir/$(ini_of "$s")
    run_ini=$ini
    if [[ $v == aflora ]]; then
      # presetul intai, ca intrarile lui sa aiba prioritate
      run_ini=$res/scenariu_aflora.ini
      printf 'include %s\ninclude %s\n' "$d/simulations/aflora.ini" "$ini" > "$run_ini"
    fi
    log "pornesc $v/$s"
    cron_pas "$v/$s (repetari $REPETARI)" ruleaza_in "$dir" "$res/rulare.log" \
        opp_run -u Cmdenv -c General -r "$REPETARI" -f "$run_ini" \
        -n "$dir:$d/simulations:$d/src:$INET/src" -l "$d/src/flora" -l "$INET/src/INET" \
        --cmdenv-express-mode=true --**.vector-recording=false \
        --output-scalar-file="$res/\${configname}-r\${repetition}.sca" \
        --output-vector-file="$res/\${configname}-r\${repetition}.vec" \
      && log "ok   $v/$s" || log "ESEC $v/$s (jurnal: $res/rulare.log)"
  done
done
log "gata; comparatia: python3 -I ~/dev/scripturi/tools/flora_straturi/compara_straturi.py"
