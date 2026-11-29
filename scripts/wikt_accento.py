"""Accento tonale dal Wikizionario giapponese (CC BY-SA 4.0): seconda fonte indipendente da Kanjium.

Uso:  python -I -X utf8 scripts/wikt_accento.py

Legge le parole del vocabolario (liste Waller ed estensione, scripts/vocabolario.py), scarica il wikitesto delle loro pagine su
ja.wiktionary.org (50 per richiesta, con cache) e ne estrae, dalla sola sezione giapponese:
  {{ja-pron|よみ|acc=N}}                         → accento di Tokyo
  {{ja-accent-common|region=京阪|…}}              → solo segnalato (accento del Kansai, per il tema dialetti)
Scrive sources/wiktionary/accenti.json  {"parola|lettura": {"tokyo": [N, …], "kansai": bool, "pagina": titolo}}
che build.py usa per (1) riempire le parole assenti in Kanjium, (2) confrontare quelle presenti.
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

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sources" / "wiktionary"


def wt(**p) -> dict:
    p = {"format": "json", "formatversion": "2", **p}
    return json.loads(wiki._get("https://ja.wiktionary.org/w/api.php?" + urllib.parse.urlencode(p)))


def bank_words() -> list[tuple[str, str]]:
    """Parole delle liste Waller (N5 dalla lista, N4–N1 da data/vocab-n*.js) e dell'estensione (data/estensione/)."""
    from vocabolario import tutte
    return [(k, r) for k, r, _, _ in tutte()]


def ja_section(text: str) -> str:
    m = re.search(r"==\s*(?:\{\{L\|ja\}\}|\{\{ja\}\}|日本語)\s*==", text)
    if not m:
        return ""
    rest = text[m.end():]
    n = re.search(r"\n==\s*(?:\{\{L\|[a-z-]+\}\}|[^=\n]+)\s*==\n", rest)
    return rest[:n.start()] if n else rest


KANJI = re.compile(r"[㐀-䶿一-鿿豈-﫿々〆ヶ]")
KANA = re.compile(r"^[ぁ-ゖァ-ヺー]+$")
TPL = re.compile(r"\{\{(ja-pron|ja-kanjitab|ja-accent-common)\|([^{}]*)\}\}")


def split_params(s: str) -> tuple[list[str], dict]:
    params = s.split("|")
    return [p for p in params if "=" not in p], dict(p.split("=", 1) for p in params if "=" in p)


def kanjitab_reading(title: str, yomi: list[str]) -> str | None:
    """{{ja-kanjitab|あ}} su 会う → あう: ogni kanji del titolo prende la sua lettura, il resto resta."""
    out, i = [], 0
    for ch in title:
        if KANJI.match(ch):
            if i >= len(yomi) or not yomi[i]:
                return None
            out.append(yomi[i])
            i += 1
        else:
            out.append(ch)
    return "".join(out) if i == len(yomi) or not yomi else None


def parse_section(sec: str, title: str):
    """Dalla sezione giapponese, nell'ordine: accenti di Tokyo [(lettura, [acc], ref)] e regionali
    [(lettura|None, regione, tipo, segmenti)]. Se ja-pron non scrive la lettura, vale quella del titolo
    (se è in kana) o quella ricostruita dall'ultimo ja-kanjitab incontrato."""
    tokyo, regional = [], []
    current = title if KANA.match(title) else None
    for m in TPL.finditer(sec):
        name, (pos, named) = m.group(1), split_params(m.group(2))
        if name == "ja-kanjitab":
            r = kanjitab_reading(title, [p.strip() for p in pos])
            if r:
                current = r
        elif name == "ja-pron":
            reading = (pos[0] if pos else "").replace(" ", "").replace(".", "").replace("-", "") or current
            accs = [int(x) for k in ("acc", "acc2", "acc3") for x in re.split(r"[,、\s]+", named.get(k, ""))
                    if x.isdigit()]
            if reading and accs:
                tokyo.append((reading, accs, named.get("acc_ref", "")))
        else:  # ja-accent-common: tipo (h/a/n/o) e segmenti divisi dove cambia l'altezza
            if pos:
                segs = pos[1:]
                joined = "".join(segs)
                regional.append((joined if joined else current, named.get("region", "?"), pos[0], segs))
    return tokyo, regional


TIPI = {"h": "heiban (piatto)", "heiban": "heiban (piatto)", "a": "atamadaka", "atamadaka": "atamadaka",
        "n": "nakadaka", "nakadaka": "nakadaka", "o": "odaka", "odaka": "odaka"}


def translations_it(sec: str) -> list[str]:
    return list(dict.fromkeys(m.group(1).strip() for m in re.finditer(r"\{\{t\+?\|it\|([^|}]+)", sec)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    words = bank_words()
    titles = sorted({k for k, _ in words})
    # cache per pagina (titolo → wikitesto, "" se la pagina non esiste): si scaricano solo i titoli nuovi
    cache_f = ROOT / "work" / "wikt-pagine.json"
    pages = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
    todo = [t for t in titles if t not in pages]
    print(f"parole: {len(words)} · pagine: {len(titles)} · da scaricare: {len(todo)}", flush=True)
    for i in range(0, len(todo), 50):
        ch = todo[i:i + 50]
        r = wt(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(ch))
        norm = {n["to"]: n["from"] for n in r["query"].get("normalized", [])}
        for t in ch:
            pages.setdefault(t, "")
        for p in r["query"]["pages"]:
            if p.get("missing") or "revisions" not in p:
                continue
            pages[norm.get(p["title"], p["title"])] = p["revisions"][0]["slots"]["main"]["content"]
        if (i // 50) % 20 == 0:
            print(f"  {i + len(ch)}/{len(todo)}", flush=True)
            cache_f.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    cache_f.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    # seconda passata: parole senza accento né in Kanjium né nella propria pagina → pagina in kana (あめ per 雨),
    # usata solo se ha UNA sola pronuncia e la scrittura della parola vi compare (niente omofoni ambigui)
    kjm = set()
    for line in (ROOT / "sources/kanjium/accents.txt").read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if len(p) == 3:
            kjm.add((p[0], p[1]))

    def own_acc(k, r):
        sec = ja_section(pages.get(k, ""))
        return sec and any(rd == r for rd, _, _ in parse_section(sec, k)[0])

    need = [(k, r) for k, r in words if r != k and (k, r) not in kjm and not own_acc(k, r)]
    todo2 = sorted({r for _, r in need if r not in pages})
    print(f"seconda passata: {len(need)} parole senza accento, pagine in kana da scaricare: {len(todo2)}", flush=True)
    for i in range(0, len(todo2), 50):
        ch = todo2[i:i + 50]
        r = wt(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(ch))
        norm = {n["to"]: n["from"] for n in r["query"].get("normalized", [])}
        for t in ch:
            pages.setdefault(t, "")
        for p in r["query"]["pages"]:
            if not p.get("missing") and "revisions" in p:
                pages[norm.get(p["title"], p["title"])] = p["revisions"][0]["slots"]["main"]["content"]
    cache_f.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    from_kana = {}
    for k, r in need:
        sec = ja_section(pages.get(r, ""))
        if not sec or k not in sec:
            continue
        tk = parse_section(sec, r)[0]
        if len(tk) == 1 and tk[0][0] == r:
            from_kana[f"{k}|{r}"] = {"tokyo": tk[0][1], "ref": [tk[0][2]] if tk[0][2] else [],
                                     "pagina": r, "nota": "dalla pagina in kana, unica pronuncia"}

    out, regioni, trad = {}, {}, {}
    readings_of = {}
    for k, r in words:
        readings_of.setdefault(k, set()).add(r)
    for k, r in words:
        sec = ja_section(pages.get(k, ""))
        if not sec:
            continue
        tokyo, regional = parse_section(sec, k)
        accs = [a for rd, aa, _ in tokyo if rd == r for a in aa]
        refs = sorted({ref for rd, _, ref in tokyo if rd == r and ref})
        if accs:
            out[f"{k}|{r}"] = {"tokyo": list(dict.fromkeys(accs)), "ref": refs, "pagina": k}
        # accenti regionali: alla lettura esatta, oppure all'unica lettura della pagina tra le nostre parole
        reg = [(rg, t, s) for rd, rg, t, s in regional
               if rd == r or (len(readings_of[k]) == 1 and (rd is None or rd.replace("ー", "") != ""))]
        if reg:
            regioni[f"{k}|{r}"] = {"tokyo": out.get(f"{k}|{r}", {}).get("tokyo"),
                                   "regioni": [{"regione": rg, "tipo": TIPI.get(t, t), "contorno": "｜".join(s)}
                                               for rg, t, s in reg]}
        it = translations_it(sec)
        if it:
            trad[k] = it
    for kr, v in from_kana.items():
        out.setdefault(kr, v)
    meta = {"fonte": "ja.wiktionary.org", "licenza": "CC BY-SA 4.0", "estratto": date.today().isoformat(),
            "da_pagine_in_kana": len(from_kana),
            "parole_cercate": len(words), "pagine_trovate": sum(1 for v in pages.values() if v),
            "con_accento": len(out), "con_accento_regionale": len(regioni), "pagine_con_traduzioni_it": len(trad)}
    (OUT / "accenti.json").write_text(json.dumps({"meta": meta, "accenti": out}, ensure_ascii=False, indent=0),
                                      encoding="utf-8")
    (OUT / "accenti-regionali.json").write_text(json.dumps({"meta": meta, "accenti": regioni}, ensure_ascii=False,
                                                           indent=0), encoding="utf-8")
    # traduzioni italiane: SOLO riferimento per chi scrive le glosse (per pagina, non per significato)
    (OUT / "traduzioni-it.json").write_text(json.dumps({"meta": meta, "traduzioni": trad}, ensure_ascii=False,
                                                       indent=0), encoding="utf-8")
    print(meta)


if __name__ == "__main__":
    main()
