"""Indice dell'audio: registrazioni umane su Wikimedia Commons per le parole del vocabolario.

Uso:  python -I -X utf8 scripts/audio.py

Fonti: Category:Lingua Libre pronunciation-jpn e Category:Japanese pronunciation (file del Wikizionario).
Regola: una registrazione vale per una parola solo se è della STESSA scrittura (una registrazione di
«はし» non dice se è 橋 o 箸, che hanno accento diverso); per le parole in soli kana vale la scrittura in kana.
Licenza e autore vengono letti per ogni file dai metadati di Commons (non presunti).
Non scarica l'audio: scrive data/audio/indice.json con URL, licenza, autore, peso.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import urllib.parse
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "audio"
OK_LICENZE = re.compile(r"CC BY(-SA)? [234]|CC0|Public domain|PD", re.I)


def cm(**p) -> dict:
    p = {"format": "json", "formatversion": "2", **p}
    return json.loads(wiki._get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p)))


def members(cat: str, depth: int = 0) -> list[str]:
    out, cats, seen = [], [(cat, 0)], set()
    while cats:
        c, d = cats.pop()
        if c in seen:
            continue
        seen.add(c)
        cont = {}
        while True:
            r = cm(action="query", list="categorymembers", cmtitle=f"Category:{c}", cmlimit="500",
                   cmtype="file|subcat", **cont)
            for m in r["query"]["categorymembers"]:
                if m["ns"] == 14 and d < depth:
                    cats.append((m["title"].split(":", 1)[1], d + 1))
                elif m["ns"] == 6:
                    out.append(m["title"])
            if "continue" not in r:
                break
            cont = r["continue"]
    return out


def word_of(title: str) -> str | None:
    m = re.match(r"File:LL-Q\d+ \(jpn\)-[^-]+-(.+)\.(wav|ogg|flac|mp3|oga|opus)$", title)
    if m:
        return m.group(1)
    m = re.match(r"File:Ja-(.+?)(?:-\d+)?\.(ogg|oga|wav|mp3|opus|flac)$", title, re.I)
    return m.group(1) if m else None


def vocab() -> list[tuple[str, str, int | str]]:
    """(scrittura, lettura, livello); per l'estensione il livello è "est-N3" ecc. (stimato)."""
    from vocabolario import tutte
    return [(k, r, (f"est-N{n}" if n else "est-oltre") if est else n) for k, r, n, est in tutte()]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    titles = members("Lingua Libre pronunciation-jpn") + members("Japanese pronunciation", depth=1)
    by_word = {}
    for t in titles:
        w = word_of(t)
        if w:
            by_word.setdefault(w, t)   # una registrazione per parola (la prima)
    words = vocab()
    want = {}
    for k, r, n in words:
        t = by_word.get(k)            # stessa scrittura; per le parole in kana k == r
        if t:
            want[f"{k}|{r}"] = (t, n)
    # metadati: licenza, autore, URL, peso (50 file per richiesta)
    files = sorted({t for t, _ in want.values()})
    meta = {}
    for i in range(0, len(files), 50):
        r = cm(action="query", prop="imageinfo", iiprop="url|size|extmetadata", titles="|".join(files[i:i + 50]))
        for p in r["query"]["pages"]:
            ii = (p.get("imageinfo") or [{}])[0]
            em = ii.get("extmetadata", {})
            meta[p["title"]] = {"url": ii.get("url"), "byte": ii.get("size"),
                                "licenza": em.get("LicenseShortName", {}).get("value", ""),
                                "autore": re.sub(r"<[^>]+>", "", em.get("Artist", {}).get("value", "")).strip()}
    parole, lic, skip = {}, Counter(), Counter()
    for kr, (t, n) in want.items():
        m = meta.get(t, {})
        if not OK_LICENZE.search(m.get("licenza", "")):
            skip[m.get("licenza") or "sconosciuta"] += 1
            continue
        lic[m["licenza"]] += 1
        parole[kr] = {"file": t, "url": m["url"], "licenza": m["licenza"], "autore": m["autore"], "byte": m["byte"],
                      "lv": n, "src": f"commons:{date.today().isoformat()}"}
    tot = Counter(n for _, _, n in words)
    cov = Counter(v["lv"] for v in parole.values())
    (OUT / "indice.json").write_text(json.dumps({"generato": date.today().isoformat(), "parole": parole},
                                                ensure_ascii=False, indent=0), encoding="utf-8")
    peso = sum(v["byte"] or 0 for v in parole.values())
    L = ["# Audio — indice delle registrazioni umane (Wikimedia Commons)\n",
         f"File esaminati: {len(titles)} · parole registrate: {len(by_word)} · agganciate al vocabolario: "
         f"{len(parole)} · peso dei file originali: {peso / 2**20:.0f} MB (WAV/OGG, da convertire).\n",
         "| livello | parole | con audio |", "|---|---|---|"]
    L += [f"| N{n} | {tot[n]} | {cov[n]} ({100 * cov[n] / tot[n]:.0f}%) |" for n in (5, 4, 3, 2, 1)]
    est = [x for x in tot if isinstance(x, str)]
    L += [f"| {x} (estensione) | {tot[x]} | {cov[x]} ({100 * cov[x] / tot[x]:.0f}%) |" for x in sorted(est)]
    L.append(f"\nLicenze: {dict(lic)}. Escluse per licenza non compatibile: {dict(skip) or 'nessuna'}.")
    L.append("Regola: stessa scrittura della parola (niente registrazioni in kana per parole con kanji: "
             "gli omofoni hanno accenti diversi).")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
