"""Ossatura della grammatica: punti per livello + frasi d'esempio Tatoeba. Spiegazioni da scrivere a mano.

Uso:  python -I -X utf8 scripts/grammatica.py

Fonte dei punti: Japanese Language Data (jkindrix), grammar.json, CC BY-SA 4.0 — **bozza** (595 punti,
nessuno revisionato da un madrelingua). Se ne prendono SOLO id, schema e livello: le loro spiegazioni,
note ed esempi NON vengono copiati (decisione di Giorgio, opzione 1).
Esempi: frasi Tatoeba che contengono la parte giapponese dello schema, preferendo quelle con traduzione
italiana e con kanji leggibili al livello del punto. Ricerca per sottostringa: va controllata in revisione
(es. 〜ものの può comparire dentro ものの見方).

Produce data/grammatica/punti.json e grammatica-da-scrivere-N{5..1}.tsv (colonna spiegazione_it vuota).
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tatoeba import S_TAT, links_and_sentences  # noqa: E402
from temi import level_for, load_levels  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "grammatica" / "jkindrix-grammar.json"
OUT = ROOT / "data" / "grammatica"
S_GR = "jkindrix-grammatica:2026-04-14 (bozza non revisionata)"
JA = re.compile(r"[ぁ-ゖァ-ヺー㐀-䶿一-鿿々]+")


def keys_for(pattern: str) -> list[str]:
    """Parti giapponesi cercabili dello schema. «V-て form + あげる» → てあげる / であげる."""
    p = re.sub(r"\([^)]*\)|（[^）]*）", " ", pattern).replace("～", "").replace("〜", "")
    keys = []
    for alt in re.split(r"\s+/\s+|／", p):
        parts = [x.strip() for x in alt.split("+")]
        for i, part in enumerate(parts):
            for chunk in JA.findall(part):
                before = parts[i - 1] if i else ""
                if re.search(r"て[- ]?form|て形|-te", before, re.I) and not chunk.startswith(("て", "で")):
                    keys += ["て" + chunk, "で" + chunk]
                elif len(chunk) >= 2:
                    keys.append(chunk)
    return list(dict.fromkeys(k for k in keys if len(k) >= 2))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kanji_lv, _ = load_levels()
    pts = json.loads(SRC.read_text(encoding="utf-8"))["grammar_points"]
    ja, it, en, links_it, links_en = links_and_sentences()
    cand = [s for s in ja if s in links_it or s in links_en]
    lv_of = {}
    out, stats = [], Counter()
    for g in pts:
        n = int(g["level"][1])
        keys = keys_for(g["pattern"])
        hits = []
        if keys:
            for sid in cand:
                t = ja[sid]["t"]
                if any(k in t for k in keys):
                    if sid not in lv_of:
                        lv_of[sid] = level_for(t, kanji_lv)[1]
                    hits.append(sid)
        # leggibili al livello del punto (lv_lettura ≥ n), poi con italiano, poi le più corte
        hits.sort(key=lambda s: (not (lv_of[s] and lv_of[s] >= n), s not in links_it, len(ja[s]["t"])))
        ex = [{"id": int(s), "ja": ja[s]["t"], "autore": ja[s]["u"], "lv_lettura": lv_of[s],
               "it": [{"t": it[x]["t"], "autore": it[x]["u"]} for x in links_it.get(s, []) if x in it][:1],
               "en": [{"t": en[x]["t"], "autore": en[x]["u"]} for x in links_en.get(s, []) if x in en][:1],
               "src": S_TAT} for s in hits[:5]]
        stats[(g["level"], "con esempi" if ex else ("senza chiave" if not keys else "nessuna frase"))] += 1
        out.append({"id": g["id"], "schema": g["pattern"], "livello": n, "chiavi_ricerca": keys,
                    "frasi_trovate": len(hits), "esempi": ex, "spiegazione_it": "", "src": S_GR})
    out.sort(key=lambda x: (-x["livello"], x["id"]))
    (OUT / "punti.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for n in (5, 4, 3, 2, 1):
        with (ROOT / f"grammatica-da-scrivere-N{n}.tsv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(["id", "schema", "chiavi", "esempio_ja", "esempio_it", "esempio_en", "frasi_trovate",
                        "spiegazione_it"])
            for x in out:
                if x["livello"] != n:
                    continue
                e = x["esempi"][0] if x["esempi"] else {}
                w.writerow([x["id"], x["schema"], " / ".join(x["chiavi_ricerca"]), e.get("ja", ""),
                            (e.get("it") or [{}])[0].get("t", ""), (e.get("en") or [{}])[0].get("t", ""),
                            x["frasi_trovate"], ""])
    L = ["# Grammatica — ossatura\n",
         f"Punti: {len(out)} (fonte: {S_GR}, CC BY-SA 4.0; presi solo schema e livello). "
         f"Esempi: Tatoeba ({S_TAT}).\n",
         "| livello | punti | con esempi | nessuna frase trovata | schema senza parte cercabile |", "|---|---|---|---|---|"]
    for n in (5, 4, 3, 2, 1):
        lv = f"N{n}"
        tot = sum(v for (l, _), v in stats.items() if l == lv)
        L.append(f"| {lv} | {tot} | {stats[(lv, 'con esempi')]} | {stats[(lv, 'nessuna frase')]} | "
                 f"{stats[(lv, 'senza chiave')]} |")
    L.append("\nGli esempi sono trovati per sottostringa: controllarli in revisione. Gli schemi «senza parte "
             "cercabile» sono quelli fatti solo di categorie (es. «V-ます stem + ながら» ha la chiave ながら, ma "
             "«Noun + の + Noun» non ne ha): per quelli l'esempio va scelto a mano.")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
