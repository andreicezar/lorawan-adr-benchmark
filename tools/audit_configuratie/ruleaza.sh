#!/usr/bin/env bash
# Verificarea configurarii campaniei finale (2026-10-24): ce au rulat efectiv ns-3 si FLoRa, citit din
# fisierele de rezultate. Numai citire, nicio simulare. Raportul: ~/dev/documente/VERIFICARE_CONFIGURARE.md.
# Iesiri: ~/dev/rezultate/analize/audit_configuratie/
#   flora.txt            parametrii efectivi FLoRa (liniile par / config / attr din toate .sca ale seturilor):
#                        A comuni, B diferiti intre seturi, C diferiti intre brate, D anomalii, E semintele si ini-urile
#   ns3.txt              coloanele de configurare din toate rezumatele ns-3, pe folder si pe grup de brate
#   pozitii.txt          pozitiile ED si GW, FLoRa fata de topologiile ns-3
#   cadre_ciclu.txt      timpul in aer al cadrelor si ciclul de functionare real, din formulele codului
#   plasa.txt            ED la 14 dBm in bratele fara control de putere (plasa de siguranta ADRopt)
#   plasacod_pasi.txt    pasii cu codare pe verificare, cu plasa veche si cu plasa fidela in ns-3
#   plasacod_articol.txt tot ce citeste articolul 2 din aceste brate (bare, pasi, puterea), plasa veche / fidela
#   reluari.txt          reluarile FLoRa cu decodorul corectat fata de arhiva
# Folosire:  bash ~/dev/scripturi/tools/audit_configuratie/ruleaza.sh       (~5 min)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh
H=$(cd "$(dirname "$0")" && pwd)
O=/home/andrei/dev/rezultate/analize/audit_configuratie
FL=/home/andrei/dev/rezultate/flora/redus
NS=/home/andrei/dev/rezultate/ns3/results_redus
mkdir -p "$O"
CRON_DIR=$O
export PYTHONPATH=/home/andrei/dev/scripturi:/home/andrei/dev/articol_2
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }

SF=()
for s in n1000_ue n1000_ue_fec128 n500_ue n500_ue_fec128 holdout_nou holdout_nou_fec128 \
         snr_prag_ue snr_prag_ue_fec128 snr_prag_adrttn_ue snr_prag_adrttn_ue_fec128 \
         snr_prag snr_prag_fec128 snr_prag_adrttn snr_prag_adrttn_fec128 \
         snr_fara_fec_ue snr_fara_fec_adrttn_ue ned4km_ue ned4km_ue_fec128 dlstarv_ue dlstarv_ue_fec128; do
  SF+=("$FL/$s")
done
SN=()
for d in run_dense1k_n1000_ue_plflora_final_20261003_125429 run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746 \
         run_dense1k_n1000_ue_plflora_putere_20261005_012136 run_dense1k_n1000_ue_plflora_garda_20261005_150248 \
         run_dense1k_n1000_ue_plflora_permax_plasa_20261005_184115 run_dense1k_n1000_ue_energie_20261005_132910 \
         run_dense1k_n1000_ue_energie_nofec_20261005_133413 run_dense1k_n500_ue_plflora_eta_20261003_112523 \
         run_dense1k_n500_ue_plflora_eta_plasa_20261003_110210 run_dense1k_rw_ue_20261005_020440 \
         run_holdout_nou_plflora_20261002_005034 run_holdout_nou_plflora_plasa_20261002_003320 \
         run_holdout_dc_plflora_20261002_195700 run_holdout_dc_plflora_plasa_20261002_194941 \
         run_holdout_putere_plflora_20261005_183520 run_holdout_putere_plflora_plasa_20261005_182658 \
         run_holdout_plasacod_20261012_222550 \
         snr_ue/run_snr_20261003_104922 run_snr_20261002_185713 run_snr_20261001_005126 \
         snr_fara_fec_ue/run_snr_20261005_152607 snr_fara_fec_ue/run_snr_20261005_161825 \
         run_neddist_ned4km_ue_20261005_020219 dlstarv_ue_20261005_154011; do
  SN+=("$NS/$d")
done

log "FLoRa: parametrii efectivi (${#SF[@]} seturi)"
python3 "$H/flora.py" "$O/flora.json" "${SF[@]}" < /dev/null && python3 "$H/tipareste_flora.py" "$O/flora.json" > "$O/flora.txt"
log "ns-3: coloanele de configurare (${#SN[@]} foldere)"
python3 "$H/ns3.py" "$O/ns3.json" "${SN[@]}" < /dev/null && python3 "$H/tipareste_ns3.py" "$O/ns3.json" > "$O/ns3.txt"
log "pozitii, cadre, plasa, reluari"
python3 "$H/pozitii.py" > "$O/pozitii.txt" 2>&1
python3 "$H/cadre_ciclu.py" > "$O/cadre_ciclu.txt" 2>&1
python3 "$H/plasa.py" > "$O/plasa.txt" 2>&1
(cd /home/andrei/dev/articol_2 && python3 "$H/plasacod_pasi.py" > "$O/plasacod_pasi.txt" 2>&1)
(cd /home/andrei/dev/articol_2 && python3 "$H/plasacod_articol.py" > "$O/plasacod_articol.txt" 2>&1)
python3 "$H/reluari.py" holdout_nou n1000_ue n500_ue ned4km_ue dlstarv_ue > "$O/reluari.txt" 2>&1
log "gata: $O"
ls -la "$O"
