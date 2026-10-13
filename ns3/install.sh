#!/usr/bin/env bash
# Install the LoRaWAN module, the scenarios and the helper scripts of this repository into an
# ns-3 tree (developed and tested with ns-3.45).
#
#   bash ns3/install.sh /path/to/ns-3.45            # copy
#   bash ns3/install.sh /path/to/ns-3.45 --link     # symlink, so edits land in this repository
#
# The analysis package (lora_analysis/ at the repository root) is always linked, never copied, so
# that python3 -m lora_analysis in the ns-3 root runs the single copy of the analyses.
# Existing folders that are not symlinks are kept, renamed to <name>.orig.<timestamp>.
# Then:  cd /path/to/ns-3.45 && ./ns3 configure --enable-examples --enable-tests && ./ns3 build
set -euo pipefail
NS3=${1:?usage: install.sh <ns-3 directory> [--link]}
MODE=${2:-copy}
HERE=$(cd "$(dirname "$0")" && pwd)
[ -x "$NS3/ns3" ] || { echo "$NS3 does not look like an ns-3 tree (no ./ns3)"; exit 1; }
STAMP=$(date +%Y%m%d_%H%M%S)

put() {
  local src=$1 dst=$2 mode=${3:-$MODE}
  if [ -e "$dst" ] && [ ! -L "$dst" ]; then mv "$dst" "$dst.orig.$STAMP"; fi
  rm -f "$dst"
  if [ "$mode" = "--link" ]; then ln -s "$src" "$dst"; else cp -r "$src" "$dst"; fi
}

put "$HERE/lorawan" "$NS3/src/lorawan"
for d in "$HERE"/scratch/*/; do put "${d%/}" "$NS3/scratch/$(basename "$d")"; done
put "$HERE/scratch/run-all.sh" "$NS3/scratch/run-all.sh"
for f in "$HERE"/scripts/*; do put "$f" "$NS3/$(basename "$f")"; done
put "$(cd "$HERE/.." && pwd)/lora_analysis" "$NS3/lora_analysis" --link
echo "installed into $NS3 ($MODE)"
echo "next: cd $NS3 && ./ns3 configure --enable-examples --enable-tests && ./ns3 build"
