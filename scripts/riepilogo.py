"""Riepilogo di tutto il materiale raccolto: CONTENUTI.md.

Uso:  python -I -X utf8 scripts/riepilogo.py

Per ogni blocco: quante voci, e quante sono leggibili a ciascun livello JLPT
(lv_lettura: il kanji più difficile; una voce «leggibile a N3» non contiene kanji oltre N3).
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def cumul(items) -> str:
    """Leggibili (cumulativo): a N5, entro N4, entro N3, entro N2, entro N1; oltre N1."""
    c = Counter(x.get("lv_lettura") for x in items)
    acc, cells = 0, []
    for n in (5, 4, 3, 2, 1):
        acc += c[n]
        cells.append(str(acc))
    return " | ".join(cells) + f" | {c[0]}"


def main():
    L = [f"# Contenuti raccolti per Oku\n\nGenerato da `scripts/riepilogo.py` il {date.today().isoformat()}. "
         "Fonti e licenze: `CATALOGO-FONTI.md`, `LICENZE.md`.\n",
         "Le colonne N5…N1 sono **cumulative**: quante voci si leggono conoscendo i kanji fino a quel livello. "
         "«oltre» = contiene almeno un kanji fuori dalle liste JLPT.\n",
         "| blocco | voci | N5 | ≤N4 | ≤N3 | ≤N2 | ≤N1 | oltre |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for f in sorted((D / "temi").glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = load(f)
        items = d["lessico_jmdict"] + d["voci_wikipedia"] + d.get("voci_wikizionario", [])
        rows.append((f"tema · {d['tema']}", items))
    for name, key in (("百人一首", "hyakunin-isshu"), ("haiku di Bashō", "basho-haiku")):
        x = load(D / "classici" / f"{key}.json")
        if x:
            rows.append((f"classici · {name}", x))
    t = load(D / "classici" / "testi.json")
    if t:
        rows.append(("classici · testi di lettura", t))
    c = load(D / "storia" / "cronologia.json")
    if c:
        rows.append(("storia · cronologia (ere, periodi, imperatori, shōgun)", c))
    cz = load(D / "canzoni" / "canzoni.json")
    if cz:
        rows.append(("musica · canzoni e filastrocche (testi interi)", cz))
    cal = load(D / "calendario" / "stagioni.json")
    if cal:
        rows.append(("calendario · 二十四節気 + 七十二候 + 雑節", cal["二十四節気"] + cal["七十二候"] + cal["雑節"]))
    pf = load(D / "geografia" / "prefetture.json")
    if pf:
        rows.append(("geografia · prefetture", pf["prefetture"]))
    fr = load(D / "frasi" / "frasi-ja-it.json")
    if fr:
        rows.append(("frasi Tatoeba con italiano", fr))
    for name, items in rows:
        L.append(f"| {name} | {len(items)} | {cumul(items)} |")
    n = load(D / "dialetti" / "ninjal.json")
    if n:
        b = [x for r in n for x in r["battute"]]
        L.append(f"| dialetti NINJAL (battute; livello del testo standard) | {len(b)} | "
                 f"{cumul([{'lv_lettura': x['lv_standard']} for x in b])} |")
    ao = load(D / "letture" / "aozora.json")
    if ao:
        L.append(f"| letture Aozora (racconti interi; livello = kanji più difficile) | {len(ao)} | {cumul(ao)} |")
        for soglia in (90, 95):
            per = {n: sum(1 for x in ao if x["copertura_kanji_pct"][f"≤N{n}"] >= soglia) for n in (4, 3, 2)}
            L.append(f"|  …racconti con almeno il {soglia}% dei kanji noti | — | — | {per[4]} | {per[3]} | {per[2]} | — | — |")
    ky = load(D / "letture" / "kyoto" / "_indice.json")
    if ky:
        L.append(f"| letture N1 · corpus NICT di Kyoto (articoli ja–en) | {len(ky)} | {cumul(ky)} |")
        per = {n: sum(1 for x in ky if x["copertura_kanji_pct"][f"≤N{n}"] >= 95) for n in (3, 2, 1)}
        L.append(f"|  …articoli con almeno il 95% dei kanji noti | — | — | — | {per[3]} | {per[2]} | {per[1]} | — |")
    ex = load(D / "frasi" / "esempi-per-parola.json")
    tr = {n: load(D / "tratti" / f"n{n}.json") for n in (5, 4, 3, 2, 1)}
    L.append("\n## Collegamenti ai kanji e al vocabolario\n")
    if ex:
        L.append(f"- Parole con frasi d'esempio verificate (Tatoeba): **{len(ex)}**")
    L.append("- Kanji con ordine dei tratti (KanjiVG): " +
             ", ".join(f"N{n} {len(v)}" for n, v in tr.items() if v) +
             (f", estensione {len(load(D / 'tratti' / 'estensione.json') or {})}" if (D / "tratti" / "estensione.json").exists() else ""))
    og = D / "kanji-origine.js"
    if og.exists():
        L.append(f"- Kanji con origine (字源, Wikizionario): **{og.read_text(encoding='utf-8').count(chr(10) + '  ')}**")
    if pf:
        nl = sum(len(v) for p in pf["prefetture"] for v in p["collegamenti"].values())
        L.append(f"- Prefetture collegate a temi, dialetti e canzoni: {len(pf['prefetture'])} prefetture, **{nl}** collegamenti")
    ke = D / "estensione" / "kanji-est.js"
    if ke.exists():
        L.append(f"- Estensione dei kanji (KJ_EST, livello stimato): **{ke.read_text(encoding='utf-8').split('globalThis.COMP_EST')[0].count(chr(10) + '  ')}** kanji")
    it = load(D / "riferimento-it" / "wikipedia-it.json")
    if it:
        L.append(f"- Testo di consultazione in italiano (Wikipedia it, solo per chi scrive): **{len(it['voci'])}** voci")
    kt = load(D / "temi" / "_kanji-temi.json")
    if kt:
        top = sorted(kt.items(), key=lambda kv: -sum(len(v) for v in kv[1].values()))[:15]
        L.append(f"- Kanji che compaiono in almeno un tema: **{len(kt)}**. I più trasversali: " +
                 " ".join(f"{k}({len(v)} temi)" for k, v in top))
    (ROOT / "CONTENUTI.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
