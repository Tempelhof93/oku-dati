"""Canzoni e filastrocche di pubblico dominio: 唱歌, 童謡, 民謡, わらべうた — testi da leggere (e cantare).

Uso:  python -I -X utf8 scripts/canzoni.py             # Aozora Bunko + Wikisource
      python -I -X utf8 scripts/canzoni.py aozora      # solo Aozora (non usa i server Wikimedia)

Fonti:
  Aozora Bunko  童謡 e poesie per ragazzi (NDC K911) e opere il cui titolo dice 童謡/唱歌/民謡/子守唄;
                solo opere e autori senza diritti (flag del catalogo). Ruby originali → [testo|lettura].
  Wikisource    categorie 「文部省唱歌」 e 「歌詞」 (testi di pubblico dominio; piattaforma CC BY-SA 4.0).
                Furigana dei modelli {{r|…}} / {{Ruby|…}} → [testo|lettura]. Partiture (<score>) escluse.
Ogni testo: kanji, livello di lettura (come gli altri testi), grafia (moderna o storica 旧仮名), strofe.
Scrive data/canzoni/canzoni.json, data/canzoni/testi/*.txt e data/canzoni/_RIEPILOGO.md.
"""
from __future__ import annotations

import html
import io
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aozora  # noqa: E402
from temi import level_for, load_levels, variant_map  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "canzoni"
TODAY = date.today().isoformat()
TITOLO_CANZONE = re.compile(r"童謡|唱歌|民謡|子守|小唄|わらべ|手毬|数へ歌|数え歌")
TITOLO_SAGGIO = re.compile(r"話|研究|旅|について|緒言|論|考|序|跋|批評|解説")
WS_CATS = ["文部省唱歌", "歌詞"]
WS_SALTA = re.compile(r"/|^作者:|[ァ-ヺ]{2,} [ァ-ヺ]{2,}")   # sottopagine, pagine d'autore, traduzioni


def tipo_di(titolo: str, cats: list[str], ndc: str = "") -> str:
    s = titolo + " " + " ".join(cats)
    if "文部省唱歌" in s or "唱歌" in s:
        return "唱歌"
    if "民謡" in s or "節" in titolo[-2:] or "音頭" in s:
        return "民謡"
    if "子守" in s:
        return "子守唄"
    if "童謡" in s or "K911" in ndc:
        return "童謡 / poesia per ragazzi"
    if "軍歌" in s:
        return "軍歌"
    return "canzone"


def annota(text: str, furi: str, kanji_lv: dict, vm: dict) -> dict:
    ks, lv = level_for(text, kanji_lv)
    senza_ruby = re.sub(r"\[[^|\]]+\|[^\]]+\]", "", furi)
    return {"caratteri": len(text), "kanji": ks, "lv_lettura": lv,
            "copertura_kanji_pct": aozora.coverage(text, kanji_lv, vm),
            "copertura_con_furigana_pct": aozora.coverage_furi(text, senza_ruby, kanji_lv, vm),
            "furigana_originali": furi.count("|")}


# ---------------------------------------------------------------- Aozora

def da_aozora(kanji_lv, vm) -> list[dict]:
    rows = aozora.index_rows()
    by_work = {}
    for r in rows:
        by_work.setdefault(r["作品ID"], []).append(r)
    sel = []
    for wid, rs in sorted(by_work.items()):
        if any(r["人物著作権フラグ"] != "なし" or r["作品著作権フラグ"] != "なし" for r in rs):
            continue
        a = next((r for r in rs if r["役割フラグ"] == "著者"), None)
        if not a or not a["テキストファイルURL"].endswith(".zip") or aozora.FOREIGN.search(a["姓"] + a["名"]):
            continue
        t, ndc = a["作品名"], a["分類番号"]
        if TITOLO_SAGGIO.search(t) and not TITOLO_CANZONE.search(t):
            continue
        if "K911" in ndc or (TITOLO_CANZONE.search(t) and re.search(r"911|767|K9", ndc)):
            sel.append(a)
    print(f"Aozora: {len(sel)} opere", flush=True)
    out = []
    aozora.CACHE.mkdir(parents=True, exist_ok=True)
    for i, a in enumerate(sel, 1):
        wid = a["作品ID"]
        try:
            z = zipfile.ZipFile(io.BytesIO(aozora.fetch(a["テキストファイルURL"], aozora.CACHE / f"{wid}.zip")))
        except Exception as e:  # noqa: BLE001  rete o zip corrotto: si salta, non si inventa
            print(f"  salto {wid}: {e}", flush=True)
            continue
        txt = next((n for n in z.namelist() if n.lower().endswith(".txt")), None)
        if not txt:
            continue
        furi = aozora.with_furigana(aozora.body_of(z.read(txt).decode("cp932", "replace")))
        text = aozora.plain(furi)
        out.append({"id": f"aozora:{wid}", "titolo": a["作品名"], "titolo_kana": a["作品名読み"],
                    "autore": a["姓"] + a["名"], "autore_kana": a["姓読み"] + a["名読み"],
                    "anni_autore": f"{a['生年月日'][:4]}–{a['没年月日'][:4]}", "tipo": tipo_di(a["作品名"], [], a["分類番号"]),
                    "grafia": a["文字遣い種別"], "ndc": a["分類番号"], "testo": text, "testo_furigana": furi,
                    "strofe": len([s for s in re.split(r"\n\s*\n", text) if s.strip()]),
                    **annota(text, furi, kanji_lv, vm), "url": a["図書カードURL"],
                    "src": f"aozora:{a['テキストファイル最終更新日']}", "licenza": "pubblico dominio"})
        if i % 25 == 0:
            print(f"  {i}/{len(sel)}", flush=True)
    return out


# ---------------------------------------------------------------- Wikisource

def strip_template(w: str, name_re: str) -> tuple[str, str]:
    """Toglie il primo modello {{name…}} (con graffe annidate); restituisce (testo senza, contenuto del modello)."""
    m = re.search(r"\{\{\s*(?:" + name_re + r")\b", w, re.I)
    if not m:
        return w, ""
    depth, i = 0, m.start()
    while i < len(w):
        if w.startswith("{{", i):
            depth += 1
            i += 2
        elif w.startswith("}}", i):
            depth -= 1
            i += 2
            if depth == 0:
                return w[:m.start()] + w[i:], w[m.start():i]
        else:
            i += 1
    return w, ""


def ws_clean(w: str) -> tuple[str, dict]:
    w, head = strip_template(w, "header")
    meta = {}
    for line in head.splitlines():   # un parametro per riga: «|chiave=valore» (il valore può contenere [[a|b]])
        m = re.match(r"\s*\|\s*(title|year|author|author2|override_author)\s*=(.*)$", line)
        if m and m.group(2).strip():
            v = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", m.group(2))
            meta[m.group(1)] = html.unescape(v).strip()
    nm = re.search(r"\*\s*(?:作詞|著作権者)[：:]\s*([^\n]+)", head)
    if nm:
        meta["note_autore"] = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", nm.group(1)).strip()
    w = re.sub(r"<score.*?</score>", "", w, flags=re.S | re.I)
    w = re.sub(r"<ref.*?(/>|</ref>)", "", w, flags=re.S)
    w = re.sub(r"\[\[(?:File|ファイル|画像|Image|Category|カテゴリ):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]", "", w,
               flags=re.I)   # immagini con didascalie che contengono altri collegamenti
    w = re.sub(r"\{\{\s*(?:r|ruby|ルビ)\s*\|([^|}]+)\|([^|}]+)\}\}", r"[\1|\2]", w, flags=re.I)
    w = w.replace("{{く}}", "〳〵").replace("{{ぐ}}", "〴〵")
    for _ in range(3):
        w = re.sub(r"\{\{[^{}]*\}\}", "", w)
    w = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", w)
    w = re.sub(r"<br\s*/?>", "\n", w, flags=re.I)
    w = re.sub(r"<[^>]+>", "", w)
    w = re.sub(r"^#\s*", "\n", w, flags=re.M)            # strofe numerate (#) → strofe separate
    w = re.sub(r"^(=+[^=\n]*=+|----|__\w+__)\s*$", "", w, flags=re.M)
    w = html.unescape(w)
    w = "\n".join(l.strip() for l in w.splitlines())
    return re.sub(r"\n{3,}", "\n\n", w).strip(), meta


def da_wikisource(kanji_lv, vm) -> list[dict]:
    from classici import WS, ws
    titles = {}
    for c in WS_CATS:
        r = ws(action="query", list="categorymembers", cmtitle=f"Category:{c}", cmlimit="500", cmnamespace="0")
        for m in r["query"]["categorymembers"]:
            if not WS_SALTA.search(m["title"]):
                titles.setdefault(m["title"], []).append(c)
    print(f"Wikisource: {len(titles)} pagine", flush=True)
    out = []
    for t, cats in sorted(titles.items()):
        w = ws(action="parse", page=t, prop="wikitext|categories")["parse"]
        furi, meta = ws_clean(w["wikitext"])
        text = re.sub(r"\[([^|\]]+)\|[^\]]+\]", r"\1", furi)
        if len(text) < 20 or not re.search(r"[ぁ-ゖ]", text):
            continue
        allcats = sorted(set(cats) | {c["category"] for c in w.get("categories", []) if not c.get("hidden")})
        stor = bool(re.search(r"[ゐゑ]|ふ[、。\n　 ]|へ[、。\n]|ひし|しか[のる]", text))
        autore = meta.get("override_author") or " / ".join(x for x in (meta.get("author"), meta.get("author2")) if x)
        out.append({"id": f"jaws:{t}", "titolo": re.sub(r"\s*\(.*?\)$", "", t), "titolo_kana": None,
                    "autore": autore or meta.get("note_autore") or "tradizionale / anonimo",
                    "note_autore": meta.get("note_autore"), "anno": meta.get("year"),
                    "tipo": tipo_di(t, allcats), "grafia": "kana storici (旧仮名)" if stor else "moderna o mista",
                    "categorie": allcats, "testo": text, "testo_furigana": furi,
                    "strofe": len([s for s in re.split(r"\n\s*\n", text) if s.strip()]),
                    **annota(text, furi, kanji_lv, vm), "url": WS + t.replace(" ", "_"),
                    "src": f"jaws:{TODAY}", "licenza": "pubblico dominio (testo); Wikisource CC BY-SA 4.0"})
    return out


def main():
    solo = sys.argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "testi").mkdir(exist_ok=True)
    kanji_lv, _ = load_levels()
    vm = variant_map()
    prev = {}
    if (OUT / "canzoni.json").exists():
        prev = {x["id"]: x for x in json.loads((OUT / "canzoni.json").read_text(encoding="utf-8"))}
    out = []
    if not solo or "aozora" in solo:
        out += da_aozora(kanji_lv, vm)
    else:
        out += [x for x in prev.values() if x["id"].startswith("aozora:")]
    if not solo or "wikisource" in solo:
        out += da_wikisource(kanji_lv, vm)
    else:
        out += [x for x in prev.values() if x["id"].startswith("jaws:")]
    for x in out:
        name = re.sub(r"[^\w]+", "_", x["id"])[:80]
        (OUT / "testi" / f"{name}.txt").write_text(x["testo_furigana"], encoding="utf-8")
        x["file_furigana"] = f"data/canzoni/testi/{name}.txt"
    out.sort(key=lambda x: (-x["copertura_con_furigana_pct"]["≤N4"], x["caratteri"]))
    (OUT / "canzoni.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tipi, graf = Counter(x["tipo"] for x in out), Counter(x["grafia"] for x in out)
    L = ["# Canzoni e filastrocche — riepilogo\n",
         f"Generato da `scripts/canzoni.py` il {TODAY}. Testi: **{len(out)}** "
         f"(Aozora {sum(1 for x in out if x['id'].startswith('aozora:'))}, "
         f"Wikisource {sum(1 for x in out if x['id'].startswith('jaws:'))}).\n",
         f"Tipi: {dict(tipi)}.\n", f"Grafia: {dict(graf)} — i kana storici (ゐ, ゑ, 「思ひ」) vanno segnalati nell'app.\n",
         "| titolo | autore | tipo | caratteri | furigana | ≤N4 | ≤N4 +furi | ≤N3 +furi |", "|---|---|---|---|---|---|---|---|"]
    for x in out[:50]:
        c, f = x["copertura_kanji_pct"], x["copertura_con_furigana_pct"]
        L.append(f"| {x['titolo']} | {x['autore'][:24]} | {x['tipo']} | {x['caratteri']} | {x['furigana_originali']} | "
                 f"{c['≤N4']} | {f['≤N4']} | {f['≤N3']} |")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:5]))


if __name__ == "__main__":
    main()
