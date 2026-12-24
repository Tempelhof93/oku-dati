# Catalogo delle fonti di Oku

Ricerca del 2026-11-22. Per ogni fonte: che cosa dà all'app, come si collega al resto, licenza.
Regola applicata: entra solo ciò che è compatibile con CC BY-SA 4.0 e di cui si conosce la provenienza.
Le glosse italiane restano da scrivere a mano: i testi italiani trovati (Wikidata, Tatoeba) sono
**riferimenti**, marcati come tali, mai copiati nei campi `m` o nelle glosse di `KJ`.

## Come si collega tutto

Il perno è il **kanji**. Ogni voce di ogni fonte porta l'elenco dei kanji che contiene e il
**livello di lettura** (`lv_lettura`): il livello JLPT del kanji più difficile (5…1; 0 = un kanji
oltre N1; le forme antiche come 靑 o 瀧 valgono come la forma moderna). Così, da un kanji si arriva a:
le parole del BANK che lo usano → le frasi Tatoeba di quelle parole → i temi in cui compare
(`data/temi/_kanji-temi.json`) → le poesie e i testi classici che lo contengono; e il suo ordine dei
tratti (KanjiVG) e i suoi componenti (KRADFILE, con il nome giapponese del radicale da Kanji alive).

```
            KJ (kanji, livello) ── COMP ── comp-glosse (nome radicale ja, en)
             │        │
   tratti ───┘        ├── BANK (parole N5–N1) ── FURIGANA ── TONO (accento)
  (KanjiVG)           │        └── esempi Tatoeba (ja + it/en, autori)
                      ├── temi/*.json (cucina, bonsai, origami, filosofia, storia, …)
                      ├── classici (百人一首, Bashō, 方丈記, 徒然草, 枕草子, …)
                      ├── dialetti (NINJAL: battuta dialettale ↔ giapponese standard)
                      ├── letture graduate (Aozora: racconti con copertura dei kanji per livello)
                      └── cronologia (ere, periodi, imperatori, shōgun: date ↔ temi, poeti, testi)
```

## Fonti usate

| fonte | cosa dà | file prodotti | licenza |
|---|---|---|---|
| KANJIDIC2, KRADFILE, JMdict (EDRDG) | kanji, letture, scomposizioni, vocabolario, etichette di ambito (cucina, buddhismo, sumo…), dialetto (Kansai, Tōhoku, Ryūkyū…) e registro (keigo, arcaismi, gergo, onomatopee, proverbi, yojijukugo) | `data/n*.js`, `data/vocab-n*.js`, lessici in `data/temi/` | CC BY-SA 4.0 + licenza EDRDG |
| jmdict-simplified | JMdict in JSON | — | CC BY-SA 4.0 |
| Kanjium | accento tonale | `data/tono.js` | CC BY-SA 4.0 (provenienza degli accenti non verificabile) |
| Liste Waller (via stephenmk, davidluzgouveia) | livelli N5–N1 | campo `lv_src` | CC BY / CC BY-SA 4.0 |
| **JmdictFurigana** (Doublevil) | lettura divisa kanji per kanji | `FURIGANA` in `data/vocab-n*.js` | stessa di JMdict (CC BY-SA) |
| **KanjiVG** (Ulrich Apel) | ordine e tipo dei tratti (path SVG, viewBox 109×109) per tutti i 2.211 kanji N5–N1 | `data/tratti/n*.json` | CC BY-SA 3.0 (adattabile in 4.0) |
| **Kanji alive** | nome giapponese, significato, posizione dei radicali | colonne in `data/comp-glosse-da-scrivere.tsv` | CC BY 4.0 |
| **Grammatica** (jkindrix, `grammar.json`) | 595 punti grammaticali N5–N1: **solo schema e livello** (le loro spiegazioni ed esempi non sono copiati). Bozza mai revisionata da un madrelingua: va rivista | `data/grammatica/`, `grammatica-da-scrivere-N*.tsv` | CC BY-SA 4.0 |
| **Wikizionario giapponese (accento)** | accento di Tokyo (`{{ja-pron|…|acc=N}}`) per 2.271 parole: **seconda fonte indipendente** da Kanjium (concordanza 98,4% sulle 2.258 in comune) | campo `verificato` in TONO_META / ACCENTO_META | CC BY-SA 4.0 |
| **Tatoeba** | frasi giapponesi con traduzioni italiane (5.983) e inglesi, furigana revisionati | `data/frasi/` | CC BY 2.0 FR, attribuzione per autore di frase |
| **Wikipedia giapponese** | voci di cultura per tema: titolo, lettura, prima frase dell'articolo | `data/temi/*.json` | CC BY-SA 4.0, attribuzione via URL |
| **Wikidata** | nome inglese, nome italiano (solo riferimento), nome in kana, date (nascita, morte, inizio, fine) | `data/temi/*.json` | CC0 |
| **Wikizionario giapponese** | kigo per stagione (春 夏 秋 冬 新年) | `data/temi/kigo.json` | CC BY-SA 4.0 |
| **Wikisource giapponese** | 小倉百人一首 (100 poesie con lettura in kana storici, kimariji, autore, antologia), 71 haiku da おくのほそ道, 方丈記, 徒然草, 枕草子 (primo dan), 古今集 仮名序, 般若心経 | `data/classici/` | testi di pubblico dominio; piattaforma CC BY-SA 4.0 |
| **Aozora Bunko** (青空文庫) | racconti per ragazzi di pubblico dominio in grafia moderna (小川未明, 宮沢賢治, 新美南吉, 楠山正雄…), con lunghezza e **copertura dei kanji per livello** | `data/letture/` | pubblico dominio (citare opera e provenienza) |
| **Cronologia** (Wikipedia + Wikidata) | 255 ere (nengō), 20 periodi, 126 imperatori, 47 shōgun, con date e lettura. **Date non verificate a mano**: vengono da Wikidata così come sono (es. 旧石器時代 vi inizia nel −3300, valore chiaramente sbagliato; i primi imperatori hanno le date leggendarie della tradizione). Per le persone le date sono nascita e morte, non gli anni di regno | `data/storia/cronologia.json` | CC BY-SA 4.0 / CC0 |
| **Corpus NICT di Kyoto** (Wikipedia giapponese 2008 + traduzione inglese NICT) | 14.111 articoli, 443.849 frasi ja–en: storia, cultura, buddhismo, shintō, persone, imperatori, templi… Letture da N1 (10.937 articoli con ≥95% dei kanji entro N1) | `data/letture/kyoto/` | CC BY-SA 3.0, attribuzione con formula obbligatoria |
| **NINJAL** 『方言談話資料』, 『方言録音資料シリーズ』 | 15.436 battute dialettali con traduzione in giapponese standard, 49 località, note dei linguisti | `data/dialetti/` | CC BY 4.0 |

## Valutate e scartate (o rimandate), con il motivo

| fonte | perché no (per ora) |
|---|---|
| COJADS (corpus dialettale NINJAL) | licenza a contratto, uso accademico non commerciale: incompatibile |
| Database kigo del Nichibunken (35.800 voci) | nessuna licenza dichiarata, nessun download |
| kotowaza.jepang.org / pacchetto npm `kotowaza` (MIT) | il codice è MIT, ma i contenuti vengono da fonti per voce non chiare: provenienza non verificabile. I proverbi arrivano da JMdict (943) |
| yuiseki/onomatopoeia-ja (Hugging Face, MIT) | provenienza dei dati non dichiarata. Le onomatopee arrivano da JMdict (1.342) |
| jlptsensei e simili (grammatica) | nessuna licenza. Usata invece la lista di jkindrix (CC BY-SA, bozza), solo per schema e livello |
| tanos.co.uk direttamente | rifiuta i client automatici: usate le copie redistribuite |
| WaniKani (campi in kanji-data) | licenza incompatibile, mai letti |
| Aozora Bunko (resto del catalogo) | presi solo i racconti per ragazzi (NDC K), max 20 per autore, autori giapponesi: 380 opere. Il resto (Sōseki, Akutagawa adulti, saggi…) è disponibile con lo stesso script togliendo il filtro, ma *quali* opere usare è una scelta editoriale |
| Audio (Kanji alive, Lingua Libre, NINJAL wav) | **rimandato**: le licenze vanno bene (CC BY / CC BY-SA), ma pesano GB; prima va deciso come l'app gestisce l'audio |
| Manga: lessico specifico | le fonti aperte sono povere: JMdict ha 43 voci `m-sl` (gergo da manga) + le onomatopee; Wikipedia ha le categorie 「漫画用語」 e 「漫画・アニメの表現」. Non esiste un glossario aperto del linguaggio dei fumetti |

## Aggiornamento automatico mensile (da attivare a mano)

La creazione dell'attività pianificata è stata bloccata dai permessi di Claude Code (modifica la
configurazione di Windows): va fatta da te, una volta, da PowerShell:

```powershell
schtasks /Create /TN "Oku - aggiornamento dati" /SC MONTHLY /D 1 /ST 10:00 /TR "`"$env:USERPROFILE\Documents\oku\scripts\aggiorna-mensile.cmd`""
```

Gira il primo del mese alle 10:00 (solo a utente collegato), riscarica le fonti e rigenera tutto;
registro in `work/aggiornamento.log`. Per toglierla: `schtasks /Delete /TN "Oku - aggiornamento dati"`.

## Approfondimenti tematici (2026-11-29)

| blocco | script → file | fonte | quanto |
|---|---|---|---|
| Temi nuovi: musica, abbigliamento, architettura, scrittura-calligrafia, simboli-stemmi | `temi.py` → `data/temi/` | Wikipedia ja + Wikidata + JMdict | 3.847 voci |
| Temi ampliati: manga-anime (solo termini, niente singole opere), origami, onomatopee | `temi.py` | come sopra + pagine scelte (`TITOLI_EXTRA`) | manga 177 → 261 voci Wikipedia |
| Canzoni e filastrocche: 唱歌, 童謡, 民謡, 子守唄 | `canzoni.py` → `data/canzoni/` | Aozora (NDC K911) + Wikisource (「文部省唱歌」, 「歌詞」) | 221 testi interi, furigana originali |
| Calendario: 二十四節気, 七十二候, 雑節 | `calendario.py` → `data/calendario/` | tabelle degli articoli Wikipedia | 24 + 72 + 13, tutti con lettura |
| Prefetture come snodo | `prefetture.py` → `data/geografia/` | Wikipedia (lettura, regione dalle categorie) + Wikidata (capoluogo, popolazione, superficie) | 47 prefetture, 2.655 collegamenti a temi, dialetti NINJAL, canzoni |
| Origine dei kanji (字源) | `jigen.py` → `data/kanji-origine.js` | Wikizionario ja | 1.685 kanji su 2.598 (N5 tutti, N4 165/166, N3 342/367, N2 320/367, N1 663/1232); per altri 807 c'è l'origine in inglese dal Wikizionario inglese (`jigen_en.py`) |

Avvertenze:
- **Canzoni**: circa 3 su 4 sono in kana storici o caratteri antichi (旧仮名, 旧字); `grafia` lo dice testo per testo. Quasi tutte hanno furigana originali, ma con i soli kanji JLPT metà risultano «oltre N1».
- **Prefetture**: i collegamenti sono le voci che *nominano* la prefettura o il capoluogo, non per forza quelle che ne vengono (es. una festa di Sendai citata nella pagina di Aomori).
- **字源**: testo in giapponese, non tradotto; quando la fonte propone due spiegazioni (休: 会意または象形) c'è `tipo_alternativo`. Le spiegazioni riflettono gli studi citati dal Wikizionario, non sono una verità unica.
- **Wikipedia italiana** (approvata da Giorgio, 2026-11-29): `wiki_it.py` → `data/riferimento-it/wikipedia-it.json`,
  incipit italiani di 1.694 voci, chiave Q-id Wikidata. Solo da leggere quando si scrive la propria scheda: nessun
  campo italiano dell'app viene riempito.
- **Kanji fuori lista** (2026-11-29): i 327 kanji (分, 的, 可…) sono ora un'estensione di KJ, separata:
  `data/estensione/kanji-est.js` (KJ_EST, COMP_EST, KJ_META con `lv_stimato`), tratti KanjiVG in
  `data/tratti/estensione.json`, glosse da scrivere in `glosse-kanji-estensione.tsv`.
- **Kanji «oltre N1»** (2026-12-24): altri 60 (阪, 韓, 狼…) compaiono solo nelle parole dell'estensione; stanno nello stesso
  file con livello 0. In tutto i kanji fuori lista sono 387.
- **Audio umano scaricato**: `audio_scarica.py` è pronto (Opus 32 kbps, silenzi tolti, volume uniformato), ma
  upload.wikimedia.org rallenta i client senza contatto nello User-Agent (Retry-After 600 s dopo 4 file).
  Fermato. Per procedere serve un contatto nello User-Agent (decisione di Giorgio); intanto l'indice con gli URL
  basta per lo streaming.

## Estensione del vocabolario (2026-11-28)

- `scripts/estensione.py` → `data/estensione/vocab-est-n5…n1.js` e `vocab-est-oltre-n1.js`: le parole
  frequenti di JMdict (nf01–nf24, prime ~12.000 nei giornali) che non sono nelle liste Waller. Nessuna fonte
  nuova: JMdict, JMdict_e (frequenza), Kanjium + Wikizionario (accento), JmdictFurigana.
- **Livello stimato** (`lv_stimato: true`): livello del kanji più difficile, cioè da quando la parola è
  leggibile. Non è un livello JLPT: nessuna fonte aperta lo dà. Si corregge nella colonna `livello_tuo` di
  `glosse-estensione-N*.tsv`.
- Separate dalle liste: `BANK_EST`, `LETT_EST`, `ACCENTO_EST`, `RELAZIONI_EST`. Esempi (Tatoeba/NICT) e audio
  (umano e sintetico) le coprono come le altre, con chiave «parola|lettura».
- Lessico di giornale: tra le più frequenti ci sono molti nomi di paesi, partiti e istituzioni (自民党,
  北朝鮮, 外務省). Sono parole reali e utili per leggere, ma vanno filtrate a gusto.
- Scoperta collegata: **327 kanji** (分, 無, 的, 可, 身…) compaiono nelle parole Waller ma non nelle liste
  Waller dei kanji, quindi non sono in KJ. Per il livello di lettura ora valgono la lista più facile che li
  usa (prima una frase con 分 risultava «oltre N1»). Elenco per decidere: `data/estensione/kanji-fuori-liste.tsv`.

## Audio: cosa è stato fatto (2026-11-28)

- **Voce umana**: `data/audio/indice.json`, registrazioni di Wikimedia Commons agganciate solo a parole con la
  stessa scrittura (licenza letta file per file). Non scaricate: l'app può usarne l'URL o si scaricano dopo.
- **Voce sintetica per tutte le parole**: `data/audio/tts/` (Opus), Open JTalk con l'accento dei nostri dati;
  dove i dati non hanno accento, accento stimato da Open JTalk e marcato «stimato».

## Audio: quantificazione (2026-11-22, non scaricato)

| fonte | cosa | copertura del vocabolario Oku | peso | licenza |
|---|---|---|---|---|
| **Lingua Libre** (Wikimedia Commons) | 5.994 registrazioni di 5.666 parole, voci umane (l'80% di un solo parlante) | N5 570/684 · N4 419/640 · N3 789/1.730 · N2 430/1.811 · N1 713/3.409 (2.921 su 8.274, 35%) | ~107 KB a file (WAV): ~310 MB grezzi, ~25–30 MB convertiti in Opus/MP3 | CC BY-SA (compatibile) |
| **Kanji alive** | 10.187 parole d'esempio per 1.235 kanji, voce maschile e femminile | parole composte legate ai kanji (non il nostro BANK) | stimati ~100 MB in MP3; **i file non sono più nel repository GitHub**: va trovato da dove si scaricano | CC BY 4.0 (compatibile) |
| **Tatoeba** | 6.420 registrazioni di 6.332 frasi giapponesi | 778 delle 20.860 frasi d'esempio; 790 parole con almeno un esempio parlato | ~30 KB a frase | **5.111 senza licenza** (non riusabili), 1.282 CC BY-NC (non compatibile con CC BY-SA), solo 27 CC BY |
| **NINJAL** (dialetti) | registrazioni complete delle conversazioni trascritte | le 15.436 battute dialettali (audio per registrazione, non per battuta) | 8,5 GB WAV (2,6 + 5,9 GB) | CC BY 4.0 (compatibile) |
| **Sintesi vocale del browser** (Web Speech API, voci ja-JP del sistema) | qualsiasi testo | 100% | 0 MB nell'app | nessuna licenza da gestire; qualità e **accento non garantiti** (può contraddire TONO) |
