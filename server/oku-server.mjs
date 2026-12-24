/* Oku — il server: gli account (accesso, ruoli, progressi) e il 文通 (la corrispondenza con un amico giapponese).
   © 2026 Giorgio Berti — tutti i diritti riservati.

   Solo Node (≥ 22.13), nessuna libreria esterna: node:http, node:sqlite, node:crypto.
   Avvio:   node server/oku-server.mjs            (porta 8787, database server/dati/oku.sqlite)
   Account: node server/oku-server.mjs crea-account --accesso EMAIL_O_NOME --nome "Nome" --ruolo admin|studente
              [--profilo file.json] [--sito https://…/oku/]   → stampa il link di attivazione (la password la sceglie
              chi lo apre); node server/oku-server.mjs elenca-account
              node server/oku-server.mjs nuovo-link --accesso EMAIL_O_NOME [--sito …]   → un nuovo link per un account che c'è già
              (link scaduto o password dimenticata): i progressi restano, le sessioni aperte si chiudono
   Variabili: OKU_PORTA, OKU_DB, OKU_ORIGINI (origini ammesse, separate da virgola), OKU_PROXY=1 (solo se davanti c'è un
              proxy che scrive X-Forwarded-For: senza, quell'intestazione si ignora perché chiunque può inventarla)

   Account: accesso (email o nome), nome, ruolo, password protetta con scrypt (sale casuale), progressi dell'app.
   文通: il nome scelto, il ruolo, i legami fra studente e amico, i messaggi; la chiave è casuale.
   Di ogni chiave e codice il server tiene solo l'impronta (SHA-256). Nessun indirizzo IP nel database. */
import http from "node:http";
import {DatabaseSync} from "node:sqlite";
import {randomBytes, createHash, scryptSync, timingSafeEqual} from "node:crypto";
import {readFileSync} from "node:fs";
import {mkdirSync} from "node:fs";
import {dirname, join} from "node:path";
import {fileURLToPath} from "node:url";

const QUI = dirname(fileURLToPath(import.meta.url));
const PORTA = +(process.env.OKU_PORTA || process.env.PORT || 8787);
const DB = process.env.OKU_DB || join(QUI, "dati", "oku.sqlite");
const ORIGINI = (process.env.OKU_ORIGINI ||
  "https://tempelhof93.github.io,http://127.0.0.1:8765,http://localhost:8765").split(",").map(s => s.trim()).filter(Boolean);
const MAX_CORPO = 16 * 1024, MAX_TESTO = 2000, MAX_NOME = 40, INVITO_GIORNI = 7;

if (DB !== ":memory:") mkdirSync(dirname(DB), {recursive: true});
const db = new DatabaseSync(DB);
db.exec(`
  PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
  CREATE TABLE IF NOT EXISTS utenti(id TEXT PRIMARY KEY, nome TEXT NOT NULL, ruolo TEXT NOT NULL CHECK(ruolo IN ('studente','amico')),
    chiave TEXT NOT NULL UNIQUE, creato INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS inviti(codice TEXT PRIMARY KEY, da TEXT NOT NULL REFERENCES utenti(id) ON DELETE CASCADE,
    creato INTEGER NOT NULL, usato INTEGER);
  CREATE TABLE IF NOT EXISTS legami(id TEXT PRIMARY KEY, studente TEXT NOT NULL REFERENCES utenti(id) ON DELETE CASCADE,
    amico TEXT NOT NULL REFERENCES utenti(id) ON DELETE CASCADE, creato INTEGER NOT NULL, UNIQUE(studente, amico));
  CREATE TABLE IF NOT EXISTS voci(id TEXT PRIMARY KEY, legame TEXT NOT NULL REFERENCES legami(id) ON DELETE CASCADE,
    autore TEXT NOT NULL REFERENCES utenti(id) ON DELETE CASCADE, tipo TEXT NOT NULL CHECK(tipo IN ('frase','domanda','parola')),
    testo TEXT NOT NULL, rif TEXT, creato INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS risposte(id TEXT PRIMARY KEY, voce TEXT NOT NULL REFERENCES voci(id) ON DELETE CASCADE,
    autore TEXT NOT NULL REFERENCES utenti(id) ON DELETE CASCADE, testo TEXT NOT NULL DEFAULT '', giudizio TEXT,
    nota TEXT NOT NULL DEFAULT '', creato INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS account(id TEXT PRIMARY KEY, accesso TEXT NOT NULL UNIQUE, nome TEXT NOT NULL,
    ruolo TEXT NOT NULL CHECK(ruolo IN ('admin','studente')), password TEXT, attivazione TEXT UNIQUE, scade INTEGER,
    creato INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS sessioni(chiave TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES account(id) ON DELETE CASCADE,
    creato INTEGER NOT NULL, usato INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS progressi(account TEXT PRIMARY KEY REFERENCES account(id) ON DELETE CASCADE,
    dati TEXT NOT NULL, aggiornato INTEGER NOT NULL);
  CREATE INDEX IF NOT EXISTS voci_legame ON voci(legame, creato);
  CREATE INDEX IF NOT EXISTS risposte_voce ON risposte(voce, creato);
`);
const q = sql => db.prepare(sql);

/* ---------- strumenti ---------- */
const nuovoId = () => randomBytes(9).toString("base64url");
const impronta = s => createHash("sha256").update(s).digest("hex");
const ora = () => Date.now();
const ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";             /* senza 0/O e 1/I: si dettano senza equivoci */
const codice = () => [...randomBytes(10)].map(b => ALFABETO[b % ALFABETO.length]).join("");
const pulisci = (s, max) => String(s ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "").trim().slice(0, max);
const GIUDIZI = new Set(["自然", "不自然", "古い", "硬い"]);

class Errore extends Error { constructor(stato, msg) { super(msg); this.stato = stato; } }

/* un limite semplice per chiave e per minuto, perché nessuno possa riempire il database */
const conti = new Map();
function limite(chi, max = 60) {
  const m = Math.floor(ora() / 60000), k = chi + ":" + m, n = (conti.get(k) || 0) + 1;
  conti.set(k, n);
  if (conti.size > 5000) for (const x of conti.keys()) if (!x.endsWith(":" + m)) conti.delete(x);   /* via solo i minuti passati */
  if (n > max) throw new Errore(429, "troppe richieste: riprova fra un minuto");
}

/* ---------- eventi in tempo reale (Server-Sent Events) ---------- */
const ascolti = new Map();                                       /* id utente → insieme di risposte aperte */
function avvisa(ids, evento) {
  const riga = "data: " + JSON.stringify(evento) + "\n\n";
  for (const id of new Set(ids)) for (const res of ascolti.get(id) || []) res.write(riga);
}
setInterval(() => { for (const s of ascolti.values()) for (const res of s) res.write(": ancora qui\n\n"); }, 25000).unref();

/* ---------- lettura delle richieste ---------- */
function corpo(req, max = MAX_CORPO) {
  return new Promise((ok, ko) => {
    let n = 0; const parti = [];
    req.on("data", c => { n += c.length; if (n > max) { ko(new Errore(413, "richiesta troppo grande")); req.destroy(); } else parti.push(c); });
    req.on("end", () => { if (!n) return ok({}); try { ok(JSON.parse(Buffer.concat(parti).toString("utf8"))); } catch { ko(new Errore(400, "JSON non valido")); } });
    req.on("error", ko);
  });
}
function utente(req) {
  const h = req.headers.authorization || "", m = /^Bearer ([A-Za-z0-9_-]{20,})$/.exec(h);
  if (!m) throw new Errore(401, "manca la chiave");
  const u = q("SELECT id, nome, ruolo FROM utenti WHERE chiave=?").get(impronta(m[1]));
  if (!u) throw new Errore(401, "chiave non valida");
  return u;
}
function legameDi(u, id) {
  const l = q("SELECT * FROM legami WHERE id=?").get(id);
  if (!l || (l.studente !== u.id && l.amico !== u.id)) throw new Errore(404, "legame non trovato");
  return l;
}
const altroDi = (l, u) => l.studente === u.id ? l.amico : l.studente;

function legamiDi(u) {
  return q(`SELECT l.id, l.creato, x.id AS aid, x.nome AS anome, x.ruolo AS aruolo,
      (SELECT MAX(t) FROM (SELECT MAX(v.creato) t FROM voci v WHERE v.legame=l.id
        UNION ALL SELECT MAX(r.creato) FROM risposte r JOIN voci v ON v.id=r.voce WHERE v.legame=l.id)) AS ultimo
    FROM legami l JOIN utenti x ON x.id = CASE WHEN l.studente=? THEN l.amico ELSE l.studente END
    WHERE l.studente=? OR l.amico=? ORDER BY COALESCE(ultimo, l.creato) DESC`).all(u.id, u.id, u.id)
    .map(r => ({id: r.id, creato: r.creato, ultimo: r.ultimo || r.creato, altro: {id: r.aid, nome: r.anome, ruolo: r.aruolo}}));
}
function vociDi(legame) {
  const voci = q("SELECT id, autore, tipo, testo, rif, creato FROM voci WHERE legame=? ORDER BY creato DESC LIMIT 200").all(legame);
  const rs = q(`SELECT r.id, r.voce, r.autore, r.testo, r.giudizio, r.nota, r.creato FROM risposte r JOIN voci v ON v.id=r.voce
    WHERE v.legame=? ORDER BY r.creato`).all(legame);
  const per = {}; for (const r of rs) (per[r.voce] ||= []).push({...r});
  return voci.map(v => ({...v, rif: v.rif ? JSON.parse(v.rif) : null, risposte: per[v.id] || []}));
}

/* ---------- le strade ---------- */
const strade = [];
const strada = (metodo, schema, fn) => strade.push([metodo, new RegExp("^" + schema.replace(/:(\w+)/g, "(?<$1>[A-Za-z0-9_-]+)") + "$"), fn]);

strada("GET", "/api/stato", () => ({ok: true, nome: "Oku 文通", versione: 1}));

strada("POST", "/api/registra", async (req, _p, ip) => {
  limite("reg:" + ip, 10);
  const b = await corpo(req), nome = pulisci(b.nome, MAX_NOME), ruolo = b.ruolo;
  if (!nome) throw new Errore(400, "serve un nome");
  if (ruolo !== "studente" && ruolo !== "amico") throw new Errore(400, "ruolo non valido");
  const id = nuovoId(), chiave = randomBytes(32).toString("base64url");
  q("INSERT INTO utenti(id,nome,ruolo,chiave,creato) VALUES(?,?,?,?,?)").run(id, nome, ruolo, impronta(chiave), ora());
  return {id, nome, ruolo, chiave};
});

strada("GET", "/api/io", req => { const u = utente(req); return {...u, legami: legamiDi(u)}; });

strada("PATCH", "/api/io", async req => {
  const u = utente(req), b = await corpo(req), nome = pulisci(b.nome, MAX_NOME);
  if (!nome) throw new Errore(400, "serve un nome");
  q("UPDATE utenti SET nome=? WHERE id=?").run(nome, u.id);
  avvisa(legamiDi(u).map(l => l.altro.id), {tipo: "legami"});
  return {ok: true};
});

strada("DELETE", "/api/io", req => {
  const u = utente(req), altri = legamiDi(u).map(l => l.altro.id);
  q("DELETE FROM utenti WHERE id=?").run(u.id);                  /* a cascata: inviti, legami, voci, risposte */
  avvisa(altri, {tipo: "legami"});
  return {ok: true};
});

strada("POST", "/api/inviti", req => {
  const u = utente(req); limite("inv:" + u.id, 20);
  const c = codice();
  q("INSERT INTO inviti(codice,da,creato) VALUES(?,?,?)").run(c, u.id, ora());
  return {codice: c, scade: ora() + INVITO_GIORNI * 864e5};
});

function invito(c) {
  const i = q("SELECT i.*, u.nome, u.ruolo FROM inviti i JOIN utenti u ON u.id=i.da WHERE codice=?").get(c);
  if (!i || i.usato || ora() - i.creato > INVITO_GIORNI * 864e5) throw new Errore(404, "invito scaduto o già usato");
  return i;
}
strada("GET", "/api/inviti/:c", (_r, p) => { const i = invito(p.c); return {da: {nome: i.nome, ruolo: i.ruolo}}; });

strada("POST", "/api/inviti/:c", (req, p) => {
  const u = utente(req), i = invito(p.c);
  if (i.da === u.id) throw new Errore(400, "è un tuo invito");
  if (i.ruolo === u.ruolo) throw new Errore(400, "un legame unisce uno studente e un amico");
  const studente = i.ruolo === "studente" ? i.da : u.id, amico = i.ruolo === "studente" ? u.id : i.da;
  let l = q("SELECT id FROM legami WHERE studente=? AND amico=?").get(studente, amico);
  if (!l) { l = {id: nuovoId()}; q("INSERT INTO legami(id,studente,amico,creato) VALUES(?,?,?,?)").run(l.id, studente, amico, ora()); }
  q("UPDATE inviti SET usato=? WHERE codice=?").run(ora(), p.c);
  avvisa([i.da, u.id], {tipo: "legami"});
  return {legame: l.id};
});

strada("DELETE", "/api/legami/:id", (req, p) => {
  const u = utente(req), l = legameDi(u, p.id);
  q("DELETE FROM legami WHERE id=?").run(l.id);
  avvisa([l.studente, l.amico], {tipo: "legami"});
  return {ok: true};
});

strada("GET", "/api/legami/:id/voci", (req, p) => { const u = utente(req); legameDi(u, p.id); return {voci: vociDi(p.id)}; });

strada("POST", "/api/legami/:id/voci", async (req, p) => {
  const u = utente(req), l = legameDi(u, p.id); limite("voce:" + u.id, 30);
  const b = await corpo(req), tipo = b.tipo, testo = pulisci(b.testo, MAX_TESTO);
  if (!["frase", "domanda", "parola"].includes(tipo)) throw new Errore(400, "tipo non valido");
  if (!testo) throw new Errore(400, "il testo è vuoto");
  let rif = null;
  if (b.rif && typeof b.rif === "object") rif = JSON.stringify(Object.fromEntries(Object.entries(b.rif).slice(0, 6)
    .map(([k, v]) => [pulisci(k, 12), pulisci(v, 200)])));
  const id = nuovoId(), t = ora();
  q("INSERT INTO voci(id,legame,autore,tipo,testo,rif,creato) VALUES(?,?,?,?,?,?,?)").run(id, l.id, u.id, tipo, testo, rif, t);
  avvisa([l.studente, l.amico], {tipo: "voce", legame: l.id, voce: id, da: u.id});
  return {id, creato: t};
});

strada("DELETE", "/api/voci/:id", (req, p) => {
  const u = utente(req), v = q("SELECT * FROM voci WHERE id=?").get(p.id);
  if (!v || v.autore !== u.id) throw new Errore(404, "voce non trovata");
  const l = q("SELECT * FROM legami WHERE id=?").get(v.legame);
  q("DELETE FROM voci WHERE id=?").run(v.id);
  avvisa([l.studente, l.amico], {tipo: "voce", legame: l.id});
  return {ok: true};
});

strada("POST", "/api/voci/:id/risposte", async (req, p) => {
  const u = utente(req), v = q("SELECT * FROM voci WHERE id=?").get(p.id);
  if (!v) throw new Errore(404, "voce non trovata");
  const l = legameDi(u, v.legame); limite("risp:" + u.id, 60);
  const b = await corpo(req), testo = pulisci(b.testo, MAX_TESTO), nota = pulisci(b.nota, MAX_TESTO);
  const giudizio = GIUDIZI.has(b.giudizio) ? b.giudizio : null;
  if (!testo && !nota && !giudizio) throw new Errore(400, "la risposta è vuota");
  const id = nuovoId(), t = ora();
  q("INSERT INTO risposte(id,voce,autore,testo,giudizio,nota,creato) VALUES(?,?,?,?,?,?,?)").run(id, v.id, u.id, testo, giudizio, nota, t);
  avvisa([l.studente, l.amico], {tipo: "risposta", legame: l.id, voce: v.id, da: u.id});
  return {id, creato: t};
});

/* gli eventi: la chiave arriva nell'intestazione, come per tutto il resto (mai nell'indirizzo) */
strada("GET", "/api/eventi", (req, _p, _ip, res) => {
  const u = utente(req);
  res.writeHead(200, {"Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-store", "Connection": "keep-alive",
    "X-Accel-Buffering": "no"});
  res.write("retry: 5000\n\n");
  if (!ascolti.has(u.id)) ascolti.set(u.id, new Set());
  ascolti.get(u.id).add(res);
  req.on("close", () => { const s = ascolti.get(u.id); if (s) { s.delete(res); if (!s.size) ascolti.delete(u.id); } });
  return undefined;                                               /* la risposta resta aperta */
});

/* ---------- gli account: accesso con password, ruoli, progressi ---------- */
const MAX_PROGRESSI = 4 * 1024 * 1024, SESSIONE_GIORNI = 180, ATTIVAZIONE_GIORNI = 14;
const normaAccesso = s => pulisci(s, 120).toLowerCase();
function hashPw(pw) { const sale = randomBytes(16); return sale.toString("hex") + ":" + scryptSync(pw, sale, 64).toString("hex"); }
function pwGiusta(pw, salvata) {
  if (!salvata) return false;
  const [s, h] = salvata.split(":"), atteso = Buffer.from(h, "hex");
  const dato = scryptSync(pw, Buffer.from(s, "hex"), 64);
  return dato.length === atteso.length && timingSafeEqual(dato, atteso);
}
function apriSessione(acc) {
  const chiave = randomBytes(32).toString("base64url"), t = ora();
  q("INSERT INTO sessioni(chiave,account,creato,usato) VALUES(?,?,?,?)").run(impronta(chiave), acc.id, t, t);
  return {chiave, account: {accesso: acc.accesso, nome: acc.nome, ruolo: acc.ruolo}};
}
function conto(req) {
  const m = /^Bearer ([A-Za-z0-9_-]{20,})$/.exec(req.headers.authorization || "");
  if (!m) throw new Errore(401, "serve l'accesso");
  const s = q("SELECT s.chiave, s.usato, a.* FROM sessioni s JOIN account a ON a.id=s.account WHERE s.chiave=?").get(impronta(m[1]));
  if (!s || ora() - s.usato > SESSIONE_GIORNI * 864e5) throw new Errore(401, "sessione scaduta: accedi di nuovo");
  if (ora() - s.usato > 36e5) q("UPDATE sessioni SET usato=? WHERE chiave=?").run(ora(), s.chiave);
  return s;
}
function nuovoAccount(accesso, nome, ruolo, profilo) {
  accesso = normaAccesso(accesso); nome = pulisci(nome, MAX_NOME);
  if (!accesso || !nome) throw new Errore(400, "servono accesso e nome");
  if (ruolo !== "admin" && ruolo !== "studente") throw new Errore(400, "ruolo non valido");
  if (q("SELECT 1 FROM account WHERE accesso=?").get(accesso)) throw new Errore(409, "esiste già un account con questo accesso");
  const id = nuovoId(), c = codice() + codice(), t = ora();
  q("INSERT INTO account(id,accesso,nome,ruolo,attivazione,scade,creato) VALUES(?,?,?,?,?,?,?)")
    .run(id, accesso, nome, ruolo, impronta(c), t + ATTIVAZIONE_GIORNI * 864e5, t);
  if (profilo) q("INSERT INTO progressi(account,dati,aggiornato) VALUES(?,?,?)").run(id, JSON.stringify(profilo), t);
  return {id, accesso, nome, ruolo, codice: c};
}
function attivazione(c) {
  const a = q("SELECT * FROM account WHERE attivazione=?").get(impronta(String(c)));
  if (!a || ora() > a.scade) throw new Errore(404, "link di attivazione scaduto o già usato");
  return a;
}

strada("GET", "/api/account/attivazione/:c", (_r, p) => { const a = attivazione(p.c); return {nome: a.nome, accesso: a.accesso}; });

strada("POST", "/api/account/attiva", async (req, _p, ip) => {
  limite("att:" + ip, 10);
  const b = await corpo(req), a = attivazione(b.codice), pw = String(b.password || "");
  if (pw.length < 8) throw new Errore(400, "la password deve avere almeno 8 caratteri");
  q("UPDATE account SET password=?, attivazione=NULL, scade=NULL WHERE id=?").run(hashPw(pw), a.id);
  q("DELETE FROM sessioni WHERE account=?").run(a.id);            /* con un link nuovo, i vecchi accessi non valgono più */
  return apriSessione(a);
});

strada("POST", "/api/account/accedi", async (req, _p, ip) => {
  limite("acc:" + ip, 10);
  const b = await corpo(req);
  limite("chi:" + normaAccesso(b.accesso), 10);                   /* anche per account: cambiare indirizzo non basta */
  const a = q("SELECT * FROM account WHERE accesso=?").get(normaAccesso(b.accesso));
  if (!a || !pwGiusta(String(b.password || ""), a.password)) throw new Errore(401, "accesso o password non corretti");
  return apriSessione(a);
});

strada("POST", "/api/account/esci", req => {
  const s = conto(req); q("DELETE FROM sessioni WHERE chiave=?").run(s.chiave); return {ok: true};
});

strada("GET", "/api/account/io", req => { const s = conto(req); return {accesso: s.accesso, nome: s.nome, ruolo: s.ruolo}; });

strada("POST", "/api/account/password", async req => {
  const s = conto(req), b = await corpo(req), pw = String(b.nuova || "");
  if (!pwGiusta(String(b.attuale || ""), s.password)) throw new Errore(401, "la password attuale non è corretta");
  if (pw.length < 8) throw new Errore(400, "la password deve avere almeno 8 caratteri");
  q("UPDATE account SET password=? WHERE id=?").run(hashPw(pw), s.id);
  q("DELETE FROM sessioni WHERE account=? AND chiave<>?").run(s.id, s.chiave);   /* gli altri dispositivi riaccedono */
  return {ok: true};
});

strada("GET", "/api/account/progressi", req => {
  const s = conto(req), p = q("SELECT dati, aggiornato FROM progressi WHERE account=?").get(s.id);
  return p ? {dati: JSON.parse(p.dati), aggiornato: p.aggiornato} : {dati: null, aggiornato: 0};
});

strada("PUT", "/api/account/progressi", async req => {
  const s = conto(req); limite("prog:" + s.id, 30);
  const b = await corpo(req, MAX_PROGRESSI);
  if (!b.dati || typeof b.dati !== "object") throw new Errore(400, "progressi mancanti");
  const t = Math.min(+b.aggiornato || ora(), ora() + 60000);
  q("INSERT INTO progressi(account,dati,aggiornato) VALUES(?,?,?) ON CONFLICT(account) DO UPDATE SET dati=excluded.dati, aggiornato=excluded.aggiornato")
    .run(s.id, JSON.stringify(b.dati), t);
  return {aggiornato: t};
});

/* l'amministrazione: solo per il ruolo admin */
const admin = req => { const s = conto(req); if (s.ruolo !== "admin") throw new Errore(403, "solo per l'amministratore"); return s; };
strada("GET", "/api/admin/account", req => {
  admin(req);
  return {account: q(`SELECT a.accesso, a.nome, a.ruolo, a.creato, a.password IS NOT NULL AS attivo, p.aggiornato
    FROM account a LEFT JOIN progressi p ON p.account=a.id ORDER BY a.creato`).all().map(r => ({...r, attivo: !!r.attivo}))};
});
strada("POST", "/api/admin/account", async req => {
  admin(req); const b = await corpo(req, MAX_PROGRESSI);
  const a = nuovoAccount(b.accesso, b.nome, b.ruolo, b.profilo && typeof b.profilo === "object" ? b.profilo : null);
  return {accesso: a.accesso, nome: a.nome, ruolo: a.ruolo, codice: a.codice};
});

/* ---------- da riga di comando: creare ed elencare gli account ---------- */
function argomento(nome) { const i = process.argv.indexOf("--" + nome); return i > 0 ? process.argv[i + 1] : undefined; }
const comando = process.argv[2];
if (comando === "crea-account") {
  const f = argomento("profilo");
  const a = nuovoAccount(argomento("accesso"), argomento("nome"), argomento("ruolo") || "studente",
    f ? JSON.parse(readFileSync(f, "utf8")) : null);
  const sito = (argomento("sito") || "https://tempelhof93.github.io/oku/").replace(/#.*$/, "");
  console.log(`account creato: ${a.nome} (${a.ruolo}) — accesso: ${a.accesso}`);
  console.log(`link di attivazione (vale ${ATTIVAZIONE_GIORNI} giorni, una volta sola): ${sito}#attiva-${a.codice}`);
  process.exit(0);
}
if (comando === "nuovo-link") {
  const a = q("SELECT * FROM account WHERE accesso=?").get(normaAccesso(argomento("accesso")));
  if (!a) { console.error("nessun account con questo accesso"); process.exit(1); }
  const c = codice() + codice();
  q("UPDATE account SET attivazione=?, scade=? WHERE id=?").run(impronta(c), ora() + ATTIVAZIONE_GIORNI * 864e5, a.id);
  const sito = (argomento("sito") || "https://tempelhof93.github.io/oku/").replace(/#.*$/, "");
  console.log(`nuovo link per ${a.nome} (vale ${ATTIVAZIONE_GIORNI} giorni, una volta sola): ${sito}#attiva-${c}`);
  process.exit(0);
}
if (comando === "elenca-account") {
  for (const r of q("SELECT accesso, nome, ruolo, password IS NOT NULL AS attivo FROM account ORDER BY creato").all())
    console.log(`${r.ruolo.padEnd(8)} ${r.nome.padEnd(20)} ${r.accesso}  ${r.attivo ? "attivo" : "da attivare"}`);
  process.exit(0);
}

/* ---------- il server ---------- */
const server = http.createServer(async (req, res) => {
  const origine = req.headers.origin;
  if (origine && ORIGINI.includes(origine)) {
    res.setHeader("Access-Control-Allow-Origin", origine);
    res.setHeader("Vary", "Origin");
    res.setHeader("Access-Control-Allow-Headers", "Authorization, Content-Type");
    res.setHeader("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS");
    res.setHeader("Access-Control-Max-Age", "600");
  }
  res.setHeader("X-Content-Type-Options", "nosniff");
  if (req.method === "OPTIONS") { res.writeHead(204); return res.end(); }
  const url = new URL(req.url, "http://oku");
  /* dietro un proxy vale l'ultimo indirizzo, quello scritto dal proxy; i precedenti li può inventare chi chiama */
  const ip = (process.env.OKU_PROXY === "1" && String(req.headers["x-forwarded-for"] || "").split(",").pop().trim()) || req.socket.remoteAddress || "";
  try {
    limite("ip:" + ip, 300);
    for (const [metodo, re, fn] of strade) {
      const m = re.exec(url.pathname);
      if (!m || metodo !== req.method) continue;
      const out = await fn(req, m.groups || {}, ip, res);
      if (out === undefined) return;
      res.writeHead(200, {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"});
      return res.end(JSON.stringify(out));
    }
    throw new Errore(404, "strada sconosciuta");
  } catch (e) {
    const stato = e.stato || 500;
    if (stato === 500) console.error(e);
    if (!res.headersSent) res.writeHead(stato, {"Content-Type": "application/json; charset=utf-8"});
    res.end(JSON.stringify({errore: stato === 500 ? "errore del server" : e.message}));
  }
});
server.listen(PORTA, () => console.log(`Oku 文通: in ascolto su http://127.0.0.1:${PORTA} · database ${DB} · origini ${ORIGINI.join(" ")}`));
