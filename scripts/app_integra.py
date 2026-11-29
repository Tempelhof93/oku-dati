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

KANJI_MERGE = r"""
/* --- dati dei livelli N4–N1 e dell'estensione (app/dati, scripts/app_dati.py) ---
   Un kanji senza glossa italiana mostra l'inglese di KANJIDIC2, marcato «en:»: la glossa resta da scrivere.
   Le scomposizioni nuove vengono da KRADFILE; quelle già scritte in Oku non si toccano. */
if(window.OKU_KANJI){
  Object.entries(OKU_KANJI).forEach(([k,o])=>{
    if(!KJ[k]) KJ[k]=[0,o.en?"en: "+o.en:"",o.lv];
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
    return w.m||bankM[w.k]||""; };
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
    const src=w.u?"audio/umano/"+w.u:w.h?"audio/tts/"+w.h:null;
    if(!src){ SAY.say(w.r); return; }
    try{ if(player) player.pause(); player=new Audio(src);
      player.play().catch(()=>SAY.say(w.r)); }catch(e){ SAY.say(w.r); }
  }
  const enTag='<i class="dz-en">en</i> ';
  function row(w,i){
    const it=itOf(w);
    return '<button class="dz-row'+(open===i?" on":"")+'" data-i="'+i+'"><span class="dz-k">'+esc(w.k)+'</span>'+
      '<span class="dz-r">'+(w.k!==w.r?esc(w.r):"")+'</span><span class="dz-m">'+
      (it?esc(it):enTag+esc((w.e||"").split("; ").slice(0,3).join("; ")))+'</span></button>';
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
      '<p class="dz-gl">'+(it?esc(it):enTag+esc(w.e||"")+' <small class="dz-s">· glossa italiana da scrivere</small>')+'</p>'+
      (w.s?'<p class="dz-s">fuori dalle liste JLPT · livello stimato dal kanji più difficile</p>':"")+
      (kj.length?'<div class="dz-kjs">'+kj.map(c=>{ const o=K[c], gl=(KJ[c]&&KJ[c][1])||o.en||"";
        return '<div class="dz-kj"><b class="jp">'+c+'</b><span><small>N'+o.lv+(o.st?" stimato":"")+
          (o.on?" · "+esc(o.on):"")+(o.kun?" · "+esc(o.kun):"")+'</small><br>'+esc(gl)+
          (o.o?'<br><small class="dz-o">字源'+(o.ot?" "+esc(o.ot):"")+": "+esc(o.o.split("\n")[0].slice(0,150))+'</small>':"")+
          '</span></div>'; }).join("")+'</div>':"")+
      (ex.length?'<div class="dz-ex">'+ex.map(e=>'<p><span class="dz-ja">'+esc(e[0])+'</span>'+
        (e[1]?'<br><span class="dz-tr">'+(e[2]==="en"?enTag:"")+esc(e[1])+'</span>':"")+
        '<br><small>'+fonte(e)+'</small></p>').join("")+'</div>':"")+
      '<p class="dz-s">'+(w.u?"voce: "+esc(w.ua||"")+(w.ul?" · "+esc(w.ul):"")+" (Lingua Libre / Wikimedia Commons)"
        :w.h?"voce sintetica (Open JTalk, HTS Mei)":"")+'</p></div>';
  }
  const groups=()=>(est?GE:GL);
  function start(){ if(!grp){ let lv=5; try{ lv=LV(); }catch(e){} grp="n"+lv; } }
  function nav(){
    return '<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/>'+
      '<path d="M20 20l-3.5-3.5"/></svg><input id="dz_q" type="search" autocomplete="off" '+
      'placeholder="Cerca: kanji, kana, italiano, inglese" value="'+esc(q)+'"></div>'+
      '<div class="rail" id="dz_g">'+groups().map(([g,t])=>'<button class="pill" data-g="'+g+'" aria-pressed="'+
      (g===grp)+'">'+t+'</button>').join("")+'<span class="pill sep">·</span>'+
      '<button class="pill" id="dz_est" aria-pressed="'+est+'" title="Parole frequenti fuori dalle liste JLPT">'+
      'Estensione</button></div>';
  }
  function wireNav(){
    $("dz_g").querySelectorAll("[data-g]").forEach(b=>b.onclick=()=>{
      grp=b.dataset.g; shown=60; open=null; setView("jisho"); });
    $("dz_est").onclick=()=>{ est=!est;
      grp=est?"est-"+grp:(grp==="est-oltre"?"n1":grp.replace("est-",""));
      shown=60; open=null; setView("jisho"); };
    let t=null;
    $("dz_q").oninput=e=>{ clearTimeout(t); t=setTimeout(()=>{ q=e.target.value.trim(); shown=60; open=null; draw(); },250); };
  }
  function draw(){
    const app=$("app");
    if(!loaded[grp]){
      app.innerHTML='<section class="panel glass"><h1>辞書</h1><p class="kicker dots">Carico le parole</p></section>';
      load(grp).then(()=>{ if(view==="jisho") draw(); }).catch(()=>{
        app.innerHTML='<section class="panel glass"><h1>辞書</h1><p class="empty">Non trovo i dati di questo '+
          'gruppo (cartella dati/ accanto alla pagina).</p></section>'; });
      return;
    }
    if(q){ const Q=q.toLowerCase(); items=[];
      groups().forEach(([g])=>{ if(!loaded[g]) return; words(g).forEach(w=>{
        if(w.k.includes(q)||w.r.includes(q)||itOf(w).toLowerCase().includes(Q)||(w.e||"").toLowerCase().includes(Q))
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
    const m=$("dz_more"); if(m) m.onclick=()=>{ shown+=120; draw(); };
    const a=$("dz_all"); if(a) a.onclick=()=>{ a.disabled=true;
      Promise.all(groups().map(([g])=>load(g).catch(()=>null))).then(draw); };
    try{ linkAll(app); }catch(e){}
  }
  return {start,nav,wireNav,draw};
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
.dz-ex p{margin:.7rem 0 0;font-size:.9rem;border-left:2px solid var(--ai-soft);padding-left:.7rem;color:var(--ink-2)}
.dz-ja{font-family:var(--mincho);font-size:1.04rem;color:var(--ink)}
.dz-ex small{font-size:.72rem;color:var(--ink-3)}
.dz-ex a{color:var(--ink-3)}
.foot.legal{font-size:.7rem;opacity:.75;margin-top:2.2rem}
.foot.legal a{color:var(--ink-3)}
@media (max-width:30rem){.dz-row{grid-template-columns:auto 1fr}.dz-m{grid-column:1/-1}}
"""

PATCHES = [
    # 1. i kanji prima del codice
    ("</div>\n\n<script>\n", "</div>\n\n<script src=\"dati/kanji.js\"></script>\n<script>\n"),
    # 2. unione ai dati dell'app, subito dopo l'aggancio dell'N4
    ("Object.assign(COMP,COMP4); Object.assign(COMP_GLOSS,CG4);\n",
     "Object.assign(COMP,COMP4); Object.assign(COMP_GLOSS,CG4);\n" + KANJI_MERGE),
    # 3. descrizioni dei livelli
    ('{id:4,t:"N4",d:"caratteri e scomposizioni; letture e parole da scrivere"}',
     '{id:4,t:"N4",d:"caratteri e scomposizioni; parole nel 辞書 (glosse da scrivere)"}'),
    ('{id:3,t:"N3",d:"da scrivere"}', '{id:3,t:"N3",d:"kanji (glossa inglese, italiana da scrivere) e parole nel 辞書"}'),
    ('{id:2,t:"N2",d:"da scrivere"}', '{id:2,t:"N2",d:"kanji (glossa inglese, italiana da scrivere) e parole nel 辞書"}'),
    ('{id:1,t:"N1",d:"da scrivere"}', '{id:1,t:"N1",d:"kanji (glossa inglese, italiana da scrivere) e parole nel 辞書"}'),
    # 4. la scheda 辞書 accanto ad Ascolto
    ('data-v="ascolto" aria-selected="false">Ascolto</button>\n',
     'data-v="ascolto" aria-selected="false">Ascolto</button>\n'
     '    <button class="tab" role="tab" aria-controls="app" data-v="jisho" aria-selected="false"\n'
     '      title="辞書 jisho — il dizionario di tutti i livelli">辞書</button>\n'),
    ("/* ===================== router ===================== */", DZ + "/* ===================== router ===================== */"),
    ("const MOD={leggere:VO,himo:HM,esercizi:EX,lessico:LX,legami:EN,tu:TU,mame:MM,ascolto:OT};",
     "const MOD={leggere:VO,himo:HM,esercizi:EX,lessico:LX,legami:EN,tu:TU,mame:MM,ascolto:OT,jisho:DZ};"),
    # la guida iniziale conta le sezioni
    ('{sel:".tabs",t:"Sette sezioni",\n     x:"Leggere sono gli otto volumi sui kanji; Esercizi il ripasso; Lessico le parole per nuclei; "+',
     '{sel:".tabs",t:"Otto sezioni",\n     x:"Leggere sono gli otto volumi sui kanji; Esercizi il ripasso; Lessico le parole per nuclei; "+\n'
     '       "辞書 il dizionario di tutti i livelli, dall\'N5 all\'N1; "+'),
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
     '<a href="LICENZE.md">fonti e licenze</a></p>'),
    # 5. stile (prima della chiusura del foglio di stile principale)
    ("\n</style>\n</head>", "\n" + CSS + "</style>\n</head>"),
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
    (APP / "index.html").write_text(t, encoding="utf-8")
    print(f"app/index.html scritto da {src.name}: {len(t.encode('utf-8')) / 1024:.0f} KB, {len(PATCHES)} modifiche")


if __name__ == "__main__":
    main()
