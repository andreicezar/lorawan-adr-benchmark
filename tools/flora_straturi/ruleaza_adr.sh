#!/usr/bin/env bash
# ADR intr-un scenariu simplu (adr/adr_simplu.ini: 1 GW, 5 ED-uri, pornire SF12 / 14 dBm, determinist;
# configuratiile Aproape, 20-400 m, si Departe, 1-16 km) pe aceleasi patru variante de FLoRa ca
# ruleaza_articol1.sh (2026-10-15):
#   flora132             FLoRa 1.3.2 neschimbat
#   aflora_original      AFLoRa v0.9 original (FLoRa 0.8, INET 3.6, OMNeT++ 5); sare daca nu e instalat
#   flora132_aflora      FLoRa 1.3.2 + AFLoRa (stratul 2 al ramurii) cu aflora.ini
#   flora132_aflora_noi  FLoRa 1.3.2 + AFLoRa + corectiile noastre (ramura) cu aflora.ini si ours.ini
# Compilarea o face ruleaza_articol1.sh (DOAR_COMPILARE=1, aceleasi worktree-uri si acelasi AFLoRa).
# Ini-ul fiecarei variante (scenariu.ini, in folderul de rezultate) pune intai ce tine de varianta:
# fisierele de iesire, fisierele XML ale variantei, presetele ei, la AFLoRa original numele din INET 3
# (articol1/retea_inet3.ini), apoi include neschimbat adr/adr_simplu.ini.
# Rezultatele: rezultate/flora/adr_straturi/<varianta>/<Configuratie>.sca/.vec, scenariu.ini,
# rulare_<Configuratie>.log.
# Analiza: python3 -m lora_analysis adr_straturi   (adr_sf_tp_<configuratie>.png, adr_rezumat.txt)
#
# Folosire:
#   bash ~/dev/scripturi/tools/flora_straturi/ruleaza_adr.sh
#   bash ... VARIANTE=flora132,flora132_aflora_noi   mai putine variante
#   bash ... CONFIGURATII=Aproape                    o singura configuratie
#   bash ... DRY_RUN=1                               scrie doar scenariu.ini-urile si arata comenzile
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
T=/home/andrei/dev/scripturi/tools/flora_straturi
INET=/home/andrei/dev/omnet/inet4.6
OPP=${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}
WT=/home/andrei/dev/omnet/flora132_validare
AFLORA=${AFLORA_DIR:-/home/andrei/dev/omnet/aflora_original}
AFLORA_LIB=${AFLORA_LIB:-$AFLORA/src/flora}
INET3=${INET3_DIR:-/home/andrei/dev/omnet/inet3.6}
OPP5=${OMNETPP5_ROOT:-/home/andrei/tools/omnetpp-5.6.2}
OUT=${OUT:-/home/andrei/dev/rezultate/flora/adr_straturi}
CRON_DIR=$OUT   # cronometru: duratele si in $OUT/durate.tsv
VARIANTE=${VARIANTE:-"flora132 aflora_original flora132_aflora flora132_aflora_noi"}
CONFIGURATII=${CONFIGURATII:-"Aproape Departe"}
VARIANTE=${VARIANTE//,/ }; CONFIGURATII=${CONFIGURATII//,/ }
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
ruleaza_in() {  # <folder> <jurnal> <comanda...>: comanda pornita din folder, cu iesirea in jurnal
  local d=$1 j=$2; shift 2
  ( cd "$d" && "$@" > "$j" 2>&1 )
}

# varianta -> worktree, presete, folderul simulations/ (ca in ruleaza_articol1.sh)
wt_of()      { case $1 in flora132) echo baza ;; flora132_aflora) echo aflora ;; flora132_aflora_noi) echo strat ;; esac; }
presete_of() { case $1 in flora132_aflora) echo "aflora.ini" ;; flora132_aflora_noi) echo "aflora.ini ours.ini" ;; esac; }
sim_of()     { case $1 in aflora_original) echo "$AFLORA/simulations" ;; *) echo "$WT/$(wt_of "$1")/simulations" ;; esac; }

scrie_ini() {  # <varianta> <fisier>
  local v=$1 f=$2 sim p
  sim=$(sim_of "$v")
  {
    echo "# Generat de ruleaza_adr.sh la $(date '+%Y-%m-%d %H:%M'): varianta $v."
    echo "# OMNeT++ ia prima intrare care se potriveste: intrarile de aici au prioritate."
    echo "[General]"
    echo "output-scalar-file = \${resultdir}/\${configname}.sca"
    echo "output-vector-file = \${resultdir}/\${configname}.vec"
    echo "cmdenv-express-mode = true"
    echo "**.loRaNodes[*].LoRaNic.radio.energyConsumer.configFile = xmldoc(\"$sim/energyConsumptionParameters.xml\")"
    if [[ $v == aflora_original ]]; then
      echo "**.delayer.config = xmldoc(\"$sim/cloudDelays.xml\")"
    else
      echo "**.ipv4Delayer.config = xmldoc(\"$sim/cloudDelays.xml\")"
    fi
    for p in $(presete_of "$v"); do echo "include $sim/$p"; done
    if [[ $v == aflora_original ]]; then echo "include $T/articol1/retea_inet3.ini"; fi
    echo "include $T/adr/adr_simplu.ini"
  } > "$f"
}

sim_cmd() {  # <varianta> <configuratie>: comanda de simulare (fara -f si --result-dir)
  local v=$1 c=$2 d
  if [[ $v == aflora_original ]]; then
    echo "$OPP5/bin/opp_run -u Cmdenv -c $c -n $AFLORA/simulations:$AFLORA/src:$INET3/src -l $AFLORA_LIB -l $INET3/src/INET"
  else
    d=$WT/$(wt_of "$v")
    echo "$OPP/bin/opp_run -u Cmdenv -c $c -n $d/simulations:$d/src:$INET/src -l $d/src/flora -l $INET/src/INET"
  fi
}

for v in $VARIANTE; do
  [[ $v == aflora_original || -n "$(wt_of "$v")" ]] || { log "EROARE: varianta necunoscuta $v"; exit 1; }
done
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  for v in $VARIANTE; do
    mkdir -p "$OUT/$v"; scrie_ini "$v" "$OUT/$v/scenariu.ini"
    for c in $CONFIGURATII; do
      echo "  (cd $(sim_of "$v") && $(sim_cmd "$v" "$c") -f $OUT/$v/scenariu.ini --result-dir=$OUT/$v)"
    done
  done
  exit 0
fi

mkdir -p "$OUT"
bash "$T/ruleaza_articol1.sh" DOAR_COMPILARE=1 VARIANTE="${VARIANTE// /,}" OUT="$OUT" || exit 1
exec > >(tee -a "$OUT/ruleaza_adr.log") 2>&1
log "ADR simplu: variante {$VARIANTE}, configuratii {$CONFIGURATII}, iesirea in $OUT"
for v in $VARIANTE; do
  if [[ $v == aflora_original && ! -x "$OPP5/bin/opp_run" ]]; then
    log "SAR $v: AFLoRa original nu e instalat (vezi README.md)"; continue
  fi
  res=$OUT/$v; mkdir -p "$res"
  scrie_ini "$v" "$res/scenariu.ini"
  if [[ $v == aflora_original ]]; then envpath="$OPP5/bin:$PATH"; ldp="$OPP5/lib:$INET3/src"
  else envpath="$OPP/bin:$PATH"; ldp="$OPP/lib:$INET/src"; fi
  for c in $CONFIGURATII; do
    lg=$res/rulare_$c.log
    log "pornesc $v/$c"
    # shellcheck disable=SC2046
    if cron_pas "$v/$c" ruleaza_in "$(sim_of "$v")" "$lg" \
         env PATH="$envpath" LD_LIBRARY_PATH="$ldp:${LD_LIBRARY_PATH:-}" \
         $(sim_cmd "$v" "$c") -f "$res/scenariu.ini" --result-dir="$res" \
       && grep -q "Calling finish" "$lg"; then
      log "ok   $v/$c"
    else
      log "ESEC $v/$c (jurnal: $lg)"; grep -m1 -A3 -E "Error|error" "$lg" | sed 's/^/        /'
    fi
  done
done
log "gata; analiza: python3 -m lora_analysis adr_straturi --dir $OUT"
