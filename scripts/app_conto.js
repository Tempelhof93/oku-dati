/* ===================== l'account Oku: accesso, progressi sul server, ruoli =====================
   Con un account i progressi stanno sul server di Oku e seguono la persona su ogni dispositivo. Uscendo, il browser
   si svuota: così due persone (o l'admin e uno studente) possono usare lo stesso computer senza mescolarsi.
   La password non passa mai da altre mani: ogni account nasce con un link di attivazione, e la sceglie chi lo apre.
   Il ruolo admin ha tutto sbloccato e gli strumenti per creare account, sbloccare o azzerare il percorso.
   © 2026 Giorgio Berti — tutti i diritti riservati. */
const CONTO=(function(){
  const K_ID="oku_conto", K_AT="oku_conto_at", K_SPORCO="oku_conto_sporco", K_TENT="oku_conto_tentato";
  const lg=k=>{ try{ return localStorage.getItem(k); }catch(e){ return null; } };
  const ls=(k,v)=>{ try{ if(v==null) localStorage.removeItem(k); else localStorage.setItem(k,v); }catch(e){} };
  const srv=()=>{ try{ return TOMO.server(); }catch(e){ return ""; } };
  const attivo=()=>typeof OKU_SITO!=="undefined"&&OKU_SITO&&!!srv();
  let io=null; try{ io=JSON.parse(lg(K_ID)||"null"); }catch(e){}
  let stato="", attesa=null, scelta=null, timer=null, applicando=false, elenco=null, nuovoLink="";
  const admin=()=>!!(io&&io.ruolo==="admin");

  async function api(m,p,b){
    const r=await fetch(srv()+"/api"+p,{method:m,headers:Object.assign({"Content-Type":"application/json"},
      io&&io.chiave?{Authorization:"Bearer "+io.chiave}:{}),body:b?JSON.stringify(b):undefined});
    let j={}; try{ j=await r.json(); }catch(e){}
    if(!r.ok){ const e=new Error(j.errore||("errore "+r.status)); e.status=r.status; throw e; }
    return j;
  }
  const errore=e=>e.status===401?(e.message||"Accesso non valido."):e.status?e.message:"Il server non risponde.";
  const vuoto=OKU_VUOTI;      /* in app_utente.js: vale per tutto, anche per le glosse dello Scrittoio */

  /* ---------- progressi: salvati sul server qualche secondo dopo ogni modifica ---------- */
  async function invia(){
    if(!io||scelta) return false; const at=Date.now();   /* con una scelta in sospeso non si sovrascrive niente */
    try{ await api("PUT","/account/progressi",{dati:ST.d(),aggiornato:at}); ls(K_AT,String(at));
      if((+lg(K_SPORCO)||0)<=at) ls(K_SPORCO,null);      /* se nel frattempo è cambiato altro, resta da salvare */
      stato="salvato alle "+new Date(at).toLocaleTimeString("it-IT",{hour:"2-digit",minute:"2-digit"}); return true; }
    catch(e){ stato="salvataggio non riuscito: "+errore(e); if(e.status===401) esciQui(); return false; }
  }
  function tocca(){ if(!io||applicando) return; ls(K_SPORCO,String(Date.now())); clearTimeout(timer); timer=setTimeout(invia,4000); }
  function applica(dati,at){ applicando=true; try{ ST.replace(dati||{}); }finally{ applicando=false; }
    ls(K_AT,String(at||Date.now())); ls(K_SPORCO,null); preparaAdmin(); try{ setView(view); }catch(e){} }
  /* all'apertura e dopo l'accesso: chi è più recente vince; se sono cambiati entrambi, si chiede */
  async function allinea(dopoAccesso){
    const r=await api("GET","/account/progressi"), loc=+lg(K_AT)||0;
    /* il salvataggio partito mentre la pagina si chiudeva è arrivato: non c'è niente da scegliere */
    const tent=+lg(K_TENT)||0;
    if(tent&&r.aggiornato===tent&&(+lg(K_SPORCO)||0)<=tent){ ls(K_AT,String(tent)); ls(K_SPORCO,null); ls(K_TENT,null); if(!dopoAccesso) return; }
    const sporco=!!lg(K_SPORCO);
    if(dopoAccesso){
      if(!r.dati){ await invia(); preparaAdmin(); return; }
      if(vuoto(ST.d())){ applica(r.dati,r.aggiornato); return; }
      scelta=r; ridisegna(); return; }
    if(r.aggiornato>loc){ if(sporco){ scelta=r; ridisegna(); } else applica(r.dati,r.aggiornato); }
    else if(sporco) invia();
  }

  /* ---------- l'admin: tutto sbloccato ---------- */
  function preparaAdmin(){
    document.body.classList.toggle("admin",admin());
    if(!admin()) return;
    const d=ST.d(); if(d.pc&&d.pc.sbloccato&&d.pc.sblocco>=2) return;   /* 2: anche le lezioni N4–N1 */
    sblocca().catch(()=>{});
  }
  async function sblocca(){
    await Promise.all(["kana","grammatica","percorso"].map(n=>LOADJS(n).catch(()=>null)));
    const d=ST.d(); if(!d.prof) d.prof={}; d.prof.lv=1;
    try{ MICHI.sblocca(); }catch(e){}
    d.pc=d.pc||{}; d.pc.sbloccato=Date.now(); d.pc.sblocco=2; ST.save();
  }

  /* ---------- la sezione in «Dati e dispositivi» ---------- */
  function vista(){
    if(!attivo()) return "";
    let h='<div class="sect" id="ct_sez">Il tuo account Oku <small>i progressi sul server, su ogni dispositivo</small></div>';
    if(attesa){
      if(attesa.errore) return h+'<p class="tie">'+esc(attesa.errore)+'</p>';
      if(!attesa.nome) return h+'<p class="pm dots">Controllo il link</p>';
      return h+'<p class="tie">Attiva l\'account di <b>'+esc(attesa.nome)+'</b> ('+esc(attesa.accesso)+'): scegli una password di '+
        'almeno 8 caratteri. La conosci solo tu: il server ne tiene un\'impronta, non la password.</p>'+
        '<div class="tfield"><input id="ct_pw" type="password" autocomplete="new-password" placeholder="password" aria-label="Password"></div>'+
        '<div class="tfield"><input id="ct_pw2" type="password" autocomplete="new-password" placeholder="ripeti la password" aria-label="Ripeti la password"></div>'+
        '<div class="bar"><span class="pm" id="ct_st" role="status">'+esc(stato)+'</span><button class="btn" id="ct_att">Attiva e accedi</button></div>';
    }
    if(!io) return h+'<p class="tie">Accedi per avere i progressi sul server di Oku. Gli account si creano con un link di attivazione.</p>'+
      '<div class="tfield"><input id="ct_acc" autocomplete="username" placeholder="email o nome di accesso" aria-label="Email o nome di accesso"></div>'+
      '<div class="tfield"><input id="ct_pw" type="password" autocomplete="current-password" placeholder="password" aria-label="Password"></div>'+
      '<div class="bar"><span class="pm" id="ct_st" role="status">'+esc(stato)+'</span><button class="btn" id="ct_in">Accedi</button></div>';
    h+='<p class="tie">Sei dentro come <b>'+esc(io.nome)+'</b> ('+esc(io.accesso)+')'+(admin()?' · <b>amministratore</b>: tutto è sbloccato':"")+
      '. I progressi si salvano da soli sul server pochi secondi dopo ogni modifica.</p>';
    if(scelta) h+='<div class="ct-scelta"><p class="tie">Su questo dispositivo ci sono già dei progressi, e anche nel tuo account '+
      '(salvati il '+new Date(scelta.aggiornato).toLocaleString("it-IT")+'). Quali tieni?</p><div class="bar">'+
      '<button class="btn" id="ct_tieni_acc">Quelli dell\'account</button><button class="btn quiet" id="ct_tieni_qui">Quelli di questo dispositivo</button></div></div>';
    h+='<div class="bar"><span class="pm" id="ct_st" role="status">'+esc(stato)+'</span><span><button class="btn quiet" id="ct_ora">Salva ora</button> '+
      '<button class="btn quiet" id="ct_out">Esci</button></span></div>'+
      '<details class="ct-pw"><summary>Cambia password</summary><div class="tfield"><input id="ct_old" type="password" autocomplete="current-password" placeholder="password attuale" aria-label="Password attuale"></div>'+
      '<div class="tfield"><input id="ct_new" type="password" autocomplete="new-password" placeholder="nuova password (almeno 8 caratteri)" aria-label="Nuova password"></div>'+
      '<div class="bar"><span></span><button class="btn quiet" id="ct_cambia">Cambia</button></div></details>';
    if(admin()){
      h+='<div class="sect">Amministrazione</div><div class="bar"><span class="pm">Il percorso, per controllare i contenuti.</span><span>'+
        '<button class="btn quiet" id="ct_sblocca">Sblocca tutto</button> <button class="btn quiet" id="ct_azzera">Azzera il percorso</button></span></div>';
      h+='<p class="pm">Account</p>'+(elenco?'<ul class="ct-el">'+elenco.map(a=>'<li><b>'+esc(a.nome)+'</b> <small>'+esc(a.accesso)+' · '+
        (a.ruolo==="admin"?"admin":"studente")+' · '+(a.attivo?"attivo":"da attivare")+(a.aggiornato?' · ultimo salvataggio '+
        new Date(a.aggiornato).toLocaleDateString("it-IT"):"")+'</small></li>').join("")+'</ul>':'<p class="pm dots">Carico</p>')+
        '<details class="ct-nuovo"><summary>Crea un account</summary>'+
        '<div class="tfield"><input id="ct_nacc" placeholder="email o nome di accesso" aria-label="Accesso del nuovo account"></div>'+
        '<div class="tfield"><input id="ct_nnome" placeholder="nome" aria-label="Nome del nuovo account"></div>'+
        '<div class="chipset chips"><button class="chip on" data-nr="studente">studente</button><button class="chip" data-nr="admin">admin</button></div>'+
        '<div class="bar"><span class="pm" id="ct_nst">'+(nuovoLink?"":"")+'</span><button class="btn quiet" id="ct_crea">Crea e dammi il link</button></div>'+
        (nuovoLink?'<div class="tm-link"><input id="ct_link" readonly value="'+esc(nuovoLink)+'" aria-label="Link di attivazione"></div>'+
          '<p class="pm">Il link vale 14 giorni e una volta sola: mandalo alla persona, la password la sceglie lei.</p>':"")+'</details>';
    }
    return h;
  }
  function ridisegna(){ try{ if(view==="tu"&&document.getElementById("ct_sez")) setView("tu"); }catch(e){} }
  function wire(){
    if(!attivo()) return;
    const on=(i,f)=>{ const e=document.getElementById(i); if(e) e.onclick=f; };
    const st=t=>{ stato=t; const e=document.getElementById("ct_st"); if(e) e.textContent=t; };
    on("ct_att",async()=>{ const a=$("ct_pw").value, b=$("ct_pw2").value;
      if(a.length<8) return st("Almeno 8 caratteri."); if(a!==b) return st("Le due password non coincidono.");
      st("Attivo…");
      try{ const r=await api("POST","/account/attiva",{codice:attesa.codice,password:a}); entra(r); attesa=null; stato="";
        await allinea(true); ridisegna(); }catch(e){ st(errore(e)); } });
    on("ct_in",async()=>{ const acc=$("ct_acc").value.trim(), pw=$("ct_pw").value; if(!acc||!pw) return st("Scrivi accesso e password.");
      st("Accedo…");
      try{ const r=await api("POST","/account/accedi",{accesso:acc,password:pw}); entra(r); stato=""; await allinea(true); ridisegna(); }
      catch(e){ st(errore(e)); } });
    on("ct_ora",()=>{ st("Salvo…"); invia().then(()=>st(stato)); });
    on("ct_out",esci);
    on("ct_tieni_acc",()=>{ const r=scelta; scelta=null; applica(r.dati,r.aggiornato); });
    on("ct_tieni_qui",()=>{ scelta=null; invia().then(()=>{ preparaAdmin(); ridisegna(); }); });
    on("ct_cambia",async()=>{ try{ await api("POST","/account/password",{attuale:$("ct_old").value,nuova:$("ct_new").value}); st("Password cambiata."); }
      catch(e){ st(errore(e)); } });
    on("ct_sblocca",()=>{ sblocca().then(()=>{ st("Tutto sbloccato."); }); });
    on("ct_azzera",()=>{ try{ const d=ST.d(); d.pc={sbloccato:Date.now(),sblocco:2}; ST.save(); st("Percorso azzerato."); }catch(e){} });
    let ruolo="studente";
    document.querySelectorAll("[data-nr]").forEach(b=>b.onclick=()=>{ ruolo=b.dataset.nr;
      document.querySelectorAll("[data-nr]").forEach(x=>x.classList.toggle("on",x===b)); });
    on("ct_crea",async()=>{ const e=$("ct_nst");
      try{ const r=await api("POST","/admin/account",{accesso:$("ct_nacc").value,nome:$("ct_nnome").value,ruolo});
        nuovoLink=location.origin+location.pathname+"#attiva-"+r.codice; elenco=null; ridisegna(); }
      catch(x){ if(e) e.textContent=errore(x); } });
    if(admin()&&!elenco) api("GET","/admin/account").then(r=>{ elenco=r.account; ridisegna(); }).catch(()=>{});
  }
  function entra(r){ io={chiave:r.chiave,accesso:r.account.accesso,nome:r.account.nome,ruolo:r.account.ruolo};
    ls(K_ID,JSON.stringify(io)); }   /* lo sblocco dell'admin viene dopo l'allineamento: mai sui dati vuoti */
  function esciQui(){ io=null; ls(K_ID,null); ls(K_AT,null); ls(K_SPORCO,null); ls(K_TENT,null); document.body.classList.remove("admin"); }
  async function esci(){
    clearTimeout(timer);
    /* mai svuotare il browser se i progressi non sono arrivati sul server */
    if(scelta){ stato="Prima scegli quali progressi tenere: poi puoi uscire."; ridisegna(); return; }
    if(lg(K_SPORCO)&&!(await invia())){ if(io) stato="Non sei uscito: i progressi non sono ancora sul server ("+
      stato.replace(/^salvataggio non riuscito: /,"")+") e uscendo li perderesti. Riprova quando il server risponde.";
      ridisegna(); return; }
    try{ await api("POST","/account/esci"); }catch(e){}
    esciQui(); elenco=null; scelta=null;
    applicando=true; try{ ST.replace({}); }finally{ applicando=false; }   /* il browser torna pulito: i progressi sono nell'account */
    stato="Sei uscito. I progressi restano nel tuo account."; setView("tu");
  }

  /* ---------- avvio ---------- */
  function start(){
    if(!attivo()) return;
    const save0=ST.save; ST.save=function(){ const r=save0.apply(this,arguments); tocca(); return r; };
    addEventListener("visibilitychange",()=>{ if(document.visibilityState==="hidden"&&io&&lg(K_SPORCO)){
      if(scelta) return;
      const at=Date.now(); ls(K_TENT,String(at));
      OKU_ULTIMO(srv()+"/api/account/progressi",{method:"PUT",headers:{"Content-Type":"application/json",
        Authorization:"Bearer "+io.chiave},body:JSON.stringify({dati:ST.d(),aggiornato:at})},()=>{ ls(K_AT,String(at)); ls(K_TENT,null);
        if((+lg(K_SPORCO)||0)<=at) ls(K_SPORCO,null); }); } });
    if(io){ document.body.classList.toggle("admin",admin()); allinea(false).then(preparaAdmin).catch(e=>{ if(e.status===401) esciQui(); stato=errore(e); }); }
  }
  /* un link di attivazione nell'indirizzo: #attiva-CODICE */
  function avvio(h){
    const m=/^attiva-([A-Z0-9]{12,40})$/.exec(h||""); if(!m||!attivo()) return false;
    attesa={codice:m[1]};
    api("GET","/account/attivazione/"+m[1]).then(x=>{ attesa=Object.assign(attesa,x); ridisegna(); })
      .catch(e=>{ attesa={errore:errore(e)}; ridisegna(); });
    try{ TU.go("dati"); }catch(e){ setView("tu"); }
    return true;
  }
  return {vista,wire,start,avvio,admin,io:()=>io,stato:()=>stato};
})();
