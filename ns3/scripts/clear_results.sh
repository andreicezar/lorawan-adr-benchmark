#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Clearing results in: $SCRIPT_DIR"

rm -rf "$SCRIPT_DIR/results"/run_*
rm -rf "$SCRIPT_DIR/plots"/run_*
rm -f  "$SCRIPT_DIR/adropt_results.csv"

echo "Done."
