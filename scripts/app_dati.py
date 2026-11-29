"""Impacchetta i dati per l'app (app/dati/ e app/audio/): kanji subito, parole ed esempi per livello, a richiesta.

Uso:  python -I -X utf8 scripts/app_dati.py      (dopo tutto.py)

Scrive:
  app/dati/kanji.js           window.OKU_KANJI = {kanji: {lv, st (livello stimato), en, on, kun, tr (tratti),
                              c (componenti), ot (tipo d'origine), o (origine 字源)}}  — tutti i livelli + estensione
  app/dati/parole-<g>.js      OKU_PAROLE["<g>"] = [{k, r, m, e, f, a, h, u, s}]  per g = n5…n1, est-n5…est-oltre
                              m = glossa italiana (vuota finché non la scrivi), e = inglese (JMdict), f = furigana
                              «[漢|かん]字», a = accento, h = audio sintetico, u = audio umano (se scaricato), s = stimato
  app/dati/esempi-<g>.js      OKU_ESEMPI["<g>"] = {"parola|lettura": [[ja, traduzione, lingua, autore, fonte], …]} (max 2)
  app/audio/tts/, app/audio/umano/   copie dei file Opus
Nessuna traduzione: m resta vuoto se la glossa non c'è; l'app mostra l'inglese marcato come tale.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copertura import js_object  # noqa: E402
from vocabolario import EST, EST_LIVELLI, est_file, records, waller  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
APP = ROOT / "app"
OUT = APP / "dati"


def w(path: Path, s: str) -> None:
    path.write_text(s, encoding="utf-8")
    print(f"  {path.relative_to(ROOT).as_posix()}  {len(s.encode('utf-8')) / 1024:.0f} KB")


def js(v) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def furi_str(segs) -> str | None:
    if not segs:
        return None
    return "".join(f"[{t}|{r}]" if r else t for t, r in segs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # ---------------------------------------------------------------- kanji
    meta, comp = {}, {}
    for n in (5, 4, 3, 2, 1):
        for k, m in js_object(D / f"n{n}.js", "KJ_META").items():
            meta[k] = {**m, "lv": n}
        comp.update(js_object(D / f"n{n}.js", "COMP"))
    est_meta = js_object(EST / "kanji-est.js", "KJ_META")
    est_kj = js_object(EST / "kanji-est.js", "KJ_EST")
    for k, m in est_meta.items():
        meta.setdefault(k, {**m, "lv": est_kj[k][2], "st": 1})
    comp.update({k: v for k, v in js_object(EST / "kanji-est.js", "COMP_EST").items() if k not in comp})
    t = (D / "kanji-origine.js").read_text(encoding="utf-8")
    orig = json.loads("{" + t.split("Object.assign(globalThis.KJ_ORIGINE || {}, {\n", 1)[1].rsplit("\n});", 1)[0] + "}")
    K = {}
    for k, m in meta.items():
        rec = {"lv": m["lv"], "en": "; ".join(m.get("en", [])[:4]), "on": "、".join(m.get("on", [])),
               "kun": "、".join(m.get("kun", [])), "tr": m.get("tratti")}
        if m.get("st"):
            rec["st"] = 1
        if k in comp:
            rec["c"] = comp[k]
        if k in orig:
            rec["ot"] = orig[k]["tipo"]
            rec["o"] = orig[k]["testo"][:600]
        K[k] = rec
    w(OUT / "kanji.js", "/* Oku — kanji di tutti i livelli (scripts/app_dati.py). Fonti: KANJIDIC2, KRADFILE, Wikizionario "
                        "(字源). CC BY-SA 4.0 */\nwindow.OKU_KANJI=" + js(K) + ";\n")

    # ---------------------------------------------------------------- parole
    furi = {}
    for n in (4, 3, 2, 1):
        furi.update(js_object(D / f"vocab-n{n}.js", "FURIGANA"))
    furi.update(js_object(D / "n5-supplemento.js", "FURIGANA"))
    acc = {f"{k.split('|')[1]}|{k.split('|')[0]}": None for k in js_object(D / "tono.js", "TONO_META")}
    for line in (D / "tono.js").read_text(encoding="utf-8").split("TONO.push(\n", 1)[1].split("\n);", 1)[0].splitlines():
        g = json.loads(line.strip().rstrip(","))
        for kk, num, _ in g["w"]:
            acc[f"{kk}|{g['k']}"] = num
    acc.update(js_object(D / "n5-supplemento.js", "ACCENTO"))
    for n in EST_LIVELLI:
        furi.update(js_object(est_file(n), "FURIGANA"))
        acc.update(js_object(est_file(n), "ACCENTO_EST"))
    tts = json.loads((D / "audio" / "tts-indice.json").read_text(encoding="utf-8"))["parole"]
    hu_p = D / "audio" / "indice.json"
    hu = json.loads(hu_p.read_text(encoding="utf-8"))["parole"] if hu_p.exists() else {}
    ex = json.loads((D / "frasi" / "esempi-per-parola.json").read_text(encoding="utf-8"))
    en_of = {}
    for n in (4, 3, 2, 1):
        for b in records(D / f"vocab-n{n}.js"):
            en_of[(b["k"], b["r"])] = (b["en"], b.get("m", ""))
    # N5: inglese da JMdict tramite la lista Waller (il vocabolario N5 è già in Oku, con le sue glosse)
    # (la «waller_definition» non si usa: le liste Waller servono solo per il livello)
    import csv
    from build import load_jmd, senses_for
    jmd, _ = load_jmd()
    with (ROOT / "sources/waller/n5.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k, kana = (r["kanji"] or r["kana"]).strip(), r["kana"].strip()
            e = jmd.get(r["jmdict_seq"])
            ss = senses_for(e, k if k != kana else None, kana) if e else []
            if ss:
                en_of.setdefault((k, kana), ("; ".join(g["text"] for g in ss[0]["gloss"]), ""))
    gruppi = {f"n{n}": [] for n in (5, 4, 3, 2, 1)}
    for k, r, n in waller():
        gruppi[f"n{n}"].append((k, r, False))
    for n in EST_LIVELLI:
        g = f"est-n{n}" if n else "est-oltre"
        gruppi[g] = [(b["k"], b["r"], True) for b in records(est_file(n), "BANK_EST")]
        for b in records(est_file(n), "BANK_EST"):
            en_of[(b["k"], b["r"])] = (b["en"], b.get("m", ""))
    audio_tts = APP / "audio" / "tts"
    audio_hu = APP / "audio" / "umano"
    audio_tts.mkdir(parents=True, exist_ok=True)
    copiati = 0
    for name, items in gruppi.items():
        P, E = [], {}
        for k, r, est in items:
            kr = f"{k}|{r}"
            en, m = en_of.get((k, r), ("", ""))
            rec = {"k": k, "r": r}
            if m:
                rec["m"] = m
            if en:
                rec["e"] = en
            fs = furi_str(furi.get(kr))
            if fs and fs != k:
                rec["f"] = fs
            if acc.get(kr) is not None:
                rec["a"] = acc[kr]
            if kr in tts:
                src = ROOT / tts[kr]["file"]
                rec["h"] = src.name
                dst = audio_tts / src.name
                if src.exists() and not dst.exists():
                    shutil.copy2(src, dst)
                    copiati += 1
            if hu.get(kr, {}).get("opus"):
                src = ROOT / hu[kr]["opus"]
                if src.exists():
                    audio_hu.mkdir(parents=True, exist_ok=True)
                    if not (audio_hu / src.name).exists():
                        shutil.copy2(src, audio_hu / src.name)
                    rec["u"] = src.name
                    rec["ua"] = hu[kr].get("autore") or ""
                    rec["ul"] = hu[kr].get("licenza") or ""
            if est:
                rec["s"] = 1
            P.append(rec)
            es = []
            for x in ex.get(kr, [])[:2]:
                tr, lang, aut = None, None, x.get("autore") or ""
                if x.get("it"):
                    tr, lang, aut = x["it"][0]["t"], "it", f"{aut} / {x['it'][0].get('autore') or ''}"
                elif x.get("en"):
                    tr, lang, aut = x["en"][0]["t"], "en", f"{aut} / {x['en'][0].get('autore') or ''}"
                fonte = f"tatoeba:{x['id']}" if isinstance(x["id"], int) else str(x["id"])
                es.append([x["ja"], tr, lang, aut.strip(" /"), fonte])
            if es:
                E[kr] = es
        w(OUT / f"parole-{name}.js", f"/* Oku — parole {name} (scripts/app_dati.py). CC BY-SA 4.0 */\n"
          f"(window.OKU_PAROLE=window.OKU_PAROLE||{{}})[{js(name)}]=" + js(P) + ";\n")
        w(OUT / f"esempi-{name}.js", f"/* Oku — frasi d'esempio {name}: Tatoeba (CC BY 2.0 FR, autore per frase) e "
          "corpus NICT di Kyoto (CC BY-SA 3.0) */\n"
          f"(window.OKU_ESEMPI=window.OKU_ESEMPI||{{}})[{js(name)}]=" + js(E) + ";\n")
    shutil.copy2(ROOT / "LICENZE.md", APP / "LICENZE.md")   # online l'attribuzione delle fonti deve viaggiare con l'app
    print(f"audio sintetico copiato: {copiati} file nuovi · gruppi: " +
          ", ".join(f"{g} {len(v)}" for g, v in gruppi.items()))


if __name__ == "__main__":
    main()
