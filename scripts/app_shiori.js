/* ===================== 栞 Shiori — la sensei digitale =====================
   Il segnalibro che tiene il segno di dove sei arrivato. Due livelli:
   - ogni giorno, in «Oggi», un messaggio costruito dai progressi (ripassi, errori ricorrenti, assenze, verifiche):
     non usa l'intelligenza artificiale, quindi è sempre disponibile e gratuito;
   - «Chiedi a Shiori» e «Perché?»: Claude, con il contesto di dove sei nel percorso (su claude.ai senza chiave;
     sul sito con la chiave in «Dati e dispositivi»).
   Taccuino in ST.d().shiori = {err:{voce:{n,t,tipo,ok}}, chat:[[ruolo,testo,t]], visto}: viaggia con l'account.
   © 2026 Giorgio Berti — tutti i diritti riservati. */
const SHIORI=(function(){
  let sample=null; try{ USE("sample").then(x=>{ sample=x; if(view==="michi") try{ ridisegnaCard(); }catch(e){} }); }catch(e){}
  const DAY=864e5, oggi=()=>Math.floor(Date.now()/DAY);
  const T=()=>{ const d=ST.d(); if(!d.shiori||typeof d.shiori!=="object") d.shiori={};
    const s=d.shiori; s.err=s.err||{}; s.chat=Array.isArray(s.chat)?s.chat:[]; return s; };
  const pronta=()=>!!sample;

  /* ---------- il segno: un cerchio d'inchiostro, il carattere 栞 e un nastro rosso ---------- */
  const SEGNO='<svg class="sh-segno" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="30" r="26" class="sh-c"/>'+
    '<path d="M42 44 L42 62 L47 57 L52 62 L52 40" class="sh-n"/><text x="32" y="41" text-anchor="middle" class="sh-k">栞</text></svg>';

  /* ---------- il taccuino ---------- */
  function segna(voce,ok,tipo){
    const s=T(), e=s.err[voce];
    if(!ok){ const x=e||{n:0,ok:0}; x.n++; x.ok=0; x.t=Date.now(); x.tipo=tipo||x.tipo||""; s.err[voce]=x; }
    else if(e){ e.ok=(e.ok||0)+1; if(e.ok>=3) delete s.err[voce]; }
    try{ CAL.segna(); }catch(err){}
  }
  const deboli=(tipo)=>Object.entries(T().err).filter(([,v])=>!tipo||v.tipo===tipo).sort((a,b)=>b[1].n-a[1].n||b[1].t-a[1].t).map(([k])=>k);
  function giorniStudio(){ const d=ST.d(), A=d.days||{}, B=d.dzd||{}; return new Set(Object.keys(A).concat(Object.keys(B)).map(Number)); }
  function assenza(){ const g=[...giorniStudio()].filter(x=>x<oggi()); return g.length?oggi()-Math.max(...g):null; }
  function serie(){ const g=giorniStudio(); let t=oggi(), n=0; if(!g.has(t)) t--; while(g.has(t)){ n++; t--; } return n; }

  /* ---------- il messaggio del giorno, a regole ---------- */
  function ora(){ const h=new Date().getHours(); return h<11?["おはようございます","buongiorno"]:h<18?["こんにちは","buon pomeriggio"]:["こんばんは","buonasera"]; }
  const jp=(j,it)=>'<span class="jp" lang="ja">'+j+'</span>'+(ROMA.on()?' <small class="ro">'+esc(ROMA.to(j))+'</small>':"")+' <small>('+it+')</small>';
  function messaggio(){
    const d=ST.d(), p=d.prof||{}, pc=d.pc||{}, fatto=pc.fatto||{}, nome=p.name?esc(String(p.name).split(" ")[0]):"";
    const nFatte=Object.keys(fatto).length, nx=MICHI.prossima(), kd=Object.values(pc.kb||{}).filter(v=>v.t<=oggi()).length;
    let S=null; try{ S=EX.stat(); }catch(e){}
    const righe=[], [ja,it]=ora(); let chiusa=null;
    if(!nFatte&&!Object.keys(T().err).length){
      righe.push(jp("はじめまして","piacere")+(nome?", "+nome:"")+". Sono Shiori: il mio nome vuol dire «segnalibro». Tengo il segno di dove sei "+
        "arrivato e ogni giorno ti dico da dove riprendere.");
      righe.push("Si comincia dal principio: come funziona la scrittura giapponese, poi l'hiragana, cinque segni alla volta. "+
        "Una lezione al giorno basta; meglio poco e ogni giorno che tanto una volta alla settimana.");
      chiusa=["よろしくおねがいします","conto su di te"];
    } else {
      righe.push(jp(ja,it)+(nome?", "+nome:"")+".");
      const ass=assenza();
      if(ass!=null&&ass>=3&&!giorniStudio().has(oggi())){ righe.push("Sono passati "+ass+" giorni dall'ultima volta. Prima un ripasso breve: "+
        "quello che avevi fissato si riprende in pochi minuti, se non lo si lascia andare oltre."); chiusa=["おかえりなさい","bentornato"]; }
      const sr=serie(); if(sr>=3) righe.push(sr+" giorni di fila. È questo, più del talento, che fa imparare una lingua.");
      if(kd) righe.push("Hai <b>"+kd+" kana</b> da ripassare oggi: due minuti, e si va avanti.");
      const ld=MICHI.dovute(); if(ld) righe.push("Tornano <b>"+ld+(ld===1?" lezione":" lezioni")+"</b> che avevi superato: un ripasso breve, prima della lezione nuova.");
      if(S&&S.due) righe.push("Ci sono anche <b>"+S.due+" carte</b> dei volumi in scadenza, negli Esercizi.");
      const dk=deboli("kana").slice(0,3);
      if(dk.length) righe.push("Nel mio taccuino: ti confondi con <span class=\"jp\">"+dk.map(esc).join(" · ")+"</span>. Le riprendo nei ripassi finché "+
        "non le indovini tre volte di fila.");
      const dj=deboli("kanji").slice(0,3);
      if(dj.length) righe.push("Da rivedere fra i kanji: <span class=\"jp\">"+dj.map(esc).join(" · ")+"</span>.");
      const v=Object.entries(pc.voto||{}).filter(([id])=>!fatto[id]).sort((a,b)=>a[1]-b[1])[0];
      if(v){ const l=(MICHI.curricolo().flatMap(u=>u.lez)).find(x=>x.id===v[0]);
        if(l) righe.push("L'ultima verifica di «"+esc(l.t)+"» si è fermata al "+v[1]+"%: rifalla prima di andare avanti, ora la sai meglio."); }
      if(fatto.hver&&!fatto.k1) righe.push("L'hiragana è tuo. Il katakana ha gli stessi suoni: andrà più veloce.");
      if(fatto.kver&&!fatto.v1l1) righe.push("Il kana è finito: da qui in poi i kanji, sei per lezione, con le parole che li usano.");
      if(fatto.v8let&&!fatto.n4u1l1) righe.push("Gli otto volumi sono finiti: l'N5 è alle spalle. Da qui le lezioni hanno più parole e più grammatica; "+
        "quelle che superi tornano da sole in ripasso, sempre più di rado.");
      if(nx) righe.push("Oggi: <b>"+esc(nx.t)+"</b>.");
      if(!chiusa) chiusa=dk.length||dj.length?["ゆっくりでいいですよ","con calma va bene"]:sr>=3?["よくできました","ben fatto"]:["がんばって","forza"];
    }
    return righe.map(r=>"<p>"+r+"</p>").join("")+'<p class="sh-chiusa">'+jp(chiusa[0],chiusa[1])+'</p>';
  }

  /* ---------- il bilancio della settimana ---------- */
  function bilancio(){
    const d=ST.d(), pc=d.pc||{}, sett=Date.now()-7*DAY, l=MICHI.curricolo().flatMap(u=>u.lez);
    const fatte=Object.entries(pc.fatto||{}).filter(([,t])=>t>=sett).map(([id])=>(l.find(x=>x.id===id)||{}).t).filter(Boolean);
    const g=[...giorniStudio()].filter(x=>x>oggi()-7).length;
    let h='<p><b>La settimana.</b> Hai studiato '+g+(g===1?" giorno":" giorni")+" su sette"+(fatte.length?", e chiuso "+fatte.length+
      (fatte.length===1?" lezione":" lezioni")+": "+fatte.map(esc).join("; ")+".":", senza chiudere lezioni nuove.")+'</p>';
    const db=deboli().slice(0,6);
    h+=db.length?'<p>Restano da sistemare: <span class="jp">'+db.map(esc).join(" · ")+'</span>.</p>':'<p>Nel taccuino non ci sono errori aperti.</p>';
    h+='<p>'+(g>=5?"Il ritmo è giusto: continua così.":g>=2?"Prova ad aggiungere qualche giorno, anche solo con il ripasso: dieci minuti al giorno valgono più di un'ora la domenica.":
      "Ripartiamo piano: un ripasso e una lezione, oggi.")+'</p>';
    return h;
  }

  /* ---------- con Claude ---------- */
  function contesto(){
    const d=ST.d(), p=d.prof||{}, pc=d.pc||{}, fatto=pc.fatto||{}, U=MICHI.curricolo();
    const fatte=U.flatMap(u=>u.lez).filter(l=>fatto[l.id]);
    const kanji=[...new Set(fatte.filter(l=>l.kj).flatMap(l=>l.kj))];
    const scritture=fatto.kver?"conosce hiragana e katakana":fatto.hver?"conosce l'hiragana, il katakana non ancora":
      fatte.some(l=>l.tipo==="kana")?"sta imparando l'hiragana ("+fatte.filter(l=>l.tipo==="kana").map(l=>l.t).join("; ")+")":"non conosce ancora il kana";
    const nx=MICHI.prossima(), cur=MICHI.corrente();
    let perche=p.why||""; try{ const w=WHY.find(x=>x[0]===p.why); if(w) perche=w[1]; }catch(e){}
    return ["Nome: "+(p.name||"non indicato")+". Livello scelto: N"+(p.lv||5)+".",
      perche?"Studia per: "+perche+".":"", p.note?"Di sé ha scritto: «"+String(p.note).slice(0,300)+"».":"",
      "Scritture: "+scritture+".",
      kanji.length?"Kanji già studiati nel percorso ("+kanji.length+(kanji.length>400?", gli ultimi 400":"")+"): "+kanji.slice(-400).join(""):"Nessun kanji studiato nel percorso.",
      "Lezioni completate: "+fatte.length+(fatte.length?" (ultime: "+fatte.slice(-4).map(l=>l.t).join("; ")+")":"")+".",
      cur?"Adesso è nella lezione: «"+cur.t+"».":nx?"Prossima lezione: «"+nx.t+"».":"",
      deboli().length?"Errori ricorrenti nel taccuino: "+deboli().slice(0,8).join(", ")+".":""].filter(Boolean).join("\n");
  }
  const PERSONA="Sei Shiori (栞, «segnalibro»), l'insegnante di giapponese digitale dell'app Oku, per studenti italiani. "+
    "Non sei una persona e non fingi di esserlo. Parli in italiano, con frasi brevi e chiare, calda ma esigente come una buona "+
    "insegnante giapponese. Regole: (1) Adatta tutto al punto in cui è lo studente: negli esempi usa solo kana e kanji che conosce; "+
    "se ti serve altro, aggiungi la lettura in kana fra parentesi e, se non conosce ancora il kana, anche la trascrizione. "+
    "(2) Non inventare letture, accenti o significati: se non sei sicura, dillo. (3) Se lo studente ti chiede la soluzione di un "+
    "esercizio, dai prima un indizio; la risposta solo se insiste. (4) Quando correggi una frase, mostra la versione giusta, "+
    "spiega l'errore in una riga, e per le sfumature consiglia di chiedere conferma a un madrelingua (nel 文通 dell'app). "+
    "(5) Al massimo 120 parole, salvo che lo studente chieda di più. (6) Puoi chiudere con una breve frase giapponese adatta "+
    "al suo livello, con la traduzione. Niente elenchi lunghi, niente markdown pesante.";
  function prompt(domanda,storia){
    const st=(storia||[]).slice(-8).map(([r,t])=>(r==="io"?"Studente: ":"Shiori: ")+t).join("\n");
    return PERSONA+"\n\nCHI È E DOVE È ARRIVATO LO STUDENTE:\n"+contesto()+(st?"\n\nLA CONVERSAZIONE FINORA:\n"+st:"")+
      "\n\nNUOVO MESSAGGIO DELLO STUDENTE:\n"+domanda+"\n\nRispondi come Shiori.";
  }
  const errTesto=e=>({not_granted:"Per parlare con me qui serve il permesso di usare Claude (su claude.ai) o una chiave in «Dati e dispositivi» (sul sito).",
    rate_limited:"Troppe domande ravvicinate: riprova fra poco.",session_expired:"La sessione è scaduta: ricarica la pagina.",cancelled:""}[e&&e.code]||
    "Non sono riuscita a rispondere. Riprova.");
  /* la spiegazione di un errore in un esercizio del percorso */
  async function perche(q,box){
    if(!sample||!box) return;
    box.className="sh-out dots"; box.textContent="Ci penso";
    const p=PERSONA+"\n\nCHI È E DOVE È ARRIVATO LO STUDENTE:\n"+contesto()+"\n\nHa sbagliato questo esercizio del percorso.\nDomanda: "+q.domanda+
      "\nRisposta giusta: "+q.giusta+"\nHa risposto: "+q.data+"\n\nIn due o tre righe: da dove nasce probabilmente l'errore e un modo "+
      "concreto per non ripeterlo (un aggancio visivo, una regola, un confronto). Niente preamboli, non ripetere la domanda.";
    try{ await sample(p,{modelTier:"default",onText:({text})=>{ box.className="sh-out"; box.textContent=text; }}); }
    catch(e){ box.className="sh-out"; box.textContent=errTesto(e); }
  }

  /* ---------- il riquadro in «Oggi» e la conversazione ---------- */
  let aperta=false, attesa=false, bil=false;
  const SPUNTI=[["Dammi un esercizio di scrittura","Dammi un piccolo esercizio di scrittura adatto a me, poi correggimi quando rispondo."],
    ["Spiegami la lezione di oggi","Spiegami in breve la mia prossima lezione: cosa imparo e a cosa fare attenzione."],
    ["Su cosa sono debole?","Guarda il mio taccuino degli errori: su cosa sono debole e come lo sistemo?"],
    ["Fammi tre domande","Fammi tre domande di ripasso su quello che ho studiato, una alla volta."]];
  function card(){
    const s=T();
    let h='<section class="sh" aria-label="Shiori, la tua insegnante">'+SEGNO+'<div class="sh-b"><p class="sh-nome"><b class="jp">栞</b> Shiori '+
      '<small>la tua sensei digitale</small></p><div class="sh-msg" id="sh_msg">'+(bil?bilancio():messaggio())+'</div>'+
      '<div class="sh-az"><button class="btn quiet" data-sh="bil">'+(bil?"Il messaggio di oggi":"Il bilancio della settimana")+'</button>'+
      (pronta()?'<button class="btn" data-sh="chat" aria-expanded="'+aperta+'">'+(aperta?"Chiudi":"Chiedi a Shiori")+'</button>':"")+'</div>';
    if(aperta&&pronta()){
      h+='<div class="sh-chat" id="sh_chat"><div class="sh-log" id="sh_log" aria-live="polite">'+
        (s.chat.length?s.chat.slice(-12).map(([r,t])=>'<p class="sh-'+(r==="io"?"io":"lei")+'">'+esc(t)+'</p>').join(""):
          '<p class="sh-lei">Chiedimi quello che vuoi sul giapponese, o scegli uno spunto qui sotto.</p>')+'</div>'+
        '<div class="chipset chips sh-sp">'+SPUNTI.map(([t],i)=>'<button class="chip" data-sp="'+i+'">'+t+'</button>').join("")+'</div>'+
        '<div class="tfield"><textarea id="sh_q" rows="2" placeholder="Scrivi a Shiori (anche in giapponese)" aria-label="Messaggio per Shiori"></textarea></div>'+
        '<div class="bar"><button class="btn quiet" data-sh="pulisci">Ricomincia</button><button class="btn" data-sh="invia"'+(attesa?" disabled":"")+'>Invia</button></div>'+
        '<p class="pm">Shiori è un\'intelligenza artificiale (Claude): può sbagliare. Le risposte usano quello che hai studiato in Oku.</p></div>';
    }
    return h+'</div></section>';
  }
  function ridisegnaCard(){ const c=document.querySelector(".sh"); if(c){ c.outerHTML=card(); wire(document.querySelector(".sh")); } }
  async function chiedi(testo){
    testo=String(testo||"").trim(); if(!testo||!sample||attesa) return;
    const s=T(); s.chat.push(["io",testo.slice(0,1500),Date.now()]); attesa=true; ridisegnaCard();
    const log=$("sh_log"), p=document.createElement("p"); p.className="sh-lei dots"; p.textContent="Ci penso"; if(log){ log.appendChild(p); log.scrollTop=log.scrollHeight; }
    let fin="";
    try{ fin=await sample(prompt(testo,s.chat.slice(0,-1)),{modelTier:"default",onText:({text})=>{ fin=text; const q=document.querySelector("#sh_log .dots")||p;
      q.className="sh-lei"; q.textContent=text; const l=$("sh_log"); if(l) l.scrollTop=l.scrollHeight; }}); }
    catch(e){ fin=errTesto(e); }
    attesa=false;
    if(fin){ s.chat.push(["lei",String(fin).slice(0,1500),Date.now()]); }
    s.chat=s.chat.slice(-20); try{ ST.save(); }catch(e){}
    ridisegnaCard(); const q=$("sh_q"); if(q) q.focus();
  }
  function wire(root){
    if(!root) return;
    root.querySelectorAll("[data-sh]").forEach(b=>b.onclick=()=>{ const a=b.dataset.sh;
      if(a==="chat"){ aperta=!aperta; ridisegnaCard(); if(aperta){ const q=$("sh_q"); if(q) q.focus(); } }
      if(a==="bil"){ bil=!bil; ridisegnaCard(); }
      if(a==="invia"){ const q=$("sh_q"); chiedi(q&&q.value); }
      if(a==="pulisci"){ T().chat=[]; try{ ST.save(); }catch(e){} ridisegnaCard(); } });
    root.querySelectorAll("[data-sp]").forEach(b=>b.onclick=()=>chiedi(SPUNTI[+b.dataset.sp][1]));
    const q=root.querySelector("#sh_q"); if(q) q.addEventListener("keydown",e=>{ if(e.key==="Enter"&&!e.shiftKey){ e.preventDefault(); chiedi(q.value); } });
    const l=root.querySelector("#sh_log"); if(l) l.scrollTop=l.scrollHeight;
  }
  return {card,wire,segna,perche,pronta,deboli,messaggio,bilancio,contesto,
    _prova:f=>{ sample=f; }};   /* solo per le prove automatiche: una risposta finta al posto di Claude */
})();
