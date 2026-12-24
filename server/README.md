# Oku — server del 文通

© 2026 Giorgio Berti — tutti i diritti riservati.

Il server della corrispondenza fra chi studia (lo studente, in italiano) e un amico giapponese (in giapponese).
Un solo file, `oku-server.mjs`: solo Node, senza librerie esterne, con un database SQLite.

## Avvio sul PC

```
node server/oku-server.mjs
```

Ascolta su `http://127.0.0.1:8787` e salva in `server/dati/oku.sqlite`; la cartella `dati/` non va nel repository.
Per provarlo con l'app: aprire Oku in locale (`python -m http.server 8765` dentro `app/`), profilo → 文通 →
«Server di prova» → `http://127.0.0.1:8787`.

Le prove automatiche (`scripts/prova_app.py`) avviano da sole un server in memoria su una porta libera e simulano
studente e amico in due browser.

Per usare Oku sul PC con il server basta un doppio clic su `scripts\oku-locale.cmd`: avvia server e sito e apre
il browser. Sul PC l'app usa da sola il server locale (`http://127.0.0.1:8787`).

## Account

```
node server/oku-server.mjs crea-account --accesso EMAIL_O_NOME --nome "Nome" --ruolo admin|studente \
     [--profilo profilo.json] [--sito http://127.0.0.1:8765/]
node server/oku-server.mjs elenca-account
node server/oku-server.mjs nuovo-link --accesso EMAIL_O_NOME [--sito http://127.0.0.1:8765/]
```

`nuovo-link` serve quando il link è scaduto o la password è dimenticata: i progressi restano.

`crea-account` stampa un **link di attivazione** (14 giorni, una volta sola): chi lo apre sceglie la password, che il
server conserva solo come impronta scrypt. `--profilo` è un JSON con i progressi di partenza (per esempio
`{"prof":{"name":"…","lv":5}}`). L'admin, una volta dentro, ha tutto sbloccato e crea altri account da
«Dati e dispositivi». Uscendo, i progressi restano nell'account e il browser torna pulito.

## Variabili

| variabile | valore predefinito | a cosa serve |
|---|---|---|
| `OKU_PORTA` (o `PORT`) | `8787` | la porta |
| `OKU_DB` | `server/dati/oku.sqlite` | il file del database (`:memory:` per le prove) |
| `OKU_ORIGINI` | `https://tempelhof93.github.io,http://127.0.0.1:8765,http://localhost:8765` | le pagine che possono usarlo (CORS) |
| `OKU_PROXY` | spenta | `1` solo dietro un proxy che scrive `X-Forwarded-For` (serve ai limiti per indirizzo) |

Serve Node 22.13 o più recente (per `node:sqlite`).

## Metterlo online

Qualunque hosting con Node e **un disco che resta** fra un riavvio e l'altro (il database è un file): un piccolo
VPS, oppure un servizio a container con un volume persistente. Dietro HTTPS: il sito è su https, e il browser non
permette di chiamare un server http da una pagina https.

1. Avviare il server (direttamente con Node, o con il `Dockerfile` di questa cartella) con il volume montato su
   `/app/server/dati`.
2. Scrivere l'indirizzo in `scripts/app_tomo.js` → `SERVER_PREDEFINITO`, e ripubblicare l'app
   (`python -I -X utf8 scripts/pubblica.py "…"`).
3. Aggiornare `app/PRIVACY.md` con il nome dell'hosting e il paese in cui stanno i dati.

## Cosa conserva

Il nome scelto, il ruolo, i legami, i messaggi. Nessuna email, password o indirizzo IP nel database; la chiave
di accesso è casuale e il server ne tiene solo l'impronta SHA-256. «Cancella il mio spazio» elimina tutto a cascata.
Limiti: 2000 caratteri per messaggio, richieste limitate per minuto, inviti validi 7 giorni e usabili una volta.

## Le strade

`GET /api/stato` · `POST /api/registra` · `GET|PATCH|DELETE /api/io` · `POST /api/inviti` ·
`GET|POST /api/inviti/:codice` · `DELETE /api/legami/:id` · `GET|POST /api/legami/:id/voci` · `DELETE /api/voci/:id` ·
`POST /api/voci/:id/risposte` · `GET /api/eventi` (Server-Sent Events, con la chiave nell'intestazione).

Account: `GET /api/account/attivazione/:codice` · `POST /api/account/attiva` · `POST /api/account/accedi` ·
`POST /api/account/esci` · `GET /api/account/io` · `POST /api/account/password` · `GET|PUT /api/account/progressi` ·
`GET|POST /api/admin/account` (solo admin).
