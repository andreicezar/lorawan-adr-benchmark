#!/usr/bin/env bash
# Install the ns-3 and FLoRa parts of this repository into simulator trees you already have, after
# checking that their versions are ones our code is built for. Give the tree of each simulator you want
# it in; a simulator you do not name is left alone.
#
#   bash install.sh --ns3 ~/ns-3.45                           # ns-3 only
#   bash install.sh --flora ~/workspace/flora                 # FLoRa only (INET 4.4 next to it)
#   bash install.sh --ns3 ~/ns-3.45 --flora ~/workspace/flora # both
#   bash install.sh --flora-reala ~/workspace/flora_reala     # the FLoRa build of the Glasgow runs
#   bash install.sh --check --ns3 ... --flora ...             # versions and plan only, nothing written
#
# Options
#   --ns3 DIR       an ns-3 tree: the folder with ./ns3 and VERSION
#   --flora DIR     a FLoRa project: the folder with Version, Makefile, src/ and simulations/
#   --flora-reala DIR
#                   the FLoRa build of the Glasgow runs (scenarios/glasgow): a folder of its own, beside
#                   the FLoRa project (e.g. ../flora_reala), created if missing; --build builds it like
#                   FLoRa, against the same INET and OMNeT++
#   --inet DIR      the INET that FLoRa builds against (default: INET_DIR in FLoRa's Makefile, ../inet4.4)
#   --omnetpp DIR   the OMNeT++ installation (default: the one its setenv put in this shell, if any)
#   --check         check the versions and show what would be replaced; write nothing
#   --build         build after installing (ns-3: configure, ./ns3 build; FLoRa: make makefiles, make)
#   --link          ns-3 only: symlink the module and the scenarios instead of copying them
#   --force         install even if a version is not one we support (it may not build)
#   -h, --help      this text
#
# Versions (VERSIONS.md). Our results come from ns-3.45, and from OMNeT++ 6.2.0 + INET 4.4.2 + FLoRa
# (base flora-1.1.0). Accepted: ns-3.45, or the ns-3 the LoRaWAN module declares in
# ns3/lorawan/NS3-VERSION (ns-3.46.1), where it builds too; flora-1.1.0 with INET 4.4.x and OMNeT++ 6.x.
# ns-3 modules: ours (lorawan) uses energy, point-to-point and buildings; our scenarios also use
# config-store and wifi (wifi-utils.h). In a tree configured with only some modules, --build adds them.
#
# What goes where
#   ns3/lorawan/          -> NS3/src/lorawan/ (contrib/lorawan/ if your module is there), replaced
#   ns3/scratch/<s>/      -> NS3/scratch/<s>/, replaced; ns3/scratch/run-all.sh -> NS3/scratch/
#   ns3/scripts/*         -> NS3/
#   lora_analysis/        <- NS3/lora_analysis, a symlink to this repository
#   flora/src/            -> FLORA/src/, replaced: our sources are a complete tree
#   flora/simulations/    -> FLORA/simulations/, file by file; your other files there stay
#   lora_analysis/        <- FLORA/simulations/lora_analysis, a symlink to this repository
#   flora/<files>         -> REALA/ (--flora-reala), replaced: FLoRa's Makefile, Version and project files
#   flora/src/            -> REALA/src/, replaced; then flora/reala/src/ is copied over it (the Glasgow build)
# Nothing is deleted. What is replaced moves to DIR/.lorawan-adr-benchmark/backup/<date>/, outside src/
# and scratch/ (ns-3 would build a copy left there as a second module). DIR/.lorawan-adr-benchmark/
# install.txt records every installation: date, commit, versions found, what moved to the backup.
# To undo one, move the backed-up items back into place.
set -euo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# ------------------------------------------------------------------ what we support
NS3_TESTED=3.45                       # every ns-3 result in this repository
NS3_DECLARED=$(sed -n 's/^release ns-//p' "$REPO/ns3/lorawan/NS3-VERSION" 2>/dev/null | tr -d '\r')
FLORA_BASE=$(tr -d ' \r\n' < "$REPO/flora/Version" 2>/dev/null || true)     # flora-1.1.0
INET_SERIES=4.4  INET_TESTED=4.4.2    # flora-1.1.0 builds against INET 4.4 (its Makefile: ../inet4.4)
OPP_SERIES=6     OPP_TESTED=6.2.0     # INET 4.4 needs OMNeT++ 6
STATE=.lorawan-adr-benchmark          # manifest and backups, inside each tree
SOURCE_MARK=.lorawan-adr-benchmark-source   # in the working trees this repository is made from

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "${BASH_SOURCE[0]}"; }
die() { echo "install.sh: $*" >&2; exit 2; }

NS3= FLORA= REALA= INET= OPP= CHECK=0 BUILD=0 LINK=0 FORCE=0
while [ $# -gt 0 ]; do
  case $1 in
    --ns3|--flora|--flora-reala|--inet|--omnetpp)
      [ $# -ge 2 ] && [ -n "$2" ] || die "$1 needs a folder"
      case $1 in
        --ns3) NS3=$2 ;; --flora) FLORA=$2 ;; --flora-reala) REALA=$2 ;; --inet) INET=$2 ;; --omnetpp) OPP=$2 ;;
      esac
      shift 2 ;;
    --ns3=*) NS3=${1#*=}; shift ;;
    --flora=*) FLORA=${1#*=}; shift ;;
    --flora-reala=*) REALA=${1#*=}; shift ;;
    --inet=*) INET=${1#*=}; shift ;;
    --omnetpp=*) OPP=${1#*=}; shift ;;
    --check) CHECK=1; shift ;;
    --build) BUILD=1; shift ;;
    --link) LINK=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1 (see --help)" ;;
  esac
done
[ -n "$NS3$FLORA$REALA" ] || { usage; echo; die "give --ns3 DIR, --flora DIR, --flora-reala DIR, or several"; }
[ $LINK = 0 ] || [ -n "$NS3" ] || die "--link applies to the ns-3 part only"
[ -f "$REPO/ns3/lorawan/CMakeLists.txt" ] && [ -d "$REPO/flora/src" ] && [ -n "$FLORA_BASE" ] ||
  die "$REPO is not a complete checkout of lorawan-adr-benchmark"
[ -z "$REALA" ] || [ -d "$REPO/flora/reala/src" ] || die "$REPO has no flora/reala/src (the Glasgow sources)"
absdir() { (cd "$1" 2>/dev/null && pwd) || die "no such folder: $1"; }
newdir() {       # a folder that may not exist yet; its parent must
  if [ -d "$1" ]; then absdir "$1"; return; fi
  [ ! -e "$1" ] || die "not a folder: $1"
  local p; p=$(absdir "$(dirname "$1")") || exit 2    # absdir died in its own subshell
  echo "${p%/}/$(basename "$1")"
}
[ -z "$NS3" ] || NS3=$(absdir "$NS3")
[ -z "$FLORA" ] || FLORA=$(absdir "$FLORA")
[ -z "$REALA" ] || REALA=$(newdir "$REALA")
[ -z "$INET" ] || INET=$(absdir "$INET")
[ -z "$OPP" ] || OPP=$(absdir "$OPP")
JOBS=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
STAMP=$(date +%Y%m%d_%H%M%S)_$$       # with the process id: two installations in one second stay apart
BK=$STATE/backup/$STAMP

# ------------------------------------------------------------------ report helpers
FAIL=0 HARD=0
row() { printf '  %-16s %-26s %s\n' "$1" "$2" "$3"; }
ok()  { row "$1" "$2" "OK${3:+, $3}"; }
bad() { row "$1" "$2" "${4:-NOT COMPATIBLE}"; printf '  %-16s %-26s %s\n' "" "" "$3"; FAIL=$((FAIL + 1)); }
in_series() { [ "$1" = "$2" ] || [ "${1#"$2".}" != "$1" ]; }    # in_series 4.4.2 4.4 -> true
repo_rev() { git -C "$REPO" describe --tags --always --dirty 2>/dev/null || echo "not a git checkout"; }
relpath() { python3 -c 'import os, sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$1" "$2"; }

not_source() {   # never install into a tree this repository is made from (sync_from_dev.sh)
  if [ -e "$1/$SOURCE_MARK" ]; then
    bad "target" "$SOURCE_MARK" "a working tree this repository is made from (sync_from_dev.sh); use another tree" REFUSED
    HARD=1; return 1
  fi
}

inside() { case "$1/" in "$2"/*) return 0 ;; esac; return 1; }   # inside A B: A is B or a folder below it

not_repo() {     # nor into this repository itself
  if inside "$1" "$REPO"; then
    bad "target" "this repository" "$1 is inside $REPO; give a folder outside it" REFUSED
    HARD=1; return 1
  fi
}

previous() {     # an earlier installation from this repository, if any
  local m="$1/$STATE/install.txt"
  [ -f "$m" ] || return 0
  row "earlier install" "$(sed -n 's/^== \([0-9-]* [0-9:]*\).*/\1/p' "$m" | tail -1)" \
      "replaced like the rest; its files go to the backup"
}

# ------------------------------------------------------------------ ns-3 checks
module_version() {   # the LoRaWAN module already in the tree
  local d=$1 top
  if [ -L "$d" ]; then echo "symlink to $(readlink "$d")"; return; fi
  if diff -rq "$REPO/ns3/lorawan" "$d" > /dev/null 2>&1; then echo "ours already (identical)"; return; fi
  top=$(git -C "$d" rev-parse --show-toplevel 2>/dev/null || true)
  if [ -n "$top" ] && [ "$top" = "$(cd "$d" && pwd -P)" ]; then
    echo "$(git -C "$d" describe --tags --always 2>/dev/null)$([ -z "$(git -C "$d" status --porcelain 2>/dev/null | head -1)" ] || echo ' + changes')"
  elif [ -f "$d/NS3-VERSION" ]; then
    echo "for $(sed 's/^release //' "$d/NS3-VERSION" | tr -d '\r')"
  else
    echo "unknown version"
  fi
}

NS3_NEEDS="lorawan config-store wifi"   # our module; config-store and wifi (wifi-utils.h) for our scenarios
NS3_CONF=()                             # ./ns3 configure options --build adds to a configured tree
ns3_modules() {  # T: a tree configured with only some modules must also build ours and what they use
  local c=$1/cmake-cache/CMakeCache.txt en dis m add="" keep="" drop="" what
  NS3_CONF=()
  for m in "$1/.ns3rc" "$HOME/.ns3rc" /etc/.ns3rc; do
    [ ! -f "$m" ] || row ".ns3rc" "$m" "ns-3 reads it: if it limits the modules, include ${NS3_NEEDS// /, }"
  done
  [ -f "$c" ] || return 0
  en=$(sed -n 's/^NS3_ENABLED_MODULES:STRING=//p' "$c" | tr -d '\r')
  dis=$(sed -n 's/^NS3_DISABLED_MODULES:STRING=//p' "$c" | tr -d '\r')
  [ -n "$en$dis" ] || return 0
  if [ -n "$en" ]; then
    for m in $NS3_NEEDS; do case ";$en;" in *";$m;"*) ;; *) add="$add;$m" ;; esac; done
    [ -z "$add" ] || NS3_CONF+=("--enable-modules=$en$add")
  fi
  for m in ${dis//;/ }; do
    case " $NS3_NEEDS " in *" $m "*) drop="$drop;$m" ;; *) keep="$keep;$m" ;; esac
  done
  [ -z "$drop" ] || NS3_CONF+=("--disable-modules=${keep#;}")
  what="${en:+only $en}${dis:+${en:+, }not $dis}"
  if [ ${#NS3_CONF[@]} = 0 ]; then
    ok "ns-3 modules" "$what" "they include ${NS3_NEEDS// /, }"
  else
    row "ns-3 modules" "$what" "ours need ${NS3_NEEDS// /, }: --build configures again with ${NS3_CONF[*]}"
  fi
}
ns3_configure() {  # T: the configure command --build runs, as text
  local a s="./ns3 configure"
  if [ ! -f "$1/cmake-cache/CMakeCache.txt" ]; then echo "$s --enable-examples --enable-tests"; return; fi
  for a in ${NS3_CONF[@]+"${NS3_CONF[@]}"}; do s="$s ${a%%=*}='${a#*=}'"; done
  echo "$s"
}

NS3_MOD=src/lorawan
check_ns3() {
  local T=$1 v here=""
  echo "ns-3: $T"
  if [ ! -f "$T/VERSION" ] || [ ! -e "$T/ns3" ]; then
    bad "ns-3 tree" "-" "no ./ns3 or VERSION here: give the ns-3 root folder"; return
  fi
  not_source "$T" || return 0
  v=$(tr -d ' \r\n' < "$T/VERSION")
  if [ "$v" = "$NS3_TESTED" ]; then
    ok "ns-3" "$v" "every ns-3 result in this repository comes from it"
  elif [ -n "$NS3_DECLARED" ] && [ "$v" = "$NS3_DECLARED" ]; then
    ok "ns-3" "$v" "the version the LoRaWAN module declares; our results come from $NS3_TESTED"
  else
    bad "ns-3" "$v" "needs ns-$NS3_TESTED (our results) or ns-$NS3_DECLARED: https://www.nsnam.org/releases/ or git checkout ns-$NS3_TESTED"
  fi
  [ -e "$T/src/lorawan" ] || [ -L "$T/src/lorawan" ] && here="src/lorawan"
  if [ -e "$T/contrib/lorawan" ] || [ -L "$T/contrib/lorawan" ]; then
    if [ -n "$here" ]; then
      bad "LoRaWAN module" "src/ and contrib/" "two lorawan modules: ns-3 cannot build both; keep one"; return
    fi
    here="contrib/lorawan"
  fi
  if [ -n "$here" ]; then
    NS3_MOD=$here
    row "LoRaWAN module" "$here" "$(module_version "$T/$here"): replaced by ours"
  else
    row "LoRaWAN module" "none" "ours goes to src/lorawan"
  fi
  ns3_modules "$T"
  previous "$T"
}

# ------------------------------------------------------------------ FLoRa checks
inet_dir() {      # --inet, else INET_DIR from FLoRa's Makefile (ours in a new folder), relative to the folder
  local T=$1 mk=$1/Makefile d
  if [ -n "$INET" ]; then echo "$INET"; return; fi
  [ -f "$mk" ] || mk=$REPO/flora/Makefile
  d=$(sed -n 's/^[[:space:]]*INET_DIR[[:space:]]*[:?]\{0,1\}=[[:space:]]*//p' "$mk" | head -1 | tr -d '\r')
  d=${d//\$(INET_ROOT)/${INET_ROOT:-}}
  d=${d//\$\{INET_ROOT\}/${INET_ROOT:-}}
  [ -n "$d" ] || return 0
  case $d in /*) ;; *) d=$T/$d ;; esac
  # a folder not created yet: resolve its "../" by name, since cd and test -d cannot pass through it
  [ -d "$T" ] || d=$(python3 -c 'import os, sys; print(os.path.normpath(sys.argv[1]))' "$d")
  echo "$d"
}
inet_version() {  # 4.4.2 from Version (inet-4.4.2-71a6bfe0ae), else 4.4 from INET_VERSION 0x0404
  local v
  v=$(sed -n '1s/^inet-\([0-9][0-9.]*[0-9]\).*/\1/p' "$1/Version" 2>/dev/null)
  [ -n "$v" ] || v=$(cat "$1/src/inet/common/INETDefs.h" "$1/src/inet/common/Version.h" 2>/dev/null |
                     sed -n 's/^#define INET_VERSION[[:space:]]*0x0\([0-9]\)0\([0-9]\).*/\1.\2/p' | head -1)
  echo "$v"
}
inet_built() {    # libINET (release or debug) next to INET's sources
  local f
  for f in "$1"/src/libINET*.so "$1"/src/libINET*.dylib "$1"/src/libINET*.dll; do
    [ ! -e "$f" ] || return 0
  done
  return 1
}
opp_root() {      # --omnetpp, else what setenv set in this shell, else opp_run on the PATH
  local r
  if [ -n "$OPP" ]; then echo "$OPP"; return; fi
  if [ -n "${__omnetpp_root_dir:-}" ]; then echo "$__omnetpp_root_dir"; return; fi
  r=$(command -v opp_run 2>/dev/null) || return 0
  (cd "$(dirname "$r")/.." && pwd)
}

FLORA_INET= FLORA_OPP=
check_flora() {
  local T=$1 v
  echo "FLoRa: $T"
  if [ ! -f "$T/Version" ] || [ ! -f "$T/Makefile" ] || [ ! -d "$T/src" ]; then
    bad "FLoRa project" "-" "no Version, Makefile or src/ here: give the FLoRa project folder"; return
  fi
  not_source "$T" || return 0
  not_repo "$T" || return 0
  v=$(tr -d ' \r\n' < "$T/Version")
  if [ "$v" = "$FLORA_BASE" ]; then
    ok "FLoRa" "$v" "the base of our sources"
  else
    bad "FLoRa" "$v" "our sources are a complete $FLORA_BASE tree; get it: git clone -b v${FLORA_BASE#flora-} https://github.com/florasim/flora"
  fi
  check_inet_opp "$T"
  previous "$T"
}

check_inet_opp() {   # T: the INET and OMNeT++ a FLoRa folder builds against; sets FLORA_INET and FLORA_OPP
  local T=$1 v d
  d=$(inet_dir "$T")
  if [ -z "$d" ] || [ ! -d "$d" ]; then
    bad "INET" "not found" "expected at ${d:-INET_DIR of $T/Makefile}; give --inet DIR (INET $INET_TESTED)"
  else
    FLORA_INET=$(cd "$d" && pwd)
    v=$(inet_version "$FLORA_INET")
    if [ -z "$v" ]; then
      bad "INET" "unknown version" "no Version file in $FLORA_INET"
    elif in_series "$v" "$INET_SERIES"; then
      ok "INET" "$v" "tested: $INET_TESTED ($FLORA_INET)"
      if [ $BUILD = 1 ] && ! inet_built "$FLORA_INET"; then
        bad "INET library" "-" "build INET first: cd $FLORA_INET && make makefiles && make MODE=release" "NOT BUILT"
      fi
    else
      bad "INET" "$v" "$FLORA_BASE builds against INET $INET_SERIES.x ($INET_TESTED tested): https://github.com/inet-framework/inet/releases"
    fi
  fi
  d=$(opp_root)
  v=$( [ -z "$d" ] || sed -n '1s/^omnetpp-\([0-9][0-9.]*[0-9]\).*/\1/p' "$d/Version" 2>/dev/null )
  if [ -z "$d" ] || [ -z "$v" ]; then
    if [ $BUILD = 1 ]; then
      bad "OMNeT++" "not found" "needed to build: give --omnetpp DIR or source its setenv first"
    else
      row "OMNeT++" "not found" "not checked: give --omnetpp DIR (OMNeT++ $OPP_SERIES.x, $OPP_TESTED tested)"
    fi
  elif in_series "$v" "$OPP_SERIES"; then
    FLORA_OPP=$d
    ok "OMNeT++" "$v" "tested: $OPP_TESTED ($d)"
  else
    bad "OMNeT++" "$v" "INET $INET_SERIES needs OMNeT++ $OPP_SERIES.x ($OPP_TESTED tested): https://omnetpp.org/download/"
  fi
}

check_reala() {      # T: the folder of the Glasgow build (--flora-reala)
  local T=$1 n
  echo "FLoRa, the Glasgow build: $T"
  not_source "$T" || return 0
  not_repo "$T" || return 0
  if [ -n "$FLORA" ] && { inside "$T" "$FLORA" || inside "$FLORA" "$T"; }; then
    bad "target" "nested with --flora" "a folder of its own, beside the FLoRa project: e.g. ${FLORA%/*}/flora_reala" REFUSED
    HARD=1; return 0
  fi
  if [ -d "$T" ]; then
    row "folder" "exists" "FLoRa's project files and src/ there are replaced"
  else
    row "folder" "new" "created"
  fi
  n=$(find "$REPO/flora/reala/src" -type f | wc -l | tr -d ' ')
  row "sources" "$FLORA_BASE + Glasgow" "our flora/src with the $n files of flora/reala/src copied over it"
  if [ -n "$FLORA" ]; then
    row "INET, OMNeT++" "those of --flora" "${FLORA_INET:-INET not found}, ${FLORA_OPP:-OMNeT++ not checked}"
  else
    check_inet_opp "$T"
  fi
  previous "$T"
}

# ------------------------------------------------------------------ installing
DRY=0 PUT=() MOVED=()
move_aside() {    # T REL: move T/REL (file, folder or link) to the backup, same path below it
  local T=$1 rel=$2
  [ -e "$T/$rel" ] || [ -L "$T/$rel" ] || return 0
  MOVED+=("$rel")
  [ $DRY = 0 ] || return 0
  # never onto an existing path: mv would put it inside, and through a link inside another folder
  [ ! -e "$T/$BK/$rel" ] && [ ! -L "$T/$BK/$rel" ] || die "already in the backup: $T/$BK/$rel"
  mkdir -p "$(dirname "$T/$BK/$rel")"
  mv "$T/$rel" "$T/$BK/$rel"
}
put() {           # SRC T REL [copy|link]: put SRC at T/REL, after moving what is there to the backup
  local src=$1 T=$2 rel=$3 how=${4:-copy} was=add
  if [ -e "$T/$rel" ] || [ -L "$T/$rel" ]; then was=replace; fi
  move_aside "$T" "$rel"
  PUT+=("$rel")
  if [ $DRY = 1 ]; then
    printf '    %-8s %s%s\n' "$was" "$rel" "$([ "$how" = copy ] || echo " (symlink to $src)")"; return 0
  fi
  mkdir -p "$(dirname "$T/$rel")"
  if [ "$how" = link ]; then ln -s "$src" "$T/$rel"; else cp -R "$src" "$T/$rel"; fi
}
record() {        # T TEXT: append this installation to T/.lorawan-adr-benchmark/install.txt
  local T=$1 what=$2 i
  [ $DRY = 0 ] || return 0
  mkdir -p "$T/$STATE"
  {
    echo "== $(date '+%Y-%m-%d %H:%M:%S')  $what"
    echo "from:     $REPO ($(repo_rev))"
    echo "mode:     $([ $LINK = 1 ] && echo symlinks || echo copies)$([ $FORCE = 0 ] || echo ', --force')"
    echo "put:      ${#PUT[@]} items"
    for i in ${PUT[@]+"${PUT[@]}"}; do echo "          $i"; done
    if [ ${#MOVED[@]} -gt 0 ]; then
      echo "backup:   $BK (${#MOVED[@]} items, what was there before)"
    else
      echo "backup:   none (nothing was replaced)"
    fi
    echo
  } >> "$T/$STATE/install.txt"
}

install_ns3() {
  local T=$1 how=copy p
  [ $LINK = 0 ] || how=link
  PUT=() MOVED=()
  put "$REPO/ns3/lorawan" "$T" "$NS3_MOD" "$how"
  for p in "$REPO"/ns3/scratch/*/; do p=${p%/}; put "$p" "$T" "scratch/${p##*/}" "$how"; done
  for p in "$REPO"/ns3/scratch/*.sh; do [ -e "$p" ] && put "$p" "$T" "scratch/${p##*/}" "$how"; done
  for p in "$REPO"/ns3/scripts/*; do [ -e "$p" ] && put "$p" "$T" "${p##*/}" "$how"; done
  put "$REPO/lora_analysis" "$T" lora_analysis link
  record "$T" "ns-3 $(tr -d ' \r\n' < "$T/VERSION"), module in $NS3_MOD"
}

install_flora() {
  local T=$1 f n_add=0 n_rep=0 n_same=0
  PUT=() MOVED=()
  put "$REPO/flora/src" "$T" src copy
  while IFS= read -r -d '' f; do
    f=${f#./}
    [ "$f" != lora_analysis ] || continue
    if [ -f "$T/simulations/$f" ] && [ ! -L "$T/simulations/$f" ] &&
       cmp -s "$REPO/flora/simulations/$f" "$T/simulations/$f"; then
      n_same=$((n_same + 1)); continue
    fi
    if [ -e "$T/simulations/$f" ] || [ -L "$T/simulations/$f" ]; then
      n_rep=$((n_rep + 1)); move_aside "$T" "simulations/$f"
    else
      n_add=$((n_add + 1))
    fi
    PUT+=("simulations/$f")
    [ $DRY = 0 ] || continue
    mkdir -p "$(dirname "$T/simulations/$f")"
    cp -P "$REPO/flora/simulations/$f" "$T/simulations/$f"
  done < <(cd "$REPO/flora/simulations" && find . \( -type f -o -type l \) -print0)
  [ $DRY = 0 ] || printf '    %-8s simulations/: %d files added, %d replaced, %d already identical\n' \
                         files $n_add $n_rep $n_same
  put "$REPO/lora_analysis" "$T" simulations/lora_analysis link
  record "$T" "$(tr -d ' \r\n' < "$T/Version"), INET ${FLORA_INET:-?}, OMNeT++ ${FLORA_OPP:-not checked}"
}

install_reala() {    # T: FLoRa's project files and our sources, with the Glasgow ones copied over them
  local T=$1 f n
  PUT=() MOVED=()
  while IFS= read -r -d '' f; do
    put "$f" "$T" "${f##*/}" copy
  done < <(find "$REPO/flora" -mindepth 1 -maxdepth 1 -type f -print0 | sort -z)
  put "$REPO/flora/src" "$T" src copy
  # flora/reala/src holds only the sources of the Glasgow runs that differ from flora/src
  n=$(find "$REPO/flora/reala/src" -type f | wc -l | tr -d ' ')
  PUT+=("src/ <- flora/reala/src/ ($n files copied over it)")
  if [ $DRY = 1 ]; then
    printf '    %-8s src/: the %d files of flora/reala/src/ copied over it\n' overlay "$n"
  else
    cp -R "$REPO/flora/reala/src/." "$T/src/"
  fi
  record "$T" "the Glasgow build ($FLORA_BASE + flora/reala), INET ${FLORA_INET:-?}, OMNeT++ ${FLORA_OPP:-not checked}"
}

summary() {       # T: one line on what an installation did
  printf '  %s: %d items installed' "$1" ${#PUT[@]}
  if [ ${#MOVED[@]} -gt 0 ]; then printf ', %d moved to %s\n' ${#MOVED[@]} "$1/$BK"; else echo; fi
}

# ------------------------------------------------------------------ building
build_ns3() {
  local T=$1
  echo "== building ns-3 in $T: $(ns3_configure "$T") && ./ns3 build"
  if [ -f "$T/cmake-cache/CMakeCache.txt" ]; then
    # configured before: configure again (only then is a new module found); ./ns3 configure keeps every
    # cached option it is not given, so this adds only the modules ours need, if any
    (cd "$T" && ./ns3 configure ${NS3_CONF[@]+"${NS3_CONF[@]}"} && ./ns3 build)
  else
    (cd "$T" && ./ns3 configure --enable-examples --enable-tests && ./ns3 build)
  fi
}
build_flora() {
  local T=$1 rel
  echo "== building FLoRa in $T"
  rel=$(relpath "$FLORA_INET" "$T")
  (
    if ! command -v opp_makemake > /dev/null 2>&1; then
      set +u
      # shellcheck disable=SC1091
      source "$FLORA_OPP/setenv" -q || exit 1
      set -u
    fi
    cd "$T" && make makefiles INET_DIR="$rel" && make MODE=release -j"$JOBS"
  )
}

# ------------------------------------------------------------------ main
echo "lorawan-adr-benchmark $(repo_rev), $([ $CHECK = 1 ] && echo 'check only' || echo install)"
[ -z "$NS3" ] || check_ns3 "$NS3"
[ -z "$FLORA" ] || check_flora "$FLORA"
[ -z "$REALA" ] || check_reala "$REALA"

if [ $FAIL -gt 0 ]; then
  if [ $CHECK = 1 ]; then echo "$FAIL problem(s)."; exit 1; fi
  if [ $HARD = 1 ] || [ $FORCE = 0 ]; then
    echo "$FAIL problem(s): nothing installed.$([ $HARD = 1 ] || echo ' --force installs anyway (unsupported).')"
    exit 1
  fi
  echo "--force: installing despite $FAIL problem(s); the result may not build."
fi

if [ $CHECK = 1 ]; then
  DRY=1
  if [ -n "$NS3" ]; then echo "would install into $NS3:"; install_ns3 "$NS3"; fi
  if [ -n "$FLORA" ]; then echo "would install into $FLORA:"; install_flora "$FLORA"; fi
  if [ -n "$REALA" ]; then echo "would install the Glasgow build into $REALA:"; install_reala "$REALA"; fi
  echo "check only: nothing written (replaced items would move to DIR/$STATE/backup/<date>/)"
  exit 0
fi

echo "installing:"
if [ -n "$NS3" ]; then install_ns3 "$NS3"; summary "$NS3"; fi
if [ -n "$FLORA" ]; then install_flora "$FLORA"; summary "$FLORA"; fi
if [ -n "$REALA" ]; then install_reala "$REALA"; summary "$REALA"; fi

if [ $BUILD = 1 ]; then
  [ -z "$NS3" ] || build_ns3 "$NS3"
  [ -z "$FLORA" ] || build_flora "$FLORA"
  [ -z "$REALA" ] || build_flora "$REALA"
  echo "built."
else
  echo "next:"
  [ -z "$NS3" ] || echo "  cd $NS3 && $(ns3_configure "$NS3") && ./ns3 build"
  for T in ${FLORA:+"$FLORA"} ${REALA:+"$REALA"}; do
    echo "  source ${FLORA_OPP:-/path/to/omnetpp-$OPP_TESTED}/setenv && cd $T && make makefiles INET_DIR=$(relpath "${FLORA_INET:-$T/../inet4.4}" "$T") && make MODE=release -j$JOBS"
  done
fi
[ -z "$REALA" ] || echo "the Glasgow runs (flora/simulations/ruleaza_citoni.sh) take this build from FLORA_SRC: $REALA/src"
echo "the campaign runners and analyzers assume the ~/dev layout of the authors: README.md, Paths."
