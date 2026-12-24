"""Ordine dei tratti da KanjiVG (Ulrich Apel, CC BY-SA 3.0 → riusabile in opera CC BY-SA 4.0).

Uso:  python -I -X utf8 scripts/kanjivg.py

Produce data/tratti/n{5..1}.json:  kanji → {"tratti": [path SVG nell'ordine di scrittura],
                                            "tipi": [tipo di tratto ㇐ ㇑ …], "componenti": [...], "src"}
e data/tratti/_CONTROLLI.md: numero di tratti KanjiVG contro KANJIDIC2 (fonte indipendente),
componenti KanjiVG contro KRADFILE (solo informativo: le due scomposizioni hanno criteri diversi).
Il viewBox dei path è 0 0 109 109.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"
OUT = ROOT / "data" / "tratti"
FILE = SRC / "kanjivg" / "kanjivg-20260714.xml.gz"
S_KVG = "kvg:2026-07-14"
KVG = "{http://kanjivg.tagaini.net}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wk = json.loads((SRC / "waller/kanji-data.json").read_text(encoding="utf-8"))
    level = {k: v["jlpt_new"] for k, v in wk.items() if v.get("jlpt_new")}
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from temi import kanji_fuori_liste   # kanji usati nelle parole Waller ma fuori dalle liste (分, 的…)
    for k in kanji_fuori_liste():
        level.setdefault(k, "est")
    from vocabolario import kanji_oltre   # …e quelli che servono solo alle parole dell'estensione (阪, 韓, 狼…)
    for k in kanji_oltre():
        level.setdefault(k, "est")
    # KANJIDIC2 per il controllo dei tratti, KRADFILE per i componenti
    kd2 = {}
    with gzip.open(SRC / "edrdg/kanjidic2.xml.gz", "rb") as f:
        for _, el in ET.iterparse(f):
            if el.tag == "character":
                kd2[el.findtext("literal")] = int(el.findtext("misc/stroke_count"))
                el.clear()
    krad = {}
    for line in zipfile.ZipFile(SRC / "edrdg/kradzip.zip").read("kradfile").decode("euc_jp").splitlines():
        if " : " in line and not line.startswith("#"):
            k, rest = line.split(" : ", 1)
            krad[k] = set(rest.split())

    raw = gzip.open(FILE, "rt", encoding="utf-8").read()
    raw = re.sub(r"<!DOCTYPE.*?\]>", "", raw, flags=re.S)      # il DTD interno non serve
    root = ET.fromstring(raw)
    per_level, mism, comp_diff, missing = defaultdict(dict), [], 0, []
    found = set()
    for kel in root.iter("kanji"):
        kid = kel.get("id", "")
        m = re.fullmatch(r"kvg:kanji_([0-9a-f]{5})", kid)       # solo la forma principale, non le varianti
        if not m:
            continue
        ch = chr(int(m.group(1), 16))
        if ch not in level:
            continue
        found.add(ch)
        paths = [p for p in kel.iter("path")]
        top = kel.find("g")
        comps = [g.get(KVG + "element") for g in (top.findall("g") if top is not None else [])
                 if g.get(KVG + "element")]
        rec = {"tratti": [p.get("d") for p in paths], "tipi": [p.get(KVG + "type") or "" for p in paths],
               "componenti": comps, "src": S_KVG}
        per_level[level[ch]][ch] = rec
        if kd2.get(ch) != len(paths):
            mism.append(f"{ch}: KanjiVG {len(paths)}, KANJIDIC2 {kd2.get(ch)}")
        if ch in krad and comps and not set(comps) <= krad[ch] | {ch}:
            comp_diff += 1
    missing = sorted(k for k in level if k not in found)
    for n, d in per_level.items():
        (OUT / (f"n{n}.json" if n != "est" else "estensione.json")).write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    L = ["# KanjiVG — controlli\n",
         f"Fonte: {S_KVG}, CC BY-SA 3.0. Kanji N5–N1 (Waller): {len(level)}; trovati in KanjiVG: {len(found)}.\n",
         "| livello | kanji con tratti |", "|---|---|"]
    L += [f"| N{n} | {len(per_level[n])} |" for n in (5, 4, 3, 2, 1)]
    L.append(f"| fuori lista (estensione) | {len(per_level['est'])} |")
    L.append(f"\n**Numero di tratti diverso da KANJIDIC2** (due fonti indipendenti): {len(mism)}")
    L += [f"- {x}" for x in mism]
    L.append(f"\n**Mancanti in KanjiVG**: {', '.join(missing) or 'nessuno'}")
    L.append(f"\nComponenti di primo livello KanjiVG non contenuti nei componenti KRADFILE: {comp_diff} kanji "
             "(informativo: KRADFILE elenca elementi visibili per la ricerca, KanjiVG la struttura grafica; "
             "es. KRADFILE usa caratteri sostituti come 化 per 亻).")
    (OUT / "_CONTROLLI.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:12]))
    print(f"... {len(mism)} differenze di tratti")


if __name__ == "__main__":
    main()
