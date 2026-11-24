#!/usr/bin/env bash
# Campaniile scurte ramase din campaniile initiale (2026-10-05), in conditiile campaniei finale
# (cadenta lucrarii, ciclul UE de 1%, ADRopt cu limita de 3 s, propagarea FLoRa, regula de putere
# a lucrarii):
#   snr       Tabelul I, randurile fara codare: baleiajul SNR fara FEC, -30..+10 dB, o poarta,
#             ADRopt si standard (FLoRa 2 x 405 rulari, ns-3 la fel)          -> python3 -m lora_analysis prag_fara_codare
#   garda     garda inerta cu pragul activ: + marja + prag + putere FARA garda, 1000 de dispozitive,
#             cu FEC (3 rulari pe simulator); trebuie sa reproduca bit cu bit varianta cu garda
#                                                                             -> python3 -m lora_analysis garda
#   downlink  Fig. 12, blocarea downlink-ului dupa SF-ul initial (18 + 18 rulari)
#                                                                             -> downlink_starvation/reproduce_ue.sh
# FLoRa: garda in fundal (3 procese), in paralel snr (5) si apoi downlink; ns-3 in paralel (3).
# Durata estimata: ~1,5-2 h (garda in FLoRa e cea mai lunga).
#
# Reluare (2026-10-05, dupa o repornire a laptopului in timpul garzii FLoRa): aceeasi comanda continua
# de unde a ramas. Se sare tot ce are iesirile complete (pe simulator si, la SNR, pe metoda); garda in
# FLoRa reia numai rularile neterminate (REIA=1: jurnalul fara "Calling finish()"). O rulare intrerupta
# se reia de la inceput (simulatoarele nu salveaza starea pe parcurs).
#
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_scurte.sh   (jurnal: ~/dev/rezultate/flora/redus/scurte.log)
#   PARTI="snr garda" ...   numai partile date (implicit toate trei)
#   DRY_RUN=1 ...           arata ce e complet si ce s-ar rula, apoi iese (fara compilare)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
NS=/home/andrei/dev/ns3/ns-3-dev
NR=$NS/results_redus
SIM=/home/andrei/dev/omnet/flora/simulations
R=$SIM/redus
PARTI=" ${PARTI:-snr garda downlink} "
export DRY_RUN=${DRY_RUN:-0}
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }
# iesirea unei comenzi: in jurnalul dat din redus/ sau, la DRY_RUN, pe ecran
spre() { local j=$1; shift; if [[ "$DRY_RUN" == "1" ]]; then "$@"; else "$@" > "$R/$j" 2>&1; fi; }

# rulari terminate: .sca FLoRa cu scalarii de la final; rezumate ns-3 cu un rand de date (nume unice:
# o rulare reluata, intr-un folder mai nou, o inlocuieste pe cea intrerupta)
sca_gata() { local f; for f in "$@"; do [[ -f "$f" ]] && grep -q "LoRa_NS_DER" "$f" && echo; done | wc -l; }
csv_gata() { local f; for f in "$@"; do [[ -f "$f" && "$f" != *_nodes.csv ]] && (( $(wc -l < "$f") >= 2 )) && basename "$f"; done | sort -u | wc -l; }
ultimul() { ls -d "$@" 2>/dev/null | tail -1; }
ns3_garda_gata() {
  local d; d=$(ultimul "$NR"/run_dense1k_n1000_ue_plflora_garda_*)
  [[ -n "$d" ]] && (( $(csv_gata "$d"/summaries/adropt_eta8_t0.05_pow_rep[0-2].csv) == 3 )) \
    && (( $(ls "$d"/summaries/adropt_eta8_t0.05_pow_rep[0-2]_nodes.csv 2>/dev/null | wc -l) == 3 ))
}
ns3_snr_gata() { local p=adropt; [[ $1 == adrttn ]] && p=adr
  (( $(csv_gata "$NR"/snr_fara_fec_ue/run_snr_*/summaries/${p}_snr*_gw1_nofec*.csv) >= 405 )); }
flora_garda_gata() { (( $(sca_gata "$R"/n1000_ue/dense1k_eta8_t0.05_pow-rep[0-2].sca) == 3 )); }
flora_snr_gata() { local d=snr_fara_fec_ue; [[ $1 == adrttn ]] && d=snr_fara_fec_adrttn_ue
  (( $(sca_gata "$R/$d"/*.sca) == 405 )); }
downlink_gata() {
  local d; d=$(ultimul "$NR"/dlstarv_ue_*)
  (( $(sca_gata "$R"/dlstarv_ue/dlstarv-*.sca) == 18 )) && [[ -n "$d" ]] && (( $(csv_gata "$d"/ns3_n*_sf*.csv) == 18 ))
}

[[ "$DRY_RUN" != "1" ]] && exec > >(tee -a "$R/scurte.log") 2>&1
log "campaniile scurte: parti {${PARTI# }}, DRY_RUN=$DRY_RUN"

declare -A GATA
ok() { "$@" && echo 1 || echo 0; }
GATA[ns3_garda]=$(ok ns3_garda_gata)
GATA[ns3_snr_adropt]=$(ok ns3_snr_gata adropt)
GATA[ns3_snr_adrttn]=$(ok ns3_snr_gata adrttn)
GATA[flora_garda]=$(ok flora_garda_gata)
GATA[flora_snr_adropt]=$(ok flora_snr_gata adropt)
GATA[flora_snr_adrttn]=$(ok flora_snr_gata adrttn)
GATA[downlink]=$(ok downlink_gata)
# fa <parte> <cheie> <text>: adevarat daca partea e ceruta si nu are deja iesirile complete
fa() { are "$1" || return 1; [[ "${GATA[$2]}" == 1 ]] && { log "$3: complet, sar"; return 1; }; return 0; }

if [[ "$DRY_RUN" != "1" ]]; then
  log "compilez ns-3 (adropt) si FLoRa"
  (cd "$NS" && ./ns3 build adropt) > "$R/scurte_build_ns3.log" 2>&1 \
    || { log "EROARE: compilarea ns-3 (redus/scurte_build_ns3.log)"; exit 1; }
  (export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH; cd /home/andrei/dev/omnet/flora && make MODE=release -j10) \
    > "$R/scurte_build_flora.log" 2>&1 \
    || { log "EROARE: compilarea FLoRa (redus/scurte_build_flora.log)"; exit 1; }
fi

ns3_parte() {
  cd "$NS" || exit 1
  if fa garda ns3_garda "ns-3: garda"; then
    log "ns-3: garda (3 rulari)"
    spre scurte_ns3_garda.log env N=1000 MOD=ue SET=garda PROPAGARE=flora NUM_JOBS=3 SKIP_BUILD=1 \
      bash scratch/adropt/run_dense1k_redus.sh
  fi
  for m in adropt adrttn; do
    fa snr ns3_snr_$m "ns-3: SNR fara FEC, $m" || continue
    log "ns-3: SNR fara FEC, $m (405 rulari)"
    spre scurte_ns3_snr_$m.log env FARA_FEC=1 UE=1 METODA=$m NUM_JOBS=3 bash scratch/adropt/run_snr_prag.sh
  done
  log "ns-3: gata (jurnale: redus/scurte_ns3_*.log)"
}
# la DRY_RUN totul ruleaza pe rand, ca iesirile sa nu se amestece
NS3=
if [[ "$DRY_RUN" == "1" ]]; then (ns3_parte); else (ns3_parte) & NS3=$!; fi

cd "$SIM" || exit 1
flora_garda() { N=1000 MOD=ue SET=garda REIA=1 JOBS=3 bash ruleaza_redus.sh; }
FLG=
if fa garda flora_garda "FLoRa: garda"; then
  log "FLoRa: garda, rularile neterminate (in fundal)"
  if [[ "$DRY_RUN" == "1" ]]; then flora_garda; else spre scurte_flora_garda.log flora_garda & FLG=$!; fi
fi
for m in adropt adrttn; do
  fa snr flora_snr_$m "FLoRa: SNR fara FEC, $m" || continue
  log "FLoRa: SNR fara FEC, $m (405 rulari)"
  FARA_FEC=1 UE=1 METODA=$m JOBS=5 bash ruleaza_redus_snr_prag.sh
done
if fa downlink downlink "blocarea downlink-ului"; then
  log "blocarea downlink-ului: FLoRa + ns-3 (18 + 18 rulari)"
  JOBS=4 bash /home/andrei/dev/scripturi/downlink_starvation/reproduce_ue.sh
fi
if [[ -n "$FLG" ]]; then
  wait "$FLG"
  cat "$R/scurte_flora_garda.log"
  flora_garda    # a doua incercare pentru eventualele esecuri
fi

if [[ "$DRY_RUN" == "1" ]]; then
  log "DRY_RUN: gata"
  exit 0
fi
log "astept ns-3"
[[ -n "$NS3" ]] && wait "$NS3"
are garda && { log "verificarea garzii"; python3 -m lora_analysis garda; }
are snr && { log "Tabelul I fara codare"; python3 -m lora_analysis prag_fara_codare; }
log "gata"
