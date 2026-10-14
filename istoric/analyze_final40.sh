#!/usr/bin/env bash
# Decisive test of  k_opt ~ R  (p-hat_opt ~ 0.5)  at R = 40.
# Combines: main sweep k=1..18, tail k=20/24/30/40, fine k=32/35/37.
M=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260903_230548/summaries
T=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260904_071341/summaries
N=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260904_152653/summaries

emit() { for f in "$1"/$2_rep?.csv; do [ -s "$f" ] || continue
           awk -F, -v k="$3" 'NR==2 {print k, $21*100, $18, $27}' "$f"; done; }

{ for i in 1 2 3 4 5 6 7 8; do emit "$M" R40_k$i $i; done
  emit "$M" R40_t0.18_k9 9;  emit "$M" R40_t0.21_k11 11
  emit "$M" R40_t0.24_k13 13; emit "$M" R40_t0.27_k15 15
  emit "$M" R40_k16 16; emit "$M" R40_k17 17; emit "$M" R40_k18_outside 18
  emit "$T" R40_k20 20; emit "$T" R40_k24 24; emit "$T" R40_k30 30
  emit "$N" R40_k32 32; emit "$N" R40_k35 35; emit "$N" R40_k37 37
  emit "$T" R40_k40 40
} > /tmp/g40.dat
emit "$M" R40_base 999 > /tmp/gb40.dat

awk '
BEGIN {
  while ((getline l < "/tmp/gb40.dat") > 0) { split(l,f," "); bn++; bs+=f[2]; bf+=f[3]; bnb+=f[4]; bv[bn]=f[2] }
  bm=bs/bn; for(i=1;i<=bn;i++) bss+=(bv[i]-bm)^2; bsd=sqrt(bss/(bn-1)); bfm=bf/bn; bnbm=bnb/bn;

  while ((getline l < "/tmp/g40.dat") > 0) {
    split(l,f," "); k=f[1]; g[k]++; s[k]+=f[2]; fr[k]+=f[3]; nb[k]+=f[4]; v[k"_"g[k]]=f[2] }
  nk=0; for (k in g) K[++nk]=k+0;
  for(i=1;i<=nk;i++)for(j=i+1;j<=nk;j++)if(K[j]<K[i]){t=K[i];K[i]=K[j];K[j]=t}

  # plateau reference = k=1..30, i.e. everything known to be on it before the fine block
  for(i=1;i<=nk;i++){ k=K[i]; m=s[k]/g[k]; ss=0;
    for(j=1;j<=g[k];j++) ss+=(v[k"_"j]-m)^2;
    SD[k]=sqrt(ss/(g[k]-1)); M2[k]=m; FR[k]=fr[k]/g[k]; NB[k]=nb[k]/g[k];
    if (k<=30) { pw+=ss; pdf+=g[k]-1; pm+=m; png++ } }
  ppool=sqrt(pw/pdf); pmean=pm/png;

  printf "=== references (R=40) ===\n";
  printf "plateau k=1..30 (%d arms) : %.4f %%   pooled sd %.4f pp\n", png, pmean, ppool;
  printf "baseline R40_base        : %.4f +/- %.4f %%   %.0f frames   NbTrans %.3f\n\n",
         bm, bsd, bfm, bnbm;

  printf "%-4s %-8s %-10s %-10s %-7s %-8s %-11s %-11s %s\n",
         "k","p-hat","frames","der %","sd","NbTrans","vs plateau","cost/base","fr per pkt";
  for(i=1;i<=nk;i++){ k=K[i]; ph=k/(40+k);
    sep=sqrt(ppool^2/g[k] + ppool^2/png/3); zp=(M2[k]-pmean)/sep;
    df=FR[k]-bfm; dp=(M2[k]-bm)*2500;
    mark="";
    if (k>=32 && k<=37) mark="  <- NEW";
    if (k==40) mark="  <- R";
    if (dp>0) printf "%-4d %-8.4f %-10.0f %-10.4f %-7.4f %-8.3f %+8.2f s  %+8.2f%%  %8.1f%s\n",
                     k, ph, FR[k], M2[k], SD[k], NB[k], zp, 100*df/bfm, df/dp, mark;
    else      printf "%-4d %-8.4f %-10.0f %-10.4f %-7.4f %-8.3f %+8.2f s  %+8.2f%%  %8s%s\n",
                     k, ph, FR[k], M2[k], SD[k], NB[k], zp, 100*df/bfm, "no gain", mark; }

  printf "\n=== verdict on  k_opt ~ R  (predicts the optimum near k = 40) ===\n";
  best=0;
  for(i=1;i<=nk;i++){ k=K[i];
    sep=sqrt(ppool^2/g[k] + ppool^2/png/3); zp=(M2[k]-pmean)/sep;
    if (zp > -2 && (best==0 || FR[k] < FR[best])) best=k; }
  printf "cheapest arm still on the plateau : k = %d   (p-hat %.4f)   %.0f frames   %.4f %%\n",
         best, best/(40+best), FR[best], M2[best];
  printf "k_opt / R = %.2f      p-hat_opt / PERmax = %.2f\n", best/40, (best/(40+best))/0.30;
  printf "R=20 gave k_opt/R = 1.00, p-hat_opt = 0.500\n";
}' /dev/null
