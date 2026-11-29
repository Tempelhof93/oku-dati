"""Letture graduate da Aozora Bunko (青空文庫): racconti per ragazzi di pubblico dominio.

Uso:  python -I -X utf8 scripts/aozora.py [max_per_autore=20]

Selezione (oggettiva, dall'indice ufficiale list_person_all_extended_utf8):
  opera e persone senza diritti (作品著作権フラグ / 人物著作権フラグ = なし), grafia moderna (新字新仮名),
  classificazione per ragazzi (NDC K…), autore giapponese, al massimo N opere per autore.
I testi sono di pubblico dominio; Aozora chiede di citare l'opera e di indicare la provenienza.

Per ogni opera: lunghezza, kanji, livello minimo (lv_lettura), e **copertura**: quota delle
occorrenze di kanji leggibili conoscendo i kanji fino a N5/N4/N3/N2/N1 (più utile del solo massimo:
un racconto con un solo kanji raro resta leggibile a N3 con una nota).
Produce data/letture/aozora.json (indice, ordinato per copertura a N4) e data/letture/testi/<id>.txt.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import time
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from temi import KANJI_RE, level_for, load_levels, variant_map  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "aozora"
CACHE = SRC / "testi"
OUT = ROOT / "data" / "letture"
UA = "oku-data/1.0 (personal non-commercial language-study app)"
PAUSA = 5.0
FOREIGN = re.compile(r"[ァ-ヺ]")   # nomi d'autore in katakana = autori stranieri (traduzioni)


def index_rows() -> list[dict]:
    z = zipfile.ZipFile(SRC / "list_person_all_extended_utf8.zip")
    return list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig")))


def select(rows: list[dict], per_author: int) -> list[dict]:
    by_work = defaultdict(list)
    for r in rows:
        by_work[r["作品ID"]].append(r)
    sel, count = [], Counter()
    for wid, rs in sorted(by_work.items()):
        if any(r["人物著作権フラグ"] != "なし" or r["作品著作権フラグ"] != "なし" for r in rs):
            continue
        a = next((r for r in rs if r["役割フラグ"] == "著者"), None)
        if not a or a["文字遣い種別"] != "新字新仮名" or not a["分類番号"].startswith("NDC K"):
            continue
        if not a["テキストファイルURL"].endswith(".zip") or FOREIGN.search(a["姓"] + a["名"]):
            continue
        name = a["姓"] + a["名"]
        if count[name] >= per_author:
            continue
        count[name] += 1
        sel.append(a)
    return sel


def fetch(url: str, dest: Path) -> bytes:
    if dest.exists():
        return dest.read_bytes()
    time.sleep(PAUSA)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    dest.write_bytes(data)
    return data


RUBY_EXPL = re.compile(r"｜([^｜《》\n]+)《([^》]+)》")                       # ｜文字列《よみ》
RUBY_IMPL = re.compile(r"([㐀-䶿一-鿿豈-﫿々〆ヶ]+)《([^》]+)》")  # 漢字《かんじ》


def body_of(raw: str) -> str:
    """Toglie intestazione (tra le righe di trattini), colophon (底本) e note ［＃…］."""
    parts = re.split(r"\n-{20,}\r?\n", raw)
    body = parts[2] if len(parts) >= 3 else raw
    body = re.split(r"\n底本[：:]", body)[0]
    return re.sub(r"［＃[^］]*］", "", body).replace("\r", "").strip()


def with_furigana(body: str) -> str:
    """Ruby di Aozora → [testo|lettura], lo stesso formato dei furigana di Tatoeba."""
    body = RUBY_EXPL.sub(lambda m: f"[{m.group(1)}|{m.group(2)}]", body)
    return RUBY_IMPL.sub(lambda m: f"[{m.group(1)}|{m.group(2)}]", body)


def plain(furi: str) -> str:
    return re.sub(r"\[([^|\]]+)\|[^\]]+\]", r"\1", furi)


def clean(raw: str) -> str:
    return plain(with_furigana(body_of(raw)))


def coverage(text: str, kanji_lv: dict, vm: dict) -> dict:
    occ = [kanji_lv.get(k) or kanji_lv.get(vm.get(k, ""), 0) for k in KANJI_RE.findall(text)]
    if not occ:   # testo tutto in kana: leggibile a ogni livello
        return {f"≤N{n}": 100.0 for n in (5, 4, 3, 2, 1)}
    tot = len(occ)
    return {f"≤N{n}": round(100 * sum(1 for x in occ if x and x >= n) / tot, 1) for n in (5, 4, 3, 2, 1)}


def coverage_furi(text: str, senza_ruby: str, kanji_lv: dict, vm: dict) -> dict:
    """Come coverage, ma i kanji coperti dal furigana originale contano come leggibili."""
    tot = len(KANJI_RE.findall(text))
    if not tot:
        return {f"≤N{n}": 100.0 for n in (5, 4, 3, 2, 1)}
    rest = [kanji_lv.get(k) or kanji_lv.get(vm.get(k, ""), 0) for k in KANJI_RE.findall(senza_ruby)]
    ruby = tot - len(rest)
    return {f"≤N{n}": round(100 * (ruby + sum(1 for x in rest if x and x >= n)) / tot, 1) for n in (5, 4, 3, 2, 1)}


def main():
    per_author = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    CACHE.mkdir(parents=True, exist_ok=True)
    (OUT / "testi").mkdir(parents=True, exist_ok=True)
    kanji_lv, _ = load_levels()
    vm = variant_map()
    sel = select(index_rows(), per_author)
    print(f"opere selezionate: {len(sel)}", flush=True)
    out = []
    for i, a in enumerate(sel, 1):
        wid = a["作品ID"]
        try:
            z = zipfile.ZipFile(io.BytesIO(fetch(a["テキストファイルURL"], CACHE / f"{wid}.zip")))
        except Exception as e:  # noqa: BLE001  rete o zip corrotto: si salta l'opera, non si inventa
            print(f"  salto {wid}: {e}", flush=True)
            continue
        txt = next((n for n in z.namelist() if n.lower().endswith(".txt")), None)
        if not txt:
            continue
        furi = with_furigana(body_of(z.read(txt).decode("cp932", "replace")))
        text = plain(furi)
        (OUT / "testi" / f"{wid}.txt").write_text(text, encoding="utf-8")
        (OUT / "testi" / f"{wid}.furigana.txt").write_text(furi, encoding="utf-8")
        senza_ruby = re.sub(r"\[[^|\]]+\|[^\]]+\]", "", furi)   # i kanji con furigana contano come leggibili
        ks, lv = level_for(text, kanji_lv)
        out.append({"id": wid, "titolo": a["作品名"], "titolo_kana": a["作品名読み"], "autore": a["姓"] + a["名"],
                    "autore_kana": a["姓読み"] + a["名読み"], "nascita": a["生年月日"][:4], "morte": a["没年月日"][:4],
                    "ndc": a["分類番号"], "caratteri": len(text), "kanji_diversi": len(ks), "lv_lettura": lv,
                    "copertura_kanji_pct": coverage(text, kanji_lv, vm),
                    "copertura_con_furigana_pct": coverage_furi(text, senza_ruby, kanji_lv, vm),
                    "furigana_originali": furi.count("|"), "incipit": text[:160],
                    "file": f"data/letture/testi/{wid}.txt", "file_furigana": f"data/letture/testi/{wid}.furigana.txt",
                    "url": a["図書カードURL"],
                    "src": f"aozora:{a['テキストファイル最終更新日']}", "licenza": "pubblico dominio"})
        if i % 25 == 0:
            print(f"  {i}/{len(sel)}", flush=True)
    out.sort(key=lambda x: (-x["copertura_con_furigana_pct"]["≤N4"], x["caratteri"]))
    (OUT / "aozora.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    L = ["# Letture graduate (Aozora Bunko) — riepilogo\n",
         f"Opere: {len(out)}. % delle occorrenze di kanji leggibili conoscendo i kanji fino a quel livello, "
         "**senza** e **con** i furigana originali del testo (un kanji con furigana conta come leggibile). "
         "Ordinate per «≤N4 con furigana».\n",
         "| opera | autore | caratteri | furigana | ≤N4 | ≤N4 +furi | ≤N3 | ≤N3 +furi |",
         "|---|---|---|---|---|---|---|---|"]
    for x in out[:60]:
        c, f = x["copertura_kanji_pct"], x["copertura_con_furigana_pct"]
        L.append(f"| {x['titolo']} | {x['autore']} | {x['caratteri']} | {x['furigana_originali']} | {c['≤N4']} | "
                 f"{f['≤N4']} | {c['≤N3']} | {f['≤N3']} |")
    for soglia in (90, 95):
        L.append(f"\nRacconti con almeno il {soglia}% dei kanji leggibili: " + ", ".join(
            f"N{n}: {sum(1 for x in out if x['copertura_kanji_pct'][f'≤N{n}'] >= soglia)} senza / "
            f"{sum(1 for x in out if x['copertura_con_furigana_pct'][f'≤N{n}'] >= soglia)} con furigana"
            for n in (4, 3, 2)))
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:14]))


if __name__ == "__main__":
    main()
