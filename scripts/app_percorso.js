/* ===================== 道 — il percorso =====================
   Un solo filo che guida chi studia senza insegnante: «Oggi» (ripassi + la lezione dopo) e la mappa delle unità.
   Unità 0: il kana (hiragana e katakana, con origine, tratti, voce). Unità 1–8: i kanji dell'N5, volume per volume,
   con le parole del banco di Oku, un punto di grammatica e una verifica. L'avanzamento è consigliato, non imposto:
   ogni lezione si può aprire, e chi sa già il kana lo dimostra con una verifica e passa oltre.
   Progressi in ST.d().pc = {fatto:{id:ts}, voto:{id:%}, kb:{kana:{b,t}}} (viaggiano con la sincronizzazione).
   © 2026 Giorgio Berti — tutti i diritti riservati. */
const MICHI=(function(){
  const DAY=864e5, oggi=()=>Math.floor(Date.now()/DAY);
  const P=()=>{ const d=ST.d(); if(!d.pc||typeof d.pc!=="object") d.pc={}; const p=d.pc;
    p.fatto=p.fatto||{}; p.voto=p.voto||{}; p.kb=p.kb||{}; return p; };
  const salva=()=>{ try{ ST.save(); }catch(e){} };
  const mix=a=>{ a=a.slice(); for(let i=a.length-1;i>0;i--){ const j=Math.floor(Math.random()*(i+1)); [a[i],a[j]]=[a[j],a[i]]; } return a; };
  const K=()=>window.OKU_KANA||[];
  const gloss=s=>String(s||"").replace(/^en: /,"").split(/[;；]/)[0].trim();

  /* ---------- i testi dell'unità 0 (fonti: Wikipedia giapponese «平仮名», «片仮名», «五十音», «いろは歌», «濁点», «半濁点», CC BY-SA 4.0) ---------- */
  const TESTI={
    kintro:'<p>Un testo giapponese mescola tre scritture. I <b>kanji</b> (漢字) portano il significato: 山 è «montagna» '+
      'comunque lo si legga. L\'<b>hiragana</b> (ひらがな) scrive i suoni della lingua: le desinenze dei verbi, le particelle, '+
      'le parole che non hanno un kanji o di cui non si usa. Il <b>katakana</b> (カタカナ) scrive gli stessi suoni, ma è riservato '+
      'alle parole straniere, ai nomi, alle onomatopee e all\'enfasi.</p>'+
      '<p class="mi-es jp" lang="ja">私はコーヒーを飲みます。</p><p class="mi-es-t">私 e 飲 sono kanji; は, を, みます sono hiragana; '+
      'コーヒー («caffè», dall\'olandese) è katakana.</p>'+
      '<p>Hiragana e katakana sono due <b>sillabari</b>: ogni segno vale una sillaba, più precisamente una <i>mora</i>, '+
      'l\'unità di tempo del giapponese. か è «ka», き è «ki». Sono 46 segni di base per ciascuno, più due segnetti che '+
      'cambiano il suono e alcune combinazioni. Si imparano in qualche settimana, e da quel momento ogni parola giapponese '+
      'si può almeno pronunciare.</p>'+
      '<p>Entrambi vengono dai kanji. Nel VII–VIII secolo i giapponesi scrivevano la propria lingua usando caratteri cinesi '+
      'solo per il loro suono, ignorandone il significato: è il <b>man\'yōgana</b> (万葉仮名), dal nome della raccolta poetica '+
      'del 万葉集. Scritti in corsivo, quei caratteri sono diventati l\'hiragana; spezzati, presi solo in parte, il katakana. '+
      'Per questo ogni kana, in questo percorso, mostra il kanji da cui è nato.</p>'+
      '<p>Si comincia dall\'hiragana: è la scrittura di base, la prima che imparano i bambini giapponesi.</p>',
    hstoria:'<p><b>Dal corsivo alla scrittura delle donne.</b> Il man\'yōgana si scriveva anche in corsivo (草書); quel corsivo, '+
      'il <i>sōgana</i> (草仮名), si è semplificato fino a diventare l\'hiragana, che nel IX secolo è già una scrittura autonoma. '+
      'Nella società di corte era la scrittura privata e quella delle donne: per questo si chiamava anche <span class="jp">女手</span> '+
      '(<i>onnade</i>, «mano femminile»). In hiragana si scrivevano però le poesie e le lettere di tutti, uomini compresi.</p>'+
      '<p><b>Il primo uso ufficiale</b> è il <span class="jp">古今和歌集</span> (905), la prima antologia poetica imperiale, che ha due '+
      'prefazioni: una in cinese classico, una in kana. Verso il 935 Ki no Tsurayuki scrive il <span class="jp">土佐日記</span> fingendosi '+
      'una donna, proprio per poter usare l\'hiragana; poco dopo l\'hiragana è la lingua della grande prosa di corte.</p>'+
      '<p><b>Una leggenda</b> attribuisce l\'invenzione dell\'hiragana al monaco Kūkai, insieme alla いろは歌: è un racconto nato '+
      'più tardi, non un fatto.</p>'+
      '<p><b>Molte forme per ogni suono.</b> Per secoli ogni sillaba ha avuto più segni, nati da kanji diversi: sono i '+
      '<span class="jp">変体仮名</span> (<i>hentaigana</i>). Nel 1900 il regolamento della scuola elementare ne fissa una sola forma '+
      'per suono, 48 in tutto, ed è da allora l\'hiragana che si insegna. Gli hentaigana sopravvivono nelle insegne e nella '+
      'calligrafia.</p>'+
      '<p><b>Dopo la guerra</b> la riforma dell\'ortografia (<span class="jp">現代仮名遣い</span>, 1946) toglie dall\'uso ゐ e ゑ, che '+
      'si leggevano ormai come い ed え. Le particelle は, へ e を invece mantengono la grafia antica: per questo は si legge '+
      '«wa» quando è particella.</p>'+
      '<p><b>I segni ゛ e ゜.</b> Per secoli il lettore doveva capire da sé se か era «ka» o «ga»: il <span class="jp">濁点</span> '+
      'non era obbligatorio, e a lungo ne sono esistite forme diverse, con tre o quattro punti. Si è stabilizzato in due punti '+
      'fra il XVI e il XVII secolo, ma ancora il rescritto imperiale del 1945 è scritto senza. Il cerchietto del suono «p», il '+
      '<span class="jp">半濁点</span>, è stato introdotto dai missionari portoghesi nei loro libri in giapponese.</p>',
    kstoria:'<p><b>Una scrittura per annotare.</b> Il katakana nasce all\'inizio del IX secolo fra i monaci delle scuole buddhiste '+
      'di Nara. Leggevano testi in cinese classico e, per rendere la lettura giapponese, annotavano accanto ai caratteri '+
      'desinenze e particelle (<span class="jp">訓点</span>). Per fare in fretta e stare nei margini, del carattere-suono scrivevano '+
      'solo una parte: 阿 → ア, 加 → カ. Il nome dice questo: <span class="jp">片</span> (<i>kata</i>) è «frammento, una parte».</p>'+
      '<p><b>Una leggenda</b> ne attribuisce l\'invenzione allo studioso Kibi no Makibi (VIII secolo): anche questa è tarda e senza fondamento.</p>'+
      '<p><b>Dal margine al centro.</b> Il katakana è stato a lungo la scrittura dei testi dotti; in epoca Meiji lo si insegnava '+
      'prima dell\'hiragana, e i documenti ufficiali si scrivevano in kanji e katakana fino al 1945. La stessa riforma del 1900 '+
      'ne fissa una forma per suono; nel dopoguerra escono dall\'uso ヰ e ヱ.</p>'+
      '<p><b>Oggi</b> il katakana scrive le parole prese da altre lingue (テレビ, パン, che viene dal portoghese), i nomi stranieri, '+
      'molte onomatopee, i nomi scientifici di piante e animali, e serve a dare risalto, come il corsivo in italiano. Per i suoni '+
      'che il giapponese non aveva usa combinazioni con kana piccoli (ファ, ティ) e, per la «v», ヴ: la serie ヷ ヸ ヴ ヹ ヺ fu '+
      'proposta da Fukuzawa Yukichi, il pensatore che oggi è sulla banconota da 10.000 yen... fino al 2024.</p>'+
      '<p><b>L\'ordine dei kana.</b> La tabella dei cinquanta suoni (<span class="jp">五十音</span>) ordina le vocali a i u e o e le '+
      'righe a k s t n h m y r w seguendo l\'alfabeto del sanscrito, che i monaci studiavano nei testi buddhisti; le tabelle più '+
      'antiche sono dell\'XI secolo, e l\'ordine di oggi si fissa dal periodo Muromachi. È l\'ordine dei dizionari.</p>',
    iroha:'<p>La <span class="jp">いろは歌</span> è una poesia che usa ognuno dei 47 kana antichi una volta sola, in versi di sette e '+
      'cinque sillabe. L\'autore è ignoto; è nata fra la fine del X e la metà dell\'XI secolo, e la testimonianza più antica è '+
      'del 1079. È servita per secoli come modello di calligrafia e come ordine alfabetico; ancora oggi «いろは» vuol dire «le basi».</p>'+
      '<p class="mi-poema jp" lang="ja">いろはにほへと　ちりぬるを<br>わかよたれそ　つねならむ<br>うゐのおくやま　けふこえて<br>'+
      'あさきゆめみし　ゑひもせす</p>'+
      '<p>Nella grafia di oggi, con i kanji e il suono dei segni ゛ che allora non si scrivevano:</p>'+
      '<p class="mi-poema jp" lang="ja">色はにほへど　散りぬるを<br>我が世誰ぞ　常ならむ<br>有為の奥山　今日越えて<br>浅き夢見じ　酔ひもせず</p>'+
      '<p class="mi-es-t">In parafrasi: i colori sono vivi, ma i fiori cadono; in questo nostro mondo che cosa dura? Oggi '+
      'attraverso i monti profondi delle cose che mutano: non farò sogni vani, non mi lascerò inebriare. Contiene ゐ e ゑ, '+
      'i due kana scomparsi; ん non c\'è, perché ancora non esisteva come segno a sé.</p>'};
  const NOTE={
    h1:"Le vocali sono cinque, brevi e pure come in italiano: a, i, u, e, o. La u si dice senza arrotondare le labbra.",
    h2:"し si legge «shi», ち «chi» (come «ci» di «cielo»), つ «tsu» (come «zz» di «pizza», sorda).",
    h3:"ふ è «fu», ma soffiato fra le labbra quasi chiuse. は, quando fa da particella, si legge «wa».",
    h4:"La r giapponese è un solo colpo di lingua, vicina alla r di «caro»: a volte suona quasi come una l.",
    h5:"を si legge «o» e si usa solo come particella dell'oggetto. ん è l'unico kana che è soltanto consonante. "+
      "ゐ e ゑ sono i due kana usciti dall'uso nel 1946: si incontrano nei testi antichi e qui non si chiedono.",
    h6:"Le due virgolette ゛ rendono sonora la consonante: か→が, さ→ざ, た→だ, は→ば. Il cerchietto ゜ fa di は ぱ. "+
      "じ e ぢ si leggono entrambi «ji», ず e づ «zu»: oggi si scrivono quasi sempre じ e ず.",
    h7:"Un ゃ ゅ ょ piccolo si fonde con il kana prima: き + ゃ = きゃ «kya», una sillaba sola. Un っ piccolo raddoppia la "+
      "consonante che segue: きって «kitte». Le vocali lunghe si scrivono raddoppiando (おかあさん); la e lunga spesso con い "+
      "(せんせい, «sensee»), la o lunga spesso con う (とうきょう, «tookyoo»).",
    k1:"Il katakana ha gli stessi suoni dell'hiragana: cambia l'uso. Attenzione alle coppie simili: シ (shi) e ツ (tsu), "+
      "ソ (so) e ン (n). Nelle prime due il tratto va dal basso verso l'alto per シ, dall'alto in basso per ツ.",
    k2:"ハ, ヒ, フ, ヘ, ホ: ヘ è quasi identico a へ hiragana. Il katakana ha molti tratti dritti: si scrive più in fretta.",
    k3:"ヲ si vede quasi solo nei testi tecnici o per enfasi; ン e ソ si distinguono dall'inclinazione del tratto lungo.",
    k4:"I segni ゛ ゜ e i suoni contratti funzionano come nell'hiragana: ガ, パ, キャ, ショ.",
    k5:"Per i suoni che il giapponese non aveva si combinano kana piccoli: ファ «fa», ティ «ti», ウィ «wi». La linea ー allunga "+
      "la vocale prima: コーヒー «koohii»; in verticale diventa una linea verticale."};

  /* ---------- il curricolo ---------- */
  function unitaKana(){
    return {id:"u0",n:"〇",t:"Il kana",d:"hiragana e katakana: da dove vengono, come si leggono, come si scrivono",lez:[
      {id:"kintro",t:"Tre scritture in un solo testo",tipo:"testo"},
      {id:"h1",t:"Hiragana: あ い う え お, か き く け こ",tipo:"kana",scr:"hiragana",righe:["a","k"]},
      {id:"h2",t:"Hiragana: righe さ e た",tipo:"kana",scr:"hiragana",righe:["s","t"]},
      {id:"h3",t:"Hiragana: righe な e は",tipo:"kana",scr:"hiragana",righe:["n","h"]},
      {id:"h4",t:"Hiragana: righe ま, や, ら",tipo:"kana",scr:"hiragana",righe:["m","y","r"]},
      {id:"h5",t:"Hiragana: わ, を, ん (e i due scomparsi)",tipo:"kana",scr:"hiragana",righe:["w","nn"]},
      {id:"h6",t:"I segni ゛ e ゜",tipo:"kana",scr:"hiragana",tipi:["dakuten","handakuten"]},
      {id:"h7",t:"Suoni contratti, っ piccolo, vocali lunghe",tipo:"kana",scr:"hiragana",tipi:["yoon","sokuon"]},
      {id:"hstoria",t:"Storia dell'hiragana",tipo:"testo"},
      {id:"hver",t:"Verifica: tutto l'hiragana",tipo:"verifica",scr:"hiragana"},
      {id:"k1",t:"Katakana: righe ア, カ, サ, タ",tipo:"kana",scr:"katakana",righe:["a","k","s","t"]},
      {id:"k2",t:"Katakana: righe ナ, ハ, マ",tipo:"kana",scr:"katakana",righe:["n","h","m"]},
      {id:"k3",t:"Katakana: ヤ, ラ, ワ, ヲ, ン",tipo:"kana",scr:"katakana",righe:["y","r","w","nn"]},
      {id:"k4",t:"Katakana: ゛ ゜ e suoni contratti",tipo:"kana",scr:"katakana",tipi:["dakuten","handakuten","yoon","sokuon"]},
      {id:"k5",t:"Katakana per le parole straniere",tipo:"kana",scr:"katakana",tipi:["esteso","chouon"]},
      {id:"kstoria",t:"Storia del katakana e ordine dei kana",tipo:"testo"},
      {id:"kver",t:"Verifica: tutto il katakana",tipo:"verifica",scr:"katakana"},
      {id:"iroha",t:"いろは歌: la poesia di tutti i kana",tipo:"testo"}]};
  }
  let CUR=null;
  function curricolo(){
    if(CUR) return CUR;
    const U=[unitaKana()];
    let G=[]; try{ G=(window.OKU_GRAM||[]).filter(g=>g.lv===5); }catch(e){}
    const per=[];
    VOLUMES.forEach((vo,k)=>{
      const kj=Object.keys(KJ).filter(c=>KJ[c][0]===k+1);
      const lez=[]; for(let i=0;i<kj.length;i+=6) lez.push(kj.slice(i,i+6));
      per.push({vo,k,lez});
    });
    const tot=per.reduce((s,x)=>s+x.lez.length,0), gper=G.length?Math.max(1,Math.ceil(G.length/tot)):0;
    let gi=0;
    per.forEach(({vo,k,lez})=>{
      U.push({id:"u"+(k+1),n:vo.n,t:vo.t,d:"N5 · volume "+vo.n+" · "+lez.reduce((s,x)=>s+x.length,0)+" kanji",vol:k,lez:
        lez.map((kj,i)=>({id:"v"+(k+1)+"l"+(i+1),t:"Lezione "+(i+1)+": "+kj.join(" "),tipo:"kanji",vol:k,kj,
          gram:G.slice(gi,gi+=gper).map(g=>g.s)}))
        .concat([{id:"v"+(k+1)+"ver",t:"Verifica del volume "+vo.n,tipo:"verkanji",vol:k},
                 {id:"v"+(k+1)+"let",t:"Una lettura vera",tipo:"lettura",vol:k}])});
    });
    if(G.length) CUR=U;           /* con la grammatica caricata il curricolo è definitivo */
    return U;
  }
  const tutte=()=>curricolo().flatMap(u=>u.lez.map(l=>Object.assign({u},l)));
  const trova=id=>tutte().find(l=>l.id===id);
  const prossima=()=>tutte().find(l=>!P().fatto[l.id]);

  /* ---------- kana: ripetizione a scatole (0–5) ---------- */
  const GIORNI=[0,1,2,4,8,16];
  function segnaKana(c,ok){ const b=P().kb[c]||{b:0,t:0}; b.b=ok?Math.min(5,b.b+1):0; b.t=oggi()+GIORNI[b.b]; P().kb[c]=b; }
  const kanaDovuti=()=>Object.entries(P().kb).filter(([,v])=>v.t<=oggi()).map(([c])=>c);
  function kanaDi(l){ return K().filter(v=>v.g===l.scr&&!v.storico&&(l.righe?l.righe.includes(v.riga)&&v.tipo==="base":l.tipi.includes(v.tipo))); }
  function kanaImparati(scr,finoA){ const ids=tutte().filter(x=>x.tipo==="kana"&&x.scr===scr); const out=[];
    for(const x of ids){ if(x.id===finoA) break; out.push(...kanaDi(x)); } return out; }
  let voce=null;     /* un lettore solo: la voce nuova ferma quella prima */
  const suono=v=>{ if(!v||!v.a) return; try{ if(!voce) voce=new Audio(); const a=voce; a.pause(); a.src="audio/kana/"+v.a; a.play().catch(e=>{ if(e&&e.name==="AbortError") return; try{ SAY.say(v.c); }catch(x){} }); }catch(e){} };

  /* ---------- stato della vista ---------- */
  let page="oggi", cur=null, passo=0, quiz=null;
  const caricati=()=>window.OKU_KANA&&window.OKU_GRAM;
  function prepara(){
    const serve=[]; if(!window.OKU_KANA) serve.push("kana"); if(!window.OKU_GRAM) serve.push("grammatica");
    if(!OKU_LOADED["kanji-det"]) serve.push("kanji-det");
    if(!serve.length) return true;
    Promise.all(serve.map(n=>LOADJS(n).catch(()=>null))).then(()=>{ CUR=null; if(view==="michi") draw(); });
    return false;
  }

  /* ---------- «Oggi» ---------- */
  function vistaOggi(){
    const p=P(), nx=prossima(), kd=kanaDovuti();
    let S=null; try{ S=EX.stat(); }catch(e){}
    const fatte=Object.keys(p.fatto).length, tot=tutte().length;
    let h='<section class="panel glass mi"><h1>道 <small>il percorso</small></h1><p class="kicker">'+
      (fatte?fatte+" lezioni su "+tot+" · ":"")+'un passo al giorno: prima i ripassi, poi una lezione nuova</p>';
    try{ h+=SHIORI.card(); }catch(e){}
    h+='<div class="mi-oggi">';
    if(kd.length) h+='<button class="mi-card" data-mi="ripkana"><small>Ripasso</small><b class="jp">かな</b><span>'+kd.length+
      ' kana da ripassare</span></button>';
    if(S&&S.due) h+='<button class="mi-card" data-mi="ripcarte"><small>Ripasso</small><b>'+S.due+'</b><span>carte dei volumi da ripassare</span></button>';
    if(nx) h+='<button class="mi-card mi-next" data-mi="apri" data-id="'+nx.id+'"><small>'+(fatte?"Continua":"Comincia")+' · unità '+
      esc(nx.u.n)+'</small><b>'+esc(nx.t)+'</b><span>'+esc(nx.u.t)+'</span></button>';
    else h+='<div class="mi-card"><small>Percorso</small><b>Fatto</b><span>hai completato tutte le lezioni di questa parte</span></div>';
    h+='</div>';
    if(!curricolo()[0].lez.every(l=>p.fatto[l.id]))
      h+='<div class="mi-salto"><p><b>Conosci già il kana?</b> Fai la verifica: 40 domande su hiragana e katakana. Con il 90% '+
        'di risposte giuste l\'unità 0 si chiude e parti dai kanji.</p><button class="btn quiet" data-mi="salto">Fai la verifica</button></div>';
    h+='<div class="sect">Le unità</div>'+mappa(true);
    return h+'</section>';
  }
  function mappa(breve){
    const p=P(), nx=prossima();
    return '<div class="mi-unita">'+curricolo().map(u=>{
      const f=u.lez.filter(l=>p.fatto[l.id]).length, aperta=!breve||u.lez.some(l=>nx&&l.id===nx.id);
      return '<details class="mi-u"'+(aperta?" open":"")+'><summary><span class="mi-un jp">'+esc(u.n)+'</span><span class="mi-ut"><b>'+
        esc(u.t)+'</b><small>'+esc(u.d)+'</small></span><span class="mi-up" aria-label="'+f+' lezioni su '+u.lez.length+'">'+f+'/'+u.lez.length+
        '</span></summary><ol class="mi-lez">'+u.lez.map(l=>'<li><button data-mi="apri" data-id="'+l.id+'" class="'+
        (p.fatto[l.id]?"mi-ok":nx&&nx.id===l.id?"mi-cur":"")+'"><span class="mi-seg" aria-hidden="true">'+(p.fatto[l.id]?"✓":nx&&nx.id===l.id?"●":"○")+
        '</span>'+esc(l.t)+(p.voto[l.id]!=null?' <small>'+p.voto[l.id]+'%</small>':"")+'</button></li>').join("")+'</ol></details>'; }).join("")+'</div>';
  }

  /* ---------- una lezione ---------- */
  function passi(l){
    if(l.tipo==="testo") return ["leggi"];
    if(l.tipo==="kana") return ["impara","esercizio","parole"];
    if(["verifica","verkanji","salto","ripkana"].includes(l.tipo)) return ["esercizio"];
    if(l.tipo==="lettura") return ["lettura"];
    return ["volume","kanji","parole","grammatica","esercizio"];
  }
  const NOMIP={leggi:"Leggi",impara:"Impara",esercizio:"Esercizio",parole:"Parole",volume:"Il volume",kanji:"Kanji",grammatica:"Grammatica",lettura:"Lettura"};
  function vistaLezione(){
    const l=cur, ps=passi(l), p=ps[Math.min(passo,ps.length-1)], u=l.u;
    const idx=u.lez.findIndex(x=>x.id===l.id);
    let h='<section class="panel glass mi"><p class="mi-bc"><button class="cbtn" data-mi="home" aria-label="Torna al percorso">←</button> '+
      'Unità <span class="jp">'+esc(u.n)+'</span> · '+esc(u.t)+' · '+(idx+1)+' di '+u.lez.length+'</p><h1>'+esc(l.t)+'</h1>';
    if(ps.length>1) h+='<ol class="mi-passi">'+ps.map((x,i)=>'<li class="'+(i<passo?"mi-ok":i===passo?"mi-cur":"")+'"'+
      (i===passo?' aria-current="step"':"")+'>'+NOMIP[x]+'</li>').join("")+'</ol>';
    h+='<div class="mi-corpo">'+corpo(l,p)+'</div>';
    const ultimo=passo>=ps.length-1;
    if(p!=="esercizio") h+='<div class="bar mi-bar"><button class="btn quiet" data-mi="indietro"'+(passo?"":" disabled")+'>Indietro</button>'+
      '<button class="btn" data-mi="'+(ultimo?"fine":"avanti")+'">'+(ultimo?"Fatto":"Avanti")+'</button></div>';
    return h+'</section>';
  }
  function corpo(l,p){
    if(p==="leggi") return '<div class="mi-testo">'+(TESTI[l.id]||"")+'</div><p class="mi-fonte">Fonti: Wikipedia giapponese, voci '+
      '«平仮名», «片仮名», «五十音», «いろは歌», «濁点», «半濁点» (CC BY-SA 4.0).</p>';
    if(p==="impara") return impara(l);
    if(p==="parole") return l.tipo==="kana"?paroleKana(l):paroleKanji(l);
    if(p==="esercizio") return esercizio(l);
    if(p==="volume") return '<p class="tie">Questa lezione accompagna il volume <b>'+esc(VOLUMES[l.vol].n)+' — '+esc(VOLUMES[l.vol].t)+
      '</b>. Prima di passare ai kanji, leggi le pagine del volume dedicate a <span class="jp">'+l.kj.join(" ")+'</span>: '+
      'la storia di ogni carattere è lì.</p><p><button class="btn quiet" data-mi="volume">Apri il volume '+esc(VOLUMES[l.vol].n)+'</button></p>';
    if(p==="kanji") return '<div class="dz-kjs">'+l.kj.map(c=>KJROW(c)||'<div class="dz-kj"><b class="jp">'+c+'</b><span>'+esc(gloss(KJ[c][1]))+'</span></div>').join("")+
      '</div><p class="pm">Ogni kanji ha il suo ordine dei tratti (筆順): toccalo per vederlo disegnare.</p>';
    if(p==="grammatica") return grammatica(l);
    if(p==="lettura") return lettura(l);
    return "";
  }
  /* il significato del kanji d'origine: la glossa italiana se c'è, altrimenti l'inglese della fonte, marcato */
  function glossaDi(c){
    const k=KJ[c], o=(window.OKU_KANJI||{})[c];
    const it=k&&k[1]&&!/^en: /.test(k[1])?k[1]:o&&o.it?o.it:"", en=!it&&o&&o.en&&EN_OK()?o.en:"";
    return it?' <small>('+esc(gloss(it))+')</small>':en?' <small>(<i class="dz-en">en</i> '+esc(gloss(en))+')</small>':"";
  }
  function impara(l){
    const ks=kanaDi(l);
    const spieg=l.scr==="hiragana"?"Ogni hiragana viene dal corsivo (草書) di un kanji usato solo per il suo suono (man'yōgana). "+
      "Accanto al kanji d'origine c'è il suo significato: con il kana non c'entra più, ma aiuta a ricordarne la forma."
      :"Ogni katakana viene da una parte di un kanji usato solo per il suo suono (man'yōgana): spesso il lato sinistro o la parte "+
      "superiore. Accanto al kanji d'origine c'è il suo significato, che con il kana non c'entra più.";
    return (NOTE[l.id]?'<p class="tie">'+esc(NOTE[l.id])+'</p>':"")+(ks.some(v=>v.o)?'<p class="pm">'+spieg+'</p>':"")+'<div class="mi-kana">'+ks.map(v=>{
      const o=v.o, da=o&&o.da;
      return '<article class="mi-k"><button class="mi-kc jp" data-ks="'+esc(v.c)+'" aria-label="Ascolta '+esc(v.c)+'">'+esc(v.c)+'</button>'+
        '<p class="mi-kr">'+esc(v.r)+'</p>'+(da?'<p class="mi-ko"><span class="jp">'+esc(da)+'</span> → <span class="jp">'+esc(v.c)+'</span>'+
        glossaDi(da)+'</p>':"")+
        (o?'<p class="mi-oi">'+esc(o.incerta?v.oi:o.modo==="corsivo"?"dal corsivo (草書)":o.modo==="semplificato"?"forma semplificata":
          o.modo.replace(/^la /,"dalla ").replace(/^il /,"dal ").replace(/^i /,"dai ").replace(/^gli /,"dagli "))+'</p>':"")+
        (v.t?'<button class="cbtn mi-tr" data-mt="'+esc(v.c)+'">筆順</button><span class="mi-sv"></span>':"")+'</article>'; }).join("")+'</div>'+
      (l.id==="h5"?'<p class="pm">Storici, non più in uso: <span class="jp">'+K().filter(v=>v.storico&&v.g==="hiragana").map(v=>v.c+" ("+v.r+")").join(" · ")+'</span></p>':"")+
      '<p class="mi-fonte">Origini: Wiktionary inglese (Wiktextract), CC BY-SA 4.0 · tratti: KanjiVG, CC BY-SA 3.0 · voce: Open JTalk (HTS Mei, CC BY 3.0).</p>';
  }
  function paroleKana(l){
    /* i caratteri imparati fin qui, anche quelli piccoli dei suoni contratti (き + ゃ) */
    const fino=new Set(); for(const x of tutte()){ if(x.tipo==="kana"&&x.scr===l.scr) kanaDi(x).forEach(v=>[...v.c].forEach(ch=>fino.add(ch))); if(x.id===l.id) break; }
    let ws=[];
    if(l.scr==="hiragana") ws=BANK.filter(b=>[...b.r].every(ch=>fino.has(ch))).map(b=>({k:b.k,r:b.r,m:b.m}));
    else { const W=((window.OKU_PAROLE||{}).n5||[]);
      if(!W.length){ LOADJS("parole-n5").then(()=>{ if(view==="michi") draw(); }).catch(()=>{}); return '<p class="pm dots">Carico le parole</p>'; }
      ws=W.filter(w=>/^[ァ-ヴー]+$/.test(w.k)&&[...w.k].every(ch=>fino.has(ch))).map(w=>({k:w.k,r:w.r,bz:DZ.bozza(w),m:DZ.glossa(w)||(EN_OK()&&w.e?"en: "+w.e:"")})); }
    ws=mix(ws).slice(0,8);
    if(!ws.length) return '<p class="tie">Con i kana di questa lezione non si compongono ancora parole del banco: arriveranno con le prossime.</p>';
    return '<p class="tie">Leggi ad alta voce, poi tocca per controllare.</p><div class="mi-parole">'+ws.map(w=>
      '<details class="mi-p"><summary class="jp" lang="ja">'+esc(l.scr==="hiragana"?w.r:w.k)+'</summary><p><b class="ro-m">'+esc(ROMA.to(w.r))+'</b>'+
      (w.k!==w.r&&l.scr==="hiragana"?' · <span class="jp">'+esc(w.k)+'</span>':"")+(w.m?' · '+esc(w.m.replace(/^en: /,"")):"")+
      (/^en: /.test(w.m||"")?' <i class="dz-en">en</i>':w.bz?' '+DZ.BZ:"")+'</p></details>').join("")+'</div>';
  }
  function paroleKanji(l){
    const ws=BANK.filter(b=>l.kj.some(c=>b.k.includes(c)));
    if(!ws.length) return '<p class="tie">Nessuna parola del banco per questi kanji.</p>';
    return '<div class="dz-list">'+ws.map(b=>'<div class="mi-w"><span class="dz-k jp">'+esc(b.k)+'</span><span class="dz-r jp">'+esc(b.r)+
      '</span><span class="dz-m">'+esc(b.m)+'</span><button class="spk" data-say="'+esc(b.r)+'" aria-label="Ascolta '+esc(b.k)+'">'+
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5h3.2L12 5.6v12.8L7.2 14.5H4z"/><path d="M15.8 9.1a4 4 0 0 1 0 5.8"/></svg></button></div>').join("")+'</div>';
  }
  function grammatica(l){
    const G=(window.OKU_GRAM||[]).filter(g=>l.gram&&l.gram.includes(g.s));
    if(!G.length) return '<p class="tie">Per questa lezione non c\'è un punto di grammatica nuovo.</p>';
    return G.map(g=>'<div class="mi-g"><p class="mi-gs">'+esc(g.s)+'</p>'+(g.it?'<p>'+esc(g.it)+'</p>':'<p class="pm">Spiegazione italiana da scrivere: '+
      'per ora parlano gli esempi.</p>')+g.ex.map(e=>'<p class="mi-gex"><span class="jp" lang="ja">'+esc(e[0])+'</span>'+(e[1]?'<br><small>'+
      (e[2]==="en"?'<i class="dz-en">en</i> ':"")+esc(e[1])+'</small>':"")+'</p>').join("")+'</div>').join("")+
      '<p class="mi-fonte">Schema dalla lista di grammatica del progetto Japanese Language Data (CC BY-SA 4.0), esempi da Tatoeba (CC BY 2.0 FR).</p>';
  }
  function lettura(l){
    const L=window.OKU_LETTURE;
    if(!L){ LOADJS("letture").then(()=>{ if(view==="michi") draw(); }).catch(()=>{}); return '<p class="pm dots">Cerco un testo</p>'; }
    const letto=ST.d().letto||{}, x=(L.aozora||[]).filter(t=>!letto[t.id]).sort((a,b)=>(b.cov[5]-a.cov[5])||(a.c-b.c))[0];
    if(!x) return '<p class="tie">Hai letto tutti i testi più facili: scegline uno in 文化.</p>';
    return '<p class="tie">Alla fine di ogni volume, un testo vero: un racconto per ragazzi di pubblico dominio, scelto fra quelli dove '+
      'conosci più kanji. Non serve capire tutto: leggi ad alta voce, usa i furigana, tocca i kanji che non ricordi.</p>'+
      '<p class="mi-let"><b class="jp">'+esc(x.t)+'</b> <small>'+esc(x.a||"")+' · '+x.c.toLocaleString("it-IT")+' caratteri</small></p>'+
      '<p><button class="btn quiet" data-mi="leggi" data-q="'+esc(x.t)+'">Apri il testo</button></p>';
  }

  /* ---------- esercizi e verifiche ---------- */
  function domandeKana(pool,n,vecchi){
    const pick=mix(pool).slice(0,n), extra=mix(vecchi||[]).slice(0,Math.round(n*.35));
    const tutti=pool.concat(vecchi||[]), uniq=a=>{ const s=new Set(); return a.filter(v=>!s.has(v.r)&&s.add(v.r)); };
    return mix(pick.concat(extra)).map((v,i)=>{
      const altri=mix(uniq(tutti.filter(x=>x.r!==v.r&&x.g===v.g))).slice(0,3);
      const ascolto=i%3===2&&v.a;
      return ascolto?{tipo:"ascolto",v,opts:mix([v].concat(altri)).map(x=>x.c),giusta:v.c}
        :{tipo:"leggi",v,opts:mix([v].concat(altri)).map(x=>x.r),giusta:v.r}; });
  }
  function domandeKanji(kjs,vecchi){
    const glo=c=>gloss(KJ[c][1]);
    const tuttiK=kjs.concat(vecchi||[]), ws=BANK.filter(b=>kjs.some(c=>b.k.includes(c))), tw=BANK.filter(b=>tuttiK.some(c=>b.k.includes(c)));
    const q=[];
    mix(kjs).forEach(c=>{ q.push({tipo:"kanji",c,opts:mix([glo(c)].concat(mix(Object.keys(KJ).filter(x=>KJ[x][0]>0&&x!==c&&glo(x)!==glo(c)).map(glo)).slice(0,3))),giusta:glo(c)}); });
    mix(ws).slice(0,4).forEach(b=>{ q.push({tipo:"lettura",b,opts:mix([b.r].concat(mix(tw.filter(x=>x.r!==b.r).map(x=>x.r)).slice(0,3))),giusta:b.r}); });
    mix(ws).slice(0,3).forEach(b=>{ q.push({tipo:"significato",b,opts:mix([b.k].concat(mix(tw.filter(x=>x.k!==b.k).map(x=>x.k)).slice(0,3))),giusta:b.k}); });
    mix(vecchi||[]).slice(0,2).forEach(c=>{ q.push({tipo:"kanji",c,opts:mix([glo(c)].concat(mix(Object.keys(KJ).filter(x=>KJ[x][0]>0&&x!==c).map(glo)).slice(0,3))),giusta:glo(c)}); });
    return mix(q).slice(0,12);
  }
  function nuovoQuiz(l){
    let qs=[];
    if(l.tipo==="kana") qs=domandeKana(kanaDi(l),12,kanaImparati(l.scr,l.id));
    else if(l.tipo==="verifica") qs=domandeKana(K().filter(v=>v.g===l.scr&&!v.storico&&v.tipo!=="chouon"&&v.tipo!=="sokuon"),24,[]);
    else if(l.tipo==="salto") qs=domandeKana(K().filter(v=>v.g==="hiragana"&&!v.storico&&v.tipo!=="sokuon"),20,[])
      .concat(domandeKana(K().filter(v=>v.g==="katakana"&&!v.storico&&v.tipo!=="chouon"&&v.tipo!=="sokuon"),20,[]));
    else if(l.tipo==="ripkana"){ const ks=new Set(kanaDovuti()); qs=domandeKana(K().filter(v=>ks.has(v.c)).slice(0,20),20,[]); }
    else if(l.tipo==="verkanji"){ const kj=Object.keys(KJ).filter(c=>KJ[c][0]===l.vol+1); qs=domandeKanji(mix(kj).slice(0,8),[]); }
    else { const prima=[]; for(const x of tutte()){ if(x.id===l.id) break; if(x.tipo==="kanji") prima.push(...x.kj); } qs=domandeKanji(l.kj,prima); }
    quiz={qs,i:0,ok:0,risp:null,sbagliate:[]};
  }
  function esercizio(l){
    if(!quiz) nuovoQuiz(l);
    const Q=quiz;
    if(!Q.qs.length) return '<p class="tie">Non ci sono abbastanza elementi per un esercizio.</p>';
    if(Q.i>=Q.qs.length){
      const pct=Math.round(100*Q.ok/Q.qs.length), soglia=l.tipo==="salto"?90:80, ok=pct>=soglia;
      return '<div class="mi-esito" role="status"><p class="mi-pct">'+pct+'%</p><p>'+Q.ok+' risposte giuste su '+Q.qs.length+'. '+
        (ok?(l.tipo==="salto"?"Il kana lo sai: l'unità 0 è chiusa, si parte dai kanji.":"Lezione superata.")
          :"Per superarla serve almeno il "+soglia+"%: "+(l.tipo==="salto"?"conviene fare l'unità 0, almeno di corsa.":"ripeti l'esercizio quando vuoi; puoi anche andare avanti."))+'</p>'+
        (Q.sbagliate.length?'<p class="pm">Da rivedere: <span class="jp">'+Q.sbagliate.map(esc).join(" · ")+'</span></p>':"")+
        '<div class="bar"><button class="btn quiet" data-mi="rifai">Rifai</button><button class="btn" data-mi="chiudi" data-ok="'+(ok?1:0)+'" data-pct="'+pct+'">'+
        (ok||l.tipo==="ripkana"?"Continua":"Torna al percorso")+'</button></div></div>';
    }
    const q=Q.qs[Q.i], fatta=Q.risp!=null;
    let dom="";
    if(q.tipo==="leggi") dom='<p class="mi-q">Come si legge?</p><p class="mi-big jp" lang="ja">'+esc(q.v.c)+'</p>';
    if(q.tipo==="ascolto") dom='<p class="mi-q">Quale kana senti?</p><p><button class="btn quiet" data-ks="'+esc(q.v.c)+'">▶ Ascolta</button></p>';
    if(q.tipo==="kanji") dom='<p class="mi-q">Che cosa vuol dire?</p><p class="mi-big jp" lang="ja">'+esc(q.c)+'</p>';
    if(q.tipo==="lettura") dom='<p class="mi-q">Come si legge?</p><p class="mi-big jp" lang="ja">'+esc(q.b.k)+'</p>';
    if(q.tipo==="significato") dom='<p class="mi-q">Quale parola vuol dire «'+esc(q.b.m)+'»?</p>';
    const jpOpt=q.tipo==="ascolto"||q.tipo==="lettura"||q.tipo==="significato";
    return '<p class="mi-cont" aria-live="polite">'+(Q.i+1)+' di '+Q.qs.length+'</p>'+dom+'<div class="opts mi-opts">'+q.opts.map(o=>{
      const st=fatta?(o===q.giusta?" good":o===Q.risp?" bad":""):"";
      return '<button class="opt'+st+'" data-o="'+esc(o)+'"'+(fatta?" disabled":"")+'>'+(jpOpt?'<span class="jp" lang="ja">'+esc(o)+'</span>':esc(o))+'</button>'; }).join("")+'</div>'+
      (fatta?'<div class="fb" role="status">'+(Q.risp===q.giusta?"Giusto.":"La risposta è "+esc(q.giusta)+"."+(SHIORI.pronta()?' <button class="btn quiet sh-perche" data-mi="perche">Perché? Chiedi a Shiori</button><div class="sh-out" id="mi_sh"></div>':""))+
        (q.v&&q.v.oi?' <small>'+esc(q.v.c)+': '+esc(q.v.oi)+'</small>':"")+'</div><div class="bar"><span></span><button class="btn" id="mi_next">Avanti</button></div>':"");
  }
  function rispondi(o){
    const Q=quiz, q=Q.qs[Q.i]; if(!q||Q.risp!=null) return;
    Q.risp=o; const ok=o===q.giusta; if(ok) Q.ok++; else Q.sbagliate.push(q.v?q.v.c:q.c||q.b.k);
    if(q.v) segnaKana(q.v.c,ok);
    try{ SHIORI.segna(q.v?q.v.c:(q.c||q.b.k),ok,q.v?"kana":"kanji"); }catch(e){}
    if(q.v) suono(q.v);
    salva(); draw();
  }

  /* ---------- disegno e comandi ---------- */
  function nav(){
    if(page==="lez") return "";
    return '<div class="rail" id="mi_nav">'+[["oggi","Oggi"],["mappa","Tutto il percorso"]].map(([p,t])=>
      '<button class="pill" data-p="'+p+'" aria-pressed="'+(page===p)+'">'+t+'</button>').join("")+'</div>';
  }
  function wireNav(){ const r=$("mi_nav"); if(r) r.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>{ page=b.dataset.p; setView("michi"); }); }
  function draw(){
    const app=$("app");
    if(!prepara()){ app.innerHTML='<section class="panel glass mi"><h1>道</h1><p class="kicker dots">Preparo il percorso</p></section>'; return; }
    if(page==="lez"&&cur) app.innerHTML=vistaLezione();
    else if(page==="mappa") app.innerHTML='<section class="panel glass mi"><h1>Tutto il percorso</h1><p class="kicker">ogni lezione si può aprire: '+
      'l\'ordine è un consiglio, non un obbligo</p>'+mappa(false)+'</section>';
    else app.innerHTML=vistaOggi();
    $("foot").textContent=page==="lez"?"":"Il percorso usa le sezioni di Oku: quando ti manda altrove, torni qui con 道.";
    wire(app);
  }
  function apri(id){ const l=trova(id); if(!l) return; cur=l; passo=0; quiz=null; page="lez"; setView("michi"); }
  function chiudi(ok,pct){
    const p=P();
    if(cur.tipo==="salto"){ if(ok) curricolo()[0].lez.forEach(l=>{ p.fatto[l.id]=p.fatto[l.id]||Date.now(); });
      K().filter(v=>!v.storico).forEach(v=>{ if(!p.kb[v.c]) p.kb[v.c]={b:ok?3:0,t:oggi()+(ok?4:0)}; }); }
    else if(cur.tipo!=="ripkana"){
      if(pct!=null) p.voto[cur.id]=Math.max(pct,p.voto[cur.id]||0);
      /* l'esercizio superato a metà lezione (kana: poi le parole) porta al passo dopo */
      if(ok&&passo<passi(cur).length-1){ salva(); passo++; quiz=null; draw(); scrollTo({top:0,behavior:"instant"}); return; }
      if(ok) p.fatto[cur.id]=Date.now(); }
    salva();
    const nx=ok&&cur.tipo!=="ripkana"&&cur.tipo!=="salto"?prossima():null;
    if(nx&&nx.u.id===cur.u.id){ apri(nx.id); return; }
    page="oggi"; cur=null; quiz=null; setView("michi");
  }
  function wire(app){
    app.querySelectorAll("[data-mi]").forEach(b=>b.onclick=()=>{
      const a=b.dataset.mi;
      if(a==="apri") return apri(b.dataset.id);
      if(a==="home"){ page="oggi"; cur=null; quiz=null; return setView("michi"); }
      if(a==="avanti"){ passo++; quiz=null; return draw(), scrollTo({top:0,behavior:"instant"}); }
      if(a==="indietro"){ passo=Math.max(0,passo-1); quiz=null; return draw(); }
      if(a==="fine") return chiudi(true,null);
      if(a==="rifai"){ quiz=null; return draw(); }
      if(a==="chiudi") return chiudi(b.dataset.ok==="1",+b.dataset.pct);
      if(a==="ripcarte") return setView("esercizi");
      if(a==="perche"){ const q=quiz.qs[quiz.i]; b.disabled=true;
        const dom={leggi:"come si legge il kana ",ascolto:"quale kana corrisponde al suono di ",kanji:"che cosa vuol dire il kanji ",
          lettura:"come si legge la parola ",significato:"quale parola vuol dire "}[q.tipo]+(q.v?q.v.c:q.c||(q.tipo==="significato"?"«"+q.b.m+"»":q.b.k));
        return SHIORI.perche({domanda:dom,giusta:q.giusta,data:quiz.risp},$("mi_sh")); }
      if(a==="ripkana"){ cur={id:"ripkana",t:"Ripasso dei kana",tipo:"ripkana",u:{id:"r",n:"〇",t:"Ripasso",lez:[{id:"ripkana"}]}}; passo=0; quiz=null; page="lez"; return setView("michi"); }
      if(a==="salto"){ cur={id:"salto",t:"Verifica del kana",tipo:"salto",u:{id:"s",n:"〇",t:"Il kana",lez:[{id:"salto"}]}}; passo=0; quiz=null; page="lez"; return setView("michi"); }
      if(a==="volume"){ try{ VO.go(cur.vol); }catch(e){} return setView("leggere"); }
      if(a==="leggi"){ try{ BK.go("letture",{src:"aozora",q:b.dataset.q,open:0}); }catch(e){} return setView("bunka"); }
    });
    app.querySelectorAll("[data-o]").forEach(b=>b.onclick=()=>rispondi(b.dataset.o));
    const nx=$("mi_next"); if(nx){ nx.onclick=()=>{ quiz.i++; quiz.risp=null; draw(); }; try{ nx.focus({preventScroll:true}); }catch(e){} }
    app.querySelectorAll("[data-ks]").forEach(b=>b.onclick=()=>suono(K().find(v=>v.c===b.dataset.ks)));
    app.querySelectorAll("[data-say]").forEach(b=>b.onclick=()=>{ try{ SAY.say(b.dataset.say); }catch(e){} });
    app.querySelectorAll("[data-mt]").forEach(b=>b.onclick=()=>{ const v=K().find(x=>x.c===b.dataset.mt), box=b.nextElementSibling; if(!v||!v.t) return;
      box.innerHTML=v.t.map(P0=>'<svg class="dz-sv" viewBox="0 0 109 109" role="img" aria-label="Ordine dei tratti di '+esc(v.c)+'">'+
        P0.map(d=>'<path class="gh" d="'+esc(d)+'"/>').join("")+P0.map((d,i)=>'<path d="'+esc(d)+'" style="animation-delay:'+(i*.55).toFixed(2)+'s"/>').join("")+'</svg>').join(""); });
    try{ KJWIRE(app); }catch(e){}
    try{ SHIORI.wire(app.querySelector(".sh")); }catch(e){}
  }
  const valido=s=>s==="oggi"||s==="mappa";
  function go(s){ if(s==="oggi"||s==="mappa"){ page=s; cur=null; quiz=null; } else if(trova(s)){ cur=trova(s); passo=0; quiz=null; page="lez"; } }
  return {nav,wireNav,draw,go,valido:s=>valido(s)||!!(caricati()&&trova(s)),sub:()=>page==="lez"&&cur&&/^[a-z0-9]+$/.test(cur.id)?cur.id:page,
    prossima,apri,curricolo,corrente:()=>page==="lez"&&cur&&cur.u&&/^u/.test(cur.u.id)?cur:null,
    /* per l'admin: tutte le lezioni fatte e il kana maturo */
    sblocca(){ const p=P(); tutte().forEach(l=>{ p.fatto[l.id]=p.fatto[l.id]||Date.now(); });
      K().forEach(v=>{ if(!v.storico) p.kb[v.c]={b:5,t:oggi()+16}; }); salva(); },
    _giusta:()=>quiz&&quiz.qs[quiz.i]?quiz.qs[quiz.i].giusta:null};   /* per le prove automatiche */
})();
