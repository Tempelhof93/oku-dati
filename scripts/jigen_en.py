"""Origine dei kanji dal Wikizionario inglese, per i kanji che il Wikizionario giapponese non spiega.

Uso:  python -I -X utf8 scripts/jigen_en.py      (dopo jigen.py; lento: una pagina ogni 3 s, con cache)

Il Wikizionario inglese scrive l'origine dei caratteri nella sezione «Glyph origin» (di solito sotto «Chinese»),
con modelli come {{Han compound}} che solo il motore del wiki sa rendere. Per non ricostruirli a mano si usa il
testo già reso dall'API TextExtracts (una pagina per richiesta) e se ne prende la sezione «Glyph origin».
Il testo resta in inglese: è materiale di studio, non una glossa italiana. Licenza CC BY-SA 4.0.
Scrive sources/wiktionary/origine-en.json  {kanji: {testo, url, estratto}}; jigen.py lo usa come seconda fonte.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402
from build import load_waller_kanji  # noqa: E402
from temi import kanji_fuori_liste  # noqa: E402
from vocabolario import kanji_oltre  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sources" / "wiktionary" / "origine-en.json"
TODAY = date.today().isoformat()


def wt_en(**p) -> dict:
    p = {"format": "json", "formatversion": "2", "maxlag": "5", **p}
    return json.loads(wiki._get("https://en.wiktionary.org/w/api.php?" + urllib.parse.urlencode(p)))


def glyph_origin(text: str) -> str:
    """La prima sezione «Glyph origin» del testo reso (formato a titoli wiki: == … ==)."""
    m = re.search(r"^=+\s*Glyph origin\s*=+\s*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"^=+\s*[^=\n]+=+\s*$", rest, re.M)
    body = (rest[:end.start()] if end else rest).strip()
    body = re.sub(r"\n{2,}", "\n", body)
    return body[:1500]


def main():
    jp = ROOT / "data" / "kanji-origine.js"
    t = jp.read_text(encoding="utf-8")
    have = set(json.loads("{" + t.split("Object.assign(globalThis.KJ_ORIGINE || {}, {\n", 1)[1].rsplit("\n});", 1)[0]
                          + "}"))
    chars = sorted((set(load_waller_kanji()) | set(kanji_fuori_liste()) | kanji_oltre()) - have)
    prev = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    out = prev.get("origini", {})
    todo = [c for c in chars if c not in out and c not in prev.get("senza", [])]
    senza = set(prev.get("senza", []))
    print(f"kanji senza origine giapponese: {len(chars)} · da cercare: {len(todo)}", flush=True)
    for i, c in enumerate(todo, 1):
        r = wt_en(action="query", prop="extracts", explaintext="1", exsectionformat="wiki", titles=c,
                     redirects="1")
        pages = r["query"].get("pages", [])
        txt = (pages[0].get("extract") or "") if pages else ""
        g = glyph_origin(txt)
        if g:
            out[c] = {"testo": g, "url": "https://en.wiktionary.org/wiki/" + urllib.parse.quote(c), "estratto": TODAY}
        else:
            senza.add(c)
        if i % 50 == 0:
            print(f"  {i}/{len(todo)} · trovate {len(out)}", flush=True)
            OUT.write_text(json.dumps({"origini": out, "senza": sorted(senza)}, ensure_ascii=False, indent=0),
                           encoding="utf-8")
    OUT.write_text(json.dumps({"fonte": "en.wiktionary.org (TextExtracts)", "licenza": "CC BY-SA 4.0",
                               "origini": out, "senza": sorted(senza)}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"origini inglesi: {len(out)} · senza sezione: {len(senza)}")


if __name__ == "__main__":
    main()
