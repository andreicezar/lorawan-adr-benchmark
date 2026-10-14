#!/usr/bin/env bash
# Least-squares fit of frames(k) = a + b*exp(-c*k) on the R=40 sweep, WITHOUT
# being given the lower-bound-disabled arm, then compare the free asymptote
# against that independently measured arm. Same validation the R=20 campaign
# passed at 0.011 sigma.
S=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260903_230548/summaries

for spec in "R40_k1 1" "R40_k2 2" "R40_k3 3" "R40_k4 4" "R40_k5 5" "R40_k6 6" \
            "R40_k7 7" "R40_k8 8" "R40_t0.18_k9 9" "R40_t0.21_k11 11" \
            "R40_t0.24_k13 13" "R40_t0.27_k15 15" "R40_k16 16" "R40_k17 17" \
            "R40_k18_outside 18"; do
    set -- $spec
    tot=0; n=0
    for f in "$S"/$1_rep?.csv; do
        [ -s "$f" ] || continue
        v=$(awk -F, 'NR==2{print $18}' "$f"); tot=$((tot+v)); n=$((n+1))
    done
    [ "$n" -gt 0 ] && echo "$2 $((tot/n))"
done > /tmp/fr40.dat

# baseline mean and sd, kept out of the fit
awk -F, 'FNR==2{s+=$18; v[++n]=$18}
  END{m=s/n; for(i=1;i<=n;i++)ss+=(v[i]-m)^2; sd=sqrt(ss/(n-1));
      printf "%.2f %.2f\n", m, sd}' "$S"/R40_base_rep?.csv > /tmp/base40.dat

awk '
FNR==NR { k[++N]=$1; y[N]=$2; next }
{ bm=$1; bsd=$2 }
END {
  # grid search on c; for each c, a and b by linear least squares on x=exp(-c*k)
  best=1e30;
  for (c=0.01; c<=0.60; c+=0.00005) {
    sx=0; sy=0; sxx=0; sxy=0;
    for (i=1;i<=N;i++) { x=exp(-c*k[i]); sx+=x; sy+=y[i]; sxx+=x*x; sxy+=x*y[i] }
    den = N*sxx - sx*sx; if (den==0) continue;
    b = (N*sxy - sx*sy)/den; a = (sy - b*sx)/N;
    ss=0; for (i=1;i<=N;i++) { r = y[i] - (a + b*exp(-c*k[i])); ss+=r*r }
    if (ss<best) { best=ss; bc=c; ba=a; bb=b }
  }
  # R^2 and max residual
  ym=0; for(i=1;i<=N;i++) ym+=y[i]; ym/=N;
  sst=0; maxr=0;
  for (i=1;i<=N;i++) {
    sst += (y[i]-ym)^2;
    r = y[i] - (ba + bb*exp(-bc*k[i])); ar=(r<0?-r:r);
    if (ar>maxr) { maxr=ar; maxk=k[i]; maxrel=100*ar/y[i] }
  }
  printf "=== fit on k=1..18, baseline NOT supplied (N=%d points) ===\n", N;
  printf "frames(k) = %.0f + %.0f * exp(-%.4f * k)\n", ba, bb, bc;
  printf "R^2 = %.5f   max residual %.0f frames (%.2f%%, at k=%d)\n",
         1-best/sst, maxr, maxrel, maxk;
  printf "\n=== asymptote check ===\n";
  printf "fitted a (k -> inf) : %.0f\n", ba;
  printf "measured R40_base   : %.0f +/- %.0f\n", bm, bsd;
  d = ba-bm; ad=(d<0?-d:d);
  printf "difference          : %+.0f frames = %.3f sigma  (%.2f%%)\n",
         d, ad/bsd, 100*ad/bm;
  printf "\n=== compare with the R=20 campaign ===\n";
  printf "R=20: frames(k) = 522,995 + 389,796*exp(-0.1621*k), asymptote at 0.011 sigma\n";
  printf "R=40: decay constant %.4f  (R=20 was 0.1621; no-FEC was 0.409)\n", bc;
}' /tmp/fr40.dat /tmp/base40.dat
