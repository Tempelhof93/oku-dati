/* ===================== la pagina utente: preferenze, sincronizzazione, plancia ===================== */
/* Sul sito (GitHub Pages) esiste OKU_CLAUDE (vedi il blocco prima di USE); su claude.ai no: lì i progressi
   seguono già l'account e Claude è già disponibile, quindi sincronizzazione e chiave non servono. */
const OKU_SITO=typeof OKU_CLAUDE!=="undefined";
const OKU_CONTI=__CONTI__;
const LS={ get:k=>{ try{ return localStorage.getItem(k); }catch(e){ return null; } },
  set:(k,v)=>{ try{ if(v==null) localStorage.removeItem(k); else localStorage.setItem(k,v); }catch(e){} } };

/* preferenze: stanno nel profilo, quindi viaggiano con i progressi */
const OPREF=()=>{ const d=ST.d(); if(!d.prof) d.prof={}; if(!d.prof.pref||typeof d.prof.pref!=="object") d.prof.pref={}; return d.prof.pref; };
const EN_OK=()=>OPREF().en!==false;                 /* l'inglese dove manca la glossa italiana */
const FURI_MODE=()=>OPREF().furi||"sempre";          /* sempre · oltre (solo kanji oltre il tuo livello) · mai */
const VOCE=()=>OPREF().voce||"auto";                 /* auto (umana se c'è) · sintetica · dispositivo */
/* un gruppo di kanji è «noto» se ogni kanji appartiene a un livello fino a quello che studi */
const KANJI_NOTI=s=>{ let lv=5; try{ lv=LV(); }catch(e){}
  return [...s].every(c=>!/[㐀-鿿]/.test(c)||(KJ[c]&&KJ[c][2]>=lv)); };

/* progressi senza niente da perdere: né risposte, né percorso, né dizionario, né glosse, né appunti, né nome */
function OKU_VUOTI(d){
  if(!d) return true;
  const n=o=>o&&typeof o==="object"?Object.keys(o).length:0, sc=d.sc||{}, pc=d.pc||{}, sh=d.shiori||{};
  return !((d.prof||{}).name)&&!d.total&&![d.items,d.srs,d.lex,d.note,d.dz,d.letto,sc.p,sc.k,sc.ac,sc.rv,sc.g,pc.fatto,pc.kb,sh.chat,sh.err].some(n);
}
/* l'ultimo salvataggio, mentre la pagina si chiude. Il browser lo garantisce («keepalive») solo sotto i 64 KB: sopra
   si prova lo stesso senza garanzia. «ok» parte solo se è arrivato: fino ad allora i progressi restano da salvare. */
function OKU_ULTIMO(url,opt,ok){
  let peso=1e9; try{ peso=new Blob([opt.body]).size; }catch(e){}
  try{ fetch(url,Object.assign({},opt,peso<60000?{keepalive:true}:{})).then(r=>{ if(r.ok) ok(); }).catch(()=>{}); }catch(e){}
}
/* ---------- sincronizzazione fra dispositivi: un Gist privato su GitHub ---------- */
const SYNC=(function(){
  const K={tok:"oku_gh_token",gist:"oku_gh_gist",at:"oku_sync_at",who:"oku_gh_login",sp:"oku_sync_sporco",tent:"oku_sync_tentato"}, FILE="oku-progressi.json";
  /* «da salvare» resta scritto anche a pagina chiusa: vale l'istante dell'ultima modifica */
  let dirty=!!LS.get(K.sp), timer=null, applying=false, status="", conflict=null;
  const on=()=>OKU_SITO&&!!(LS.get(K.tok)&&LS.get(K.gist));
  async function gh(path,opt){ opt=opt||{};
    const r=await fetch("https://api.github.com"+path,Object.assign({},opt,{headers:Object.assign({
      "Accept":"application/vnd.github+json","Authorization":"Bearer "+LS.get(K.tok),
      "X-GitHub-Api-Version":"2022-11-28"},opt.body?{"Content-Type":"application/json"}:{})}));
    if(!r.ok){ const e=new Error("GitHub "+r.status); e.status=r.status; throw e; }
    return r.status===204?null:r.json(); }
  const payload=at=>JSON.stringify({app:"oku",v:1,savedAt:at,data:ST.d()});
  async function remote(){
    const g=await gh("/gists/"+LS.get(K.gist)), f=g.files&&g.files[FILE];
    if(!f) throw new Error("file assente nel gist");
    const txt=f.truncated?await (await fetch(f.raw_url)).text():f.content;
    return JSON.parse(txt); }
  const pulito=at=>{ if((+LS.get(K.sp)||0)<=at){ dirty=false; LS.set(K.sp,null); } };
  async function push(mia){
    if(!on()||(conflict&&!mia)) return; const at=Date.now();   /* con una scelta in sospeso non si sovrascrive niente */
    await gh("/gists/"+LS.get(K.gist),{method:"PATCH",body:JSON.stringify({files:{[FILE]:{content:payload(at)}}})});
    LS.set(K.at,String(at)); conflict=null; pulito(at); status="salvato su GitHub alle "+new Date(at).toLocaleTimeString("it-IT",{hour:"2-digit",minute:"2-digit"}); }
  function apply(r){ applying=true; try{ ST.replace(r.data); }finally{ applying=false; }
    LS.set(K.at,String(r.savedAt)); LS.set(K.sp,null); dirty=false; conflict=null;
    status="aggiornato da GitHub ("+new Date(r.savedAt).toLocaleString("it-IT")+")"; }
  async function pull(force){
    const r=await remote(), at=+LS.get(K.at)||0, tent=+LS.get(K.tent)||0;
    if(tent&&r.savedAt===tent){ LS.set(K.at,String(tent)); LS.set(K.tent,null); pulito(tent); if(!dirty) return "pari"; }
    if(!(r.savedAt>(+LS.get(K.at)||0))) return "pari";
    if(dirty&&!force){ conflict=r; status="i progressi qui e su GitHub sono cambiati entrambi: scegli quali tenere"; return "conflitto"; }
    apply(r); try{ setView(view); }catch(e){} return "preso"; }
  async function connect(token){
    LS.set(K.tok,token.trim());
    try{ const u=await gh("/user"); LS.set(K.who,u.login);
      let id=null;
      for(let p=1;p<=5&&!id;p++){ const L=await gh("/gists?per_page=100&page="+p);
        const g=L.find(x=>x.files&&x.files[FILE]); if(g) id=g.id; if(L.length<100) break; }
      if(!id){ const at=Date.now();
        const g=await gh("/gists",{method:"POST",body:JSON.stringify({description:"Oku — progressi (privato, scritto dall'app)",
          public:false,files:{[FILE]:{content:payload(at)}}})}); id=g.id; LS.set(K.at,String(at)); }
      LS.set(K.gist,id);
      /* su un dispositivo che ha già dei progressi si chiede quali tenere, invece di sostituirli */
      dirty=!(+LS.get(K.at))&&!OKU_VUOTI(ST.d()); if(dirty) LS.set(K.sp,String(Date.now()));
      await pull(false); status=status||"collegato"; return u.login;
    }catch(e){ LS.set(K.tok,null); LS.set(K.gist,null); throw e; } }
  function disconnect(){ [K.tok,K.gist,K.at,K.who,K.sp,K.tent].forEach(k=>LS.set(k,null)); status="scollegato"; conflict=null; }
  function touch(){ if(!on()||applying) return; dirty=true; LS.set(K.sp,String(Date.now())); clearTimeout(timer);
    timer=setTimeout(()=>push().catch(e=>{ status="salvataggio su GitHub non riuscito ("+(e.status||e.message)+")"; }),12000); }
  function start(){
    if(!OKU_SITO) return;
    /* ogni salvataggio dei progressi segna «da sincronizzare»: si avvolge ST.save senza toccarne il codice */
    const save0=ST.save; ST.save=function(){ const r=save0.apply(this,arguments); touch(); return r; };
    addEventListener("visibilitychange",()=>{ if(document.visibilityState==="hidden"&&dirty&&on()&&!conflict){
      const at=Date.now(); LS.set(K.tent,String(at)); OKU_ULTIMO("https://api.github.com/gists/"+LS.get(K.gist),{method:"PATCH",
        headers:{"Accept":"application/vnd.github+json","Authorization":"Bearer "+LS.get(K.tok),"Content-Type":"application/json"},
        body:JSON.stringify({files:{[FILE]:{content:payload(at)}}})},()=>{ LS.set(K.at,String(at)); LS.set(K.tent,null); pulito(at); }); } });
    if(on()) pull(false).then(r=>{ if(r==="pari"&&dirty) return push(); }).catch(e=>{ status="GitHub non raggiungibile ("+(e.status||e.message)+")"; });
  }
  return {on,connect,disconnect,push,pull,start,apply,
    who:()=>LS.get(K.who), gist:()=>LS.get(K.gist), last:()=>+LS.get(K.at)||0,
    status:()=>status, conflict:()=>conflict, dirty:()=>dirty};
})();

/* ---------- la plancia: da qui si comanda il resto ---------- */
const PL=(function(){
  const SEZ=[
    ["leggere","Leggere","8 volumi sui kanji dell'N5"],
    ["michi","道 Percorso","la strada passo passo, dal kana ai kanji"],
    ["esercizi","Esercizi","ripasso a ripetizione spaziata"],
    ["lessico","Lessico","nuclei di parole e carta del Giappone"],
    ["ascolto","Ascolto","l'accento che distingue le parole"],
    ["jisho","辞書",OKU_CONTI.parole.toLocaleString("it-IT")+" parole, "+OKU_CONTI.grammatica+" punti di grammatica, esercizi"],
    ["bunka","文化",OKU_CONTI.letture.toLocaleString("it-IT")+" letture, "+OKU_CONTI.canzoni+" canzoni, "+
      OKU_CONTI.dialetti+" dialetti, stagioni, temi"],
    ["legami","縁",OKU_CONTI.kanji.toLocaleString("it-IT")+" kanji e i loro legami"],
    ["mame","豆知識","una curiosità al giorno"]];
  const chip=(k,v,cur,t)=>'<button class="chip'+(cur===v?" on":"")+'" data-pk="'+k+'" data-pv="'+esc(String(v))+'">'+t+'</button>';
  function consolidate(){ const B=ST.d().dz||{}, G=ST.d().dzg||{}, per={};
    Object.entries(B).forEach(([k,n])=>{ if(n>=3){ const g=G[k]||"?"; per[g]=(per[g]||0)+1; } }); return per; }
  function bar(lab,n,tot,extra){ const f=tot?Math.min(1,n/tot):0;
    return '<div class="statrow"><span class="lab">'+lab+'</span><span class="track"><span class="fill" style="width:'+
      (f*100).toFixed(1)+'%"></span></span><span class="val">'+n.toLocaleString("it-IT")+(tot?" / "+tot.toLocaleString("it-IT"):"")+'</span></div>'+(extra||""); }
  function view(){
    const p=(ST.d().prof||{}), lv=p.lv||5, pr=OPREF();
    let S=null; try{ S=EX.stat(); }catch(e){}
    const cons=consolidate(), letti=Object.keys(ST.d().letto||{}).length;
    let h='<section class="panel glass"><h1>'+(p.name?esc(p.name):"Plancia")+'</h1>'+
      '<p class="kicker">da qui decidi cosa ti mostra Oku, e vedi dove sei</p>';
    /* livello: governa 縁, 辞書, 読み物 e gli esercizi */
    h+='<div class="sect">Fin dove studi <small>vale per la mappa 縁, il dizionario, le letture e gli esercizi</small></div>'+
      '<div class="chipset chips">'+LEVELS.map(l=>'<button class="chip'+(lv===l.id?" on":"")+'" data-lv="'+l.id+'"><span class="jp">'+
      l.t+'</span></button>').join("")+'</div>';
    /* oggi */
    h+='<div class="sect">Oggi</div><div class="pl-grid">'+
      /* al primo avvio uno zero sembra una pagina vuota: al suo posto, da dove cominciare */
      (S&&!S.mat&&!S.corso
        ?'<button class="pl-tile pl-via" data-go="esercizi"><small>Ripasso</small><b class="jp">始める</b><span>nessuna carta ancora: '+
          'la prima tappa del cammino ti aspetta →</span></button>'
        :'<button class="pl-tile" data-go="esercizi"><small>Ripasso</small><b>'+(S?(S.due||"✓"):"—")+'</b><span>'+
          (S&&!S.due?"niente da ripassare oggi":"carte da ripassare")+(S&&S.streak?" · "+S.streak+" giorni di fila":"")+'</span></button>')+
      (!Object.keys(ST.d().dz||{}).length
        ?'<button class="pl-tile pl-via" data-go="jisho:lettura"><small>辞書 · N'+lv+'</small><b class="jp">始める</b><span>allenati su lettura '+
          'e accento delle parole N'+lv+' →</span></button>'
        :'<button class="pl-tile" data-go="jisho:lettura"><small>辞書 · N'+lv+'</small><b>'+(cons["n"+lv]||0)+'</b><span>parole consolidate: allenati su lettura e accento</span></button>')+
      '<button class="pl-tile" data-go="bunka:stagioni" id="pl_sk"><small>季節</small><b class="jp">…</b><span>il periodo dell\'anno</span></button>'+
      '<button class="pl-tile" data-go="bunka:letture" id="pl_rd"><small>読み物</small><b>…</b><span>una lettura alla tua portata</span></button>'+
      '</div>';
    /* il calendario: i giorni di studio degli ultimi sei mesi */
    h+='<div class="sect">Il tuo studio <small>gli ultimi sei mesi</small></div>'+CAL.html();
    /* contenuti */
    h+='<div class="sect">Tutte le sezioni</div><div class="pl-grid">'+SEZ.map(([v,t,d])=>
      '<button class="pl-tile pl-sez" data-go="'+v+'"><b class="jp">'+t+'</b><span>'+esc(d)+'</span></button>').join("")+'</div>';
    /* preferenze */
    h+='<div class="sect">Come ti mostro le cose <small>valgono in tutta l\'app e viaggiano con i tuoi progressi</small></div>'+
      '<p class="pm">Dove la glossa italiana non c\'è ancora</p><div class="chipset chips">'+
        chip("en",true,EN_OK(),"mostra l'inglese della fonte")+chip("en",false,EN_OK(),"lascia vuoto")+'</div>'+
      '<p class="pm">Furigana nelle letture e nelle canzoni</p><div class="chipset chips">'+
        chip("furi","sempre",FURI_MODE(),"sempre")+chip("furi","oltre",FURI_MODE(),"solo sui kanji oltre il mio livello")+
        chip("furi","mai",FURI_MODE(),"mai")+'</div>'+
      '<p class="pm">Voce</p><div class="chipset chips">'+
        chip("voce","auto",VOCE(),"registrazioni quando ci sono")+chip("voce","sintetica",VOCE(),"sempre sintetica")+
        chip("voce","dispositivo",VOCE(),"voce del dispositivo")+'</div>'+
      '<p class="pm">Romaji accanto alle letture in kana <small>(Hepburn; non sulle frasi né nei testi)</small></p>'+
      '<div class="chipset chips">'+chip("roma",false,ROMA.on(),"no")+chip("roma",true,ROMA.on(),"sì, piccolo accanto al kana")+'</div>';
    /* progressi */
    h+='<div class="sect">Dove sei</div>'+
      (S?bar("N5 · carte",S.mat,null)+'<p class="pm">'+S.mat+' carte consolidate negli esercizi dei volumi · grado <span class="jp">'+
        S.rank.cur.g+'</span></p>':"")+
      ["n5","n4","n3","n2","n1"].map(g=>bar("辞書 "+g.toUpperCase(),cons[g]||0,OKU_CONTI.gruppi[g]||0)).join("")+
      bar("読み物",letti,OKU_CONTI.letture)+
      '<div class="outs"><button class="cbtn" data-tp="ritratto">Ritratto completo</button>'+
      '<button class="cbtn" data-tp="profilo">Chi sei</button><button class="cbtn" data-tp="scrittoio">Scrittoio</button>'+
      '<button class="cbtn" data-tp="dati">Dati e dispositivi</button><button class="cbtn" id="pl_tour">Rivedi la guida</button></div>';
    if(OKU_SITO&&SYNC.on()) h+='<p class="pm">Sincronizzato con GitHub'+(SYNC.status()?" · "+esc(SYNC.status()):"")+'</p>';
    return h+'</section>';
  }
  function wire(){
    document.querySelectorAll("[data-lv]").forEach(b=>b.onclick=()=>{ const d=ST.d(); if(!d.prof) d.prof={};
      d.prof.lv=+b.dataset.lv; ST.save(); setView("tu"); });
    document.querySelectorAll("[data-pk]").forEach(b=>b.onclick=()=>{ const v=b.dataset.pv;
      OPREF()[b.dataset.pk]=v==="true"?true:v==="false"?false:v; ST.save(); setView("tu"); });
    document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>{ const [v,sub]=b.dataset.go.split(":");
      if(v==="jisho"&&sub){ try{ DZ.go({mode:"esercizio",qkind:sub}); }catch(e){} }
      if(v==="bunka"&&sub){ try{ BK.go(sub); }catch(e){} }
      setView(v); });
    document.querySelectorAll("[data-tp]").forEach(b=>b.onclick=()=>{ TU.go(b.dataset.tp); });
    if($("pl_tour")) $("pl_tour").onclick=()=>{ try{ TOUR.start(); }catch(e){} };
    /* le due caselle che hanno bisogno di dati non ancora caricati si riempiono da sole */
    LOADJS("calendario").then(()=>{ const C=window.OKU_CAL, el=$("pl_sk"); if(!C||!el) return;
      const s=BK.oggi(); if(s) el.querySelector("b").textContent=s.k; el.querySelector("span").textContent=(s.r||"")+" · "+(s.st||""); }).catch(()=>{});
    LOADJS("letture").then(()=>{ const L=window.OKU_LETTURE, el=$("pl_rd"); if(!L||!el) return;
      let lv=5; try{ lv=LV(); }catch(e){}
      const letto=ST.d().letto||{}, x=L.aozora.filter(a=>!letto[a.id]&&a.cov[lv]>=95&&a.c>=1500).sort((a,b)=>a.c-b.c)[0];
      if(x){ el.querySelector("b").textContent=x.t; el.querySelector("b").className="jp";
        el.querySelector("span").textContent=x.a+" · "+x.c+" caratteri"; el.dataset.go="bunka:letture"; } }).catch(()=>{});
  }

  /* ---------- dati e dispositivi ---------- */
  function viewDati(){
    let h='<section class="panel glass"><h1>Dati e dispositivi</h1><p class="kicker">dove stanno i tuoi progressi, e come portarli altrove</p>';
    try{ h+=CONTO.vista(); }catch(e){}
    if(!OKU_SITO){
      h+='<p class="tie">Qui su claude.ai i progressi seguono già il tuo account Claude, e le funzioni con Claude sono già attive. '+
        'La sincronizzazione con GitHub e la chiave personale servono solo sul sito.</p>';
    } else {
      const c=SYNC.conflict();
      h+='<div class="sect">Sincronizzare fra dispositivi <small>con un Gist privato sul tuo GitHub</small></div>';
      if(SYNC.on()){
        h+='<p class="tie">Collegato come <b>'+esc(SYNC.who()||"")+'</b>. I progressi si salvano da soli pochi secondi dopo ogni '+
          'modifica, e all\'apertura dell\'app si prende la versione più recente.'+(SYNC.last()?' Ultimo allineamento: '+
          new Date(SYNC.last()).toLocaleString("it-IT")+'.':'')+'</p>'+
          (SYNC.status()?'<p class="pm" id="sy_st">'+esc(SYNC.status())+'</p>':'<p class="pm" id="sy_st"></p>')+
          (c?'<div class="bar"><button class="btn" id="sy_keep">Tieni quelli di questo dispositivo</button>'+
             '<button class="btn quiet" id="sy_take">Prendi quelli su GitHub</button></div>':'')+
          '<div class="bar"><button class="btn quiet" id="sy_now">Sincronizza ora</button>'+
          '<a class="cbtn" href="https://gist.github.com/'+esc(SYNC.gist()||"")+'" target="_blank" rel="noopener">Il gist</a>'+
          '<button class="btn quiet" id="sy_off">Scollega</button></div>';
      } else {
        h+='<p class="tie">Su questo sito i progressi stanno nel browser del dispositivo. Per averli uguali sul telefono e sul '+
          'computer, Oku può salvarli in un <b>Gist privato</b> del tuo account GitHub: serve un token con il solo permesso '+
          '«gist» (GitHub → Settings → Developer settings → Personal access tokens). Il token resta in questo browser e va '+
          'inserito una volta su ogni dispositivo.</p>'+
          '<div class="tfield"><input id="sy_tok" type="password" autocomplete="off" placeholder="token GitHub (ghp_… o github_pat_…)"></div>'+
          '<div class="bar"><span class="pm" id="sy_st">'+esc(SYNC.status())+'</span><button class="btn" id="sy_go">Collega</button></div>';
      }
      h+='<div class="sect">Claude nell\'app <small>«Perché ho sbagliato», consigli, spiegazioni</small></div>';
      if(OKU_CLAUDE.has()){
        h+='<p class="tie">Una chiave API Anthropic è salvata in questo browser. Le richieste vanno direttamente da qui ad '+
          'Anthropic, a tuo carico (modello Claude Opus 5.5, risposte brevi). Dopo aver cambiato la chiave, ricarica la pagina.</p>'+
          '<p class="pm" id="cl_st"></p><div class="bar"><button class="btn quiet" id="cl_test">Prova</button>'+
          '<button class="btn quiet" id="cl_off">Rimuovi la chiave</button></div>';
      } else {
        h+='<p class="tie">Fuori da claude.ai le funzioni con Claude chiedono una chiave API Anthropic (console.anthropic.com). '+
          'Resta solo in questo browser e le richieste partono da qui, a tuo carico. Senza chiave l\'app funziona lo stesso: '+
          'quei pulsanti semplicemente non compaiono.</p>'+
          '<div class="tfield"><input id="cl_key" type="password" autocomplete="off" placeholder="sk-ant-…"></div>'+
          '<div class="bar"><span class="pm" id="cl_st"></span><button class="btn" id="cl_save">Salva e ricarica</button></div>';
      }
    }
    h+=OFFLINE.view();
    h+='<div class="sect">Esportare e importare <small>un file con tutto: progressi, quaderno, profilo, preferenze</small></div>'+
      '<div class="bar"><button class="btn quiet" id="io_exp">Esporta</button><label class="btn quiet">Importa…'+
      '<input id="io_imp" type="file" accept="application/json,.json" hidden></label></div><p class="pm" id="io_st"></p>'+
      '<div class="sect">Privacy</div><p class="tie">Nessun cookie, nessuna statistica. Dettagli in <a href="PRIVACY.md" '+
      'target="_blank" rel="noopener">PRIVACY.md</a>.</p>';
    return h+'</section>';
  }
  function wireDati(){
    try{ OFFLINE.wire(); }catch(e){}
    try{ CONTO.wire(); }catch(e){}
    const st=(id,t)=>{ const e=$(id); if(e) e.textContent=t; };
    if($("sy_go")) $("sy_go").onclick=async()=>{ const t=$("sy_tok").value.trim(); if(!t){ st("sy_st","Incolla prima il token."); return; }
      st("sy_st","Collego…"); try{ const who=await SYNC.connect(t); st("sy_st","Collegato come "+who); setView("tu"); }
      catch(e){ st("sy_st",e.status===401?"Token non valido.":e.status===404||e.status===403?"Il token non ha il permesso «gist».":"Non riuscito ("+(e.status||e.message)+")."); } };
    if($("sy_now")) $("sy_now").onclick=async()=>{ st("sy_st","Sincronizzo…");
      try{ const r=await SYNC.pull(false); if(r!=="conflitto") await SYNC.push(); setView("tu"); }catch(e){ st("sy_st","Non riuscito ("+(e.status||e.message)+")."); } };
    if($("sy_keep")) $("sy_keep").onclick=async()=>{ try{ await SYNC.push(true); }catch(e){} setView("tu"); };
    if($("sy_take")) $("sy_take").onclick=()=>{ const c=SYNC.conflict(); if(c) SYNC.apply(c); setView("tu"); };
    if($("sy_off")) $("sy_off").onclick=()=>{ SYNC.disconnect(); setView("tu"); };
    if($("cl_save")) $("cl_save").onclick=()=>{ const k=$("cl_key").value.trim();
      if(!/^sk-ant-/.test(k)){ st("cl_st","Non sembra una chiave Anthropic (comincia con sk-ant-)."); return; }
      LS.set("oku_api_key",k); location.reload(); };
    if($("cl_off")) $("cl_off").onclick=()=>{ LS.set("oku_api_key",null); location.reload(); };
    if($("cl_test")) $("cl_test").onclick=async()=>{ st("cl_st","Chiedo a Claude…");
      try{ await OKU_CLAUDE.sample("Rispondi con una sola frase in italiano: come si dice «grazie» in giapponese?",
        {onText:({text})=>st("cl_st",text)}); }
      catch(e){ st("cl_st",e.code==="not_granted"?"Chiave rifiutata.":e.code==="rate_limited"?"Troppe richieste: riprova fra poco.":"Non riuscito: "+(e.message||e)); } };
    if($("io_exp")) $("io_exp").onclick=async()=>{ const name="oku-progressi-"+new Date().toISOString().slice(0,10)+".json";
      const data=JSON.stringify({app:"oku",v:1,exported:new Date().toISOString(),data:ST.d()},null,1);
      const dl=await USE("downloads"); if(dl){ try{ await dl.save({filename:name,data}); st("io_st","File salvato."); return; }catch(e){} }
      st("io_st","Il download non è disponibile qui."); };
    if($("io_imp")) $("io_imp").onchange=e=>{ const f=e.target.files&&e.target.files[0]; if(!f) return;
      f.text().then(t=>{ const o=JSON.parse(t), d=o&&o.data?o.data:o;
        if(!d||typeof d!=="object"||!("items" in d||"srs" in d||"prof" in d)) throw new Error("formato");
        ST.replace(d); st("io_st","Importato."); setTimeout(()=>setView("tu"),600); })
      .catch(()=>st("io_st","Questo file non contiene progressi di Oku.")); };
  }
  return {view,wire,viewDati,wireDati};
})();

