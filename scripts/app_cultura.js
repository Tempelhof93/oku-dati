/* ===================== caricamento a richiesta e furigana (condivisi) ===================== */
const OKU_LOADED={};
function LOADJS(name){
  if(OKU_LOADED[name]) return OKU_LOADED[name];
  return OKU_LOADED[name]=new Promise((ok,ko)=>{ const s=document.createElement("script");
    s.src="dati/"+name+".js"; s.onload=ok;
    s.onerror=()=>{ delete OKU_LOADED[name]; ko(new Error(name)); }; document.head.appendChild(s); });
}
/* «[漢字|かんじ]» → <ruby>; il resto è testo (escapato), gli a capo restano a capo */
function RUBY(s){
  /* la preferenza della plancia: sempre, solo sui kanji oltre il livello che studi, o mai */
  const mode=typeof FURI_MODE==="function"?FURI_MODE():"sempre";
  return String(s||"").split("\n").map(line=>line.replace(/\[([^|\]]+)\|([^\]]+)\]|([^\[]+)/g,
    (m,a,b,c)=>c!==undefined?esc(c):(mode==="mai"||(mode==="oltre"&&KANJI_NOTI(a)))?esc(a):
      '<ruby>'+esc(a)+'<rt>'+esc(b)+'</rt></ruby>')).join("<br>");
}

/* ===================== 文化 — stagioni, canzoni, temi ===================== */
const BK=(function(){
  let page="letture", open=null, tema=null, q="", shown=60;
  const NOMI={cucina:"cucina","feste-calendario":"feste e calendario",dialetti:"dialetti",musica:"musica",
    "mito-folklore":"miti e creature",storia:"storia",architettura:"architettura","bonsai-giardino":"bonsai e giardini",
    "arti-tradizionali":"arti tradizionali",abbigliamento:"abiti","simboli-stemmi":"stemmi e simboli",
    "budo-giochi":"arti marziali e giochi","filosofia-religione":"filosofia e religione",poesia:"poesia",
    "manga-anime":"manga e animazione","scrittura-calligrafia":"scrittura e calligrafia",origami:"origami",
    onomatopee:"onomatopee",proverbi:"proverbi",yojijukugo:"四字熟語",keigo:"keigo",arcaismi:"arcaismi",
    gergo:"gergo e parlato",contatori:"contatori",kigo:"kigo, parole delle stagioni"};
  const PAGES=[["letture","読み物 letture"],["stagioni","季節 stagioni"],["canzoni","歌 canzoni"],
    ["dialetti","方言 dialetti"],["temi","テーマ temi"]];
  let lsrc="aozora", llv=null, llvSeen=null, showEn=false;
  function nav(){
    return '<div class="rail" id="bk_p">'+PAGES.map(([p,t])=>'<button class="pill" data-p="'+p+'" aria-pressed="'+
      (p===page)+'">'+t+'</button>').join("")+'</div>';
  }
  function wireNav(){
    $("bk_p").querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>{
      page=b.dataset.p; open=null; tema=null; q=""; shown=60; setView("bunka"); });
  }
  const panel=(h1,k,body)=>'<section class="panel glass"><h1>'+h1+'</h1>'+(k?'<p class="kicker">'+k+'</p>':"")+body+'</section>';
  function wait(name){
    $("app").innerHTML=panel("文化",'<span class="dots">Carico</span>',"");
    LOADJS(name).then(()=>{ if(view==="bunka") draw(); }).catch(()=>{
      $("app").innerHTML=panel("文化","",'<p class="empty">Non trovo i dati (cartella dati/).</p>'); });
  }

  /* ---------- 季節: dove siamo nell'anno, secondo i 24 節気 e i 72 候 ---------- */
  function startOf(s){ const m=/^(\d+)月(\d+)/.exec(s.d||""); return m?[+m[1],+m[2]]:null; }
  function current(C){
    const now=new Date(), md=[now.getMonth()+1,now.getDate()];
    const le=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&a[1]<=b[1]);
    let cur=null;
    C.sekki.forEach((s,i)=>{ const st=startOf(s); if(st&&le(st,md)&&(!cur||le(startOf(C.sekki[cur]),st))) cur=i; });
    if(cur==null){ /* prima del primo inizio dell'anno: vale l'ultimo periodo cominciato l'anno prima */
      let best=null; C.sekki.forEach((s,i)=>{ const st=startOf(s); if(st&&(!best||le(startOf(C.sekki[best]),st))) best=i; });
      cur=best; }
    const st=startOf(C.sekki[cur]);
    let days=0; if(st){ const y=now.getFullYear(); let d0=new Date(y,st[0]-1,st[1]); if(d0>now) d0=new Date(y-1,st[0]-1,st[1]);
      days=Math.floor((now-d0)/864e5); }
    return {i:cur, ko:Math.max(0,Math.min(2,Math.floor(days/5)))};
  }
  function koOf(C,s){ return C.ko.filter(k=>k.s===s.k); }
  function stagioni(){
    const C=window.OKU_CAL; if(!C) return wait("calendario");
    const cur=current(C), s=C.sekki[cur.i], kos=koOf(C,s), k=kos[cur.ko];
    let h='<div class="bk-now"><div class="bk-sk"><span class="jp">'+esc(s.k)+'</span>'+SAY.btn(s.r||s.k,"inline")+
      '<small>'+esc(s.r||"")+'</small></div><div class="bk-txt"><p class="pm">'+esc(s.st||"")+' · '+
      (s.lon!=null?"sole a "+s.lon+"° · ":"")+esc(s.d||"")+(s.kigo?" · anche kigo":"")+'</p>'+
      (k?'<p class="bk-ko">ora: <b class="jp">'+esc(k.k)+'</b> <small>'+esc(k.r)+'</small><br>'+esc(k.t)+'</p>':"")+
      (s.t?'<p class="bk-wp jp">'+esc(s.t)+'</p>':"")+'</div></div>';
    h+='<div class="sect">I 24 periodi solari e i loro 72 候</div>';
    h+=C.sekki.map((x,i)=>'<button class="dz-row'+(open===i?" on":"")+(i===cur.i?" bk-cur":"")+'" data-i="'+i+'">'+
      '<span class="dz-k">'+esc(x.k)+'</span><span class="dz-r">'+esc(x.r||"")+'</span><span class="dz-m">'+
      esc(x.st||"")+' · '+esc(x.d||"")+'</span></button>'+(open===i?'<div class="dz-card">'+
      koOf(C,x).map(k=>'<p class="pn"><b class="jp">'+esc(k.k)+'</b> <small>'+esc(k.r)+' · '+esc(k.p)+'</small><br>'+
        esc(k.t)+'</p>').join("")+(x.n?'<p class="dz-s">'+esc(x.n)+'</p>':"")+'</div>':"")).join("");
    h+='<div class="sect">雑節 — i giorni di passaggio</div>'+C.zas.map(z=>'<p class="pn"><b class="jp">'+esc(z.k)+'</b> <small>'+
      esc(z.r||"")+'</small><br><span class="jp">'+esc(z.t)+'</span></p>').join("");
    $("app").innerHTML=panel("季節","il calendario delle stagioni: 24 periodi solari (二十四節気), ognuno diviso in tre microstagioni (七十二候)",h+
      '<p class="foot">Date tipiche: il periodo comincia quando il sole raggiunge la longitudine indicata, e varia di un giorno o due da un anno all\'altro. Nomi e letture dei 候 secondo il calendario giapponese (略本暦). Fonte: Wikipedia giapponese, CC BY-SA 4.0.</p>');
    $("app").querySelectorAll(".dz-row").forEach(b=>b.onclick=()=>{ const i=+b.dataset.i; open=open===i?null:i; draw(); });
  }

  /* ---------- 歌: canzoni e filastrocche di pubblico dominio ---------- */
  function canzoni(){
    const Z=window.OKU_CANZ; if(!Z) return wait("canzoni");
    const Q=q.toLowerCase(), list=Z.filter(x=>!q||x.t.includes(q)||x.a.toLowerCase().includes(Q)||x.f.includes(q));
    let h='<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'+
      '<input id="bk_q" type="search" autocomplete="off" placeholder="Cerca titolo, autore o parola" value="'+esc(q)+'"></div>';
    h+=list.slice(0,shown).map((x,i)=>'<button class="dz-row'+(open===i?" on":"")+'" data-i="'+i+'"><span class="dz-k">'+esc(x.t)+
      '</span><span class="dz-r">'+esc(x.a)+'</span><span class="dz-m">'+esc(x.ti)+' · '+Math.round(x.c4)+'% leggibile con N4 e furigana</span></button>'+
      (open===i?'<div class="dz-card"><p class="bk-song">'+RUBY(x.f)+'</p><p class="dz-s">'+esc(x.g)+
        (/旧/.test(x.g)?" — grafia storica: ふ si legge spesso う, ゐ e ゑ sono い ed え":"")+' · '+esc(x.lic)+
        ' · <a href="'+esc(x.u)+'" target="_blank" rel="noopener">fonte</a></p></div>':"")).join("");
    if(list.length>shown) h+='<div class="bar"><span>'+shown+" di "+list.length+'</span><button class="btn quiet" id="bk_more">Altre</button></div>';
    $("app").innerHTML=panel("歌",list.length+" testi interi: 唱歌, 童謡, 民謡, 子守唄 — prima i più leggibili",h+
      '<p class="foot">Tocca un kanji del testo per vederne letture, significato e tratti. Testi di pubblico dominio da Aozora Bunko (青空文庫) e Wikisource, con i furigana originali.</p>');
    wireList(list.length);
  }

  /* ---------- 読み物: testi interi ordinati per quanti kanji conosci ---------- */
  const CAT={edifici:"edifici",persone:"persone",cultura:"cultura",storia:"storia",letteratura:"letteratura",
    titoli:"titoli e cariche",buddhismo:"buddhismo",imperatori:"imperatori","shintō":"shintō",
    "santuari e templi":"santuari e templi",luoghi:"luoghi",famiglie:"famiglie",strade:"strade",
    ferrovie:"ferrovie",scuole:"scuole"};
  function letture(){
    const L=window.OKU_LETTURE; if(!L) return wait("letture");
    let lvNow=5; try{ lvNow=LV(); }catch(e){}
    if(llv==null||llvSeen!==lvNow){ llv=lvNow; llvSeen=lvNow; }   /* segue la plancia finché non scegli qui */
    const letto=ST.d().letto||{};
    const src=L[lsrc]||[], Q=q.toLowerCase();
    const list=src.filter(x=>!q||x.t.includes(q)||(x.a||"").includes(q)||(x.te||"").toLowerCase().includes(Q))
      .slice().sort((a,b)=>(b.cov[llv]-a.cov[llv])||(a.c-b.c));
    let h='<div class="rail" id="bk_src">'+[["aozora","青空文庫 racconti"],["nict","京都 articoli (ja–en)"]].map(([s,t])=>
      '<button class="pill" data-s="'+s+'" aria-pressed="'+(s===lsrc)+'">'+t+'</button>').join("")+'</div>'+
      '<div class="rail" id="bk_lv"><span class="bk-lab">kanji che conosci fino a</span>'+[5,4,3,2,1].map(n=>
      '<button class="pill" data-l="'+n+'" aria-pressed="'+(n===llv)+'">N'+n+'</button>').join("")+'</div>'+
      '<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'+
      '<input id="bk_q" type="search" autocomplete="off" placeholder="Cerca titolo o autore" value="'+esc(q)+'"></div>';
    h+=list.slice(0,shown).map((x,i)=>{ const c=x.cov[llv]||0;
      return '<button class="dz-row bk-li'+(open===i?" on":"")+'" data-i="'+i+'"><span class="dz-k">'+(letto[x.id]?"✓ ":"")+esc(x.t)+'</span>'+
        '<span class="dz-r">'+esc(x.a||CAT[x.cat]||x.cat||"")+'</span><span class="dz-m bk-num"><span class="bk-cov"><i style="width:'+
        Math.round(c)+'%"></i></span><span class="bk-pc">'+Math.round(c)+'%</span><span class="bk-ch">'+x.c.toLocaleString("it-IT")+' caratteri</span></span></button>'+
        (open===i?'<div class="dz-card" id="bk_text"><p class="dz-s dots">Carico il testo</p></div>':""); }).join("");
    if(list.length>shown) h+='<div class="bar"><span>'+shown+" di "+list.length+'</span><button class="btn quiet" id="bk_more">Altri</button></div>';
    $("app").innerHTML=panel("読み物",(lsrc==="aozora"?"racconti per ragazzi di pubblico dominio, con i furigana originali":
      "voci di Wikipedia su Kyoto con la traduzione inglese del NICT, frase per frase")+
      " · prima i testi dove conosci più kanji",h+'<p class="foot">Tocca un kanji del testo per vederne letture, significato e tratti. La percentuale è la quota di kanji del testo che '+
      'appartengono ai livelli fino a quello scelto'+(lsrc==="aozora"?" (quelli con furigana contano come leggibili)":"")+
      '. Fonti: Aozora Bunko (pubblico dominio); NICT, «Japanese-English Bilingual Corpus of Wikipedia\'s Kyoto Articles», CC BY-SA 3.0.</p>');
    $("bk_src").querySelectorAll("[data-s]").forEach(b=>b.onclick=()=>{ lsrc=b.dataset.s; open=null; shown=60; draw(); });
    $("bk_lv").querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{ llv=+b.dataset.l; open=null; shown=60; draw(); });
    wireList(list.length);
    if(open!=null&&list[open]){ const x=list[open];
      LOADJS(x.b).then(()=>{ const T=(window.OKU_TESTI||{})[x.id], box=$("bk_text"); if(!box||!T) return;
        box.innerHTML=lsrc==="aozora"?'<div class="bk-read">'+RUBY(T)+'</div><p class="dz-s">'+esc(x.a)+
          ' · pubblico dominio · <a href="'+esc(x.u)+'" target="_blank" rel="noopener">scheda su Aozora Bunko</a></p>'
          :'<p><button class="btn quiet" id="bk_en">'+(showEn?"Nascondi":"Mostra")+' l\'inglese</button></p><div class="bk-read">'+
           T.map(s=>'<p><span class="jp">'+esc(s[0])+'</span>'+(showEn&&s[1]?'<br><small>'+esc(s[1])+'</small>':"")+'</p>').join("")+
           '</div><p class="dz-s">'+esc(x.te||"")+' · NICT, CC BY-SA 3.0</p>';
        box.insertAdjacentHTML("beforeend",'<div class="bar"><span class="pm">'+(letto[x.id]?"letto il "+
          new Date(letto[x.id]).toLocaleDateString("it-IT"):"")+'</span><button class="btn quiet" id="bk_letto">'+
          (letto[x.id]?"Segna come da leggere":"Segna come letto")+'</button></div>');
        $("bk_letto").onclick=()=>{ const d=ST.d(); if(!d.letto||typeof d.letto!=="object") d.letto={};
          if(d.letto[x.id]) delete d.letto[x.id]; else d.letto[x.id]=Date.now(); ST.save(); draw(); };
        const be=$("bk_en"); if(be) be.onclick=()=>{ showEn=!showEn; draw(); };
        try{ linkAll(box); }catch(e){} }).catch(()=>{}); }
  }

  /* ---------- 方言: registrazioni di parlato dialettale con il giapponese standard accanto ---------- */
  function dialetti(){
    const N=window.OKU_DIALETTI; if(!N) return wait("dialetti");
    const reg=s=>String(s||"").replace(/^[0-9０-９]+/,"").replace(/^[ⅠⅡⅢⅣⅤⅥⅦⅧ]+/,"");
    const list=N.filter(x=>!q||x.t.includes(q)||x.reg.includes(q));
    let h='<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'+
      '<input id="bk_q" type="search" autocomplete="off" placeholder="Cerca luogo o titolo (鹿児島, 京都…)" value="'+esc(q)+'"></div>';
    h+=list.slice(0,shown).map((x,i)=>'<button class="dz-row'+(open===i?" on":"")+'" data-i="'+i+'"><span class="dz-k">'+
      esc(reg(x.reg))+'</span><span class="dz-r">'+x.n+' battute</span><span class="dz-m">'+esc(x.t)+'</span></button>'+
      (open===i?'<div class="dz-card" id="bk_text"><p class="dz-s dots">Carico</p></div>':"")).join("");
    if(list.length>shown) h+='<div class="bar"><span>'+shown+" di "+list.length+'</span><button class="btn quiet" id="bk_more">Altre</button></div>';
    $("app").innerHTML=panel("方言",list.length+" registrazioni di parlato spontaneo da tutto il Giappone, trascritte e riportate in giapponese standard",
      h+'<p class="foot">国立国語研究所 (NINJAL), 『方言談話資料』 e 『方言録音資料シリーズ』, CC BY 4.0. La trascrizione del '+
      'dialetto è fonetica, in caratteri latini; sotto, la stessa battuta in giapponese standard.</p>');
    wireList(list.length);
    if(open!=null&&list[open]){ const x=list[open];
      LOADJS(x.b).then(()=>{ const T=(window.OKU_TESTI||{})[x.id], box=$("bk_text"); if(!box||!T) return;
        box.innerHTML='<div class="bk-dia">'+T.slice(0,120).map(b=>'<p><small>'+esc(b[0])+'</small><br><span class="jp">'+
          esc(b[1])+'</span></p>').join("")+'</div><p class="dz-s">'+esc(x.rac)+' · '+esc(x.lic)+
          ' · <a href="'+esc(x.u)+'" target="_blank" rel="noopener">NINJAL</a></p>'; }).catch(()=>{}); }
  }

  /* ---------- テーマ: le voci raccolte per tema ---------- */
  function temi(){
    const I=window.OKU_TEMI; if(!I) return wait("temi");
    if(!tema){
      $("app").innerHTML=panel("テーマ","voci di Wikipedia e lessico di JMdict, tema per tema",
        '<div class="bk-grid">'+I.slice().sort((a,b)=>(b[1]+b[2])-(a[1]+a[2])).map(([t,v,l])=>
          '<button class="bk-tema" data-t="'+esc(t)+'"><b>'+esc(NOMI[t]||t)+'</b><small>'+
          (v?v+" voci":"")+(v&&l?" · ":"")+(l?l+" parole":"")+'</small></button>').join("")+'</div>');
      $("app").querySelectorAll("[data-t]").forEach(b=>b.onclick=()=>{ tema=b.dataset.t; open=null; q=""; shown=60; draw(); });
      return;
    }
    const T=(window.OKU_TEMA||{})[tema]; if(!T) return wait("tema-"+tema);
    const Q=q.toLowerCase(), v=T.v.filter(x=>!q||x[0].includes(q)||x[1].includes(q)||x[3].includes(q));
    const l=T.l.filter(x=>!q||x[0].includes(q)||x[1].includes(q)||x[2].toLowerCase().includes(Q));
    let h='<p><button class="cbtn back" id="bk_back" aria-label="Tutti i temi">←</button> <b>'+esc(NOMI[tema]||tema)+'</b></p>'+
      '<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'+
      '<input id="bk_q" type="search" autocomplete="off" placeholder="Cerca in questo tema" value="'+esc(q)+'"></div>';
    if(v.length) h+='<div class="sect">Voci ('+v.length+')</div>'+v.slice(0,shown).map((x,i)=>
      '<button class="dz-row'+(open===i?" on":"")+'" data-i="'+i+'"><span class="dz-k">'+esc(x[0])+'</span><span class="dz-r">'+
      esc(x[1])+'</span><span class="dz-m">'+(x[2]?"N"+x[2]:"oltre N1")+'</span></button>'+(open===i?'<div class="dz-card">'+
      '<p class="bk-wp jp">'+esc(x[3])+'</p>'+(x[4]?'<p class="dz-s"><a href="'+esc(x[4])+'" target="_blank" rel="noopener">Wikipedia</a> · CC BY-SA 4.0</p>':"")+
      '</div>':"")).join("");
    if(v.length>shown) h+='<div class="bar"><span>'+shown+" di "+v.length+'</span><button class="btn quiet" id="bk_more">Altre</button></div>';
    if(l.length) h+='<div class="sect">Lessico ('+l.length+')</div><div class="bk-lex">'+l.slice(0,200).map(x=>
      '<p><b class="jp">'+esc(x[0])+'</b> <small>'+esc(x[0]!==x[1]?x[1]:"")+'</small> <span>'+'<i class="dz-en">en</i> '+esc(x[2])+'</span></p>').join("")+'</div>';
    $("app").innerHTML=panel("テーマ","",h);
    $("bk_back").onclick=()=>{ tema=null; q=""; open=null; draw(); };
    wireList(v.length);
  }
  function wireList(n){
    $("app").querySelectorAll(".dz-row").forEach(b=>b.onclick=()=>{ const i=+b.dataset.i; open=open===i?null:i; draw(); });
    const m=$("bk_more"); if(m) m.onclick=()=>{ shown+=120; draw(); };
    const s=$("bk_q"); if(s){ let t=null; s.oninput=e=>{ clearTimeout(t); t=setTimeout(()=>{ q=e.target.value.trim(); open=null; shown=60; draw();
      const n2=$("bk_q"); if(n2){ n2.focus(); n2.setSelectionRange(n2.value.length,n2.value.length); } },300); }; }
  }
  function draw(){
    if(page==="letture") letture(); else if(page==="stagioni") stagioni(); else if(page==="canzoni") canzoni();
    else if(page==="dialetti") dialetti(); else temi();
    try{ SAY.wire($("app")); linkAll($("app")); }catch(e){}
  }
  /* per la plancia: aprire una pagina, e il periodo dell'anno in corso */
  /* dalla ricerca unica: anche un filtro già scritto, la voce da aprire, la fonte delle letture, un tema */
  function go(p,o){ page=p; open=null; tema=null; q=""; shown=60;
    if(o){ if(o.q!=null) q=String(o.q); if(o.open!=null) open=o.open; if(o.src) lsrc=o.src; if(o.tema) tema=o.tema; } }
  function oggi(){ const C=window.OKU_CAL; if(!C) return null; return C.sekki[current(C).i]; }
  return {nav,wireNav,draw,go,oggi,sub:()=>page,nomi:()=>NOMI};
})();

