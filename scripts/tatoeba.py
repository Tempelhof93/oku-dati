"""Frasi d'esempio da Tatoeba, collegate al vocabolario di Oku.

Uso:  python -I -X utf8 scripts/tatoeba.py

Licenza: testi Tatoeba CC BY 2.0 FR (alcune frasi CC0). L'attribuzione è per autore di frase:
ogni frase porta `autore` e l'ID (https://tatoeba.org/it/sentences/show/<id>).
Le traduzioni italiane sono di persone (utenti Tatoeba), non generate: si possono mostrare come
traduzioni della frase, ma NON sono glosse delle parole (quelle le scrive Giorgio).

Produce data/frasi/:
  frasi-ja-it.json      tutte le frasi giapponesi con almeno una traduzione italiana
  esempi-per-parola.json  (k|r) → fino a 6 frasi, preferendo quelle con italiano, poi le più corte
  _RIEPILOGO.md
"""
from __future__ import annotations

import bz2
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from temi import level_for, load_levels  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "sources" / "tatoeba"
OUT = ROOT / "data" / "frasi"
csv.field_size_limit(10 ** 7)


def src_date(p: Path) -> str:
    return datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).date().isoformat()


S_TAT = f"tatoeba:{src_date(T / 'jpn_sentences_detailed.tsv.bz2')}"


def rows(name: str):
    with bz2.open(T / name, "rt", encoding="utf-8", newline="") as f:
        for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            yield r


def sentences(name: str, keep: set | None = None) -> dict:
    out = {}
    for r in rows(name):
        if keep is None or r[0] in keep:
            out[r[0]] = {"t": r[2], "u": r[3] if r[3] != "\\N" else ""}
    return out


FURI = re.compile(r"\[([^|\]]+)\|([^\]]+)\]")
KANJI_1 = re.compile(r"[㐀-䶿一-鿿豈-﫿々]")


def units(markup: str) -> list[tuple[str, str]]:
    """Unità (scrittura, lettura): [場所|ば|しょ] → (場,ば)(所,しょ); [今日|きょう] → (今日,きょう); か → (か,か)."""
    out, pos = [], 0
    for m in FURI.finditer(markup):
        out += [(c, c) for c in markup[pos:m.start()]]
        surf, rd = m.group(1), m.group(2).split("|")
        out += list(zip(surf, rd)) if len(rd) == len(surf) else [(surf, "".join(rd))]
        pos = m.end()
    return out + [(c, c) for c in markup[pos:]]


def find_word(us: list[tuple[str, str]], k: str, r: str) -> bool:
    """La parola deve iniziare e finire su confini di unità, con scrittura e lettura identiche."""
    for i in range(len(us)):
        s = rd = ""
        for j in range(i, len(us)):
            s += us[j][0]
            rd += us[j][1]
            if not k.startswith(s):
                break
            if s == k:
                if rd == r or (k == r):
                    return True
                break
    return False


def unambiguous_writings() -> dict[str, str]:
    """Scritture con kanji che in tutto JMdict hanno UNA sola lettura: scrittura → lettura."""
    from temi import load_jmd
    words, _ = load_jmd()
    readings = defaultdict(set)
    for w in words:
        for kj in w["kanji"]:
            for kn in w["kana"]:
                if "*" in kn["appliesToKanji"] or kj["text"] in kn["appliesToKanji"]:
                    readings[kj["text"]].add(kn["text"])
    return {k: next(iter(v)) for k, v in readings.items() if len(v) == 1}


PARTICELLE = set("のにとはがをでもへや")


def stem_writings() -> set[str]:
    """Tutte le scritture con kanji di JMdict (per riconoscere «parola + particella»)."""
    from temi import load_jmd
    words, _ = load_jmd()
    return {kj["text"] for w in words for kj in w["kanji"]}


def links_and_sentences():
    """Frasi giapponesi, italiane e inglesi collegate (usato anche da grammatica.py)."""
    ja = sentences("jpn_sentences_detailed.tsv.bz2")
    links_it, links_en = defaultdict(list), defaultdict(list)
    for a, b in rows("jpn-ita_links.tsv.bz2"):
        links_it[a].append(b)
    for a, b in rows("jpn-eng_links.tsv.bz2"):
        links_en[a].append(b)
    it = sentences("ita_sentences_detailed.tsv.bz2", {b for v in links_it.values() for b in v})
    en = sentences("eng_sentences_detailed.tsv.bz2", {b for v in links_en.values() for b in v})
    return ja, it, en, links_it, links_en


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kanji_lv, vocab_lv = load_levels()
    from vocabolario import estensione   # parole frequenti fuori dalle liste Waller (livello stimato)
    est_lv = {(k, r): (f"est-N{n}" if n else "est-oltre") for k, r, n in estensione() if (k, r) not in vocab_lv}
    lv_of = {**est_lv, **vocab_lv}
    print("carico Tatoeba…")
    ja = sentences("jpn_sentences_detailed.tsv.bz2")
    links_it, links_en = defaultdict(list), defaultdict(list)
    for a, b in rows("jpn-ita_links.tsv.bz2"):
        links_it[a].append(b)
    for a, b in rows("jpn-eng_links.tsv.bz2"):
        links_en[a].append(b)
    it = sentences("ita_sentences_detailed.tsv.bz2", {b for v in links_it.values() for b in v})
    en = sentences("eng_sentences_detailed.tsv.bz2", {b for v in links_en.values() for b in v})
    furi, furi_ok = {}, set()
    for r in rows("jpn_transcriptions.tsv.bz2"):
        if len(r) >= 5 and r[2] == "Hrkt":
            furi[r[0]] = r[4]
            if r[3] not in (r"\N", ""):     # trascrizione revisionata da un utente
                furi_ok.add(r[0])
    print(f"frasi ja {len(ja)} · con it {len(links_it)} · con en {len(links_en)} · furigana {len(furi)} (revisionati {len(furi_ok)})")

    # parole del vocabolario (Waller N5–N1), cercate per scrittura e confermate dalla lettura
    words = sorted(lv_of, key=lambda kr: -len(kr[0]))
    by_first = defaultdict(list)
    for k, r in words:
        by_first[k[0]].append((k, r))

    def record(sid: str) -> dict:
        s = ja[sid]
        ks, lv = level_for(s["t"], kanji_lv)
        return {"id": int(sid), "ja": s["t"], "furigana": furi.get(sid), "furigana_revisionata": sid in furi_ok, "autore": s["u"],
                "it": [{"id": int(x), "t": it[x]["t"], "autore": it[x]["u"]} for x in links_it.get(sid, []) if x in it],
                "en": [{"id": int(x), "t": en[x]["t"], "autore": en[x]["u"]} for x in links_en.get(sid, []) if x in en][:2],
                "kanji": ks, "lv_lettura": lv, "src": S_TAT}

    # 1) tutte le frasi con italiano
    con_it = [record(s) for s in links_it if s in ja]
    con_it.sort(key=lambda x: (-x["lv_lettura"] if x["lv_lettura"] else 9, len(x["ja"])))
    (OUT / "frasi-ja-it.json").write_text(json.dumps(con_it, ensure_ascii=False, indent=0), encoding="utf-8")

    # 2) esempi per parola. Regola della lettura:
    #    - scrittura AMBIGUA in JMdict (金 = かね/きん): servono furigana revisionati che confermino la lettura;
    #    - scrittura UNIVOCA (挨拶 = solo あいさつ): basta che la parola compaia con i suoi confini.
    unambiguous = unambiguous_writings()
    stems = stem_writings()

    def risky(k: str) -> bool:
        """Parola autonoma + particella (本の, 気に): nel testo può essere solo la parola seguita dalla particella."""
        return len(k) >= 2 and k[-1] in PARTICELLE and k[:-1] in stems

    def match(index: dict) -> dict:
        ex = defaultdict(list)
        for sid in ja:
            if not (sid in links_it or sid in links_en):
                continue
            markup = furi.get(sid)
            reviewed = sid in furi_ok and markup
            text = ja[sid]["t"]
            us = None
            seen = set()
            for i, ch in enumerate(text):
                for k, r in index.get(ch, []):
                    if (k, r) in seen or not text.startswith(k, i):
                        continue
                    if k != r and unambiguous.get(k) != r:   # ambigua: serve la lettura confermata
                        if not reviewed:
                            continue
                        us = us or units(markup)
                        if not find_word(us, k, r):
                            continue
                    before = text[i - 1] if i else ""
                    after = text[i + len(k)] if i + len(k) < len(text) else ""
                    if k != r and (KANJI_1.match(before) or KANJI_1.match(after)):  # dentro un composto (鳴管)
                        continue
                    if k == r and len(k) < 3:         # parole in soli kana troppo corte: troppi falsi positivi
                        continue
                    if risky(k):                       # 本の = 本 + の: segmentazione non verificabile
                        continue
                    seen.add((k, r))
                    ex[(k, r)].append(sid)
        return ex

    ex = match(by_first)

    # 2b) esempi per le voci dei temi (cucina, storia, bonsai…) non già nel vocabolario
    temi_words = set()
    for f in sorted((ROOT / "data" / "temi").glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for x in d["lessico_jmdict"] + d["voci_wikipedia"] + d.get("voci_wikizionario", []):
            if x.get("kana") and x["ja"] != x["kana"] and (x["ja"], x["kana"]) not in lv_of:
                temi_words.add((x["ja"], x["kana"]))
    idx_t = defaultdict(list)
    for k, r in sorted(temi_words, key=lambda kr: -len(kr[0])):
        idx_t[k[0]].append((k, r))
    ex_t = match(idx_t)
    esempi_t = {}
    for (k, r), sids in ex_t.items():
        sids.sort(key=lambda s: (s not in links_it, len(ja[s]["t"])))
        esempi_t[f"{k}|{r}"] = [record(s) for s in sids[:3]]
    (OUT / "esempi-temi.json").write_text(json.dumps(esempi_t, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"voci dei temi con esempi: {len(esempi_t)} su {len(temi_words)}")
    esempi, covered = {}, defaultdict(int)
    for (k, r), sids in ex.items():
        sids.sort(key=lambda s: (s not in links_it, len(ja[s]["t"])))
        esempi[f"{k}|{r}"] = [record(s) for s in sids[:6]]
        covered[lv_of[(k, r)]] += 1
    # 3) ripiego: corpus NICT di Kyoto (ja + inglese NICT) per le parole ancora senza esempi,
    #    SOLO scritture univoche (nessuna lettura da verificare), frasi brevi preferite
    covered_nict = defaultdict(int)
    nict_dir = ROOT / "data" / "letture" / "kyoto"
    missing = [(k, r) for (k, r) in lv_of if f"{k}|{r}" not in esempi and k != r and unambiguous.get(k) == r]
    if nict_dir.exists() and missing:
        idx_n = defaultdict(list)
        for k, r in sorted(missing, key=lambda kr: -len(kr[0])):
            idx_n[k[0]].append((k, r))
        found = defaultdict(list)
        for f in sorted(nict_dir.glob("*.jsonl")):
            for line in f.open(encoding="utf-8"):
                art = json.loads(line)
                for j, s in enumerate(art["frasi"]):
                    text = s["ja"]
                    if not s["en"] or len(text) > 80:
                        continue
                    for i, ch in enumerate(text):
                        for k, r in idx_n.get(ch, []):
                            if len(found.get((k, r), ())) >= 20 or not text.startswith(k, i):
                                continue
                            before = text[i - 1] if i else ""
                            after = text[i + len(k)] if i + len(k) < len(text) else ""
                            if KANJI_1.match(before) or KANJI_1.match(after) or risky(k):
                                continue
                            found[(k, r)].append((len(text), art["id"], j, text, s["en"], art["titolo"]))
        for (k, r), hits in found.items():
            hits.sort()
            esempi[f"{k}|{r}"] = [{"id": f"nict:{aid}:{j}", "ja": t, "furigana": None, "furigana_revisionata": False,
                                   "autore": f"Wikipedia («{tit}») / traduzione NICT", "it": [],
                                   "en": [{"t": en, "autore": "NICT"}], "kanji": level_for(t, kanji_lv)[0],
                                   "lv_lettura": level_for(t, kanji_lv)[1], "src": "nict-kyoto:2.01"}
                                  for _, aid, j, t, en, tit in hits[:3]]
            covered_nict[lv_of[(k, r)]] += 1
    (OUT / "esempi-per-parola.json").write_text(json.dumps(esempi, ensure_ascii=False, indent=0), encoding="utf-8")

    tot = defaultdict(int)
    for kr, n in lv_of.items():
        tot[n] += 1
    L = [f"# Frasi Tatoeba — riepilogo\n", f"Fonte: {S_TAT} (CC BY 2.0 FR, attribuzione per autore di frase).\n",
         f"- Frasi giapponesi con traduzione italiana: **{len(con_it)}** (`frasi-ja-it.json`)",
         f"- Parole del vocabolario Waller con almeno un esempio verificato dalla lettura (furigana):"]
    for n in (5, 4, 3, 2, 1):
        L.append(f"  - N{n}: {covered[n] + covered_nict[n]} / {tot[n]} "
                 f"(Tatoeba {covered[n]}, corpus NICT {covered_nict[n]})")
    L.append("- Parole dell'estensione (fuori dalle liste Waller, livello stimato):")
    for n in sorted({v for v in est_lv.values()}):
        L.append(f"  - {n}: {covered[n] + covered_nict[n]} / {tot[n]} (Tatoeba {covered[n]}, corpus NICT {covered_nict[n]})")
    L.append("\nMetodo: la parola deve comparire nella frase con la stessa scrittura, cominciare e finire su "
             "confini di kanji nei furigana di Tatoeba (per le scritture ambigue in JMdict; per quelle con una sola lettura possibile basta la scrittura), e avere esattamente la stessa lettura (保管 non conta "
             "come esempio di 管/くだ), e non essere attaccata ad altri kanji (鳴管 e 生意気 non valgono come esempi di "
             "管 e 生: si perde qualche esempio buono come 日本人, ma non entrano esempi sbagliati). "
             "Le parole in soli kana sotto le 3 sillabe sono escluse. Si usano solo i furigana "
             "**revisionati da un utente** (circa 108.000 su 249.000): quelli automatici sbagliano letture come "
             "金 かね/きん. Restano possibili errori rari, da vedere in revisione.")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
