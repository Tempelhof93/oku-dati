/* ===================== ritocchi dell'interfaccia (UIX) =====================
   Barra in basso sul telefono, indirizzo e tasto Indietro per ogni sezione, scorciatoie da tastiera,
   pillole che mostrano sempre quella attiva, schede che si aprono in vista, dissolvenza fra le sezioni.
   © 2026 Giorgio Berti — tutti i diritti riservati. */
const UIX=(function(){
  const PHONE="(max-width:40rem)";
  const phone=()=>{ try{ return matchMedia(PHONE).matches; }catch(e){ return false; } };
  const calm=()=>{ try{ return matchMedia("(prefers-reduced-motion:reduce)").matches; }catch(e){ return false; } };
  /* nell'ordine della barra in alto: 1–9 sulla tastiera, 0 per il profilo */
  const ORD=["michi","leggere","himo","esercizi","lessico","ascolto","jisho","bunka","legami"];
  const NOME={michi:"道 Percorso",mame:"豆知識",leggere:"Leggere",himo:"紐解く",esercizi:"Esercizi",lessico:"Lessico",ascolto:"Ascolto",
    jisho:"辞書",bunka:"文化",legami:"縁",mame:"豆知識",tu:"Il tuo profilo",tomo:"文通"};
  const BB=[["michi","道","Percorso"],["esercizi","習","Esercizi"],["jisho","辞","Dizionario"],["bunka","文","Cultura"]];
  const ALTRO=[["leggere","Leggere","gli otto volumi sui kanji dell'N5"],["himo","紐解く","ogni kanji sciolto nei suoi pezzi"],["lessico","Lessico","nuclei di parole e carta del Giappone"],
    ["ascolto","Ascolto","l'accento che distingue le parole"],["legami","縁","la mappa dei legami fra i kanji"],
    ["mame","豆知識","una curiosità al giorno"]];
  let last="", popping=false, booted=false;
  const SUBS={tu:["plancia","profilo","ritratto","fuoco","lessico","scrittoio","tomo","dati"],
    bunka:["letture","stagioni","canzoni","dialetti","temi"],
    jisho:["consulta","grammatica","lettura","accento","significato"],legami:["segni","luoghi"],
    leggere:["1","2","3","4","5","6","7","8"]};

  /* ---------- indirizzo: #sezione oppure #sezione-pagina ---------- */
  function sub(v){ const m=MOD[v]; try{ return m&&m.sub?String(m.sub()||""):""; }catch(e){ return ""; } }
  const here=()=>view+(sub(view)?"-"+sub(view):"");
  function sync(){
    if(popping||!booted) return;
    const h=here(); if(location.hash.slice(1)===h) return;
    try{ history.pushState(null,"","#"+h); }catch(e){}
  }
  function goHash(h){
    const [v,s]=String(h||"").split("-"); if(!MOD[v]) return false;
    const ok=SUBS[v]?SUBS[v].includes(s):!!(s&&MOD[v].valido&&MOD[v].valido(s));
    if(ok&&v==="michi"&&MICHI.go) MICHI.go(s);
    if(ok&&v==="tu"&&TU.go){ TU.go(s); return true; }
    if(ok&&v==="legami"&&EN.go){ EN.go(s); return true; }
    if(ok&&v==="leggere"&&VO.go) VO.go(+s-1);
    if(ok&&v==="bunka"&&BK.go) BK.go(s);
    if(ok&&v==="jisho"&&DZ.go) DZ.go(["lettura","accento","significato"].includes(s)?{mode:"esercizio",qkind:s}:{mode:s});
    setView(v); return true;
  }
  function onPop(){
    const h=location.hash.slice(1); if(!h||h===here()) return;
    if(/^amico-/.test(h)){ try{ TOMO.avvio(h); }catch(e){} return; }
    if(/^attiva-/.test(h)){ try{ CONTO.avvio(h); }catch(e){} return; }   /* un invito incollato in una scheda già aperta */
    popping=true; try{ goHash(h); }catch(e){} popping=false;
  }

  /* ---------- pillole: quella attiva sempre in vista, e una sfumatura dove la fila continua ---------- */
  function edges(r){ const m=r.scrollWidth-r.clientWidth;
    r.classList.toggle("ux-fl",m>2&&r.scrollLeft>2); r.classList.toggle("ux-fr",m>2&&r.scrollLeft<m-2); }
  function center(r){
    const a=r.querySelector('[aria-pressed="true"],[aria-selected="true"]'); if(!a) return;
    const rr=r.getBoundingClientRect(), ar=a.getBoundingClientRect();
    if(ar.left<rr.left+8||ar.right>rr.right-8) r.scrollLeft+=(ar.left+ar.width/2)-(rr.left+rr.width/2);
  }
  function rails(force){
    document.querySelectorAll(".rail,.tabs").forEach(r=>{
      if(!r.dataset.ux){ r.dataset.ux="1"; r.addEventListener("scroll",()=>edges(r),{passive:true}); center(r); }
      else if(force) center(r);
      edges(r); });
  }
  let pend=false;
  const later=f=>{ if(pend) return; pend=true; requestAnimationFrame(()=>{ pend=false; f(); }); };

  /* ---------- la scheda aperta in un elenco: in vista sotto la sua riga ---------- */
  function cardInView(){
    const c=document.querySelector("#app .dz-row.on + .dz-card"); if(!c) return;
    const row=c.previousElementSibling, cr=c.getBoundingClientRect();
    const bb=document.querySelector(".botbar"), bottom=bb&&phone()?bb.getBoundingClientRect().top:innerHeight;
    if(cr.top<bottom-40&&cr.bottom<=bottom) return;
    row.scrollIntoView({block:"start",behavior:calm()?"auto":"smooth"});
  }

  /* ---------- barra in basso (telefono) ---------- */
  const DOTS='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></svg>';
  function build(){
    const top=document.querySelector("header.top"); if(!top) return;
    const now=document.createElement("span"); now.className="top-now"; now.id="topNow"; now.setAttribute("aria-hidden","true");
    const tabs=top.querySelector(".tabs"); tabs.after(now);
    const nav=document.createElement("nav"); nav.className="botbar glass"; nav.setAttribute("aria-label","Sezioni");
    nav.innerHTML=BB.map(([v,g,t])=>'<button class="bb" data-bb="'+v+'"><span class="bb-g">'+g+'</span><span class="bb-t">'+t+'</span></button>').join("")+
      '<button class="bb" id="bbMore" aria-expanded="false" aria-controls="bbSheet"><span class="bb-g">'+DOTS+'</span><span class="bb-t">Altro</span></button>'+
      '<div class="bb-sheet glass" id="bbSheet" hidden>'+ALTRO.map(([v,t,d])=>
        '<button class="bb-it" data-bb="'+v+'"><b class="jp">'+t+'</b><span>'+d+'</span></button>').join("")+'</div>';
    document.body.appendChild(nav);
    nav.querySelectorAll("[data-bb]").forEach(b=>b.onclick=()=>{ sheet(false); setView(b.dataset.bb); });
    const more=document.getElementById("bbMore");
    more.onclick=e=>{ e.stopPropagation(); sheet(document.getElementById("bbSheet").hidden); };
    document.addEventListener("click",e=>{ if(!e.target.closest||!e.target.closest(".bb-sheet")) sheet(false); });
  }
  function sheet(on){
    const s=document.getElementById("bbSheet"), m=document.getElementById("bbMore"); if(!s||!m) return;
    if(s.hidden===!on) return;
    s.hidden=!on; m.setAttribute("aria-expanded",String(on));
    if(on){ const f=s.querySelector('[aria-current="page"]')||s.querySelector("button"); f&&f.focus(); }
  }

  /* ---------- scorciatoie (computer) ---------- */
  function keys(on){
    let k=document.getElementById("uxKeys");
    if(!k){ k=document.createElement("div"); k.id="uxKeys"; k.className="ux-keys glass"; k.hidden=true;
      k.setAttribute("role","dialog"); k.setAttribute("aria-modal","true"); k.setAttribute("aria-labelledby","uxKeysT");
      k.innerHTML='<h3 id="uxKeysT">Scorciatoie da tastiera</h3><dl>'+
        '<dt><kbd>/</kbd></dt><dd>cerca in tutta Oku</dd>'+
        '<dt><kbd>1</kbd>–<kbd>4</kbd></dt><dd>negli esercizi: scegli la risposta</dd>'+
        '<dt><kbd>Invio</kbd></dt><dd>negli esercizi: avanti</dd>'+
        ORD.map((v,i)=>'<dt><kbd>'+(i+1)+'</kbd></dt><dd>'+NOME[v]+'</dd>').join("")+
        '<dt><kbd>0</kbd></dt><dd>il tuo profilo</dd>'+
        '<dt><kbd>Alt</kbd> <kbd>←</kbd></dt><dd>indietro, come nel browser</dd>'+
        '<dt><kbd>?</kbd></dt><dd>questo elenco</dd><dt><kbd>Esc</kbd></dt><dd>chiude</dd></dl>'+
        '<button class="btn quiet" id="uxKeysX">Chiudi</button>';
      document.body.appendChild(k);
      document.getElementById("uxKeysX").onclick=()=>keys(false);
      k.addEventListener("click",e=>{ if(e.target===k) keys(false); }); }
    k.hidden=!on; if(on) document.getElementById("uxKeysX").focus();
  }
  function search(){
    if(view!=="jisho"){ try{ DZ.go({mode:"consulta"}); }catch(e){} setView("jisho"); }
    else { const i=document.getElementById("dz_q"); if(!i){ try{ DZ.go({mode:"consulta"}); }catch(e){} setView("jisho"); } }
    let n=0; const t=setInterval(()=>{ const i=document.getElementById("dz_q");
      if(i){ clearInterval(t); i.focus(); i.select&&i.select(); } else if(++n>40) clearInterval(t); },60);
  }
  function onKey(e){
    if(e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey) return;
    const k=document.getElementById("uxKeys");
    if(e.key==="Escape"){ if(k&&!k.hidden){ keys(false); e.preventDefault(); return; }
      const s=document.getElementById("bbSheet"); if(s&&!s.hidden){ sheet(false); document.getElementById("bbMore").focus(); } return; }
    const t=e.target, tag=(t&&t.tagName||"").toLowerCase();
    if(tag==="input"||tag==="textarea"||tag==="select"||(t&&t.isContentEditable)) return;
    try{ if(TOUR.isOn()) return; }catch(err){}
    if(e.key==="?"){ e.preventDefault(); keys(!k||k.hidden); return; }
    if(k&&!k.hidden) return;
    if(document.body.classList.contains("modo-amico")) return;   /* l'amico giapponese vede solo il 文通 */
    if(e.key==="/"){ e.preventDefault(); try{ CERCA.open(); }catch(err){ search(); } return; }
    try{ if(CERCA.isOn()) return; }catch(err){}
    /* negli esercizi le cifre scelgono la risposta, e Invio va avanti */
    const opts=[...document.querySelectorAll("#app .opt")].filter(b=>b.offsetParent);
    if(opts.length&&/^[1-9]$/.test(e.key)){ const b=opts[+e.key-1]; if(b&&!b.disabled){ e.preventDefault(); b.click(); } return; }
    if(e.key==="Enter"){ const a=document.activeElement;
      if(a&&a!==document.body&&a.matches("button,a,summary,[tabindex]:not(#app)")) return;
      const nx=["e_next","e_next2","l_next","o_next","dz_next"].map(id=>document.getElementById(id))
        .find(b=>b&&b.offsetParent&&getComputedStyle(b).visibility!=="hidden"&&!b.disabled);
      if(nx){ e.preventDefault(); nx.click(); } return; }
    if(/^[0-9]$/.test(e.key)){ const v=e.key==="0"?"tu":ORD[+e.key-1]; if(v){ e.preventDefault(); setView(v); } }
  }

  /* ---------- dopo ogni cambio di sezione ---------- */
  function after(v){
    document.querySelectorAll(".botbar [data-bb]").forEach(b=>{
      if(b.dataset.bb===v) b.setAttribute("aria-current","page"); else b.removeAttribute("aria-current"); });
    const more=document.getElementById("bbMore");
    if(more){ if(ALTRO.some(a=>a[0]===v)) more.setAttribute("aria-current","page"); else more.removeAttribute("aria-current");
      let f=false; try{ f=MM.fresh(); }catch(e){}
      more.classList.toggle("ux-dot",f&&v!=="mame"); }
    const now=document.getElementById("topNow"); if(now) now.textContent=NOME[v]||"";
    try{ KJPOP.close(); CERCA.close(); }catch(e){}
    try{ ROMA.pass(); }catch(e){}
    if(v!==last){ const a=document.getElementById("app");
      if(a&&last&&!calm()){ a.classList.remove("ux-in"); void a.offsetWidth; a.classList.add("ux-in"); }
      last=v; }
    rails(true); sync();
  }

  function init(){
    build();
    document.addEventListener("keydown",onKey);
    addEventListener("popstate",onPop); addEventListener("hashchange",onPop);
    /* dopo ogni clic: la pagina interna può essere cambiata (pillole, schede aperte) */
    document.addEventListener("click",e=>{
      const row=e.target.closest&&e.target.closest(".dz-row");
      requestAnimationFrame(()=>{ rails(false); sync(); if(row) requestAnimationFrame(cardInView); }); });
    try{ KJPOP.init(); OFFLINE.init(); }catch(e){}
    const o=new MutationObserver(()=>later(()=>{ rails(false); try{ ROMA.pass(); }catch(e){} }));
    ["nav","app"].forEach(id=>{ const el=document.getElementById(id); if(el) o.observe(el,{childList:true,subtree:true}); });
    addEventListener("resize",()=>later(()=>rails(true)));
    const h=location.hash.slice(1);
    let ok=false; try{ ok=CONTO.avvio(h); }catch(e){}
    if(!ok) try{ ok=TOMO.avvio(h); }catch(e){}
    if(!ok) try{ ok=h&&goHash(h); }catch(e){}
    if(!ok) setView("michi");
    booted=true;
    try{ history.replaceState(null,"","#"+here()); }catch(e){}
  }
  return {init,after,phone,keys};
})();
