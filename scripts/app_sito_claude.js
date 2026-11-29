/* ---------- solo sul sito: Claude con la chiave dell'utente, e il download dei file ----------
   Su claude.ai queste capacità le dà l'ambiente (claude.use); qui le si fornisce con lo stesso contratto:
   sample(prompt, {onText:({text})=>…}) richiama onText con il testo accumulato, e alla fine lo restituisce.
   La chiave API resta nel localStorage di questo browser; le richieste vanno direttamente ad Anthropic
   con l'SDK ufficiale (app/vendor/, copiato sul sito: nessuna richiesta a CDN). */
const OKU_CLAUDE=(function(){
  const key=()=>{ try{ return localStorage.getItem("oku_api_key")||""; }catch(e){ return ""; } };
  let mod=null;
  async function sample(prompt,opts){
    if(!key()){ const e=new Error("chiave assente"); e.code="not_granted"; throw e; }
    if(!mod) mod=await import("./vendor/anthropic-sdk-1.8.0.mjs");
    const Anthropic=mod.default||mod.Anthropic;
    const client=new Anthropic({apiKey:key(),dangerouslyAllowBrowser:true});
    try{
      /* risposte brevi e immediate: sforzo basso; se una richiesta viene rifiutata, il server
         ripiega su un altro modello da sé (fallbacks: "default") */
      const stream=client.beta.messages.stream({model:"claude-opus-5-5",max_tokens:4000,
        output_config:{effort:"low"},betas:["server-side-fallback-2026-07-01"],fallbacks:"default",
        messages:[{role:"user",content:String(prompt)}]});
      let text="";
      stream.on("text",d=>{ text+=d; if(opts&&opts.onText) opts.onText({text}); });
      const msg=await stream.finalMessage();
      if(msg.stop_reason==="refusal"&&!text){ text="Claude ha preferito non rispondere a questa richiesta.";
        if(opts&&opts.onText) opts.onText({text}); }
      return text;
    }catch(e){
      if(Anthropic.RateLimitError&&e instanceof Anthropic.RateLimitError) e.code="rate_limited";
      else if((Anthropic.AuthenticationError&&e instanceof Anthropic.AuthenticationError)||
              (Anthropic.PermissionDeniedError&&e instanceof Anthropic.PermissionDeniedError)) e.code="not_granted";
      throw e;
    }
  }
  return {key,has:()=>!!key(),sample};
})();
const OKU_DOWNLOADS={save({filename,data}){
  const url=URL.createObjectURL(new Blob([data],{type:"application/json"}));
  const a=document.createElement("a"); a.href=url; a.download=filename;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),4000);
  return Promise.resolve(); }};
function OKU_LOCALE(n){
  if(n==="sample") return OKU_CLAUDE.has()?OKU_CLAUDE.sample:null;
  if(n==="downloads") return OKU_DOWNLOADS;
  return null;
}
