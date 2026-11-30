/* ===================== 文通 — la corrispondenza con un amico giapponese =====================
   Lo studente (pagina «文通» del profilo, in italiano) scrive frasi da correggere, domande, parole su cui
   vuole un parere; l'amico (vista «tomo», in giapponese) corregge e risponde. Tutto passa dal server di Oku
   (server/oku-server.mjs) e arriva in tempo reale. Le note dell'amico non entrano mai nelle glosse italiane.
   © 2026 Giorgio Berti — tutti i diritti riservati. */
const TOMO=(function(){
  const SERVER_PREDEFINITO="";          /* l'indirizzo del server di Oku, quando sarà acceso */
  const K_ID="oku_tomo", K_SRV="oku_server", K_VISTO="oku_tomo_visto";
  const lg=k=>{ try{ return localStorage.getItem(k); }catch(e){ return null; } };
  const ls=(k,v)=>{ try{ if(v==null) localStorage.removeItem(k); else localStorage.setItem(k,v); }catch(e){} };
  const sito=()=>typeof OKU_SITO!=="undefined"&&OKU_SITO;
  /* il server: quello scelto a mano, poi quello ufficiale; sul PC (127.0.0.1) quello locale, se non c'è altro */
  const srv=()=>String(lg(K_SRV)||SERVER_PREDEFINITO||(/^(127\.0\.0\.1|localhost)$/.test(location.hostname)?"http://127.0.0.1:8787":""))
    .replace(/\/+$/,"");
  let id=null; try{ id=JSON.parse(lg(K_ID)||"null"); }catch(e){}
  const salvaId=x=>{ id=x; ls(K_ID,x?JSON.stringify(x):null); };
  let io=null, sel=null, voci={}, stato="", errore="", link=null, conferma=false, inv=null, invInfo=null, flusso=null;
  const bozza={tipo:"frase",rif:null}, bozze={};
  const amicoMode=()=>document.body.classList.contains("modo-amico");
  const ja=()=>amicoMode();

  /* ---------- testi ---------- */
  const TIPI=[["frase","Frase da correggere","添削のお願い"],["domanda","Domanda","質問"],["parola","Parola: suona naturale?","この言葉は自然？"]];
  const tipoNome=(t,lj)=>{ const x=TIPI.find(y=>y[0]===t)||TIPI[0]; return lj?x[2]:x[1]; };
  const PH={frase:"Una frase in giapponese: il tuo amico la corregge",domanda:"La tua domanda, in giapponese o in inglese",
    parola:"Una parola o un'espressione: ti dirà se suona naturale"};
  const GIUDIZI=[["自然","naturale"],["不自然","innaturale"],["古い","antiquato"],["硬い","rigido, formale"]];
  function msgErr(e){
    const s=e&&e.status, j=ja();
    if(s===401) return j?"接続の情報が無効になりました。もう一度招待リンクを開いてください。":"La chiave di questo dispositivo non vale più.";
    if(s===404) return j?"この招待リンクは期限切れか、すでに使われています。":(e.message||"Non trovato.");
    if(s===429) return j?"少し待ってから、もう一度どうぞ。":"Troppe richieste: riprova fra un minuto.";
    if(s===400) return e.message||(j?"入力を確かめてください。":"Controlla quello che hai scritto.");
    return j?"サーバーにつながりません。しばらくしてからもう一度どうぞ。":"Il server non risponde. Riprova fra poco.";
  }
  function quando(t){
    const d=Date.now()-t, m=Math.round(d/6e4), dt=new Date(t), j=ja();
    if(m<1) return j?"たった今":"adesso";
    if(m<60) return j?m+"分前":m+" min fa";
    const h=Math.round(m/60); if(h<24) return j?h+"時間前":h+(h===1?" ora fa":" ore fa");
    return j?(dt.getMonth()+1)+"月"+dt.getDate()+"日":dt.toLocaleDateString("it-IT",{day:"numeric",month:"short"});
  }

  /* ---------- server ---------- */
  async function api(m,p,b){
    const r=await fetch(srv()+"/api"+p,{method:m,headers:Object.assign({"Content-Type":"application/json"},
      id&&id.chiave?{Authorization:"Bearer "+id.chiave}:{}),body:b?JSON.stringify(b):undefined});
    let j={}; try{ j=await r.json(); }catch(e){}
    if(!r.ok){ const e=new Error(j.errore||("errore "+r.status)); e.status=r.status; throw e; }
    return j;
  }
  async function carica(){
    if(!id||!srv()) return;
    try{ io=await api("GET","/io"); errore="";
      if(!sel||!io.legami.some(l=>l.id===sel)) sel=io.legami[0]?io.legami[0].id:null;
      if(sel) voci[sel]=(await api("GET","/legami/"+sel+"/voci")).voci;
    }catch(e){ if(e.status===401){ salvaId(null); io=null; } errore=msgErr(e); }
    ridisegna(); punto();
  }
  /* gli avvisi del server in tempo reale: fetch in streaming, così la chiave sta nell'intestazione */
  function ascolta(){
    if(flusso||!id||!srv()||!sito()) return;
    const ctl=new AbortController(); flusso=ctl;
    fetch(srv()+"/api/eventi",{headers:{Authorization:"Bearer "+id.chiave},signal:ctl.signal}).then(async r=>{
      if(!r.ok) throw new Error(String(r.status));
      const rd=r.body.getReader(), dec=new TextDecoder(); let buf="";
      for(;;){ const {value,done}=await rd.read(); if(done) break; buf+=dec.decode(value,{stream:true});
        let i; while((i=buf.indexOf("\n\n"))>=0){ const blk=buf.slice(0,i); buf=buf.slice(i+2);
          const d=blk.split("\n").filter(x=>x.startsWith("data: ")).map(x=>x.slice(6)).join("\n");
          if(d){ clearTimeout(ascolta.t); ascolta.t=setTimeout(carica,120); } } }
      throw new Error("chiuso");
    }).catch(()=>{ if(flusso===ctl){ flusso=null; if(!ctl.signal.aborted&&id) setTimeout(ascolta,5000); } });
  }
  const chiudiFlusso=()=>{ if(flusso){ const f=flusso; flusso=null; f.abort(); } };

  /* ---------- novità: l'ultimo messaggio di un legame dopo l'ultima volta che l'hai aperto ---------- */
  const visto=()=>{ try{ return JSON.parse(lg(K_VISTO)||"{}"); }catch(e){ return {}; } };
  const segnaVisto=l=>{ const v=visto(); v[l]=Date.now(); ls(K_VISTO,JSON.stringify(v)); };
  const nuovo=l=>l.ultimo>(visto()[l.id]||0);
  function punto(){ const u=document.querySelector(".userbtn");
    if(u) u.classList.toggle("tomo-nuovo",!!(io&&id&&id.ruolo==="studente"&&io.legami.some(nuovo))); }

  /* ---------- differenze fra la frase e la correzione, carattere per carattere ---------- */
  function diff(a,b){
    a=[...a]; b=[...b]; const n=a.length, m=b.length;
    if(n*m>500000) return '<ins>'+esc(b.join(""))+'</ins>';
    const L=Array.from({length:n+1},()=>new Uint16Array(m+1));
    for(let i=n-1;i>=0;i--) for(let j=m-1;j>=0;j--) L[i][j]=a[i]===b[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
    let out="", cur="", k="";
    const wrap=(t,s)=>!s?"":t==="d"?'<del>'+esc(s)+'</del>':t==="i"?'<ins>'+esc(s)+'</ins>':esc(s);
    const push=(t,c)=>{ if(t!==k){ out+=wrap(k,cur); cur=""; k=t; } cur+=c; };
    let i=0, j=0;
    while(i<n&&j<m){ if(a[i]===b[j]){ push("=",a[i]); i++; j++; } else if(L[i+1][j]>=L[i][j+1]) push("d",a[i++]); else push("i",b[j++]); }
    while(i<n) push("d",a[i++]); while(j<m) push("i",b[j++]);
    return out+wrap(k,cur);
  }

  /* ---------- pezzi comuni ---------- */
  const bz=(k,d)=>bozze[k]!=null?bozze[k]:d;
  const altro=()=>io&&sel?(io.legami.find(l=>l.id===sel)||{}).altro||{}:{};
  const rifHtml=(r,lj)=>!r?"":r.k?'<span class="jp">'+esc(r.k)+'</span>'+(r.r&&r.r!==r.k?' <small class="jp">'+esc(r.r)+'</small>':"")+
    (r.e&&!lj?' <small>'+esc(r.e)+'</small>':""):r.g?'<span>'+(lj?"文法: ":"grammatica: ")+esc(r.g)+'</span>':"";
  function rispHtml(v,r){
    const mio=r.autore===id.id, lj=ja(), chi=mio?(lj?"あなた":"Tu"):esc(altro().nome||"");
    let h='<div class="tm-risp'+(mio?" tm-mia":"")+'"><p class="tm-chi">'+chi+' · '+quando(r.creato)+'</p>';
    if(r.testo){
      if(v.tipo==="frase"&&!mio&&v.autore===id.id) h+=r.testo===v.testo?'<p class="tm-ok">✓ '+(lj?"このままで大丈夫":"giusta così")+'</p>'
        :'<p class="tm-diff jp" lang="ja">'+diff(v.testo,r.testo)+'</p>';
      else h+='<p class="tm-testo" lang="ja">'+esc(r.testo)+'</p>';
    }
    if(r.giudizio){ const g=GIUDIZI.find(x=>x[0]===r.giudizio);
      h+='<p><span class="tm-g tm-g'+(r.giudizio==="自然"?"1":"0")+'"><span class="jp">'+esc(r.giudizio)+'</span>'+(lj||!g?"":' <small>'+g[1]+'</small>')+'</span></p>'; }
    if(r.nota) h+='<p class="tm-nota" lang="ja">'+esc(r.nota)+'</p>';
    return h+'</div>';
  }
  function cancella(){
    const lj=ja();
    return '<div class="sect">'+(lj?"名前とデータ":"Il tuo spazio")+'</div>'+
      '<div class="tfield"><input id="tm_rin" maxlength="40" value="'+esc(bz("rin",id.nome||""))+'" data-bz="rin" aria-label="'+(lj?"名前":"Nome")+'"></div>'+
      '<div class="bar"><span class="pm">'+(lj?"相手に表示される名前です。":"Il nome che vede il tuo amico.")+'</span>'+
      '<button class="btn quiet" id="tm_rin_ok">'+(lj?"名前を変える":"Cambia nome")+'</button></div>'+
      '<p class="tie tm-priv">'+(lj?"お名前と書いた内容は Oku のサーバーに保存され、やりとりの相手だけが見られます。メールアドレスやパスワードは使いません。"+
        "いつでもすべて削除できます。":"Il nome e i messaggi stanno sul server di Oku e li vede solo l'altra persona della corrispondenza. "+
        "Niente email né password: la chiave resta in questo browser. Puoi cancellare tutto quando vuoi.")+'</p>'+
      (conferma?'<div class="bar"><span class="pm">'+(lj?"本当に削除しますか？元に戻せません。":"Sicuro? Non si torna indietro.")+'</span><span>'+
        '<button class="btn quiet" id="tm_no">'+(lj?"やめる":"Annulla")+'</button> <button class="btn" id="tm_si">'+(lj?"すべて削除":"Cancella tutto")+'</button></span></div>'
       :'<div class="bar"><span></span><button class="btn quiet" id="tm_canc">'+(lj?"すべて削除する":"Cancella il mio spazio")+'</button></div>');
  }
  const locale=()=>/^(127\.0\.0\.1|localhost)$/.test(location.hostname);
  function srvBox(){
    if(!locale()&&!lg(K_SRV)) return "";
    return '<details class="tm-srv"'+(lg(K_SRV)?" open":"")+'><summary>Server di prova</summary>'+
      '<div class="tfield"><input id="tm_srv" placeholder="http://127.0.0.1:8787" value="'+esc(lg(K_SRV)||"")+'" aria-label="Indirizzo del server"></div>'+
      '<div class="bar"><span class="pm">Per provare il 文通 con un server acceso a mano (server/oku-server.mjs).</span>'+
      '<button class="btn quiet" id="tm_srv_ok">Usa</button></div></details>';
  }
  function invitoBox(lj){
    let h='<div class="bar"><span class="pm">'+(lj?"招待リンクは7日間、1回だけ使えます。":"Il link vale sette giorni e si usa una volta sola.")+'</span>'+
      '<button class="btn quiet" id="tm_inv">'+(lj?"招待リンクを作る":"Invita un amico")+'</button></div>';
    if(link) h+='<div class="tm-link"><input id="tm_link" readonly value="'+esc(link)+'" aria-label="'+(lj?"招待リンク":"Link d'invito")+'">'+
      '<button class="btn" id="tm_copia">'+(lj?"コピー":"Copia")+'</button></div><p class="pm" id="tm_cst">'+
      (lj?"LINE やメールで送ってください。":"Mandalo su LINE, WhatsApp o per email: chi lo apre vede Oku in giapponese.")+'</p>';
    return h;
  }

  /* ---------- lo studente ---------- */
  function studenteHtml(){
    let h='<h1>文通</h1><p class="kicker">la corrispondenza con un amico giapponese: corregge le tue frasi, risponde alle domande, '+
      'ti dice se una parola suona naturale</p>';
    if(!sito()) return h+'<p class="tie">Il 文通 passa dal server di Oku, quindi funziona sul sito (tempelhof93.github.io/oku), '+
      'non qui su claude.ai.</p>';
    if(!srv()) return h+'<p class="tie">Il server di Oku non è ancora acceso. Quando lo sarà, qui potrai invitare un amico giapponese '+
      'con un link: lui vedrà Oku in giapponese, con le tue frasi da correggere e le tue domande, e le risposte ti arriveranno '+
      'in tempo reale.</p>'+srvBox();
    if(!id) return h+'<p class="tie">Per cominciare ti serve uno spazio: basta un nome, quello che vedrà il tuo amico. '+
      'Niente email, niente password: la chiave resta in questo browser.</p>'+
      '<div class="tfield"><input id="tm_nome" maxlength="40" placeholder="Il tuo nome" data-bz="nome" value="'+esc(bz("nome",""))+'"></div>'+
      '<div class="bar"><span class="pm">'+esc(errore)+'</span><button class="btn" id="tm_reg">Crea il mio spazio</button></div>'+srvBox();
    if(!io) return h+'<p class="pm'+(errore?"":" dots")+'">'+(errore?esc(errore):"Mi collego")+'</p>';
    if(id.ruolo!=="studente") return h+'<p class="tie">Su questo dispositivo sei registrato come amico: apri la sezione 文通.</p>';
    h+='<div class="sect">I tuoi amici</div>';
    h+=io.legami.length?'<div class="rail" id="tm_amici">'+io.legami.map(l=>'<button class="pill" data-l="'+esc(l.id)+'" aria-pressed="'+
      (l.id===sel)+'">'+esc(l.altro.nome)+(nuovo(l)&&l.id!==sel?' <span class="tm-dot" role="img" aria-label="novità"></span>':"")+'</button>').join("")+'</div>'
      :'<p class="tie">Ancora nessun amico. Crea un invito e mandalo: quando lo apre, siete collegati.</p>';
    h+=invitoBox(false);
    if(sel){
      const a=altro(), V=voci[sel];
      h+='<div class="sect">Scrivi a '+esc(a.nome||"")+' <small>in giapponese, o in inglese: potrebbe non leggere l\'italiano</small></div>'+
        '<div class="rail" id="tm_tipo">'+TIPI.map(([t,it])=>'<button class="pill" data-t="'+t+'" aria-pressed="'+(bozza.tipo===t)+'">'+it+'</button>').join("")+'</div>'+
        (bozza.rif?'<p class="tm-rif">'+rifHtml(bozza.rif)+' <button class="cbtn" id="tm_norif" aria-label="Togli il riferimento">×</button></p>':"")+
        '<div class="tfield"><textarea id="tm_testo" rows="3" maxlength="2000" lang="ja" data-bz="comp" aria-label="Il messaggio" placeholder="'+
        esc(PH[bozza.tipo])+'">'+esc(bz("comp",""))+'</textarea></div>'+
        '<div class="bar"><span class="pm" id="tm_st" role="status">'+esc(stato)+'</span><button class="btn" id="tm_invia">Invia</button></div>';
      h+='<div class="sect">La corrispondenza</div>';
      if(!V) h+='<p class="pm dots">Carico</p>';
      else if(!V.length) h+='<p class="tie">Ancora niente: la prima frase la scrivi tu.</p>';
      else h+=V.map(v=>{ const mia=v.autore===id.id;
        return '<article class="tm-voce"><p class="tm-tipo">'+tipoNome(v.tipo)+' · '+quando(v.creato)+
          (mia?' <button class="cbtn tm-del" data-del="'+esc(v.id)+'">Elimina</button>':"")+'</p>'+
          (v.tipo==="parola"&&v.rif&&v.rif.k?'<p class="tm-parola jp" lang="ja">'+esc(v.rif.k)+(v.rif.r&&v.rif.r!==v.rif.k?' <small>'+esc(v.rif.r)+'</small>':"")+'</p>'+
            (v.rif.e?'<p class="pm">'+esc(v.rif.e)+'</p>':"")+(v.testo!==v.rif.k?'<p class="tm-testo" lang="ja">'+esc(v.testo)+'</p>':"")
           :'<p class="tm-testo tm-orig" lang="ja">'+esc(v.testo)+'</p>'+(v.rif?'<p class="pm">'+rifHtml(v.rif)+'</p>':""))+
          v.risposte.map(r=>rispHtml(v,r)).join("")+
          (v.risposte.some(r=>r.autore!==id.id)
            ?'<div class="tm-seg"><div class="tfield"><textarea rows="1" lang="ja" data-bz="n'+esc(v.id)+'" id="tm_n'+esc(v.id)+'" aria-label="Rispondi" placeholder="Rispondi a '+
              esc(a.nome||"")+'">'+esc(bz("n"+v.id,""))+'</textarea></div><div class="bar"><span></span><button class="btn quiet" data-risp="'+
              esc(v.id)+'">Invia</button></div></div>'
            :'<p class="pm">In attesa di '+esc(a.nome||"")+'…</p>')+'</article>'; }).join("");
    }
    return h+cancella();
  }

  /* ---------- l'amico (in giapponese) ---------- */
  function amicoHtml(){
    let h='<h1>文通</h1>';
    if(!id) return h+'<p class="tie">この端末には、まだ文通の登録がありません。友達から届いた招待リンクを開いてください。</p>';
    if(!io) return h+'<p class="pm'+(errore?"":" dots")+'">'+(errore?esc(errore):"接続中")+'</p>';
    h+='<p class="kicker">日本語を勉強している友達から届いた文と質問です。直したり答えたりすると、すぐ相手に届きます。</p>';
    if(!io.legami.length) return h+'<p class="tie">まだ友達とつながっていません。友達から招待リンクをもらうか、ここで招待リンクを作って送ってください。</p>'+
      invitoBox(true)+cancella();
    if(io.legami.length>1||link) h+='<div class="rail" id="tm_amici">'+io.legami.map(l=>'<button class="pill" data-l="'+esc(l.id)+'" aria-pressed="'+
      (l.id===sel)+'">'+esc(l.altro.nome)+'さん'+(nuovo(l)&&l.id!==sel?' <span class="tm-dot" role="img" aria-label="新着"></span>':"")+'</button>').join("")+'</div>';
    const a=altro(), V=voci[sel];
    h+='<div class="sect">'+esc(a.nome||"")+'さんから</div>';
    if(!V) h+='<p class="pm dots">読み込み中</p>';
    else if(!V.length) h+='<p class="tie">まだ何も届いていません。届いたら、ここにすぐ表示されます。</p>';
    else h+=V.map(v=>{
      const suo=v.autore!==id.id, gia=v.risposte.some(r=>r.autore===id.id), k=esc(v.id);
      let c='<article class="tm-voce" lang="ja"><p class="tm-tipo">'+tipoNome(v.tipo,true)+' · '+quando(v.creato)+'</p>';
      c+=v.tipo==="parola"?'<p class="tm-parola jp">'+esc(v.rif&&v.rif.k||v.testo)+(v.rif&&v.rif.r&&v.rif.r!==v.rif.k?' <small>'+esc(v.rif.r)+'</small>':"")+'</p>'+
          (v.rif&&v.rif.k&&v.testo!==v.rif.k?'<p class="tm-testo">'+esc(v.testo)+'</p>':"")
        :'<p class="tm-testo tm-orig">'+esc(v.testo)+'</p>'+(v.rif?'<p class="pm">'+rifHtml(v.rif,true)+'</p>':"");
      c+=v.risposte.map(r=>rispHtml(v,r)).join("");
      if(suo&&!gia){
        if(v.tipo==="frase") c+='<div class="tfield"><textarea rows="2" id="tm_c'+k+'" data-bz="c'+k+'" aria-label="直した文">'+esc(bz("c"+v.id,v.testo))+'</textarea></div>'+
          '<p class="pm">↑ 自然な日本語に直してください。そのままでよければ、そのまま送ってください。</p>';
        if(v.tipo==="domanda") c+='<div class="tfield"><textarea rows="3" id="tm_c'+k+'" data-bz="c'+k+'" aria-label="返事" placeholder="返事">'+esc(bz("c"+v.id,""))+'</textarea></div>';
        if(v.tipo==="parola") c+='<div class="chipset chips tm-gs" role="group" aria-label="この言葉は自然ですか">'+GIUDIZI.map(([g])=>
          '<button class="chip'+(bz("g"+v.id,"")===g?" on":"")+'" data-g="'+g+'" data-v="'+k+'" aria-pressed="'+(bz("g"+v.id,"")===g)+'">'+g+'</button>').join("")+'</div>';
        c+='<div class="tfield"><input id="tm_n'+k+'" data-bz="n'+k+'" value="'+esc(bz("n"+v.id,""))+'" placeholder="ひとこと（任意）：使い方、言い換え、ニュアンスなど" aria-label="ひとこと"></div>'+
          '<div class="bar"><span></span><button class="btn" data-risp="'+k+'">'+(v.tipo==="frase"?"添削を送る":"送る")+'</button></div>';
      } else c+='<div class="tm-seg"><div class="tfield"><textarea rows="1" id="tm_n'+k+'" data-bz="n'+k+'" aria-label="追加で書く" placeholder="追加で書く">'+
          esc(bz("n"+v.id,""))+'</textarea></div><div class="bar"><span></span><button class="btn quiet" data-risp="'+k+'">送る</button></div></div>';
      return c+'</article>'; }).join("");
    return h+'<div class="sect">ほかの友達</div>'+invitoBox(true)+cancella();
  }

  /* ---------- l'invito appena aperto ---------- */
  function invitoHtml(){
    if(!invInfo) return '<h1>文通</h1><p class="pm dots">…</p>';
    if(invInfo.errore) return '<h1>文通</h1><p class="tie">'+esc(errore||"この招待リンクは期限切れか、すでに使われています。")+'</p>'+
      '<p class="tie" lang="it">Questo invito è scaduto o è già stato usato: chiedine uno nuovo.</p>';
    const n=esc(invInfo.nome);
    if(invInfo.ruolo==="studente") return '<h1>文通への招待</h1><p class="tie"><b>'+n+'</b>さんから、日本語の勉強仲間としての招待が届いています。</p>'+
      '<p class="tie">Oku は、イタリア語を話す人のための日本語学習アプリです。お願いしたいのは、'+n+'さんが書いた日本語を直したり、'+
      '質問に答えたり、言葉が自然かどうかを教えたりすることです。登録はお名前だけで、メールアドレスもパスワードも要りません。</p>'+
      '<div class="tfield"><input id="tm_nome" maxlength="40" data-bz="nome" value="'+esc(bz("nome",""))+'" placeholder="お名前（'+n+'さんに表示されます）" aria-label="お名前"></div>'+
      '<div class="bar"><span class="pm">'+esc(errore)+'</span><button class="btn" id="tm_entra">参加する</button></div>';
    return '<h1>文通</h1><p class="tie"><b>'+n+'</b> ti invita al 文通: corregge il tuo giapponese e risponde alle tue domande.</p>'+
      '<p class="tie">Ti serve solo un nome, quello che vedrà. Niente email, niente password.</p>'+
      '<div class="tfield"><input id="tm_nome" maxlength="40" data-bz="nome" value="'+esc(bz("nome",""))+'" placeholder="Il tuo nome" aria-label="Il tuo nome"></div>'+
      '<div class="bar"><span class="pm">'+esc(errore)+'</span><button class="btn" id="tm_entra">Accetta</button></div>';
  }

  /* ---------- disegno ---------- */
  function corpo(){ return inv?invitoHtml():amicoMode()?amicoHtml():studenteHtml(); }
  function ridisegna(){
    const box=document.getElementById("tomo"); if(!box) return;
    const a=document.activeElement, aid=a&&box.contains(a)?a.id:null;
    const sl=aid&&a.selectionStart!=null?[a.selectionStart,a.selectionEnd]:null;
    box.setAttribute("lang",ja()||(inv&&invInfo&&invInfo.ruolo==="studente")?"ja":"it");
    box.innerHTML=corpo(); wire(box);
    if(aid){ const n=document.getElementById(aid); if(n){ try{ n.focus({preventScroll:true}); if(sl&&n.setSelectionRange) n.setSelectionRange(sl[0],sl[1]); }catch(e){} } }
    if(sel&&voci[sel]&&!inv) segnaVisto(sel);
  }
  const html=()=>'<section class="panel glass tm" id="tomo">'+corpo()+'</section>';
  function wire(box){
    box.querySelectorAll("[data-bz]").forEach(e=>e.addEventListener("input",()=>{ bozze[e.dataset.bz]=e.value; }));
    const on=(i,f)=>{ const e=box.querySelector("#"+i); if(e) e.onclick=f; };
    on("tm_reg",()=>registra("studente"));
    on("tm_entra",()=>registra(invInfo&&invInfo.ruolo==="studente"?"amico":"studente"));
    on("tm_inv",creaInvito); on("tm_copia",copia); on("tm_invia",invia);
    on("tm_norif",()=>{ bozza.rif=null; ridisegna(); });
    on("tm_srv_ok",()=>{ ls(K_SRV,(document.getElementById("tm_srv").value||"").trim()||null); chiudiFlusso(); io=null; carica(); ascolta(); ridisegna(); });
    on("tm_rin_ok",rinomina);
    on("tm_canc",()=>{ conferma=true; ridisegna(); }); on("tm_no",()=>{ conferma=false; ridisegna(); }); on("tm_si",cancellaTutto);
    box.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{ sel=b.dataset.l; ridisegna(); carica(); });
    box.querySelectorAll("[data-t]").forEach(b=>b.onclick=()=>{ bozza.tipo=b.dataset.t; ridisegna(); });
    box.querySelectorAll("[data-del]").forEach(b=>b.onclick=()=>elimina(b.dataset.del));
    box.querySelectorAll("[data-g]").forEach(b=>b.onclick=()=>{ bozze["g"+b.dataset.v]=b.dataset.g; ridisegna(); });
    box.querySelectorAll("[data-risp]").forEach(b=>b.onclick=()=>rispondi(b.dataset.risp));
    const t=box.querySelector("#tm_testo"); if(t) t.addEventListener("keydown",e=>{ if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){ e.preventDefault(); invia(); } });
  }

  /* ---------- azioni ---------- */
  async function registra(ruolo){
    const nome=String(bozze.nome||"").trim();
    if(!nome){ errore=ruolo==="amico"?"お名前を入れてください。":"Scrivi un nome."; return ridisegna(); }
    try{ const r=await api("POST","/registra",{nome,ruolo}); salvaId({id:r.id,nome:r.nome,ruolo:r.ruolo,chiave:r.chiave}); errore="";
      if(inv) await accetta(); else await carica(); ascolta(); }
    catch(e){ errore=msgErr(e); ridisegna(); }
  }
  async function accetta(){
    try{ const r=await api("POST","/inviti/"+inv); sel=r.legame; inv=null; invInfo=null; errore=""; await carica();
      if(id.ruolo==="amico"){ document.body.classList.add("modo-amico"); setView("tomo"); }
      else { document.body.classList.remove("modo-amico"); TU.go("tomo"); } }
    catch(e){ errore=msgErr(e); invInfo={errore:true}; ridisegna(); }
  }
  async function creaInvito(){
    try{ const r=await api("POST","/inviti"); link=location.origin+location.pathname+"#amico-"+r.codice; ridisegna(); }
    catch(e){ stato=msgErr(e); ridisegna(); }
  }
  function copia(){ const i=document.getElementById("tm_link"), s=document.getElementById("tm_cst");
    const ok=()=>{ if(s) s.textContent=ja()?"コピーしました。":"Copiato."; };
    try{ navigator.clipboard.writeText(link).then(ok,()=>{ i.select(); }); }catch(e){ i.select(); } }
  async function invia(){
    const t=String(bozze.comp||"").trim();
    if(!t){ stato="Scrivi qualcosa."; return ridisegna(); }
    try{ await api("POST","/legami/"+sel+"/voci",{tipo:bozza.tipo,testo:t,rif:bozza.rif||undefined});
      bozze.comp=""; bozza.rif=null; stato="Inviato."; await carica(); }
    catch(e){ stato=msgErr(e); ridisegna(); }
  }
  async function rispondi(vid){
    const v=(voci[sel]||[]).find(x=>x.id===vid); if(!v) return;
    const prima=id.ruolo==="amico"&&v.autore!==id.id&&!v.risposte.some(r=>r.autore===id.id);
    const testo=String(bz("c"+vid,prima&&v.tipo==="frase"?v.testo:"")).trim(), nota=String(bz("n"+vid,"")).trim();
    const giudizio=bz("g"+vid,null);
    if(!testo&&!nota&&!giudizio) return;
    try{ await api("POST","/voci/"+vid+"/risposte",{testo,nota,giudizio});
      delete bozze["c"+vid]; delete bozze["n"+vid]; delete bozze["g"+vid]; await carica(); }
    catch(e){ stato=msgErr(e); ridisegna(); }
  }
  async function elimina(vid){ try{ await api("DELETE","/voci/"+vid); await carica(); }catch(e){ stato=msgErr(e); ridisegna(); } }
  async function rinomina(){
    const n=String(bozze.rin||"").trim(); if(!n) return;
    try{ await api("PATCH","/io",{nome:n}); id.nome=n; salvaId(id); await carica(); }catch(e){ errore=msgErr(e); ridisegna(); }
  }
  async function cancellaTutto(){
    try{ await api("DELETE","/io"); }catch(e){ if(e.status!==401){ errore=msgErr(e); return ridisegna(); } }
    chiudiFlusso(); salvaId(null); io=null; sel=null; voci={}; conferma=false; link=null;
    const eraAmico=amicoMode(); document.body.classList.remove("modo-amico"); punto();
    if(eraAmico) setView("leggere"); else ridisegna();
  }

  /* ---------- all'avvio: un invito nell'indirizzo, oppure la vista dell'amico ---------- */
  function avvio(h){
    if(!sito()||!srv()) return false;
    if(id){ carica(); ascolta(); }
    const m=/^amico-([A-Z0-9]{6,16})$/.exec(h||"");
    if(m){
      inv=m[1]; invInfo=null;
      if(!(id&&id.ruolo==="studente")) document.body.classList.add("modo-amico");
      setView("tomo");
      api("GET","/inviti/"+inv).then(x=>{ invInfo=x.da;
        if(id) return accetta();
        if(x.da.ruolo==="amico") document.body.classList.remove("modo-amico");
        ridisegna(); }).catch(e=>{ errore=msgErr(e); invInfo={errore:true}; ridisegna(); });
      return true;
    }
    if(id&&id.ruolo==="amico"){ document.body.classList.add("modo-amico"); setView("tomo"); return true; }
    return false;
  }
  /* la sezione «tomo» del router: la vista dell'amico, o la pagina dello studente se ci si arriva per indirizzo */
  const MODULO={nav:()=>"",wireNav(){},draw(){ $("app").innerHTML=html(); wire($("tomo")); ridisegna(); $("foot").textContent=""; }};
  return {avvio,MODULO,html,ridisegna,server:srv,
    vista:()=>html(), wireVista:()=>{ const b=$("tomo"); if(b){ wire(b); ridisegna(); } if(id&&!io) carica(); },
    attivo:()=>sito()&&!!srv()&&!!id&&id.ruolo==="studente"&&!!io&&io.legami.length>0,
    componi(o){ bozza.tipo=o.tipo||"frase"; bozze.comp=o.testo||""; bozza.rif=o.rif||null; stato=""; try{ TU.go("tomo"); }catch(e){} },
    silenzio:()=>amicoMode()||!!inv, amico:amicoMode, diff};
})();
