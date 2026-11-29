"""Wikipedia italiana come TESTO DI CONSULTAZIONE per chi scrive le schede (approvato da Giorgio, 2026-11-29).

Uso:  python -I -X utf8 scripts/wiki_it.py      (dopo temi.py, cronologia.py, prefetture.py, calendario.py)

NON sono glosse e NON sono traduzioni: è l'incipit dell'articolo italiano collegato (via Wikidata) alla stessa voce
giapponese, scritto da altri, da leggere quando si prepara la propria spiegazione. Resta in un file a parte
(data/riferimento-it/), chiave = Q-id Wikidata, e nessun campo italiano dei dati dell'app viene riempito.
Fonte: it.wikipedia.org, API TextExtracts (prime 3 frasi), CC BY-SA 4.0 — attribuzione: «Wikipedia, contributori» + URL.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
OUT = D / "riferimento-it"
TODAY = date.today().isoformat()


def voci() -> dict[str, dict]:
    """qid → {itwiki, ja, blocchi}: da temi, cronologia, prefetture e calendario."""
    out = {}

    def add(x, blocco):
        if x.get("qid") and x.get("itwiki"):
            v = out.setdefault(x["qid"], {"itwiki": x["itwiki"], "ja": x["ja"], "blocchi": []})
            if blocco not in v["blocchi"]:
                v["blocchi"].append(blocco)

    for f in sorted((D / "temi").glob("*.json")):
        if not f.name.startswith("_"):
            d = json.loads(f.read_text(encoding="utf-8"))
            for x in d["voci_wikipedia"]:
                add(x, f"tema:{d['tema']}")
    for rel, key, blocco in (("storia/cronologia.json", None, "cronologia"),
                             ("geografia/prefetture.json", "prefetture", "prefetture"),
                             ("calendario/stagioni.json", "雑節", "calendario")):
        p = D / rel
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            for x in (d[key] if key else d):
                add(x, blocco)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    V = voci()
    titles = sorted({v["itwiki"] for v in V.values()})
    print(f"voci con articolo italiano: {len(V)} · pagine: {len(titles)}", flush=True)
    testi = {}
    for i in range(0, len(titles), 20):
        ch = titles[i:i + 20]
        r = wiki.api("it", action="query", prop="extracts", exintro="1", explaintext="1", exsentences="3",
                     titles="|".join(ch), redirects="1")
        q = r["query"]
        alias = {n["to"]: n["from"] for n in q.get("normalized", []) + q.get("redirects", [])}
        for p in q.get("pages", []):
            if p.get("missing"):
                continue
            t = p["title"]
            while t in alias:
                t = alias[t]
            testi[t] = (p.get("extract") or "").strip()
        if (i // 20) % 20 == 0:
            print(f"  {i + len(ch)}/{len(titles)}", flush=True)
    out = {}
    for qid, v in V.items():
        t = testi.get(v["itwiki"])
        if t:
            out[qid] = {"ja": v["ja"], "itwiki": v["itwiki"], "testo_it": t, "blocchi": v["blocchi"],
                        "url": "https://it.wikipedia.org/wiki/" + urllib.parse.quote(v["itwiki"].replace(" ", "_")),
                        "src": f"itwp:{TODAY}"}
    (OUT / "wikipedia-it.json").write_text(json.dumps(
        {"nota": "SOLO RIFERIMENTO per chi scrive le spiegazioni: incipit degli articoli di Wikipedia in italiano "
                 "(CC BY-SA 4.0, «Wikipedia, contributori» + url). Non sono glosse né traduzioni; non vanno copiati "
                 "nei campi italiani dell'app.", "generato": TODAY, "voci": out}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    per = {}
    for v in out.values():
        for b in v["blocchi"]:
            per[b] = per.get(b, 0) + 1
    L = [f"# Wikipedia italiana (solo riferimento) — riepilogo\n\nGenerato da `scripts/wiki_it.py` il {TODAY}. "
         f"Voci con incipit italiano: **{len(out)}** su {len(V)} collegate.\n", "| blocco | voci |", "|---|---|"]
    L += [f"| {b} | {n} |" for b, n in sorted(per.items(), key=lambda kv: -kv[1])]
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:3]))


if __name__ == "__main__":
    main()
