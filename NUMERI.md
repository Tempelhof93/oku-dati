# Oku — tutti i numeri

Generato da `scripts/numeri.py` il 2026-12-24. Dettagli: `RAPPORTO.md`, `COPERTURA.md`, `CONTENUTI.md`, `CATALOGO-FONTI.md`, `LICENZE.md`.

## 1. Livelli JLPT

| livello | kanji | parole | in Oku già prima | prodotto qui |
|---|---|---|---|---|
| N5 | 79 | 684 | kanji, parole, glosse | furigana + accento (supplemento) |
| N4 | 166 | 640 | kanji, scomposizioni | letture dei kanji, parole, furigana, accento |
| N3 | 367 | 1730 | — | tutto |
| N2 | 367 | 1811 | — | tutto |
| N1 | 1232 | 3409 | — | tutto |
| **totale** | 2211 | 8274 | | |

**Estensione** (parole frequenti di JMdict fuori dalle liste Waller, livello stimato dal kanji più difficile, separate da BANK in `data/estensione/`): N5 235, N4 774, N3 2339, N2 1399, N1 2316, oltre N1 65 · totale **7128** · vocabolario complessivo **15402** parole.

Kanji usati nelle parole Waller ma assenti dalle liste Waller dei kanji, ora in KJ_EST (livello stimato, separati da KJ): 327 (`data/estensione/kanji-fuori-liste.tsv`).

## 2. Copertura del vocabolario

¹ sulle sole parole che contengono kanji. ² accento confermato da due fonti indipendenti (Kanjium + Wikizionario).
| livello | parole | furigana¹ | accento | accento verificato² | esempi | esempi con italiano | audio (voce umana) | audio (umana o sintetica) | correlate/contrari |
|---|---|---|---|---|---|---|---|---|---|
| N5 | 684 | 547 (100%) | 599 (88%) | 110 (16%) | 624 (91%) | 495 (72%) | 553 (81%) | 684 (100%) | 93 (14%) |
| N4 | 640 | 522 (100%) | 563 (88%) | 147 (23%) | 604 (94%) | 366 (57%) | 403 (63%) | 640 (100%) | 60 (9%) |
| N3 | 1730 | 1531 (100%) | 1603 (93%) | 594 (34%) | 1633 (94%) | 786 (45%) | 727 (42%) | 1730 (100%) | 156 (9%) |
| N2 | 1811 | 1505 (100%) | 1606 (89%) | 465 (26%) | 1604 (89%) | 165 (9%) | 377 (21%) | 1811 (100%) | 108 (6%) |
| N1 | 3409 | 3125 (99%) | 3152 (92%) | 926 (27%) | 2791 (82%) | 419 (12%) | 542 (16%) | 3409 (100%) | 166 (5%) |
| **totale** | 8274 | 7230 (100%) | 7523 (91%) | 2242 (27%) | 7256 (88%) | 2231 (27%) | 2602 (31%) | 8274 (100%) | 583 (7%) |
| livello | parole | furigana¹ | accento | accento verificato² | esempi | esempi con italiano | audio (voce umana) | audio (umana o sintetica) | correlate/contrari |
|---|---|---|---|---|---|---|---|---|---|
| est. N5 | 235 | 233 (100%) | 226 (96%) | 35 (15%) | 193 (82%) | 32 (14%) | 29 (12%) | 235 (100%) | 24 (10%) |
| est. N4 | 774 | 771 (100%) | 753 (97%) | 168 (22%) | 660 (85%) | 62 (8%) | 63 (8%) | 774 (100%) | 49 (6%) |
| est. N3 | 2339 | 2335 (100%) | 2288 (98%) | 572 (24%) | 2013 (86%) | 178 (8%) | 106 (5%) | 2339 (100%) | 131 (6%) |
| est. N2 | 1399 | 1397 (100%) | 1356 (97%) | 325 (23%) | 1168 (83%) | 51 (4%) | 66 (5%) | 1399 (100%) | 70 (5%) |
| est. N1 | 2316 | 2310 (100%) | 2275 (98%) | 666 (29%) | 1978 (85%) | 91 (4%) | 153 (7%) | 2316 (100%) | 76 (3%) |
| est. oltre N1 | 65 | 64 (98%) | 63 (97%) | 15 (23%) | 51 (78%) | 3 (5%) | 16 (25%) | 65 (100%) | 1 (2%) |
| **totale** | 7128 | 7110 (100%) | 6961 (98%) | 1781 (25%) | 6063 (85%) | 417 (6%) | 433 (6%) | 7128 (100%) | 351 (5%) |
| livello | parole | furigana¹ | accento | accento verificato² | esempi | esempi con italiano | audio (voce umana) | audio (umana o sintetica) | correlate/contrari |
|---|---|---|---|---|---|---|---|---|---|
| liste Waller | 8274 | 7230 (100%) | 7523 (91%) | 2242 (27%) | 7256 (88%) | 2231 (27%) | 2602 (31%) | 8274 (100%) | 583 (7%) |
| estensione | 7128 | 7110 (100%) | 6961 (98%) | 1781 (25%) | 6063 (85%) | 417 (6%) | 433 (6%) | 7128 (100%) | 351 (5%) |
| **totale** | 15402 | 14340 (100%) | 14484 (94%) | 4023 (26%) | 13319 (86%) | 2648 (17%) | 3035 (20%) | 15402 (100%) | 934 (6%) |

## 3. Verifiche

- Controllo 1 kanji duplicati fra livelli: OK
- Controllo 2 componenti senza glossa né in coda: OK
- Controllo 3 letture non in soli kana: OK
- Controllo 4 record con src vuoto: OK
- Controllo 5 schemaTonale fuori da 0..more: OK
- Controllo 6 confronto con la controprova: vedi le tabelle per livello e `discrepanze.md`.
- N5 contro la controprova: kanji (KJ + COMP) 79/79 uguali; vocabolario (BANK) 684/684 uguali; accento (TONO) 538/599 uguali
- N4 contro la controprova: kanji (KJ + COMP) 166/166 uguali; vocabolario (BANK) 640/640 uguali; accento (TONO) 508/563 uguali
- N3 contro la controprova: kanji (KJ + COMP) 366/367 uguali; vocabolario (BANK) 1730/1730 uguali; accento (TONO) 1513/1603 uguali
- N2 contro la controprova: kanji (KJ + COMP) 367/367 uguali; vocabolario (BANK) 1811/1811 uguali; accento (TONO) 1497/1606 uguali
- N1 contro la controprova: kanji (KJ + COMP) 1230/1232 uguali; vocabolario (BANK) 3409/3409 uguali; accento (TONO) 3052/3152 uguali
- Accento, Kanjium contro Wikizionario: 2258 parole presenti in entrambe; concordano 2222 (98.4%); in 20 il Wikizionario conferma un'altra delle varianti date da Kanjium; divergono davvero 16 (0.7%)
- Numero di tratti, KanjiVG contro KANJIDIC2: 24 differenze su 2.596 kanji
- Discrepanze documentate: Waller ↔ JMdict 10, accento 5, accento · Kanjium ↔ Wikizionario 16, kanji · en 2, kanji · kun 1, kanji · on 1

## 4. Contenuti (leggibili per livello, cumulativo)

| blocco | voci | N5 | ≤N4 | ≤N3 | ≤N2 | ≤N1 | oltre |
|---|---|---|---|---|---|---|---|
| tema · abbigliamento | 602 | 44 | 73 | 145 | 274 | 516 | 86 |
| tema · arcaismi | 3242 | 335 | 595 | 1262 | 1640 | 2660 | 582 |
| tema · architettura | 712 | 54 | 92 | 201 | 354 | 638 | 74 |
| tema · arti-tradizionali | 887 | 66 | 164 | 346 | 506 | 795 | 92 |
| tema · bonsai-giardino | 551 | 55 | 57 | 130 | 254 | 513 | 38 |
| tema · budo-giochi | 1653 | 120 | 225 | 594 | 916 | 1558 | 95 |
| tema · contatori | 266 | 31 | 68 | 126 | 194 | 250 | 16 |
| tema · cucina | 2440 | 994 | 1106 | 1234 | 1628 | 2184 | 256 |
| tema · dialetti | 759 | 329 | 387 | 458 | 532 | 707 | 52 |
| tema · feste-calendario | 886 | 105 | 155 | 235 | 455 | 752 | 134 |
| tema · filosofia-religione | 2364 | 137 | 321 | 855 | 1136 | 2034 | 330 |
| tema · gergo | 4033 | 1819 | 2132 | 2716 | 3142 | 3864 | 169 |
| tema · keigo | 1200 | 163 | 305 | 641 | 779 | 1146 | 54 |
| tema · kigo | 1817 | 1273 | 1334 | 1423 | 1492 | 1687 | 130 |
| tema · manga-anime | 484 | 195 | 221 | 281 | 325 | 474 | 10 |
| tema · mito-folklore | 648 | 86 | 108 | 199 | 274 | 526 | 122 |
| tema · musica | 1411 | 495 | 543 | 741 | 878 | 1326 | 85 |
| tema · onomatopee | 1355 | 1306 | 1310 | 1316 | 1321 | 1345 | 10 |
| tema · origami | 96 | 13 | 21 | 40 | 53 | 92 | 4 |
| tema · poesia | 856 | 157 | 258 | 378 | 506 | 789 | 67 |
| tema · proverbi | 943 | 16 | 93 | 297 | 410 | 813 | 130 |
| tema · scrittura-calligrafia | 699 | 159 | 230 | 338 | 441 | 634 | 65 |
| tema · simboli-stemmi | 423 | 172 | 181 | 197 | 248 | 382 | 41 |
| tema · storia | 3397 | 197 | 419 | 992 | 1604 | 3064 | 333 |
| tema · yojijukugo | 1840 | 15 | 90 | 366 | 585 | 1476 | 364 |
| classici · 百人一首 | 100 | 0 | 1 | 10 | 18 | 82 | 18 |
| classici · haiku di Bashō | 71 | 1 | 3 | 8 | 16 | 51 | 20 |
| classici · testi di lettura | 6 | 0 | 0 | 0 | 0 | 1 | 5 |
| storia · cronologia (ere, periodi, imperatori, shōgun) | 448 | 1 | 24 | 60 | 112 | 432 | 16 |
| musica · canzoni e filastrocche (testi interi) | 221 | 4 | 6 | 7 | 19 | 110 | 111 |
| calendario · 二十四節気 + 七十二候 + 雑節 | 109 | 4 | 17 | 24 | 33 | 80 | 29 |
| geografia · prefetture | 47 | 0 | 1 | 2 | 25 | 41 | 6 |
| frasi Tatoeba con italiano | 5983 | 465 | 1387 | 3920 | 4570 | 5932 | 51 |
| dialetti NINJAL (battute; livello del testo standard) | 15436 | 3877 | 5164 | 8066 | 9692 | 13992 | 1444 |
| letture Aozora (racconti interi; livello = kanji più difficile) | 380 | 1 | 1 | 1 | 1 | 36 | 344 |
|  …racconti con almeno il 90% dei kanji noti | — | — | 2 | 8 | 76 | — | — |
|  …racconti con almeno il 95% dei kanji noti | — | — | 1 | 3 | 15 | — | — |
| letture N1 · corpus NICT di Kyoto (articoli ja–en) | 14111 | 0 | 0 | 0 | 1 | 1289 | 12822 |
|  …articoli con almeno il 95% dei kanji noti | — | — | — | 1 | 27 | 12777 | — |

## 5. Dati di collegamento

- Parole con frasi d'esempio: 13322 (di cui 2584 dal corpus NICT); voci dei temi con esempi: 1976
- Parole con correlate/contrari: 583 (contrari: 142)
- Indice kanji → parole: 2095 kanji
- Kanji con ordine dei tratti: 2211
- Punti grammaticali: 595 (con esempi: 506) — N5 77, N4 89, N3 130, N2 149, N1 150
- Parole con accento regionale (soprattutto 京阪): 1392

## 6. Audio

- Voce umana (Wikimedia Commons, indice con URL): 3035 parole, 301 MB originali · licenze {'CC BY 4.0': 2779, 'CC BY-SA 4.0': 17, 'CC0': 238, 'CC BY-SA 3.0': 1} · già convertite in Opus: 3026
- Voce sintetica (Open JTalk, voce Mei CC BY 3.0, file Opus): 15402 parole, 42.7 MB · accento da: {'kanjium': 14081, 'stimato da Open JTalk': 905, 'jawt': 403, 'Open JTalk (accento non determinato)': 13}

## 7. Lavoro manuale (glosse e spiegazioni italiane)

| file | righe da scrivere |
|---|---|
| `glosse-da-scrivere-N1.tsv` | 3409 |
| `glosse-da-scrivere-N2.tsv` | 1811 |
| `glosse-da-scrivere-N3.tsv` | 1730 |
| `glosse-da-scrivere-N4.tsv` | 640 |
| `glosse-estensione-N1.tsv` | 2316 |
| `glosse-estensione-N2.tsv` | 1399 |
| `glosse-estensione-N3.tsv` | 2339 |
| `glosse-estensione-N4.tsv` | 774 |
| `glosse-estensione-N5.tsv` | 235 |
| `glosse-estensione-oltre-N1.tsv` | 65 |
| `glosse-kanji-da-scrivere-N1.tsv` | 1232 |
| `glosse-kanji-da-scrivere-N2.tsv` | 367 |
| `glosse-kanji-da-scrivere-N3.tsv` | 367 |
| `glosse-kanji-da-scrivere-N4.tsv` | 166 |
| `grammatica-da-scrivere-N1.tsv` | 150 |
| `grammatica-da-scrivere-N2.tsv` | 149 |
| `grammatica-da-scrivere-N3.tsv` | 130 |
| `grammatica-da-scrivere-N4.tsv` | 89 |
| `grammatica-da-scrivere-N5.tsv` | 77 |
| `data/comp-glosse-da-scrivere.tsv` | 240 |
| `glosse-kanji-estensione.tsv` | 387 |
| `data/estensione/comp-glosse-estensione.tsv` | 5 |
| **totale** | **18077** |

Campione di revisione: `REVISIONE-campione.tsv`, 267 voci.

## 8. Fonti e spazio su disco

- File di fonte tracciati nel manifesto (sha256 + data): 44; fonti nel catalogo «Fonti» dell'app: 20
- `sources/` 387 MB · `data/` 289 MB (di cui audio sintetico 43 MB, letture NICT 124 MB) · cache `work/` 874 MB (rigenerabile)
- Script di conversione: 42 (rigenerano tutto: `scripts/tutto.py`)
