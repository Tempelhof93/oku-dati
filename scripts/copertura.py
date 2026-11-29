"""Copertura del vocabolario per livello: quante parole hanno furigana, accento, esempi, audio, relazioni.

Uso:  python -I -X utf8 scripts/copertura.py

Legge i file prodotti in data/ (e la lista Waller N5, perché il vocabolario N5 è già in Oku).
Scrive COPERTURA.md.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"


def js_object(path: Path, name: str) -> dict:
    if not path.exists():
        return {}
    t = path.read_text(encoding="utf-8")
    m = re.search(r"(?:globalThis\.)?" + re.escape(name) + r"(?: = Object\.assign\(globalThis\." + re.escape(name)
                  + r" \|\| \{\},|,) \{\n(.*?)\n\}\);", t, re.S)
    return json.loads("{" + m.group(1) + "}") if m else {}


def words_by_level() -> dict[int, list[tuple[str, str]]]:
    out = defaultdict(list)
    for n in (4, 3, 2, 1):
        t = (D / f"vocab-n{n}.js").read_text(encoding="utf-8")
        for line in t.split("BANK.push(\n", 1)[1].split("\n);", 1)[0].splitlines():
            b = json.loads(line.strip().rstrip(","))
            out[n].append((b["k"], b["r"]))
    with (ROOT / "sources/waller/n5.csv").open(encoding="utf-8") as f:
        out[5] = list(dict.fromkeys(((r["kanji"] or r["kana"]).strip(), r["kana"].strip()) for r in csv.DictReader(f)))
    return out


COLS = ["parole", "furigana¹", "accento", "accento verificato²", "esempi", "esempi con italiano",
        "audio (voce umana)", "audio (umana o sintetica)", "correlate/contrari"]


def table(groups: list[tuple[str, list[tuple[str, str]]]], S: dict) -> list[str]:
    L = ["| livello | " + " | ".join(COLS) + " |", "|---" * (len(COLS) + 1) + "|"]
    tot = defaultdict(int)
    for label, ws in groups:
        keys = [f"{k}|{r}" for k, r in ws]
        withk = [kk for kk, (k, r) in zip(keys, ws) if k != r]
        c = {
            "parole": len(ws),
            "furigana¹": (sum(1 for x in withk if x in S["furi"]), len(withk)),
            "accento": sum(1 for x in keys if x in S["tono"]),
            "accento verificato²": sum(1 for x in keys if S["tono"].get(x, {}).get("verificato")),
            "esempi": sum(1 for x in keys if x in S["ex"]),
            "esempi con italiano": sum(1 for x in keys if any(s["it"] for s in S["ex"].get(x, []))),
            "audio (voce umana)": sum(1 for x in keys if x in S["audio"]),
            "audio (umana o sintetica)": sum(1 for x in keys if x in S["audio"] or x in S["tts"]),
            "correlate/contrari": sum(1 for x in keys if x in S["rel"]),
        }
        cells = []
        for col in COLS:
            v = c[col]
            if col == "parole":
                cells.append(str(v))
                tot[col] += v
            else:
                num, den = v if isinstance(v, tuple) else (v, len(ws))
                cells.append(f"{num} ({100 * num / den:.0f}%)" if den else "—")
                tot[col] = (tot[col][0] + num, tot[col][1] + den) if isinstance(tot[col], tuple) else (num, den)
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    cells = [str(tot[col]) if col == "parole" else f"{tot[col][0]} ({100 * tot[col][0] / tot[col][1]:.0f}%)"
             for col in COLS]
    L.append("| **totale** | " + " | ".join(cells) + " |")
    return L


def sources() -> dict:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    furi, rel = {}, js_object(D / "relazioni.js", "RELAZIONI")
    for n in (4, 3, 2, 1):
        furi.update(js_object(D / f"vocab-n{n}.js", "FURIGANA"))
    furi.update(js_object(D / "n5-supplemento.js", "FURIGANA"))
    tono = {f"{k.split('|')[1]}|{k.split('|')[0]}": v for k, v in js_object(D / "tono.js", "TONO_META").items()}
    tono.update(js_object(D / "n5-supplemento.js", "ACCENTO_META"))
    for f in sorted((D / "estensione").glob("vocab-est-*.js")):
        furi.update(js_object(f, "FURIGANA"))
        tono.update(js_object(f, "ACCENTO_EST_META"))
        rel.update(js_object(f, "RELAZIONI_EST"))
    load = lambda p, key: json.loads(p.read_text(encoding="utf-8"))[key] if p.exists() else {}  # noqa: E731
    ex_p = D / "frasi" / "esempi-per-parola.json"
    return {"furi": furi, "tono": tono, "rel": rel,
            "ex": json.loads(ex_p.read_text(encoding="utf-8")) if ex_p.exists() else {},
            "audio": load(D / "audio" / "indice.json", "parole"), "tts": load(D / "audio" / "tts-indice.json", "parole")}


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from vocabolario import EST_LIVELLI, estensione
    W = words_by_level()
    S = sources()
    E = defaultdict(list)
    for k, r, n in estensione():
        E[n].append((k, r))
    L = [f"# Copertura del vocabolario per livello\n\nGenerato da `scripts/copertura.py` il {date.today().isoformat()}.\n",
         "¹ sulle sole parole che contengono kanji. ² accento confermato da due fonti indipendenti "
         "(Kanjium + Wikizionario).\n", "### Liste Waller\n"]
    L += table([(f"N{n}", W[n]) for n in (5, 4, 3, 2, 1)], S)
    if E:
        L += ["", "### Estensione (parole frequenti fuori dalle liste Waller, livello stimato dal kanji più difficile)\n"]
        L += table([(f"est. N{n}" if n else "est. oltre N1", E[n]) for n in EST_LIVELLI if E[n]], S)
        L += ["", "### Tutto insieme\n"]
        L += table([("liste Waller", [w for n in (5, 4, 3, 2, 1) for w in W[n]]),
                    ("estensione", [w for n in EST_LIVELLI for w in E[n]])], S)
    (ROOT / "COPERTURA.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
