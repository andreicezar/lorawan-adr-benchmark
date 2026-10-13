#!/usr/bin/env bash
# Generate "randomness ON" variants of the FLoRa PHY pre-validation scenarios
# (base / collision / capture) for the curiosity run.
#
# Deterministic originals keep: sigma=0, no Rayleigh, repeat=1  → exact PHY comparison.
# These variants enable BOTH stochastic sources and add repetitions:
#   sigma = 3.57 dB           (log-normal shadowing, dense1k calibration)
#   enableRayleighFading=true (per-frame Exp(1) power scaling)
#   repeat = 5                (needed once results are stochastic)
# Output files get a `-rand` tag and `-rep${repetition}` so they never collide
# with the deterministic run's .sca files.
set -euo pipefail
EX=/home/andrei/dev/omnet/flora/simulations/examples

for s in base collision capture; do
  src="$EX/omnetpp-scenario-$s.ini"
  dst="$EX/omnetpp-scenario-$s-rand.ini"
  [[ -f "$src" ]] || { echo "missing $src" >&2; exit 1; }

  sed -E \
    -e 's/^([[:space:]]*\*\*\.sigma[[:space:]]*=[[:space:]]*)0([[:space:]]*(#.*)?)$/\13.57   # RANDOMNESS ON: log-normal shadowing/' \
    -e 's/^repeat[[:space:]]*=[[:space:]]*1[[:space:]]*$/repeat = 5                      # RANDOMNESS ON: stochastic -> need reps/' \
    -e 's#^(output-vector-file[[:space:]]*=[[:space:]]*.*)\.vec$#\1-rand-rep${repetition}.vec#' \
    -e 's#^(output-scalar-file[[:space:]]*=[[:space:]]*.*)\.sca$#\1-rand-rep${repetition}.sca#' \
    "$src" > "$dst"

  # Append the Rayleigh switch (not present in the deterministic inis, which
  # rely on the NED default enableRayleighFading=false).
  cat >> "$dst" <<'EOF'

#==============================================================================
# RANDOMNESS ON (curiosity variant — see handoff §7 caveat 9)
# Rayleigh fading is off by default in LoRaLogNormalShadowing.ned; enable it
# here so BOTH stochastic sources (shadowing + fading) are active.
#==============================================================================
**.LoRaMedium.enableRayleighFading = true
EOF

  echo "wrote $(basename "$dst")"
  grep -nE '^\*\*\.sigma|^repeat|enableRayleighFading' "$dst" | sed 's/^/    /'
done
