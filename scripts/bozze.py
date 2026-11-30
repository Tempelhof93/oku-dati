"""Le bozze delle glosse italiane scritte da Claude: blocchi da scrivere e unione nel file delle bozze.

Uso:  python -I -X utf8 scripts/bozze.py blocchi n3 [350]   → work/bozze/n3-01.tsv, n3-02.tsv, … (parole senza glossa né bozza)
      python -I -X utf8 scripts/bozze.py kanji [300]         → work/bozze/kanji-01.tsv, … (kanji senza glossa né bozza)
      python -I -X utf8 scripts/bozze.py unisci              → work/bozze/*.json dentro glosse/bozze-claude.json
      python -I -X utf8 scripts/bozze.py stato               → quante bozze mancano, livello per livello
I blocchi scritti stanno in work/bozze/<nome>.json ({"k|r": "glossa"}; per i kanji {"字": "glossa"}).
Le glosse dell'autore (banco N5, glosse/it.json) vincono sempre: qui si scrive solo dove mancano.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "work" / "bozze"
F = ROOT / "glosse" / "bozze-claude.json"
GRUPPI = ["n5", "n4", "n3", "n2", "n1", "est-n5", "est-n4", "est-n3", "est-n2", "est-n1", "est-oltre"]


def js(path: Path, nome: str):
    t = path.read_text(encoding="utf-8")
    i = t.index("=", t.index(nome)) + 1
    return json.loads(t[i:t.rindex(";")])


def parole(g: str) -> list[dict]:
    t = (ROOT / "app" / "dati" / f"parole-{g}.js").read_text(encoding="utf-8")
    m = re.search(r"OKU_PAROLE\[?[\"']?[^=]*=\s*(\[.*\]);?\s*$", t, re.S)
    if m:
        return json.loads(m.group(1))
    return json.loads(t[t.index("["):t.rindex("]") + 1])


def bozze() -> dict:
    return json.loads(F.read_text(encoding="utf-8")) if F.exists() else {"meta": {}, "parole": {}, "kanji": {}}


def blocchi(g: str, n: int):
    W.mkdir(parents=True, exist_ok=True)
    B = bozze()
    fatte = set(B["parole"]) | {k for f in W.glob("*.json") for k in json.loads(f.read_text(encoding="utf-8"))}
    righe = [f'{w["k"]}|{w["r"]}\t{(w.get("e") or "")[:70]}' for w in parole(g)
             if not w.get("m") and f'{w["k"]}|{w["r"]}' not in fatte]
    for i in range(0, len(righe), n):
        (W / f"{g}-{i // n + 1:02d}.tsv").write_text("\n".join(righe[i:i + n]), encoding="utf-8")
    print(f"{g}: {len(righe)} parole da scrivere in {(len(righe) + n - 1) // n} blocchi")


def kanji(n: int):
    W.mkdir(parents=True, exist_ok=True)
    t = (ROOT / "app" / "dati" / "kanji.js").read_text(encoding="utf-8")
    K = json.loads(t[t.index("{"):t.rindex("}") + 1])
    B = bozze()
    fatte = set(B.get("kanji", {})) | {k for f in W.glob("kanji-*.json") for k in json.loads(f.read_text(encoding="utf-8"))}
    righe = [f'{k}\tN{v.get("lv", "?")}\t{(v.get("en") or "")[:70]}' for k, v in K.items()
             if not v.get("it") and k not in fatte]
    for i in range(0, len(righe), n):
        (W / f"kanji-{i // n + 1:02d}.tsv").write_text("\n".join(righe[i:i + n]), encoding="utf-8")
    print(f"kanji: {len(righe)} da scrivere in {(len(righe) + n - 1) // n} blocchi")


def unisci():
    B = bozze()
    B.setdefault("kanji", {})
    np = nk = 0
    for f in sorted(W.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if f.name.startswith("kanji-"):
            B["kanji"].update(d); nk += len(d)
        else:
            B["parole"].update(d); np += len(d)
    F.write_text(json.dumps(B, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"unite: {np} parole e {nk} kanji dai blocchi · totale bozze: {len(B['parole'])} parole, {len(B['kanji'])} kanji")


def stato():
    B = bozze()
    for g in GRUPPI:
        try:
            P = parole(g)
        except FileNotFoundError:
            continue
        senza = [w for w in P if not w.get("m") and f'{w["k"]}|{w["r"]}' not in B["parole"]]
        print(f"{g:10} {len(P):6} parole · senza glossa né bozza: {len(senza)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "blocchi":
        blocchi(a[1], int(a[2]) if len(a) > 2 else 350)
    elif a[0] == "kanji":
        kanji(int(a[1]) if len(a) > 1 else 300)
    elif a[0] == "unisci":
        unisci()
    else:
        stato()
