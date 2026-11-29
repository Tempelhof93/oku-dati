"""Client minimo e cortese per Wikipedia (MediaWiki API) e Wikidata (SPARQL).

- User-Agent generico, senza dati personali.
- Richieste in serie, con pausa, `maxlag` e ritentativi con attesa crescente.
- Ogni risposta finisce in cache in work/http/ (rilanci gratuiti, nessun carico ripetuto sui server).
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work" / "http"
UA = "oku-data/1.0 (personal non-commercial language-study app; python-urllib)"
PAUSE = 3.0
_last = 0.0


def _get(url: str, accept: str = "application/json") -> bytes:
    global _last
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".bin")
    if key.exists():
        return key.read_bytes()
    for attempt in range(6):
        wait = PAUSE - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if accept == "application/json" and b'"maxlag"' in data[:300]:
                raise urllib.error.HTTPError(url, 503, "maxlag", {}, None)
            key.write_bytes(data)
            return data
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as e:
            code = getattr(e, "code", None)
            if code in (400, 404):
                raise
            ra = getattr(e, "headers", None) and e.headers.get("Retry-After")
            delay = int(ra) if ra and str(ra).isdigit() else min(120, 10 * 2 ** attempt)
            print(f"  [rete] {type(e).__name__} {code or ''}: riprovo tra {delay}s", flush=True)
            time.sleep(delay)
    raise RuntimeError(f"rinuncio dopo 6 tentativi: {url}")


def api(lang: str, **params) -> dict:
    params = {"format": "json", "formatversion": "2", "maxlag": "5", **params}
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    return json.loads(_get(url))


def api_wd(**params) -> dict:
    params = {"format": "json", "maxlag": "5", **params}
    return json.loads(_get("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(params)))


def api_all(lang: str, cont_key: str, **params) -> list[dict]:
    """Segue `continue` e restituisce tutte le pagine di risultati."""
    out, cont = [], {}
    while True:
        r = api(lang, **params, **cont)
        out.append(r)
        if "continue" not in r:
            return out
        cont = r["continue"]


def sparql(query: str) -> list[dict]:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": query, "format": "json"})
    r = json.loads(_get(url, "application/sparql-results+json"))
    return [{k: v["value"] for k, v in b.items()} for b in r["results"]["bindings"]]


def category_members(lang: str, cat: str, depth: int = 1, ns: str = "0") -> dict[str, list[str]]:
    """Titoli delle pagine in una categoria (e sottocategorie fino a `depth`). titolo -> [categorie]."""
    seen_cats, pages, frontier = set(), {}, [(cat, 0)]
    while frontier:
        c, d = frontier.pop(0)
        if c in seen_cats:
            continue
        seen_cats.add(c)
        for r in api_all(lang, "cmcontinue", action="query", list="categorymembers",
                         cmtitle=f"Category:{c}", cmlimit="500", cmtype="page|subcat"):
            for m in r["query"]["categorymembers"]:
                if m["ns"] == 14 and d < depth:
                    frontier.append((m["title"].split(":", 1)[1], d + 1))
                elif str(m["ns"]) == ns:
                    pages.setdefault(m["title"], []).append(c)
    return pages
