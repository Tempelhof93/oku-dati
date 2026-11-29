"""Campione di revisione: poche voci estratte a caso da ogni blocco, da controllare a mano.

Uso:  python -I -X utf8 scripts/revisione.py [seme=1]

Produce REVISIONE-campione.tsv con colonne: blocco, livello, voce, dati, fonte, esito, nota.
Si compila «esito» (ok / errore / dubbio) e, se serve, «nota». Se il campione è pulito, è un buon segno
che lo sia anche il resto; ogni errore trovato va segnalato: si corregge nello script e si rigenera tutto.
Il seme fisso rende il campione riproducibile; cambiarlo (es. 2) per un secondo giro su voci diverse.
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"


def js_object(path: Path, name: str) -> dict:
    """Legge un blocco Object.assign(...) scritto da build.py (una voce per riga)."""
    t = path.read_text(encoding="utf-8")
    m = re.search(r"(?:globalThis\.)?" + re.escape(name) + r"(?: = Object\.assign\(globalThis\." + re.escape(name)
                  + r" \|\| \{\},|,) \{\n(.*?)\n\}\);", t, re.S)
    if not m:
        return {}
    return json.loads("{" + m.group(1) + "}")


def bank(path: Path) -> list[dict]:
    t = path.read_text(encoding="utf-8")
    body = t.split("BANK.push(\n", 1)[1].split("\n);", 1)[0]
    return [json.loads(l.strip().rstrip(",")) for l in body.splitlines()]


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rnd = random.Random(seed)
    rows = []
    tono_meta = js_object(D / "tono.js", "TONO_META")
    esempi = json.loads((D / "frasi" / "esempi-per-parola.json").read_text(encoding="utf-8"))
    for n in (4, 3, 2, 1):
        meta = js_object(D / f"n{n}.js", "KJ_META")
        comp = js_object(D / f"n{n}.js", "COMP")
        for k in rnd.sample(sorted(meta), min(10, len(meta))):
            m = meta[k]
            rows.append(["kanji", f"N{n}", k, f"on {'、'.join(m['on'])} · kun {'、'.join(m['kun'])} · {'; '.join(m['en'])}"
                         f" · {m['tratti']} tratti" + (f" · componenti {' '.join(comp[k])}" if k in comp else ""),
                         m["src"], "", ""])
        b = bank(D / f"vocab-n{n}.js")
        furi = js_object(D / f"vocab-n{n}.js", "FURIGANA")
        for w in rnd.sample(b, min(15, len(b))):
            kr = f"{w['k']}|{w['r']}"
            tm = tono_meta.get(f"{w['r']}|{w['k']}")
            acc = f" · accento {tm['raw']} ({tm['scelta']}{', verificato' if tm.get('verificato') else ''})" if tm else " · accento: —"
            fg = "".join(f"[{a}|{b_}]" if b_ else a for a, b_ in furi.get(kr, [])) if kr in furi else ""
            rows.append(["parola", f"N{n}", kr, f"{w['en']}{acc}" + (f" · furigana {fg}" if fg else ""),
                         w["src"], "", ""])
        with_ex = [w for w in b if f"{w['k']}|{w['r']}" in esempi]
        for w in rnd.sample(with_ex, min(5, len(with_ex))):
            e = esempi[f"{w['k']}|{w['r']}"][0]
            tr = (e["it"] or e["en"] or [{"t": ""}])[0]["t"]
            rows.append(["esempio", f"N{n}", f"{w['k']}|{w['r']}", f"{e['ja']} — {tr}", f"tatoeba #{e['id']}", "", ""])
    gr = json.loads((D / "grammatica" / "punti.json").read_text(encoding="utf-8"))
    for g in rnd.sample([x for x in gr if x["esempi"]], 15):
        e = g["esempi"][0]
        tr = (e["it"] or e["en"] or [{"t": ""}])[0]["t"]
        rows.append(["grammatica", f"N{g['livello']}", g["schema"], f"{e['ja']} — {tr}", g["src"], "", ""])
    for f in sorted((D / "temi").glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        wp = [x for x in d["voci_wikipedia"] + d.get("voci_wikizionario", []) if x.get("kana")]
        for x in rnd.sample(wp, min(3, len(wp))):
            rows.append([f"tema · {d['tema']}", f"lettura N{x['lv_lettura']}" if x["lv_lettura"] else "oltre N1",
                         f"{x['ja']}|{x['kana']}", (x.get("testo_ja") or x.get("en") or "")[:90].replace("\n", " "),
                         x["src"], "", ""])
    # estensione: si controlla soprattutto il LIVELLO STIMATO (ha senso a quel livello?) e la scelta della forma
    for f in sorted((D / "estensione").glob("vocab-est-*.js")):
        t = f.read_text(encoding="utf-8")
        if "BANK_EST.push(\n" not in t:
            continue
        b = [json.loads(l.strip().rstrip(",")) for l in t.split("BANK_EST.push(\n", 1)[1].split("\n);", 1)[0].splitlines()]
        acc = js_object(f, "ACCENTO_EST")
        for w in rnd.sample(b, min(8, len(b))):
            kr = f"{w['k']}|{w['r']}"
            rows.append(["estensione (livello stimato)", f"N{w['lv']}" if w["lv"] else "oltre N1", kr,
                         f"{w['en']} · {w['freq']} · accento {acc.get(kr, '—')}", w["src"], "", ""])
    # blocchi del 2026-11-29: canzoni, calendario, prefetture, origine dei kanji
    cz = D / "canzoni" / "canzoni.json"
    if cz.exists():
        for x in rnd.sample(json.loads(cz.read_text(encoding="utf-8")), 6):
            rows.append(["canzone", f"N{x['lv_lettura']}" if x["lv_lettura"] else "oltre N1", x["titolo"],
                         f"{x['autore']} · {x['tipo']} · {x['grafia']} · {x['testo'][:70]}".replace("\n", " / "),
                         x["src"], "", ""])
    cal = D / "calendario" / "stagioni.json"
    if cal.exists():
        c = json.loads(cal.read_text(encoding="utf-8"))
        for x in rnd.sample(c["七十二候"], 4) + rnd.sample(c["二十四節気"], 2):
            rows.append(["calendario", x.get("setsuki") or x.get("stagione") or "", f"{x['ja']}|{x['kana']}",
                         x.get("testo_ja") or x.get("date_tipiche") or "", x["src"], "", ""])
    pf = D / "geografia" / "prefetture.json"
    if pf.exists():
        for p in rnd.sample(json.loads(pf.read_text(encoding="utf-8"))["prefetture"], 3):
            ex = "; ".join(f"{k}: {'、'.join((y.get('ja') or y.get('titolo') or '') for y in v[:3])}"
                           for k, v in list(p["collegamenti"].items())[:4])
            rows.append(["prefettura (collegamenti)", p["regione"] or "", f"{p['ja']}|{p['kana']}",
                         f"capoluogo {p['capoluogo']} · {ex}", p["src"], "", ""])
    og = D / "kanji-origine.js"
    if og.exists():
        t = og.read_text(encoding="utf-8")
        orig = json.loads("{" + t.split("Object.assign(globalThis.KJ_ORIGINE || {}, {\n", 1)[1].rsplit("\n});", 1)[0] + "}")
        for k in rnd.sample(sorted(orig), 6):
            rows.append(["origine kanji (字源)", str(orig[k]["lv"]), k, f"{orig[k]['tipo']} · {orig[k]['testo'][:90]}",
                         orig[k]["src"], "", ""])
    rd = json.loads((D / "dialetti" / "ninjal.json").read_text(encoding="utf-8"))
    for r in rnd.sample(rd, 5):
        b_ = rnd.choice(r["battute"])
        rows.append(["dialetto", r["regione"], b_["dialetto"][:60], b_["standard"][:80], r["src"], "", ""])
    with (ROOT / "REVISIONE-campione.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["blocco", "livello", "voce", "dati", "fonte", "esito (ok/errore/dubbio)", "nota"])
        w.writerows(rows)
    print(f"REVISIONE-campione.tsv: {len(rows)} voci (seme {seed})")


if __name__ == "__main__":
    main()
