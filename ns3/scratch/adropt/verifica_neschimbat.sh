#!/usr/bin/env bash
# Binarul adropt da aceleasi rezultate, bit cu bit, dupa o schimbare a bibliotecii lorawan care nu trebuia sa
# schimbe nimic? Reruleaza comenzile probei agricole (run_agricol.sh ETAPA=proba, N = 100, 9 rulari, cateva
# secunde fiecare) cu iesirile intr-un folder separat si le compara octet cu octet cu rezultatele probei de
# referinta (ns-3 e repetabil bit cu bit). Prima folosire, 2026-10-17: GatewayLoraPhy::sensitivity nu mai e
# const (scratch/reale il poate trece pe valorile SX1301); referinta = proba din 2026-10-17 10:20, facuta cu
# binarul din 2026-10-16 23:32.
# 2026-11-17 22:27 (dupa constructia Garlisi): 6 / 9; cele 3 rulari faraadr difereau (+0,2 pp), pentru ca
# --edAdrBit (implicit true) pornea bitul ADR si fara ADR la server. Reparat 2026-12-04 (--edAdrBit=auto,
# iar run_agricol.sh da bitul explicit).
#
# Folosire:
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/verifica_neschimbat.sh
#   bash ~/dev/ns3/ns-3-dev/scratch/adropt/verifica_neschimbat.sh REF=<folderul de referinta>
# Iesirea: "identic <rulare>" sau "DIFERIT <rulare>" pe fiecare rulare si verdictul la sfarsit.
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
NS3=/home/andrei/dev/ns3/ns-3-dev
REF=${REF:-/home/andrei/dev/rezultate/ns3/agricol/proba}
OUT=/home/andrei/dev/rezultate/ns3/agricol/verificare_$(date +%Y%m%d_%H%M)
mkdir -p "$OUT"
CRON_DIR=$OUT
comenzi=$(mktemp)
cron_la_iesire 'rm -f "$comenzi"'
bash "$NS3/scratch/adropt/run_agricol.sh" ETAPA=proba CAZURI=ideal,rural,rural2 DRY_RUN=1 | grep -E '^  /' > "$comenzi"
[[ -s "$comenzi" ]] || { echo "EROARE: run_agricol.sh ETAPA=proba DRY_RUN=1 nu a dat nicio comanda"; exit 1; }
identice=0; diferite=0
while read -r linie; do
  ref=$(grep -o -- '--outputFile=[^ ]*' <<< "$linie" | cut -d= -f2)
  nume=$(basename "$ref")
  if [[ ! -s "$REF/$nume" ]]; then
    echo "lipseste referinta $REF/$nume, sar"
    continue
  fi
  cmd=${linie/--outputFile=$ref/--outputFile=$OUT/$nume}
  # shellcheck disable=SC2086
  $cmd > "$OUT/${nume%.csv}.log" 2>&1
  if cmp -s "$REF/$nume" "$OUT/$nume" && cmp -s "$REF/${nume%.csv}_nodes.csv" "$OUT/${nume%.csv}_nodes.csv"; then
    echo "identic $nume"; identice=$((identice + 1))
  else
    echo "DIFERIT $nume"; diferite=$((diferite + 1))
  fi
done < "$comenzi"
echo "verdict: $identice identice, $diferite diferite (iesirile in $OUT)"
[[ $diferite -eq 0 && $identice -gt 0 ]]
