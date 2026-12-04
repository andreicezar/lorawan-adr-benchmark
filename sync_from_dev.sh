#!/usr/bin/env bash
# Refresh this repository from the working tree in ~/dev.
# Copies source code and scripts only: no results, no build outputs, no generated files; the one exception is
# the exported per-run data of article 2 (data/articol_2).
# Review with `git status` / `git diff --stat` afterwards and commit what you want to keep.
#
#   bash sync_from_dev.sh                 # DEV defaults to ~/dev
#   DEV=/path/to/dev bash sync_from_dev.sh
#
# Since 2026-10-14 ~/dev has one folder per kind (see its README.md): documente/, scripturi/, rezultate/,
# articol_1/, articol_2/ and the simulators ns3/ and omnet/, which stayed in place. Their former result
# folders are links into ~/dev/rezultate/; this script never follows them.
#
# What goes where (repo  <-  working tree):
#   lora_analysis/              <- $DEV/scripturi/lora_analysis           the analysis package (single source)
#   istoric/                    <- $DEV/scripturi/istoric                 historical analyzers and runners, unchanged
#   ns3/lorawan/                <- $DEV/ns3/ns-3-dev/src/lorawan          complete ns-3 LoRaWAN module
#   ns3/scratch/<scenario>/     <- $DEV/ns3/ns-3-dev/scratch/<scenario>   our scenarios and their runners
#   ns3/scripts/                <- $DEV/ns3/ns-3-dev/{fastrun-*.sh,clear_results.sh}
#   flora/                      <- $DEV/omnet/flora                       OMNeT++ project files
#   flora/src/                  <- $DEV/omnet/flora_fec128/src            FLoRa sources, with the FEC window fix
#   flora/simulations/          <- $DEV/omnet/flora/simulations           ini/ned/xml and runners (the reduced-cell
#                                                                         runners ruleaza_redus*.sh included);
#                                                                         lora_analysis is a link to the package,
#                                                                         as in $DEV
#   flora/fec128/               <- $DEV/omnet/flora_fec128                runner and checks for the fixed build
#   flora/reala/src/            <- $DEV/omnet/flora_reala/src             the build of the Citoni (Glasgow) runs:
#                                                                         only its files that differ from
#                                                                         flora_fec128/src, so flora/src with
#                                                                         these copied over it is that tree
#   flora/reala/README.txt      <- $DEV/omnet/flora_reala/README.txt
#   tools/                      <- $DEV/scripturi/tools                   campaign runners, analyzers, history
#   tools/ned_topology/         <- $DEV/scripturi/ned_topology            topologies and .ini generators
#   tools/data/                 <- $DEV/articol_2/{date_ue,date_n100,date_fec128,date_plasa}.py  result loaders
#                                                                         shared by the analyzers, with the two
#                                                                         overlays the article applies
#   data/articol_2/             <- $DEV/articol_2/trimitere/date          per-run data behind article 2 (CSV,
#                                                                         README, SHA256SUMS), written by
#                                                                         tools/articol_2/exporta_date.py
#   tools/downlink_starvation/  <- $DEV/scripturi/downlink_starvation     reproduction of the downlink difference
#   docs/                       <- $DEV/documente/ADROPT_{REPLICATION_HANDOFF,HISTORY,CHANGELOG}.md
set -euo pipefail
DEV=${DEV:-$HOME/dev}
REPO=$(cd "$(dirname "$0")" && pwd)
SCR=$DEV/scripturi
NS3=$DEV/ns3/ns-3-dev
OMN=$DEV/omnet

RSYNC=(rsync -a --delete --prune-empty-dirs)
JUNK=(--exclude=__pycache__/ --exclude='*.pyc' --exclude='*:Zone.Identifier' --exclude='*.bak*'
      --exclude='*.orig' --exclude='*.rej' --exclude='*~')
CODE=(--include='*/' --include='*.cc' --include='*.h' --include='*.ned' --include='*.msg'
      --include='*.ini' --include='*.inc' --include='*.lista' --include='*.xml' --include='*.sh'
      --include='*.py' --include='*.ps1' --include='*.md' --include='CMakeLists.txt'
      --include='requirements*.txt' --exclude='*')

# code SRC DST [rsync filters]: copy only source and script files from SRC into DST
code() {
  local src=$1 dst=$2; shift 2
  mkdir -p "$dst"
  "${RSYNC[@]}" "${JUNK[@]}" "$@" "${CODE[@]}" "$src/" "$dst/"
}

# top-level files of a directory that match the given patterns (no subdirectories, no links)
top() {
  local src=$1 dst=$2; shift 2
  mkdir -p "$dst"
  local inc=()
  for p in "$@"; do inc+=(--include="$p"); done
  rsync -a "${JUNK[@]}" "${inc[@]}" --exclude='*' "$src/" "$dst/"
}

# ---------------------------------------------------------------- ns-3
mkdir -p "$REPO/ns3/lorawan"
"${RSYNC[@]}" "${JUNK[@]}" --exclude=.git/ --exclude=build/ "$NS3/src/lorawan/" "$REPO/ns3/lorawan/"
# reale/ is the real Glasgow deployment (Citoni 2022); its topologies (reale/citoni/*.csv) are written by
# tools/ned_topology/gen_citoni.py and, like every generated file, stay out
for s in adropt adropt-smoke adropt_compare adr-example adr-ttn base capture_1gw_2eds \
         collisions_1gw_2eds collisions_1gw_2eds_single_channel common reale; do
  code "$NS3/scratch/$s" "$REPO/ns3/scratch/$s"
done
top "$NS3/scratch" "$REPO/ns3/scratch" 'run-all.sh'
top "$NS3" "$REPO/ns3/scripts" 'fastrun-*.sh' 'clear_results.sh'
# check_der.py moved to istoric/ (2026-10-13); top() keeps files it no longer copies
rm -f "$REPO/ns3/scripts/check_der.py"

# ---------------------------------------------------------------- analysis package (ns-3 links to it)
code "$SCR/lora_analysis" "$REPO/lora_analysis"
code "$SCR/istoric" "$REPO/istoric"
rm -rf "$REPO/ns3/lora_analysis"          # its former place, inside the ns-3 tree (until 2026-10-13)

# ---------------------------------------------------------------- FLoRa
top "$OMN/flora" "$REPO/flora" '.cproject' '.gitignore' '.nedfolders' '.oppbuildspec' '.oppfeaturestate' \
    '.project' 'LICENSE.md' 'Makefile' 'README.md' 'Version'
# the fixed source tree; generated message classes (*_m.cc/h), the generated src/Makefile,
# the built library/binary and backups stay out
code "$OMN/flora_fec128/src" "$REPO/flora/src" --exclude='*_m.cc' --exclude='*_m.h' --include='run_flora'
# simulations: only the configuration, topologies and runners; the result folders (links into
# ~/dev/rezultate/) are not copied
SIM=$OMN/flora/simulations
top "$SIM" "$REPO/flora/simulations" '*.ini' '*.ned' '*.xml' '*.sh' '*.py' 'run'
code "$SIM/examples" "$REPO/flora/simulations/examples"
# the reduced-cell runners left redus/ on 2026-10-14 (redus/ is now a link to the results) and are copied
# above as ruleaza_redus*.sh; the inverse control that sat in redus/verificare_putere/ is in istoric/
rm -rf "$REPO/flora/simulations/redus"
# the FLoRa analyzer moved into lora_analysis (2026-10-14: python3 -m lora_analysis <analysis> --sim flora);
# paper_plots.py went to istoric/, and top() keeps files it no longer copies
rm -rf "$REPO/flora/simulations/flora_analysis"
rm -f "$REPO/flora/simulations/paper_plots.py"
ln -sfn ../../lora_analysis "$REPO/flora/simulations/lora_analysis"
top "$OMN/flora_fec128" "$REPO/flora/fec128" 'ruleaza.sh' 'fec128.py' 'verifica_repetabilitate.sh' \
    'stare.sh' 'viteza.sh' 'README.txt'
# the Citoni (Glasgow) runs use their own build, ~/dev/omnet/flora_reala/src (2026-10-17): flora_fec128/src of that
# day plus the traffic groups (SimpleLoRaApp) and the correlated shadowing (LoRaLogNormalShadowing), without the
# opt-in MAC / application options flora_fec128 got on 2026-11-17 for Garlisi. Only its sources that differ
# from flora_fec128/src are copied; flora/src with flora/reala/src copied over it is the tree those runs used.
REALA=$OMN/flora_reala/src
srcs() { (cd "$1" && find . -type f \( -name '*.cc' -o -name '*.h' -o -name '*.ned' -o -name '*.msg' \) \
          ! -name '*_m.cc' ! -name '*_m.h' | sed 's#^\./##' | LC_ALL=C sort); }
rm -rf "$REPO/flora/reala/src"
mkdir -p "$REPO/flora/reala/src"
srcs "$REALA" | while IFS= read -r f; do
  cmp -s "$REALA/$f" "$OMN/flora_fec128/src/$f" || printf '%s\n' "$f"
done | rsync -a --files-from=- "$REALA/" "$REPO/flora/reala/src/"
# a source that only flora_fec128 has would stay in the overlaid tree, which would then not be flora_reala's
only_fec128=$(LC_ALL=C comm -13 <(srcs "$REALA") <(srcs "$OMN/flora_fec128/src"))
[ -z "$only_fec128" ] || printf 'WARNING: only in flora_fec128/src, so flora/src + flora/reala/src is not the Citoni tree:\n%s\n' \
                                "$only_fec128" >&2
top "$OMN/flora_reala" "$REPO/flora/reala" 'README.txt'

# ---------------------------------------------------------------- analysis and generators
# article, abstract and report builders (and their figure layouts) are not part of this repository;
# rsync keeps excluded files on the receiving side, so stale copies are removed explicitly
SKIP_TOOLS=(audit_article1_reviewers.py audit_article_figs.py fix_bibliography.py paper1_numbers.py
            ref_report.py compact_panels.py compose_analyzer_figs.py)
SKIP_TOPO=(article_figures.py explainer_figures.py)
skip() { local f; for f in "$@"; do printf -- '--exclude=%s\n' "$f"; done; }
mapfile -t EX_TOOLS < <(skip "${SKIP_TOOLS[@]}")
mapfile -t EX_TOPO < <(skip "${SKIP_TOPO[@]}")
# the article-3 scripts stay private (user, 2026-12-01): never copied, and removed if present;
# so does the figure map (harta_figuri, 2026-12-03), which runs the article figure builders
code "$SCR/tools" "$REPO/tools" --filter='P ned_topology/' --filter='P data/' --filter='P downlink_starvation/' \
     --exclude='articol_3/' --exclude='harta_figuri/' "${EX_TOOLS[@]}"
rm -rf "$REPO/tools/articol_3" "$REPO/tools/harta_figuri"
code "$SCR/ned_topology" "$REPO/tools/ned_topology" --exclude='*_plots*/' "${EX_TOPO[@]}" \
     --include='*.json' --include='*.csv'
for f in "${SKIP_TOOLS[@]}"; do rm -f "$REPO/tools/$f"; done
for f in "${SKIP_TOPO[@]}"; do rm -f "$REPO/tools/ned_topology/$f"; done
top "$DEV/articol_2" "$REPO/tools/data" 'date_ue.py' 'date_n100.py' 'date_fec128.py' 'date_plasa.py'
code "$SCR/downlink_starvation" "$REPO/tools/downlink_starvation"

# ---------------------------------------------------------------- published data of article 2
# the only results in this repository: the per-run tables behind the article's figures and tables
mkdir -p "$REPO/data/articol_2"
rsync -a --delete "${JUNK[@]}" --include='*.csv' --include='README.md' --include='SHA256SUMS' --exclude='*' \
      "$DEV/articol_2/trimitere/date/" "$REPO/data/articol_2/"

# ---------------------------------------------------------------- project documentation
top "$DEV/documente" "$REPO/docs" 'ADROPT_REPLICATION_HANDOFF.md' 'ADROPT_HISTORY.md' 'ADROPT_CHANGELOG.md'

echo "synced from $DEV into $REPO"
echo "review: git -C $REPO status --short | head; git -C $REPO diff --stat | tail -3"
