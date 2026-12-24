/* ===================== studio: romaji, scheda dei kanji nei testi, ricerca unica, calendario, uso offline =====================
   © 2026 Giorgio Berti — tutti i diritti riservati. */

/* ---------- romaji: Hepburn, ricavato meccanicamente dalle letture in kana dei dati ----------
   Le vocali lunghe restano come sono scritte in kana (とうきょう → toukyou): dal solo kana non si distingue
   sempre una vocale lunga da due suoni (おもう, omou). Mai sulle frasi: は, へ, を come particelle cambiano suono. */
const ROMA=(function(){
  const B={"あ":"a","い":"i","う":"u","え":"e","お":"o","か":"ka","き":"ki","く":"ku","け":"ke","こ":"ko",
    "さ":"sa","し":"shi","す":"su","せ":"se","そ":"so","た":"ta","ち":"chi","つ":"tsu","て":"te","と":"to",
    "な":"na","に":"ni","ぬ":"nu","ね":"ne","の":"no","は":"ha","ひ":"hi","ふ":"fu","へ":"he","ほ":"ho",
    "ま":"ma","み":"mi","む":"mu","め":"me","も":"mo","や":"ya","ゆ":"yu","よ":"yo",
    "ら":"ra","り":"ri","る":"ru","れ":"re","ろ":"ro","わ":"wa","ゐ":"i","ゑ":"e","を":"o",
    "が":"ga","ぎ":"gi","ぐ":"gu","げ":"ge","ご":"go","ざ":"za","じ":"ji","ず":"zu","ぜ":"ze","ぞ":"zo",
    "だ":"da","ぢ":"ji","づ":"zu","で":"de","ど":"do","ば":"ba","び":"bi","ぶ":"bu","べ":"be","ぼ":"bo",
    "ぱ":"pa","ぴ":"pi","ぷ":"pu","ぺ":"pe","ぽ":"po","ゔ":"vu",
    "ぁ":"a","ぃ":"i","ぅ":"u","ぇ":"e","ぉ":"o","ゃ":"ya","ゅ":"yu","ょ":"yo","ゎ":"wa","ゕ":"ka","ゖ":"ke"};
  const Y={"ゃ":"a","ゅ":"u","ょ":"o"};
  const STEM={"き":"ky","ぎ":"gy","し":"sh","じ":"j","ち":"ch","ぢ":"j","に":"ny","ひ":"hy","び":"by","ぴ":"py","み":"my","り":"ry","で":"dy","て":"ty","ふ":"fy"};
  const SMV={"ぁ":"a","ぃ":"i","ぅ":"u","ぇ":"e","ぉ":"o"};
  /* le combinazioni dei prestiti: ファ fa, ティ ti, ディ di, トゥ tu, ウィ wi, シェ she, チェ che, ツァ tsa, イェ ye, ヴァ va */
  const SV={"ふ":"f","ゔ":"v","て":"t","で":"d","と":"t","ど":"d","う":"w","し":"sh","じ":"j","ち":"ch","つ":"ts","い":"y","く":"kw","ぐ":"gw"};
  const hira=s=>s.replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-0x60));
  function to(s){
    s=hira(String(s||"")).replace(/[.．]/g,"");
    let out="", gem=false;
    for(let i=0;i<s.length;i++){
      const c=s[i], n=s[i+1]; let r, adv=0;
      if(c==="っ"){ gem=true; continue; }
      if(c==="ー"){ const m=out.match(/[aeiou]$/); if(m) out+=m[0]; continue; }
      if(c==="ん") r=(n&&/[あいうえおやゆよ]/.test(n))?"n'":"n";
      else if(n&&Y[n]&&STEM[c]){ r=STEM[c]+Y[n]; adv=1; }
      else if(n&&SMV[n]&&SV[c]&&!(c==="い"&&n!=="ぇ")&&!(c==="う"&&n==="ぅ")){ r=SV[c]+SMV[n]; adv=1; }
      else r=B[c]||c;
      if(gem){ if(/^[bcdfghjkmpqrstvwz]/.test(r)) r=(r.startsWith("ch")?"t":r[0])+r; gem=false; }
      out+=r; i+=adv;
    }
    return out.replace(/、/g,", ").replace(/・/g," ").replace(/。/g,". ").replace(/\s+/g," ").trim();
  }
  const on=()=>{ try{ return OPREF().roma===true; }catch(e){ return false; } };
  const LETTERA=/[ぁ-ゖァ-ヺ]/;
  const SOLO=/^[ぁ-ゖァ-ヺー・、。\s.\-]+$/;
  /* dove non va: furigana, curve dell'accento, testi lunghi, comandi, e dove la lettura è la domanda */
  const SKIP=".tm,h1,h2,rt,ruby,svg,canvas,script,style,input,textarea,select,.ro,.dz-tono,.tono,.mo,.bk-read,.bk-song,.bk-dia,"+
    ".dz-ex,.tab,.pill,.chip,.bb,.bb-sheet,.top-now,.wordmark,.coin,.tour,.gtip,.ux-keys,.ck-pal,[data-noro]";
  function pass(){
    const roots=[document.getElementById("nav"),document.getElementById("app"),document.getElementById("kjPop")].filter(Boolean);
    if(!on()){ document.querySelectorAll(".ro").forEach(e=>{ if(!e.dataset.fisso) e.remove(); });
      document.querySelectorAll("[data-ro]").forEach(e=>e.removeAttribute("data-ro")); return; }
    roots.forEach(r=>{
      const w=document.createTreeWalker(r,NodeFilter.SHOW_TEXT,null), todo=[]; let n;
      while((n=w.nextNode())){ const t=n.nodeValue.trim();
        if(!t||!LETTERA.test(t)||!SOLO.test(t)) continue;
        const p=n.parentElement; if(!p||p.dataset.ro||p.closest(SKIP)) continue;
        if(p.textContent.trim()!==t) continue;      /* solo un elemento che contiene la lettura e basta */
        todo.push([p,t]); }
      todo.forEach(([p,t])=>{ p.dataset.ro="1"; const s=document.createElement("small"); s.className="ro";
        s.textContent=to(t); p.appendChild(document.createTextNode(" ")); p.appendChild(s); });
    });
  }
  /* per le letture scritte dal codice (on e kun dei kanji): «ニチ、ジツ» → «ニチ、ジツ nichi, jitsu» */
  const tag=s=>on()&&s?' <small class="ro" data-fisso="1">'+esc(to(s))+'</small>':"";
  return {to,on,pass,tag};
})();

/* ---------- gli schemi della grammatica arrivano dalla lista con i termini in inglese: qui diventano italiani (la chiave resta quella) ---------- */
const SCHEMA=(function(){
  const J="[ぁ-んァ-ヶー一-龯]+";
  const R=[
    [/\b[iい][- ]adj(?:ective)?(?![a-z])/g,"i-adj"],[/い-adj(?:ective)?(?![a-z])/g,"i-adj"],[/な-adj(?:ective)?(?![a-z])/g,"na-adj"],
    [new RegExp("\\b(?:Verb|V)[- ]?("+J+")[- ]form\\b","g"),"verbo in $1"],
    [new RegExp("\\bVerb[- ]("+J+")[- ]stem\\b|\\bV[- ]("+J+")[- ]stem\\b","g"),(m,a,b)=>"radice in "+(a||b)+" del verbo"],
    [new RegExp("("+J+")[- ]form\\b","g"),"forma in $1"],
    [new RegExp("\\b(?:Verb|V)-(?="+J+")","g"),"verbo in "],
    [new RegExp("("+J+")[- ]stem\\b","g"),"radice in $1"],
    [/\bcausative-passive form\b/g,"causativo-passivo"],[/\bcausative form\b/g,"causativo"],[/\bpassive form\b/g,"passivo"],
    [/\bPlain or polite form\b/g,"forma piana o cortese"],[/\bPlain-form clause\b/g,"frase in forma piana"],
    [/\b(?:Verb|V) plain form\b/g,"verbo in forma piana"],[/\b(?:Verb|V) potential form\b/g,"verbo al potenziale"],
    [/\b(?:Verb|V) potential negative\b/g,"potenziale negativo"],[/\b(?:Verb|V) negative stem\b/g,"radice negativa del verbo"],
    [/\b(?:Verb|V) volitional(?: form)?\b/g,"verbo al volitivo"],[/\bvolitional form\b/g,"volitivo"],
    [/\b(?:Verb|V) (?:dictionary form|dict-form|dict)\b/g,"verbo alla forma del dizionario"],
    [/\bdictionary form\b/g,"forma del dizionario"],
    [/\b(?:Verb|V|verb) plain non-past\b/g,"verbo in forma piana non passata"],[/\b(?:Verb|V|verb) plain\b/g,"verbo in forma piana"],
    [/\bpotential form\b/g,"potenziale"],[/\b[Pp]lain form\b/g,"forma piana"],[/\bform \/ plain\b/g,"forma piana"],
    [/\bTransitive verb\b/g,"verbo transitivo"],[/\bvs intransitive verb\b/g,"e verbo intransitivo"],[/ pairs\b/g,""],
    [/\bVerb[- ]stem\b|\bV stem\b/g,"radice del verbo"],[/\bVerb form\b/g,"forma del verbo"],
    [/\bi-adj(?:ective)? stem\b/g,"radice dell'aggettivo in い"],[/\bna-adj(?:ective)? root\b/g,"radice dell'aggettivo in な"],
    [/\badj(?:ective)? (?:stem|root)\b/g,"radice dell'aggettivo"],
    [/\bi-adj(?:ective)?\b/g,"aggettivo in い"],[/\bna-adj(?:ective)?\b/g,"aggettivo in な"],[/\badj(?:ective)?\b/g,"aggettivo"],
    [/\bSino-Japanese noun\b/g,"nome sinogiapponese"],[/\btime noun\b/g,"nome di tempo"],[/\b[Nn]oun\b/g,"nome"],
    [/\boptional counter-specific form\b/g,"forma del contatore, facoltativa"],[/\bcounter\b/g,"contatore"],[/\bNumber\b|\bnumber\b/g,"numero"],
    [/\bmid-sentence or sentence-initial\b/g,"a metà o a inizio frase"],[/\bsentence-initial \/ mid-sentence\b/g,"a inizio o a metà frase"],
    [/\bsentence-initial\b/g,"a inizio frase"],[/\bsentence-final\b/g,"a fine frase"],
    [/\bhonorific usage\b/g,"uso onorifico"],[/\bhonorific of\b/g,"onorifico di"],[/\bhumble of\b/g,"umile di"],
    [/\bnegative or extreme statement\b/g,"frase negativa o estrema"],[/\bnegative continuation\b/g,"seguito negativo"],[/\bnegative predicate\b/g,"predicato negativo"],
    [/\bGiver\b/g,"chi dà"],[/\bReceiver\b/g,"chi riceve"],[/\bObject\b/g,"oggetto"],[/\bPlace\b/g,"luogo"],[/\bAnimate\b/g,"essere animato"],
    [/\bQuoted phrase\b/g,"frase citata"],[/\bTime period\b/g,"periodo di tempo"],[/\bClause\b|\bSentence\b|\b[Pp]hrase\b/g,"frase"],
    [/\bdemonstrative\b/g,"dimostrativo"],[/\bemotion\b/g,"emozione"],[/\bgroup \/ category\b/g,"gruppo o categoria"],
    [/\bconditional\b/g,"condizionale"],[/\bpotential\b/g,"potenziale"],[/\bintransitive\b/g,"intransitivo"],[/\bnegative\b/g,"negativo"],
    [/\bpositive\b/g,"affermativo"],[/\bcasual\b/g,"informale"],[/\bstandalone\b/g,"da solo"],[/ system\b/g,""],[/\boptional\b/g,"facoltativo"],
    [/\balso\b/g,"anche"],[/\bor\b/g,"o"],[/\bstem\b/g,"radice"],[/\bform\b/g,"forma"],[/\bVerb\b|\bverb\b|\bV\b/g,"verbo"]];
  R.unshift([/\bTransitive verb-(?=て form)/g,"Transitive "],[/な-adj な/g,"な-adj + な"],[/na-adj な/g,"na-adj + な"],[/\bnoun-の|\bNoun-の/g,"noun + の"]);
  R.push([/\bplain\b/g,"forma piana"],[/\bTransitive forma in て/g,"verbo transitivo in て"]);
  const M={};
  return s=>M[s]||(M[s]=R.reduce((t,[a,b])=>t.replace(a,b),String(s||"")));
})();

/* ---------- il blocco di un kanji: lo usano la scheda del dizionario e la scheda a comparsa dei testi ---------- */
function KJROW(c){
  const o=(window.OKU_KANJI||{})[c]; if(!o) return "";
  const gl=(typeof KJ!=="undefined"&&KJ[c]&&KJ[c][1])||o.en||"";
  return '<div class="dz-kj"><b class="jp">'+c+'</b><span><small>'+(o.lv?"N"+o.lv+(o.st?" stimato":""):"oltre N1")+
    (o.on?" · "+esc(o.on)+ROMA.tag(o.on):"")+(o.kun?" · "+esc(o.kun)+ROMA.tag(o.kun):"")+'</small><br>'+esc(gl)+
    (typeof KJ!=="undefined"&&KJ[c]&&KJ[c][3]?' <i class="dz-bz" title="glossa in bozza, scritta da Claude: da rivedere nello Scrittoio">bozza</i>':"")+
    (o.o?'<br><small class="dz-o">字源'+(o.ot?" "+esc(o.ot):"")+": "+esc(o.o.split("\n")[0].slice(0,150))+'</small>'
      :o.oe?'<br><small class="dz-o">字源 <i class="dz-en">en</i> '+esc(o.oe.split("\n")[0].slice(0,170))+'</small>':"")+
    '</span><span class="dz-strk"><button class="cbtn" data-tr="'+c+'" data-f="'+(o.st?"estensione":"n"+o.lv)+
    '" title="Ordine dei tratti">筆順</button><span></span></span></div>';
}
/* 筆順: i tratti di KanjiVG disegnati uno dopo l'altro, sopra il carattere in trasparenza */
function KJWIRE(root){
  (root||document).querySelectorAll("[data-tr]").forEach(b=>b.onclick=e=>{ e.stopPropagation();
    const c=b.dataset.tr, box=b.nextElementSibling;
    LOADJS("tratti-"+b.dataset.f).then(()=>{ const P=(window.OKU_TRATTI||{})[c];
      box.innerHTML=P?'<svg class="dz-sv" viewBox="0 0 109 109" role="img" aria-label="Ordine dei tratti di '+esc(c)+'">'+
        P.map(d=>'<path class="gh" d="'+esc(d)+'"/>').join("")+
        P.map((d,i)=>'<path d="'+esc(d)+'" style="animation-delay:'+(i*.55).toFixed(2)+'s"/>').join("")+'</svg>'
        :'<small class="dz-s">tratti non disponibili</small>'; }).catch(()=>{}); });
}

/* ---------- un tocco su un kanji in un testo: la sua scheda ---------- */
const KJPOP=(function(){
  const TESTI=".bk-read,.bk-song,.bk-dia .jp,.dz-ja,.bk-wp,.bk-ko,.bk-now,.mcard";
  let el=null, ring=null, y0=0;
  function charAt(x,y){
    let node=null, off=0;
    if(document.caretPositionFromPoint){ const p=document.caretPositionFromPoint(x,y); if(p){ node=p.offsetNode; off=p.offset; } }
    else if(document.caretRangeFromPoint){ const r=document.caretRangeFromPoint(x,y); if(r){ node=r.startContainer; off=r.startOffset; } }
    if(!node||node.nodeType!==3) return null;
    /* il cursore può stare prima o dopo il carattere toccato: vale quello il cui riquadro contiene il punto */
    for(const o of [off,off-1]){ if(o<0||o>=node.length) continue;
      const rg=document.createRange(); rg.setStart(node,o); rg.setEnd(node,o+1);
      const b=rg.getBoundingClientRect();
      if(x>=b.left-1&&x<=b.right+1&&y>=b.top-1&&y<=b.bottom+1) return {c:node.nodeValue[o],rect:b,node}; }
    return null;
  }
  function onClick(e){
    if(!e.target.closest||e.target.closest("a,button,input,.lnk,rt,.kj-pop")) return;
    if(!e.target.closest(TESTI)) return;
    try{ if(String(getSelection())) return; }catch(err){}
    const h=charAt(e.clientX,e.clientY);
    if(!h||!/[㐀-鿿]/.test(h.c)||!(window.OKU_KANJI||{})[h.c]) return;
    if(h.node.parentElement&&h.node.parentElement.closest("rt")) return;
    open(h.c,h.rect);
  }
  function close(){ if(el){ el.remove(); el=null; } if(ring){ ring.remove(); ring=null; } }
  function open(c,rect){
    close();
    el=document.createElement("div"); el.className="kj-pop glass"; el.id="kjPop";
    el.setAttribute("role","dialog"); el.setAttribute("aria-label","Il kanji "+c);
    el.innerHTML='<p class="dz-s dots">Carico</p>'; document.body.appendChild(el);
    if(rect){ ring=document.createElement("div"); ring.className="kj-ring"; ring.setAttribute("aria-hidden","true");
      Object.assign(ring.style,{left:(rect.left-3)+"px",top:(rect.top-3)+"px",width:(rect.width+6)+"px",height:(rect.height+6)+"px"});
      document.body.appendChild(ring); }
    y0=scrollY;
    const fill=()=>{ if(!el) return;
      let id=null; try{ GR.start(); id=GR.idFor(c); }catch(e){}
      el.innerHTML='<button class="kj-x cbtn" aria-label="Chiudi">×</button>'+KJROW(c)+
        '<div class="bar"><button class="btn quiet" data-kp="dz">Parole con '+c+'</button>'+
        (id?'<button class="btn quiet" data-kp="en">In 縁</button>':"")+'</div>';
      KJWIRE(el);
      el.querySelector(".kj-x").onclick=close;
      el.querySelectorAll("[data-kp]").forEach(b=>b.onclick=()=>{ const k=b.dataset.kp; close();
        if(k==="dz"){ try{ DZ.go({mode:"consulta",q:c,all:true}); }catch(e){} setView("jisho"); }
        else { try{ GR.focusById(id); }catch(e){} setView("legami"); } });
      place(rect); try{ ROMA.pass(); }catch(e){}
      const x=el.querySelector(".kj-x"); if(x) x.focus({preventScroll:true}); };
    LOADJS("kanji-det").then(fill,fill);
    place(rect);
  }
  function place(rect){
    if(!el) return;
    if(UIX.phone()||!rect){ el.classList.add("kj-sheet"); el.style.left=el.style.top=""; return; }
    el.classList.remove("kj-sheet");
    const w=el.offsetWidth, h=el.offsetHeight;
    let left=Math.max(12,Math.min(rect.left-24,innerWidth-w-12)), top=rect.bottom+10;
    if(top+h>innerHeight-12) top=Math.max(12,rect.top-h-10);
    el.style.left=left+"px"; el.style.top=top+"px";
  }
  function init(){
    document.addEventListener("click",e=>{ if(el&&!e.target.closest(".kj-pop")) close(); onClick(e); });
    document.addEventListener("keydown",e=>{ if(e.key==="Escape"&&el){ close(); e.stopPropagation(); } },true);
    addEventListener("scroll",()=>{ if(el&&Math.abs(scrollY-y0)>60) close(); },{passive:true});
  }
  return {init,open,close,isOn:()=>!!el};
})();

/* ---------- ricerca unica: sezioni, kanji, parole, grammatica, letture, canzoni, temi ---------- */
const CERCA=(function(){
  const SEZ=[["michi","道 Percorso","la strada passo passo, dal kana ai kanji"],["leggere","Leggere","gli otto volumi sui kanji dell'N5"],["himo","紐解く","ogni kanji sciolto nei suoi pezzi"],
    ["esercizi","Esercizi","ripasso a ripetizione spaziata"],["lessico","Lessico","nuclei di parole e carta del Giappone"],
    ["ascolto","Ascolto","l'accento che distingue le parole"],["jisho","辞書","il dizionario di tutti i livelli"],
    ["bunka","文化","letture, stagioni, canzoni, dialetti, temi"],["legami","縁","la mappa dei legami"],
    ["mame","豆知識","una curiosità al giorno"],["tu","Il tuo profilo","plancia, Scrittoio, dati e dispositivi"]];
  let el=null, res=[], sel=0, last=null;
  const norm=s=>String(s||"").toLowerCase();
  const asc=q=>/^[a-z' -]+$/.test(q);
  function find(q){
    const Q=norm(q), out=[]; if(!Q) return out;
    const add=(g,t,d,act,jp)=>out.push({g,t,d,act,jp});
    SEZ.forEach(([v,t,d])=>{ if(norm(t).includes(Q)||norm(d).includes(Q)) add("Sezioni",t,d,()=>setView(v)); });
    add("Dizionario","Cerca «"+q+"» nel dizionario","tutti i livelli"+(asc(Q)?", anche in romaji":""),
      ()=>{ try{ DZ.go({mode:"consulta",q,all:true}); }catch(e){} setView("jisho"); });
    /* kanji: il carattere, la glossa italiana o inglese */
    const K=window.OKU_KANJI||{}; let nk=0;
    const kb=c=>KJ[c]&&KJ[c][3]?" (bozza)":"";
    if(K[q]) { add("Kanji",q,((KJ[q]&&KJ[q][1])||K[q].en||"")+kb(q),()=>KJPOP.open(q,null),true); nk++; }
    for(const c in K){ if(nk>=8) break; if(c===q) continue; const o=K[c], it=(KJ[c]&&KJ[c][1])||"";
      if((Q.length>=3&&(norm(it).includes(Q)||norm(o.en).split(/[;,] ?/).some(x=>x===Q)))||(q.length===1&&c===q)){
        add("Kanji",c,(it||o.en||"")+kb(c),()=>KJPOP.open(c,null),true); nk++; } }
    /* parole già caricate: il dizionario cerca poi ovunque */
    const P=window.OKU_PAROLE||{}; let nw=0; const viste=new Set();
    const parola=w=>{ if(nw>=6||viste.has(w)) return; viste.add(w); nw++; const it=DZ.glossa(w);
      add("Parole",w.k,w.r+(it?" · "+it+(DZ.bozza(w)?" (bozza)":""):w.e&&EN_OK()?" · en: "+w.e:""),
        ()=>{ try{ DZ.go({mode:"consulta",q:w.k,all:true,open:0}); }catch(e){} setView("jisho"); },true); };
    const tutteP=Object.values(P).flat();
    tutteP.forEach(w=>{ if(nw<6&&(w.k===q||w.r===q||(asc(Q)&&Q.length>=3&&ROMA.to(w.r).replace(/'/g,"")===Q.replace(/[' ]/g,"")))) parola(w); });
    /* poi il significato italiano: prima quello esatto, poi quelli che cominciano così */
    if(Q.length>=3&&!/[ぁ-ヿ㐀-鿿]/.test(Q)){ const sensi=w=>norm(DZ.glossa(w)).replace(/\([^)]*\)/g,"").split(/[;,]/).map(x=>x.trim());
      tutteP.forEach(w=>{ if(nw<6&&sensi(w).includes(Q)) parola(w); });
      tutteP.forEach(w=>{ if(nw<6&&sensi(w).some(x=>x.startsWith(Q))) parola(w); }); }
    const G=window.OKU_GRAM||[]; let ng=0;
    for(const g of G){ if(ng>=5) break; if(norm(g.s).includes(Q)||norm(SCHEMA(g.s)).includes(Q)||norm(SC.gram(g)).includes(Q)){
      add("Grammatica",SCHEMA(g.s),"N"+g.lv+(SC.gram(g)?" · "+SC.gram(g).slice(0,60)+"…"+(SC.gramBozza(g)?" (bozza)":""):""),()=>{ try{ DZ.go({mode:"grammatica",q:SCHEMA(g.s),open:0}); }catch(e){} setView("jisho"); },true); ng++; } }
    const L=window.OKU_LETTURE||{}; let nl=0;
    ["aozora","nict"].forEach(src=>(L[src]||[]).forEach(x=>{ if(nl>=5) return;
      if(x.t.includes(q)||(x.a||"").includes(q)||(x.tk||"").includes(q)||norm(x.te).includes(Q)){
        add("Letture",x.t,(x.a||x.te||"")+(src==="nict"?" · Kyoto":""),()=>{ try{ BK.go("letture",{src,q:x.t,open:0}); }catch(e){} setView("bunka"); },true); nl++; } }));
    const Z=window.OKU_CANZ||[]; let nz=0;
    for(const x of Z){ if(nz>=5) break; if(x.t.includes(q)||norm(x.a).includes(Q)){
      add("Canzoni",x.t,x.a||"",()=>{ try{ BK.go("canzoni",{q:x.t,open:0}); }catch(e){} setView("bunka"); },true); nz++; } }
    const T=window.OKU_TEMI||[], NM=(BK.nomi&&BK.nomi())||{};
    T.forEach(([t])=>{ const n=NM[t]||t; if(norm(n).includes(Q)||norm(t).includes(Q))
      add("Temi",n,"tema di 文化",()=>{ try{ BK.go("temi",{tema:t}); }catch(e){} setView("bunka"); }); });
    return out;
  }
  function render(){
    const q=el.querySelector("input").value.trim(), box=el.querySelector(".ck-res");
    res=find(q); sel=Math.min(sel,Math.max(0,res.length-1));
    let h="", g="";
    res.forEach((r,i)=>{ if(r.g!==g){ g=r.g; h+='<li class="ck-g" role="presentation">'+esc(g)+'</li>'; }
      h+='<li role="option" id="ck_'+i+'" class="ck-it" data-i="'+i+'" aria-selected="'+(i===sel)+'"><b'+(r.jp?' class="jp"':"")+'>'+
        esc(r.t)+'</b><span>'+esc(r.d||"")+'</span></li>'; });
    box.innerHTML=q?(h||'<li class="ck-g" role="presentation">Niente</li>'):
      '<li class="ck-g" role="presentation">Scrivi un kanji, una parola in kana o in romaji, un titolo, un tema…</li>';
    el.querySelector("input").setAttribute("aria-activedescendant",res.length?"ck_"+sel:"");
    box.querySelectorAll(".ck-it").forEach(li=>{ li.onmousedown=e=>e.preventDefault(); li.onclick=()=>go(+li.dataset.i); });
    const cur=box.querySelector('[aria-selected="true"]'); if(cur) cur.scrollIntoView({block:"nearest"});
  }
  /* l'azione dopo il clic: altrimenti lo stesso clic, arrivato al documento, chiuderebbe la scheda appena aperta */
  function go(i){ const r=res[i]; if(!r) return; close(); setTimeout(r.act,0); }
  function open(){
    if(el){ el.querySelector("input").focus(); return; }
    last=document.activeElement;
    el=document.createElement("div"); el.className="ck-wrap"; el.id="ckWrap";
    el.innerHTML='<div class="ck-pal glass" role="dialog" aria-modal="true" aria-label="Cerca in Oku">'+
      '<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'+
      '<input type="search" id="ck_q" autocomplete="off" placeholder="Cerca in tutta Oku" role="combobox" aria-expanded="true" '+
      'aria-controls="ck_res" aria-autocomplete="list"></div><ul class="ck-res" id="ck_res" role="listbox" aria-label="Risultati"></ul>'+
      '<p class="ck-foot"><kbd>↑</kbd> <kbd>↓</kbd> per scegliere · <kbd>Invio</kbd> per aprire · <kbd>Esc</kbd> per chiudere</p></div>';
    document.body.appendChild(el);
    const inp=el.querySelector("input"); let t=null;
    inp.oninput=()=>{ clearTimeout(t); t=setTimeout(()=>{ sel=0; render(); },120); };
    inp.onkeydown=e=>{
      if(e.key==="ArrowDown"){ e.preventDefault(); sel=Math.min(res.length-1,sel+1); render(); }
      else if(e.key==="ArrowUp"){ e.preventDefault(); sel=Math.max(0,sel-1); render(); }
      else if(e.key==="Enter"){ e.preventDefault(); go(sel); }
      else if(e.key==="Escape"){ e.preventDefault(); close(); } };
    el.onclick=e=>{ if(e.target===el) close(); };
    render(); inp.focus();
    /* i dati della ricerca arrivano a richiesta: quando ci sono, i risultati si aggiornano */
    ["grammatica","letture","canzoni","temi"].forEach(n=>LOADJS(n).then(()=>{ if(el) render(); }).catch(()=>{}));
  }
  function close(){ if(!el) return; el.remove(); el=null; try{ if(last&&last.focus) last.focus({preventScroll:true}); }catch(e){} }
  return {open,close,isOn:()=>!!el,find};
})();

/* ---------- calendario dello studio: i giorni degli ultimi sei mesi ---------- */
const CAL=(function(){
  const DAY=864e5, MESI=["gen","feb","mar","apr","mag","giu","lug","ago","set","ott","nov","dic"];
  /* il dizionario tiene i suoi giorni a parte, per non cambiare il conto degli esercizi */
  function segna(){ try{ const d=ST.d(); if(!d.dzd||typeof d.dzd!=="object") d.dzd={};
    const t=Math.floor(Date.now()/DAY); d.dzd[t]=(d.dzd[t]||0)+1;
    Object.keys(d.dzd).forEach(k=>{ if(t-(+k)>400) delete d.dzd[k]; }); }catch(e){} }
  function html(W){
    W=W||26;
    const d=ST.d(), A=d.days||{}, B=d.dzd||{}, t=Math.floor(Date.now()/DAY);
    const dow=x=>(x+3)%7;                    /* il giorno 0 del calendario Unix è un giovedì: 0 = lunedì */
    const start=t-dow(t)-(W-1)*7;
    let giorni=0, tot=0, cols="", mesi="";
    for(let w=0;w<W;w++){
      let col=""; const d0=start+w*7, dt0=new Date(d0*DAY);
      const nuovo=w===0||new Date((d0-7)*DAY).getUTCMonth()!==dt0.getUTCMonth();
      mesi+='<span>'+(nuovo&&w<W-1?MESI[dt0.getUTCMonth()]:"")+'</span>';
      for(let k=0;k<7;k++){ const x=d0+k; if(x>t){ col+='<i class="cal-f"></i>'; continue; }
        const n=(A[x]||0)+(B[x]||0), lv=!n?0:n<10?1:n<25?2:n<50?3:4;
        if(n){ giorni++; tot+=n; }
        const dt=new Date(x*DAY);
        col+='<i class="cal-'+lv+(x===t?" cal-oggi":"")+'" title="'+dt.getUTCDate()+" "+MESI[dt.getUTCMonth()]+": "+
          (n?n+(n===1?" risposta":" risposte"):"niente")+'"></i>'; }
      cols+='<span class="cal-col">'+col+'</span>'; }
    let serie=0; try{ serie=EX.stat().streak||0; }catch(e){}
    const frase=giorni+(giorni===1?" giorno":" giorni")+" di studio negli ultimi sei mesi"+(tot?", "+tot.toLocaleString("it-IT")+" risposte":"")+
      (serie?" · "+serie+(serie===1?" giorno":" giorni")+" di fila":"");
    return '<div class="cal" role="img" aria-label="'+esc(frase)+'"><div class="cal-mesi" aria-hidden="true">'+mesi+'</div>'+
      '<div class="cal-grid" aria-hidden="true">'+cols+'</div></div>'+
      '<p class="pm cal-leg"><span>'+esc(frase)+'</span><span class="cal-sc" aria-hidden="true">meno <i class="cal-0"></i><i class="cal-1"></i>'+
      '<i class="cal-2"></i><i class="cal-3"></i><i class="cal-4"></i> più</span></p>';
  }
  return {html,segna};
})();

/* ---------- uso offline e installazione (solo sul sito: su claude.ai non servono) ---------- */
const OFFLINE=(function(){
  let prompt=null;
  const sito=()=>typeof OKU_SITO!=="undefined"&&OKU_SITO&&location.protocol!=="file:";
  const installata=()=>{ try{ return matchMedia("(display-mode: standalone)").matches||navigator.standalone===true; }catch(e){ return false; } };
  function init(){
    if(!sito()||!("serviceWorker" in navigator)) return;
    addEventListener("beforeinstallprompt",e=>{ e.preventDefault(); prompt=e; if(view==="tu") try{ setView("tu"); }catch(err){} });
    const reg=()=>navigator.serviceWorker.register("sw.js").catch(()=>{});
    if(document.readyState==="complete") reg(); else addEventListener("load",reg);
  }
  function view(){
    if(!sito()) return "";
    return '<div class="sect">Uso offline e installazione <small>Oku come un\'app, anche senza rete</small></div>'+
      '<p class="tie">Quello che apri resta salvato in questo browser e funziona anche senza connessione: pagine, dati, '+
      'voci già ascoltate. Per avere subito tutto il dizionario, le letture e i temi, scarica i dati una volta sola. '+
      (installata()?'Oku è già installata su questo dispositivo.':
       'Su Chrome ed Edge puoi installarla come app, con la sua icona; su altri browser usa il menu '+
       '(«Aggiungi alla schermata Home» su iPhone).')+'</p>'+
      '<div class="bar"><span class="pm" id="of_st">…</span><span>'+
      (prompt&&!installata()?'<button class="btn" id="of_inst">Installa Oku</button> ':"")+
      '<button class="btn quiet" id="of_all">Scarica tutti i dati</button></span></div>';
  }
  async function stato(){
    const s=$("of_st"); if(!s) return;
    let t=navigator.serviceWorker&&navigator.serviceWorker.controller?"Uso offline attivo":"Uso offline: si attiva alla prossima apertura";
    try{ const e=await navigator.storage.estimate(); if(e&&e.usage) t+=" · "+(e.usage/1048576).toFixed(0)+" MB salvati"; }catch(e){}
    s.textContent=t;
  }
  function wire(){
    if(!sito()) return;
    stato();
    const i=$("of_inst"); if(i) i.onclick=async()=>{ try{ prompt.prompt(); await prompt.userChoice; }catch(e){} prompt=null; setView("tu"); };
    const a=$("of_all"); if(a) a.onclick=async()=>{
      a.disabled=true; const s=$("of_st");
      try{
        const L=await (await fetch("dati/elenco.json",{cache:"no-cache"})).json();
        try{ await navigator.storage.persist(); }catch(e){}
        const c=await caches.open("oku-dati"); let k=0;
        for(const f of L.file){ k++; if(s) s.textContent="Scarico "+k+" di "+L.file.length+"…";
          const u="dati/"+f; if(!(await c.match(u))){ const r=await fetch(u); if(r.ok) await c.put(u,r); } }
        if(s) s.textContent="Fatto: "+L.file.length+" file di dati ("+(L.byte/1048576).toFixed(0)+" MB) disponibili offline.";
      }catch(e){ if(s) s.textContent="Non riuscito: "+(e.message||e)+". Riprova con la rete attiva."; }
      a.disabled=false; };
  }
  return {init,view,wire};
})();
