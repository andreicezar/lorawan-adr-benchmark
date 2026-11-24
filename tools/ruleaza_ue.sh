#!/usr/bin/env bash
# Refacerea cu limita UE de 1% (2026-10-03). In Europa ciclul de functionare de 1% e obligatoriu.
# ns-3 il aplica mereu dispozitivelor (LorawanMacHelper::EU); FLoRa numai daca ini-ul il porneste
# (implicit oprit), deci celula densa si baleiajul SNR din FLoRa au rulat fara el. Aici:
#   FLoRa (ciclul dispozitivelor pornit, ADRopt cu limita in cautare), in ordine:
#     1. baleiajul SNR: ADRopt + FEC, apoi ADR standard + FEC (580 + 580, 6 in paralel)
#     2. P1, 500 de dispozitive: eta 0 / 2 / 8 / 16 / 32, cu si fara FEC (33, 6 in paralel)
#     3. P2, 1000 de dispozitive: cu FEC (12, 6 in paralel), fara FEC (12, 3 in paralel: ~2,9 GB
#        fiecare), apoi REIA pentru ce a oprit memoria
#   ns-3 (in paralel, 3 procese; ADRopt cu limita in cautare): baleiajul SNR ADRopt + FEC (580),
#     P1 la 500 (30), P2 la 1000 (24). ADR standard din ns-3 nu se schimba (limita era aplicata).
#   La sfarsit, comparatiile in rezultate/flora/redus/comparatie_ue_*.md.
# Topologia de verificare (P3, P5) avea deja limita in ambele simulatoare: nu se reface.
#
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_ue.sh 2>&1 | tee -a ~/dev/rezultate/flora/redus/ue.log
#   DRY_RUN=1 ...   numara rularile din fiecare pas si iese
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
NS=/home/andrei/dev/ns3/ns-3-dev
SIM=/home/andrei/dev/omnet/flora/simulations
R=$SIM/redus
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
export DRY_RUN=${DRY_RUN:-0}
SKIP=$DRY_RUN                       # la DRY_RUN nu compilam

(
  cd "$NS" || exit 1
  log "ns-3: baleiajul SNR ADRopt + FEC cu limita (580)"
  METODA=adropt UE=1 NUM_JOBS=3 bash scratch/adropt/run_snr_prag.sh > "$R/ue_ns3_snr.log" 2>&1
  log "ns-3: P1 la 500 de dispozitive (30)"
  N=500 MOD=ue SET=eta PROPAGARE=flora NUM_JOBS=3 SKIP_BUILD=$SKIP \
    bash scratch/adropt/run_dense1k_redus.sh > "$R/ue_ns3_p1.log" 2>&1
  log "ns-3: P2 la 1000 de dispozitive (24)"
  N=1000 MOD=ue SET=final PROPAGARE=flora NUM_JOBS=3 SKIP_BUILD=$SKIP \
    bash scratch/adropt/run_dense1k_redus.sh > "$R/ue_ns3_p2.log" 2>&1
  log "ns-3: gata (jurnale: redus/ue_ns3_*.log)"
) &
NS3=$!

cd "$SIM" || exit 1
log "FLoRa 1/5: baleiajul SNR ADRopt + FEC cu limita"
METODA=adropt UE=1 JOBS=6 bash ruleaza_redus_snr_prag.sh
log "FLoRa 2/5: baleiajul SNR ADR standard + FEC"
METODA=adrttn UE=1 JOBS=6 bash ruleaza_redus_snr_prag.sh
log "FLoRa 3/5: P1 la 500 de dispozitive"
N=500 MOD=ue SET=eta_complet JOBS=6 bash ruleaza_redus.sh
log "FLoRa 4/5: P2 la 1000 de dispozitive, cu FEC"
N=1000 MOD=ue SET=final PARTE=fec JOBS=6 bash ruleaza_redus.sh
log "FLoRa 5/5: P2 la 1000 de dispozitive, fara FEC (3 in paralel)"
N=1000 MOD=ue SET=final PARTE=nofec JOBS=3 bash ruleaza_redus.sh
log "FLoRa: reiau ce a oprit memoria"
N=500 MOD=ue SET=eta_complet REIA=1 JOBS=3 bash ruleaza_redus.sh
N=1000 MOD=ue SET=final REIA=1 JOBS=2 bash ruleaza_redus.sh

log "astept ns-3"
wait "$NS3"
[[ "$DRY_RUN" == "1" ]] && { cat "$R"/ue_ns3_*.log; log "DRY_RUN: gata"; exit 0; }

log "comparatiile -> redus/comparatie_ue_*.md"
cd /home/andrei/dev
P4NS=rezultate/ns3/results_redus/run_snr_20261002_185713      # ADR standard + FEC, ns-3 (P4)
python3 -m lora_analysis prag --metoda adropt \
  --ref-ns3 rezultate/ns3/results_redus/run_snr_20261001_005126 --ref-flora "$R/snr_prag" \
  --ns3-nou rezultate/ns3/results_redus/snr_ue/run_snr_* --flora-nou "$R/snr_prag_ue" \
  > "$R/comparatie_ue_snr_adropt.md" 2>&1
python3 -m lora_analysis prag --metoda adrttn \
  --ref-ns3 $P4NS --ref-flora "$R/snr_prag_adrttn" --ns3-nou $P4NS --flora-nou "$R/snr_prag_adrttn_ue" \
  > "$R/comparatie_ue_snr_adrttn.md" 2>&1
python3 -m lora_analysis eta --ns3 rezultate/ns3/results_redus/run_dense1k_n500_ue_plflora_eta_* \
  --flora "$R/n500_ue" > "$R/comparatie_ue_p1.md" 2>&1
python3 -m lora_analysis pasi --ns3 rezultate/ns3/results_redus/run_dense1k_n1000_ue_plflora_final_* \
  --flora "$R/n1000_ue" > "$R/comparatie_ue_p2.md" 2>&1
for f in "$R"/comparatie_ue_*.md; do echo; echo "=== $(basename "$f")"; cat "$f"; done
log "gata"
