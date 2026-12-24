"""Elenco delle parole del vocabolario, condiviso dagli script che le usano (esempi, audio, accento, copertura).

- waller():     liste Waller N5–N1 (N5 dalla lista, perché il suo vocabolario è già in Oku; N4–N1 da data/vocab-n*.js)
- estensione(): parole frequenti di JMdict fuori dalle liste Waller (data/estensione/, scripts/estensione.py),
                con livello STIMATO dal kanji più difficile (0 = kanji oltre N1)
Ogni voce è (scrittura, lettura, livello).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
EST = D / "estensione"
EST_LIVELLI = (5, 4, 3, 2, 1, 0)


def records(path: Path, name: str = "BANK") -> list[dict]:
    """Le voci di un blocco «NAME.push(\\n …\\n);» (una voce per riga)."""
    if not path.exists():
        return []
    t = path.read_text(encoding="utf-8")
    if f"{name}.push(\n" not in t:
        return []
    body = t.split(f"{name}.push(\n", 1)[1].split("\n);", 1)[0]
    return [json.loads(l.strip().rstrip(",")) for l in body.splitlines() if l.strip()]


def est_file(n: int) -> Path:
    return EST / (f"vocab-est-n{n}.js" if n else "vocab-est-oltre-n1.js")


def waller() -> list[tuple[str, str, int]]:
    out = []
    for n in (4, 3, 2, 1):
        out += [(b["k"], b["r"], n) for b in records(D / f"vocab-n{n}.js")]
    with (ROOT / "sources/waller/n5.csv").open(encoding="utf-8") as f:
        out += [((r["kanji"] or r["kana"]).strip(), r["kana"].strip(), 5) for r in csv.DictReader(f)]
    return list(dict.fromkeys(out))


def estensione() -> list[tuple[str, str, int]]:
    return [(b["k"], b["r"], b["lv"]) for n in EST_LIVELLI for b in records(est_file(n), "BANK_EST")]


def kanji_oltre() -> set[str]:
    """Kanji che compaiono nelle parole dell'estensione (compresi quelli fuori da ogni lista: 阪, 韓, 狼…)."""
    return {c for k, _, _ in estensione() for c in k if "㐀" <= c <= "鿿"}


def tutte() -> list[tuple[str, str, int, bool]]:
    """(scrittura, lettura, livello, è_estensione); una parola Waller ha la precedenza."""
    seen, out = set(), []
    for k, r, n in waller():
        if (k, r) not in seen:
            seen.add((k, r))
            out.append((k, r, n, False))
    for k, r, n in estensione():
        if (k, r) not in seen:
            seen.add((k, r))
            out.append((k, r, n, True))
    return out
