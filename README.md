# oku-dati

La pipeline che raccoglie, verifica e converte i dati linguistici di **[Oku](https://github.com/Tempelhof93/oku)** ([online](https://tempelhof93.github.io/oku/)), l'app per studiare il
giapponese dall'N5 all'N1.

Tutto è rigenerabile: le fonti sono scaricate una volta, versionate con sha256 (`sources/MANIFEST.json`), e ogni
record prodotto porta la sua provenienza nel campo `src`. Le glosse italiane definitive le scrive l'autore; dove
mancano ci sono **bozze scritte da Claude** (`glosse/bozze-claude.json` per parole e kanji,
`glosse/bozze-grammatica.json` per le spiegazioni di grammatica), tenute in un campo separato e segnate
«bozza» nell'app finché l'autore non le conferma.

## In breve

| | |
|---|---|
| Kanji | 2.211 delle liste JLPT + 387 usati nel vocabolario, con letture, scomposizione, tratti, origine |
| Parole | 8.274 delle liste JLPT + 7.128 parole frequenti fuori lista (livello stimato) |
| Verifiche | controlli automatici su ogni livello; accento confrontato fra due fonti indipendenti (98% di concordanza); numero dei tratti KanjiVG contro KANJIDIC2 (24 differenze su 2.596, elencate) |
| Grammatica | 595 punti N5–N1 con spiegazione italiana (bozza) ed esempi di Tatoeba scelti a mano |
| Percorso | 361 lezioni dall'N4 all'N1 (`scripts/percorso.py`): ogni kanji e ogni parola delle liste in una lezione sola |
| Contenuti | temi culturali (cucina, musica, storia, dialetti, poesia…), classici, canzoni, calendario, prefetture, letture graduate |

Numeri completi in [`NUMERI.md`](NUMERI.md); copertura per livello in [`COPERTURA.md`](COPERTURA.md); fonti
usate e scartate in [`CATALOGO-FONTI.md`](CATALOGO-FONTI.md).

## Uso

```
python -I -X utf8 scripts/fetch_sources.py          # scarica le fonti (una volta)
python -I -X utf8 scripts/tutto.py                  # rigenera tutto da sources/ (cache HTTP in work/)
python -I -X utf8 scripts/tutto.py --refresh        # riscarica le fonti, poi rigenera (consigliato una volta al mese)
```

Solo libreria standard di Python 3.11+. L'audio sintetico usa un ambiente separato con Open JTalk
(`work/venv-tts`); l'audio umano si scarica con `scripts/scarica-audio-umano.cmd` (serve un contatto nella
variabile `OKU_CONTATTO`, come chiede la policy di Wikimedia).

Le cartelle `sources/`, `work/` e `data/` non sono nel repository: si rigenerano con gli script.

## Lavoro manuale

I file `glosse-*.tsv` e `grammatica-da-scrivere-*.tsv` sono le code delle glosse e delle spiegazioni da scrivere
in italiano; `REVISIONE-campione.tsv` è il campione da controllare a mano.

## Copyright

© 2026 Giorgio Berti. Gli script, la documentazione e le glosse italiane sono opera dell'autore: **tutti i diritti
riservati**. Il codice è consultabile ma non è rilasciato con una licenza libera.
I dati prodotti a partire da fonti aperte sono rilasciati con **CC BY-SA 4.0**, con le attribuzioni richieste dalle
fonti: vedi [`LICENZE.md`](LICENZE.md).
