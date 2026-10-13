#!/usr/bin/env bash
# Starea reluarii cu fereastra FEC corectata: memorie, procese, rulari terminate pe set.
R=/home/andrei/dev/omnet/flora/simulations/redus
date '+%H:%M:%S'
free -m | awk 'NR<=3'
echo "procese opp_run: $(pgrep -c opp_run)"
ps -eo rss=,etime=,args= --sort=-rss | awk '/opp_run/ && !/awk/ {printf "  %5d MB  %10s  %s run %s\n", $1/1024, $2, $(NF-12), $(NF-14)}' | head -8
for s in n1000_ue snr_prag_ue snr_prag_adrttn_ue ned4km_ue dlstarv_ue snr_prag snr_prag_adrttn; do
  d=$R/${s}_fec128
  [ -d "$d" ] || continue
  n=$(grep -ls "Calling finish()" "$d"/logs/*.log 2>/dev/null | wc -l)
  echo "  ${s}_fec128: $n terminate"
done
