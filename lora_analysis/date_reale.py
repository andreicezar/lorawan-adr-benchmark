# -*- coding: utf-8 -*-
"""Datele publicate ale desfasurarilor reale pe care le reproducem (folosite de generator si de analizor).

Citoni, Ansari, Abbasi, Imran, Hussain, „Comparative Analysis of an Urban LoRaWAN Deployment: Real World
Versus Simulation”, IEEE Sensors J. 22(17):17216-17223, 2022, DOI 10.1109/JSEN.2022.3193504 (manuscrisul
acceptat, eprints.gla.ac.uk/275401, CC BY 4.0). Campusul Gilmorehill al Universitatii din Glasgow: 20 ED
(The Things Uno, interior), 15 GW (1, 2, 11 ale autorilor in cladirea James Watt South: 1 si 2 in
interior, 11 pe acoperis; restul ale IoT Scotland, pana la ~11 km), decembrie 2021, ~3,5 saptamani.
EU868 cu 8 canale, ciclu 1 %, 10 B, pornire la SF12 / 14 dBm, ADR pornit (al operatorului).

Tabelele I si II sunt transcrise din articol; figurile 3, 4, 5 si harta (Fig. 2) sunt digitizate din PDF
(2026-10-17; scripturile: scripturi/ned_topology/citoni_digitizare; reconstructia: documente/CITONI_RECONSTRUCTIE.md). Harta interactiva a autorilor
(tinyurl.com/2p9npexz) a fost stearsa: pozitiile GW vin din Fig. 2, distantele ED - GW11 din Fig. 4.
"""

# --- Tabelul I: ED -> (grup, ore de functionare, trimise, livrate, PDR %) -------------------------------
# „trimise” = contorul MyCounter din sarcina ultimului pachet primit (apelurile rutinei de trimitere, deci
# si cele oprite de ciclul de functionare); „ore” = intre primul si ultimul pachet primit.
TABEL1 = {
    1: (1, 597, 7055, 5965, 84.55),
    2: (2, 42, 11997, 10313, 85.96),
    3: (3, 557, 3308, 2961, 89.51),
    4: (4, 262, 5584, 4139, 74.12),
    5: (5, 511, 1573, 1227, 78.00),
    6: (1, 98, 1122, 876, 78.07),
    7: (4, 231, 56146, 55911, 99.58),
    8: (3, 533, 3178, 3150, 99.12),
    9: (4, 13, 2684, 2470, 92.03),
    10: (5, 497, 1544, 1539, 99.68),
    11: (1, 589, 6958, 4259, 61.21),
    12: (2, 512, 20837, 6954, 33.37),
    13: (3, 514, 2913, 1828, 62.75),
    14: (4, 7, 158, 46, 29.11),
    15: (5, 496, 1532, 590, 38.51),
    16: (1, 23, 280, 266, 95.00),
    17: (2, 355, 97754, 97584, 99.83),
    18: (3, 529, 3191, 627, 19.65),
    19: (4, 321, 6827, 4749, 69.56),
    20: (5, 79, 248, 248, 100.00),
}
TABEL1_TOTAL = (234889, 205702, 87.57)

# Grupurile de transmisie (sectiunea IV-A)
GRUPURI = {
    1: "la fiecare 300 s",
    2: "cat de repede permite SF-ul curent",
    3: "interval aleator intre 300 si 900 s",
    4: "interval aleator intre cel mai rapid permis de SF si de trei ori acesta",
    5: "600 s ziua (~12 h), ~7200 s noaptea (~12 h)",
}

# --- Tabelul II: receptii reusite pe pereche GW-ED, cu duplicate (randuri ED 1..20, coloane GW 1..15) ---
TABEL2 = {
    1: [341, 0, 0, 0, 0, 0, 0, 21, 0, 0, 5920, 0, 0, 0, 0],
    2: [475, 0, 0, 0, 0, 0, 0, 23, 0, 0, 10271, 0, 0, 13, 0],
    3: [831, 0, 0, 0, 0, 0, 3, 34, 0, 0, 2848, 0, 0, 62, 0],
    4: [0, 0, 0, 0, 0, 0, 0, 1789, 0, 0, 3533, 0, 0, 2716, 0],
    5: [6, 0, 0, 0, 0, 0, 0, 18, 0, 0, 1224, 0, 0, 0, 0],
    6: [28, 0, 0, 0, 0, 0, 0, 31, 0, 0, 872, 0, 0, 3, 0],
    7: [1, 54459, 0, 0, 0, 10, 10, 753, 0, 0, 54358, 0, 0, 3, 0],
    8: [2457, 269, 0, 0, 0, 0, 0, 1869, 0, 0, 2956, 0, 0, 402, 0],
    9: [58, 1, 0, 0, 0, 0, 0, 19, 0, 0, 2468, 0, 0, 15, 0],
    10: [1499, 1401, 0, 0, 0, 0, 0, 271, 0, 0, 1472, 0, 0, 93, 0],
    11: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4259, 0, 0, 11, 0],
    12: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6785, 0, 0, 1278, 0],
    13: [0, 0, 0, 0, 0, 0, 6, 0, 0, 0, 1815, 0, 0, 228, 0],
    14: [0, 0, 0, 0, 0, 0, 0, 41, 0, 0, 1, 0, 0, 13, 0],
    15: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 590, 0, 0, 0, 0],
    16: [0, 0, 0, 0, 0, 0, 0, 114, 0, 0, 69, 0, 0, 256, 0],
    17: [28172, 95931, 1409, 6, 206, 202, 1179, 8853, 174, 1072, 95111, 3613, 20, 680, 9],
    18: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 627, 0, 0, 0, 0],
    19: [0, 0, 0, 0, 0, 0, 1034, 0, 0, 0, 4498, 0, 0, 284, 0],
    20: [161, 244, 172, 1, 71, 9, 182, 131, 58, 125, 239, 216, 57, 99, 0],
}

# --- Fig. 3: PDR mediu pe grup (%) ---
FIG3_MEDII = {1: 79.71, 2: 73.05, 3: 67.76, 4: 72.88, 5: 79.05}

# --- Fig. 5: PDR simulat de autori (ns-3, lantul cel mai bun din Tabelul III: log-distance de regresie +
# Rayleigh + umbrire corelata, fara cladiri), digitizat; axa calibrata pe punctele masurate (Tabelul I),
# abatere maxima 0,15 pp; media |simulat - masurat| iese 21,27 pp, articolul spune 21,3.
FIG5_SIMULAT = {1: 99.8, 2: 99.6, 3: 99.8, 4: 57.5, 5: 99.8, 6: 98.6, 7: 84.4, 8: 99.4, 9: 77.9, 10: 98.0,
                11: 98.8, 12: 99.4, 13: 99.8, 14: 81.3, 15: 57.3, 16: 83.4, 17: 99.8, 18: 83.8, 19: 77.9,
                20: 99.8}

# --- Tabelul III: media |PDR simulat - PDR masurat| pe ED, pe lanturi de propagare (ns-3 al autorilor) ---
# (pierderea principala, cladiri, fading rapid, fading lent, diferenta medie %)
TABEL3 = [
    ("fara pierderi de propagare (retea perfecta)", False, False, False, 25.14),
    ("log-distance gamma 3,76, PL0 7,7 dB la 1 m", True, True, True, 34.72),
    ("log-distance gamma 3,92, PL0 11,52 dB la 1 m", True, True, True, 41.15),
    ("log-distance gamma 3,92, PL0 11,52 dB la 1 m", True, True, False, 44.77),
    ("log-distance de regresie gamma 1,819, PL0 79,063 dB la 1 m", True, True, True, 49.46),
    ("log-distance de regresie gamma 1,819, PL0 79,063 dB la 1 m", False, True, True, 21.3),
    ("log-distance de regresie gamma 1,819, PL0 79,063 dB la 1 m", False, False, False, 37.13),
    ("Okumura-Hata", True, True, True, 40.58),
    ("Friis", True, True, True, 24.25),
]
REGRESIE = (1.819, 79.063)   # Fig. 4: PL = 79,0627 + 18,1927 log10(d / 1 m), pe receptiile GW11

# --- Fig. 4: distantele ED - GW11 (log10 d, m), coloanele de puncte; 13 distante pentru 20 ED ---
# (pierderea minima / maxima a fiecarei coloane, dB)
FIG4_COLOANE = [
    (1.364, 23, 101, 128), (1.461, 29, 104, 128), (1.480, 30, 101, 129), (1.535, 34, 89, 134),
    (1.637, 43, 94, 130), (2.101, 126, 109, 131), (2.134, 136, 103, 130), (2.197, 157, 101, 130),
    (2.220, 166, 99, 135), (2.238, 173, 99, 135), (2.503, 319, 111, 137), (2.634, 431, 109, 143),
    (2.710, 513, 88, 141),
]

# --- Fig. 2 (harta, randata la 300 dpi: 970 x 1123 px) ---
# Etichetele de cartier (centrul textului, px) si coordonatele locurilor (lat, lon) pentru georeferentiere.
# Coordonatele sunt aproximative (centrul cartierului); potrivirea afina le mediaza, iar reziduurile se
# raporteaza.
HARTA_ETICHETE = [
    ("Partick", 452, 112, 55.8699, -4.3083),
    ("Govan", 425, 198, 55.8611, -4.3100),
    ("Finnieston", 578, 180, 55.8639, -4.2867),
    ("Glasgow", 734, 178, 55.8609, -4.2514),
    ("Merchant City", 724, 223, 55.8586, -4.2450),
    ("Dennistoun", 913, 181, 55.8622, -4.2144),
    ("Hillington", 167, 212, 55.8569, -4.3531),
    ("Penilee", 136, 289, 55.8469, -4.3681),
    ("Laurieston", 708, 295, 55.8500, -4.2600),
    ("Bridgeton", 859, 300, 55.8481, -4.2267),
    ("Ralston", 88, 333, 55.8458, -4.3833),
    ("Cardonald", 274, 340, 55.8486, -4.3411),
    ("Mosspark", 342, 394, 55.8400, -4.3261),
    ("Dumbreck", 468, 426, 55.8431, -4.3036),
    ("Strathbungo", 629, 426, 55.8381, -4.2739),
    ("Rutherglen", 872, 492, 55.8289, -4.2139),
    ("Shawlands", 560, 525, 55.8289, -4.2931),
    ("Pollokshaws", 496, 569, 55.8228, -4.2989),
    ("Hurlet", 118, 578, 55.8169, -4.3769),
    ("Mansewood", 482, 632, 55.8150, -4.3031),
    ("Simshill", 752, 636, 55.8131, -4.2581),
    ("Thornliebank", 404, 708, 55.8100, -4.3150),
    ("Giffnock", 516, 749, 55.8036, -4.2931),
    ("Clarkston", 609, 889, 55.7889, -4.2761),
    ("Newton Mearns", 306, 1008, 55.7736, -4.3339),
    ("Waterfoot", 568, 1022, 55.7681, -4.2781),
    ("Thorntonhall", 754, 1030, 55.7689, -4.2481),
]
# Varful acelor rosii ale GW (px). GW 1, 2, 11 sunt in gramada de pe campus (capetele la ~(558, 72),
# varful ~24 px mai jos, ca la gw8); gw4 e acul fara eticheta de langa gw12 (singurul GW nenumit pe harta).
HARTA_GW = {
    3: (328, 987), 4: (523, 707), 5: (610, 823), 6: (777, 203), 7: (373, 333), 8: (657, 91),
    9: (514, 522), 10: (859, 706), 12: (575, 688), 13: (62, 837), 14: (666, 155), 15: (660, 911),
}
HARTA_CAMPUS = (558.75, 96.5)   # GW 1, 2, 11 (cladirea James Watt South)
# Cladirea principala a universitatii (Gilbert Scott), pentru verificarea georeferentierii
UNIVERSITATE = (55.8721, -4.2882)

# Ce spune textul despre pozitii (sectiunile IV-B si V-B)
TEXT_POZITII = {
    "gw": "GW 1 si 2 in interiorul cladirii James Watt South, GW 11 pe acoperisul ei",
    17: "la 1 m de GW 2; aceeasi cladire si acelasi etaj ca 7 si 20, intr-o camera mare, goala, cu ferestre mari",
    20: "in aceeasi camera cu 17",
    7: "acelasi etaj si aceeasi cladire, camera mica si aglomerata; cel mai sudic ED (17 al doilea)",
    14: "intre el si GW 11 e parcul Kelvingrove; spre GW 8 si 14 sunt blocuri de gresie",
    4: "aceeasi cladire cu 14 si 16",
    16: "aceeasi cladire cu 4 si 14",
    18: "subsol fara ferestre, printre echipamente de fabricatie electronica",
}
