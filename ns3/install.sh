#!/usr/bin/env bash
# Kept for the old command line; the installer is ../install.sh (both simulators, version checks,
# backups outside src/ and scratch/). This is the same as:
#   bash install.sh --ns3 /path/to/ns-3.45 [--link]
set -euo pipefail
NS3=${1:?usage: ns3/install.sh <ns-3 directory> [--link]}
exec bash "$(cd "$(dirname "$0")/.." && pwd)/install.sh" --ns3 "$NS3" ${2:+"$2"}
