"""Testi classici da Wikisource giapponese (testi di pubblico dominio; piattaforma CC BY-SA 4.0).

Uso:  python -I -X utf8 scripts/classici.py

Produce data/classici/:
  hyakunin-isshu.json   100 poesie: testo, lettura (kana storici), kimariji, autore e lettura, antologia
  basho-haiku.json      haiku contenuti in おくのほそ道, con il passo in prosa che li precede
  testi.json            testi di lettura completi o incipit (方丈記, 徒然草, 枕草子, 古今集 仮名序, 般若心経…)
Ogni testo porta kanji usati e livello JLPT minimo per leggerlo (come in temi.py).
Nota: i classici usano grafia e kana storici (歴史的仮名遣, 旧字体): non vanno confrontati con le letture moderne.
"""
from __future__ import annotations

import html
import json
import re
import sys
import urllib.parse
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402
from temi import level_for, load_levels, variant_map  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "classici"
TODAY = date.today().isoformat()
S_WS = f"jaws:{TODAY}"
WS = "https://ja.wikisource.org/wiki/"

TESTI = [  # (pagina, titolo, autore, anno, modo) modo: wikitext | html
    ("方丈記 (國文大觀)", "方丈記", "鴨長明", "1212", "html"),
    ("徒然草 (國文大觀)", "徒然草", "吉田兼好", "1330 ca.", "html"),
    ("枕草子 (Wikisource)/第一段", "枕草子 第一段", "清少納言", "1000 ca.", "wikitext"),
    ("古今和歌集仮名序", "古今和歌集 仮名序", "紀貫之", "905 ca.", "wikitext"),
    ("般若心経", "般若心経 (漢訳)", "玄奘 (訳)", "649", "wikitext"),
    ("おくのほそ道", "おくのほそ道", "松尾芭蕉", "1702", "wikitext"),
]


def ws(**p) -> dict:
    p = {"format": "json", "formatversion": "2", "redirects": "1", **p}
    return json.loads(wiki._get("https://ja.wikisource.org/w/api.php?" + urllib.parse.urlencode(p)))


def clean_wikitext(w: str) -> str:
    w = re.sub(r"\{\{header.*?\n\}\}", "", w, flags=re.S)
    w = re.sub(r"\{\{r\|([^|}]+)\|[^}]*\}\}", r"\1", w)      # {{r|testo|nota}} -> testo
    w = w.replace("{{く}}", "〳〵").replace("{{ぐ}}", "〴〵")    # kunojiten
    w = re.sub(r"\{\{[^{}]*\}\}", "", w)
    w = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", w)
    w = re.sub(r"<[^>]+>", "", w)
    w = re.sub(r"^(==.*==|----|\*.*|Category:.*)$", "", w, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", w).strip()


def clean_html(h: str) -> str:
    h = re.sub(r"<(style|script)[^>]*>.*?</\1>", "", h, flags=re.S)
    h = re.sub(r'<span class="pagenum.*?</span>', "", h, flags=re.S)
    h = re.sub(r"<rt>.*?</rt>|<rp>.*?</rp>", "", h)
    h = re.sub(r"<br\s*/?>|</p>|</div>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h))
    t = "\n".join(l.rstrip() for l in t.splitlines())
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def annotate(text: str, kanji_lv: dict) -> dict:
    ks, lv = level_for(text, kanji_lv)
    vm = variant_map()
    antichi = {k: vm[k] for k in ks if k not in kanji_lv and k in vm}
    oltre = [k for k in ks if k not in kanji_lv and k not in vm]
    return {"kanji": ks, "lv_lettura": lv, "forme_antiche": antichi, "kanji_oltre_N1": oltre}


def hyakunin(kanji_lv) -> list[dict]:
    w = ws(action="parse", page="小倉百人一首", prop="wikitext")["parse"]["wikitext"]
    rows = w.split("\n|-")
    out = []
    for r in rows:
        m = re.search(r'<span id="([^"]+)">', r)
        cells = re.findall(r'^\|(?:style="[^"]*"\|)?(.*)$', r, re.M)
        if not m or len(cells) < 3:
            continue
        poem = cells[0]
        main, _, kana = poem.partition("（")
        kana = kana.rstrip("）")
        kimariji = "".join(re.findall(r"'''(.+?)'''", kana))
        author = cells[1]
        a_name = clean_wikitext(author.split("<br")[0])
        a_kana = (re.search(r"（(.+?)）", author) or [None, None])[1]
        testo = clean_wikitext(main.replace("<br />", "\n")).replace("\n", " / ")
        out.append({"n": len(out) + 1, "testo": testo,
                    "lettura_storica": clean_wikitext(kana.replace("'''", "").replace("<br />", " / ")),
                    "kimariji": kimariji, "autore": a_name, "autore_lettura_storica": a_kana,
                    "fonte": clean_wikitext(cells[2]), **annotate(testo, kanji_lv),
                    "url": WS + "小倉百人一首", "src": S_WS})
    return out


def basho(kanji_lv) -> list[dict]:
    w = clean_wikitext(ws(action="parse", page="おくのほそ道", prop="wikitext")["parse"]["wikitext"])
    paras = [p for p in w.split("\n") if p.strip()]
    out = []
    for i, p in enumerate(paras):
        if p.startswith("　　"):
            h, _, autore = p.strip("　 ").partition("　　")
            h = h.strip("　 ")
            out.append({"n": len(out) + 1, "haiku": h, "autore": autore.strip("　 ") or "松尾芭蕉",
                        "prosa_precedente": paras[i - 1] if i else "",
                        **annotate(h, kanji_lv), "url": WS + "おくのほそ道", "src": S_WS})
    return out


def testi(kanji_lv) -> list[dict]:
    out = []
    for page, titolo, autore, anno, modo in TESTI:
        if modo == "html":
            t = clean_html(ws(action="parse", page=page, prop="text")["parse"]["text"])
            # intestazione di Wikisource: si taglia fino all'ultima ripetizione del titolo nelle prime righe
            head = t[:400]
            cut = head.rfind(titolo)
            if cut > 0:
                t = t[cut + len(titolo):].strip()
        else:
            t = clean_wikitext(ws(action="parse", page=page, prop="wikitext")["parse"]["wikitext"])
        if titolo.startswith("般若心経"):
            m = re.search(r"(觀自在菩薩.*?般若心經)", t, re.S) or re.search(r"(観自在菩薩.*?心経)", t, re.S)
            t = m.group(1) if m else t
        out.append({"titolo": titolo, "autore": autore, "anno": anno, "caratteri": len(t), "testo": t,
                    "incipit": t[:200], **annotate(t, kanji_lv), "url": WS + page.replace(" ", "_"), "src": S_WS})
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kanji_lv, _ = load_levels()
    h = hyakunin(kanji_lv)
    b = basho(kanji_lv)
    t = testi(kanji_lv)
    for name, data in (("hyakunin-isshu", h), ("basho-haiku", b), ("testi", t)):
        (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"百人一首: {len(h)} poesie · haiku di Bashō in おくのほそ道: {len(b)}")
    for x in t:
        print(f"  {x['titolo']}: {x['caratteri']} caratteri, {len(x['kanji'])} kanji, oltre N1 {len(x['kanji_oltre_N1'])}")


if __name__ == "__main__":
    main()
