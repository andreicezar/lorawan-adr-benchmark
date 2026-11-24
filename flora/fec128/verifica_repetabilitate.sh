#!/usr/bin/env bash
# Rulare de control (2026-10-12): 10 rulari reluate cu fereastra corectata (4 km la 100–200 de dispozitive,
# downlink la 200) nu sunt identice cu arhiva in afara decodarii. Aici se reia UNA dintre ele (4 km, 100 de
# dispozitive, standard, rep1; ~2 min) cu biblioteca VECHE si se compara cu arhiva si cu reluarea corectata:
#   - veche != arhiva  -> nerepetabilitatea FLoRa (ca pe 2026-10-06), nu corectia;
#   - veche == arhiva si nou != arhiva -> corectia schimba traiectoria: de investigat.
# Iesire: simulations/redus/_verificare_fec128/repetabilitate/. Folosire: bash ~/dev/omnet/flora_fec128/verifica_repetabilitate.sh
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
SIM=/home/andrei/dev/omnet/flora/simulations
OLD=/home/andrei/dev/omnet/flora/_vechi_2026-10-12_fereastra_fec/bin      # libflora.so de dinainte de corectie
FLORA_SRC=/home/andrei/dev/omnet/flora/src                                # NED-urile (identice in ambele)
INET_SRC=/home/andrei/dev/omnet/inet4.4/src
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
export LD_LIBRARY_PATH=/home/andrei/tools/omnetpp-6.2.0/lib:${LD_LIBRARY_PATH:-}
INI=redus_ned4km_ue.ini
OUT=../redus/_verificare_fec128/repetabilitate
cd "$SIM/examples"
r=$(opp_run -s -u Cmdenv -c General -f $INI -n ".:..:$FLORA_SRC:$INET_SRC" -q runs 2>/dev/null \
    | sed -nE 's/^Run ([0-9]+):.*\$nED=100,.*"adrttn".*\$repetition=1.*/\1/p' | head -1)
[[ -n "$r" ]] || { echo "nu gasesc rularea (nED=100, adrttn, rep1) in $INI"; exit 1; }
mkdir -p "$OUT"
echo "rulez $INI run $r cu biblioteca veche..."
opp_run -u Cmdenv -c General -r "$r" -f $INI -n ".:..:$FLORA_SRC:$INET_SRC" -l "$OLD/flora" -l "$INET_SRC/INET" \
  '--output-scalar-file='$OUT'/nedchan-both-d${dist}-ned${nED}-ngw${ngw}-${adrMethod}-rep${repetition}.sca' \
  '--output-vector-file='$OUT'/nedchan-both-d${dist}-ned${nED}-ngw${ngw}-${adrMethod}-rep${repetition}.vec' \
  > "$OUT/run$r.log" 2>&1 || { echo "ESEC (jurnal: $OUT/run$r.log)"; exit 1; }
F='nedchan-both-d4000-ned100-ngw1-"adrttn"-rep1.sca'
cd /home/andrei/dev/omnet/flora_fec128
echo "== biblioteca veche, reluata, fata de arhiva"
python3 fec128.py compara "$SIM/redus/ned4km_ue/$F" "$SIM/redus/_verificare_fec128/repetabilitate/$F"
echo "== biblioteca veche, reluata, fata de reluarea corectata"
python3 fec128.py compara "$SIM/redus/ned4km_ue_fec128/$F" "$SIM/redus/_verificare_fec128/repetabilitate/$F"
