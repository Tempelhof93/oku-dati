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
  return String(s||"").split("\n").map(line=>line.replace(/\[([^|\]]+)\|([^\]]+)\]|([^\[]+)/g,
    (m,a,b,c)=>c!==undefined?esc(c):'<ruby>'+esc(a)+'<rt>'+esc(b)+'</rt></ruby>')).join("<br>");
}

/* ===================== 文化 — stagioni, canzoni, temi ===================== */
const BK=(function(){
  let page="stagioni", open=null, tema=null, q="", shown=60;
  const NOMI={cucina:"cucina","feste-calendario":"feste e calendario",dialetti:"dialetti",musica:"musica",
    "mito-folklore":"miti e creature",storia:"storia",architettura:"architettura","bonsai-giardino":"bonsai e giardini",
    "arti-tradizionali":"arti tradizionali",abbigliamento:"abiti","simboli-stemmi":"stemmi e simboli",
    "budo-giochi":"arti marziali e giochi","filosofia-religione":"filosofia e religione",poesia:"poesia",
    "manga-anime":"manga e animazione","scrittura-calligrafia":"scrittura e calligrafia",origami:"origami",
    onomatopee:"onomatopee",proverbi:"proverbi",yojijukugo:"四字熟語",keigo:"keigo",arcaismi:"arcaismi",
    gergo:"gergo e parlato",contatori:"contatori",kigo:"kigo, parole delle stagioni"};
  const PAGES=[["stagioni","季節 stagioni"],["canzoni","歌 canzoni"],["temi","テーマ temi"]];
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
      '<p class="foot">Testi di pubblico dominio da Aozora Bunko (青空文庫) e Wikisource, con i furigana originali.</p>');
    wireList(list.length);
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
    if(page==="stagioni") stagioni(); else if(page==="canzoni") canzoni(); else temi();
    try{ SAY.wire($("app")); linkAll($("app")); }catch(e){}
  }
  return {nav,wireNav,draw};
})();

