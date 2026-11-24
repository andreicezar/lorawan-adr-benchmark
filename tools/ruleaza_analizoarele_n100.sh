#!/usr/bin/env bash
# Analizoarele campaniei cu 100 de dispozitive (2026-10-12) si ale seturilor FLoRa reluate cu fereastra
# FEC corectata, in ambele simulatoare. Numai analiza: nu ruleaza nicio simulare. Aceleasi analizoare
# ca tools/ruleaza_analizoarele.sh, pe folderele noi:
#   ns-3   results_redus/run_*n100*  (tools/ruleaza_n100.sh; se ia cel mai nou folder cu rezultate)
#   FLoRa  redus/n100_ue_fec128, redus/holdout_n100_fec128, redus/<set>_fec128 (omnet/flora_fec128/ruleaza.sh)
# Iesiri: ~/dev/rezultate/analize/campania_n100/<scenariu>/, jurnal analizoare.log acolo.
#
# Parti (PARTI="..."; implicit toate):
#   densa_n100      P1 + P2 + putere + PERmax + garda: celula (ns-3; FLoRa --sim flora
#                   --etichete-ns3); eta; pasi (p2, putere, permax); repetitii (FLoRa)
#   verificare_n100 celula (FLoRa --scenario holdout); pasi (p3, p5, verificare_putere)
#   flota_n100      pornirea flotei: celula (FLoRa --scenario rw)
#   snr_fec128      baleiajele SNR FLoRa corectate: snr --sim flora (export JSON);
#                   prag fata de ns-3
#   downlink_fec128 downlink pe dlstarv_ue_fec128
#   prezentare      articol_2/prezentare/stare_2026-10-12/genereaza.sh (cifre, figuri, deck)
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_analizoarele_n100.sh
#            bash ... PARTI=densa_n100,prezentare   numai acelea
#            bash ... NUMAI_GRAFICE=1               numai analizoarele cu grafice (celula, snr); tabelele .txt
#                                                   raman cum erau
# Variabilele se dau ca argumente NUME=valoare (merge si din PowerShell) sau, in bash, ca
# NUME=valoare bash ...; listele pot folosi virgula in loc de spatiu.
set -uo pipefail
for a in "$@"; do
  case $a in
    [A-Z]*=*) export "${a%%=*}=${a#*=}" ;;
    *) echo "argument necunoscut: $a (forma: NUME=valoare)"; exit 2 ;;
  esac
done
[[ -n ${PARTI:-} ]] && PARTI=${PARTI//,/ }
DEV=/home/andrei/dev
NS=$DEV/ns3/ns-3-dev
NR=results_redus
SIM=$DEV/omnet/flora/simulations
P=$DEV/rezultate/analize/campania_n100
PARTI=" ${PARTI:-densa_n100 verificare_n100 flota_n100 snr_fec128 downlink_fec128 prezentare} "
export PYTHONPATH="$DEV/scripturi${PYTHONPATH:+:$PYTHONPATH}"   # python3 -m lora_analysis din orice folder
mkdir -p "$P"
exec > >(tee -a "$P/analizoare.log") 2>&1
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }
pas() { local d=$1; shift; log "-> $d"; "$@"; local c=$?; [[ $c -eq 0 ]] || log "   ATENTIE: $d a iesit cu codul $c"; }
# cel mai nou folder ns-3 cu rezultate pentru un model (DRY_RUN creeaza foldere goale)
ultim() { local d; for d in $(cd "$NS/$NR" && ls -d $1 2>/dev/null | sort -r); do
  ls "$NS/$NR/$d"/summaries/*_rep[0-9].csv >/dev/null 2>&1 && { echo "$d"; return; }; done; }
ns3_densa() { [[ -n "$1" ]] || { log "   lipseste folderul ns-3"; return 1; }
  (cd "$NS" && python3 -m lora_analysis celula --run "$NR/$1" -o "$2"); }
flora_densa() { local res=$1 out=$2 sc=$3 brate=$4
  (cd "$SIM" && python3 -m lora_analysis celula --sim flora --run "$res" --etichete-ns3 --scenario "$sc" \
     --brate "$brate" -o "$out"); }
txt() { local f=$1; shift; [[ ${NUMAI_GRAFICE:-0} == 1 ]] && { log "   sarit (NUMAI_GRAFICE=1)"; return 0; }
  "$@" > "$f" 2>&1; }
log "analizoarele campaniei cu 100 de dispozitive: parti {${PARTI# }}"

FIN=$(ultim 'run_dense1k_n100_ue_plflora_final_2*'); FINP=$(ultim 'run_dense1k_n100_ue_plflora_final_plasa_*')
ETA=$(ultim 'run_dense1k_n100_ue_plflora_eta_2*'); ETAP=$(ultim 'run_dense1k_n100_ue_plflora_eta_plasa_*')
PUT=$(ultim 'run_dense1k_n100_ue_plflora_putere_2*'); PMX=$(ultim 'run_dense1k_n100_ue_plflora_permax_plasa_*')
GRD=$(ultim 'run_dense1k_n100_ue_plflora_garda_2*'); RW=$(ultim 'run_dense1k_rw_n100_ue_*')
log "ns-3: final=$FIN final_plasa=$FINP eta=$ETA eta_plasa=$ETAP putere=$PUT permax=$PMX garda=$GRD rw=$RW"
FL100=redus/n100_ue_fec128; HO100=redus/holdout_n100_fec128

if are densa_n100; then
  O=$P/densa_n100; mkdir -p "$O"
  for g in "$FIN cu_codare" "$FINP fara_codare" "$ETA eta_cu_codare" "$ETAP eta_fara_codare" "$PUT putere" "$PMX permax" "$GRD garda"; do
    set -- $g
    [[ $# -eq 2 ]] && pas "ns-3 celula n100, $2" ns3_densa "$1" "$O/ns3_$2"
  done
  pas "FLoRa celula n100, cu FEC" flora_densa $FL100 "$O/flora_cu_codare" dense1k adrttn,adropt,adropt_eta8,adropt_eta8_t0.05
  pas "FLoRa celula n100, fara FEC" flora_densa $FL100 "$O/flora_fara_codare" dense1k \
    adrttn_nofec,adropt_nofec,adropt_eta8_nofec,adropt_eta8_t0.05_nofec
  pas "FLoRa celula n100, eta cu FEC" flora_densa $FL100 "$O/flora_eta_cu_codare" dense1k \
    adrttn,adropt,adropt_eta2,adropt_eta8,adropt_eta16,adropt_eta32
  pas "FLoRa celula n100, eta fara FEC" flora_densa $FL100 "$O/flora_eta_fara_codare" dense1k \
    adropt_nofec,adropt_eta2_nofec,adropt_eta8_nofec,adropt_eta16_nofec,adropt_eta32_nofec
  pas "FLoRa celula n100, putere" flora_densa $FL100 "$O/flora_putere" dense1k \
    adropt,adropt_pow,adropt_powguard_r0.3,adropt_eta8_t0.05,adropt_eta8_t0.05_powguard
  pas "FLoRa celula n100, PERmax" flora_densa $FL100 "$O/flora_permax" dense1k \
    adropt_eta8_nofec,adropt_eta8_t0.05_nofec,adropt_eta8_nofec_pm0.25,adropt_eta8_t0.05_nofec_pm0.25
  pas "FLoRa celula n100, garda" flora_densa $FL100 "$O/flora_garda" dense1k adropt_eta8_t0.05_pow,adropt_eta8_t0.05_powguard
  pas "baleiajul eta" txt "$O/eta_sweep.txt" python3 -m lora_analysis eta --ns3 $NS/$NR/$ETA $NS/$NR/$ETAP --flora $SIM/$FL100
  pas "pasii P2" txt "$O/pasi_p2.txt" python3 -m lora_analysis pasi --flora $SIM/$FL100 --ns3 $NS/$NR/$FIN $NS/$NR/$FINP
  pas "pasii puterii" txt "$O/pasi_putere.txt" python3 -m lora_analysis pasi --set putere --flora $SIM/$FL100 \
    --ns3 $NS/$NR/$FIN $NS/$NR/$PUT
  pas "pasii PERmax" txt "$O/pasi_permax.txt" python3 -m lora_analysis pasi --set permax --flora $SIM/$FL100 \
    --ns3 $NS/$NR/$FINP $NS/$NR/$PMX
  pas "FLoRa repetitii NbTrans n100" txt "$O/flora_repetitii.txt" bash -c "cd $SIM && python3 -m lora_analysis repetitii $FL100"
fi

if are verificare_n100; then
  O=$P/verificare_n100; mkdir -p "$O"
  HO=""; HODC=""; HOP=""
  for g in "nou_plflora_2 p3_cu_codare" "nou_plflora_plasa_ p3_fara_codare" "dc_plflora_2 limita_cu_codare" \
           "dc_plflora_plasa_ limita_fara_codare" "putere_plflora_2 putere_cu_codare" "putere_plflora_plasa_ putere_fara_codare"; do
    set -- $g
    d=$(ultim "run_holdout_n100_$1*")
    pas "ns-3 verificare n100, $2" ns3_densa "$d" "$O/ns3_$2"
    case $2 in p3_*) HO="$HO $NS/$NR/$d" ;; limita_*) HODC="$HODC $NS/$NR/$d" ;; putere_*) HOP="$HOP $NS/$NR/$d" ;; esac
  done
  for f in fectrue fecfalse; do
    pas "FLoRa verificare n100, $f" flora_densa $HO100 "$O/flora_$f" holdout \
      ho_adrttn_$f,ho_stock_dc_$f,ho_eta8_dc_$f,ho_eta8_t0.05_dc_$f,ho_eta8_t0.05_pow_dc_$f,ho_eta8_t0.05_powguard_dc_$f
  done
  pas "pasii P3" txt "$O/pasi_p3.txt" python3 -m lora_analysis pasi --flora $SIM/$HO100 --ns3 $HO
  pas "pasii P5 (limita)" txt "$O/pasi_p5.txt" python3 -m lora_analysis pasi --set p5 --flora $SIM/$HO100 --ns3 $HO $HODC
  pas "pasii puterii pe verificare" txt "$O/pasi_putere.txt" python3 -m lora_analysis pasi --set verificare_putere \
    --flora $SIM/$HO100 --ns3 $HO $HODC $HOP
fi

if are flota_n100; then
  O=$P/flota_n100; mkdir -p "$O"
  pas "ns-3 pornirea flotei n100" ns3_densa "$RW" "$O/ns3"
  pas "FLoRa pornirea flotei n100" flora_densa $FL100 "$O/flora" rw \
    rw_adrttn_gw1,rw_adrttn_gw2,rw_adrttn_gw4,rw_stock_gw1,rw_stock_gw2,rw_stock_gw4,rw_eta8_t0.05_gw1,rw_eta8_t0.05_gw2,rw_eta8_t0.05_gw4
fi

snr_flora() {  # <folder .sca, relativ la redus/> <iesire>
  local J=$SIM/json_exports/json_20261012_$1
  bash $DEV/scripturi/tools/exporta_json_flora.sh "$SIM/redus/$1" "$J" && \
    (cd "$SIM" && python3 -m lora_analysis snr --sim flora --input "$J" --output "$2")
}
if are snr_fec128; then
  O=$P/snr_fec128; mkdir -p "$O"
  pas "FLoRa SNR cu FEC corectat, ADRopt + limita" snr_flora snr_prag_ue_fec128 "$O/flora_adropt"
  pas "FLoRa SNR cu FEC corectat, standard" snr_flora snr_prag_adrttn_ue_fec128 "$O/flora_adrttn"
  pas "pragul fata de ns-3, ADRopt" txt "$O/prag_adropt.txt" python3 -m lora_analysis prag \
    --ns3-nou $NS/$NR/snr_ue/run_snr_20261003_104922 --flora-nou $SIM/redus/snr_prag_ue_fec128
  pas "pragul fata de ns-3, standard" txt "$O/prag_adrttn.txt" python3 -m lora_analysis prag \
    --metoda adrttn --ns3-nou $NS/$NR/run_snr_20261002_185713 --flora-nou $SIM/redus/snr_prag_adrttn_ue_fec128
fi

if are downlink_fec128; then
  O=$P/downlink_fec128; mkdir -p "$O"
  pas "blocarea downlink-ului, FLoRa corectat" txt "$O/grila.txt" python3 -m lora_analysis downlink \
    --flora $SIM/redus/dlstarv_ue_fec128 --ns3 $NS/$NR/dlstarv_ue_20261005_154011
fi

if are prezentare; then
  pas "prezentarea de stare (cifre, figuri, deck)" bash $DEV/articol_2/prezentare/stare_2026-10-12/genereaza.sh
  cp -p $DEV/articol_2/prezentare/stare_2026-10-12/figuri/*.png "$P/" 2>/dev/null
fi
log "gata: $P"
