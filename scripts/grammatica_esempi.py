"""Scelta degli esempi di grammatica: per ogni punto un'espressione regolare trova le candidate, poi si leggono e si scelgono.

Uso:  python -I -X utf8 scripts/grammatica_esempi.py candidate n3 [quante]   → work/bozze-gram/n3-candidate.txt
      python -I -X utf8 scripts/grammatica_esempi.py unisci                 → glosse/bozze-grammatica.json

Ingresso, in work/bozze-gram/:
    n3.txt          indice del punto in punti.json <TAB> espressione <TAB> spiegazione italiana (bozza)
    n3-scelte.txt   indice <TAB> numeri d'ordine delle candidate buone, separati da spazi (al massimo tre)
L'unione scrive {"spiegazioni": {"schema|livello": testo}, "esempi": {"schema|livello": [id Tatoeba]}}: le spiegazioni
sono bozze scritte da Claude e restano segnate come tali; quelle dell'autore stanno in glosse/it.json e vincono sempre.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "work" / "bozze-gram"
PUNTI = ROOT / "data" / "grammatica" / "punti.json"
OUT = ROOT / "glosse" / "bozze-grammatica.json"


def righe(p: Path) -> list[list[str]]:
    if not p.exists():
        return []
    return [r.split("\t") for r in p.read_text(encoding="utf-8").splitlines() if r.strip()]


def candidate(nome: str, quante: int = 8) -> None:
    from tatoeba import links_and_sentences
    from temi import level_for, load_levels
    kanji_lv, _ = load_levels()
    punti = json.loads(PUNTI.read_text(encoding="utf-8"))
    ja, it, en, lit, len_ = links_and_sentences()
    cand = [s for s in ja if s in lit or s in len_]
    lv = {}
    out, idx = [], {}
    for r in righe(W / f"{nome}.txt"):
        i, rx = int(r[0]), re.compile(r[1])
        n = punti[i]["livello"]
        hits = [s for s in cand if rx.search(ja[s]["t"])]
        for s in hits:
            if s not in lv:
                lv[s] = level_for(ja[s]["t"], kanji_lv)[1] or 0

        def voto(s: str):
            L = len(ja[s]["t"])
            return (lv[s] < n, s not in lit, not ja[s]["u"], abs(L - 18) if L < 40 else 60 + L)
        hits.sort(key=voto)
        scelte = hits[:quante]
        idx[i] = [int(s) for s in scelte]
        out.append(f"{i} {punti[i]['schema']}  [{len(hits)}]")
        for j, s in enumerate(scelte, 1):
            tr = next((it[x]["t"] for x in lit.get(s, []) if x in it), None)
            if tr is None:
                tr = "en: " + next((en[x]["t"] for x in len_.get(s, []) if x in en), "")
            out.append(f"  {j}. {ja[s]['t']} = {tr[:90]}")
    (W / f"{nome}-candidate.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (W / f"{nome}-candidate.json").write_text(json.dumps(idx), encoding="utf-8")
    print(f"{nome}: {len(idx)} punti, senza candidate: {[i for i, v in idx.items() if not v]}")


def unisci() -> None:
    punti = json.loads(PUNTI.read_text(encoding="utf-8"))
    B = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"spiegazioni": {}, "esempi": {}}
    rifatti = set()                                   # n3b.txt, n3c.txt…: seconde ricerche, senza spiegazione
    for f in sorted(x for x in W.glob("n*.txt") if "-" not in x.stem):
        for r in righe(f):
            p = punti[int(r[0])]
            if len(r) > 2 and r[2].strip():
                B["spiegazioni"][f"{p['schema']}|{p['livello']}"] = r[2].strip()
        cj = W / f"{f.stem}-candidate.json"
        if not cj.exists():
            continue
        idx = json.loads(cj.read_text(encoding="utf-8"))
        for r in righe(W / f"{f.stem}-scelte.txt"):
            p = punti[int(r[0])]
            nn = [int(x) for x in (r[1] if len(r) > 1 else "").split()]
            key = f"{p['schema']}|{p['livello']}"
            prima = B["esempi"].get(key, []) if key in rifatti else []
            rifatti.add(key)
            B["esempi"][key] = list(dict.fromkeys(prima + [idx[r[0]][k - 1] for k in nn]))[:3]
    B["nota"] = "Bozze di spiegazione scritte da Claude, da rivedere; esempi: id di frasi Tatoeba scelte e rilette."
    OUT.write_text(json.dumps(B, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    chiavi = {f"{p['schema']}|{p['livello']}" for p in punti}
    print(f"spiegazioni {len(B['spiegazioni'])} su {len(punti)}, esempi scelti per {len(B['esempi'])} punti; "
          f"chiavi sconosciute: {[k for k in {**B['spiegazioni'], **B['esempi']} if k not in chiavi]}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "candidate":
        candidate(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 8)
    elif sys.argv[1:2] == ["unisci"]:
        unisci()
    else:
        print(__doc__)
