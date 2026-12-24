"""Costruisce app/index.html dall'artifact originale + i dati raccolti (app/dati/, da app_dati.py).

Uso:  python -I -X utf8 scripts/app_integra.py [percorso/artifact.html]
      (default: l'artifact più recente in app/originale/)

Non tocca l'originale: ogni modifica è una sostituzione ancorata a un testo esatto dell'artifact; se l'artifact
cambia e un'ancora non si trova più, lo script si ferma e dice quale. Modifiche:
  1. carica app/dati/kanji.js prima del codice dell'app;
  2. unisce a KJ/COMP i kanji N3–N1 e dell'estensione (senza glossa italiana: si vede l'inglese, marcato «en»);
  3. aggiorna le descrizioni dei livelli;
  4. aggiunge la sezione 辞書 (dizionario di tutti i livelli: lettura, furigana, accento, audio, esempi, kanji),
     che carica le parole di un livello solo quando lo si apre.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
# il modulo 文化 (stagioni, canzoni, temi) e i caricatori condivisi stanno in file propri
CULTURA_JS = (Path(__file__).parent / "app_cultura.js").read_text(encoding="utf-8")
CULTURA_CSS = (Path(__file__).parent / "app_cultura.css").read_text(encoding="utf-8")
UTENTE_JS = (Path(__file__).parent / "app_utente.js").read_text(encoding="utf-8")
SITO_CLAUDE_JS = (Path(__file__).parent / "app_sito_claude.js").read_text(encoding="utf-8")
NUVOLA_JS = (Path(__file__).parent / "app_nuvola.js").read_text(encoding="utf-8")
SCRITTOIO_JS = (Path(__file__).parent / "app_scrittoio.js").read_text(encoding="utf-8")
STUDIO_JS = (Path(__file__).parent / "app_studio.js").read_text(encoding="utf-8")
STUDIO_CSS = (Path(__file__).parent / "app_studio.css").read_text(encoding="utf-8")
TOMO_JS = (Path(__file__).parent / "app_tomo.js").read_text(encoding="utf-8")
TOMO_CSS = (Path(__file__).parent / "app_tomo.css").read_text(encoding="utf-8")
PERCORSO_JS = (Path(__file__).parent / "app_percorso.js").read_text(encoding="utf-8")
CONTO_JS = (Path(__file__).parent / "app_conto.js").read_text(encoding="utf-8")
SHIORI_JS = (Path(__file__).parent / "app_shiori.js").read_text(encoding="utf-8")
SHIORI_CSS = (Path(__file__).parent / "app_shiori.css").read_text(encoding="utf-8")
PERCORSO_CSS = (Path(__file__).parent / "app_percorso.css").read_text(encoding="utf-8")
RITOCCHI_JS = (Path(__file__).parent / "app_ritocchi.js").read_text(encoding="utf-8")
RITOCCHI_CSS = (Path(__file__).parent / "app_ritocchi.css").read_text(encoding="utf-8")


def conti() -> str:
    """Quanti contenuti ci sono, per la plancia (contati dai file di app/dati)."""
    import json as _j
    import re as _re
    d = APP / "dati"
    gruppi = {}
    for f in d.glob("parole-*.js"):
        gruppi[f.stem.replace("parole-", "")] = f.read_text(encoding="utf-8").count('{"k":')
    def n(name, key):
        p = d / name
        if not p.exists():
            return 0
        t = p.read_text(encoding="utf-8")
        m = _re.search(r"window\.%s=(.*);\s*$" % key, t, _re.S)
        return _j.loads(m.group(1)) if m else None
    let = n("letture.js", "OKU_LETTURE") or {"aozora": [], "nict": []}
    kj = (d / "kanji.js").read_text(encoding="utf-8").count('":{"lv":') if (d / "kanji.js").exists() else 0
    return _j.dumps({"gruppi": gruppi, "parole": sum(gruppi.values()), "kanji": kj,
                     "grammatica": len(n("grammatica.js", "OKU_GRAM") or []),
                     "letture": len(let["aozora"]) + len(let["nict"]), "canzoni": len(n("canzoni.js", "OKU_CANZ") or []),
                     "dialetti": len(n("dialetti.js", "OKU_DIALETTI") or [])})

PREF_X = r"""
/* la carta del Giappone: ciò che i dati raccolti sanno della prefettura (app/dati/prefetture.js) */
const TEMI_IT={cucina:"cucina","feste-calendario":"feste",dialetti:"dialetti",musica:"musica",
  "mito-folklore":"leggende e creature",storia:"storia",architettura:"architettura","bonsai-giardino":"giardini",
  "arti-tradizionali":"arti",abbigliamento:"abiti","simboli-stemmi":"simboli","budo-giochi":"arti marziali e giochi",
  "filosofia-religione":"religione",poesia:"poesia","manga-anime":"manga","scrittura-calligrafia":"scrittura",
  origami:"origami",onomatopee:"onomatopee"};
function PREFX(code){
  const g=GEO[code], o=g&&(window.OKU_PREF||{})[g.j]; if(!o) return "";
  const fmt=n=>Math.round(n).toLocaleString("it-IT");
  let s='<div class="pref-x"><div class="sect">Da esplorare</div><p class="pm">'+
    [o.k?'<span class="jp">'+esc(o.k)+'</span>':"",o.cap?'capoluogo <span class="jp">'+esc(o.cap)+'</span>':"",
     o.reg?'<span class="jp">'+esc(o.reg)+'</span>':"",o.pop?fmt(o.pop/1000)+" mila abitanti":"",
     o.km2?fmt(o.km2)+" km²":""].filter(Boolean).join(" · ")+'</p>';
  Object.entries(o.t||{}).sort((a,b)=>b[1].length-a[1].length).forEach(([t,v])=>{
    s+='<p class="pn"><b>'+esc(TEMI_IT[t]||t)+'</b> — '+v.map(x=>'<span class="jp">'+esc(x[0])+'</span>'+
      (x[1]&&x[1]!==x[0]?' <small>'+esc(x[1])+'</small>':"")).join(" · ")+'</p>'; });
  if(o.nj_n) s+='<p class="pn"><b>registrazioni dialettali NINJAL</b> — '+o.nj_n+(o.nj.length?": "+o.nj.map(esc).join(" · "):"")+'</p>';
  if(o.cz&&o.cz.length) s+='<p class="pn"><b>canzoni</b> — '+o.cz.map(x=>'<span class="jp">'+esc(x)+'</span>').join(" · ")+'</p>';
  return s+'<p class="pm">Voci dei temi che nominano la prefettura o il suo capoluogo (Wikipedia, CC BY-SA 4.0); '+
    'dati di base da Wikidata.</p></div>';
}

"""

KANJI_MERGE = r"""
/* --- dati dei livelli N4–N1 e dell'estensione (app/dati, scripts/app_dati.py) ---
   Un kanji senza glossa italiana mostra l'inglese di KANJIDIC2, marcato «en:»: la glossa resta da scrivere.
   Le scomposizioni nuove vengono da KRADFILE; quelle già scritte in Oku non si toccano. */
if(window.OKU_KANJI){
  Object.entries(OKU_KANJI).forEach(([k,o])=>{
    if(!KJ[k]) KJ[k]=[0,o.it||o.itb||(o.en?"en: "+o.en:""),o.lv,!o.it&&o.itb?1:0];
    else if(o.itb&&(!KJ[k][1]||/^en: /.test(KJ[k][1]))){ KJ[k][1]=o.itb; KJ[k][3]=1; }   /* KJ[k][3]=1: bozza di Claude */
    if(o.c&&!COMP[k]) COMP[k]=o.c.filter(p=>p!==k);
  });
}
"""

DZ = r"""
/* ===================== 辞書 — il dizionario di tutti i livelli ===================== */
/* Le parole stanno in app/dati/parole-<gruppo>.js e si caricano solo quando si apre il gruppo.
   Dove la glossa italiana non c'è ancora si vede l'inglese di JMdict, marcato «en»: non è una traduzione. */
const DZ=(function(){
  const GL=[["n5","N5"],["n4","N4"],["n3","N3"],["n2","N2"],["n1","N1"]];
  const GE=[["est-n5","N5"],["est-n4","N4"],["est-n3","N3"],["est-n2","N2"],["est-n1","N1"],["est-oltre","oltre N1"]];
  let grp=null, est=false, q="", shown=60, open=null, items=[];
  const loaded={}, loading={};
  function load(name){
    if(loaded[name]) return Promise.resolve();
    if(loading[name]) return loading[name];
    const one=f=>new Promise((ok,ko)=>{ const s=document.createElement("script");
      s.src="dati/"+f+".js"; s.onload=ok; s.onerror=()=>ko(new Error(f)); document.head.appendChild(s); });
    return loading[name]=Promise.all([one("parole-"+name),one("esempi-"+name)])
      .then(()=>{ loaded[name]=true; }).catch(e=>{ delete loading[name]; throw e; });
  }
  const words=g=>((window.OKU_PAROLE||{})[g]||[]);
  const exOf=(g,w)=>(((window.OKU_ESEMPI||{})[g]||{})[w.k+"|"+w.r]||[]);
  /* la glossa italiana: quella del record o, per l'N5, quella già scritta nel banco di Oku */
  let bankM=null;
  const itOf=w=>{ if(!bankM){ bankM={}; try{ BANK.forEach(b=>{ if(!bankM[b.k]) bankM[b.k]=b.m; }); }catch(e){} }
    return w.m||SC.glossa(w.k,w.r)||bankM[w.k]||w.mb||""; };   /* la glossa: dei dati, dello Scrittoio, del banco N5, poi la bozza */
  /* la glossa viene da una bozza di Claude (nessuna glossa dell'autore per questa parola) */
  const bozza=w=>!!w.mb&&!(w.m||SC.glossa(w.k,w.r)||bankM[w.k]);
  const BZ='<i class="dz-bz" title="bozza scritta da Claude: da rivedere nello Scrittoio">bozza</i>';
  const SPK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5h3.2L12 5.6v12.8L7.2 14.5H4z"/>'+
    '<path d="M15.8 9.1a4 4 0 0 1 0 5.8"/><path d="M18.4 6.6a7.6 7.6 0 0 1 0 10.8"/></svg>';
  function ruby(w){
    if(!w.f) return esc(w.k);
    return w.f.replace(/\[([^|\]]+)\|([^\]]+)\]|([^\[]+)/g,(m,a,b,c)=>c!==undefined?esc(c):
      '<ruby>'+esc(a)+'<rt>'+esc(b)+'</rt></ruby>');
  }
  const SMALL="ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ";
  function moras(r){ const o=[]; for(const c of r){
    if(SMALL.includes(c)&&o.length) o[o.length-1]+=c; else o.push(c); } return o; }
  /* lo schema tonale: 0 piatto, n = la voce scende dopo la n-esima mora (tratteggio = la particella che segue) */
  function tono(r,p){
    const m=moras(r), n=m.length;
    const hi=m.map((_,i)=>p===0?i>0:p===1?i===0:(i>0&&i<p));
    const st=20, odaka=p>0&&p===n, w=st*n+(odaka?st:0);
    const pts=hi.map((h,i)=>(i*st+10)+","+(h?6:18)).join(" ");
    const tail=odaka?'<polyline class="pt" points="'+((n-1)*st+10)+',6 '+(n*st+10)+',18"/>':"";
    return '<span class="dz-tono" title="schema tonale '+p+'"><svg width="'+w+'" height="24" viewBox="0 0 '+w+' 24">'+
      '<polyline points="'+pts+'"/>'+tail+'</svg><span class="mo">'+
      m.map((x,i)=>'<i class="'+(hi[i]?"h":"")+'">'+esc(x)+'</i>').join("")+'</span></span>';
  }
  let player=null;
  function play(w){
    const vc=VOCE(), src=vc==="dispositivo"?null:vc==="sintetica"?(w.h?"audio/tts/"+w.h:null)
      :w.u?"audio/umano/"+w.u:w.h?"audio/tts/"+w.h:null;
    if(!src){ SAY.say(w.r); return; }
    try{ if(player) player.pause(); player=new Audio(src);
      player.play().catch(()=>SAY.say(w.r)); }catch(e){ SAY.say(w.r); }
  }
  const enTag='<i class="dz-en">en</i> ';
  function row(w,i){
    const it=itOf(w);
    return '<button class="dz-row'+(open===i?" on":"")+'" data-i="'+i+'"><span class="dz-k">'+esc(w.k)+'</span>'+
      '<span class="dz-r">'+(w.k!==w.r?esc(w.r):"")+'</span><span class="dz-m">'+
      (it?esc(it)+(bozza(w)?' '+BZ:""):EN_OK()?enTag+esc((w.e||"").split("; ").slice(0,3).join("; ")):"")+'</span></button>';
  }
  function fonte(e){
    const m=/^tatoeba:(\d+)/.exec(e[4]||"");
    return (m?'<a href="https://tatoeba.org/it/sentences/show/'+m[1]+'" target="_blank" rel="noopener">Tatoeba #'+m[1]+'</a>'
      :"corpus NICT di Kyoto")+(e[3]?" · "+esc(e[3]):"");
  }
  function card(w,g){
    const it=itOf(w), ex=exOf(g,w), K=window.OKU_KANJI||{};
    const kj=[...new Set([...w.k])].filter(c=>K[c]);
    return '<div class="dz-card">'+
      '<div class="dz-head"><span class="dz-big jp">'+ruby(w)+'</span>'+
      '<button class="spk" data-play="1" aria-label="Ascolta '+esc(w.k)+'" title="Ascolta">'+SPK+'</button></div>'+
      (w.a!=null?tono(w.r,w.a):'<p class="dz-s">accento: non presente nelle fonti</p>')+
      '<p class="dz-gl">'+(it?esc(it)+(bozza(w)?' '+BZ+(EN_OK()&&w.e?' <small class="dz-s">'+enTag+esc(w.e)+'</small>':""):""):(EN_OK()?enTag+esc(w.e||"")+" ":"")+'<small class="dz-s">· glossa italiana da scrivere</small>')+'</p>'+
      (w.s?'<p class="dz-s">fuori dalle liste JLPT · livello stimato dal kanji più difficile</p>':"")+
      (kj.length?'<div class="dz-kjs">'+kj.map(KJROW).join("")+'</div>':"")+
      (ex.length?'<div class="dz-ex">'+ex.map(e=>'<p><span class="dz-ja">'+esc(e[0])+'</span>'+
        (e[1]?'<br><span class="dz-tr">'+(e[2]==="en"?enTag:"")+esc(e[1])+'</span>':"")+
        '<br><small>'+fonte(e)+'</small></p>').join("")+'</div>':"")+
      (TOMO.attivo()?'<p><button class="btn quiet" data-tomo="1">Chiedi a un amico giapponese</button></p>':"")+
      '<p class="dz-s">'+(w.u?"voce: "+esc(w.ua||"")+(w.ul?" · "+esc(w.ul):"")+" (Lingua Libre / Wikimedia Commons)"
        :w.h?"voce sintetica (Open JTalk, HTS Mei)":"")+'</p></div>';
  }
  const groups=()=>(est?GE:GL);
  /* il gruppo segue il livello scelto nella plancia, finché qui non se ne sceglie un altro */
  let lvSeen=null;
  function start(){ let lv=5; try{ lv=LV(); }catch(e){}
    if(!grp||lvSeen!==lv){ grp=(est?"est-n":"n")+lv; lvSeen=lv; } }
  function go(o){ if(o.mode) mode=o.mode; if(o.qkind) qkind=o.qkind; qz=null;
    if(o.q!=null){ q=String(o.q); shown=60; open=null; gopen=null; }
    if(o.open!=null){ if(mode==="grammatica") gopen=o.open; else open=o.open; }
    if(o.all) Promise.all(groups().map(([g])=>load(g).catch(()=>null))).then(()=>{ if(view==="jisho") draw(); }); }
  /* ---------- esercizio: lettura (kanji → kana) e accento. Non servono glosse italiane.
     Ripetizione a scatole (Leitner, 0–5) salvata nei progressi dell'app: ST.d().dz["parola|lettura"]. */
  let mode="consulta", qz=null, qkind="lettura";
  const box=()=>{ const d=ST.d(); if(!d.dz||typeof d.dz!=="object") d.dz={}; return d.dz; };
  const shuffle=a=>{ for(let i=a.length-1;i>0;i--){ const j=Math.floor(Math.random()*(i+1)); [a[i],a[j]]=[a[j],a[i]]; } return a; };
  function pickWord(){
    const B=box(), ws=words(grp).filter(w=>w.k!==w.r&&(qkind==="lettura"||(qkind==="accento"&&w.a!=null)||(qkind==="significato"&&itOf(w))));
    if(!ws.length) return null;
    /* prima le parole mai viste o in scatola bassa; un po' di caso perché l'ordine non si impari */
    const scored=ws.map(w=>({w,s:(B[w.k+"|"+w.r]??-1)+Math.random()*1.6})).sort((a,b)=>a.s-b.s);
    return scored[Math.floor(Math.random()*Math.min(8,scored.length))].w;
  }
  function newQuiz(){
    const w=pickWord(); if(!w){ qz=null; return; }
    if(qkind==="lettura"){
      const pool=words(grp).filter(x=>x.r!==w.r&&x.k!==x.r&&Math.abs(x.r.length-w.r.length)<=1);
      const near=pool.filter(x=>[...x.k].some(c=>w.k.includes(c)));   /* stesso kanji: il distrattore che inganna davvero */
      const opts=[w.r], add=x=>{ if(opts.length<4&&!opts.includes(x.r)) opts.push(x.r); };
      shuffle(near).forEach(add); shuffle(pool).forEach(add);
      qz={w,opts:shuffle(opts),ans:w.r,done:null};
    } else if(qkind==="significato"){   /* serve la glossa italiana: le parole senza non entrano */
      const it=itOf(w), opts=[it];
      shuffle(words(grp).map(itOf).filter(Boolean)).forEach(g=>{ if(opts.length<4&&!opts.includes(g)) opts.push(g); });
      qz={w,opts:shuffle(opts),ans:it,done:null};
    } else {
      const n=moras(w.r).length, cand=[w.a];
      shuffle([...Array(n+1).keys()]).forEach(p=>{ if(cand.length<Math.min(4,n+1)&&!cand.includes(p)) cand.push(p); });
      qz={w,opts:shuffle(cand),ans:w.a,done:null};
    }
  }
  function answerQuiz(v){
    if(!qz||qz.done) return;
    const ok=String(v)===String(qz.ans), B=box(), key=qz.w.k+"|"+qz.w.r;
    B[key]=ok?Math.min(5,(B[key]??0)+1):0;
    const d=ST.d(); if(!d.dzg||typeof d.dzg!=="object") d.dzg={}; d.dzg[key]=grp.replace("est-","");  /* per i progressi per livello */
    qz.done={v,ok}; try{ CAL.segna(); ST.save(); }catch(e){}
    play(qz.w); draw();
  }
  function drawQuiz(){
    const app=$("app");
    if(!qz) newQuiz();
    const B=box(), ws=words(grp).filter(w=>w.k!==w.r), sapute=ws.filter(w=>(B[w.k+"|"+w.r]||0)>=3).length;
    const nome=(groups().find(x=>x[0]===grp)||["",""])[1];
    let h='<section class="panel glass"><h1>'+(qkind==="lettura"?"Come si legge?":qkind==="significato"?"Che cosa vuol dire?":"Dove scende la voce?")+'</h1>'+
      '<p class="kicker">'+(est?"estensione · ":"")+nome+' · '+sapute+' su '+ws.length+' parole consolidate</p>';
    if(!qz){ app.innerHTML=h+'<p class="empty">Nessuna parola adatta in questo gruppo.</p></section>'; return; }
    const w=qz.w;
    h+='<p class="q">'+esc(w.k)+(qkind!=="lettura"?' <span class="dz-r">'+esc(w.r)+'</span>':"")+'</p><div class="opts">'+
      qz.opts.map(o=>{ const st=qz.done?(String(o)===String(qz.ans)?" good":String(o)===String(qz.done.v)?" bad":""):"";
        return '<button class="opt'+st+'" data-o="'+esc(String(o))+'"'+(qz.done?" disabled":"")+'>'+
          (qkind==="lettura"?'<span class="jp">'+esc(o)+'</span>':qkind==="significato"?esc(o):tono(w.r,o))+'</button>'; }).join("")+'</div>';
    if(qz.done){
      const it=itOf(w);
      h+='<div class="fb"><b class="jp">'+ruby(w)+'</b> '+(w.a!=null?tono(w.r,w.a):"")+'<br>'+
        (it?esc(it)+(bozza(w)?' '+BZ:""):enTag+esc(w.e||""))+(qz.done.ok?"":'<br><small>Torna presto: la parola riparte dalla prima scatola.</small>')+'</div>'+
        '<div class="bar"><button class="btn quiet" id="dz_play">Riascolta</button><button class="btn" id="dz_next">Avanti</button></div>';
    }
    h+='<p class="foot">Le parole sbagliate tornano subito, quelle giuste sempre più di rado. Una parola è consolidata '+
      'dopo tre risposte giuste di fila.</p></section>';
    app.innerHTML=h;
    app.querySelectorAll("[data-o]").forEach(b=>b.onclick=()=>answerQuiz(b.dataset.o));
    const nx=$("dz_next"); if(nx){ nx.onclick=()=>{ newQuiz(); draw(); }; try{ nx.focus(); }catch(e){} }
    const pl=$("dz_play"); if(pl) pl.onclick=()=>play(qz.w);
  }
  /* ---------- 文法: i punti grammaticali del livello, con le frasi d'esempio ---------- */
  let gopen=null;
  function drawGram(){
    const app=$("app");
    if(!window.OKU_GRAM){
      app.innerHTML='<section class="panel glass"><h1>文法</h1><p class="kicker dots">Carico la grammatica</p></section>';
      LOADJS("grammatica").then(()=>{ if(view==="jisho") draw(); }).catch(()=>{}); return; }
    const lv=parseInt(grp.replace(/\D/g,""),10)||1, Q=q.toLowerCase();
    const list=OKU_GRAM.filter(g=>q?(g.s.toLowerCase().includes(Q)||SCHEMA(g.s).toLowerCase().includes(Q)||SC.gram(g).toLowerCase().includes(Q)||g.ex.some(e=>e[0].includes(q))):g.lv===lv);
    let h='<section class="panel glass"><h1>文法</h1><p class="kicker">'+(q?"«"+esc(q)+"» · "+list.length+" punti"
      :"N"+lv+" · "+list.length+" punti grammaticali")+'</p>';
    h+=list.map((g,i)=>{ const sp=SC.gram(g), bz=SC.gramBozza(g)?' '+BZ:""; return '<button class="dz-row'+(gopen===i?" on":"")+'" data-gi="'+i+'"><span class="dz-k">'+esc(SCHEMA(g.s))+
      '</span><span class="dz-r">N'+g.lv+bz+'</span><span class="dz-m">'+(sp?esc(sp.length>80?sp.slice(0,80)+"…":sp):g.ex.length+" esempi")+
      '</span></button>'+(gopen===i?'<div class="dz-card">'+(sp?'<p class="dz-gl">'+esc(sp)+bz+'</p>'
        :'<p class="dz-s">Spiegazione italiana da scrivere.</p>')+(g.ex.length?'<div class="dz-ex">'+g.ex.map(e=>
        '<p><span class="dz-ja">'+esc(e[0])+'</span>'+(e[1]?'<br><span class="dz-tr">'+(e[2]==="en"?enTag:"")+esc(e[1])+
        '</span>':"")+'<br><small>'+fonte(e)+'</small></p>').join("")+'</div>'
        :'<p class="dz-s">Nessuna frase d\'esempio trovata.</p>')+(TOMO.attivo()?'<p><button class="btn quiet" data-tomog="'+i+
        '">Chiedi a un amico giapponese</button></p>':"")+'</div>':""); }).join("");
    h+='<p class="foot">Schema e livello dalla lista di grammatica del progetto Japanese Language Data (bozza, '+
      'CC BY-SA 4.0); esempi da Tatoeba (CC BY 2.0 FR). Le spiegazioni segnate «bozza» sono scritte da Claude e aspettano la revisione nello Scrittoio.</p></section>';
    app.innerHTML=h;
    app.querySelectorAll("[data-gi]").forEach(b=>b.onclick=()=>{ const i=+b.dataset.gi; gopen=gopen===i?null:i; draw(); });
    app.querySelectorAll("[data-tomog]").forEach(b=>b.onclick=e=>{ e.stopPropagation();
      TOMO.componi({tipo:"domanda",testo:"",rif:{g:list[+b.dataset.tomog].s}}); });
  }
  function nav(){
    const cur=mode==="esercizio"?qkind:mode;
    return '<div class="rail" id="dz_mode">'+[["consulta","Parole"],["grammatica","文法 grammatica"],
      ["lettura","Esercizio: lettura"],["accento","Esercizio: accento"],["significato","Esercizio: significato"]]
      .map(([m,t])=>'<button class="pill" data-m="'+m+'" aria-pressed="'+(cur===m)+'">'+t+'</button>').join("")+'</div>'+
      (mode!=="esercizio"?'<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/>'+
      '<path d="M20 20l-3.5-3.5"/></svg><input id="dz_q" type="search" autocomplete="off" '+
      'placeholder="Cerca: kanji, kana, italiano, inglese" value="'+esc(q)+'"></div>':"")+
      '<div class="rail" id="dz_g">'+groups().map(([g,t])=>'<button class="pill" data-g="'+g+'" aria-pressed="'+
      (g===grp)+'">'+t+'</button>').join("")+
      '<button class="pill" id="dz_est" aria-pressed="'+est+'" title="Parole frequenti fuori dalle liste JLPT">'+
      'Estensione</button></div>';
  }
  function wireNav(){
    $("dz_mode").querySelectorAll("[data-m]").forEach(b=>b.onclick=()=>{
      const m=b.dataset.m; if(m==="consulta"||m==="grammatica") mode=m; else { mode="esercizio"; qkind=m; }
      qz=null; setView("jisho"); });
    $("dz_g").querySelectorAll("[data-g]").forEach(b=>b.onclick=()=>{
      grp=b.dataset.g; shown=60; open=null; qz=null; setView("jisho"); });
    $("dz_est").onclick=()=>{ est=!est;
      grp=est?"est-"+grp:(grp==="est-oltre"?"n1":grp.replace("est-",""));
      shown=60; open=null; qz=null; setView("jisho"); };
    let t=null;
    if($("dz_q")) $("dz_q").oninput=e=>{ clearTimeout(t); t=setTimeout(()=>{ q=e.target.value.trim(); shown=60; open=null; draw(); },250); };
  }
  function draw(){
    const app=$("app");
    /* letture, tratti e origine dei kanji arrivano con il dizionario: al primo arrivo si ridisegna */
    if(!OKU_LOADED["kanji-det"]) LOADJS("kanji-det").then(()=>{ if(view==="jisho") draw(); }).catch(()=>{});
    if(mode==="grammatica") return drawGram();
    if(!loaded[grp]){
      app.innerHTML='<section class="panel glass"><h1>辞書</h1><p class="kicker dots">Carico le parole</p></section>';
      load(grp).then(()=>{ if(view==="jisho") draw(); }).catch(()=>{
        app.innerHTML='<section class="panel glass"><h1>辞書</h1><p class="empty">Non trovo i dati di questo '+
          'gruppo (cartella dati/ accanto alla pagina).</p></section>'; });
      return;
    }
    if(mode==="esercizio") return drawQuiz();
    if(q){ const Q=q.toLowerCase(), RQ=/^[a-z' -]{2,}$/.test(Q)?Q.replace(/[' ]/g,""):null; items=[];
      groups().forEach(([g])=>{ if(!loaded[g]) return; words(g).forEach(w=>{
        if(w.k.includes(q)||w.r.includes(q)||itOf(w).toLowerCase().includes(Q)||(w.e||"").toLowerCase().includes(Q)||
           (RQ&&ROMA.to(w.r).replace(/'/g,"")===RQ))
          items.push({w,g}); }); });
    } else items=words(grp).map(w=>({w,g:grp}));
    const nome=(groups().find(x=>x[0]===grp)||["",""])[1];
    const tot=items.length, vis=items.slice(0,shown);
    let h='<section class="panel glass"><h1>辞書</h1><p class="kicker">'+(q?"«"+esc(q)+"» · "+tot+" risultati"
      :(est?"estensione · livello stimato ":"")+nome+" · "+tot+" parole")+'</p>';
    if(q&&groups().some(([g])=>!loaded[g]))
      h+='<p><button class="btn quiet" id="dz_all">Cerca anche negli altri livelli</button></p>';
    h+='<div class="dz-list">'+vis.map((x,i)=>row(x.w,i)+(open===i?card(x.w,x.g):"")).join("")+'</div>';
    if(tot>shown) h+='<div class="bar"><span>'+shown+" di "+tot+'</span><button class="btn quiet" id="dz_more">Altre</button></div>';
    h+='<p class="foot">'+(est?"Parole frequenti di JMdict fuori dalle liste JLPT: il livello è stimato dal kanji "+
      "più difficile. ":"")+"Dove la glossa italiana non c'è ancora compare l'inglese di JMdict, marcato «en». "+
      "Accento: Kanjium e Wikizionario. Audio: registrazioni di Lingua Libre quando ci sono, altrimenti voce "+
      "sintetica Open JTalk (HTS Mei, CC BY 3.0). Esempi: Tatoeba (CC BY 2.0 FR) e corpus NICT di Kyoto (CC BY-SA 3.0). "+
      '<a href="LICENZE.md" target="_blank" rel="noopener">Fonti e licenze</a>.</p></section>';
    app.innerHTML=h;
    app.querySelectorAll(".dz-row").forEach(b=>b.onclick=()=>{ const i=+b.dataset.i; open=open===i?null:i; draw(); });
    app.querySelectorAll("[data-play]").forEach(b=>b.onclick=e=>{ e.stopPropagation(); if(open!=null) play(items[open].w); });
    KJWIRE(app);   /* 筆順 */
    app.querySelectorAll("[data-tomo]").forEach(b=>b.onclick=e=>{ e.stopPropagation(); const w=items[open].w;
      TOMO.componi({tipo:"parola",testo:w.k,rif:{k:w.k,r:w.r,e:String(itOf(w)||w.e||"").slice(0,120)}}); });
    const m=$("dz_more"); if(m) m.onclick=()=>{ shown+=120; draw(); };
    const a=$("dz_all"); if(a) a.onclick=()=>{ a.disabled=true;
      Promise.all(groups().map(([g])=>load(g).catch(()=>null))).then(draw); };
    try{ linkAll(app); }catch(e){}
  }
  return {start,nav,wireNav,draw,go,tono,play,glossa:itOf,bozza,BZ,sub:()=>mode==="esercizio"?qkind:mode};
})();

"""

CSS = r"""
/* 辞書 */
.tab[data-v="jisho"]{font-family:var(--mincho);font-size:.95rem}
.dz-list{display:grid}
.dz-row{display:grid;grid-template-columns:minmax(3.4rem,auto) minmax(4.5rem,auto) 1fr;gap:.15rem .8rem;
  align-items:baseline;width:100%;text-align:left;border:none;border-top:1px solid var(--line-2);background:none;
  color:var(--ink);font:inherit;padding:.55rem .1rem;cursor:pointer}
.dz-row:first-child{border-top:none}
.dz-row:hover .dz-k,.dz-row.on .dz-k{color:var(--ai)}
.dz-k{font-family:var(--mincho);font-size:1.2rem;transition:color .2s}
.dz-r{font-family:var(--mincho);font-size:.84rem;color:var(--ink-3)}
.dz-m{font-size:.88rem;color:var(--ink-2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.dz-bz{font-style:normal;font-size:.62rem;color:var(--ink-2);border:1px dashed var(--line);border-radius:4px;padding:0 .25rem;margin-left:.25rem;vertical-align:.1em}
/* lo Scrittoio a gruppi: più bozze insieme, da scorrere e confermare */
.sc-in textarea,.sc-r textarea{width:100%;box-sizing:border-box;border:1px solid var(--line-2);background:var(--glass-2);color:var(--ink);
  font:inherit;font-size:1rem;line-height:1.5;border-radius:10px;padding:.55rem .7rem;resize:vertical;min-height:6.5rem}
.sc-r{display:grid;grid-template-columns:minmax(7rem,12rem) 1fr auto;gap:.2rem .8rem;align-items:center;border-top:1px solid var(--line-2);padding:.5rem 0}
.sc-r>.sc-rt{min-width:0;overflow-wrap:anywhere}
.sc-r>.sc-rt b{font-weight:500;font-size:1.15rem}
.sc-r>.sc-rt small{display:block;color:var(--ink-3);font-size:.78rem}
.sc-r>.sc-rn{grid-column:1/-1;margin:0;font-size:.78rem;color:var(--ink-3);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.sc-r input{width:100%;box-sizing:border-box;min-width:0;border:1px solid var(--line-2);background:var(--glass-2);color:var(--ink);font:inherit;
  font-size:1rem;border-radius:10px;padding:.45rem .6rem}
.sc-r input:focus-visible,.sc-r textarea:focus-visible,.sc-in textarea:focus-visible{outline:2px solid var(--ai);outline-offset:1px}
.sc-r.sc-no input,.sc-r.sc-no textarea{text-decoration:line-through;color:var(--ink-3)}
.sc-r .cbtn[aria-pressed=true]{color:var(--ai);border-color:var(--ai)}
@media (max-width:560px){ .sc-r{grid-template-columns:1fr auto} .sc-r>.sc-rt{grid-column:1/-1} }
.dz-en{font-style:normal;font-size:.64rem;color:var(--ink-3);border:1px solid var(--line-2);border-radius:4px;
  padding:0 .25rem;margin-right:.15rem;vertical-align:.1em}
.dz-card{border:1px solid var(--line-2);background:var(--glass-2);border-radius:13px;padding:.85rem .95rem;
  margin:.15rem 0 .7rem;animation:rise .3s cubic-bezier(.2,.7,.3,1) both}
.dz-head{display:flex;align-items:center;gap:.5rem}
.dz-big{font-size:2rem;line-height:1.6}
.dz-big rt{font-size:.4em;color:var(--ink-3)}
.dz-gl{margin:.45rem 0 .2rem;color:var(--ink);font-size:.95rem}
.dz-s{font-size:.75rem;color:var(--ink-3);margin:.25rem 0 0}
.dz-tono{display:inline-flex;flex-direction:column;margin:.1rem 0 .2rem}
.dz-tono svg{display:block;overflow:visible}
.dz-tono polyline{fill:none;stroke:var(--ai);stroke-width:1.8;stroke-linejoin:round;stroke-linecap:round}
.dz-tono polyline.pt{stroke-dasharray:3 3;opacity:.7}
.dz-tono .mo{display:flex}
.dz-tono .mo i{font-style:normal;width:20px;text-align:center;font-family:var(--mincho);font-size:.78rem;color:var(--ink-3)}
.dz-tono .mo i.h{color:var(--ink)}
.dz-kjs{display:grid;gap:.5rem;margin:.8rem 0 .2rem}
.dz-kj{display:flex;gap:.7rem;align-items:flex-start;font-size:.86rem;color:var(--ink-2);line-height:1.5}
.dz-kj b{font-size:1.7rem;font-weight:500;color:var(--ink);line-height:1.1;flex:0 0 auto}
.dz-kj small{color:var(--ink-3)}
.dz-o{display:inline-block;margin-top:.15rem}
.dz-kj>span:nth-child(2){flex:1;min-width:0}
.dz-strk{display:flex;flex-direction:column;align-items:flex-end;gap:.3rem;flex:0 0 auto}
.dz-sv{width:96px;height:96px;background:var(--glass);border:1px solid var(--line-2);border-radius:10px}
.dz-sv path{fill:none;stroke:var(--ink);stroke-width:3.6;stroke-linecap:round;stroke-linejoin:round;
  stroke-dasharray:300;stroke-dashoffset:300;animation:dztr .5s ease forwards}
.dz-sv path.gh{stroke:var(--ink-3);opacity:.18;stroke-dashoffset:0;animation:none}
@keyframes dztr{to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.dz-sv path{animation:none;stroke-dashoffset:0}}
.dz-ex p{margin:.7rem 0 0;font-size:.9rem;border-left:2px solid var(--ai-soft);padding-left:.7rem;color:var(--ink-2)}
.dz-ja{font-family:var(--mincho);font-size:1.04rem;color:var(--ink)}
.dz-ex small{font-size:.72rem;color:var(--ink-3)}
.dz-ex a{color:var(--ink-3)}
.pref-x .pn small{color:var(--ink-3)}
.foot.legal{font-size:.72rem;margin-top:2.2rem}
/* accessibilità: il rosso del testo evidenziato nei volumi, in chiaro, arriva a 4,5:1 (in scuro va già bene) */
:root{--ai-txt:#9F4428}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--ai-txt:var(--ai)}}
:root[data-theme="dark"]{--ai-txt:var(--ai)}
.vol .big{color:var(--ai-txt)}
.foot.legal,.foot.legal a{color:var(--ink-2)}
@media (max-width:30rem){.dz-row{grid-template-columns:auto 1fr}.dz-m{grid-column:1/-1}}
"""

PATCHES = [
    # 1. i kanji prima del codice
    ("</div>\n\n<script>\n", "</div>\n\n<script src=\"dati/kanji.js\"></script>\n"
     "<script src=\"dati/prefetture.js\"></script>\n<script>\n"),
    # 2. unione ai dati dell'app, subito dopo l'aggancio dell'N4
    ("Object.assign(COMP,COMP4); Object.assign(COMP_GLOSS,CG4);\n",
     "Object.assign(COMP,COMP4); Object.assign(COMP_GLOSS,CG4);\n" + KANJI_MERGE),
    # 3. descrizioni dei livelli
    ('{id:4,t:"N4",d:"caratteri e scomposizioni; letture e parole da scrivere"}',
     '{id:4,t:"N4",d:"caratteri e scomposizioni; parole nel 辞書 (glosse da scrivere)"}'),
    ('{id:3,t:"N3",d:"da scrivere"}', '{id:3,t:"N3",d:"kanji (glossa inglese, italiana da scrivere) e parole nel 辞書"}'),
    ('{id:2,t:"N2",d:"da scrivere"}', '{id:2,t:"N2",d:"kanji (glossa inglese, italiana da scrivere) e parole nel 辞書"}'),
    ('{id:1,t:"N1",d:"da scrivere"}', '{id:1,t:"N1",d:"kanji (glossa inglese, italiana da scrivere) e parole nel 辞書"}'),
    # il percorso: la prima scheda della barra
    ('    <button class="tab" role="tab" aria-controls="app" data-v="leggere" aria-selected="true">Leggere</button>\n',
     '    <button class="tab" role="tab" aria-controls="app" data-v="michi" aria-selected="false"\n'
     '      title="道 michi — il percorso, passo per passo">道</button>\n'
     '    <button class="tab" role="tab" aria-controls="app" data-v="leggere" aria-selected="true">Leggere</button>\n'),
    # 4. la scheda 辞書 accanto ad Ascolto
    ('data-v="ascolto" aria-selected="false">Ascolto</button>\n',
     'data-v="ascolto" aria-selected="false">Ascolto</button>\n'
     '    <button class="tab" role="tab" aria-controls="app" data-v="jisho" aria-selected="false"\n'
     '      title="辞書 jisho — il dizionario di tutti i livelli">辞書</button>\n'
     '    <button class="tab" role="tab" aria-controls="app" data-v="bunka" aria-selected="false"\n'
     '      title="文化 bunka — la cultura: stagioni, canzoni, temi">文化</button>\n'),
    ("/* ===================== router ===================== */",
     UTENTE_JS.replace("__CONTI__", conti()) + SCRITTOIO_JS + CULTURA_JS + PREF_X + DZ + STUDIO_JS + TOMO_JS + PERCORSO_JS + SHIORI_JS + CONTO_JS + RITOCCHI_JS +
     "/* ===================== router ===================== */"),
    # la pagina utente: la plancia (prima pagina) e «Dati e dispositivi» accanto alle pagine che c'erano
    ('  let page="profilo";\n', '  let page="plancia";\n'),
    ('      [["profilo","Chi sei"],["ritratto","Ritratto"],["fuoco","Il tuo fuoco"],\n'
     '       ["lessico","Il lessico del fuoco"]].map(x=>',
     '      [["plancia","Plancia"],["profilo","Chi sei"],["ritratto","Ritratto"],["fuoco","Il tuo fuoco"],\n'
     '       ["lessico","Il lessico del fuoco"],["scrittoio","Scrittoio"],["tomo","文通"],["dati","Dati e dispositivi"]].map(x=>'),
    ('  function draw(){\n    if(page==="ritratto"){ $("app").innerHTML=viewRitratto(); wireRitratto(); animate();',
     '  function draw(){\n'
     '    if(page==="plancia"){ $("app").innerHTML=PL.view(); PL.wire(); animate();\n'
     '      $("foot").textContent="Il livello e le preferenze scelti qui valgono in tutte le sezioni."; return; }\n'
     '    if(page==="scrittoio"){ $("app").innerHTML=SC.view(); SC.wire();\n'
     '      $("foot").textContent="Le glosse sono tue: © Giorgio Berti, tutti i diritti riservati."; return; }\n'
     '    if(page==="tomo"){ $("app").innerHTML=TOMO.vista(); TOMO.wireVista();\n'
     '      $("foot").textContent="Le correzioni e le note del tuo amico restano sue: non entrano nelle glosse né nei dati pubblici."; return; }\n'
     '    if(page==="dati"){ $("app").innerHTML=PL.viewDati(); PL.wireDati(); animate();\n'
     '      $("foot").textContent=""; return; }\n'
     '    if(page==="ritratto"){ $("app").innerHTML=viewRitratto(); wireRitratto(); animate();'),
    ('    $("foot").textContent="Quello che scrivi qui resta sul tuo dispositivo e segue il tuo account.";\n  }\n  return {nav,wireNav,draw};',
     '    $("foot").textContent="Quello che scrivi qui resta sul tuo dispositivo e segue il tuo account.";\n  }\n'
     '  return {nav,wireNav,draw,go:p=>{ page=p; setView("tu"); },sub:()=>page};'),
    # la scheda della prefettura sulla carta: sotto la nota, ciò che sanno i dati raccolti
    ("    if(p.note) s+='<p class=\"pn pnote\">'+p.note+'</p>';\n",
     "    if(p.note) s+='<p class=\"pn pnote\">'+p.note+'</p>';\n    s+=PREFX(sel);\n"),
    ("const MOD={leggere:VO,himo:HM,esercizi:EX,lessico:LX,legami:EN,tu:TU,mame:MM,ascolto:OT};",
     "const MOD={leggere:VO,himo:HM,esercizi:EX,lessico:LX,legami:EN,tu:TU,mame:MM,ascolto:OT,jisho:DZ,bunka:BK,tomo:TOMO.MODULO,michi:MICHI};\n"
     "try{ SYNC.start(); }catch(e){}\ntry{ CONTO.start(); }catch(e){}\ntry{ SC.applyKJ(); }catch(e){}"),
    # 縁: tre aree nuove per i kanji N3–N1 (prima finivano tutti fra «Componenti e radicali»), con i numerali
    # formali delle banconote; ogni area compare solo quando il livello di studio la raggiunge
    ('    {id:"n4",n:"四",t:"N4 — oltre i volumi",vol:-3}\n  ];',
     '    {id:"n4",n:"四",t:"N4 — oltre i volumi",vol:-3},\n'
     '    {id:"n3",n:"参",t:"N3 — a metà strada",vol:-4,lv:3},{id:"n2",n:"弐",t:"N2 — giornali e lavoro",vol:-5,lv:2},\n'
     '    {id:"n1",n:"壱",t:"N1 — la lingua piena",vol:-6,lv:1}\n  ];'),
    ('lx:"#C08A5A",cp:"#8E8274",nt:"#6E9A7E",n4:"#7E6AA0"};',
     'lx:"#C08A5A",cp:"#8E8274",nt:"#6E9A7E",n4:"#7E6AA0",n3:"#B0705E",n2:"#86944A",n1:"#A27A44"};'),
    ('    AREAS.forEach(a=>add("A:"+a.id,"area",a.t,a.id,{g:a.n,vol:a.vol}));',
     '    AREAS.forEach(a=>add("A:"+a.id,"area",a.t,a.id,Object.assign({g:a.n,vol:a.vol},a.lv?{lv:a.lv}:{})));'),
    ('add("K:"+k,"kanji",k,lv===4?"n4":(vol>0?"v"+vol:"cp"),{gloss:gl,vol,lv:lv||5}));',
     'add("K:"+k,"kanji",k,vol>0?"v"+vol:(lv>=1&&lv<=4?"n"+lv:"cp"),{gloss:gl,vol,lv:lv||5}));'),
    # accessibilità: il pulsante del profilo è una scheda, quindi deve stare in un gruppo di schede (tablist)
    ('  <button class="tab userbtn" role="tab"',
     '  <div role="tablist" aria-label="Il tuo profilo" style="display:contents">\n'
     '  <button class="tab userbtn" role="tab"'),
    ('    </svg></button>\n  <button class="coin"', '    </svg></button></div>\n  <button class="coin"'),
    # accessibilità: il testo secondario (--ink-3) arriva a 4,5:1 su tutti gli sfondi (WCAG AA); in chiaro
    # anche --ink-2 scende un poco, perché i tre livelli di testo restino distinti
    ('--paper:#E9DCCB; --ink:#3B2E27; --ink-2:#6B5A4E; --ink-3:#8E7A64;',
     '--paper:#E9DCCB; --ink:#3B2E27; --ink-2:#584A3F; --ink-3:#6D5E4D;'),
    # copyright: nel sorgente, nei metadati e in fondo alla pagina
    ('<!DOCTYPE html>\n<html lang="it">\n',
     '<!DOCTYPE html>\n<!--\n  Oku — studio del giapponese dall\'N5 all\'N1.\n'
     '  © 2026 Giorgio Berti. Codice, grafica, testi didattici e glosse italiane: tutti i diritti riservati.\n'
     '  Il sorgente è consultabile ma non è rilasciato con una licenza libera: non copiarlo né riusarlo senza permesso.\n'
     '  Dati derivati da fonti aperte (dati/, audio/): CC BY-SA 4.0 — vedi COPYRIGHT.md e LICENZE.md.\n-->\n'
     '<html lang="it">\n'),
    ('<meta charset="utf-8">\n',
     '<meta charset="utf-8">\n<meta name="author" content="Giorgio Berti">\n'
     '<meta name="copyright" content="© 2026 Giorgio Berti — tutti i diritti riservati; dati derivati CC BY-SA 4.0">\n'),
    ('<p class="foot" id="foot"></p>',
     '<p class="foot" id="foot"></p>\n  <p class="foot legal">© 2026 Giorgio Berti · codice, testi e glosse: tutti i '
     'diritti riservati · dati da fonti aperte: CC BY-SA 4.0 · <a href="COPYRIGHT.md">copyright</a> · '
     '<a href="LICENZE.md">fonti e licenze</a> · <a href="PRIVACY.md">privacy</a></p>'),
    # 5. stile (prima della chiusura del foglio di stile principale)
    ("\n</style>\n</head>", "\n" + CSS + CULTURA_CSS + STUDIO_CSS + RITOCCHI_CSS + TOMO_CSS + PERCORSO_CSS + SHIORI_CSS + "</style>\n</head>"),
    # Leggere: ogni volume ha il suo indirizzo (#leggere-3)
    ('  return {nav,wireNav,draw,go(k){ i=k; }};', '  return {nav,wireNav,draw,go(k){ i=k; },sub:()=>String(i+1)};'),
    # i giorni di studio restano per più di un anno: il calendario della plancia ne mostra sei mesi
    ("    Object.keys(P.days).forEach(k=>{ if(t-(+k)>45) delete P.days[k]; });",
     "    Object.keys(P.days).forEach(k=>{ if(t-(+k)>400) delete P.days[k]; });"),
    # ritocchi: dopo ogni cambio di sezione (barra in basso, indirizzo, pillole, dissolvenza)
    ('  window.scrollTo({top:0,behavior:"instant"});\n  markMame();\n}',
     '  window.scrollTo({top:0,behavior:"instant"});\n  markMame();\n  try{ UIX.after(v); }catch(e){}\n}'),
    # all'avvio si apre la sezione dell'indirizzo (#jisho, #bunka-canzoni…), altrimenti Leggere
    ('setView("leggere");\nmarkMame();\nTOUR.wire();', 'UIX.init();\nmarkMame();\nTOUR.wire();'),
    ('if(localStorage.getItem("n5_tour")!=="off") setTimeout(()=>{ try{ TOUR.start(); }catch(e){} },1400);',
     'if(localStorage.getItem("n5_tour")!=="off") setTimeout(()=>{ try{ if(!TOMO.silenzio()) TOUR.start(); }catch(e){} },1400);'),
    # 縁: l'etichetta di un'area non copre il cerchio di un'altra; se sotto non c'è posto, va sopra
    ('  let C={},TILE_P=null,tileKey="",PAT=null,LBL=[],LOCAL_OUT=120;',
     '  let C={},TILE_P=null,tileKey="",PAT=null,LBL=[],OBS=[],LOCAL_OUT=120;'),
    ('          LBL.push({t:n.t||n.label,x:n.sx,y:n.sy+r+14*scale,a:ctx.globalAlpha,',
     '          OBS.push({x:n.sx,y:n.sy,w:r*1.1,h:r*1.1,id:n.id});\n'
     '          LBL.push({t:n.t||n.label,x:n.sx,y:n.sy+r+14*scale,y2:n.sy-r-14*scale,id:n.id,a:ctx.globalAlpha,'),
    ('        const x=clamp(L.x,w+2,W-w-2), y=Math.min(L.y,H-h-2);   /* mai tagliata dal bordo */\n'
     '        if(placed.some(p=>Math.abs(p.x-x)<p.w+w&&Math.abs(p.y-y)<p.h+h)) continue;\n',
     '        const x=clamp(L.x,w+2,W-w-2);   /* mai tagliata dal bordo */\n'
     '        const lab=y=>placed.some(p=>Math.abs(p.x-x)<p.w+w&&Math.abs(p.y-y)<p.h+h);\n'
     '        const disc=y=>OBS.some(o=>o.id!==L.id&&Math.abs(o.x-x)<o.w+w&&Math.abs(o.y-y)<o.h+h);\n'
     '        /* sotto il cerchio; se lì copre un\'altra area, sopra; se c\'è già un\'altra etichetta, si tace */\n'
     '        const ys=[Math.min(L.y,H-h-2)]; if(L.y2!=null) ys.push(Math.max(L.y2,h+2));\n'
     '        let y=ys.find(v=>!lab(v)&&!disc(v)); if(y==null) y=ys.find(v=>!lab(v)); if(y==null) continue;\n'),
    ('      ctx.globalAlpha=1; LBL.length=0;\n', '      ctx.globalAlpha=1; LBL.length=0; OBS.length=0;\n'),
    # cambio di tema senza lampo finale: la macchia d'inchiostro finisce coprendo tutto lo schermo
    # (prima gli angoli restavano a metà e scattavano alla chiusura) e resta ferma sull'ultimo fotogramma
    ('    const kf=[{maskSize:sizeAt(0),maskPosition:posAt(0),\n'
     '               WebkitMaskSize:sizeAt(0),WebkitMaskPosition:posAt(0)},\n'
     '              {maskSize:sizeAt(far),maskPosition:posAt(far),\n'
     '               WebkitMaskSize:sizeAt(far),WebkitMaskPosition:posAt(far)}];\n'
     '    try{\n'
     '      root.animate(kf,{duration:DUR,easing:"cubic-bezier(.22,.7,.26,1)",\n'
     '        pseudoElement:"::view-transition-new(root)"});',
     '    const fr=(s,o)=>({offset:o,maskSize:sizeAt(s),maskPosition:posAt(s),WebkitMaskSize:sizeAt(s),WebkitMaskPosition:posAt(s)});\n'
     '    /* l\'ultimo lobo più piccolo deve avere la parte piena oltre l\'angolo più lontano */\n'
     '    const kf=[fr(0,0),fr(far,.8),fr(far*3.4+200,1)];\n'
     '    try{\n'
     '      root.animate(kf,{duration:DUR,easing:"cubic-bezier(.22,.7,.26,1)",fill:"forwards",\n'
     '        pseudoElement:"::view-transition-new(root)"});'),
    # fra la copia di questo browser e quella online vince la più recente (prima: quella con più risposte, e il
    # percorso, il dizionario e lo Scrittoio non contano come risposte)
    ('  function save(){ stamp++; localSoon(); dirty=true;', '  function save(){ stamp++; data.updated=Date.now(); localSoon(); dirty=true;'),
    # (il resto del salvataggio online sull'artifact è in scripts/app_nuvola.js)
    ('  async function flush(){\n'
     '    if(!db||saving||!dirty) return; saving=true; dirty=false;\n'
     '    try{ await db.doc("progress/main").set(Object.assign({},data,{updated:Date.now()})); }catch(e){}\n'
     '    saving=false; if(dirty) flush();\n'
     '  }\n', NUVOLA_JS),
    ('    if(!db) return;\n    try{\n'
     '      const s=await db.doc("progress/main").get();\n'
     '      if(s&&s.exists&&s.data){\n'
     '        const remote=norm(s.data);\n'
     '        /* il più avanzato dei due vince, sul totale delle risposte */\n'
     '        if((remote.total||0)>=(data.total||0)){ data=remote; local(); notify(); }\n'
     '        else save();\n'
     '      }\n'
     '    }catch(e){}\n',
     '    if(!db) return;\n    try{ await allinea(); }catch(e){}   /* non si è letto: si riprova al primo salvataggio, prima di scrivere */\n'),
    # la data della copia locale all'apertura: quello che si salva mentre la copia online arriva non la rende «più recente»
    ('  function local(){ try{ localStorage.setItem("n5ex3",JSON.stringify(data)); }catch(e){} }',
     '  const BASE=data.updated||0;\n  function local(){ try{ localStorage.setItem("n5ex3",JSON.stringify(data)); }catch(e){} }'),
    ('replace(o){ data=norm(o); local();', 'replace(o){ data=norm(o); data.updated=Date.now(); local();'),
    # il fondo del tema anche sulla radice: su claude.ai la pagina è avvolta in un fondo bianco che altrimenti traspare
    ('html{scroll-padding-top:calc(env(safe-area-inset-top,0px) + 4.5rem);height:100%}',
     'html{background:var(--paper);scroll-padding-top:calc(env(safe-area-inset-top,0px) + 4.5rem);height:100%}'),
]


SITO = "https://tempelhof93.github.io/oku/"
SITE_PATCHES = [
    # Claude con la chiave dell'utente e il download dei file: prima di USE, che i moduli chiamano subito
    ('const USE=n=>{ try{ return Promise.resolve(claude.use(n)).catch(()=>null); }\n'
     '  catch(e){ return Promise.resolve(null); } };',
     SITO_CLAUDE_JS + 'const USE=n=>{ try{ return Promise.resolve(claude.use(n)).catch(()=>null); }\n'
     '  catch(e){ return Promise.resolve(OKU_LOCALE(n)); } };'),
    ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
     '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
     '<link href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;500;700'
     '&family=Shippori+Mincho:wght@500;600&display=swap" rel="stylesheet">\n',
     '<link rel="stylesheet" href="font/font.css">\n'
     '<link rel="icon" href="icona.svg" type="image/svg+xml">\n'
     '<link rel="manifest" href="manifest.webmanifest">\n'
     '<link rel="apple-touch-icon" href="icona-180.png">\n'
     '<meta name="theme-color" content="#E9DCCB" media="(prefers-color-scheme: light)">\n'
     '<meta name="theme-color" content="#141A28" media="(prefers-color-scheme: dark)">\n'
     '<link rel="canonical" href="' + SITO + '">\n'
     '<meta property="og:type" content="website">\n'
     '<meta property="og:title" content="奥 Oku — il giapponese dall\'N5 all\'N1">\n'
     '<meta property="og:description" content="Volumi sui kanji, esercizi, ascolto dell\'accento, mappa dei legami e '
     'un dizionario di tutti i livelli. Gratuito, senza account.">\n'
     '<meta property="og:image" content="' + SITO + 'anteprima.png">\n'
     '<meta property="og:url" content="' + SITO + '">\n'
     '<meta name="twitter:card" content="summary_large_image">\n'),
]


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else max((APP / "originale").glob("*.html"), key=lambda p: p.stat().st_mtime)
    t = src.read_text(encoding="utf-8")
    if t.lstrip().lower().startswith("<!doctype html><html><head><meta charset=utf8>"):   # involucro dell'artifact
        t = t[t.index("<!DOCTYPE html>"):]
        t = t[:t.rindex("</html>", 0, t.rindex("</html>")) + len("</html>")] if t.count("</html>") > 1 else t
    for old, new in PATCHES:
        n = t.count(old)
        if n != 1:
            sys.exit(f"ancora trovata {n} volte (attesa 1): {old[:70]!r}")
        t = t.replace(old, new)
    # accessibilità, tema scuro: --ink-3 compare due volte (tema automatico e tema scelto a mano)
    if t.count("--ink-3:#7A7466;") != 2:
        sys.exit("ancora del tema scuro non trovata due volte")
    t = t.replace("--ink-3:#7A7466;", "--ink-3:#969081;")
    # la guida: si sostituisce l'intero elenco dei passi (scripts/app_guida.js)
    a, b = "  const STEPS=[\n", "\n  ];\n  function place(){"
    if t.count(a) != 1 or t.count(b) != 1:
        sys.exit("ancora della guida non trovata")
    i, j = t.index(a), t.index(b)
    guida = (Path(__file__).parent / "app_guida.js").read_text(encoding="utf-8").rstrip("\n")
    t = t[:i] + guida + t[j + len("\n  ];"):]
    # versione per l'artifact di claude.ai: font da Google (l'unica fonte di fogli di stile consentita lì)
    art = ROOT / "work" / "artifact"
    art.mkdir(parents=True, exist_ok=True)
    # l'anteprima della scheda su claude.ai (la stessa immagine dei link condivisi del sito)
    (art / "index.html").write_text(t.replace("<title>Oku</title>\n", '<title>Oku</title>\n'
                                              '<link rel="artifact-thumbnail" href="anteprima.png">\n', 1), encoding="utf-8")
    # versione per il sito (GitHub Pages): font ospitati, icona, anteprima dei link, nessuna richiesta a terzi
    site = t
    if (APP / "font" / "font.css").exists():
        for old, new in SITE_PATCHES:
            if site.count(old) != 1:
                sys.exit(f"ancora del sito trovata {site.count(old)} volte (attesa 1): {old[:70]!r}")
            site = site.replace(old, new)
    (APP / "index.html").write_text(site, encoding="utf-8")
    # uso offline: il service worker porta la versione della pagina (cambia a ogni pubblicazione)
    import hashlib, json
    ver = hashlib.sha256(site.encode("utf-8")).hexdigest()[:12]
    sw = (Path(__file__).parent / "app_sw.js").read_text(encoding="utf-8").replace("__V__", ver)
    (APP / "sw.js").write_text(sw, encoding="utf-8")
    dati = sorted(f for f in (APP / "dati").glob("*.js"))
    (APP / "dati" / "elenco.json").write_text(json.dumps({"file": [f.name for f in dati],
        "byte": sum(f.stat().st_size for f in dati)}, ensure_ascii=False), encoding="utf-8")
    print(f"app/index.html (sito) e work/artifact/index.html scritti da {src.name}: "
          f"{len(site.encode('utf-8')) / 1024:.0f} KB, {len(PATCHES)} + {len(SITE_PATCHES)} modifiche")


if __name__ == "__main__":
    main()
