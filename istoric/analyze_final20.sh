#!/usr/bin/env bash
# Final R=20 picture: main sweep (k=1..8) + tail (9..20) + far tail (25..60).
# Two questions: where does the plateau break, and does the far end degenerate
# onto the lower-bound-disabled baseline in BOTH cost and delivery?
M=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260829_212541/summaries
T=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260904_085211/summaries
F=/home/andrei/dev/ns3/ns-3-dev/results/run_fec_t_sweep_20260904_115402/summaries

emit() { for f in "$1"/$2_rep?.csv; do [ -s "$f" ] || continue
           awk -F, -v k="$3" 'NR==2 {print k, $21*100, $18, $27}' "$f"; done; }

{ for i in 1 2 3 4 5 6 7 8; do emit "$M" R20_k$i $i; done
  emit "$T" R20_k9_atkP 9; emit "$T" R20_k10 10; emit "$T" R20_k12 12
  emit "$T" R20_k15 15;    emit "$T" R20_k20 20
  emit "$F" R20_k25 25;    emit "$F" R20_k30 30
  emit "$F" R20_k40 40;    emit "$F" R20_k60 60
} > /tmp/f20.dat
emit "$M" R20_base 999 > /tmp/fb20.dat

awk '
BEGIN {
  while ((getline l < "/tmp/fb20.dat") > 0) { split(l,f," "); bn++; bs+=f[2]; bf+=f[3]; bv[bn]=f[2] }
  bm=bs/bn; for(i=1;i<=bn;i++) bss+=(bv[i]-bm)^2; bsd=sqrt(bss/(bn-1)); bfm=bf/bn;

  while ((getline l < "/tmp/f20.dat") > 0) {
    split(l,f," "); k=f[1]; g[k]++; s[k]+=f[2]; fr[k]+=f[3]; nb[k]+=f[4]; v[k"_"g[k]]=f[2] }
  nk=0; for (k in g) K[++nk]=k+0;
  for(i=1;i<=nk;i++)for(j=i+1;j<=nk;j++)if(K[j]<K[i]){t=K[i];K[i]=K[j];K[j]=t}

  for(i=1;i<=nk;i++){ k=K[i]; m=s[k]/g[k]; ss=0;
    for(j=1;j<=g[k];j++) ss+=(v[k"_"j]-m)^2;
    SD[k]=sqrt(ss/(g[k]-1)); M2[k]=m; FR[k]=fr[k]/g[k]; NB[k]=nb[k]/g[k];
    if (k<=20) { pw+=ss; pdf+=g[k]-1; pm+=m; png++ } }
  ppool=sqrt(pw/pdf); pmean=pm/png;

  printf "=== references (R=20) ===\n";
  printf "plateau k=1..20 (%d arms) : %.4f %%   pooled sd %.4f pp\n", png, pmean, ppool;
  printf "baseline R20_base        : %.4f +/- %.4f %%   %.0f frames   NbTrans %.3f\n\n",
         bm, bsd, bfm, 1.037;

  printf "%-4s %-8s %-10s %-10s %-8s %-8s %-11s %-11s %s\n",
         "k","p-hat","frames","der %","sd","NbTrans","vs plateau","vs base","cost vs base";
  for(i=1;i<=nk;i++){ k=K[i]; ph=k/(20+k);
    sep=sqrt(ppool^2/g[k] + ppool^2/png/3); zp=(M2[k]-pmean)/sep;
    seb=sqrt(SD[k]^2/g[k] + bsd^2/bn);      zb=(M2[k]-bm)/seb;
    printf "%-4d %-8.4f %-10.0f %-10.4f %-8.4f %-8.3f %+8.2f s  %+8.2f s  %+8.2f%%\n",
           k, ph, FR[k], M2[k], SD[k], NB[k], zp, zb, 100*(FR[k]-bfm)/bfm; }

  printf "\n=== marginal price, each step relative to the baseline ===\n";
  printf "(250,000 logical packets, so 1 pp = 2,500 packets)\n";
  printf "%-4s %-13s %-13s %s\n","k","extra frames","extra packets","frames per packet";
  for(i=1;i<=nk;i++){ k=K[i];
    df=FR[k]-bfm; dp=(M2[k]-bm)*2500;
    if (dp>0) printf "%-4d %-13.0f %-13.0f %.1f\n", k, df, dp, df/dp;
    else      printf "%-4d %-13.0f %-13.0f (no gain)\n", k, df, dp; }
}' /dev/null
