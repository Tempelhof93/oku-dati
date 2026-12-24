"""道 oltre l'N5: divide in lezioni i kanji, le parole e la grammatica dall'N4 all'N1 (e i kanji «oltre N1»).

Uso:  python -I -X utf8 scripts/percorso.py      (lo chiama anche app_dati.py, dopo le parole e la grammatica)

Legge app/dati/kanji.js, parole-n4…n1.js, parole-est-*.js, grammatica.js.
Scrive:
  glosse/percorso.json         l'ordine delle lezioni: {"n4": [[kanji della lezione 1], …], …}. È la memoria del percorso:
                               le lezioni già decise non cambiano più (i progressi salvati ne usano il numero). Se le fonti
                               portano kanji nuovi, si aggiungono in fondo al livello.
  app/dati/percorso.js         OKU_PERC = {n4: {u: [[lezioni per unità]], k: ["会同事…", …], g: [quanti punti di grammatica], n: parole},
                               a: {parola: [tutte le sue letture, se più d'una]}}
  app/dati/percorso-n4…n1.js   OKU_PERC_P["n4"] = [{w: ["parola|lettura", …], x: [parole d'esempio da altri gruppi]}, …]

Regole:
  - i kanji seguono l'ordine di kanji.js (frequenza d'uso, KANJIDIC2), 6 per lezione, 8 nell'N1;
  - ogni parola delle liste JLPT del livello entra in una lezione sola: quella in cui si impara il suo ultimo kanji.
    Le parole senza kanji di quel livello (solo kana, solo kanji più facili o più rari) riempiono le lezioni più vuote;
  - un kanji senza parole nella lezione riceve fino a due esempi da altri gruppi, scegliendo quelli con meno kanji ignoti;
  - i punti di grammatica del livello si distribuiscono in parti uguali, nell'ordine della lista.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app" / "dati"
MEM = ROOT / "glosse" / "percorso.json"
PER_LEZIONE = {4: 6, 3: 6, 2: 6, 1: 8}
PER_UNITA = {4: 6, 3: 6, 2: 6, 1: 8}


def leggi(nome: str, segno: str):
    t = (OUT / f"{nome}.js").read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(t[t.index(segno) + len(segno):])[0]


def js(v) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def unita(n: int, per: int) -> list[int]:
    """n lezioni in unità quasi uguali, di circa «per» lezioni."""
    q = max(1, round(n / per))
    return [n * (i + 1) // q - n * i // q for i in range(q)]


def main() -> None:
    K = leggi("kanji", "window.OKU_KANJI=")
    G = leggi("grammatica", "window.OKU_GRAM=")
    gruppi = [f"n{n}" for n in (5, 4, 3, 2, 1)] + [f"est-n{n}" for n in (5, 4, 3, 2, 1)] + ["est-oltre"]
    P = {g: leggi(f"parole-{g}", f'["{g}"]=') for g in gruppi if (OUT / f"parole-{g}.js").exists()}
    mem = json.loads(MEM.read_text(encoding="utf-8")) if MEM.exists() else {}
    # i kanji raccontati negli otto volumi sono quelli della lista N5; gli stimati N5 si imparano all'inizio dell'N4
    noti = {k for k, v in K.items() if v["lv"] == 5 and not v.get("st")}
    indice = {}
    for n in (4, 3, 2, 1):
        g = f"n{n}"
        lv = {4: (5, 4), 3: (3,), 2: (2,), 1: (1, 0)}[n]
        tutti = [k for x in sorted(lv, reverse=True) for k, v in K.items() if v["lv"] == x and k not in noti]
        if n == 4:                                        # prima i kanji della lista N4, poi i pochi stimati N5 e N4
            tutti.sort(key=lambda k: bool(K[k].get("st")))
        lez = [[k for k in l] for l in mem.get(g, [])]
        gia = {k for l in lez for k in l} | {k for h, ll in mem.items() if h != g and h[0] == "n" for l in ll for k in l}
        nuovi = [k for k in tutti if k not in gia]
        m = PER_LEZIONE[n]
        if nuovi and not lez:                             # prima volta: lezioni quasi uguali, senza un avanzo minuscolo
            q = -(-len(nuovi) // m)
            lez = [nuovi[len(nuovi) * i // q:len(nuovi) * (i + 1) // q] for i in range(q)]
        else:
            lez += [nuovi[i:i + m] for i in range(0, len(nuovi), m)]
        mem[g] = lez
        dove = {k: i for i, l in enumerate(lez) for k in l}
        parole: list[list[dict]] = [[] for _ in lez]
        libere = []
        for w in P[g]:
            i = [dove[c] for c in w["k"] if c in dove]
            (parole[max(i)] if i else libere).append(w)
        for w in libere:
            min(parole, key=len).append(w)
        # esempi per i kanji rimasti senza parole nella loro lezione
        conosciuti, dati = set(noti), []
        altrove: dict[str, list] = {}
        for h, ws in P.items():
            for w in ws:
                for c in set(w["k"]) & dove.keys():
                    altrove.setdefault(c, []).append((h, w))
        senza = 0
        for l, ws in zip(lez, parole):
            conosciuti |= set(l)
            ws.sort(key=lambda w: (not any(c in l for c in w["k"]), sum(c in K and c not in conosciuti for c in w["k"])))
            x, gia_x = [], {(w["k"], w["r"]) for w in ws}
            for c in l:
                if any(c in w["k"] for w in ws):
                    continue
                cand = sorted((hw for hw in altrove.get(c, []) if (hw[1]["k"], hw[1]["r"]) not in gia_x),
                              key=lambda hw: (sum(d in K and d not in conosciuti for d in hw[1]["k"]), len(hw[1]["k"])))
                for _, w in cand[:2]:
                    gia_x.add((w["k"], w["r"]))
                    x.append({f: w[f] for f in ("k", "r", "m", "mb", "e", "f", "h", "s") if f in w})
                senza += not cand
            dati.append({"w": [f"{w['k']}|{w['r']}" for w in ws], **({"x": x} if x else {})})
        ng = sum(p["lv"] == n for p in G)
        indice[g] = {"u": unita(len(lez), PER_UNITA[n]), "k": ["".join(l) for l in lez],
                     "g": [ng * (i + 1) // len(lez) - ng * i // len(lez) for i in range(len(lez))],
                     "n": sum(map(len, parole))}
        (OUT / f"percorso-{g}.js").write_text(
            f"/* Oku — 道: le parole di ogni lezione, {g.upper()} (scripts/percorso.py). CC BY-SA 4.0 */\n"
            f"(window.OKU_PERC_P=window.OKU_PERC_P||{{}})[{js(g)}]=" + js(dati) + ";\n", encoding="utf-8")
        c = sorted(map(len, parole))
        print(f"  {g}: {len(tutti)} kanji, {len(lez)} lezioni, {len(indice[g]['u'])} unità, {indice[g]['n']} parole "
              f"({c[0]}–{c[-1]} per lezione, mediana {c[len(c) // 2]}), {ng} punti; kanji senza alcuna parola: {senza}")
    # le parole che si leggono in più modi: negli esercizi un'altra lettura giusta non può stare fra le risposte sbagliate
    letture: dict[str, list] = {}
    for ws in P.values():
        for w in ws:
            if w["r"] not in letture.setdefault(w["k"], []):
                letture[w["k"]].append(w["r"])
    indice["a"] = {k: r for k, r in letture.items() if len(r) > 1}
    print(f"  parole con più letture: {len(indice['a'])}")
    (OUT / "percorso.js").write_text("/* Oku — 道: le lezioni dall'N4 all'N1 (scripts/percorso.py) */\nwindow.OKU_PERC=" +
                                     js(indice) + ";\n", encoding="utf-8")
    righe = [f'  "{g}": [\n' + ",\n".join("    " + json.dumps("".join(l), ensure_ascii=False) for l in ll) + "\n  ]"
             for g, ll in mem.items()]
    MEM.write_text("{\n" + ",\n".join(righe) + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
