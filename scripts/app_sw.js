/* Oku — uso offline (service worker). © 2026 Giorgio Berti — tutti i diritti riservati.
   Generato da scripts/app_integra.py: __V__ è la versione della pagina.
   La pagina arriva dalla rete quando c'è (così gli aggiornamenti si vedono subito), altrimenti dalla copia salvata.
   Dati, font e icone: subito dalla copia salvata, aggiornata in sottofondo. Audio: salvato la prima volta che si ascolta.
   Nessuna richiesta verso altri siti passa di qui (GitHub, Anthropic). */
const V = "__V__";
const PAGINA = "oku-pagina-" + V, DATI = "oku-dati", AUDIO = "oku-audio";
const BASE = ["./", "index.html", "font/font.css", "icona.svg", "manifest.webmanifest", "dati/kanji.js", "dati/prefetture.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(PAGINA).then(c => c.addAll(BASE)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith("oku-pagina-") && k !== PAGINA).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
const salva = (cache, req, res) => { if (res && res.status === 200) cache.put(req, res.clone()).catch(() => {}); return res; };

self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET") return;
  const u = new URL(r.url);
  if (u.origin !== location.origin) return;
  const p = u.pathname;
  if (r.mode === "navigate" || p.endsWith("/index.html")) {
    e.respondWith(caches.open(PAGINA).then(c => fetch(r)
      .then(res => { if (res.status === 200) c.put("index.html", res.clone()).catch(() => {}); return res; })
      .catch(() => c.match("index.html").then(x => x || c.match("./")))));
    return;
  }
  if (p.includes("/audio/")) {
    e.respondWith(caches.open(AUDIO).then(c => c.match(r, {ignoreVary: true})
      .then(hit => hit || fetch(r).then(res => salva(c, r, res)))));
    return;
  }
  if (p.endsWith("/elenco.json")) return;            /* l'elenco dei dati: sempre dalla rete */
  /* i dati che la pagina legge all'avvio seguono la pagina: dalla rete se c'è */
  if (/\/dati\/(kanji|kanji-det|prefetture)\.js$/.test(p)) {
    e.respondWith(caches.open(DATI).then(c => fetch(r).then(res => salva(c, r, res))
      .catch(() => caches.match(r, {ignoreSearch: true}))));
    return;
  }
  if (/\/(dati|font|vendor)\//.test(p) || /\.(svg|png|webmanifest|md|json|css|js)$/.test(p)) {
    e.respondWith(caches.open(DATI).then(c => caches.match(r, {ignoreSearch: true}).then(hit => {
      const rete = fetch(r).then(res => salva(c, r, res)).catch(() => hit);
      return hit || rete;
    })));
  }
});
