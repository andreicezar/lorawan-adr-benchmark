#!/usr/bin/env bash
# Nested-model test: does the cost curve live in the loss-FRACTION domain?
#
# If the mechanism is really driven by the measured loss fraction p = k/(R+k)
# rather than by the integer count k, then writing c = C/R with ONE shared C
# should fit both campaigns nearly as well as two free decay constants. The
# per-campaign baseline (a) and scale (b) stay free — only the decay is tied.
#
# Unconstrained: 2 decay params + 2 a + 2 b = 6
# Constrained  : 1 decay param  + 2 a + 2 b = 5
S40=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260903_230548/summaries
S20=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260829_212541/summaries

mean_frames() {  # $1 = dir, $2 = arm label
    local tot=0 n=0 v
    for f in "$1"/$2_rep?.csv; do
        [ -s "$f" ] || continue
        v=$(awk -F, 'NR==2{print $18}' "$f"); tot=$((tot+v)); n=$((n+1))
    done
    [ "$n" -gt 0 ] && echo $((tot/n))
}

: > /tmp/collapse.dat
for spec in "R20_k1 1" "R20_k2 2" "R20_k3 3" "R20_k4 4" \
            "R20_k5 5" "R20_k6 6" "R20_k7 7" "R20_k8 8"; do
    set -- $spec; v=$(mean_frames "$S20" "$1"); [ -n "$v" ] && echo "20 $2 $v" >> /tmp/collapse.dat
done
for spec in "R40_k1 1" "R40_k2 2" "R40_k3 3" "R40_k4 4" "R40_k5 5" "R40_k6 6" \
            "R40_k7 7" "R40_k8 8" "R40_t0.18_k9 9" "R40_t0.21_k11 11" \
            "R40_t0.24_k13 13" "R40_t0.27_k15 15" "R40_k16 16" "R40_k17 17" \
            "R40_k18_outside 18"; do
    set -- $spec; v=$(mean_frames "$S40" "$1"); [ -n "$v" ] && echo "40 $2 $v" >> /tmp/collapse.dat
done

awk '
{ R[++N]=$1; k[N]=$2; y[N]=$3 }
function fitgrp(Rv, c,   i,sx,sy,sxx,sxy,den,x,n) {
  sx=0;sy=0;sxx=0;sxy=0;n=0;
  for (i=1;i<=N;i++) if (R[i]==Rv) { x=exp(-c*k[i]); sx+=x; sy+=y[i]; sxx+=x*x; sxy+=x*y[i]; n++ }
  den=n*sxx-sx*sx; if(den==0) return 0;
  B=(n*sxy-sx*sy)/den; A=(sy-B*sx)/n; NG=n; return 1
}
function ssres(Rv, c, a, b,   i,r,s) {
  s=0; for(i=1;i<=N;i++) if(R[i]==Rv) { r=y[i]-(a+b*exp(-c*k[i])); s+=r*r } return s
}
function sstot(Rv,   i,m,n,s) {
  m=0;n=0; for(i=1;i<=N;i++) if(R[i]==Rv){m+=y[i];n++} m/=n;
  s=0; for(i=1;i<=N;i++) if(R[i]==Rv) s+=(y[i]-m)^2; return s
}
END {
  # --- unconstrained: separate c per campaign ---
  for (g=1; g<=2; g++) {
    Rv = (g==1?20:40); best=1e30;
    for (c=0.01;c<=0.60;c+=0.00005) { if(!fitgrp(Rv,c))continue; s=ssres(Rv,c,A,B); if(s<best){best=s;bc[g]=c;ba[g]=A;bb[g]=B} }
    bss[g]=best; tss[g]=sstot(Rv);
  }
  printf "=== unconstrained (each campaign its own decay) ===\n";
  printf "R=20 : c = %.5f   a = %.0f   R^2 = %.5f   c*R = %.3f\n", bc[1], ba[1], 1-bss[1]/tss[1], bc[1]*20;
  printf "R=40 : c = %.5f   a = %.0f   R^2 = %.5f   c*R = %.3f\n", bc[2], ba[2], 1-bss[2]/tss[2], bc[2]*40;
  ssu = bss[1]+bss[2];

  # --- constrained: one shared C, with c = C/R ---
  bestC=1e30;
  for (C=0.5; C<=12; C+=0.0005) {
    if(!fitgrp(20,C/20)) continue; a20=A; b20=B;
    if(!fitgrp(40,C/40)) continue; a40=A; b40=B;
    s = ssres(20,C/20,a20,b20) + ssres(40,C/40,a40,b40);
    if (s<bestC) { bestC=s; BC=C; A20=a20; B20=b20; A40=a40; B40=b40 }
  }
  printf "\n=== constrained (one shared C, c = C/R) ===\n";
  printf "shared C = %.3f  ->  c(R=20) = %.5f, c(R=40) = %.5f\n", BC, BC/20, BC/40;
  printf "R=20 : a = %.0f   R^2 = %.5f\n", A20, 1-ssres(20,BC/20,A20,B20)/tss[1];
  printf "R=40 : a = %.0f   R^2 = %.5f\n", A40, 1-ssres(40,BC/40,A40,B40)/tss[2];

  printf "\n=== nested comparison ===\n";
  printf "SSres unconstrained (6 params) : %.0f\n", ssu;
  printf "SSres constrained   (5 params) : %.0f\n", bestC;
  printf "penalty for tying the decay to 1/R : %+.2f%% of SSres\n", 100*(bestC-ssu)/ssu;
  # F test for one extra parameter
  dfres = N - 6;
  F = ((bestC-ssu)/1) / (ssu/dfres);
  printf "F(1,%d) = %.3f   (F > ~4.2 would reject the 1/R collapse at p<0.05)\n", dfres, F;
}' /tmp/collapse.dat
