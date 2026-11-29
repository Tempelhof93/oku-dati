"""Cronologia della storia giapponese: ere, periodi, imperatori, shōgun.

Uso:  python -I -X utf8 scripts/cronologia.py

Fonti: Wikipedia giapponese (categorie e articoli, CC BY-SA 4.0) + Wikidata via API (date, nomi en/it, CC0).
Non si usa il servizio SPARQL di Wikidata: rifiuta i client automatici senza contatto (429 con attese di
1000 s), e non si mette un contatto personale nello User-Agent.
Date: era/periodo = inizio/fine (P580/P582); persone = nascita/morte (P569/P570).
Produce data/storia/cronologia.json, ordinata per anno.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from temi import load_jmd, load_levels, wp_items  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "storia"

PERIODI = ["旧石器時代", "縄文時代", "弥生時代", "古墳時代", "飛鳥時代", "奈良時代", "平安時代", "鎌倉時代",
           "建武の新政", "南北朝時代 (日本)", "室町時代", "戦国時代 (日本)", "安土桃山時代", "江戸時代", "幕末",
           "明治", "大正", "昭和", "平成", "令和"]
GRUPPI = {
    "era": ([("日本の元号", 0)], None, None),
    "periodo": ([], PERIODI, None),
    # 「日本の天皇」 → sottocategorie per epoca → singoli imperatori
    "imperatore": ([("日本の天皇", 2)], None, lambda x: x["ja"].endswith("天皇") and x["date"].get("nascita")),
    # solo le categorie degli shōgun dei tre bakufu (non 「御台所」, 「将軍家」, 「幕府」)
    "shogun": ([("征夷大将軍", 0), ("鎌倉幕府の征夷大将軍", 0), ("室町幕府の征夷大将軍", 0),
                ("江戸幕府の征夷大将軍", 0)], None, lambda x: bool(x["date"].get("nascita"))),
}


def anno(s: str | None) -> int | None:
    try:
        return int(s) if s else None
    except ValueError:
        return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    _, by_form = load_jmd()
    kanji_lv, vocab_lv = load_levels()
    out = []
    for tipo, (cats, titles, keep) in GRUPPI.items():
        print(f"== {tipo}", flush=True)
        items = wp_items(cats, by_form, kanji_lv, vocab_lv, titles=titles)
        if keep:
            items = [x for x in items if keep(x)]
        for x in items:
            dt = x["date"]
            x["tipo"] = tipo
            x["inizio"] = anno(dt.get("inizio") or dt.get("nascita") or dt.get("origine"))
            x["fine"] = anno(dt.get("fine") or dt.get("morte"))
        print(f"   {len(items)} voci, con date {sum(1 for x in items if x['inizio'] is not None)}, "
              f"con lettura {sum(1 for x in items if x['kana'])}", flush=True)
        out += items
    out.sort(key=lambda x: (x["inizio"] is None, x["inizio"] or 0, x["tipo"]))
    (OUT / "cronologia.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
