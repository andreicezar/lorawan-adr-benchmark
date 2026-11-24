#!/usr/bin/env bash
# Scenariile PHY din articolul 1 (BASE, COLLISION, CAPTURE), cu setarile articolului, pe patru
# variante de FLoRa (2026-10-15):
#   flora132             FLoRa 1.3.2 neschimbat (eticheta v1.3.2)
#   aflora_original      AFLoRa v0.9 original (FLoRa 0.8, INET 3.6, OMNeT++ 5); sare daca nu e instalat
#   flora132_aflora      FLoRa 1.3.2 + AFLoRa (stratul 2 al ramurii, $REF_AFLORA) cu aflora.ini
#   flora132_aflora_noi  FLoRa 1.3.2 + AFLoRa + corectiile noastre (ramura) cu aflora.ini si ours.ini
# Scenariile sunt deterministe (sigma = 0, pozitii si momente de emisie fixe), deci cate o rulare pe
# configuratie: base 2028, collision 14, capture 294.
#
# Ini-ul fiecarei rulari (scenariu.ini, in folderul de rezultate) include neschimbat ini-ul scenariului
# din articolul 1 (omnet/flora/simulations/examples/omnetpp-scenario-<scenariu>.ini) si pune inaintea
# lui doar ce tine de varianta: fisierele de iesire, modul express, referinta pierderii pe drum unde
# parametrul PL_d0_db lipseste, fisierele XML ale variantei, vectorii, presetele variantei, iar la
# AFLoRa original numele din INET 3 (articol1/retea_inet3.ini). OMNeT++ ia prima intrare care se
# potriveste (si la cheile simple, ca network), deci acestea au prioritate; restul vine din articol.
#
# Codul variantelor flora132* sta in worktree-uri git ale ramurii, compilate aici, in
# omnet/flora132_validare/{baza,aflora,strat} (baza si strat sunt comune cu valideaza_straturi.sh: nu
# rulati cele doua scripturi in acelasi timp).
# Rezultatele: rezultate/flora/articol1_straturi/<varianta>/<scenariu>/ (.sca, .vec, scenariu.ini,
# rulare.log). Analiza: bash ~/dev/scripturi/tools/flora_straturi/analizeaza_articol1.sh
#
# Folosire (ruleaza doar utilizatorul):
#   bash ~/dev/scripturi/tools/flora_straturi/ruleaza_articol1.sh
#   bash ... VARIANTE=flora132,flora132_aflora SCENARII=collision   mai putin
#   bash ... REIA=1      sare peste scenariile care au deja toate rularile complete
#   bash ... DRY_RUN=1   scrie doar scenariu.ini-urile si arata comenzile (fara compilare si rulari)
#   bash ... DOAR_COMPILARE=1   compileaza variantele si iese (o pornire normala compileaza oricum intai)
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
SC=/home/andrei/dev/scripturi/tools/flora_straturi/articol1
# ini-urile scenariilor din articolul 1 (scenarios/phy_prevalidation din repo le indica)
INI_ART=${INI_ART:-/home/andrei/dev/omnet/flora/simulations/examples}
OUT=${OUT:-/home/andrei/dev/rezultate/flora/articol1_straturi}
CRON_DIR=$OUT   # cronometru: duratele si in $OUT/durate.tsv
REF_BAZA=${REF_BAZA:-v1.3.2}
REF_AFLORA=${REF_AFLORA:-61bf7f9}
REF_STRAT=${REF_STRAT:-flora-1.3.2-straturi}
# AFLoRa original: OMNeT++ 5.6.2 + INET 3.6.8, instalat 2026-10-15 (README.md)
AFLORA=${AFLORA_DIR:-/home/andrei/dev/omnet/aflora_original}
AFLORA_LIB=${AFLORA_LIB:-$AFLORA/src/flora}
INET3=${INET3_DIR:-/home/andrei/dev/omnet/inet3.6}
OPP5=${OMNETPP5_ROOT:-/home/andrei/tools/omnetpp-5.6.2}
VARIANTE=${VARIANTE:-"flora132 aflora_original flora132_aflora flora132_aflora_noi"}
SCENARII=${SCENARII:-"base collision capture"}
VARIANTE=${VARIANTE//,/ }; SCENARII=${SCENARII//,/ }
JOBS=${JOBS:-8}
BATCH=${BATCH:-40}
REIA=${REIA:-0}
# d0 la care cei 127,41 dB ficsi ai FLoRa dau 103,139 dB la 100 m: 100 * 10^((127,41 - 103,139) / 20,8)
D0_FLORA=1468.503548m
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
ruleaza_in() {  # <folder> <jurnal> <comanda...>: comanda pornita din folder, cu iesirea in jurnal
  local d=$1 j=$2; shift 2
  ( cd "$d" && "$@" > "$j" 2>&1 )
}

# varianta -> worktree, ref, presete (din simulations/ ale variantei), familia retelei
wt_of()      { case $1 in flora132) echo baza ;; flora132_aflora) echo aflora ;; flora132_aflora_noi) echo strat ;; esac; }
ref_of()     { case $1 in flora132) echo "$REF_BAZA" ;; flora132_aflora) echo "$REF_AFLORA" ;; flora132_aflora_noi) echo "$REF_STRAT" ;; esac; }
presete_of() { case $1 in flora132_aflora) echo "aflora.ini" ;; flora132_aflora_noi) echo "aflora.ini ours.ini" ;; esac; }
familie_of() { case $1 in aflora_original) echo inet3 ;; *) echo inet4 ;; esac; }
sim_of()     { case $1 in aflora_original) echo "$AFLORA/simulations" ;; *) echo "$WT/$(wt_of "$1")/simulations" ;; esac; }

# scenariu -> numarul de rulari si de ED-uri, numele fisierelor de rezultate (ca in articol)
rulari_of() { case $1 in base) echo 2028 ;; collision) echo 14 ;; capture) echo 294 ;; esac; }
ed_of()     { case $1 in base) echo 1 ;; *) echo 2 ;; esac; }
# shellcheck disable=SC2016
nume_of()   { case $1 in
  base)      echo '${pathLossType}-n1-gw1-d${dist}m-sf${sf}-tp${tp}' ;;
  collision) echo '${pathLossType}-n2-gw1-d${dist}m-sf${sf}-tp${tp}_collision' ;;
  capture)   echo '${pathLossType}-n2-gw1-d${dist}m-sf${sf}-tp${tp}_capture' ;; esac; }

# rulari complete dintr-un folder: fiecare ED a trimis cele 9 pachete (o rulare oprita scrie si ea
# un .sca, dar cu mai putine pachete)
complete() {
  local d=$1 n=$2 c=0 f
  for f in "$d"/*.sca; do
    [[ -e "$f" ]] || continue
    [[ $(grep -c -E '^scalar \S+\.loRaNodes\[[0-9]+\]\.\S+ sentPackets 9$' "$f") -eq $n ]] && c=$((c + 1))
  done
  echo $c
}

scrie_ini() {  # <varianta> <scenariu> <fisier>
  local v=$1 s=$2 f=$3 sim fam p nume
  sim=$(sim_of "$v"); fam=$(familie_of "$v"); nume=$(nume_of "$s")
  {
    echo "# Generat de ruleaza_articol1.sh la $(date '+%Y-%m-%d %H:%M'): varianta $v, scenariul $s."
    echo "# OMNeT++ ia prima intrare care se potriveste: intrarile de aici au prioritate fata de presete"
    echo "# si fata de ini-ul scenariului din articolul 1, inclus neschimbat la sfarsit."
    echo "[General]"
    echo "# Iesirea in folderul rularii: ini-ul articolului scrie in ../results, adica peste rezultatele lui"
    echo "output-scalar-file = \${resultdir}/$nume.sca"
    echo "output-vector-file = \${resultdir}/$nume.vec"
    echo "# Fara jurnalul trace din ini-ul articolului: aceleasi rezultate, rulare mult mai rapida"
    echo "cmdenv-express-mode = true"
    echo "# opp_runall porneste --cmdenv-redirect-output=true: iesirea Cmdenv a fiecarei rulari (si erorile ei)"
    echo "# merge aici, nu in logs/ din folderul ini-ului articolului"
    echo "cmdenv-output-file = \${resultdir}/$nume.out"
    if [[ $v != flora132_aflora_noi ]]; then
      echo "# Referinta pierderii pe drum. Varianta nu are parametrul PL_d0_db (articolul: 103,139 dB la"
      echo "# d0 = 100 m); cei 127,41 dB ficsi ai FLoRa la d0 = $D0_FLORA dau aceeasi functie."
      echo "**.d0 = $D0_FLORA"
    fi
    echo "# Fisierele XML ale variantei (ini-ul articolului le ia din omnet/flora/simulations)"
    echo "**.loRaNodes[*].LoRaNic.radio.energyConsumer.configFile = xmldoc(\"$sim/energyConsumptionParameters.xml\")"
    if [[ $fam == inet4 ]]; then
      echo "**.ipv4Delayer.config = xmldoc(\"$sim/cloudDelays.xml\")"
    else
      echo "**.delayer.config = xmldoc(\"$sim/cloudDelays.xml\")"
    fi
    echo "# Vectorii: ai aplicatiilor (ED si server), SF/TP pe cadru din MAC-ul ED si urmele trace_*"
    echo "**.app[*].*.vector-recording = true"
    echo "**.udpApp[*].*.vector-recording = true"
    echo "**.SimpleLoRaApp.*.vector-recording = true"
    echo "**.LoRaNic.mac.SF*.vector-recording = true"
    echo "**.LoRaNic.mac.TP*.vector-recording = true"
    echo "**.trace_*.vector-recording = true"
    echo "**.vector-recording = false"
    for p in $(presete_of "$v"); do echo "include $sim/$p"; done
    if [[ $fam == inet3 ]]; then echo "include $SC/retea_inet3.ini"; fi
    echo "include $INI_ART/omnetpp-scenario-$s.ini"
  } > "$f"
}

# comanda de simulare a variantei (fara -f si --result-dir)
sim_cmd() {
  local v=$1 d
  if [[ $v == aflora_original ]]; then
    echo "$OPP5/bin/opp_run -u Cmdenv -c General -n $AFLORA/simulations:$AFLORA/src:$INET3/src -l $AFLORA_LIB -l $INET3/src/INET"
  else
    d=$WT/$(wt_of "$v")
    echo "$OPP/bin/opp_run -u Cmdenv -c General -n $d/simulations:$d/src:$INET/src -l $d/src/flora -l $INET/src/INET"
  fi
}

disponibila() {  # AFLoRa original: biblioteca si lantul OMNeT++ 5 / INET 3.6
  [[ $1 != aflora_original ]] && return 0
  [[ -f "$(dirname "$AFLORA_LIB")/lib$(basename "$AFLORA_LIB").so" && -f "$INET3/src/libINET.so" && -x "$OPP5/bin/opp_run" ]]
}

if [[ "${DRY_RUN:-0}" != "1" ]]; then
  [[ -f "$INET/src/libINET.so" ]] || { log "EROARE: lipseste $INET/src/libINET.so"; exit 1; }
  [[ -x "$OPP/bin/opp_runall" ]] || { log "EROARE: lipseste $OPP/bin/opp_runall"; exit 1; }
  mkdir -p "$OUT"
  exec > >(tee -a "$OUT/ruleaza.log") 2>&1
fi
log "articolul 1 pe straturi: variante {$VARIANTE}, scenarii {$SCENARII}, iesirea in $OUT"
for s in $SCENARII; do
  [[ -n "$(rulari_of "$s")" ]] || { log "EROARE: scenariu necunoscut $s (base, collision, capture)"; exit 1; }
  [[ -f "$INI_ART/omnetpp-scenario-$s.ini" ]] || { log "EROARE: lipseste ini-ul articolului $INI_ART/omnetpp-scenario-$s.ini"; exit 1; }
done

# worktree-urile si compilarea (o data pe varianta, la fiecare pornire; make reface doar ce s-a schimbat)
for v in $VARIANTE; do
  if [[ $v == aflora_original ]]; then
    disponibila "$v" || continue
    if [[ "${DRY_RUN:-0}" == "1" ]]; then
      log "AFLoRa original: $AFLORA ($(git -C "$AFLORA" log --oneline -1 2>/dev/null || echo '?'))"
      continue
    fi
    ( export PATH=$OPP5/bin:/usr/local/bin:/usr/bin:/bin LD_LIBRARY_PATH=$OPP5/lib:$INET3/src
      cd "$AFLORA/src" && make MODE=release -j"$JOBS" > "$OUT/compilare_aflora_original.log" 2>&1 ) \
      || { log "EROARE: compilarea AFLoRa original (jurnal: $OUT/compilare_aflora_original.log)"; exit 1; }
    log "compilat AFLoRa original: $(git -C "$AFLORA" log --oneline -1)"
    continue
  fi
  w=$(wt_of "$v"); ref=$(ref_of "$v"); d=$WT/$w
  [[ -n "$w" ]] || { log "EROARE: varianta necunoscuta $v"; exit 1; }
  if [[ "${DRY_RUN:-0}" == "1" ]]; then
    log "worktree $d <- $ref ($(git -C "$REPO" rev-parse --short "$ref^{commit}" 2>/dev/null || echo '?'))"
    continue
  fi
  if [[ ! -d "$d" ]]; then
    git -C "$REPO" worktree add --detach -q "$d" "$ref" || { log "EROARE: worktree $d"; exit 1; }
  else
    git -C "$d" checkout --detach -q "$ref" || { log "EROARE: checkout $ref in $d"; exit 1; }
  fi
  ( export PATH=$OPP/bin:$PATH
    cd "$d" && { [[ -f src/Makefile ]] || make makefiles INET_DIR=../../inet4.6 > /dev/null; } \
      && make MODE=release -j"$JOBS" > "$OUT/compilare_$w.log" 2>&1 ) \
    || { log "EROARE: compilarea $w (jurnal: $OUT/compilare_$w.log)"; exit 1; }
  log "compilat $w: $(git -C "$d" log --oneline -1)"
done
if [[ "${DOAR_COMPILARE:-0}" == "1" && "${DRY_RUN:-0}" != "1" ]]; then
  log "DOAR_COMPILARE: variantele sunt compilate; nu pornesc nicio rulare"
  exit 0
fi

for v in $VARIANTE; do
  if ! disponibila "$v"; then
    log "SAR $v: AFLoRa original nu e instalat ($AFLORA_LIB, $INET3, $OPP5; vezi README.md)"
    continue
  fi
  for s in $SCENARII; do
    res=$OUT/$v/$s; n=$(rulari_of "$s"); ned=$(ed_of "$s")
    if [[ "${DRY_RUN:-0}" == "1" ]]; then
      mkdir -p "$res"; scrie_ini "$v" "$s" "$res/scenariu.ini"
      echo "  $(sim_cmd "$v") -f $res/scenariu.ini --result-dir=$res   ($n rulari)"
      continue
    fi
    mkdir -p "$res"
    if [[ $REIA == 1 && $(complete "$res" "$ned") -eq $n ]]; then
      log "sar  $v/$s: $n rulari complete"
      continue
    fi
    scrie_ini "$v" "$s" "$res/scenariu.ini"
    log "pornesc $v/$s ($n rulari)"
    if [[ $v == aflora_original ]]; then
      runall=$OPP5/bin/opp_runall; envpath="$OPP5/bin:$PATH"; ldp="$OPP5/lib:$INET3/src"
    else
      runall=$OPP/bin/opp_runall; envpath="$OPP/bin:$PATH"; ldp="$OPP/lib:$INET/src"
    fi
    # opp_runall prin python3: cel din OMNeT++ 5.6.2 cere comanda `python`, care pe Ubuntu 22.04 lipseste;
    # cron_pas scrie durata scenariului (rulari, procese) in tabelul cronometrului
    # shellcheck disable=SC2046
    cron_pas "$v/$s ($n rulari, $JOBS procese)" ruleaza_in "$res" "$res/rulare.log" \
      env PATH="$envpath" LD_LIBRARY_PATH="$ldp:${LD_LIBRARY_PATH:-}" \
      python3 "$runall" -j "$JOBS" -b "$BATCH" $(sim_cmd "$v") -f "$res/scenariu.ini" --result-dir="$res"
    c=$(complete "$res" "$ned")
    if [[ $c -eq $n ]]; then log "ok   $v/$s: $c/$n rulari complete"
    else
      log "ESEC $v/$s: $c/$n rulari complete (jurnal: $res/rulare.log; iesirea fiecarei rulari: $res/*.out)"
      # prima eroare, din iesirea rularilor
      grep -h -m1 -A3 -E "Error|error" "$res"/*.out 2>/dev/null | head -6 | sed 's/^/        /'
    fi
  done
done
log "gata; analiza: bash ~/dev/scripturi/tools/flora_straturi/analizeaza_articol1.sh"
