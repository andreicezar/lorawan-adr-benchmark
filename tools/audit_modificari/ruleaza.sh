#!/usr/bin/env bash
# Auditul modificarilor (2026-11-17): unde se abate codul nostru de la originale. Numai citire: diferente de cod,
# nicio simulare; simulatoarele si copiile originale nu se ating. Raportul: ~/dev/documente/AUDIT_MODIFICARI.md.
# Iesiri: ~/dev/rezultate/analize/audit_modificari/
#   arbori/flora_v0.8, flora_v1.1.0, flora_v1.3.2   sursele FLoRa originale (git archive din /home/andrei/original/flora)
#   ns3_lorawan.diff        modulul lorawan al nostru fata de v0.3.5 (git diff HEAD); ns3_lorawan_noi.txt: fisierele noi
#   ns3_lorawan_original.txt  modulul nostru fata de copia originala (0ca8b15 = v0.3.5 + doua schimbari de CI)
#   ns3_nucleu.txt          nucleul ns-3 al nostru fata de eticheta ns-3.45 (index git temporar; originalul ramane neatins)
#   flora_vs_v110.diff      omnet/flora/src fata de FLoRa 1.1.0 (baza furcii)
#   aflora_vs_v08.diff      AFLoRa original fata de FLoRa 0.8 (ce a adaugat AFLoRa)
#   v132_vs_v110.diff       FLoRa 1.3.2 fata de 1.1.0 (ce s-a schimbat in amonte dupa baza noastra)
#   fec128_vs_flora.diff, diag_vs_fec128.diff, reala_vs_fec128.diff   copiile noastre, una fata de alta
#   flora132_vs_v132.diff, flora132_log.txt   ramura flora-1.3.2-straturi fata de v1.3.2
#   aflora_original.txt     ~/dev/omnet/aflora_original fata de /home/andrei/original/AFLoRa
#   rezumat.txt             numarul de linii si de fisiere al fiecarei diferente
# Folosire:  bash ~/dev/scripturi/tools/audit_modificari/ruleaza.sh       (~1 min)
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh
D=/home/andrei/dev
ORIG=/home/andrei/original
O=$D/rezultate/analize/audit_modificari
A=$O/arbori
mkdir -p "$A"
CRON_DIR=$O
log() { echo "[$(date '+%d.%m %H:%M:%S')] $*"; }
# fisierele generate, binarele, copiile .bak si iesirile de compilare nu intra in diferente
EXC=(--exclude='*.o' --exclude='*.so' --exclude='*.d' --exclude='*_m.cc' --exclude='*_m.h' --exclude=flora
     --exclude=Makefile --exclude='*.bak*' --exclude='*.orig' --exclude=out)

log "FLoRa original: v0.8, v1.1.0, v1.3.2"
for v in v0.8 v1.1.0 v1.3.2; do
  rm -rf "$A/flora_$v" && mkdir -p "$A/flora_$v"
  git -C "$ORIG/flora" archive "$v" src | tar -x -C "$A/flora_$v"
done

log "ns-3: modulul lorawan"
git -C "$D/ns3/ns-3-dev/src/lorawan" diff HEAD > "$O/ns3_lorawan.diff"
git -C "$D/ns3/ns-3-dev/src/lorawan" status --short > "$O/ns3_lorawan_noi.txt"
git -C "$D/ns3/ns-3-dev/src/lorawan" log --oneline -1 >> "$O/ns3_lorawan_noi.txt"
diff -rq --exclude=.git "$ORIG/ns-3-dev/src/lorawan" "$D/ns3/ns-3-dev/src/lorawan" > "$O/ns3_lorawan_original.txt"

log "ns-3: nucleul fata de ns-3.45"
export GIT_INDEX_FILE=$O/.index_ns3_tmp
rm -f "$GIT_INDEX_FILE"
git --git-dir="$ORIG/ns-3-dev/.git" --work-tree="$D/ns3/ns-3-dev" read-tree ns-3.45
{
  echo "VERSION: $(cat "$D/ns3/ns-3-dev/VERSION") (originalul: $(cat "$ORIG/ns-3-dev/VERSION"))"
  git -c core.fileMode=false --git-dir="$ORIG/ns-3-dev/.git" --work-tree="$D/ns3/ns-3-dev" \
      diff --stat=200 ns-3.45 -- . ':(exclude)src/lorawan' ':(exclude)build' ':(exclude)cmake-cache'
  git -c core.fileMode=false --git-dir="$ORIG/ns-3-dev/.git" --work-tree="$D/ns3/ns-3-dev" \
      diff ns-3.45 -- scratch/CMakeLists.txt
} > "$O/ns3_nucleu.txt" 2>&1
rm -f "$GIT_INDEX_FILE"
unset GIT_INDEX_FILE

log "FLoRa: copiile noastre"
diff -ruN "${EXC[@]}" "$A/flora_v1.1.0/src" "$D/omnet/flora/src" > "$O/flora_vs_v110.diff"
diff -ruN "${EXC[@]}" "$A/flora_v0.8/src" "$ORIG/AFLoRa/src" > "$O/aflora_vs_v08.diff"
diff -ruN "${EXC[@]}" "$A/flora_v1.1.0/src" "$A/flora_v1.3.2/src" > "$O/v132_vs_v110.diff"
diff -ruN "${EXC[@]}" "$D/omnet/flora/src" "$D/omnet/flora_fec128/src" > "$O/fec128_vs_flora.diff"
diff -ruN "${EXC[@]}" "$D/omnet/flora_fec128/src" "$D/omnet/flora_diag/src" > "$O/diag_vs_fec128.diff"
diff -ruN "${EXC[@]}" "$D/omnet/flora_fec128/src" "$D/omnet/flora_reala/src" > "$O/reala_vs_fec128.diff"
git -C "$D/omnet/flora132" diff v1.3.2 HEAD -- src > "$O/flora132_vs_v132.diff"
{
  git -C "$D/omnet/flora132" log --oneline v1.3.2..HEAD
  echo "origin: $(git -C "$D/omnet/flora132" rev-parse --short origin/flora-1.3.2-straturi)"
  git -C "$D/omnet/flora132" status --short
} > "$O/flora132_log.txt"
diff -rq "${EXC[@]}" --exclude=.git --exclude=.cmdenv-log "$ORIG/AFLoRa" "$D/omnet/aflora_original" \
  > "$O/aflora_original.txt" 2>&1

{
  echo "Auditul modificarilor, $(date '+%Y-%m-%d %H:%M')"
  for f in "$O"/*.diff; do
    printf '%-24s %6d linii, %3d fisiere\n' "$(basename "$f")" "$(wc -l < "$f")" "$(grep -c '^diff ' "$f")"
  done
  printf '%-24s %6d fisiere diferite sau noi\n' ns3_lorawan_original.txt "$(wc -l < "$O/ns3_lorawan_original.txt")"
  printf '%-24s %6d linii (gol = identic)\n' aflora_original.txt "$(wc -l < "$O/aflora_original.txt")"
} > "$O/rezumat.txt"
cat "$O/rezumat.txt"
log "gata: $O"
