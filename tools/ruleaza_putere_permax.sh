#!/usr/bin/env bash
# Doua campanii ramase din campaniile initiale (2026-10-05), in conditiile campaniei finale (cadenta
# lucrarii, ciclul UE de 1% pe dispozitive, ADRopt cu limita de 3 s, propagarea FLoRa si in ns-3,
# regula de putere a articolului):
#   putere  controlul de putere pe topologia de verificare (500 de dispozitive, raza dubla), peste
#           ADRopt + limita + marja (eta 8) + prag (t 0,05): fara garda si cu garda r = 0,3, fara si
#           cu FEC, 3 repetitii = 12 rulari pe simulator (Tabelul III, randul cu "reguli diferite")
#                                               -> python3 -m lora_analysis pasi --set verificare_putere
#   permax  pragul de retransmisii la PERmax 0,25, fara FEC, cu eta = 8, celula densa cu 1000 de
#           dispozitive: cu si fara prag, 3 repetitii = 6 rulari pe simulator (Fig. 10 dreapta,
#           Tabelul III); perechea la 0,01 vine din campania finala (P2)
#                                               -> python3 -m lora_analysis pasi --set permax
#
# Ordinea tine de memorie (WSL are 12 GB, iar garda din ruleaza_scurte.sh poate rula inca):
#   ns-3   ambele campanii, 3 procese, in fundal (sub 0,4 GB pe proces)
#   FLoRa  putere: 2 procese cat timp ruleaza garda (o rulare de garda ajunge la ~2 GB), apoi 4;
#          permax: dupa putere si dupa garda, 3 procese (fara FEC, la 1000 de dispozitive, un proces
#          ajunge la ~2,9 GB)
# Durata estimata: ~7,5-8 h (permax in FLoRa ia ~5 h din ele).
# Reluare: aceeasi comanda continua de unde a ramas; se sare ce e complet, iar in FLoRa se reiau
# numai rularile neterminate (REIA=1). O rulare intrerupta se reia de la inceput.
#
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_putere_permax.sh   (jurnal: ~/dev/rezultate/flora/redus/putere_permax.log)
#   PARTI="putere" ...   numai partile date (implicit amandoua)
#   DRY_RUN=1 ...        arata ce e complet si ce s-ar rula, apoi iese (fara compilare)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
DEV=/home/andrei/dev
NS=$DEV/ns3/ns-3-dev
NR=$NS/results_redus
SIM=$DEV/omnet/flora/simulations
R=$SIM/redus
PARTI=" ${PARTI:-putere permax} "
export DRY_RUN=${DRY_RUN:-0}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }
# iesirea unei comenzi: in jurnalul dat din redus/ sau, la DRY_RUN, pe ecran
spre() { local j=$1; shift; if [[ "$DRY_RUN" == "1" ]]; then "$@"; else "$@" > "$R/$j" 2>&1; fi; }
garda_ruleaza() { pgrep -f "[r]uleaza_scurte.sh" >/dev/null; }

# rulari terminate: .sca FLoRa cu scalarii de la final; rezumate ns-3 cu un rand de date (nume unice)
sca_gata() { local f; for f in "$@"; do [[ -f "$f" ]] && grep -q "LoRa_NS_DER" "$f" && echo; done | wc -l; }
csv_gata() { local f; for f in "$@"; do [[ -f "$f" && "$f" != *_nodes.csv ]] && (( $(wc -l < "$f") >= 2 )) && basename "$f"; done | sort -u | wc -l; }
ultimul() { ls -d "$@" 2>/dev/null | tail -1; }
ns3_putere_gata() {
  local a b; a=$(ultimul "$NR"/run_holdout_putere_plflora_plasa_*); b=$(ultimul "$NR"/run_holdout_putere_plflora_2*)
  [[ -n "$a" && -n "$b" ]] && (( $(csv_gata "$a"/summaries/eta8_t0.05_pow*_dc_fecfalse_rep[0-2].csv) == 6 )) \
    && (( $(csv_gata "$b"/summaries/eta8_t0.05_pow*_dc_fectrue_rep[0-2].csv) == 6 ))
}
ns3_permax_gata() {
  local d; d=$(ultimul "$NR"/run_dense1k_n1000_ue_plflora_permax_plasa_*)
  [[ -n "$d" ]] && (( $(csv_gata "$d"/summaries/adropt_eta8*_nofec_pm0.25_rep[0-2].csv) == 6 ))
}
flora_putere_gata() { (( $(sca_gata "$R"/holdout_nou/holdout_eta8_t0.05_pow*_dc-fec*-rep[0-2].sca) == 12 )); }
flora_permax_gata() { (( $(sca_gata "$R"/n1000_ue/dense1k_nofec_eta8*_pm0.25-rep[0-2].sca) == 6 )); }

[[ "$DRY_RUN" != "1" ]] && exec > >(tee -a "$R/putere_permax.log") 2>&1
log "putere + permax: parti {${PARTI# }}, DRY_RUN=$DRY_RUN"

declare -A GATA
ok() { "$@" && echo 1 || echo 0; }
GATA[ns3_putere]=$(ok ns3_putere_gata)
GATA[ns3_permax]=$(ok ns3_permax_gata)
GATA[flora_putere]=$(ok flora_putere_gata)
GATA[flora_permax]=$(ok flora_permax_gata)
# fa <parte> <cheie> <text>: adevarat daca partea e ceruta si nu are deja iesirile complete
fa() { are "$1" || return 1; [[ "${GATA[$2]}" == 1 ]] && { log "$3: complet, sar"; return 1; }; return 0; }

if [[ "$DRY_RUN" != "1" ]]; then
  log "compilez ns-3 (adropt) si FLoRa"
  (cd "$NS" && ./ns3 build adropt) > "$R/putere_permax_build_ns3.log" 2>&1 \
    || { log "EROARE: compilarea ns-3 (redus/putere_permax_build_ns3.log)"; exit 1; }
  (export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH; cd $DEV/omnet/flora && make MODE=release -j10) \
    > "$R/putere_permax_build_flora.log" 2>&1 \
    || { log "EROARE: compilarea FLoRa (redus/putere_permax_build_flora.log)"; exit 1; }
fi

ns3_parte() {
  cd "$NS" || exit 1
  if fa putere ns3_putere "ns-3: putere"; then
    log "ns-3: putere pe topologia de verificare (12 rulari)"
    spre putere_permax_ns3_putere.log env SET=putere NUM_JOBS=3 SKIP_BUILD=1 bash scratch/adropt/run_holdout_nou.sh
  fi
  if fa permax ns3_permax "ns-3: permax"; then
    log "ns-3: pragul la PERmax 0,25 (6 rulari)"
    spre putere_permax_ns3_permax.log env N=1000 MOD=ue SET=permax PROPAGARE=flora NUM_JOBS=3 SKIP_BUILD=1 \
      bash scratch/adropt/run_dense1k_redus.sh
  fi
  log "ns-3: gata (jurnale: redus/putere_permax_ns3_*.log)"
}
# la DRY_RUN totul ruleaza pe rand, ca iesirile sa nu se amestece
NS3=
if [[ "$DRY_RUN" == "1" ]]; then (ns3_parte); else (ns3_parte) & NS3=$!; fi

cd "$SIM" || exit 1
# numarul de procese FLoRa la putere: GNU parallel reciteste fisierul dupa fiecare rulare terminata
PROC=$R/putere_permax.procese
if fa putere flora_putere "FLoRa: putere"; then
  if garda_ruleaza; then echo 2 > "$PROC"; else echo 4 > "$PROC"; fi
  log "FLoRa: putere pe topologia de verificare (12 rulari, $(cat "$PROC") procese$(garda_ruleaza && echo '; 4 dupa garda'))"
  VEGHE=
  if [[ "$DRY_RUN" != "1" ]] && garda_ruleaza; then
    ( while garda_ruleaza; do sleep 60; done
      echo 4 > "$PROC"; log "garda s-a terminat: puterea in FLoRa trece la 4 procese" ) &
    VEGHE=$!
  fi
  JOBS=$PROC SET=putere REIA=1 bash ruleaza_redus_holdout.sh
  [[ -n "$VEGHE" ]] && kill "$VEGHE" 2>/dev/null
fi
if fa permax flora_permax "FLoRa: permax"; then
  if [[ "$DRY_RUN" != "1" ]] && garda_ruleaza; then
    log "FLoRa: astept sa se termine garda (permax are nevoie de ~9 GB)"
    while garda_ruleaza; do sleep 60; done
  fi
  log "FLoRa: pragul la PERmax 0,25 (6 rulari, 3 procese)"
  N=1000 MOD=ue SET=permax REIA=1 JOBS=3 bash ruleaza_redus.sh
fi

if [[ "$DRY_RUN" == "1" ]]; then
  log "DRY_RUN: gata"
  exit 0
fi
log "astept ns-3"
[[ -n "$NS3" ]] && wait "$NS3"
cd "$DEV" || exit 1
if are putere; then
  log "controlul de putere pe topologia de verificare (standardul din P3, marja + prag din P5)"
  python3 -m lora_analysis pasi --set verificare_putere --flora "$R/holdout_nou" --ns3 \
    "$NR"/run_holdout_nou_plflora_20261002_005034 "$NR"/run_holdout_nou_plflora_plasa_20261002_003320 \
    "$NR"/run_holdout_dc_plflora_20261002_195700 "$NR"/run_holdout_dc_plflora_plasa_20261002_194941 \
    "$(ultimul "$NR"/run_holdout_putere_plflora_2*)" "$(ultimul "$NR"/run_holdout_putere_plflora_plasa_*)"
fi
if are permax; then
  log "pragul la PERmax 0,25 fata de 0,01 (perechea la 0,01 din P2)"
  python3 -m lora_analysis pasi --set permax --flora "$R/n1000_ue" --ns3 \
    "$NR"/run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746 \
    "$(ultimul "$NR"/run_dense1k_n1000_ue_plflora_permax_plasa_*)"
fi
log "gata"
