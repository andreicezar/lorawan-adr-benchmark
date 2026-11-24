#!/usr/bin/env bash
# Cronometrul rularilor (2026-10-15): cat a durat fiecare rulare, ca sa se poata estima rularile viitoare.
#
# Fiecare rulator de simulari il incarca imediat dupa linia `set ...` (inainte sa-si citeasca argumentele):
#   source /home/andrei/dev/scripturi/tools/cronometru.sh
# La iesirea rulatorului (normala, cu eroare sau la Ctrl-C) scrie durata totala:
#   - in iesirea rulatorului (deci si in jurnalul lui): "[cronometru] <script>: 1h 02m 03s (cod 0)";
#   - un rand in ~/dev/rezultate/durate_rulari.tsv (CRON_TSV schimba fisierul) si, daca rulatorul a pus
#     CRON_DIR=<folderul rezultatelor>, inca unul in <CRON_DIR>/durate.tsv, langa rezultate.
# Rularile cu DRY_RUN=1 nu se trec in tabele.
#
# In rulator, optional:
#   CRON_DIR=$OUT                       folderul rezultatelor (oricand inainte de iesire)
#   cron_pas <eticheta> <comanda...>    ruleaza comanda, ii scrie durata ca pas si intoarce codul ei
#   parallel --joblog "$(cron_joblog <eticheta>)" ...
#                                       durata fiecarei simulari (coloana JobRuntime, in secunde), adaugata
#                                       la <CRON_DIR>/joblog_<eticheta>.tsv (fara CRON_DIR: langa tabel)
#   cron_la_iesire '<comanda>'          curatenia de la iesire (fisiere temporare), in locul unui
#                                       `trap ... EXIT`, care ar inlocui cronometrul
# Un EXIT trap pus de rulator inainte de `source` se pastreaza (ruleaza dupa cronometru). Cronometrul pune si
# trap-uri pe HUP / INT / TERM (iesire cu 129 / 130 / 143, ca fara ele); simularile pornite de rulator
# primesc semnalele ca inainte.
#
# Coloanele tabelului: inceput, sfarsit, secunde, durata, tip (script / pas), script (cale fata de ~/dev),
# eticheta, cod, gazda, nproc, jobs (variabila JOBS a rulatorului, daca o are), folder, argumente.
#
# Raportul (fara source): bash ~/dev/scripturi/tools/cronometru.sh raport [text] [numar]
#   ultimele <numar> randuri (implicit 30) care contin <text>

CRON_TSV=${CRON_TSV:-/home/andrei/dev/rezultate/durate_rulari.tsv}
__CRON_ANTET=$'inceput\tsfarsit\tsecunde\tdurata\ttip\tscript\teticheta\tcod\tgazda\tnproc\tjobs\tfolder\targumente'

__cron_acum() { date +%s.%N; }
__cron_iso() { date -d "@${1%.*}" '+%Y-%m-%d %H:%M:%S'; }
__cron_sec() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.1f", b - a }'; }
__cron_durata() {  # secunde -> "1h 02m 03s" / "2m 05s" / "4.2s"
  local s=${1%.*}
  if (( s >= 3600 )); then printf '%dh %02dm %02ds' $((s / 3600)) $((s % 3600 / 60)) $((s % 60))
  elif (( s >= 60 )); then printf '%dm %02ds' $((s / 60)) $((s % 60))
  else printf '%ss' "$1"; fi
}
__cron_rand() {  # <tip> <eticheta> <inceput> <sfarsit> <cod>
  [[ ${DRY_RUN:-0} == 1 ]] && return 0
  local sec linie f
  sec=$(__cron_sec "$3" "$4")
  linie=$(printf '%s\t' "$(__cron_iso "$3")" "$(__cron_iso "$4")" "$sec" "$(__cron_durata "$sec")" "$1" \
    "$__CRON_SCRIPT" "$2" "$5" "$(hostname)" "$(nproc)" "${JOBS:-}" "${CRON_DIR:-}")
  linie+=$__CRON_ARGS
  for f in "$CRON_TSV" ${CRON_DIR:+"$CRON_DIR/durate.tsv"}; do
    mkdir -p "$(dirname "$f")" 2>/dev/null || continue
    { [[ -s $f ]] || printf '%s\n' "$__CRON_ANTET"; printf '%s\n' "$linie"; } >> "$f" 2>/dev/null || true
  done
  return 0
}

cron_pas() {  # <eticheta> <comanda...>: ruleaza comanda, ii scrie durata, intoarce codul ei
  local et=$1 t0 t1 c
  shift
  t0=$(__cron_acum)
  "$@" && c=0 || c=$?
  t1=$(__cron_acum)
  [[ ${DRY_RUN:-0} == 1 ]] || echo "[cronometru] $et: $(__cron_durata "$(__cron_sec "$t0" "$t1")") (cod $c)"
  __cron_rand pas "$et" "$t0" "$t1" "$c"
  return "$c"
}

cron_la_iesire() {  # <comanda>: o ruleaza la iesire, dupa cronometru (in locul unui `trap ... EXIT`)
  __CRON_LA_IESIRE+="${__CRON_LA_IESIRE:+; }$1"
}

cron_joblog() {  # <eticheta>: argumentul pentru parallel --joblog (adaugare, cu antetul pus o data)
  local f=${CRON_DIR:-$(dirname "$CRON_TSV")/joblog}/joblog_$1.tsv
  mkdir -p "$(dirname "$f")" 2>/dev/null || true
  [[ -s $f ]] || printf 'Seq\tHost\tStarttime\tJobRuntime\tSend\tReceive\tExitval\tSignal\tCommand\n' \
    > "$f" 2>/dev/null || true
  printf '+%s' "$f"
}

__cron_semnal() {  # <cod>: la Ctrl-C / kill rulatorul iese cu 128 + semnalul (dupa ce copilul s-a oprit)
  exit "$1"
}

__cron_final() {
  local cod=$? t1
  t1=$(__cron_acum)
  [[ ${DRY_RUN:-0} == 1 ]] || echo "[cronometru] $__CRON_SCRIPT: $(__cron_durata "$(__cron_sec "$__CRON_T0" "$t1")") (cod $cod)"
  __cron_rand script "${CRON_ETICHETA:-}" "$__CRON_T0" "$t1" "$cod"
  if [[ -n ${__CRON_LA_IESIRE:-} ]]; then eval "$__CRON_LA_IESIRE"; fi
  return 0
}

if [[ ${BASH_SOURCE[0]} != "$0" ]]; then
  # incarcat de un rulator: porneste cronometrul si leaga scrierea duratei de iesirea lui
  __CRON_T0=$(__cron_acum)
  __CRON_SCRIPT=$(readlink -f "$0" 2>/dev/null || echo "$0")
  __CRON_SCRIPT=${__CRON_SCRIPT#/home/andrei/dev/}
  __CRON_ARGS=$*
  __CRON_ARGS=${__CRON_ARGS//$'\t'/ }
  __CRON_ARGS=${__CRON_ARGS//$'\n'/ }
  __cron_vechi=$(trap -p EXIT)
  if [[ -n $__cron_vechi ]]; then
    __cron_vechi=${__cron_vechi#trap -- }
    eval "__cron_vechi=${__cron_vechi% EXIT}"
    trap "__cron_final; $__cron_vechi" EXIT
  else
    trap __cron_final EXIT
  fi
  unset __cron_vechi
  # fara ele, la Ctrl-C tabelul ar primi codul ultimei comenzi, nu 130; copiii primesc semnalele normal
  trap '__cron_semnal 129' HUP
  trap '__cron_semnal 130' INT
  trap '__cron_semnal 143' TERM
else
  # rulat direct: raportul
  case ${1:-raport} in
    raport)
      [[ -f $CRON_TSV ]] || { echo "inca nicio rulare cronometrata ($CRON_TSV)"; exit 0; }
      { head -1 "$CRON_TSV"; tail -n +2 "$CRON_TSV" | grep -F -- "${2:-}" | tail -n "${3:-30}"; } \
        | cut -f1,4,5,6,7,8,11,13 \
        | awk -F'\t' -v OFS='\t' '{ for (i = 1; i <= NF; i++) if ($i == "") $i = "-"; print }' \
        | column -t -s $'\t'
      ;;
    *) echo "folosire: bash $0 raport [text] [numar]"; exit 2 ;;
  esac
fi
