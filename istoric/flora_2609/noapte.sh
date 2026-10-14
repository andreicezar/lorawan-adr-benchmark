#!/usr/bin/env bash
# Campania FLoRa 2026-09-25/26: toate scenariile ramase, pornite automat dupa prima comanda.
#   0. asteapta prima comanda (holdout pow + dense1k nbeta_pow): runner-ul nu mai ruleaza si
#      cele 9 .sca sunt copiate in flora_2609/putere_garda/; ruleaza analiza; pauza 1 minut;
#   1. fara_codare  - dense1k fara codare: ADRopt nemodificat + marja singura     (6 rulari, ~10 h)
#   2. permax       - dense1k fara codare, PERmax 0,25: marja cu / fara prag      (6 rulari, ~4-6 h)
#   3. eta_codare   - dense1k cu codare: eta 0,5 / 1 / 4 / 8 / 16, fara prag      (15 rulari, ~6,5-8,5 h)
# Dupa fiecare grup: rezultatele copiate in flora_2609/<grup>/ si analiza in flora_2609/analiza_*.txt.
#
# Reluabil: un grup deja complet in flora_2609/<grup>/ e sarit, la fel o analiza deja scrisa.
# Un grup care iese incomplet e copiat in flora_2609_incomplet/<grup>/ (in afara radacinii citite
# de analiza, ca sa nu o strice) si se trece la urmatorul.
#
# Folosire (din simulations/):  bash flora_2609/noapte.sh 2>&1 | tee -a flora_2609/noapte.log
# DRY_RUN=1: arata starea si ce s-ar rula, fara sa ruleze nimic.
set -uo pipefail
cd "$(dirname "$0")/.."            # simulations/
D=flora_2609
EX=examples
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

# grup | fisiere asteptate | inis
GRUPURI=(
  "fara_codare|6|$EX/adropt_dense1k_nofec_stock.ini $EX/adropt_dense1k_nofec_eta2.ini"
  "permax|6|$EX/adropt_dense1k_nofec_eta2_pm0.25.ini $EX/adropt_dense1k_nofec_nbeta_pm0.25.ini"
  "eta_codare|15|$EX/adropt_dense1k_eta0.5.ini $EX/adropt_dense1k_eta1.ini $EX/adropt_dense1k_eta4.ini $EX/adropt_dense1k_eta8.ini $EX/adropt_dense1k_eta16.ini"
)

busy() {
  # [r] / [c]: tiparul nu se potriveste cu propria linie de comanda a lui pgrep
  pgrep -f '[r]un_flora_batch_export_and_analyze' >/dev/null ||
    pgrep -f '[c]p results/.*flora_2609' >/dev/null
}
count() { ls "$1"/*.sca 2>/dev/null | wc -l; }

analyse() {  # $1 = fisierul de iesire; sare peste daca exista deja
  if [[ -s "$1" ]]; then
    log "analiza exista deja: $1"
  else
    log "analiza -> $1"
    python3 -m flora_analysis.energy_from_sca > "$1" 2>&1 || log "analiza a esuat, vezi $1 (continui)"
  fi
}

if [[ "${DRY_RUN:-0}" == "1" ]]; then
  if busy; then s="inca ruleaza"; else s="nu ruleaza"; fi
  log "DRY_RUN: prima comanda $s; $(count $D/putere_garda) din 9 fisiere in $D/putere_garda/"
  for g in "${GRUPURI[@]}"; do
    IFS='|' read -r name need inis <<< "$g"
    have=$(count "$D/$name")
    if (( have >= need )); then st="complet, s-ar sari"; else st="s-ar rula ($have din $need)"; fi
    log "DRY_RUN: grup $name: $st"
    for ini in $inis; do [[ -f "$ini" ]] || log "DRY_RUN:   LIPSESTE $ini"; done
  done
  exit 0
fi

# --- 0. prima comanda ---------------------------------------------------------
log "astept prima comanda (9 fisiere in $D/putere_garda/)"
miss=0
while true; do
  n=$(count "$D/putere_garda")
  if busy; then
    miss=0
  elif (( n >= 9 )); then
    break
  else
    miss=$((miss + 1))
    if (( miss >= 3 )); then
      log "EROARE: prima comanda nu mai ruleaza, dar in $D/putere_garda/ sunt doar $n din 9 fisiere."
      log "Nu pornesc nimic. Verifica failed_runs/ si results/."
      exit 1
    fi
  fi
  sleep 60
done
log "prima comanda e gata ($n fisiere)"
analyse "$D/analiza_1_putere_garda.txt"
log "pauza 1 minut"
sleep 60

# --- 1..3. grupurile ramase -----------------------------------------------------
k=2
for g in "${GRUPURI[@]}"; do
  IFS='|' read -r name need inis <<< "$g"
  if (( $(count "$D/$name") >= need )); then
    log "grup $name: deja complet, sar peste"
  else
    log "grup $name: pornesc ($need rulari)"
    # shellcheck disable=SC2086  # inis se despart intentionat in argumente
    bash ./run_flora_batch_export_and_analyze.sh --sim-jobs 3 --no-analyze --skip-build $inis
    got=$(count results)
    if (( got == need )); then
      mkdir -p "$D/$name" && cp results/*.sca "$D/$name/"
      log "grup $name: gata ($got fisiere) -> $D/$name/"
    else
      mkdir -p "${D}_incomplet/$name" && cp results/*.sca "${D}_incomplet/$name/" 2>/dev/null
      log "EROARE: grup $name incomplet ($got din $need) -> ${D}_incomplet/$name/; trec mai departe"
    fi
  fi
  analyse "$D/analiza_${k}_${name}.txt"
  k=$((k + 1))
done
log "gata: toate grupurile"
