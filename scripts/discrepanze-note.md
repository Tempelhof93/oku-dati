## Cause note (scritte a mano dopo aver controllato i file originali)

**Versioni diverse di KANJIDIC2.** La controprova è ferma al 2026-04-14; KANJIDIC2 si rigenera ogni giorno.
Caso verificato: 馬. Nel file `sources/edrdg/kanjidic2.xml.gz` (2026-11-17) gli elementi `<reading>` sono
on バ・メ・マ・ボ・モ, kun うま・ま; la controprova ha on バ, kun うま・うま-・ま. Il file originale
corrente fa fede. Divergenze di questo tipo vanno lette come aggiornamenti a monte, non come errori di conversione.

**Accento con categoria grammaticale in Kanjium.** 186 righe di `accents.txt` hanno l'accento diviso per
categoria, es. `幾ら  いくら  (名)1,(副)1,0`. La controprova ne scarta una parte (124.011 righe contro le
124.137 del file) e per le altre non segue la categoria: per 幾ら dà 0, che nel file vale solo come variante
avverbiale. Qui si sceglie il valore della categoria del primo significato in JMdict (幾ら: n + adv → 1); se
nessuna categoria corrisponde, la parola viene **esclusa** (es. 余り: Kanjium ha solo 形動 e 副, JMdict dice n).
Le 5 parole N3 «assenti nella controprova» sono tutte di questo tipo: 全体, 一層, 楽, 発明, 然う.

**Waller ↔ JMdict.** In un caso la lista Waller porta un numero di voce JMdict che non contiene la coppia
scrittura/lettura (管 くだ → #1577650, che è 管 かん). Si usa la voce JMdict che contiene davvero la coppia
(#2868440), trovata cercando nel file JMdict: la lettura viene da JMdict, non da Waller.

**Nota sulla controprova, non sui nostri dati.** Il suo `mora_count` dichiara di saltare il sokuon (っ), che
invece è una mora: per il controllo 5 qui si contano le more in modo indipendente (si saltano solo i kana
piccoli ゃゅょぁぃぅぇぉゎ).

**Altri aggiornamenti di KANJIDIC2 dopo la controprova** (verificati nel file 2026-11-17): 彦 (significati: «lad;
boy; fine young man», la controprova ha «boy (ancient)»), 秦 («Qin dynasty», la controprova ha «Manchu dynasty»).
Stesso caso di 馬: fa fede il file originale corrente.

**Accento per categoria, livelli N4–N1.** 大事 `(名)1,3,(形動)0,3`, 大体 `(副)0,(名)0,3`, 乙 `(名)1,0,(形動)0`:
il numero scelto segue la categoria del primo significato in JMdict; la controprova prende altri valori della stessa
riga senza tenere conto della categoria.

**Righe Waller non risolte (escluse, non inventate).** N1 contiene 13 kanji isolati con la lettura on (依 い, 於 お,
仮 か, 割 かつ, 乾 かん, 蓋 がい, 傾 けい, 巨 きょ, 佐 さ, 傷 しょう, 働 どう, 伐 ばつ, 倣 ほう): non sono parole, non hanno
numero JMdict, e le loro letture sono già nei KJ_META dei rispettivi kanji. 田ぼ たんぼ è un refuso della lista
(la parola è 田んぼ, che JMdict ha). 幹 かん: la voce JMdict indicata è 幹 みき; かん da solo non è una parola di JMdict.
