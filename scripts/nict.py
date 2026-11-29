"""Letture N1: corpus NICT «Japanese-English Bilingual Corpus of Wikipedia's Kyoto Articles» 2.01.

Uso:  python -I -X utf8 scripts/nict.py

Licenza CC BY-SA 3.0 (adattabile in CC BY-SA 4.0), con attribuzione obbligatoria (vedi LICENZE.md):
"The [data] used in this service contains English contents which is translated by the National Institute
of Information and Communications Technology (NICT) from Japanese sentences on Wikipedia. ..."
Testo giapponese: Wikipedia giapponese del 2008-06-07. Traduzione inglese: ultima versione controllata
(<e type="check">), altrimenti l'ultima traduzione disponibile.

Produce data/letture/kyoto/_indice.json (un record per articolo: categoria, titolo ja/en, frasi, copertura
dei kanji per livello, incipit) e data/letture/kyoto/<categoria>.jsonl (articoli completi, frase per frase).
"""
from __future__ import annotations

import json
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from temi import KANJI_RE, level_for, load_levels, variant_map  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "nict" / "wiki_corpus_2.01.tar.gz"
OUT = ROOT / "data" / "letture" / "kyoto"
S_NICT = "nict-kyoto:2.01 (jawiki 2008-06-07)"
CAT = {"SCL": "scuole", "RLW": "ferrovie", "FML": "famiglie", "BLD": "edifici", "SNT": "shintō",
       "PNM": "persone", "GNM": "luoghi", "CLT": "cultura", "ROD": "strade", "BDS": "buddhismo",
       "LTT": "letteratura", "TTL": "titoli", "HST": "storia", "SAT": "santuari e templi", "EPR": "imperatori"}


def best_en(el) -> str:
    es = el.findall("e")
    chk = [e for e in es if e.get("type") == "check"]
    pick = (chk or es or [None])[-1]
    return (pick.text or "").strip() if pick is not None else ""


def coverage(text: str, kanji_lv: dict, vm: dict) -> dict:
    occ = [kanji_lv.get(k) or kanji_lv.get(vm.get(k, ""), 0) for k in KANJI_RE.findall(text)]
    if not occ:
        return {f"≤N{n}": 100.0 for n in (5, 4, 3, 2, 1)}
    return {f"≤N{n}": round(100 * sum(1 for x in occ if x and x >= n) / len(occ), 1) for n in (5, 4, 3, 2, 1)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kanji_lv, _ = load_levels()
    vm = variant_map()
    t = tarfile.open(SRC)
    index, files, per_cat = [], {}, Counter()
    for m in t.getmembers():
        if not (m.isfile() and m.name.endswith(".xml")):
            continue
        code = Path(m.name).parent.name
        if code not in CAT:
            continue
        raw = t.extractfile(m).read()
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            # riparazione minima: «&» non codificati e caratteri di controllo; se non basta, l'articolo si salta
            fixed = re.sub(rb"&(?!amp;|lt;|gt;|quot;|apos;|#)", b"&amp;", raw)
            fixed = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", fixed)
            try:
                root = ET.fromstring(fixed)
                per_cat["(riparati)"] += 1
            except ET.ParseError:
                per_cat["(saltati: XML malformato)"] += 1
                continue
        tit = root.find("tit")
        ja_t = (tit.findtext("j") or "").strip() if tit is not None else ""
        sens = [{"ja": (s.findtext("j") or "").strip(), "en": best_en(s)} for s in root.iter("sen")]
        sens = [s for s in sens if s["ja"]]
        if not sens:
            continue
        text = "".join(s["ja"] for s in sens)
        ks, lv = level_for(text, kanji_lv)
        art = {"id": Path(m.name).stem, "categoria": CAT[code], "titolo": ja_t, "titolo_en": best_en(tit) if tit is not None else "",
               "frasi": len(sens), "caratteri": len(text), "kanji_diversi": len(ks), "lv_lettura": lv,
               "copertura_kanji_pct": coverage(text, kanji_lv, vm), "incipit": sens[0]["ja"][:160],
               "incipit_en": sens[0]["en"][:200], "src": S_NICT}
        index.append(art)
        per_cat[CAT[code]] += 1
        fh = files.get(code) or (OUT / f"{CAT[code].replace(' ', '-')}.jsonl").open("w", encoding="utf-8")
        files[code] = fh
        fh.write(json.dumps({**{k: art[k] for k in ("id", "titolo", "titolo_en", "categoria")}, "frasi": sens},
                            ensure_ascii=False) + "\n")
    for fh in files.values():
        fh.close()
    index.sort(key=lambda x: (-x["copertura_kanji_pct"]["≤N2"], x["caratteri"]))
    (OUT / "_indice.json").write_text(json.dumps(index, ensure_ascii=False, indent=0), encoding="utf-8")
    soglie = {n: sum(1 for x in index if x["copertura_kanji_pct"][f"≤N{n}"] >= 95) for n in (3, 2, 1)}
    L = ["# Letture N1 — corpus NICT di Kyoto\n",
         f"Articoli: {len(index)}, frasi: {sum(x['frasi'] for x in index)} (giapponese + inglese controllato). "
         f"Fonte: {S_NICT}, CC BY-SA 3.0, attribuzione obbligatoria (LICENZE.md).\n",
         "| categoria | articoli |", "|---|---|"] + [f"| {c} | {n} |" for c, n in per_cat.most_common()]
    L.append(f"\nArticoli con almeno il 95% dei kanji leggibili: entro N3 {soglie[3]}, entro N2 {soglie[2]}, "
             f"entro N1 {soglie[1]}. Nota: è Wikipedia del 2008, con nomi propri e date fitte: lettura da N1.")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
