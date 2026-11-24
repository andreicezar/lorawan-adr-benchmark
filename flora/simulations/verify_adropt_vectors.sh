#!/usr/bin/env bash
# Run ONE ADRopt SNR-sweep config with vector-recording ON, then export to JSON.
# Override the point via env, e.g.:  SNR=5 NGW=1 FEC=true bash verify_adropt_vectors.sh
set -uo pipefail
source /home/andrei/dev/scripturi/tools/cronometru.sh   # durata rularii in ~/dev/rezultate/durate_rulari.tsv
cd "$(dirname "$0")"                       # .../flora/simulations

SNR="${SNR:--16}"; NGW="${NGW:-8}"; ADR="${ADR:-adropt}"; FEC="${FEC:-true}"; REP="${REP:-0}"
OUTDIR="${OUTDIR:-verify_vec_out}"
OMNETPP_ROOT="${OMNETPP_ROOT:-$HOME/tools/omnetpp-6.2.0}"
INET_ROOT="${INET_ROOT:-$HOME/dev/omnet/inet4.4}"

set +u; source "$OMNETPP_ROOT/setenv" >/dev/null 2>&1; set -u

mkdir -p "$OUTDIR"
TAG="snr${SNR}-ngw${NGW}-${ADR}-fec${FEC}-rep${REP}"
SCA="$OUTDIR/${TAG}.sca"; VEC="$OUTDIR/${TAG}.vec"
CON="\$snrDb==${SNR} && \$ngw==${NGW} && \$fec==${FEC} && \$adrMethod==\"${ADR}\" && \$repetition==${REP}"

echo "=== running $TAG ==="
# NED path: . = simulations (flora.simulations), ../src = flora source (flora.*).
# No bare '..' (flora root has no package.ned).
# Record ONLY our trace_* vectors (small). The ini keeps the global
# vector-recording=false, so INET's huge per-frame PHY/signal vectors stay OFF
# (full recording was ~10 GB for ONE config).
opp_run -u Cmdenv -c General -n ".:../src:$INET_ROOT/src" \
  -l ../src/flora -l "$INET_ROOT/src/INET" examples/adropt_snr_sweep.ini \
  --constraint="$CON" --**.trace_*.vector-recording=true \
  --output-scalar-file="$SCA" --output-vector-file="$VEC"

echo "=== exporting to JSON ==="
opp_scavetool export -F JSON -o "$OUTDIR/${TAG}_sca.json" "$SCA"
opp_scavetool export -F JSON -o "$OUTDIR/${TAG}_vec.json" "$VEC"

echo "=== done ==="
ls -la "$SCA" "$VEC" "$OUTDIR/${TAG}_sca.json" "$OUTDIR/${TAG}_vec.json"
