"""Calendario tradizionale: 二十四節気 (24 periodi solari), 七十二候 (72 microstagioni), 雑節 (giorni speciali).

Uso:  python -I -X utf8 scripts/calendario.py     (dopo kigo.py: collega le voci ai kigo)

Fonte: Wikipedia giapponese (CC BY-SA 4.0), dalle tabelle degli articoli 「二十四節気」 e 「七十二候」 e dalla
categoria 「雑節」. Le letture dei 七十二候 sono quelle scritte nella tabella (略本暦, il calendario giapponese);
quelle dei 節気 dalla prima frase del loro articolo. Le date sono quelle tipiche indicate dalla fonte (variano di
un giorno o due da un anno all'altro: il 節気 è definito dalla longitudine del sole, non da una data).
Ogni voce è collegata ai kigo (Wikizionario) quando è anche una parola stagionale.
Scrive data/calendario/stagioni.json e data/calendario/_RIEPILOGO.md.
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402
from temi import level_for, load_jmd, load_levels, wp_items  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
OUT = D / "calendario"
TODAY = date.today().isoformat()
S_JAWP = f"jawp:{TODAY}"
SEKKI = "立春 雨水 啓蟄 春分 清明 穀雨 立夏 小満 芒種 夏至 小暑 大暑 立秋 処暑 白露 秋分 寒露 霜降 立冬 小雪 大雪 冬至 小寒 大寒".split()


def wikitext(page: str) -> str:
    return wiki.api("ja", action="parse", page=page, prop="wikitext", redirects="1")["parse"]["wikitext"]


def unlink(s: str) -> str:
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"<ref.*?(/>|</ref>)|<[^>]+>", "", s, flags=re.S)
    return html.unescape(s).replace("&nbsp;", "").strip()


def last_cell(line: str) -> str:
    """Contenuto di una cella wiki «|attr|testo» o «|testo»."""
    body = line.lstrip("|!")
    parts = re.split(r"(?<!\|)\|(?!\|)", body, maxsplit=1)
    return parts[1] if len(parts) == 2 and ("=" in parts[0] and not parts[0].startswith("[[")) else body


def sekki_table(w: str) -> list[dict]:
    i = w.find("!rowspan=\"2\"|[[黄道座標|太陽黄経]]")
    start = w.rfind("{|", 0, i)
    tab = w[start:w.find("\n|}", i)]
    out, season = [], None
    for row in tab.split("\n|-")[1:]:
        lines = [l for l in row.splitlines() if l.startswith(("|", "!"))]
        cells = [last_cell(l) for l in lines]
        for l in lines:
            if l.startswith("!"):
                season = unlink(last_cell(l))
        name = next((unlink(c) for c in cells if unlink(c) in SEKKI), None)
        if not name:
            continue
        lon = next((int(m.group(1)) for c in cells for m in [re.fullmatch(r"(\d+)°", c.strip())] if m), None)
        mese = next((c.strip() for c in cells if re.fullmatch(r"[一二三四五六七八九十]+月[節中]", c.strip())), None)
        dt = next((c.strip() for c in cells if re.fullmatch(r"\d+月[\d\s\-–〜~]+日", c.strip())), None)
        note = [unlink(c) for c in cells if "EqJST" not in c and "EqCST" not in c and "Interlang" not in c
                and unlink(c) not in ("", name, season, mese, dt) and not re.fullmatch(r"\d+°|.節", unlink(c))]
        out.append({"ja": name, "stagione": season, "mese_lunare": mese, "longitudine_sole": lon,
                    "tipo": "節気" if mese and mese.endswith("節") else "中気", "date_tipiche": dt,
                    "nota": "; ".join(note) or None})
    return out


def ko_table(w: str) -> list[dict]:
    start = w.find("{|")
    tab = w[start:w.find("\n|}", start)]
    out, sek = [], None
    for row in tab.split("\n|-")[1:]:
        cells = []
        for l in row.splitlines():
            if l.startswith("|"):
                cells += [c for c in re.split(r"\|\|", l[1:])]
        if not cells:
            continue
        m = re.search(r"\[\[([^\]|]+)\]\]", cells[0])
        if "rowspan" in cells[0] and m and m.group(1) in SEKKI:
            sek = m.group(1)
            cells = cells[1:]
        if len(cells) < 3 or cells[0].strip() not in ("初候", "次候", "末候"):
            continue
        nm = re.match(r"\s*(.+?)<br\s*/?>\s*[（(]([^）)]+)[）)]", cells[1])
        if not nm:
            continue
        out.append({"ja": unlink(nm.group(1)), "kana": nm.group(2).strip(), "kana_src": S_JAWP + " (tabella 略本暦)",
                    "setsuki": sek, "posizione": cells[0].strip(), "testo_ja": unlink(cells[2]),
                    "cinese_宣明暦": unlink(cells[3]) if len(cells) > 3 else None,
                    "cinese_testo_ja": unlink(cells[4]) if len(cells) > 4 else None})
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    _, by_form = load_jmd()
    kanji_lv, vocab_lv = load_levels()
    kigo = {}
    kp = D / "temi" / "kigo.json"
    if kp.exists():
        for x in json.loads(kp.read_text(encoding="utf-8")).get("voci_wikizionario", []):
            kigo.setdefault(x["ja"], x.get("stagione") or x.get("categorie"))
    sek = sekki_table(wikitext("二十四節気"))
    wp = {x["ja"]: x for x in wp_items([], by_form, kanji_lv, vocab_lv, titles=SEKKI)}
    for s in sek:
        x = wp.get(s["ja"], {})
        ks, lv = level_for(s["ja"], kanji_lv)
        s.update({"kana": x.get("kana"), "kana_src": x.get("kana_src"), "testo_ja": x.get("testo_ja"),
                  "en": x.get("en"), "it_rif": x.get("it_rif"), "wp": x.get("wp"), "kanji": ks, "lv_lettura": lv,
                  "kigo": kigo.get(s["ja"]), "src": S_JAWP})
    ko = ko_table(wikitext("七十二候"))
    for k in ko:
        ks, lv = level_for(k["ja"], kanji_lv)
        k.update({"kanji": ks, "lv_lettura": lv, "kigo": kigo.get(k["ja"]), "src": S_JAWP})
    zas = wp_items([("雑節", 0)], by_form, kanji_lv, vocab_lv)
    for z in zas:
        z["kigo"] = kigo.get(z["ja"])
    (OUT / "stagioni.json").write_text(json.dumps(
        {"generato": TODAY, "nota": "date_tipiche = intervallo indicato dalla fonte; il 節気 cade quando il sole "
                                    "raggiunge la longitudine indicata. kigo = stagione della parola nei kigo.",
         "二十四節気": sek, "七十二候": ko, "雑節": zas}, ensure_ascii=False, indent=1), encoding="utf-8")
    L = [f"# Calendario tradizionale — riepilogo\n\nGenerato da `scripts/calendario.py` il {TODAY}.\n",
         f"- 二十四節気: **{len(sek)}** (con lettura {sum(1 for s in sek if s['kana'])}, con data {sum(1 for s in sek if s['date_tipiche'])}, "
         f"anche kigo {sum(1 for s in sek if s['kigo'])})",
         f"- 七十二候: **{len(ko)}** (con lettura {sum(1 for k in ko if k['kana'])}, anche kigo {sum(1 for k in ko if k['kigo'])})",
         f"- 雑節: **{len(zas)}** (con lettura {sum(1 for z in zas if z['kana'])})\n",
         "| 節気 | lettura | stagione | sole | date | i tre 候 |", "|---|---|---|---|---|---|"]
    for s in sek:
        tre = " · ".join(f"{k['ja']}（{k['kana']}）" for k in ko if k["setsuki"] == s["ja"])
        L.append(f"| {s['ja']} | {s['kana'] or '—'} | {s['stagione']} | {s['longitudine_sole']}° | {s['date_tipiche']} | {tre} |")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:5]))
    if len(sek) != 24 or len(ko) != 72:
        print(f"ATTENZIONE: attesi 24 節気 e 72 候, trovati {len(sek)} e {len(ko)}")


if __name__ == "__main__":
    main()
