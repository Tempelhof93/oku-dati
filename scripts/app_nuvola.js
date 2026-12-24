  /* ---------- la copia online dell'artifact (claude.ai) ----------
     Un documento del database regge al massimo 256 KiB: finché bastano, i progressi stanno interi in progress/main;
     oltre, in più pezzi (progress/a0, a1… oppure b0, b1…), e main dice quali. Le due serie si alternano, e main si scrive
     per ultimo: se la pagina si chiude a metà, resta valida la copia di prima.
     Non si scrive mai prima di aver letto: una lettura fallita non deve far sovrascrivere i progressi con quelli locali. */
  let letto=false, serie="";
  const doc=n=>db.doc("progress/"+n), peso=s=>{ try{ return new Blob([s]).size; }catch(e){ return s.length*3; } };
  const corpo=s=>JSON.parse(JSON.stringify((typeof s.data==="function"?s.data():s.data)||{}));   /* la copia letta è congelata */
  async function leggi(n){ const s=await doc(n).get();
    if(s&&s.exists) return corpo(s);
    if(s&&s.metadata&&s.metadata.fromCache) throw new Error("copia online non confermata");
    return null; }
  async function scarica(){
    const m=await leggi("main"); if(!m) return null;
    serie=m.serie||""; if(!m.parti) return m;
    let s=""; for(let i=0;i<m.parti;i++){ const p=await leggi(m.serie+i);
      if(!p||p.v!==m.updated) throw new Error("copia online incompleta"); s+=p.s; }
    return JSON.parse(s); }
  async function carica(o){
    const s=JSON.stringify(o); if(peso(s)<200000){ await doc("main").set(o); serie=""; return; }
    const nuova=serie==="a"?"b":"a", pz=[];
    for(let i=0;i<s.length;){ let n=Math.min(s.length,i+50000); const c=s.charCodeAt(n-1);
      if(n<s.length&&c>=0xD800&&c<=0xDBFF) n--;      /* mai a metà di un carattere */
      pz.push(s.slice(i,n)); i=n; }
    for(let i=0;i<pz.length;i++) await doc(nuova+i).set({v:o.updated,s:pz[i]});
    await doc("main").set({updated:o.updated,total:o.total||0,parti:pz.length,serie:nuova}); serie=nuova; }
  /* due copie cambiate tutte e due: tiene la più recente e le aggiunge quello che c'è solo nell'altra */
  function fondi(a,b){
    const agg=(x,y,liv)=>{ for(const k in y){ const u=x[k], v=y[k];
      if(u===undefined) x[k]=v;
      else if(liv&&u&&v&&typeof u==="object"&&typeof v==="object"&&!Array.isArray(u)&&!Array.isArray(v)) agg(u,v,liv-1); } };
    agg(a,b,2); const pa=(a.sc||{}), pb=(b.sc||{});
    for(const s in pb) for(const k in (pb[s]||{})){ const u=(pa[s]||{})[k], v=pb[s][k]; if(u&&v&&(v.t||0)>(u.t||0)) pa[s][k]=v; }
    a.total=Math.max(a.total||0,b.total||0); a.right=Math.max(a.right||0,b.right||0); return a; }
  async function allinea(){
    const r=await scarica(); letto=true;
    if(!r){ if(data.updated){ dirty=true; flush(); } return; }
    const remote=norm(r), la=remote.updated||0;
    /* vince la più recente; senza data (copie vecchie), quella con più risposte */
    if(BASE&&la&&la<=BASE){ if(la<BASE||dirty){ dirty=true; flush(); } return; }
    if(BASE&&la||(remote.total||0)>=(data.total||0)){
      if(data.updated&&data.updated!==BASE||!BASE&&data.updated){ data=norm(fondi(remote,data)); data.updated=Date.now(); dirty=true; }
      else data=remote;
      local(); notify(); if(dirty) flush(); }
    else save(); }
  async function flush(){
    if(!db||saving||!dirty) return; saving=true;
    try{ if(!letto){ saving=false; await allinea(); if(saving||!dirty) return; saving=true; }
      dirty=false; await carica(Object.assign({},data,{updated:data.updated||Date.now()})); }
    catch(e){ dirty=true; saving=false; return; }   /* si riprova alla prossima modifica o alla prossima apertura */
    saving=false; if(dirty) flush();
  }
