#!/usr/bin/env bash
# Viteza rularilor dense reluate fata de rularile originale: timpul simulat atins la acelasi timp
# scurs (din liniile de progres Cmdenv). Raport < 1 = reluarea e mai lenta.
R=/home/andrei/dev/omnet/flora/simulations/redus
for f in "$R"/n1000_ue_fec128/logs/*.log; do
  b=$(basename "$f")
  o="$R/n1000_ue/logs/$b"
  last=$(grep -o "t=[0-9.]* *Elapsed: [0-9.]*s" "$f" | tail -1)
  [ -z "$last" ] && continue
  t_new=$(sed -E 's/t=([0-9.]+) .*/\1/' <<< "$last")
  e_new=$(sed -E 's/.*Elapsed: ([0-9.]+)s/\1/' <<< "$last")
  t_old=$(grep -o "t=[0-9.]* *Elapsed: [0-9.]*s" "$o" | sed -E 's/t=([0-9.]+) *Elapsed: ([0-9.]+)s/\1 \2/' | awk -v e="$e_new" '$2+0 <= e+0 {t=$1} END {print t+0}')
  awk -v b="$b" -v tn="$t_new" -v to="$t_old" -v e="$e_new" 'BEGIN {printf "%-50s scurs %5.0f s  simulat %6.0f s (original la acelasi moment: %6.0f s)  raport %.2f\n", b, e, tn, to, (to>0? tn/to : 0)}'
done
