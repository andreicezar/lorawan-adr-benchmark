#!/usr/bin/env bash
# Toate analizoarele specifice fiecarui scenariu, pe toate seturile campaniei finale (2026-10-06), in
# ambele simulatoare. Numai analiza: nu ruleaza nicio simulare.
# Iesiri: ~/dev/rezultate/analize/campania_finala/<scenariu>/ (grafice + .txt), jurnal ~/dev/rezultate/analize/campania_finala/analizoare.log
#
# Scenarii si analizoare (python3 -m lora_analysis <analiza>; ns-3 din radacina ns-3, FLoRa cu --sim flora
# din omnet/flora/simulations; comparatiile celor doua simulatoare din orice folder):
#   densa_n500     P1, baleiajul eta (500 disp.)  celula (ns-3; FLoRa cu --etichete-ns3); eta;
#                  repetitii (FLoRa)
#   densa_n1000    P2 + puterea (P6) + PERmax + garda  ns-3 celula, cauze, putere (jurnalul de putere),
#                  campanii (energia exacta); FLoRa celula, repetitii; pasi (p2p3, putere, permax)
#   verificare     P3 + P5 + puterea  ns-3 celula, cauze; FLoRa celula; pasi (p2p3, p5, verificare_putere)
#   pornire_flota  celula (FLoRa --scenario rw)
#   snr_cu_codare / snr_fara_codare  snr (FLoRa pe exportul JSON, tools/exporta_json_flora.sh); prag,
#                  prag_fara_codare
#   4km            figura 3 din articol_2/gen_fig3.py (date_ue.ned4km) si livrarea pe numarul de dispozitive
#   downlink       downlink (Fig. 12 vine din articol_2/build_fig_bilant.py)
#   verificari     garda, jurnalul de repetabilitate, articol_2/date_ue.py
# Nu se aplica (seturile lor nu exista in campania finala), cu motivul in README.txt din folderul de
# iesire: analizoarele din ~/dev/scripturi/istoric/ (README.md acolo), pierderi, phy_compara, phy_rezultate.
#
# Folosire:  bash ~/dev/scripturi/tools/ruleaza_analizoarele.sh
#            bash ... PARTI=densa_n1000,verificare   numai acelea
#            bash ... NUMAI_GRAFICE=1                numai analizoarele cu grafice (celula, snr, figura 3 la
#                                                    4 km); tabelele .txt raman cum erau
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
P=$DEV/rezultate/analize/campania_finala
PARTI=" ${PARTI:-densa_n500 densa_n1000 verificare pornire_flota snr_cu_codare snr_fara_codare 4km downlink verificari} "
export PYTHONPATH="$DEV/scripturi${PYTHONPATH:+:$PYTHONPATH}"   # python3 -m lora_analysis din orice folder
mkdir -p "$P"
exec > >(tee -a "$P/analizoare.log") 2>&1
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
are() { [[ "$PARTI" == *" $1 "* ]]; }
# pas <descriere> <comanda...>: ruleaza, consemneaza codul de iesire, nu opreste scriptul
pas() { local d=$1; shift; log "-> $d"; "$@"; local c=$?; [[ $c -eq 0 ]] || log "   ATENTIE: $d a iesit cu codul $c"; }
ns3_densa() { (cd "$NS" && python3 -m lora_analysis celula --run "$NR/$1" -o "$2"); }
flora_densa() { local res=$1 out=$2 sc=$3 brate=$4
  (cd "$SIM" && python3 -m lora_analysis celula --sim flora --run "$res" --etichete-ns3 --scenario "$sc" \
     --brate "$brate" -o "$out"); }
txt() { local f=$1; shift; [[ ${NUMAI_GRAFICE:-0} == 1 ]] && { log "   sarit (NUMAI_GRAFICE=1)"; return 0; }
  "$@" > "$f" 2>&1; }
log "analizoarele campaniei finale: parti {${PARTI# }}"

if are densa_n500; then
  O=$P/densa_n500; mkdir -p "$O"
  pas "ns-3 densa n500, cu FEC" ns3_densa run_dense1k_n500_ue_plflora_eta_20261003_112523 "$O/ns3_cu_codare"
  pas "ns-3 densa n500, fara FEC" ns3_densa run_dense1k_n500_ue_plflora_eta_plasa_20261003_110210 "$O/ns3_fara_codare"
  pas "FLoRa densa n500, cu FEC" flora_densa redus/n500_ue "$O/flora_cu_codare" dense1k \
    adrttn,adropt,adropt_eta2,adropt_eta8,adropt_eta16,adropt_eta32
  pas "FLoRa densa n500, fara FEC" flora_densa redus/n500_ue "$O/flora_fara_codare" dense1k \
    adropt_nofec,adropt_eta2_nofec,adropt_eta8_nofec,adropt_eta16_nofec,adropt_eta32_nofec
  pas "baleiajul eta" txt "$O/eta_sweep.txt" python3 -m lora_analysis eta \
    --ns3 $NS/$NR/run_dense1k_n500_ue_plflora_eta_20261003_112523 $NS/$NR/run_dense1k_n500_ue_plflora_eta_plasa_20261003_110210 \
    --flora $SIM/redus/n500_ue
  pas "FLoRa repetitii NbTrans n500" txt "$O/flora_repetitii.txt" bash -c "cd $SIM && python3 -m lora_analysis repetitii redus/n500_ue"
fi

if are densa_n1000; then
  O=$P/densa_n1000; mkdir -p "$O"
  for g in "final cu_codare" "final_plasa fara_codare" "putere putere" "permax_plasa permax" "garda garda"; do
    set -- $g
    d=$(cd "$NS/$NR" && ls -d run_dense1k_n1000_ue_plflora_$1_2* | tail -1)
    pas "ns-3 densa n1000, $2" ns3_densa "$d" "$O/ns3_$2"
    [[ "$2" != garda ]] && pas "ns-3 cauzele pierderilor, $2" txt "$O/ns3_cauze_$2.txt" \
      bash -c "cd $NS && python3 -m lora_analysis cauze --run $NR/$d --ref"
  done
  pas "ns-3 calea puterii (jurnalul edcfg)" txt "$O/ns3_calea_puterii.txt" bash -c "cd $NS && \
    python3 -m lora_analysis putere --run $NR/run_dense1k_n1000_ue_plflora_putere_20261005_012136 \
      --ref $NR/run_dense1k_n1000_ue_energie_20261005_132910"
  pas "ns-3 energia exacta fata de rularile originale" txt "$O/ns3_energie_exacta.txt" bash -c "cd $NS && \
    python3 -m lora_analysis campanii --a $NR/run_dense1k_n1000_ue_plflora_final_20261003_125429 \
      --b $NR/run_dense1k_n1000_ue_energie_20261005_132910 --la original --lb 'energie exacta' && \
    python3 -m lora_analysis campanii --a $NR/run_dense1k_n1000_ue_plflora_putere_20261005_012136 \
      --b $NR/run_dense1k_n1000_ue_energie_20261005_132910 --la 'putere (P6)' --lb 'energie exacta' && \
    python3 -m lora_analysis campanii --a $NR/run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746 \
      --b $NR/run_dense1k_n1000_ue_energie_nofec_20261005_133413 --la original --lb 'energie exacta'"
  pas "FLoRa densa n1000, cu FEC" flora_densa redus/n1000_ue "$O/flora_cu_codare" dense1k \
    adrttn,adropt,adropt_eta8,adropt_eta8_t0.05
  pas "FLoRa densa n1000, fara FEC" flora_densa redus/n1000_ue "$O/flora_fara_codare" dense1k \
    adrttn_nofec,adropt_nofec,adropt_eta8_nofec,adropt_eta8_t0.05_nofec
  pas "FLoRa densa n1000, putere" flora_densa redus/n1000_ue "$O/flora_putere" dense1k \
    adropt,adropt_pow,adropt_powguard_r0.3,adropt_eta8_t0.05,adropt_eta8_t0.05_powguard
  pas "FLoRa densa n1000, PERmax" flora_densa redus/n1000_ue "$O/flora_permax" dense1k \
    adropt_eta8_nofec,adropt_eta8_t0.05_nofec,adropt_eta8_nofec_pm0.25,adropt_eta8_t0.05_nofec_pm0.25
  pas "FLoRa densa n1000, garda" flora_densa redus/n1000_ue "$O/flora_garda" dense1k \
    adropt_eta8_t0.05_pow,adropt_eta8_t0.05_powguard
  pas "FLoRa repetitii NbTrans n1000" txt "$O/flora_repetitii.txt" bash -c "cd $SIM && python3 -m lora_analysis repetitii redus/n1000_ue"
  pas "pasii P2" txt "$O/pasi_p2.txt" python3 -m lora_analysis pasi --flora $SIM/redus/n1000_ue \
    --ns3 $NS/$NR/run_dense1k_n1000_ue_plflora_final_20261003_125429 $NS/$NR/run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746
  pas "pasii puterii" txt "$O/pasi_putere.txt" python3 -m lora_analysis pasi --set putere --flora $SIM/redus/n1000_ue \
    --ns3 $NS/$NR/run_dense1k_n1000_ue_plflora_final_20261003_125429 $NS/$NR/run_dense1k_n1000_ue_plflora_putere_20261005_012136
  pas "pasii PERmax" txt "$O/pasi_permax.txt" python3 -m lora_analysis pasi --set permax --flora $SIM/redus/n1000_ue \
    --ns3 $NS/$NR/run_dense1k_n1000_ue_plflora_final_plasa_20261003_113746 $NS/$NR/run_dense1k_n1000_ue_plflora_permax_plasa_20261005_184115
fi

if are verificare; then
  O=$P/verificare; mkdir -p "$O"
  for g in "nou_plflora_20261002_005034 p3_cu_codare" "nou_plflora_plasa_20261002_003320 p3_fara_codare" \
           "dc_plflora_20261002_195700 limita_cu_codare" "dc_plflora_plasa_20261002_194941 limita_fara_codare" \
           "putere_plflora_20261005_183520 putere_cu_codare" "putere_plflora_plasa_20261005_182658 putere_fara_codare"; do
    set -- $g
    pas "ns-3 verificare, $2" ns3_densa "run_holdout_$1" "$O/ns3_$2"
    pas "ns-3 cauzele pierderilor, verificare, $2" txt "$O/ns3_cauze_$2.txt" \
      bash -c "cd $NS && python3 -m lora_analysis cauze --run $NR/run_holdout_$1 --ref"
  done
  for f in fectrue fecfalse; do
    pas "FLoRa verificare, $f" flora_densa redus/holdout_nou "$O/flora_$f" holdout \
      ho_adrttn_$f,ho_stock_dc_$f,ho_eta8_dc_$f,ho_eta8_t0.05_dc_$f,ho_eta8_t0.05_pow_dc_$f,ho_eta8_t0.05_powguard_dc_$f
  done
  HO="$NS/$NR/run_holdout_nou_plflora_20261002_005034 $NS/$NR/run_holdout_nou_plflora_plasa_20261002_003320"
  HODC="$NS/$NR/run_holdout_dc_plflora_20261002_195700 $NS/$NR/run_holdout_dc_plflora_plasa_20261002_194941"
  HOP="$NS/$NR/run_holdout_putere_plflora_20261005_183520 $NS/$NR/run_holdout_putere_plflora_plasa_20261005_182658"
  pas "pasii P3" txt "$O/pasi_p3.txt" python3 -m lora_analysis pasi --flora $SIM/redus/holdout_nou --ns3 $HO
  pas "pasii P5 (limita)" txt "$O/pasi_p5.txt" python3 -m lora_analysis pasi --set p5 --flora $SIM/redus/holdout_nou --ns3 $HO $HODC
  pas "pasii puterii pe verificare" txt "$O/pasi_putere.txt" python3 -m lora_analysis pasi --set verificare_putere \
    --flora $SIM/redus/holdout_nou --ns3 $HO $HODC $HOP
fi

if are pornire_flota; then
  O=$P/pornire_flota; mkdir -p "$O"
  pas "ns-3 pornirea flotei" ns3_densa run_dense1k_rw_ue_20261005_020440 "$O/ns3"
  pas "FLoRa pornirea flotei" flora_densa redus/n1000_ue "$O/flora" rw \
    rw_adrttn_gw1,rw_adrttn_gw2,rw_adrttn_gw4,rw_stock_gw1,rw_stock_gw2,rw_stock_gw4,rw_eta8_t0.05_gw1,rw_eta8_t0.05_gw2,rw_eta8_t0.05_gw4
fi

snr_flora() {  # <folder .sca> <nume> <iesire>
  local J=$SIM/json_exports/json_20261006_$2
  bash $DEV/scripturi/tools/exporta_json_flora.sh "$SIM/redus/$1" "$J" && \
    (cd "$SIM" && python3 -m lora_analysis snr --sim flora --input "$J" --output "$3")
}
if are snr_cu_codare; then
  O=$P/snr_cu_codare; mkdir -p "$O"
  pas "ns-3 SNR cu FEC, ADRopt + limita" bash -c "cd $NS && python3 -m lora_analysis snr --input $NR/snr_ue/run_snr_20261003_104922 --output $O/ns3_adropt"
  pas "ns-3 SNR cu FEC, standard" bash -c "cd $NS && python3 -m lora_analysis snr --input $NR/run_snr_20261002_185713 --output $O/ns3_adrttn"
  pas "FLoRa SNR cu FEC, ADRopt + limita" snr_flora snr_prag_ue snr_prag_ue "$O/flora_adropt"
  pas "FLoRa SNR cu FEC, standard" snr_flora snr_prag_adrttn_ue snr_prag_adrttn_ue "$O/flora_adrttn"
  pas "pragul, cadenta initiala fata de finala, ADRopt" txt "$O/prag_cadente_adropt.txt" python3 -m lora_analysis prag \
    --ns3-nou $NS/$NR/snr_ue/run_snr_20261003_104922 --flora-nou $SIM/redus/snr_prag_ue
  pas "pragul, cadenta initiala fata de finala, standard" txt "$O/prag_cadente_adrttn.txt" python3 -m lora_analysis prag \
    --metoda adrttn --ns3-nou $NS/$NR/run_snr_20261002_185713 --flora-nou $SIM/redus/snr_prag_adrttn_ue
fi

if are snr_fara_codare; then
  O=$P/snr_fara_codare; mkdir -p "$O"
  for d in $(cd "$NS/$NR/snr_fara_fec_ue" && ls -d run_snr_*); do
    # glob, nu ls | grep -q: cu pipefail, grep -q iese la prima potrivire, ls primeste SIGPIPE si
    # bratul ADRopt iesea uneori drept adrttn (ambele baleiaje ajungeau in ns3_adrttn)
    m=adrttn; compgen -G "$NS/$NR/snr_fara_fec_ue/$d/summaries/adropt_*" > /dev/null && m=adropt
    pas "ns-3 SNR fara FEC, $m" bash -c "cd $NS && python3 -m lora_analysis snr --input $NR/snr_fara_fec_ue/$d --output $O/ns3_$m"
  done
  pas "FLoRa SNR fara FEC, ADRopt + limita" snr_flora snr_fara_fec_ue snr_fara_fec_ue "$O/flora_adropt"
  pas "FLoRa SNR fara FEC, standard" snr_flora snr_fara_fec_adrttn_ue snr_fara_fec_adrttn_ue "$O/flora_adrttn"
  pas "Tabelul I fara codare" txt "$O/tabelul_I_fara_codare.txt" python3 -m lora_analysis prag_fara_codare
fi

if are 4km; then
  # scenariul de 4 km e o singura distanta si un singur canal, deci analiza lui este cea a figurii 3
  # (articol_2/gen_fig3.py, din date_ue.ned4km), nu figurile lora_analysis ned
  O=$P/4km; mkdir -p "$O"
  pas "figura 3, 4 km (RO si EN)" bash -c "cd $DEV/articol_2 && python3 gen_fig3.py && python3 gen_fig3_en.py && \
    cp figuri/fig3_channel_inversion.png $O/fig3_ro.png && cp figuri_en/fig3_channel_inversion.png $O/fig3_en.png"
  pas "livrarea la 4 km, pe numarul de dispozitive" txt "$O/livrare_4km.txt" bash -c "cd $DEV/articol_2 && python3 -c '
import date_ue as U
print(\"disp.  sim    ADRopt + limita    standard     diferenta  pierdere inainte de codare (ADRopt / standard)\")
for n in U.NED_N:
    for sim in (\"ns3\", \"flora\"):
        a, b = U.ned4km_stat(sim, \"adropt\", n), U.ned4km_stat(sim, \"adrttn\", n)
        print(\"%5d  %-5s  %6.2f ± %.2f    %6.2f ± %.2f  %+6.2f     %.3f / %.3f\" % (n, sim, a[0], a[1], b[0], b[1], a[0] - b[0], a[2], b[2]))
'"
fi

if are downlink; then
  O=$P/downlink; mkdir -p "$O"
  pas "blocarea downlink-ului" txt "$O/grila.txt" python3 -m lora_analysis downlink \
    --flora $SIM/redus/dlstarv_ue --ns3 $NS/$NR/dlstarv_ue_20261005_154011
fi

if are verificari; then
  O=$P/verificari; mkdir -p "$O"
  pas "garda inerta" txt "$O/garda_inerta.txt" python3 -m lora_analysis garda
  cp "$SIM/redus/repetabilitate.log" "$O/repetabilitate.log"
  pas "toate numerele campaniei finale" txt "$O/date_ue.txt" bash -c "cd $DEV/articol_2 && python3 date_ue.py"
fi

cat > "$P/README.txt" <<'EOF'
Analizoarele campaniei finale (tools/ruleaza_analizoarele.sh), pe scenarii. Fiecare folder ns3_* / flora_*
are graficele analizorului si un rezumat .txt; fisierele .txt de la nivelul scenariului sunt tabelele cu
verdicte (σ = diferenta mediilor / (s_pooled · √(2/n)); semnificativ = |σ| ≥ 3).

Analizoare care nu se aplica, cu motivul:
  ~/dev/scripturi/istoric/           analizoarele campaniilor initiale (energia din 24.09, 4 km cu canale separate,
                           formatul run_paper_* din iunie, calibrarea celulei reduse, baleiajul fara codare
                           din august, topologia imprastiata); fiecare, cu motivul, in istoric/README.md
  lora_analysis pierderi, phy_compara, phy_rezultate; istoric/tools/compare_adropt.py
                           scenariile PHY din articolul 1 (BASE / COLLISION / CAPTURE)
  istoric/tools/flora_radio_frames.py  harta bratelor din august; cadrele FLoRa vin din lora_analysis.flora (numSent)
  lora_analysis ned        grupeaza dupa SNR-ul mediu sau dupa distanta, cu numarul de dispozitive pe axa;
                           la 4 km analiza este figura 3 (4km/, din date_ue.ned4km)

Atentie la citire:
  ns3_cauze_*.txt          coloanele de energie folosesc puterea finala (metoda veche): exacte pentru bratele
                           cu putere constanta, gresite pentru bratele cu control de putere si pentru standard;
                           energia exacta (energyTxFloraJ) e in verificari/date_ue.txt
  coliziunile              nu se compara intre simulatoare (captura: ns-3 6 dB, FLoRa ~1 dB); numai intre
                           variante, in acelasi simulator
  mac_sent (ns-3)          numara cel mult doua transmisii per pachet; cadrele reale sunt "tx fizic"
EOF
log "gata: $P"
