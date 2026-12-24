# LICENZE — fonti dei dati di Oku (N3→N1)

Il corpus prodotto (`data/`, i TSV, le glosse italiane che verranno scritte) è distribuito sotto
**Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)**, come richiesto dalle fonti EDRDG.
Url, sha256 e data di ogni file sono in `sources/MANIFEST.json`; la sigla nel campo `src` di ogni record
(es. `kd2:2026-11-17`) rimanda a una delle righe qui sotto.

| sigla `src` | fonte | file | data | licenza | attribuzione richiesta | redistribuibile |
|---|---|---|---|---|---|---|
| `kd2` | KANJIDIC2, Electronic Dictionary Research and Development Group (EDRDG) | `kanjidic2.xml.gz` | 2026-11-17 | CC BY-SA 4.0 + EDRDG General Dictionary Licence | sì, vedi sotto | sì, con attribuzione e stessa licenza |
| `krad` | KRADFILE, Michael Raine, James Breen, EDRDG | `kradzip.zip` → `kradfile` | 2023-08-09 | CC BY-SA 4.0 + EDRDG General Dictionary Licence | sì, vedi sotto | sì, con attribuzione e stessa licenza |
| `jmd` | JMdict (EDRDG), in JSON tramite **jmdict-simplified** (scriptin) | `jmdict-eng-3.6.2+20261109214828.json.zip` | 2026-11-09 | CC BY-SA 4.0 + EDRDG General Dictionary Licence | sì, vedi sotto | sì, con attribuzione e stessa licenza |
| `jmdx` | JMdict_e XML (EDRDG). Usato **solo** per la colonna «frequenza» dei TSV, non entra nell'app | `JMdict_e.gz` | 2026-11-17 | CC BY-SA 4.0 + EDRDG General Dictionary Licence | sì | sì |
| `kanjium` | Kanjium, mifunetoshiro e contributori | `data/source_files/raw/accents.txt`, commit `685d4d7` | 2024-06-16 | CC BY-SA 4.0 | «Pitch accent data from the Kanjium project by mifunetoshiro, CC BY-SA 4.0» | sì, ma vedi l'avvertenza |
| `waller-v` | Liste JLPT di Jonathan Waller (tanos.co.uk), redistribuite da **stephenmk/yomitan-jlpt-vocab** | `original_data/n{5..1}.csv`, commit `b062d4e` | 2025-08-26 | Waller: CC BY · stephenmk: CC BY-SA 4.0 | credito e link a tanos.co.uk/jlpt e al repository | sì |
| `waller-k` | Liste JLPT di Jonathan Waller, redistribuite da **davidluzgouveia/kanji-data** | `kanji.json`, commit `00fd707`; letto **solo** il campo `jlpt_new` | 2026-02-27 | Waller: CC BY · repository: MIT | credito e link a tanos.co.uk/jlpt | sì |
| — (campo `FURIGANA`) | JmdictFurigana, Doublevil | `JmdictFurigana.json.zip`, release 2.3.1 | 2026-10-25 | stessa di JMdict (CC BY-SA); codice MIT | come JMdict | sì |
| `kvg` | KanjiVG, Ulrich Apel | `kanjivg-20260714.xml.gz` | 2026-07-14 | CC BY-SA 3.0 (adattabile in CC BY-SA 4.0) | «KanjiVG © Ulrich Apel, CC BY-SA 3.0, kanjivg.tagaini.net» | sì |
| (colonne radicali) | Kanji alive | `language-data/japanese-radicals.csv` | 2026-11-22 | CC BY 4.0 | «Kanji alive, kanjialive.com, CC BY 4.0» | sì |
| `tatoeba` | Tatoeba | esportazioni per lingua (jpn, ita, eng, link, trascrizioni) | 2026-11-21 | CC BY 2.0 FR (alcune frasi CC0) | **autore di ogni frase** (campo `autore`) + link tatoeba.org | sì, con attribuzione per frase |
| `jawp` | Wikipedia in giapponese | API, titoli + prima frase degli articoli | data di estrazione | CC BY-SA 4.0 | «Wikipedia, contributori» + URL dell'articolo (campo `wp`) | sì |
| `enwt` (字源) | Wikizionario inglese, sezione «Glyph origin» (testo reso da TextExtracts) | `sources/wiktionary/origine-en.json`, campo `oe` di `dati/kanji.js` | data di estrazione | CC BY-SA 4.0 | «Wiktionary, contributors» + URL | sì — solo per i kanji senza origine nel Wikizionario giapponese |
| `itwp` | Wikipedia in italiano | API TextExtracts, prime 3 frasi degli articoli collegati via Wikidata (`data/riferimento-it/`) | data di estrazione | CC BY-SA 4.0 | «Wikipedia, contributori» + URL (campo `url`) | sì — **solo testo di consultazione** per chi scrive, mai nei campi italiani dell'app |
| `wd` | Wikidata | API, etichette en/it, nome in kana, date | data di estrazione | CC0 | non richiesta (consigliata) | sì |
| `jawt` | Wikizionario in giapponese | categorie 「日本語 季語」 | data di estrazione | CC BY-SA 4.0 | «Wikizionario, contributori» + URL (campo `wt`) | sì |
| `jawt` (字源) | Wikizionario in giapponese, sezione 「字源」 delle pagine dei kanji | `data/kanji-origine.js` | data di estrazione | CC BY-SA 4.0 | «Wikizionario, contributori» + URL (campo `url`) | sì |
| `jaws` | Wikisource in giapponese | 小倉百人一首, おくのほそ道, 方丈記, 徒然草, 枕草子, 古今集 仮名序, 般若心経; canzoni delle categorie 「文部省唱歌」 e 「歌詞」 (`data/canzoni/`) | data di estrazione | testi di pubblico dominio; trascrizioni CC BY-SA 4.0 | «Wikisource, contributori» + URL | sì |
| `aozora` | Aozora Bunko (青空文庫) | catalogo `list_person_all_extended_utf8.zip` + testi delle opere: racconti per ragazzi (`data/letture/`), poesie e canzoni per ragazzi NDC K911 (`data/canzoni/`) | data di aggiornamento di ogni file | **pubblico dominio** (solo opere e autori con flag «diritti: なし» nel catalogo); i file di Aozora chiedono di citare la provenienza | «青空文庫» + titolo, autore e URL della scheda (campo `url`) | sì |
| `ninjal` | 国立国語研究所 (NINJAL): 『方言談話資料』, 『方言録音資料シリーズ』 | `S0010_*.zip`, `D0010_*.zip` (solo testo) | 2018–2022 | CC BY 4.0 (serie 1–2 di D0010: Public Domain Mark) | «国立国語研究所, titolo della raccolta, CC BY 4.0» | sì |
| `jkindrix-grammatica` | Japanese Language Data (jkindrix), `data/grammar/grammar.json` | commit `04014e0` | 2026-04-14 | CC BY-SA 4.0 | «Grammar dataset from the Japanese Language Data project, CC BY-SA 4.0» | sì — **solo schema e livello**, con i termini tecnici mostrati in italiano; le spiegazioni sono bozze scritte da Claude (`glosse/bozze-grammatica.json`), gli esempi vengono da Tatoeba |
| `jawt` (accento) | Wikizionario in giapponese, modello `ja-pron` | API, pagine delle parole N5–N1 | data di estrazione | CC BY-SA 4.0 | «Wikizionario, contributori» | sì |
| `nict-kyoto` | NICT, «Japanese-English Bilingual Corpus of Wikipedia's Kyoto Articles» 2.01 | `wiki_corpus_2.01.tar.gz` | 2011-01-13 (testi jawiki 2008-06-07) | CC BY-SA 3.0 | **formula obbligatoria**, vedi sotto | sì |
| `commons` (audio umano) | Lingua Libre / Wikimedia Commons | indice `data/audio/indice.json` (URL, non scaricati) | data di estrazione | per file: CC BY 4.0, CC BY-SA 4.0, CC0 | **autore di ogni registrazione** (campo `autore`) | sì |
| (audio sintetico) | Open JTalk (pyopenjtalk-plus), voce HTS «Mei» | `data/audio/tts/*.opus` | 2026-11-28 | voce CC BY 3.0 (© Nagoya Institute of Technology); motore e dizionario NAIST-jdic BSD | «Voce sintetica: Open JTalk, HTS voice Mei © Nagoya Institute of Technology, CC BY 3.0» | sì |
| — | Controprova: jkindrix/japanese-language-data | 5 file JSON, commit `04014e0` | 2026-04-14 | CC BY-SA 4.0 | non serve: **nessun dato copiato**, usata solo per il confronto | non redistribuita |

## Avvertenze sulla catena di provenienza

**Accento tonale (Kanjium): un anello non verificabile.** Il creatore del repository dichiara di non poter
indicare la fonte originale dei dati di accento. Il README attribuisce accento e altre aggiunte a «Uros O.
through his free database», senza riferimento a monte. La licenza CC BY-SA 4.0 è dichiarata, ma non si può
verificare che chi l'ha concessa avesse il diritto di farlo. Il file ha 124.137 righe (non 124.011: questa è
la cifra della controprova, che ne scarta una parte); i dati sono fermi al 2022 circa.

**Livelli JLPT: comunitari, non ufficiali.** Dal 2010 il JLPT non pubblica liste. I livelli N5–N1 vengono dalle
liste di Jonathan Waller, de facto lo standard comunitario. KANJIDIC2 contiene solo la vecchia scala a 4 livelli
(pre-2010), che non separa N3 da N2: per questo serve Waller. tanos.co.uk non risponde ai client automatici,
quindi le liste vengono da due copie redistribuite; dal file dei kanji si legge solo `jlpt_new`, perché gli
altri campi (`wk_*`, WaniKani) hanno una licenza incompatibile.

**WaniKani: escluso.** Nessun dato WaniKani è letto né incluso.

**Testi italiani di terzi: riferimenti, non glosse.** Le etichette italiane di Wikidata (`it_rif`) e le
traduzioni italiane di Tatoeba sono scritte da persone e hanno licenza compatibile, ma restano
**riferimenti** per chi scrive le glosse: non entrano nei campi `m` di BANK né nelle glosse di KJ.
Le traduzioni Tatoeba si possono mostrare come traduzione *della frase*, con il nome dell'autore.

**Testi da Wikipedia: attribuzione per articolo.** La prima frase degli articoli (`testo_ja`) è testo
CC BY-SA 4.0: va mostrata con il link all'articolo (`wp`) e la dicitura «da Wikipedia».

## Attribuzione obbligatoria del corpus NICT

Da riportare testualmente dove l'app mostra queste letture (sostituendo [data] con, per esempio, «letture»):

> The [data] used in this service contains English contents which is translated by the National Institute of
> Information and Communications Technology (NICT) from Japanese sentences on Wikipedia. Our use of this data
> is licensed by the Creative Comons Attribution-Share-Alike License 3.0. Please refer to
> http://creativecommons.org/licenses/by-sa/3.0/ or http://alaginrc.nict.go.jp/WikiCorpus/ for details.

## Obblighi della licenza EDRDG per l'app Oku

Dal testo della General Dictionary Licence (letto il 2026-11-17, https://www.edrdg.org/edrdg/licence.html):

1. **Riconoscimento visibile nell'app**, in una schermata raggiungibile da menu («Fonti», «Informazioni»).
   Non basta la schermata d'avvio. Testo proposto:
   > Questa applicazione usa i file JMdict, KANJIDIC2 e KRADFILE/RADKFILE dell'Electronic Dictionary Research
   > and Development Group, usati in conformità con la licenza del Gruppo
   > (https://www.edrdg.org/edrdg/licence.html). Accento tonale: Kanjium (mifunetoshiro), CC BY-SA 4.0.
   > Livelli JLPT: liste di Jonathan Waller, tanos.co.uk/jlpt (CC BY). Ordine dei tratti: KanjiVG
   > © Ulrich Apel (CC BY-SA 3.0). Furigana: JmdictFurigana. Radicali: Kanji alive (CC BY 4.0).
   > Frasi d'esempio: Tatoeba (CC BY 2.0 FR), con il nome di ogni autore. Voci tematiche: Wikipedia,
   > Wikizionario e Wikisource in giapponese (CC BY-SA 4.0), Wikidata (CC0). Dialetti: 国立国語研究所
   > 『方言談話資料』『方言録音資料シリーズ』 (CC BY 4.0). Glosse italiane originali, CC BY-SA 4.0.
2. **Link** alla licenza e alle pagine dei progetti:
   https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project e
   https://www.edrdg.org/wiki/index.php/KANJIDIC_Project
3. **Nessuna rivendicazione di copyright** sul materiale tratto dai file EDRDG. Le glosse italiane scritte a
   mano sono contributo originale, distribuito sotto CC BY-SA 4.0.
4. **Aggiornamento regolare (§4).** Chi distribuisce un'app che incorpora i dati deve avere una procedura per
   aggiornarli dalle versioni più recenti; non aggiornarli viola la licenza. La procedura è:
   `python -I -X utf8 scripts/tutto.py --refresh` (riscarica le fonti e rigenera tutto).
   Va rilanciata periodicamente: per un server web la licenza indica almeno una volta al mese.
   Per farlo in automatico c'è `scripts/aggiorna-mensile.cmd`: va registrato come attività pianificata di
   Windows (comando in fondo a `CATALOGO-FONTI.md`).
