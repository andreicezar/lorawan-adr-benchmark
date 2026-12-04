#!/usr/bin/env bash
# Proba completa a documentelor articolului 2, fara sa atinga proiectul: figurile RO/EN, articolul RO/EN, raportul
# UTCN, rezumatul SIITME, nota de derivare si prezentarile RO/EN se construiesc intr-un folder separat (copii ale
# generatoarelor, cu caile de iesire redirectate), apoi verifica.py cauta cifrele vechi / noi.
# Folosire:  bash ~/dev/scripturi/tools/articol_2/proba.sh [FOLDER]     (implicit ~/dev/rezultate/proba_articol_2)
# Dupa o proba reusita, documentele reale le reface utilizatorul (comenzile din documente/ARTICOL_2_HANDOFF.md).
set -uo pipefail
H=$(cd "$(dirname "$0")" && pwd)
T=${1:-/home/andrei/dev/rezultate/proba_articol_2}
case "$T" in *proba*) ;; *) echo "folderul probei trebuie sa contina 'proba' in nume: $T"; exit 1 ;; esac
A=/home/andrei/dev/articol_2
D=/home/andrei/dev/documente
rm -rf "$T"; mkdir -p "$T/figuri" "$T/figuri_en" "$T/gen"
cp "$A"/figuri/*.png "$T/figuri/"; cp "$A"/figuri_en/*.png "$T/figuri_en/"
redir() {  # <sursa> <copie>
  sed -e "s|/home/andrei/dev/articol_2/figuri_en|$T/figuri_en|g" \
      -e "s|/home/andrei/dev/articol_2/figuri|$T/figuri|g" \
      -e "s|/home/andrei/dev/articol_2/Articol2_ADRopt_IEEE_RO.docx|$T/Articol2_RO.docx|" \
      -e "s|/home/andrei/dev/articol_2/Articol2_ADRopt_IEEE_EN.docx|$T/Articol2_EN.docx|" \
      -e "s|/home/andrei/dev/articol_2/I_O_Puiu_Abstract_SIITME2026_EN.docx|$T/Abstract_EN.docx|" \
      -e "s|/home/andrei/dev/articol_2/prezentare/Prezentare_ADRopt_RO.pptx|$T/Prezentare_RO.pptx|g" \
      -e "s|/home/andrei/dev/articol_2/prezentare/Prezentare_ADRopt_EN.pptx|$T/Prezentare_EN.pptx|g" \
      -e "s|Path(\"/tmp/prez_en\")|Path(\"$T/prez_en_work\")|" \
      -e "s|/home/andrei/dev/documente/RAPORT_ADRopt_UTCN.docx|$T/RAPORT.docx|" "$1" > "$2"
  grep -n -E '/home/andrei/dev/(articol_2/figuri|articol_2/Articol2|articol_2/I_O_Puiu|articol_2/prezentare/Prezentare|documente/RAPORT)|/tmp/prez_en' "$2" \
    && { echo "NEREDIRECTAT in $2"; exit 1; }
  return 0
}
for g in build_figures_ro.py build_figures_en.py build_fig_threshold.py build_fig_threshold_en.py gen_fig3.py \
         gen_fig3_en.py build_fig_bilant.py build_article2_ieee.py build_article2_ieee_en.py build_siitme_abstract.py; do
  redir "$A/$g" "$T/gen/$g" || exit 1
done
redir "$D/build_raport_utcn.py" "$T/gen/build_raport_utcn.py" || exit 1
redir "$A/prezentare/build_prez_ro.js" "$T/gen/build_prez_ro.js" || exit 1
redir "$A/prezentare/build_prez_en.py" "$T/gen/build_prez_en.py" || exit 1
cp "$D/build_derivare.js" "$T/gen/build_derivare.js"      # scrie in folderul curent
export PYTHONPATH=$A:/home/andrei/dev/scripturi MPLBACKEND=Agg
cd "$T/gen" || exit 1
for g in build_figures_ro.py build_figures_en.py build_fig_threshold.py build_fig_threshold_en.py gen_fig3.py \
         gen_fig3_en.py build_fig_bilant.py build_article2_ieee.py build_article2_ieee_en.py build_raport_utcn.py \
         build_siitme_abstract.py; do
  echo "== $g"
  arg=(); [[ $g == build_fig_bilant.py ]] && arg=(both)
  python3 "$g" "${arg[@]}" < /dev/null > "$T/$g.log" 2>&1 || { tail -15 "$T/$g.log"; echo "EROARE $g"; exit 1; }
  tail -2 "$T/$g.log"
done
echo "== build_derivare.js"
NODE_PATH=$D/node_modules node build_derivare.js < /dev/null > "$T/build_derivare.js.log" 2>&1 \
  || { tail -15 "$T/build_derivare.js.log"; echo "EROARE build_derivare.js"; exit 1; }
echo "== build_prez_ro.js"
NODE_PATH=$A/prezentare/node_modules node build_prez_ro.js < /dev/null > "$T/build_prez_ro.js.log" 2>&1 \
  || { tail -15 "$T/build_prez_ro.js.log"; echo "EROARE build_prez_ro.js"; exit 1; }
echo "== build_prez_en.py"
python3 build_prez_en.py < /dev/null > "$T/build_prez_en.py.log" 2>&1 \
  || { tail -15 "$T/build_prez_en.py.log"; echo "EROARE build_prez_en.py"; exit 1; }
tail -8 "$T/build_prez_en.py.log"
python3 "$A/prezentare/pptxskill/office/validate.py" "$T/Prezentare_RO.pptx" 2>&1 | tail -1
python3 "$A/prezentare/pptxskill/office/validate.py" "$T/Prezentare_EN.pptx" 2>&1 | tail -1
echo "== fa_deck_comisie.py"     # deck-ul RO cu textul de spus in note (2026-11-23)
python3 "$A/prezentare/comisie/fa_deck_comisie.py" "$T/Prezentare_RO.pptx" "$T/Prezentare_RO_comisie.pptx" \
  < /dev/null > "$T/fa_deck_comisie.py.log" 2>&1 || { tail -15 "$T/fa_deck_comisie.py.log"; echo "EROARE fa_deck_comisie.py"; exit 1; }
tail -2 "$T/fa_deck_comisie.py.log"
python3 "$A/prezentare/pptxskill/office/validate.py" "$T/Prezentare_RO_comisie.pptx" 2>&1 | tail -1
echo "== verificarea cifrelor"
python3 "$H/verifica.py" --proba "$T"; rez=$?
echo "== verificarea citarilor"     # 2026-12-03: fiecare [n] din articole, si din tabele, e camp Zotero
python3 "$H/verifica_citari.py" --proba "$T" || rez=1
exit $rez
