#!/usr/bin/env bash
# Analiza rularilor din ruleaza_articol1.sh (2026-10-15), in trei pasi:
#   1. exportul JSON al fiecarei rulari, in rezultate/flora/articol1_straturi/<varianta>/<scenariu>/json/
#      (scalari, parametri, histograme, vectorii aplicatiilor si ai MAC-ului ED, urmele trace_*);
#      fisierele deja exportate se sar, deci pasul se poate relua;
#   2. analizorul PHY FLoRa al articolului 1 pe fiecare varianta si scenariu:
#      python3 -m lora_analysis phy --sim flora -i <json> -s <scenariu> --ini <ini-ul articolului>
#      -> rezultate/analize/flora_straturi/articol1/<varianta>/<scenariu>/ (LogDistance/detailed.csv,
#      figuri, raport), cu aceleasi definitii ca in articol;
#   3. comparatia variantelor intre ele, cu FLoRa-ul articolului (vechiul nostru fork, rularile din
#      2026-07-20) si cu ns-3: python3 -m lora_analysis phy_straturi
#      -> rezultate/analize/flora_straturi/articol1/comparatie/.
# Nu porneste nicio simulare.
#
# Folosire:  bash ~/dev/scripturi/tools/flora_straturi/analizeaza_articol1.sh
#            bash ... VARIANTE=flora132,flora132_aflora SCENARII=base JOBS=8    bash ... PASI=3   (doar comparatia)
# Variabilele se dau ca argumente NUME=valoare (merge si din PowerShell) sau, in bash, ca
# NUME=valoare bash ...; listele pot folosi virgula in loc de spatiu.
set -uo pipefail
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
RUN=${RUN:-/home/andrei/dev/rezultate/flora/articol1_straturi}
AN=${AN:-/home/andrei/dev/rezultate/analize/flora_straturi/articol1}
OPP=${OMNETPP_ROOT:-/home/andrei/tools/omnetpp-6.2.0}
INI_ART=/home/andrei/dev/omnet/flora/simulations/examples
VARIANTE=${VARIANTE:-"flora132 aflora_original flora132_aflora flora132_aflora_noi"}
SCENARII=${SCENARII:-"base collision capture"}
PASI=${PASI:-"1 2 3"}
VARIANTE=${VARIANTE//,/ }; SCENARII=${SCENARII//,/ }; PASI=${PASI//,/ }
JOBS=${JOBS:-8}
export PATH=$OPP/bin:$PATH
export LD_LIBRARY_PATH=$OPP/lib:${LD_LIBRARY_PATH:-}
export PYTHONPATH=/home/andrei/dev/scripturi${PYTHONPATH:+:$PYTHONPATH}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ " $PASI " == *" $1 "* ]]; }

# un fisier JSON e gata doar daca exportul s-a terminat (se incheie cu "}"); un export intrerupt lasa
# un fisier trunchiat, care altfel ar fi sarit la reluare
json_ok() { [[ -s "$1" && "$(tail -c 3 "$1" | tr -d '[:space:]')" == *"}" ]]; }
# un export: <fisier json> <filtru> <fisier de rezultate>; scris intai temporar, mutat doar daca reuseste
exp_json() {
  json_ok "$1" && return 0
  opp_scavetool export -F JSON -o "$1.tmp" -f "$2" "$3" > /dev/null 2>&1 && mv -f "$1.tmp" "$1" || rm -f "$1.tmp"
}
# exportul unei rulari: <fisier .sca> <folder json>
exp1() {
  local f=$1 out=$2 b vec
  b=$(basename "$f" .sca); vec=${f%.sca}.vec
  exp_json "$out/${b}_scalars.json" 'type =~ scalar' "$f"
  exp_json "$out/${b}_parameters.json" 'type =~ parameter' "$f"
  exp_json "$out/${b}_histograms.json" 'type =~ histogram' "$f"
  [[ -f "$vec" ]] || return 0
  # aplicatiile (INET 4: app[*]; INET 3: SimpleLoRaApp, udpApp[*]) si MAC-ul ED (SF/TP pe cadru)
  exp_json "$out/${b}_app_vectors.json" \
    'type =~ vector AND (module =~ "**.app[*]" OR module =~ "**.udpApp[*]" OR module =~ "**.SimpleLoRaApp" OR module =~ "**.LoRaNic.mac") AND NOT name =~ "trace_*"' \
    "$vec"
  # urmele trace_* exista doar in codul nostru (se cauta declaratiile de vector, nu configuratia din antet)
  if grep -q -m1 -E '^vector [0-9]+ \S+ "?trace_' "$vec"; then
    exp_json "$out/${b}_trace_vectors.json" 'type =~ vector AND name =~ "trace_*"' "$vec"
  fi
  return 0
}
export -f json_ok exp_json exp1

if are 1; then
  for v in $VARIANTE; do
    for s in $SCENARII; do
      d=$RUN/$v/$s
      [[ -d "$d" ]] && compgen -G "$d/*.sca" > /dev/null || { log "lipsesc rularile $v/$s ($d)"; continue; }
      mkdir -p "$d/json"
      find "$d" -maxdepth 1 -name '*.sca' -print0 | xargs -0 -P "$JOBS" -I{} bash -c 'exp1 "$1" "$2"' _ {} "$d/json"
      log "export $v/$s: $(find "$d/json" -maxdepth 1 -name '*_scalars.json' | wc -l) rulari"
    done
  done
fi

if are 2; then
  for v in $VARIANTE; do
    for s in $SCENARII; do
      j=$RUN/$v/$s/json
      compgen -G "$j/*_scalars.json" > /dev/null || { log "lipseste exportul $v/$s"; continue; }
      mkdir -p "$AN/$v/$s"
      if python3 -m lora_analysis phy --sim flora -i "$j" -s "$s" -o "$AN/$v/$s" \
           --ini "$INI_ART/omnetpp-scenario-$s.ini" -q > "$AN/$v/$s/analiza.log" 2>&1; then
        log "analiza $v/$s: $AN/$v/$s/LogDistance/detailed.csv"
      else
        log "ESEC analiza $v/$s (jurnal: $AN/$v/$s/analiza.log)"
      fi
    done
  done
fi

if are 3; then
  python3 -m lora_analysis phy_straturi --dir "$AN" --out "$AN/comparatie"
fi
