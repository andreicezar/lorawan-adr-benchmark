#!/usr/bin/env bash
# Export JSON (scalari + parametri) pentru fiecare .sca dintr-un folder FLoRa, ca intrare pentru
# analiza FLoRa a baleiajelor (python3 -m lora_analysis snr|ned --sim flora --input <dir_json>).
# Acelasi format ca json_exports/ din campaniile initiale (complete_export_all_scenarios.sh), fara
# vectori (rularile campaniei finale nu inregistreaza vectori). 2026-10-06.
#
# Folosire:  bash ~/dev/scripturi/tools/exporta_json_flora.sh <folder cu .sca> <folder json>   (JOBS=8 implicit)
# Fisierele deja exportate se sar, deci comanda se poate relua.
set -uo pipefail
SRC=$1
OUT=$2
J=${JOBS:-8}
export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH
mkdir -p "$OUT"
exp1() {
  local f=$1 out=$2 b
  b=$(basename "$f" .sca)
  [[ -s "$out/${b}_scalars.json" ]] \
    || opp_scavetool export -F JSON -o "$out/${b}_scalars.json" -f "type =~ scalar" "$f" >/dev/null 2>&1
  [[ -s "$out/${b}_parameters.json" ]] \
    || opp_scavetool export -F JSON -o "$out/${b}_parameters.json" -f "type =~ parameter" "$f" >/dev/null 2>&1
}
export -f exp1
find "$SRC" -maxdepth 1 -name "*.sca" -print0 | xargs -0 -P "$J" -I{} bash -c 'exp1 "$1" "$2"' _ {} "$OUT"
echo "$(find "$OUT" -maxdepth 1 -name "*_scalars.json" | wc -l) rulari exportate in $OUT"
