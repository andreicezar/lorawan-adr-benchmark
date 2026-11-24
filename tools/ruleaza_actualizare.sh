#!/usr/bin/env bash
# P6 (2026-10-05): figurile ramase pe campaniile initiale, refacute in conditiile campaniei finale:
# cadenta lucrarii, propagarea FLoRa in ambele simulatoare, ciclul UE de 1% pe dispozitive,
# ADRopt cu limita de 3 s in cautare si regula de putere a articolului in ambele porturi.
#   0. compilarea ns-3 si FLoRa, apoi tools/verifica_regula_putere.py (100 de dispozitive, ~43 de
#      cadre); daca regula nu se aplica, bratele cu putere se sar, restul ruleaza
#   1. putere — frontiera energiei (fig10_energy_frontier.png): celula densa, 1000 de dispozitive,
#      cu FEC: ADRopt + putere, + putere cu garda (r = 0,3), ADRopt + marja + prag + putere cu garda
#      (ADRopt, + marja, + marja + prag si standard exista din P2, aceleasi conditii)
#   2. ned4km — inversiunea de ordine la 4 km (gen_fig3.py): o poarta, 1 / 10 / 50 / 100 / 200 de
#      dispozitive, Rayleigh + umbrire, cu FEC: ADRopt si standard
#   3. rw — pornirea flotei (fig9_rw_adrcmds.png): SF12 / 14 dBm, fara FEC, 1 / 2 / 4 porti,
#      1000 de dispozitive: standard, ADRopt, ADRopt + marja + prag
# ns-3 ruleaza in paralel cu FLoRa (3 procese). FLoRa: 1 cu 6 procese, 2 cu 9, 3 cu 3 (fara FEC,
# ~2,9 GB pe proces), apoi REIA pentru ce a oprit memoria. Durata estimata: ns-3 ~3,5 h;
# FLoRa ~4 h pentru 1 + 2 si ~20 h pentru 3.
#
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_actualizare.sh
#            (jurnalul: ~/dev/rezultate/flora/redus/actualizare.log; ns-3: actualizare_ns3_*.log)
#   PARTI="putere ned4km" ...   numai partile date (implicit toate trei)
#   DRY_RUN=1 ...               numara rularile si iese (fara compilare si verificare)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
NS=/home/andrei/dev/ns3/ns-3-dev
SIM=/home/andrei/dev/omnet/flora/simulations
R=$SIM/redus
PARTI=" ${PARTI:-putere ned4km rw} "
export DRY_RUN=${DRY_RUN:-0}
PL_FLORA="--pathLossExponent=2.08 --refDistance=100 --refLoss=103.139"
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }
[[ "$DRY_RUN" != "1" ]] && exec > >(tee -a "$R/actualizare.log") 2>&1
log "P6: parti {${PARTI# }}, DRY_RUN=$DRY_RUN"

if [[ "$DRY_RUN" != "1" ]]; then
  log "compilez ns-3 (adropt)"
  (cd "$NS" && ./ns3 build adropt) > "$R/actualizare_build_ns3.log" 2>&1 \
    || { log "EROARE: compilarea ns-3 (redus/actualizare_build_ns3.log)"; exit 1; }
  log "compilez FLoRa"
  (export PATH=/home/andrei/tools/omnetpp-6.2.0/bin:$PATH; cd /home/andrei/dev/omnet/flora && make MODE=release -j10) \
    > "$R/actualizare_build_flora.log" 2>&1 \
    || { log "EROARE: compilarea FLoRa (redus/actualizare_build_flora.log)"; exit 1; }
  if are putere; then
    log "verific regula de putere in ambele porturi"
    if ! python3 /home/andrei/dev/scripturi/tools/verifica_regula_putere.py; then
      log "ATENTIE: regula de putere nu se aplica; sar bratele cu putere, rulez restul"
      PARTI=${PARTI/ putere / }
    fi
  fi
fi

(
  cd "$NS" || exit 1
  if are putere; then
    log "ns-3 1/3: bratele cu putere (9 rulari)"
    N=1000 MOD=ue SET=putere PROPAGARE=flora NUM_JOBS=3 SKIP_BUILD=1 \
      bash scratch/adropt/run_dense1k_redus.sh > "$R/actualizare_ns3_putere.log" 2>&1
  fi
  if are ned4km; then
    log "ns-3 2/3: 4 km (30 de rulari)"
    DISTANCES=4000 N_DEVICES="1 10 50 100 200" N_GATEWAYS=1 REPEAT=3 FADING_MODEL=rayleigh \
      SHADOWING_SIGMA=3.57 RESULTS_DIR=results_redus RUN_TAG=ned4km_ue NUM_JOBS=3 SKIP_BUILD=1 \
      EXTRA_ARGS="$PL_FLORA --adrDutyCycleBudget=3" \
      bash scratch/adropt/run_ned_dist_sweep.sh > "$R/actualizare_ns3_ned4km.log" 2>&1
  fi
  if are rw; then
    log "ns-3 3/3: pornirea flotei (27 de rulari)"
    ARMS_ONLY="rw_adrttn,rw_stock,rw_eta8_t0.05" RESULTS_DIR=results_redus RUN_TAG=ue NUM_JOBS=3 \
      SKIP_BUILD=1 EXTRA_ARGS="$PL_FLORA --adrDutyCycleBudget=3" \
      bash scratch/adropt/run_dense1k_realworld.sh > "$R/actualizare_ns3_rw.log" 2>&1
  fi
  log "ns-3: gata (jurnale: redus/actualizare_ns3_*.log)"
) &
NS3=$!

cd "$SIM" || exit 1
if are putere; then
  log "FLoRa 1/3: bratele cu putere (9 rulari, 6 in paralel)"
  N=1000 MOD=ue SET=putere JOBS=6 bash ruleaza_redus.sh
fi
if are ned4km; then
  log "FLoRa 2/3: 4 km (30 de rulari, 9 in paralel)"
  JOBS=9 bash ruleaza_redus_ned4km.sh
fi
if are rw; then
  log "FLoRa 3/3: pornirea flotei (27 de rulari, 3 in paralel)"
  N=1000 MOD=ue SET=rw JOBS=3 bash ruleaza_redus.sh
fi
if [[ "$DRY_RUN" != "1" ]]; then
  log "FLoRa: reiau ce a ramas neterminat"
  are putere && N=1000 MOD=ue SET=putere REIA=1 JOBS=3 bash ruleaza_redus.sh
  are ned4km && REIA=1 JOBS=6 bash ruleaza_redus_ned4km.sh
  are rw && N=1000 MOD=ue SET=rw REIA=1 JOBS=2 bash ruleaza_redus.sh
fi

log "astept ns-3"
wait "$NS3"
if [[ "$DRY_RUN" == "1" ]]; then
  for f in putere ned4km rw; do are $f && { echo "--- ns-3 $f"; cat "$R/actualizare_ns3_$f.log"; }; done
  log "DRY_RUN: gata"
  exit 0
fi

cd /home/andrei/dev
if are putere; then
  log "comparatia bratelor cu putere -> redus/comparatie_ue_putere.md"
  python3 -m lora_analysis pasi --set putere \
    --ns3 rezultate/ns3/results_redus/run_dense1k_n1000_ue_plflora_final_* \
          rezultate/ns3/results_redus/run_dense1k_n1000_ue_plflora_putere_* \
    --flora "$R/n1000_ue" > "$R/comparatie_ue_putere.md" 2>&1
  cat "$R/comparatie_ue_putere.md"
fi
log "folderele noi:"
ls -d rezultate/ns3/results_redus/run_dense1k_n1000_ue_plflora_putere_* \
      rezultate/ns3/results_redus/run_neddist_ned4km_ue_* \
      rezultate/ns3/results_redus/run_dense1k_rw_ue_* "$R/ned4km_ue" 2>/dev/null
for d in "$R/n1000_ue" "$R/ned4km_ue"; do
  echo "$d: $(ls "$d"/*.sca 2>/dev/null | wc -l) fisiere .sca"
done
log "gata"
