"""Il kana per il percorso di Oku: hiragana e katakana, con trascrizione, origine (字源) e ordine dei tratti.

Uso:  python -I -X utf8 scripts/kana.py
Fonti (tutte già nella cartella sources/):
  - origini: Wiktionary inglese, estratto Wiktextract (kaikki.org), CC BY-SA 4.0 — campo «etymology_text»
    delle voci dei singoli kana. Le frasi italiane sono costruite dallo schema dell'origine (kanji, corsivo o
    parte del carattere); il testo inglese resta accanto, con la fonte.
  - tratti: KanjiVG (Ulrich Apel), CC BY-SA 3.0.
  - trascrizione: Hepburn, ricavata dal kana (nessuna lettura inventata).
Uscita: data/kana/kana.json
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "kana"

RIGHE = [("a", "あいうえお"), ("k", "かきくけこ"), ("s", "さしすせそ"), ("t", "たちつてと"), ("n", "なにぬねの"),
         ("h", "はひふへほ"), ("m", "まみむめも"), ("y", "や・ゆ・よ"), ("r", "らりるれろ"), ("w", "わゐ・ゑを"), ("nn", "ん")]
DAKU = [("g", "がぎぐげご"), ("z", "ざじずぜぞ"), ("d", "だぢづでど"), ("b", "ばびぶべぼ"), ("p", "ぱぴぷぺぽ")]
YOON = "きしちにひみりぎじびぴ"
ESTESI = ["ヴ", "ファ", "フィ", "フェ", "フォ", "ティ", "ディ", "トゥ", "ドゥ", "ウィ", "ウェ", "ウォ", "シェ", "ジェ", "チェ",
          "ツァ", "ツィ", "ツェ", "ツォ", "イェ", "デュ", "テュ", "フュ", "ヴァ", "ヴィ", "ヴェ", "ヴォ"]
STORICI = set("ゐゑヰヱ")

B = {"あ": "a", "い": "i", "う": "u", "え": "e", "お": "o", "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
     "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so", "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
     "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no", "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
     "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo", "や": "ya", "ゆ": "yu", "よ": "yo",
     "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro", "わ": "wa", "ゐ": "i", "ゑ": "e", "を": "o", "ん": "n",
     "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go", "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
     "だ": "da", "ぢ": "ji", "づ": "zu", "で": "de", "ど": "do", "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
     "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po", "ゔ": "vu"}
STEM = {"き": "ky", "ぎ": "gy", "し": "sh", "じ": "j", "ち": "ch", "ぢ": "j", "に": "ny", "ひ": "hy", "び": "by", "ぴ": "py",
        "み": "my", "り": "ry", "で": "dy", "て": "ty", "ふ": "fy"}
SV = {"ふ": "f", "ゔ": "v", "て": "t", "で": "d", "と": "t", "ど": "d", "う": "w", "し": "sh", "じ": "j", "ち": "ch",
      "つ": "ts", "い": "y"}
SMV = {"ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o"}
Y = {"ゃ": "a", "ゅ": "u", "ょ": "o"}


def hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def kata(s: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in s)


def romaji(s: str) -> str:
    h = hira(s)
    if len(h) == 2 and h[1] in Y and h[0] in STEM:
        return STEM[h[0]] + Y[h[1]]
    if len(h) == 2 and h[1] in SMV and h[0] in SV:
        return SV[h[0]] + SMV[h[1]]
    return B.get(h, h)


def origini() -> dict[str, str]:
    """etymology_text delle voci di un solo kana (la prima voce che ne ha una)."""
    voluti = set()
    for _, r in RIGHE:
        for c in r.replace("・", ""):
            voluti.add(c); voluti.add(kata(c))
    out: dict[str, str] = {}
    with gzip.open(ROOT / "sources" / "kaikki" / "kaikki.org-dictionary-Japanese.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            m = re.search(r'"word": "([^"]{1,2})"', line)
            if not m or m.group(1) not in voluti or m.group(1) in out or "etymology_text" not in line:
                continue
            d = json.loads(line)
            w = d.get("word")
            if w in voluti and w not in out and d.get("etymology_text"):
                out[w] = d["etymology_text"].strip()
            if len(out) == len(voluti):
                break
    return out


PARTI = [("left part", "la parte sinistra"), ("right-hand part", "la parte destra"), ("right part", "la parte destra"),
         ("top part", "la parte superiore"), ("upper part", "la parte superiore"), ("bottom part", "la parte inferiore"),
         ("lower part", "la parte inferiore"), ("first two strokes", "i primi due tratti"), ("first three strokes", "i primi tre tratti"),
         ("last two strokes", "gli ultimi due tratti"), ("first stroke", "il primo tratto")]


def analizza(c: str, en: str) -> dict:
    """Dallo schema del testo inglese: il kanji d'origine e il modo (corsivo o parte del carattere)."""
    e = en.split("\n")[0]
    if re.match(r"(Disputed|Origin unclear|Uncertain)", e):
        cand = list(dict.fromkeys(re.findall(r"[一-鿿]", en[:500])))
        o = {"incerta": True, "ipotesi": cand[:5]}
        if "nasal" in en:
            o["nasale"] = True
            o["ipotesi"] = re.findall(r"man'yōgana(?: kanji)? ([一-鿿])", en)[:2]
        return o
    m = re.search(r"man'yōgana(?: kanji)? ([一-鿿])", e)
    if not m:
        return {"incerta": True, "ipotesi": list(dict.fromkeys(re.findall(r"[一-鿿]", e[:300])))[:4]}
    o = {"da": m.group(1)}
    if "ぁ" <= c <= "ゖ":
        o["modo"] = "corsivo" if "cursive" in e or "sōsho" in e else "semplificato"
    else:
        o["modo"] = next((it for k, it in PARTI if k in e), "semplificato")
    return o


def frase(c: str, o: dict) -> str:
    """Una riga italiana costruita dallo schema (non è una traduzione del testo inglese)."""
    if o.get("incerta"):
        ip = o.get("ipotesi") or []
        if o.get("nasale"):
            return "Origine incerta: forse un segno che indicava il suono nasale" + (
                ", forse i primi tratti di " + ip[0] if ip else "") + "."
        return "Origine discussa" + (": le ipotesi indicano " + ", ".join(ip) + "." if ip else ".")
    if o["modo"] == "corsivo":
        return f"Dal corsivo (草書) di {o['da']}, usato come man'yōgana per il suo suono."
    if o["modo"] == "semplificato":
        return f"Da una forma semplificata di {o['da']}, usato come man'yōgana per il suo suono."
    da = re.sub(r"^(la|il|i|gli) ", lambda m: {"la": "dalla ", "il": "dal ", "i": "dai ", "gli": "dagli "}[m.group(1)], o["modo"])
    return f"{da[0].upper()}{da[1:]} di {o['da']}, usato come man'yōgana per il suo suono."


def tratti() -> dict[str, list[str]]:
    t = gzip.open(ROOT / "sources" / "kanjivg" / "kanjivg-20260714.xml.gz", "rt", encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'<kanji id="kvg:kanji_([0-9a-f]+)">(.*?)</kanji>', t, re.S):
        cp = int(m.group(1), 16)
        if 0x3040 <= cp <= 0x30FF:
            out[chr(cp)] = re.findall(r'<path[^>]*\bd="([^"]+)"', m.group(2))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    O, T = origini(), tratti()
    voci, n_or = [], 0

    def add(c, gruppo, riga, col, tipo):
        nonlocal n_or
        v = {"c": c, "r": romaji(c), "g": gruppo, "riga": riga, "col": col, "tipo": tipo}
        if c in STORICI:
            v["storico"] = True
        if len(c) == 1 and c in O:
            o = analizza(c, O[c])
            v["o"] = o
            v["oi"] = frase(c, o)
            v["oe"] = O[c].split("\n")[0][:600]
            n_or += 1
        if all(ch in T for ch in c):
            v["t"] = [T[ch] for ch in c]
        voci.append(v)

    for scr, conv in (("hiragana", lambda s: s), ("katakana", kata)):
        for riga, s in RIGHE:
            for col, ch in enumerate(s):
                if ch != "・":
                    add(conv(ch), scr, riga, col, "base")
        for riga, s in DAKU:
            for col, ch in enumerate(s):
                add(conv(ch), scr, riga, col, "handakuten" if riga == "p" else "dakuten")
        for i, ch in enumerate(YOON):
            for col, y in enumerate("ゃゅょ"):
                add(conv(ch + y), scr, "y" + B[ch][0:-1] if B[ch] != "shi" else "ysh", col, "yoon")
        add(conv("っ"), scr, "sokuon", 0, "sokuon")
    for i, s in enumerate(ESTESI):
        add(s, "katakana", "est", i, "esteso")
    add("ー", "katakana", "est", 99, "chouon")

    dati = {"meta": {"fonti": {"origini": "en.wiktionary via Wiktextract (kaikki.org), CC BY-SA 4.0",
                               "tratti": "KanjiVG, CC BY-SA 3.0", "trascrizione": "Hepburn, ricavata dal kana"},
                     "voci": len(voci), "con_origine": n_or},
            "kana": voci}
    (OUT / "kana.json").write_text(json.dumps(dati, ensure_ascii=False, indent=0), encoding="utf-8")
    senza = [v["c"] for v in voci if v["tipo"] == "base" and "o" not in v]
    print(f"kana: {len(voci)} voci, {n_or} con origine; base senza origine: {''.join(senza) or 'nessuno'}; "
          f"senza tratti: {''.join(v['c'] for v in voci if 't' not in v) or 'nessuno'}")


if __name__ == "__main__":
    main()
