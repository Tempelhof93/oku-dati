/* ---------- lo Scrittoio: dove l'autore scrive le glosse, sceglie l'accento, rivede i dati ----------
   Tutto finisce in ST.d().sc = {p: parole, k: kanji, ac: accento, rv: revisione, g: grammatica}, ogni voce con l'istante t:
   viaggia con i progressi (anche nel Gist) e scripts/glosse.py lo porta nell'archivio permanente glosse/it.json. */
const SC=(function(){
  let tab="parole", grp="n4", idx=0, back=null, kidx=0, klv=3, gidx=0, glv=5, gback=null;
  let gruppo=false, ultimo=null; const saltate=new Set();   /* a gruppi: le bozze lasciate da parte in questa visita */
  const S=()=>{ const d=ST.d(); if(!d.sc||typeof d.sc!=="object") d.sc={};
    ["p","k","ac","rv","g"].forEach(x=>{ if(!d.sc[x]||typeof d.sc[x]!=="object") d.sc[x]={}; }); return d.sc; };
  const glossa=(k,r)=>{ const v=S().p[k+"|"+r]; return (v&&v.m)||""; };
  /* la spiegazione di un punto di grammatica: quella dell'autore se c'è, altrimenti la bozza */
  const gkey=g=>g.s+"|"+g.lv, gsua=g=>{ const v=S().g[gkey(g)]; return (v&&v.m)||""; };
  const gram=g=>gsua(g)||g.it||"", gramBozza=g=>!!g.b&&!gsua(g);
  /* le glosse dei kanji scritte qui valgono subito in tutta l'app */
  function applyKJ(){ try{ Object.entries(S().k).forEach(([k,v])=>{ if(KJ[k]&&v&&v.m){ KJ[k][1]=v.m; KJ[k][3]=0; } }); }catch(e){} }
  const GRUPPI=[["n4","N4"],["n3","N3"],["n2","N2"],["n1","N1"],["est-n5","est. N5"],["est-n4","est. N4"],
    ["est-n3","est. N3"],["est-n2","est. N2"],["est-n1","est. N1"],["est-oltre","oltre N1"]];
  const SPK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5h3.2L12 5.6v12.8L7.2 14.5H4z"/>'+
    '<path d="M15.8 9.1a4 4 0 0 1 0 5.8"/></svg>';
  const tabs=()=>'<div class="rail" id="sc_tab">'+[["parole","Glosse delle parole"],["kanji","Glosse dei kanji"],
    ["spiegazioni","Spiegazioni di grammatica"],["accento","Accento: scegli"],["revisione","Revisione"]].map(([t,l])=>'<button class="pill" data-t="'+t+
    '" aria-pressed="'+(t===tab)+'">'+l+'</button>').join("")+'</div>';
  function wait(name){ LOADJS(name).then(()=>{ if(view==="tu") TU.go("scrittoio"); }).catch(()=>{});
    return '<p class="kicker dots">Carico</p>'; }
  const enTag='<i class="dz-en">en</i> ';

  /* ---- a gruppi: più bozze in una pagina, si correggono sul posto e si confermano insieme ---- */
  const modo=()=>'<div class="rail" id="sc_modo">'+[[false,"Una alla volta"],[true,"A gruppi"]].map(([v,l])=>
    '<button class="pill" data-gr="'+(v?1:"")+'" aria-pressed="'+(v===gruppo)+'">'+l+'</button>').join("")+'</div>';
  /* righe: [{sez, key, ja, r, nota, m}] */
  function vGruppo(righe,resto){
    const annulla=ultimo&&ultimo.length?'<button class="btn quiet" id="sc_gundo">Annulla l\'ultimo gruppo ('+ultimo.length+')</button>':"<span></span>";
    if(!righe.length) return '<p class="tie">'+(saltate.size?"Restano solo le bozze che hai lasciato da parte: le ritrovi una alla volta.":
      "Nessuna bozza da confermare qui.")+'</p><div class="bar">'+annulla+'</div>';
    return '<p class="pm">Leggi, correggi dove serve, poi conferma tutto insieme. Con ✕ una riga resta in bozza.'+(resto?" Dopo queste ne restano "+resto+".":"")+'</p>'+
      '<div id="sc_righe">'+righe.map((x,i)=>'<div class="sc-r" data-i="'+i+'"><span class="sc-rt"><b class="jp">'+esc(x.ja)+'</b>'+(x.r?'<small class="jp">'+esc(x.r)+'</small>':"")+'</span>'+
        (x.sez==="g"?'<textarea aria-label="Spiegazione di '+esc(x.ja)+'">'+esc(x.m)+'</textarea>':'<input autocomplete="off" aria-label="Glossa di '+esc(x.ja)+'" value="'+esc(x.m)+'">')+
        '<button class="cbtn" data-no="'+i+'" aria-pressed="false" aria-label="Lascia in bozza '+esc(x.ja)+'">✕</button>'+
        (x.nota?'<p class="sc-rn">'+x.nota+'</p>':"")+'</div>').join("")+'</div>'+
      '<div class="bar">'+annulla+'<button class="btn" id="sc_gok">Conferma '+(righe.length===1?"questa":"queste "+righe.length)+'</button></div>';
  }
  function wGruppo(righe){
    const u=$("sc_gundo"); if(u) u.onclick=()=>{ ultimo.forEach(([sez,key,prima])=>{ if(prima) S()[sez][key]=prima; else delete S()[sez][key];
        if(sez==="k"&&KJ[key]){ const o=(window.OKU_KANJI||{})[key]||{}; KJ[key][1]=prima?prima.m:o.itb||KJ[key][1]; KJ[key][3]=prima||!o.itb?0:1; } });
      ultimo=null; ST.save(); TU.go("scrittoio"); };
    const ok=$("sc_gok"); if(!ok) return;
    const el=[...document.querySelectorAll("#sc_righe .sc-r")];
    document.querySelectorAll("#sc_righe [data-no]").forEach(b=>b.onclick=()=>{ const no=b.getAttribute("aria-pressed")!=="true";
      b.setAttribute("aria-pressed",no); el[+b.dataset.no].classList.toggle("sc-no",no); const n=el.filter(e=>!e.classList.contains("sc-no")).length;
      ok.textContent=n?"Conferma "+(n===1?"questa":"queste "+n):"Avanti senza confermare"; });
    ok.onclick=()=>{ const fatto=[], t=Date.now(), s=S();
      righe.forEach((x,i)=>{ const m=el[i].querySelector("input,textarea").value.trim();
        if(el[i].classList.contains("sc-no")||!m){ saltate.add(x.sez+x.key); return; }
        fatto.push([x.sez,x.key,s[x.sez][x.key]||null]); s[x.sez][x.key]={m,t}; });
      if(fatto.length){ ultimo=fatto; applyKJ(); ST.save(); }
      TU.go("scrittoio"); try{ $("sc_modo").scrollIntoView({block:"start"}); }catch(e){} };
  }

  /* ---- glosse delle parole ---- */
  const codaParole=P=>P.filter(w=>!w.m&&!glossa(w.k,w.r));
  const grParole=coda=>{ const l=coda.filter(w=>w.mb&&!saltate.has("p"+w.k+"|"+w.r));
    return [l.slice(0,20).map(w=>({sez:"p",key:w.k+"|"+w.r,ja:w.k,r:w.r!==w.k?w.r:"",m:w.mb,nota:enTag+esc(w.e||"")})),Math.max(0,l.length-20)]; };
  function vParole(){
    if(!OKU_LOADED["kanji-det"]) wait("kanji-det");
    const P=(window.OKU_PAROLE||{})[grp];
    let h='<div class="rail" id="sc_g">'+GRUPPI.map(([g,t])=>'<button class="pill" data-g="'+g+'" aria-pressed="'+
      (g===grp)+'">'+t+'</button>').join("")+'</div>';
    if(!P) return h+wait("parole-"+grp);
    if(!(window.OKU_ESEMPI||{})[grp]) LOADJS("esempi-"+grp).then(()=>{ if(view==="tu") TU.go("scrittoio"); }).catch(()=>{});
    const todo=P.filter(w=>!w.m), fatte=todo.filter(w=>glossa(w.k,w.r)).length, coda=codaParole(P);
    h+='<p class="pm">'+fatte+' scritte qui · '+coda.length+' ancora da scrivere · in ordine di frequenza</p>'+
      '<div class="stbar"><span style="width:'+(todo.length?fatte/todo.length*100:0).toFixed(1)+'%"></span></div>';
    h+=modo(); if(gruppo) return h+vGruppo(...grParole(coda));
    if(!coda.length&&!back) return h+'<p class="tie">Tutte le parole di questo gruppo hanno la glossa.</p>';
    if(idx>=coda.length) idx=0;
    const w=back||coda[idx];
    const ex=(((window.OKU_ESEMPI||{})[grp]||{})[w.k+"|"+w.r]||[]), K=window.OKU_KANJI||{};
    h+='<div class="sc-card"><div class="dz-head"><span class="dz-big jp">'+(w.f?RUBY(w.f):esc(w.k))+'</span>'+
      '<button class="spk" id="sc_play" aria-label="Ascolta" title="Ascolta">'+SPK+'</button></div>'+
      (w.a!=null?DZ.tono(w.r,w.a):"")+
      '<p class="dz-gl">'+enTag+esc(w.e||"")+'</p>'+
      [...new Set([...w.k])].filter(c=>K[c]).map(c=>'<p class="dz-s"><b class="jp">'+c+'</b> '+
        esc((KJ[c]&&KJ[c][1])||K[c].en||"")+(K[c].on?" · "+esc(K[c].on):"")+(K[c].kun?" · "+esc(K[c].kun):"")+'</p>').join("")+
      (ex.length?'<div class="dz-ex">'+ex.map(e=>'<p><span class="dz-ja">'+esc(e[0])+'</span>'+(e[1]?'<br><span class="dz-tr">'+
        (e[2]==="en"?enTag:"")+esc(e[1])+'</span>':"")+'</p>').join("")+'</div>':"")+
      (w.mb&&!glossa(w.k,w.r)?'<p class="pm">Bozza di Claude già nel campo: confermala con Invio, oppure correggila.</p>':"")+
      '<div class="tfield sc-in"><input id="sc_m" autocomplete="off" placeholder="la tua glossa italiana" value="'+
      esc(glossa(w.k,w.r)||w.mb||"")+'"></div>'+
      '<div class="bar"><span><button class="btn quiet" id="sc_prev">Correggi l\'ultima</button> '+
      '<button class="btn quiet" id="sc_skip">Salta</button></span><button class="btn" id="sc_save">Salva e avanti<span class="sc-enter"> ↵</span></button></div></div>';
    const recenti=Object.entries(S().p).filter(([,v])=>v&&v.m).sort((a,b)=>b[1].t-a[1].t).slice(0,8);
    if(recenti.length) h+='<div class="sect">Le ultime che hai scritto</div>'+recenti.map(([kr,v])=>
      '<p class="pn"><b class="jp">'+esc(kr.split("|")[0])+'</b> <small>'+esc(kr.split("|")[1])+'</small> — '+esc(v.m)+'</p>').join("");
    return h;
  }
  function wParole(){
    document.querySelectorAll("#sc_g [data-g]").forEach(b=>b.onclick=()=>{ grp=b.dataset.g; idx=0; back=null; TU.go("scrittoio"); });
    const P=(window.OKU_PAROLE||{})[grp]; if(!P) return;
    if(gruppo) return wGruppo(grParole(codaParole(P))[0]);
    const w=back||codaParole(P)[idx]; if(!w) return;
    const inp=$("sc_m"); if(!inp) return;
    inp.focus(); inp.onkeydown=e=>{ if(e.key==="Enter"){ e.preventDefault(); $("sc_save").click(); } };
    $("sc_save").onclick=()=>{ const m=inp.value.trim(), key=w.k+"|"+w.r;
      if(m||S().p[key]) S().p[key]={m,t:Date.now()};
      ST.save(); back=null; TU.go("scrittoio"); };
    $("sc_skip").onclick=()=>{ back=null; idx++; TU.go("scrittoio"); };
    $("sc_prev").onclick=()=>{ const r=Object.entries(S().p).filter(([,v])=>v&&v.m).sort((a,b)=>b[1].t-a[1].t)[0];
      if(r){ const kr=r[0].split("|"); back=P.find(x=>x.k===kr[0]&&x.r===kr[1])||null; } TU.go("scrittoio"); };
    $("sc_play").onclick=()=>{ try{ const a=new Audio(w.h?"audio/tts/"+w.h:""); a.play().catch(()=>SAY.say(w.r)); }
      catch(e){ SAY.say(w.r); } };
  }

  /* ---- glosse dei kanji ---- */
  /* in coda: i kanji senza la glossa di Giorgio, comprese le bozze di Claude da confermare */
  const codaKanji=()=>Object.entries(window.OKU_KANJI||{}).filter(([k,o])=>o.lv===klv&&!o.it&&
    !(S().k[k]&&S().k[k].m)&&!(KJ[k]&&KJ[k][1]&&!/^en: /.test(KJ[k][1])&&!KJ[k][3]));
  const grKanji=coda=>{ const l=coda.filter(([k,o])=>o.itb&&!saltate.has("k"+k));
    return [l.slice(0,20).map(([k,o])=>({sez:"k",key:k,ja:k,r:[o.on,o.kun].filter(Boolean).join(" · "),m:o.itb,nota:enTag+esc(o.en||"")})),Math.max(0,l.length-20)]; };
  function vKanji(){
    if(!OKU_LOADED["kanji-det"]) wait("kanji-det");
    const coda=codaKanji();
    let h='<div class="rail" id="sc_kl">'+[4,3,2,1,0].map(n=>'<button class="pill" data-l="'+n+'" aria-pressed="'+
      (n===klv)+'">'+(n?"N"+n:"oltre N1")+'</button>').join("")+'</div><p class="pm">'+(klv?"N"+klv:"Oltre N1")+' · '+coda.length+' kanji da scrivere o da rivedere (bozze)</p>';
    h+=modo(); if(gruppo) return h+vGruppo(...grKanji(coda));
    if(!coda.length) return h+'<p class="tie">Tutti i kanji di questo livello hanno la glossa.</p>';
    if(kidx>=coda.length) kidx=0;
    const [k,o]=coda[kidx];
    return h+'<div class="sc-card"><div class="dz-head"><span class="dz-big jp">'+k+'</span><span class="dz-r">'+
      esc(o.on||"")+(o.kun?" · "+esc(o.kun):"")+'</span></div><p class="dz-gl">'+enTag+esc(o.en||"")+'</p>'+
      (o.c?'<p class="dz-s">componenti: <span class="jp">'+o.c.map(esc).join(" ")+'</span></p>':"")+
      (o.o?'<p class="dz-s">字源 '+esc(o.ot||"")+": "+esc(o.o.slice(0,220))+'</p>'
        :o.oe?'<p class="dz-s">字源 '+enTag+esc(o.oe.slice(0,220))+'</p>':"")+
      (o.itb?'<p class="pm">Bozza di Claude già nel campo: confermala con Invio, oppure correggila.</p>':"")+
      '<div class="tfield sc-in"><input id="sc_k" autocomplete="off" placeholder="glossa italiana del kanji" value="'+esc(o.itb||"")+'"></div>'+
      '<div class="bar"><button class="btn quiet" id="sc_kskip">Salta</button><button class="btn" id="sc_ksave">Salva e avanti<span class="sc-enter"> ↵</span></button></div></div>';
  }
  function wKanji(){
    document.querySelectorAll("#sc_kl [data-l]").forEach(b=>b.onclick=()=>{ klv=+b.dataset.l; kidx=0; TU.go("scrittoio"); });
    if(gruppo) return wGruppo(grKanji(codaKanji())[0]);
    const inp=$("sc_k"); if(!inp) return;
    const c=codaKanji()[kidx], k=c&&c[0];
    inp.focus(); inp.onkeydown=e=>{ if(e.key==="Enter"){ e.preventDefault(); $("sc_ksave").click(); } };
    $("sc_ksave").onclick=()=>{ const m=inp.value.trim(); if(k&&m){ S().k[k]={m,t:Date.now()}; applyKJ(); ST.save(); }
      TU.go("scrittoio"); };
    $("sc_kskip").onclick=()=>{ kidx++; TU.go("scrittoio"); };
  }

  /* ---- spiegazioni di grammatica ---- */
  const codaGram=()=>(window.OKU_GRAM||[]).filter(g=>g.lv===glv&&(g.b||!g.it)&&!gsua(g));
  const grGram=coda=>{ const l=coda.filter(g=>g.b&&!saltate.has("g"+gkey(g)));
    return [l.slice(0,5).map(g=>({sez:"g",key:gkey(g),ja:SCHEMA(g.s),r:"",m:g.it,nota:g.ex.length?'<span class="jp">'+esc(g.ex[0][0])+'</span>':""})),Math.max(0,l.length-5)]; };
  function vGram(){
    if(!window.OKU_GRAM) return wait("grammatica");
    const coda=codaGram();
    let h='<div class="rail" id="sc_gl">'+[5,4,3,2,1].map(n=>'<button class="pill" data-l="'+n+'" aria-pressed="'+(n===glv)+'">N'+n+'</button>').join("")+
      '</div><p class="pm">N'+glv+' · '+coda.length+(coda.length===1?" spiegazione":" spiegazioni")+' da scrivere o da rivedere (bozze)</p>'+modo();
    if(gruppo) return h+vGruppo(...grGram(coda));
    if(!coda.length&&!gback) return h+'<p class="tie">Tutti i punti di questo livello hanno la tua spiegazione.</p>';
    if(gidx>=coda.length) gidx=0;
    const g=gback||coda[gidx];
    return h+'<div class="sc-card"><p class="mi-gs">'+esc(SCHEMA(g.s))+'</p>'+(g.ex.length?'<div class="dz-ex">'+g.ex.map(e=>'<p><span class="dz-ja" lang="ja">'+esc(e[0])+'</span>'+
      (e[1]?'<br><span class="dz-tr">'+(e[2]==="en"?enTag:"")+esc(e[1])+'</span>':"")+'</p>').join("")+'</div>':'<p class="dz-s">Nessuna frase d\'esempio trovata.</p>')+
      (gramBozza(g)?'<p class="pm">Bozza di Claude già nel campo: confermala, oppure correggila.</p>':"")+
      '<div class="sc-in"><textarea id="sc_gt" aria-label="Spiegazione italiana" placeholder="la tua spiegazione">'+esc(gram(g))+'</textarea></div>'+
      '<div class="bar"><span><button class="btn quiet" id="sc_gprev">Correggi l\'ultima</button> <button class="btn quiet" id="sc_gskip">Salta</button></span>'+
      '<button class="btn" id="sc_gsave">Salva e avanti<span class="sc-enter"> Ctrl ↵</span></button></div></div>';
  }
  function wGram(){
    document.querySelectorAll("#sc_gl [data-l]").forEach(b=>b.onclick=()=>{ glv=+b.dataset.l; gidx=0; gback=null; TU.go("scrittoio"); });
    if(!window.OKU_GRAM) return; if(gruppo) return wGruppo(grGram(codaGram())[0]);
    const inp=$("sc_gt"), g=gback||codaGram()[gidx]; if(!inp||!g) return;
    inp.onkeydown=e=>{ if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){ e.preventDefault(); $("sc_gsave").click(); } };
    $("sc_gsave").onclick=()=>{ const m=inp.value.trim(), k=gkey(g); if(m||S().g[k]) S().g[k]={m,t:Date.now()}; ST.save(); gback=null; TU.go("scrittoio"); };
    $("sc_gskip").onclick=()=>{ if(!gback) gidx++; gback=null; TU.go("scrittoio"); };
    $("sc_gprev").onclick=()=>{ const u=Object.entries(S().g).filter(([,v])=>v&&v.m).sort((a,b)=>b[1].t-a[1].t)[0];
      if(u){ gback=OKU_GRAM.find(x=>gkey(x)===u[0])||null; if(gback) glv=gback.lv; } TU.go("scrittoio"); };
  }

  /* ---- accento: le discordanze fra Kanjium e Wikizionario, da ascoltare ---- */
  function vAccento(){
    const R=window.OKU_REV; if(!R) return wait("revisione");
    const fatte=R.accento.filter(x=>S().ac[x.k+"|"+x.r]).length;
    return '<p class="pm">Le due fonti non concordano: ascolta le versioni e scegli quella giusta. '+fatte+" su "+
      R.accento.length+' decise.</p>'+R.accento.map((x,i)=>{ const ch=S().ac[x.k+"|"+x.r], cand=[...new Set([x.kj].concat(x.wt))];
      return '<div class="sc-card"><div class="dz-head"><span class="jp" style="font-size:1.5rem">'+esc(x.k)+'</span><span class="dz-r">'+
        esc(x.r)+" · "+esc(x.g)+'</span></div><div class="sc-acc">'+cand.map(n=>{ const on=ch&&ch.n===n;
        const chi=(n===x.kj?"Kanjium":"")+(n===x.kj&&x.wt.includes(n)?" e ":"")+(x.wt.includes(n)?"Wikizionario":"");
        return '<div class="sc-opt'+(on?" on":"")+'">'+DZ.tono(x.r,n)+'<small>'+chi+'</small><span>'+
          ((x.au||{})[n]?'<button class="btn quiet" data-ap="'+i+"|"+n+'">Ascolta</button> ':"")+
          '<button class="btn'+(on?"":" quiet")+'" data-ac="'+i+"|"+n+'">'+(on?"Scelta":"Scegli")+'</button></span></div>'; }).join("")+
        '</div></div>'; }).join("");
  }
  function wAccento(){
    const R=window.OKU_REV; if(!R) return;
    document.querySelectorAll("[data-ap]").forEach(b=>b.onclick=()=>{ const p=b.dataset.ap.split("|"), x=R.accento[+p[0]];
      const f=(x.au||{})[p[1]]; if(f){ try{ new Audio("audio/alt/"+f).play().catch(()=>{}); }catch(e){} } });
    document.querySelectorAll("[data-ac]").forEach(b=>b.onclick=()=>{ const p=b.dataset.ac.split("|"), x=R.accento[+p[0]];
      S().ac[x.k+"|"+x.r]={n:+p[1],t:Date.now()}; ST.save(); TU.go("scrittoio"); });
  }

  /* ---- revisione del campione ---- */
  function vRevisione(){
    const R=window.OKU_REV; if(!R) return wait("revisione");
    const fatte=R.campione.filter(x=>(S().rv[x.id]||{}).esito).length;
    return '<p class="pm">Un campione a caso dei dati raccolti: se è pulito, lo è probabilmente anche il resto. '+fatte+" su "+
      R.campione.length+' controllate.</p>'+R.campione.map((x,i)=>{ const v=S().rv[x.id]||{};
      return '<div class="sc-rev'+(v.esito?" fatto":"")+'"><p><b>'+esc(x.b)+"</b> · "+esc(x.lv)+' · <span class="jp">'+
        esc(x.v)+'</span></p><p class="dz-s">'+esc(x.d)+'</p><div class="chipset chips">'+["ok","errore","dubbio"].map(e=>
        '<button class="chip'+(v.esito===e?" on":"")+'" data-rv="'+i+"|"+e+'">'+e+'</button>').join("")+
        '<input class="sc-nota" data-rn="'+i+'" placeholder="nota" value="'+esc(v.nota||"")+'"></div></div>'; }).join("");
  }
  function wRevisione(){
    const R=window.OKU_REV; if(!R) return;
    document.querySelectorAll("[data-rv]").forEach(b=>b.onclick=()=>{ const p=b.dataset.rv.split("|"), x=R.campione[+p[0]];
      const v=S().rv[x.id]||{}; S().rv[x.id]={esito:v.esito===p[1]?"":p[1],nota:v.nota||"",t:Date.now()}; ST.save();
      TU.go("scrittoio"); });
    document.querySelectorAll("[data-rn]").forEach(inp=>inp.onchange=()=>{ const x=R.campione[+inp.dataset.rn];
      const v=S().rv[x.id]||{}; S().rv[x.id]={esito:v.esito||"",nota:inp.value.trim(),t:Date.now()}; ST.save(); });
  }

  function vista(){   /* non «view»: è il nome della variabile globale della sezione corrente */
    const n=["p","k","g"].reduce((s,x)=>s+Object.values(S()[x]).filter(v=>v&&v.m).length,0);
    const body=tab==="parole"?vParole():tab==="kanji"?vKanji():tab==="spiegazioni"?vGram():tab==="accento"?vAccento():vRevisione();
    return '<section class="panel glass"><h1>Scrittoio</h1><p class="kicker">'+n+(n===1?" voce scritta o confermata":" voci scritte o confermate")+" · si salvano da sole"+
      (OKU_SITO&&SYNC.on()?" e vanno nel Gist":"")+" · per renderle definitive nei dati, chiedi a Claude di importare le glosse</p>"+
      tabs()+body+'</section>';
  }
  function wire(){
    document.querySelectorAll("#sc_tab [data-t]").forEach(b=>b.onclick=()=>{ tab=b.dataset.t; TU.go("scrittoio"); });
    document.querySelectorAll("#sc_modo [data-gr]").forEach(b=>b.onclick=()=>{ gruppo=!!b.dataset.gr; TU.go("scrittoio"); });
    if(tab==="parole") wParole(); else if(tab==="kanji") wKanji(); else if(tab==="spiegazioni") wGram(); else if(tab==="accento") wAccento(); else wRevisione();
  }
  return {view:vista,wire,applyKJ,glossa,gram,gramBozza,apri(t,g){ tab=t; gruppo=!!g; }};
})();

