"""Kigo (parole stagionali della poesia) dal Wikizionario giapponese, CC BY-SA 4.0.

Uso:  python -I -X utf8 scripts/kigo.py

Categorie 「日本語 季語 春/夏/秋/冬/新年」. Lettura: da JMdict se univoca; altrimenti dal titolo
della sezione di pronuncia della pagina (riga 「読み」 / modello {{ja-...|よみ}}); altrimenti nessuna.
Significato inglese da JMdict. Produce data/temi/kigo.json (stesso formato degli altri temi).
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
from temi import KANA_ONLY, OUT, S_JMD, level_for, load_jmd, load_levels, write_index  # noqa: E402

TODAY = date.today().isoformat()
S_JAWT = f"jawt:{TODAY}"
STAGIONI = ["春", "夏", "秋", "冬", "新年"]


def wt(**p) -> dict:
    p = {"format": "json", "formatversion": "2", **p}
    return json.loads(wiki._get("https://ja.wiktionary.org/w/api.php?" + urllib.parse.urlencode(p)))


def members(cat: str) -> list[str]:
    out, cont = [], {}
    while True:
        r = wt(action="query", list="categorymembers", cmtitle=f"カテゴリ:{cat}", cmlimit="500",
               cmnamespace="0", **cont)
        out += [m["title"] for m in r["query"]["categorymembers"]]
        if "continue" not in r:
            return out
        cont = r["continue"]


KANA_IN = re.compile(r"[ぁ-ゖー]{2,}")


def wt_readings(titles: list[str]) -> dict[str, str]:
    out = {}
    for i in range(0, len(titles), 40):
        ch = titles[i:i + 40]
        r = wt(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(ch))
        for p in r["query"]["pages"]:
            if p.get("missing"):
                continue
            txt = p["revisions"][0]["slots"]["main"]["content"]
            m = (re.search(r"\{\{ja-(?:noun|verb|adj|pos)[^}]*?\|([ぁ-ゖー]+)", txt)
                 or re.search(r"'''" + re.escape(p["title"]) + r"'''\s*[（(]\s*([ぁ-ゖー]+)", txt)
                 or re.search(r"読み[^\n]*?([ぁ-ゖー]{2,})", txt))
            if m:
                out[p["title"]] = m.group(1)
    return out


def main():
    words, by_form = load_jmd()
    kanji_lv, vocab_lv = load_levels()
    items = []
    for s in STAGIONI:
        titles = members(f"日本語 季語 {s}")
        readings = wt_readings(titles)
        print(f"{s}: {len(titles)}", flush=True)
        for t in titles:
            jm = [x for x in by_form.get(t, []) if any(k["text"] == t for k in x["kanji"]) or
                  any(k["text"] == t for k in x["kana"])]
            rd = list(dict.fromkeys(r["text"] for x in jm for r in x["kana"]
                                    if not x["kanji"] or "*" in r["appliesToKanji"] or t in r["appliesToKanji"]))
            if KANA_ONLY.match(t):
                kana, ksrc = t, "titolo"
            elif readings.get(t) and (not rd or readings[t] in rd):
                kana, ksrc = readings[t], S_JAWT + (" = " + S_JMD if readings[t] in rd else "")
            elif len(rd) == 1:
                kana, ksrc = rd[0], S_JMD
            else:
                kana, ksrc = None, None
            en = "; ".join(g["text"] for g in jm[0]["sense"][0]["gloss"]) if jm else ""
            ks, lv = level_for(t, kanji_lv)
            items.append({"ja": t, "kana": kana, "kana_src": ksrc, "stagione": s, "en": en, "it_rif": "",
                          "jmd_id": jm[0]["id"] if jm else None, "kanji": ks, "lv_lettura": lv,
                          "lv_parola": vocab_lv.get((t, kana)) if kana else None,
                          "wt": f"https://ja.wiktionary.org/wiki/{urllib.parse.quote(t)}",
                          "testo_ja": "", "src": S_JAWT})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "kigo.json").write_text(json.dumps({"tema": "kigo", "generato": TODAY, "lessico_jmdict": [],
                                               "voci_wikipedia": [], "voci_wikizionario": items},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"kigo: {len(items)}, con lettura {sum(1 for x in items if x['kana'])}, con inglese {sum(1 for x in items if x['en'])}")
    write_index()


if __name__ == "__main__":
    main()
