  const STEPS=[
    {get sel(){ try{ return UIX.phone()?".botbar":".tabs"; }catch(e){ return ".tabs"; } },t:"Dieci sezioni, e un profilo",
     x:"道: il percorso, passo per passo. Leggere: gli otto volumi sui kanji dell'N5. 紐解く: ogni kanji sciolto nei suoi pezzi. Esercizi: il ripasso. "+
       "Lessico: le parole per nuclei e la carta del Giappone. Ascolto: l'accento. 辞書: il dizionario di tutti i livelli. "+
       "文化: letture, stagioni, canzoni, dialetti, temi. 縁: la mappa dei legami. 豆知識: una curiosità al giorno. "+
       "Sul telefono le sezioni stanno nella barra in basso: «Altro» apre quelle che non ci stanno.",
     go:()=>setView("michi")},
    {sel:"#app",t:"道 — da qui si parte",
     x:"Se non sai da dove cominciare, il percorso decide per te. <b>Oggi</b> ti mostra i ripassi in scadenza e la lezione "+
       "dopo: si comincia dal kana (hiragana e katakana, con la storia di ogni segno) e si prosegue con i kanji dell'N5, "+
       "volume per volume, poi con kanji, parole e grammatica fino all'N1. Ogni lezione ha pochi passi e una verifica; l'ordine è un consiglio, non un obbligo. "+
       "Se il kana lo sai già, una verifica di 40 domande ti fa partire dai kanji; ce n'è una anche per ogni livello.",
     go:()=>setView("michi")},
    {sel:"#app",t:"Comincia dalla Plancia",
     x:"Il cerchio con l'omino in alto a destra apre il tuo profilo, e la prima pagina è la <b>Plancia</b>. "+
       "Lì scegli fin dove studi, dall'N5 all'N1: la scelta vale per la mappa 縁, il dizionario, le letture e gli "+
       "esercizi. Trovi cosa fare oggi, il calendario dei giorni in cui hai studiato, tutte le sezioni, e come vuoi i "+
       "furigana, la voce, le glosse e il romaji (spento all'inizio: se lo accendi compare piccolo accanto al kana).",
     go:()=>{ try{ TU.go("plancia"); }catch(e){ setView("tu"); } }},
    {sel:"#app",t:"I volumi",
     x:"Ogni termine giapponese sottolineato a punti apre la scheda di quell'oggetto in 縁. "+
       "Le etimologie contestate sono segnalate come tali, non nascoste.",
     go:()=>setView("leggere")},
    {sel:".ptrailbox",t:"Il cammino",
     x:"Le undici tappe non sono premi: sono l'ordine in cui le abilità si reggono l'una sull'altra. "+
       "Legare richiede tutti e tre i rami, perché senza nomi, qualità e verbi una particella "+
       "non ha niente da legare.",
     go:()=>{ setView("esercizi"); pill("e_screen","data-s","path"); }},
    {sel:".stcard",t:"Come si apre una tappa",
     x:"Una tappa si chiude quando le sue carte superano i ventun giorni di intervallo, cioè quando "+
       "le ricordi a distanza. Cliccare non basta. Una tappa chiusa dice sempre da cosa dipende.",
     go:()=>{ setView("esercizi"); pill("e_screen","data-s","path"); }},
    {sel:"#nav",t:"Il Lessico ha due assi",
     x:"A sinistra il nucleo, cioè cosa guardi; sotto l'attività, cioè come. Sono due componenti "+
       "diversi apposta: le pillole scorrono, il segmentato sceglie. Il percorso in cima dice "+
       "sempre dove sei.",
     go:()=>setView("lessico")},
    {sel:".mapbox",t:"La carta linguistica",
     x:"Sei strati: dialetti, accento tonale, storia della lingua, province antiche, poesia, musica. "+
       "Trascina per spostare, due dita per ingrandire, doppio tocco su una prefettura per entrarci. "+
       "Sotto ogni prefettura, «Da esplorare»: capoluogo, piatti, feste, dialetti, musica e leggende del posto.",
     go:()=>EN.go("luoghi")},
    {sel:"#nav",t:"辞書 — il dizionario",
     x:"Tutte le parole dall'N5 all'N1, con furigana, accento disegnato, voce, frasi d'esempio e i kanji che le "+
       "compongono, con l'ordine dei tratti (筆順). «Estensione» aggiunge le parole frequenti che le liste JLPT non "+
       "hanno. Qui ci sono anche la grammatica (文法) e tre esercizi: lettura, accento e significato.",
     go:()=>{ try{ DZ.go({mode:"consulta"}); }catch(e){} setView("jisho"); }},
    {sel:"#nav",t:"文化 — la cultura",
     x:"読み物: racconti e articoli interi, ordinati per quanti kanji conosci, con i furigana originali. "+
       "季節: in che punto dell'anno sei, secondo i 24 periodi solari e le 72 microstagioni. "+
       "歌: canzoni e filastrocche. 方言: il parlato dialettale con il giapponese standard accanto. テーマ: i temi. "+
       "Nei testi, <b>tocca un kanji</b> per vederne letture, significato e ordine dei tratti.",
     go:()=>{ try{ BK.go("letture"); }catch(e){} setView("bunka"); }},
    {sel:".gstage",t:"縁 — i legami",
     x:"<b>縁</b>, <em>en</em>: il legame che fa sì che due cose si trovino insieme. Kanji, componenti, parole e "+
       "nuclei su una sfera, fin dove studi. Trascina per ruotare, "+
       "Maiusc per spostare. Con «Colora per studio» acceso il grafo diventa il ritratto di quello "+
       "che sai: pallido ciò che non hai mai visto, con un arco verde ciò che è consolidato.",
     go:()=>EN.go("segni")},
    {sel:"#t_page",t:"Il tuo fuoco",
     x:"Dichiara cosa ti interessa e l'app sceglie con quali esempi mostrarti la lingua — senza mai "+
       "toglierti nulla. Due interessi insieme aprono un terzo territorio: musica e natura danno "+
       "il paesaggio sonoro, cucina e natura danno la stagione giusta.",
     go:()=>{ setView("tu"); pill("t_page","data-p","profilo"); }},
    {sel:"#t_page",t:"Dati e dispositivi",
     x:"I progressi restano nel tuo browser. Da qui puoi esportarli e importarli, e sul sito puoi tenerli "+
       "uguali su telefono e computer con un Gist privato del tuo GitHub, o attivare Claude con una tua chiave. "+
       "Sul sito Oku funziona anche senza rete e si può installare come un'app. "+
       "Nel profilo, <b>文通</b> è la corrispondenza con un amico giapponese: gli mandi un invito, lui vede Oku in "+
       "giapponese, corregge le tue frasi e risponde alle domande, e tutto arriva in tempo reale. "+
       "Nessun cookie, nessuna statistica.",
     go:()=>{ try{ TU.go("dati"); }catch(e){ setView("tu"); } }},
    {get sel(){ try{ return UIX.phone()?".botbar":".tabs"; }catch(e){ return ".tabs"; } },t:"豆知識",
     x:"«Sapere-fagiolo»: una curiosità al giorno sulla lingua, scelta dalla data — la stessa "+
       "per tutta la giornata. Ogni voce rimanda al punto dell'app dove la cosa si tocca con mano.",
     go:()=>setView("mame")},
    {sel:"#theme",t:"Chiaro e scuro",
     x:"明 e 暗. Il passaggio è una macchia d'inchiostro che si allarga dal pulsante: il bordo si "+
       "deforma mentre avanza, e in qualche punto parte in avanti seguendo la fibra.",
     go:()=>setView("leggere")},
    {sel:".userbtn",t:"La guida resta qui",
     x:"Puoi rivederla quando vuoi dal profilo, in «Chi sei». Ogni pagina ha il suo indirizzo, quindi il tasto "+
       "Indietro del browser ti riporta dov'eri. Il tasto <b>/</b> cerca in tutta Oku; <b>?</b> mostra le altre "+
       "scorciatoie (negli esercizi: 1–4 per rispondere, Invio per andare avanti). "+
       "Buono studio: 頑張って!",
     go:()=>setView("leggere")}
  ];
