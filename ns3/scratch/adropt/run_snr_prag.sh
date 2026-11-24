#!/usr/bin/env bash
# Baleiajul SNR RESTRANS in ns-3 (zona pragului DER < 0,01): -26..-12 dB in pasi de 0,5,
# 1/2/4/8 porti, numai cu FEC, 5 repetitii, cadenta curenta a codului -> results_redus/run_snr_*.
# Aceleasi setari ca rularea ADRopt din 2026-10-01 (results_redus/run_snr_20261001_005126);
# pereche cu FLoRa ruleaza_redus_snr_prag.sh.
#
# Folosire (din radacina ns-3):
#   METODA=adrttn bash scratch/adropt/run_snr_prag.sh     P4 (2026-10-02): ADR standard cu FEC
#   METODA=adropt ...   ADRopt (implicit)
#   UE=1 ...            ADRopt cu limita de 1% si in cautare (--adrDutyCycleBudget=3; dispozitivul
#                       o aplica deja in ns-3) -> results_redus/snr_ue/run_snr_* (2026-10-03)
#   FARA_FEC=1 ...      fara codare, -30..+10 dB, o poarta (Tabelul I, 2026-10-05)
#                       -> results_redus/snr_fara_fec[_ue]/run_snr_*
#   NUM_JOBS=n          procese in paralel (implicit 6)
#   DRY_RUN=1 ...       arata setarile si iese
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")/../.."          # ns-3 root
METODA=${METODA:-adropt}
case "$METODA" in
  adropt) T=ns3::AdrOptComponent ;;
  adrttn) T=ns3::AdrComponent ;;
  *) echo "METODA trebuie sa fie adropt sau adrttn" >&2; exit 1 ;;
esac
RD=results_redus; EA=""
[[ "${UE:-0}" == "1" ]] && { RD=results_redus/snr_ue; EA="--adrDutyCycleBudget=3"; }
SNR=$(python3 -c 'print(" ".join("%.1f" % (x / 2.0) for x in range(-52, -23)))')
GWS="1 2 4 8"; FECM=true
# FARA_FEC=1 (2026-10-05): fara codare, -30..+10 dB, o poarta (Tabelul I) -> results_redus/snr_fara_fec[_ue]/
if [[ "${FARA_FEC:-0}" == "1" ]]; then
  SNR=$(python3 -c 'print(" ".join("%.1f" % (x / 2.0) for x in range(-60, 21)))')
  GWS="1"; FECM=false
  RD=results_redus/snr_fara_fec; [[ "${UE:-0}" == "1" ]] && RD=results_redus/snr_fara_fec_ue
fi
echo "[$(date '+%d.%m %H:%M:%S')] baleiaj SNR ns-3: $T, FEC $FECM, $(wc -w <<< "$SNR") valori SNR x porti {$GWS} x 5 repetitii, ${NUM_JOBS:-6} in paralel -> $RD/  (argumente in plus: ${EA:-niciunul})"
if [[ "${DRY_RUN:-0}" == "1" ]]; then
  echo "SNR: $SNR"
  exit 0
fi
mkdir -p "$RD"
MEAN_SNR_DB="$SNR" N_GATEWAYS="$GWS" ADR_TYPES="$T" FEC_MODES=$FECM REPEAT=5 EXTRA_ARGS="$EA" \
  RESULTS_DIR=$RD NUM_JOBS=${NUM_JOBS:-6} bash scratch/adropt/run_snr_sweep.sh
