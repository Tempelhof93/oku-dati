"""Origine dei kanji (字源) dal Wikizionario giapponese (CC BY-SA 4.0).

Uso:  python -I -X utf8 scripts/jigen.py

Per ogni kanji delle liste Waller (e i kanji usati nelle parole Waller ma fuori dalle liste: 分, 的…) legge la
sezione 「字源」 della pagina del kanji su ja.wiktionary.org (50 pagine per richiesta, cache in
work/wikt-pagine.json condivisa con wikt_accento.py) e ne estrae:
  tipo        象形 (pittogramma) · 指事 (indicativo) · 会意 (composto di significati) · 形声 (fonetico-semantico)
              · 仮借 (prestito) · 国字 (kanji nato in Giappone) — se la sezione lo dice
  componenti  i caratteri citati fra 「」 nella spiegazione
  testo       la spiegazione in giapponese, ripulita (senza note, ricostruzioni fonetiche e tabelle)
Il testo resta in giapponese: è materiale di studio, non una glossa (nessuna traduzione).
Scrive data/kanji-origine.js (globalThis.KJ_ORIGINE) e data/tratti/_ORIGINE.md.
"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import load_waller_kanji  # noqa: E402
from temi import kanji_fuori_liste  # noqa: E402
from vocabolario import kanji_oltre  # noqa: E402
from wikt_accento import wt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
CACHE = ROOT / "work" / "wikt-pagine.json"
TODAY = date.today().isoformat()
TIPI = ["象形", "指事", "会意", "形声", "仮借", "転注", "国字", "形声兼会意"]


def section(w: str) -> str:
    m = re.search(r"^==\s*漢字\s*==\s*$", w, re.M)
    if not m:
        return ""
    rest = w[m.end():]
    end = re.search(r"^==[^=].*==\s*$", rest, re.M)
    rest = rest[:end.start()] if end else rest
    m2 = re.search(r"^===\s*字源\s*===\s*$", rest, re.M)
    if not m2:
        return ""
    body = rest[m2.end():]
    end2 = re.search(r"^===", body, re.M)
    return body[:end2.start()] if end2 else body


def clean(s: str) -> str:
    s = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<references[^>]*/>", "", s, flags=re.S)
    s = re.sub(r"\{\|.*?\n\|\}", "", s, flags=re.S)                       # tabelle
    s = re.sub(r"\{\{phoneme\|[^{}]*\}\}", "", s)                        # ricostruzioni dell'antico cinese
    s = re.sub(r"\{\{ふりがな\|([^|{}]+)\|([^|{}]+)\}\}", r"\1（\2）", s)   # {{ふりがな|鼎|かなえ}} → 鼎（かなえ）
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"｛\s*([^｝]*?)\s*｝", r"｛\1｝", s).replace("｛｝", "")      # ｛圓｝ = la parola cinese: si tiene
    s = re.sub(r"\s+」", "」", s)
    s = re.sub(r"\{\{(?:lang|l|m)\|[^|{}]*\|([^|{}]*)[^{}]*\}\}", r"\1", s)
    for _ in range(3):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"<[^>]+>", "", s)
    lines = []
    for l in html.unescape(s).splitlines():
        l = l.strip().lstrip("*#:").strip()
        if not l or re.match(r"(上古音|中古音|参考|出典|諧声)", l):
            continue
        lines.append(l)
    return "\n".join(lines).strip()


def main():
    wk = load_waller_kanji()
    extra = kanji_fuori_liste()
    chars = sorted(set(wk) | set(extra) | kanji_oltre())
    pages = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    todo = [c for c in chars if c not in pages]
    print(f"kanji: {len(chars)} · pagine da scaricare: {len(todo)}", flush=True)
    for i in range(0, len(todo), 50):
        ch = todo[i:i + 50]
        r = wt(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(ch))
        norm = {n["to"]: n["from"] for n in r["query"].get("normalized", [])}
        for t in ch:
            pages.setdefault(t, "")
        for p in r["query"]["pages"]:
            if not p.get("missing") and "revisions" in p:
                pages[norm.get(p["title"], p["title"])] = p["revisions"][0]["slots"]["main"]["content"]
    CACHE.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    out, tipi = {}, Counter()
    for c in chars:
        raw = section(pages.get(c, ""))
        txt = clean(raw)
        if not txt:
            continue
        head = txt[:40]
        # il primo tipo citato (休: «会意または象形» → 会意); 形声兼会意 vince su 形声
        pos = {t: head.find(t) for t in TIPI if t in head}
        tipo = min(pos, key=lambda t: (pos[t], -len(t))) if pos else None
        if tipo and len(pos) > 1 and re.search(r"または|あるいは|とも|説", head):
            tipo_alt = sorted((t for t in pos if t != tipo), key=lambda t: pos[t])
        else:
            tipo_alt = []
        comps = list(dict.fromkeys(x for x in re.findall(r"「(.)」", txt) if x != c))
        out[c] = {"tipo": tipo, **({"tipo_alternativo": tipo_alt} if tipo_alt else {}), "componenti": comps, "testo": txt, "lv": wk.get(c) or (f"fuori lista (lettura N{extra[c]})" if c in extra else "oltre N1"),
                  "src": f"jawt:{TODAY}", "url": f"https://ja.wiktionary.org/wiki/{c}"}
        tipi[tipo or "non indicato"] += 1
    s = ("// Oku — origine dei kanji (字源)\n// Generato da scripts/jigen.py: NON modificare a mano.\n"
         "// Fonte: Wikizionario giapponese, sezione 字源 (CC BY-SA 4.0). Testo in giapponese, non tradotto.\n"
         "// KJ_ORIGINE[kanji] = {tipo, componenti, testo, lv, src, url}\n"
         "globalThis.KJ_ORIGINE = Object.assign(globalThis.KJ_ORIGINE || {}, {\n"
         + ",\n".join(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for k, v in out.items())
         + "\n});\n")
    (D / "kanji-origine.js").write_text(s, encoding="utf-8")
    per_lv = Counter(v["lv"] if isinstance(v["lv"], int) else "fuori lista" for v in out.values())
    tot_lv = Counter(wk.values())
    L = [f"# Origine dei kanji (字源) — riepilogo\n\nGenerato da `scripts/jigen.py` il {TODAY}. "
         f"Kanji con origine: **{len(out)}** su {len(chars)}.\n",
         "| livello | con origine |", "|---|---|"]
    L += [f"| N{n} | {per_lv[n]} / {tot_lv[n]} |" for n in (5, 4, 3, 2, 1)]
    L.append(f"| fuori lista | {per_lv['fuori lista']} / {len(extra)} |")
    L.append(f"\nTipi: {dict(tipi.most_common())}.")
    L.append("\nEsempi:\n")
    for c in ["森", "休", "明", "分", "峠"]:
        if c in out:
            L.append(f"- **{c}** ({out[c]['tipo']}): {out[c]['testo'][:140]}")
    (D / "tratti").mkdir(exist_ok=True)
    (D / "tratti" / "_ORIGINE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
