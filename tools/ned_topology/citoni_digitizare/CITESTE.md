# Digitizarea figurilor din Citoni et al. 2022 (2026-10-17)

Valorile rezultate sunt in `scripturi/lora_analysis/date_reale.py`; reconstructia e descrisa in
`documente/CITONI_RECONSTRUCTIE.md`. PDF-ul este manuscrisul acceptat de pe eprints.gla.ac.uk/275401
(CC BY 4.0), descarcat cu acordul utilizatorului in scratchpad-ul sesiunii; scripturile primesc calea lui ca
argument. Rulare in WSL, cu PyMuPDF din ~/.local (`python3 -E <script> ...`, nu `-I`, care ascunde
pachetele utilizatorului).

| script | ce face |
|---|---|
| `citoni_fig2.py <pdf> <png>` | randeaza harta (Fig. 2, pagina 5) la 300 dpi: 970 x 1123 px, sistemul de pixeli din `date_reale.HARTA_*` |
| `citoni_digitizare.py <pdf> <harta png> <fig4 png>` | varfurile acelor rosii (GW) din harta; randeaza Fig. 4 la 300 dpi |
| `citoni_etichete.py <harta png>` | cutiile etichetelor de cartier (pixeli gri), centrele folosite la georeferentiere |
| `citoni_decupaj.py <png> <iesire> x0 y0 x1 y1 factor` | decupaj marit (gramada de pe campus) |
| `citoni_fig4_varfuri.py <fig4 png>` | coloanele de puncte din Fig. 4: log10 d si d pentru cele 13 distante ED - GW 11 |
| `citoni_imagini.py <pdf> <folder>` | imaginile native ale Fig. 3, 4, 5 (834x814, 560x420, 891x645) |
| `citoni_fig5.py <fig5 png>` | PDR-ul simulat de autori pe ED; axa calibrata pe punctele masurate (Tabelul I), abatere maxima 0,15 pp; media diferentelor iese 21,27 pp (articolul: 21,3) |
