/* Prova automatica di Oku: eseguita da scripts/prova_app.py con «playwright-cli run-code».
   __URL__ e __AXE__ vengono sostituiti dallo script Python prima dell'esecuzione. */
async page => {
  const out = {errori: [], passi: [], a11y: []};
  page.on("pageerror", e => out.errori.push("errore nella pagina: " + e.message));
  page.on("console", m => { if (m.type() === "error" && !/favicon/.test(m.text())) out.errori.push("console: " + m.text()); });
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  await page.setViewportSize({width: 1280, height: 900});
  await page.goto("__URL__");
  await page.evaluate(() => { try { localStorage.setItem("n5_tour", "off"); } catch (e) {} });
  await page.reload();
  await sleep(2500);

  /* ogni passo: un'azione nella pagina, un'attesa, una verifica che restituisce "" se va bene */
  const passi = [
    ["Leggere: i volumi", "setView('leggere')", 600, "document.querySelector('.vol')?'':'nessun volume'"],
    ["紐解く", "setView('himo')", 800, "document.querySelector('#app').innerText.length>40?'':'vuoto'"],
    ["Esercizi", "setView('esercizi')", 800, "document.querySelector('#app .panel')?'':'nessun pannello'"],
    ["Lessico", "setView('lessico')", 800, "document.querySelector('#app .panel')?'':'nessun pannello'"],
    ["Ascolto", "setView('ascolto')", 800, "document.querySelector('#app .panel')?'':'nessun pannello'"],
    ["縁", "setView('legami')", 1500, "document.querySelector('.gstage')?'':'nessuna mappa'"],
    ["豆知識", "setView('mame')", 600, "document.querySelector('.mcard')?'':'nessuna voce'"],
    ["辞書: elenco", "DZ.go({mode:'consulta'});setView('jisho')", 3000, "document.querySelectorAll('.dz-row').length>10?'':'nessuna parola'"],
    ["辞書: scheda", "document.querySelectorAll('.dz-row')[3].click()", 800, "document.querySelector('.dz-card')?'':'nessuna scheda'"],
    ["辞書: tratti", "document.querySelector('[data-tr]').click()", 2500, "document.querySelectorAll('.dz-sv path').length>1?'':'nessun tratto'"],
    ["辞書: ricerca", "(()=>{const i=document.getElementById('dz_q');i.value='学校';i.dispatchEvent(new Event('input'));})()", 1200, "document.querySelectorAll('.dz-row').length>0?'':'nessun risultato'"],
    ["辞書: ricerca azzerata", "(()=>{const i=document.getElementById('dz_q');if(i){i.value='';i.dispatchEvent(new Event('input'));}})()", 800, "''"],
    ["文法", "DZ.go({mode:'grammatica'});setView('jisho')", 3000, "document.querySelectorAll('[data-gi]').length>10?'':'nessun punto'"],
    ["文法: spiegazioni in bozza, segnate", "DZ.go({mode:'grammatica',grp:'n3'});setView('jisho');setTimeout(()=>document.querySelector('[data-gi]').click(),600)", 1500, "OKU_GRAM.every(g=>SC.gram(g))&&document.querySelector('.dz-card .dz-gl .dz-bz')?'':'senza spiegazione: '+OKU_GRAM.filter(g=>!SC.gram(g)).length"],
    ["文法: si cerca in italiano", "CERCA.close&&CERCA.close()", 200, "CERCA.find('per quanto').some(x=>x.g==='Grammatica'&&/bozza/.test(x.d))?'':'nessun punto trovato'"],
    ["Esercizio: lettura", "DZ.go({mode:'esercizio',qkind:'lettura'});setView('jisho')", 2500, "document.querySelectorAll('.opt').length===4?'':'opzioni: '+document.querySelectorAll('.opt').length"],
    ["Esercizio: risposta", "document.querySelector('.opt').click()", 800, "document.querySelector('.fb')?'':'nessun riscontro'"],
    ["Esercizio: accento", "DZ.go({mode:'esercizio',qkind:'accento'});setView('jisho')", 1500, "document.querySelectorAll('.opt .dz-tono').length>=2?'':'nessuna curva'"],
    ["文化: letture", "BK.go('letture');setView('bunka')", 3000, "document.querySelectorAll('.dz-row').length>10?'':'nessuna lettura'"],
    ["文化: un testo", "document.querySelector('.dz-row').click()", 3000, "(document.getElementById('bk_text')||{innerText:''}).innerText.length>50?'':'testo vuoto'"],
    ["文化: stagioni", "BK.go('stagioni');setView('bunka')", 2500, "document.querySelector('.bk-now')?'':'niente stagione'"],
    ["文化: canzoni", "BK.go('canzoni');setView('bunka')", 3000, "document.querySelectorAll('.dz-row').length>10?'':'nessuna canzone'"],
    ["文化: dialetti", "BK.go('dialetti');setView('bunka')", 2500, "document.querySelectorAll('.dz-row').length>10?'':'nessuna registrazione'"],
    ["文化: temi", "BK.go('temi');setView('bunka')", 2000, "document.querySelectorAll('.bk-tema').length>10?'':'nessun tema'"],
    ["Prefetture: schede", "0", 100, "Object.keys(GEO).filter(c=>PREFX(c)).length===47?'':'schede: '+Object.keys(GEO).filter(c=>PREFX(c)).length"],
    ["Profilo: Plancia", "TU.go('plancia')", 2500, "document.querySelectorAll('.pl-tile').length>=12?'':'caselle: '+document.querySelectorAll('.pl-tile').length"],
    ["Profilo: Chi sei", "TU.go('profilo')", 600, "document.getElementById('t_name')?'':'nessun modulo'"],
    ["Profilo: Ritratto", "TU.go('ritratto')", 800, "document.querySelector('.big3')?'':'nessun ritratto'"],
    ["Profilo: Scrittoio", "TU.go('scrittoio')", 6000, "(document.getElementById('sc_m')||/hanno la glossa/.test(document.querySelector('#app').innerText))?'':'nessun campo'"],
    ["Scrittoio: spiegazioni", "SC.apri('spiegazioni');TU.go('scrittoio')", 1200, "(document.getElementById('sc_gt')||{value:''}).value.length>40?'':'campo vuoto'"],
    ["Scrittoio: a gruppi si conferma e si annulla", "SC.apri('parole',true);TU.go('scrittoio');setTimeout(()=>{window._n0=Object.keys(ST.d().sc.p).length;document.querySelector('[data-no=\"0\"]').click();document.getElementById('sc_gok').click();window._n1=Object.keys(ST.d().sc.p).length;document.getElementById('sc_gundo').click();window._n2=Object.keys(ST.d().sc.p).length;},900)", 2200, "_n1-_n0===19&&_n2===_n0?'':'confermate '+(_n1-_n0)+', dopo annulla '+(_n2-_n0)"],
    ["Scrittoio: kanji a gruppi", "SC.apri('kanji',true);TU.go('scrittoio');setTimeout(()=>{const k=document.querySelector('#sc_righe b').textContent;document.getElementById('sc_gok').click();window._ka=KJ[k]?KJ[k][3]:0;document.getElementById('sc_gundo').click();window._kb=KJ[k]?KJ[k][3]:1;},900)", 2000, "(()=>{const v=_ka===0&&_kb===1?'':'bozza prima '+_ka+' dopo '+_kb; SC.apri('parole'); return v;})()"],
    ["Profilo: Dati", "TU.go('dati')", 600, "document.getElementById('io_exp')?'':'nessun pulsante'"],
    ["Indirizzo della pagina", "BK.go('canzoni');setView('bunka')", 1500, "location.hash==='#bunka-canzoni'?'':'indirizzo: '+location.hash"],
    ["Indirizzo: altra sezione", "setView('mame')", 800, "location.hash==='#mame'?'':'indirizzo: '+location.hash"],
    ["Tasto Indietro", "history.back()", 2500, "(view==='bunka'&&BK.sub()==='canzoni')?'':'dopo Indietro: '+view+' '+location.hash"],
    ["Ricerca unica: /", "document.dispatchEvent(new KeyboardEvent('keydown',{key:'/',bubbles:true}))", 2500, "(document.getElementById('ckWrap')&&document.activeElement&&document.activeElement.id==='ck_q')?'':'ricerca non aperta'"],
    ["Ricerca unica: 山", "(()=>{const i=document.getElementById('ck_q');i.value='山';i.dispatchEvent(new Event('input'));})()", 2500, "['Kanji','Letture'].every(g=>[...document.querySelectorAll('.ck-g')].some(e=>e.textContent===g))?'':'gruppi: '+[...document.querySelectorAll('.ck-g')].map(e=>e.textContent).join(',')"],
    ["Ricerca unica: chiudi", "CERCA.close()", 300, "document.getElementById('ckWrap')?'ancora aperta':''"],
    ["Volume con indirizzo", "VO.go(2);setView('leggere')", 800, "location.hash==='#leggere-3'?'':'indirizzo: '+location.hash"],
    ["Romaji acceso", "OPREF().roma=true;DZ.go({mode:'consulta',q:''});setView('jisho')", 2500, "document.querySelectorAll('#app .dz-row .ro').length>10?'':'romaji: '+document.querySelectorAll('#app .ro').length"],
    ["Romaji: taberu", "DZ.go({mode:'consulta',q:'taberu'});setView('jisho')", 1500, "[...document.querySelectorAll('.dz-row .dz-k')].some(e=>e.textContent==='食べる')?'':'non trovato'"],
    ["Romaji spento", "OPREF().roma=false;DZ.go({mode:'consulta',q:''});setView('jisho')", 1500, "document.querySelectorAll('#app .ro').length===0?'':'romaji rimasto: '+document.querySelectorAll('#app .ro').length"],
    ["Esercizio: tasto 1", "DZ.go({mode:'esercizio',qkind:'lettura'});setView('jisho');setTimeout(()=>{document.activeElement.blur();document.dispatchEvent(new KeyboardEvent('keydown',{key:'1',bubbles:true}));},1200)", 2200, "document.getElementById('dz_next')?'':'nessuna risposta'"],
    ["Esercizio: Invio", "document.activeElement.blur();document.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))", 800, "!document.getElementById('dz_next')&&document.querySelectorAll('.opt').length===4?'':'non è andato avanti'"],
    ["Kanji: scheda", "KJPOP.open('山',null)", 1500, "document.querySelector('#kjPop .dz-kj')?'':'scheda vuota'"],
    ["Kanji: chiudi", "KJPOP.close()", 300, "document.getElementById('kjPop')?'ancora aperta':''"],
    ["Plancia: calendario", "TU.go('plancia')", 1500, "document.querySelectorAll('.cal-grid i').length===182?'':'celle: '+document.querySelectorAll('.cal-grid i').length"],
    ["Uso offline", "TU.go('dati')", 1500, "document.getElementById('of_all')?'':'sezione assente'"],
    ["Scorciatoia ?", "document.activeElement.blur();document.dispatchEvent(new KeyboardEvent('keydown',{key:'?',bubbles:true}))", 400, "(document.getElementById('uxKeys')&&!document.getElementById('uxKeys').hidden&&getComputedStyle(document.getElementById('uxKeys')).display!=='none')?'':'elenco non visibile'"],
    ["Scorciatoie: chiudi", "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))", 300, "getComputedStyle(document.getElementById('uxKeys')).display==='none'?'':'elenco ancora aperto'"],
    ["道: Oggi", "MICHI.go('oggi');setView('michi')", 3000, "document.querySelector('.mi-next')&&document.querySelectorAll('.mi-u').length===9+6+12+13+23&&document.querySelectorAll('.mi-liv').length===5?'':'unità: '+document.querySelectorAll('.mi-u').length"],
    ["Shiori: il messaggio di oggi", "MICHI.go('oggi');setView('michi')", 1500, "document.querySelector('.sh .sh-msg p')?'':'nessun messaggio'"],
    ["Shiori: il bilancio", "document.querySelector('[data-sh=bil]').click()", 500, "/settimana/.test(document.getElementById('sh_msg').innerText)?'':'bilancio assente'"],
    ["道: lezione di kana", "MICHI.apri('h1')", 1500, "document.querySelectorAll('.mi-k').length===10&&location.hash==='#michi-h1'?'':'kana: '+document.querySelectorAll('.mi-k').length+' '+location.hash"],
    ["道: esercizio del kana", "document.querySelector('[data-mi=avanti]').click()", 800, "document.querySelectorAll('.mi-opts .opt').length===4?'':'opzioni: '+document.querySelectorAll('.mi-opts .opt').length"],
    ["道: risposta giusta", "(()=>{const g=MICHI._giusta();[...document.querySelectorAll('.mi-opts .opt')].find(b=>b.dataset.o===g).click();})()", 600, "/Giusto/.test((document.querySelector('.fb')||{}).textContent||'')?'':'riscontro mancante'"],
    ["道: lezione di kanji", "MICHI.apri('v1l1')", 1500, "document.querySelectorAll('.mi-passi li').length===5?'':'passi: '+document.querySelectorAll('.mi-passi li').length"],
    ["道: i kanji della lezione", "document.querySelector('[data-mi=avanti]').click()", 1200, "document.querySelectorAll('.dz-kj').length===6?'':'kanji: '+document.querySelectorAll('.dz-kj').length"],
    ["道: verifica per saltare il kana", "MICHI.go('oggi');setView('michi');setTimeout(()=>document.querySelector('[data-mi=salto]').click(),400)", 1500, "document.querySelectorAll('.mi-opts .opt').length===4?'':'nessuna domanda'"],
    ["道: parole in katakana con la glossa italiana", "MICHI.apri('k5');document.querySelector('[data-mi=avanti]').click();setTimeout(()=>{for(let n=0;n<40;n++){const b=[...document.querySelectorAll('.mi-opts .opt')];if(!b.length)break;b.find(x=>x.dataset.o===MICHI._giusta()).click();document.getElementById('mi_next').click();}document.querySelector('[data-mi=chiudi]').click();},200)", 2000, "document.querySelectorAll('.mi-p').length&&!document.querySelector('.mi-p .dz-en')&&document.querySelector('.mi-p .dz-bz')?'':'parole: '+document.querySelectorAll('.mi-p').length+', in inglese: '+document.querySelectorAll('.mi-p .dz-en').length"],
    ["道 N4: lezione", "MICHI.apri('n4u1l1')", 2500, "document.querySelectorAll('.mi-passi li').length===4&&document.querySelectorAll('.dz-kj').length>=5&&location.hash==='#michi-n4u1l1'?'':'passi: '+document.querySelectorAll('.mi-passi li').length+' '+location.hash"],
    ["道 N4: le parole della lezione", "document.querySelector('[data-mi=avanti]').click()", 2500, "document.querySelectorAll('.mi-w').length>=15&&!document.querySelector('.mi-w .dz-en')?'':'parole: '+document.querySelectorAll('.mi-w').length"],
    ["道 N4: esercizio superato, lezione dopo e ripasso", "(()=>{document.querySelector('[data-mi=avanti]').click();document.querySelector('[data-mi=avanti]').click();for(let n=0;n<60;n++){const g=MICHI._giusta();if(g==null)break;[...document.querySelectorAll('.mi-opts .opt')].find(x=>x.dataset.o===g).click();document.getElementById('mi_next').click();}document.querySelector('[data-mi=chiudi]').click();})()", 1500, "(()=>{const p=ST.d().pc;return p.fatto.n4u1l1&&p.rl.n4u1l1&&p.rl.n4u1l1.b===1&&MICHI.corrente()?'':JSON.stringify([p.fatto.n4u1l1,p.rl]);})()"],
    ["道: ripasso delle lezioni", "ST.d().pc.rl.n4u1l1.t=0;MICHI.go('oggi');setView('michi');document.querySelector('[data-mi=riplez]').click();setTimeout(()=>{for(let n=0;n<60;n++){const g=MICHI._giusta();if(g==null)break;[...document.querySelectorAll('.mi-opts .opt')].find(x=>x.dataset.o===g).click();document.getElementById('mi_next').click();}},900)", 2500, "ST.d().pc.rl.n4u1l1.b===2&&/Ripasso fatto/.test(document.getElementById('app').innerText)?'':JSON.stringify(ST.d().pc.rl)+document.getElementById('app').innerText.slice(0,200)"],
    ["道: tutte le domande N4–N1 sono ben fatte", "window.__q=null;Promise.all([4,3,2,1].flatMap(n=>[LOADJS('parole-n'+n),LOADJS('percorso-n'+n)])).then(()=>{const g=[];let n=0;MICHI.curricolo().filter(u=>u.lv).forEach(u=>u.lez.filter(l=>l.tipo!=='lettura').forEach(l=>{const q=MICHI._quiz(l.id);n+=q.length;if(q.length<10)g.push(l.id+': '+q.length+' domande');q.forEach(x=>{if(new Set(x.opts).size!==4||!x.opts.includes(x.giusta))g.push(l.id+' '+x.tipo+' '+x.giusta);});}));window.__q={g,n};})", 20000, "window.__q&&!window.__q.g.length&&window.__q.n>6000?'':JSON.stringify(window.__q&&[window.__q.n,window.__q.g.length,window.__q.g.slice(0,8)])"],
    ["道: verifica di livello", "MICHI.go('oggi');setView('michi');document.querySelector('[data-mi=saltaliv][data-lv=\"3\"]').click();setTimeout(()=>{for(let n=0;n<60;n++){const g=MICHI._giusta();if(g==null)break;[...document.querySelectorAll('.mi-opts .opt')].find(x=>x.dataset.o===g).click();document.getElementById('mi_next').click();}document.querySelector('[data-mi=chiudi]').click();},900)", 3000, "Object.keys(ST.d().pc.fatto).filter(x=>/^n3/.test(x)).length===70+24?'':'chiuse: '+Object.keys(ST.d().pc.fatto).filter(x=>/^n3/.test(x)).length"],
    ["文法: schemi in italiano", "DZ.go({mode:'grammatica',q:''});setView('jisho')", 1500, "(()=>{const t=[...document.querySelectorAll('.dz-row .dz-k')].map(x=>x.textContent);const r=t.concat(OKU_GRAM.map(g=>SCHEMA(g.s))).filter(x=>/plain|noun|verb\\b|\\bform\\b|stem|adjective/i.test(x));return t.length>=70&&!r.length?'':t.length+' '+r.slice(0,3);})()"],
    ["Ricerca unica: in italiano", "DZ.go({mode:'consulta',q:'',all:true});setView('jisho')", 5000, "(()=>{const r=CERCA.find('sicurezza').filter(x=>x.g==='Parole');return r.some(x=>x.t==='安全'&&/bozza/.test(x.d))?'':'risultati: '+r.map(x=>x.t+' '+x.d).join(' | ');})()"],
    ["Guida: 16 passi", "TOUR.start()", 800, "/di 16/.test(document.getElementById('tourStep').innerText)?'':document.getElementById('tourStep').innerText"],
  ];
  for (const [nome, azione, attesa, verifica] of passi) {
    let esito = "";
    try {
      await page.evaluate(azione);
      await sleep(attesa);
      esito = await page.evaluate(verifica);
    } catch (e) { esito = "eccezione: " + String(e.message || e).split("\n")[0]; }
    out.passi.push([nome, esito]);
  }
  await page.evaluate("(()=>{ const t=document.getElementById('tour'); if(t) t.classList.remove('on'); })()");

  /* telefono: la barra in basso al posto delle schede in alto, e il pannello «Altro» */
  try {
    await page.setViewportSize({width: 390, height: 844});
    await page.evaluate("setView('leggere')"); await sleep(800);
    const bar = await page.evaluate("(()=>{ const b=document.querySelector('.botbar'), t=document.querySelector('header.top .tabs'); return (b&&getComputedStyle(b).display!=='none'&&getComputedStyle(t).display==='none')?'':'barra: '+(b?getComputedStyle(b).display:'assente'); })()");
    out.passi.push(["Telefono: barra in basso", bar]);
    const chiuso = await page.evaluate("getComputedStyle(document.getElementById('bbSheet')).display==='none'?'':'«Altro» aperto senza clic'");
    out.passi.push(["Telefono: «Altro» chiuso all'avvio", chiuso]);
    await page.click("#bbMore"); await sleep(400);
    await page.click('.bb-sheet [data-bb="legami"]'); await sleep(1500);
    const via = await page.evaluate("(view==='legami'&&getComputedStyle(document.getElementById('bbSheet')).display==='none')?'':'vista: '+view");
    out.passi.push(["Telefono: «Altro» → 縁", via]);
  } catch (e) { out.passi.push(["Telefono", "eccezione: " + String(e.message || e).split("\n")[0]]); }
  await page.setViewportSize({width: 1280, height: 900});

  /* la copia online dell'artifact: un database finto con le regole di quello vero (documenti congelati, 256 KiB al massimo) */
  {
    const passo = async (nome, f) => { let e = ""; try { e = (await f()) || ""; } catch (x) { e = "eccezione: " + String(x.message || x).split("\n")[0]; } out.passi.push([nome, e]); };
    const docs = new Map(); let guasto = false, rifiuti = 0, scritture = 0;
    const apri = async () => {
      const c = await page.context().browser().newContext(), q = await c.newPage();
      q.on("pageerror", e => out.errori.push("copia online: " + e.message));
      await c.exposeFunction("_get", k => { if (guasto) throw new Error("unavailable"); return docs.get(k) || null; });
      await c.exposeFunction("_set", (k, s) => { if (Buffer.byteLength(s) > 262144) { rifiuti++; throw new Error("invalid_argument"); } scritture++; docs.set(k, s); });
      await c.addInitScript(() => {
        localStorage.setItem("n5_tour", "off");
        const gela = o => { if (o && typeof o === "object") { Object.values(o).forEach(gela); Object.freeze(o); } return o; };
        window.claude = {use: async n => n !== "db" ? null : {doc: k => ({
          get: async () => { const s = await _get(k); return {id: k, exists: !!s, data: () => s ? gela(JSON.parse(s)) : undefined, metadata: {fromCache: false}}; },
          set: async o => { await _set(k, JSON.stringify(o)); }})}};
      });
      await q.goto("__URL__"); await sleep(2500); return {c, q};
    };
    await passo("Copia online: arriva su un altro dispositivo", async () => {
      const a = await apri();
      await a.q.evaluate(() => { const d = ST.d(); d.pc = {fatto: {h1: 1}, voto: {}, kb: {}}; ST.save(); }); await sleep(2500); await a.c.close();
      const b = await apri(), r = await b.q.evaluate("JSON.stringify(ST.d().pc||{})");
      await b.q.evaluate(() => { ST.d().pc.fatto.h2 = 2; ST.save(); }); await sleep(2500); await b.c.close();
      const fine = JSON.parse(docs.get("progress/main") || "{}");
      return /h1/.test(r) && fine.pc && fine.pc.fatto.h1 && fine.pc.fatto.h2 ? "" : "arrivato: " + r;
    });
    await passo("Copia online: oltre 256 KB va in più pezzi", async () => {
      const a = await apri();
      await a.q.evaluate(() => { const p = {}; for (let i = 0; i < 9000; i++) p["言葉" + i + "|ことば"] = {m: "parola \"numero\" " + i, t: i}; ST.d().sc = {p, k: {}, ac: {}, rv: {}, g: {}}; ST.save(); }); await sleep(3500); await a.c.close();
      const b = await apri(), n = await b.q.evaluate("Object.keys((ST.d().sc||{}).p||{}).length+'/'+((ST.d().pc||{}).fatto||{}).h2");
      await b.c.close();
      return n === "9000/2" && !rifiuti && JSON.parse(docs.get("progress/main")).parti > 1 ? "" : "voci " + n + ", rifiutati " + rifiuti;
    });
    await passo("Copia online: se la lettura fallisce non sovrascrive", async () => {
      guasto = true; const prima = scritture, a = await apri();
      await a.q.evaluate(() => { ST.d().note = {x: "nuova"}; ST.save(); }); await sleep(2500);
      const ferme = scritture === prima; guasto = false;
      await a.q.evaluate(() => { ST.d().note.y = "altra"; ST.save(); }); await sleep(3500);
      const r = await a.q.evaluate("Object.keys((ST.d().sc||{}).p||{}).length+'/'+ST.d().note.x+'/'+ST.d().note.y"); await a.c.close();
      return ferme && r === "9000/nuova/altra" ? "" : (ferme ? "" : "ha scritto senza leggere; ") + r;
    });
  }

  /* 文通: lo studente qui, l'amica in un secondo browser, entrambi sul server di prova */
  if ("__SERVER__") {
    const passo = async (nome, f) => { let e = ""; try { e = (await f()) || ""; } catch (x) { e = "eccezione: " + String(x.message || x).split("\n")[0]; } out.passi.push([nome, e]); };
    let link = "", am = null, ctx2 = null;
    await passo("文通: spazio dello studente", async () => {
      await page.evaluate(() => { localStorage.setItem("oku_server", "__SERVER__"); });
      await page.reload(); await sleep(2500);
      await page.evaluate("TU.go('tomo')"); await sleep(1200);
      await page.fill("#tm_nome", "Studente"); await page.click("#tm_reg"); await sleep(1500);
      await page.click("#tm_inv"); await sleep(1000);
      link = await page.inputValue("#tm_link");
      return /#amico-[A-Z0-9]+$/.test(link) ? "" : "link: " + link;
    });
    await passo("文通: l'amica accetta l'invito", async () => {
      ctx2 = await page.context().browser().newContext({viewport: {width: 390, height: 844}});
      am = await ctx2.newPage();
      am.on("pageerror", e => out.errori.push("amica: " + e.message));
      await am.goto(link.split("#")[0]); await am.evaluate(() => { localStorage.setItem("oku_server", "__SERVER__"); localStorage.setItem("n5_tour", "off"); });
      await am.goto(link); await am.reload(); await sleep(2500);
      if (await am.evaluate("document.getElementById('tomo').getAttribute('lang')") !== "ja") return "invito non in giapponese";
      await am.fill("#tm_nome", "友達"); await am.click("#tm_entra"); await sleep(2000);
      return await am.evaluate("view==='tomo'&&document.body.classList.contains('modo-amico')") ? "" : "vista dell'amica non aperta";
    });
    await passo("文通: la frase arriva in tempo reale", async () => {
      await sleep(800);
      await page.fill("#tm_testo", "私は学校を行きます。"); await page.click("#tm_invia"); await sleep(1800);
      const r = await am.evaluate("(document.querySelector('.tm-orig')||{}).textContent");
      return r === "私は学校を行きます。" ? "" : "arrivato: " + r;
    });
    await passo("文通: la correzione torna con le differenze", async () => {
      await am.fill('textarea[id^="tm_c"]', "私は学校に行きます。"); await am.click("[data-risp]"); await sleep(1800);
      const d = await page.evaluate("(document.querySelector('.tm-diff')||{}).innerHTML");
      return d && d.includes("<del>を</del>") && d.includes("<ins>に</ins>") ? "" : "differenze: " + d;
    });
    await passo("文通: accessibilità della vista dell'amica", async () => {
      await am.addScriptTag({path: "__AXE__"});
      const v = await am.evaluate(async () => (await axe.run(document, {runOnly: {type: "tag", values: ["wcag2a", "wcag2aa"]}})).violations.map(x => x.id));
      return v.length ? "violazioni: " + v.join(", ") : "";
    });
    if (ctx2) await ctx2.close();
    await passo("Account: accesso in Dati e dispositivi", async () => {
      await page.evaluate("TU.go('dati')"); await sleep(1200);
      return await page.evaluate("!!document.getElementById('ct_acc')&&!!document.getElementById('ct_in')") ? "" : "modulo di accesso assente";
    });
    /* l'account di prova: i progressi non si perdono né uscendo a server spento né accedendo con glosse già scritte */
    if ("__CODICE__") {
      const ctx3 = await page.context().browser().newContext(), q = await ctx3.newPage();
      q.on("pageerror", e => out.errori.push("account: " + e.message));
      await passo("Account: attivazione", async () => {
        await q.goto("__URL__"); await q.evaluate(() => { localStorage.setItem("n5_tour", "off"); localStorage.setItem("oku_server", "__SERVER__"); });
        await q.goto("__URL__#attiva-__CODICE__"); await q.reload(); await sleep(2000);
        await q.fill("#ct_pw", "provaprova1"); await q.fill("#ct_pw2", "provaprova1"); await q.click("#ct_att"); await sleep(1500);
        return await q.evaluate("!!CONTO.io()") ? "" : "non è entrato: " + await q.evaluate("CONTO.stato()");
      });
      await passo("Account: uscendo a server spento non si perde niente", async () => {
        await q.route("**/api/**", r => r.abort());
        await q.evaluate(() => { const d = ST.d(); d.prof = {name: "Prova", lv: 5}; ST.save(); TU.go("dati"); }); await sleep(500);
        await q.click("#ct_out"); await sleep(1200);
        const r = await q.evaluate("(ST.d().prof||{}).name==='Prova'&&!!CONTO.io()&&/Non sei uscito/.test(document.getElementById('ct_st').textContent)");
        await q.unroute("**/api/**"); return r ? "" : "progressi: " + await q.evaluate("JSON.stringify(ST.d().prof)");
      });
      await passo("Account: poi si esce, e il browser torna pulito", async () => {
        await q.click("#ct_out"); await sleep(1500);
        return await q.evaluate("!CONTO.io()&&!(ST.d().prof||{}).name") ? "" : "ancora dentro: " + await q.evaluate("CONTO.stato()");
      });
      await passo("Account: accedendo con glosse sul dispositivo, chiede", async () => {
        await q.evaluate(() => { ST.d().sc = {p: {"安全|あんぜん": {m: "sicurezza", t: 1}}, k: {}, ac: {}, rv: {}}; ST.save(); TU.go("dati"); }); await sleep(600);
        await q.fill("#ct_acc", "prova"); await q.fill("#ct_pw", "provaprova1"); await q.click("#ct_in"); await sleep(1500);
        return await q.evaluate("Object.keys(ST.d().sc.p).length===1&&!!document.getElementById('ct_tieni_qui')") ? "" : "glosse: " + await q.evaluate("JSON.stringify(ST.d().sc)");
      });
      await passo("Account: con più di 64 KB la chiusura non segna «salvato» per sbaglio", async () => {
        await q.click("#ct_tieni_qui"); await sleep(1200);
        await q.route("**/api/account/progressi", r => r.abort());
        const r = await q.evaluate(async () => { ST.d().note = {x: "あ".repeat(40000)}; ST.save();
          Object.defineProperty(document, "visibilityState", {value: "hidden", configurable: true}); dispatchEvent(new Event("visibilitychange"));
          await new Promise(f => setTimeout(f, 800)); delete document.visibilityState; return !!localStorage.getItem("oku_conto_sporco"); });
        await q.unroute("**/api/account/progressi"); return r ? "" : "segnato come salvato";
      });
      await passo("Account: alla riapertura si salva da sé", async () => {
        await q.reload(); await sleep(2500);
        return await q.evaluate("!localStorage.getItem('oku_conto_sporco')&&(ST.d().note.x||'').length===40000&&!document.getElementById('ct_tieni_qui')") ? "" : "ancora da salvare";
      });
      await ctx3.close();
    }
  }

  /* accessibilità (axe-core, regole WCAG 2 A e AA) sulle schermate principali, in chiaro e in scuro */
  await page.addScriptTag({path: "__AXE__"});
  const viste = [
    ["Leggere", "setView('leggere')"],
    ["道 Oggi", "MICHI.go('oggi');setView('michi')"],
    ["道 lezione di kana", "MICHI.apri('h1')"],
    ["道 mappa intera", "MICHI.go('mappa');setView('michi');document.querySelectorAll('.mi-liv').forEach(x=>x.open=true)"],
    ["道 parole N4", "MICHI.apri('n4u1l2');document.querySelector('[data-mi=avanti]').click()"],
    ["辞書 con scheda", "DZ.go({mode:'consulta'});setView('jisho');setTimeout(()=>document.querySelectorAll('.dz-row')[2].click(),1500)"],
    ["文化 letture", "BK.go('letture');setView('bunka')"],
    ["文化 stagioni", "BK.go('stagioni');setView('bunka')"],
    ["Plancia", "TU.go('plancia')"],
    ["Scrittoio", "SC.apri('parole');TU.go('scrittoio')"],
    ["Scrittoio a gruppi", "SC.apri('spiegazioni',true);TU.go('scrittoio')"],
    ["文法", "DZ.go({mode:'grammatica',q:''});setView('jisho');setTimeout(()=>document.querySelector('[data-gi]').click(),800)"],
    ["Ricerca unica", "TU.go('plancia');CERCA.open();setTimeout(()=>{const i=document.getElementById('ck_q');i.value='山';i.dispatchEvent(new Event('input'));},300)"],
    ["Scheda di un kanji", "CERCA.close();OPREF().roma=true;KJPOP.open('山',null)"],
    ["文通", "KJPOP.close();TU.go('tomo')"],
  ];
  for (const tema of ["light", "dark"]) {
    await page.evaluate(t => { document.documentElement.dataset.theme = t; }, tema);
    for (const [nome, azione] of viste) {
      try {
        await page.evaluate(azione);
        await sleep(3000);
        const r = await page.evaluate(async () => {
          const res = await axe.run(document, {runOnly: {type: "tag", values: ["wcag2a", "wcag2aa"]}});
          return res.violations.map(v => ({id: v.id, impatto: v.impact, n: v.nodes.length, aiuto: v.help,
            esempi: v.nodes.slice(0, 3).map(n => n.target.join(" ") + (n.any[0] && n.any[0].message ? " — " + n.any[0].message : ""))}));
        });
        out.a11y.push({vista: nome, tema, violazioni: r});
      } catch (e) { out.a11y.push({vista: nome, tema, errore: String(e.message || e)}); }
    }
  }
  return JSON.stringify(out);
}
