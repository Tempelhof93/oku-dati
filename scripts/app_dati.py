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
import glosse  # noqa: E402
GL = glosse.load()
# le bozze di Claude (glosse/bozze-claude.json): solo dove manca una glossa dell'autore, in un campo a parte (mb)
_bp = Path(__file__).resolve().parents[1] / "glosse" / "bozze-claude.json"
BOZZE = json.loads(_bp.read_text(encoding="utf-8")) if _bp.exists() else {"parole": {}, "kanji": {}}
# grammatica: spiegazioni in bozza ed esempi scelti a mano fra quelli di Tatoeba (scripts/grammatica_esempi.py)
_gp = _bp.with_name("bozze-grammatica.json")
BOZZE_G = json.loads(_gp.read_text(encoding="utf-8")) if _gp.exists() else {"spiegazioni": {}, "esempi": {}}

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
APP = ROOT / "app"
OUT = APP / "dati"
SRC_W = ROOT / "sources" / "wiktionary"


def w(path: Path, s: str) -> None:
    # caratteri illeggibili nelle fonti (U+FFFD, decodifiche Shift-JIS fallite): 〓, il segno giapponese convenzionale
    s = s.replace("�", "〓")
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
    oe_p = SRC_W / "origine-en.json"
    orig_en = json.loads(oe_p.read_text(encoding="utf-8")).get("origini", {}) if oe_p.exists() else {}
    K = {}
    for k, m in meta.items():
        rec = {"lv": m["lv"], "it": glosse.kanji(GL, k), "en": "; ".join(m.get("en", [])[:4]), "on": "、".join(m.get("on", [])),
               "kun": "、".join(m.get("kun", [])), "tr": m.get("tratti")}
        if m.get("st"):
            rec["st"] = 1
        if not rec["it"] and BOZZE.get("kanji", {}).get(k):   # bozza di Claude, marcata: vince sempre la glossa di Giorgio
            rec["itb"] = BOZZE["kanji"][k]
        if k in comp:
            rec["c"] = comp[k]
        if k in orig:
            rec["ot"] = orig[k]["tipo"]
            rec["o"] = orig[k]["testo"][:600]
        elif k in orig_en:   # seconda fonte, in inglese: Wikizionario inglese (jigen_en.py)
            rec["oe"] = orig_en[k]["testo"][:600]
        K[k] = rec
    # all'apertura serve solo ciò che entra in KJ/COMP (livello, glossa, componenti); letture, tratti e origine
    # si caricano con il dizionario o lo Scrittoio (kanji-det.js), e si fondono negli stessi oggetti
    BASE = ("lv", "it", "itb", "en", "c", "st")
    core = {k: {f: v for f, v in r.items() if f in BASE} for k, r in K.items()}
    det = {k: {f: v for f, v in r.items() if f not in BASE} for k, r in K.items()}
    w(OUT / "kanji.js", "/* Oku — kanji di tutti i livelli, parte essenziale (scripts/app_dati.py). Fonti: KANJIDIC2, "
                        "KRADFILE. CC BY-SA 4.0 */\nwindow.OKU_KANJI=" + js(core) + ";\n")
    w(OUT / "kanji-det.js", "/* Oku — kanji: letture, tratti, origine (KANJIDIC2, Wikizionario 字源). CC BY-SA 4.0 */\n"
      "(function(D){ var K=window.OKU_KANJI||{}; for(var k in D){ if(K[k]) Object.assign(K[k],D[k]); } })(" + js(det) + ");\n")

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
            elif BOZZE.get("parole", {}).get(kr):
                rec["mb"] = BOZZE["parole"][kr]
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
    # ---------------------------------------------------------------- per lo Scrittoio: revisione e accento
    import csv as _csv
    camp = []
    rp = ROOT / "REVISIONE-campione.tsv"
    if rp.exists():
        with rp.open(encoding="utf-8") as f:
            for i, r in enumerate(_csv.DictReader(f, delimiter="\t")):
                camp.append({"id": f"{r['blocco']}|{r['voce']}", "b": r["blocco"], "lv": r["livello"], "v": r["voce"],
                             "d": r["dati"], "f": r["fonte"]})
    disc = []
    dp = ROOT / "discrepanze.md"
    if dp.exists():   # | 弟 おとうと | Wikizionario [0] | Kanjium «4» → 4 | …
        for m in re.finditer(r"^\| (\S+) (\S+) \| Wikizionario \[([\d, ]+)\] \| Kanjium «([^»]+)» → (\d+) \|",
                             dp.read_text(encoding="utf-8"), re.M):
            disc.append({"k": m.group(1), "r": m.group(2), "kj": int(m.group(5)), "kjr": m.group(4),
                         "wt": [int(x) for x in m.group(3).split(",")], "g": "liste JLPT"})
    ep = EST / "_RIEPILOGO.md"
    if ep.exists():   # - 新体 しんたい: Kanjium «0» → 0, Wikizionario [1]
        for m in re.finditer(r"^- (\S+) (\S+): Kanjium «([^»]+)» → (\d+), Wikizionario \[([\d, ]+)\]",
                             ep.read_text(encoding="utf-8"), re.M):
            disc.append({"k": m.group(1), "r": m.group(2), "kj": int(m.group(4)), "kjr": m.group(3),
                         "wt": [int(x) for x in m.group(5).split(",")], "g": "estensione"})
    alt_p = D / "audio" / "tts-alt.json"
    alt = json.loads(alt_p.read_text(encoding="utf-8")) if alt_p.exists() else {}
    (APP / "audio" / "alt").mkdir(parents=True, exist_ok=True)
    for x in disc:
        x["au"] = {}
        for n, rel in (alt.get(f"{x['k']}|{x['r']}") or {}).items():
            src = ROOT / rel
            if src.exists():
                ogg = src.stem + ".ogg"   # stesso file (Opus in Ogg): .ogg è servito anche dagli artifact
                shutil.copy2(src, APP / "audio" / "alt" / ogg)
                x["au"][n] = ogg
    w(OUT / "revisione.js", "/* Oku — per lo Scrittoio: campione di revisione e discordanze di accento (Kanjium ↔ Wikizionario) */\n"
      "window.OKU_REV=" + js({"campione": camp, "accento": disc}) + ";\n")

    # ---------------------------------------------------------------- prefetture (per la carta del Giappone)
    pf = D / "geografia" / "prefetture.json"
    if pf.exists():
        PF = {}
        for p in json.loads(pf.read_text(encoding="utf-8"))["prefetture"]:
            c = p["collegamenti"]
            temi = {t: [[x["ja"], x.get("kana") or ""] for x in v[:12]] for t, v in c.items()
                    if t not in ("registrazioni_dialettali", "canzoni") and v}
            PF[p["ja"]] = {   # per nome: la carta dell'app ha il nome (GEO[codice].j); Wikidata non dà l'ISO di 北海道
                
                "k": p.get("kana"), "cap": p.get("capoluogo"), "reg": p.get("regione"), "pop": p.get("popolazione"),
                "km2": p.get("superficie_km2"), "t": temi, "wp": p.get("wp"),
                "nj": [x["titolo"] for x in c.get("registrazioni_dialettali", [])][:8],
                "nj_n": len(c.get("registrazioni_dialettali", [])),
                "cz": [x["titolo"] for x in c.get("canzoni", [])]}
        w(OUT / "prefetture.js", "/* Oku — prefetture: dati di base (Wikidata CC0, Wikipedia CC BY-SA 4.0) e voci dei temi che "
                                 "le nominano (scripts/app_dati.py) */\nwindow.OKU_PREF=" + js(PF) + ";\n")
    # ---------------------------------------------------------------- ordine dei tratti (KanjiVG, CC BY-SA 3.0)
    for name in ("n5", "n4", "n3", "n2", "n1", "estensione"):
        p = D / "tratti" / f"{name}.json"
        if p.exists():
            T = {k: v["tratti"] for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
            w(OUT / f"tratti-{name}.js", "/* Oku — ordine dei tratti: KanjiVG © Ulrich Apel, CC BY-SA 3.0 */\n"
              "Object.assign(window.OKU_TRATTI=window.OKU_TRATTI||{}," + js(T) + ");\n")
    # ---------------------------------------------------------------- grammatica, calendario, canzoni, temi
    def ex_rec(x):
        tr, lang, aut = None, None, x.get("autore") or ""
        if x.get("it"):
            tr, lang, aut = x["it"][0]["t"], "it", f"{aut} / {x['it'][0].get('autore') or ''}"
        elif x.get("en"):
            tr, lang, aut = x["en"][0]["t"], "en", f"{aut} / {x['en'][0].get('autore') or ''}"
        fonte = f"tatoeba:{x['id']}" if isinstance(x.get("id"), int) else str(x.get("id", ""))
        return [x["ja"], tr, lang, aut.strip(" /"), fonte]

    gp = D / "grammatica" / "punti.json"
    if gp.exists():
        from tatoeba import links_and_sentences
        ja, tit, ten, lit, len_ = links_and_sentences()

        def frase(i):                                        # una frase scelta: None se nel frattempo è uscita da Tatoeba
            s = str(i)
            return s in ja and {"id": i, "ja": ja[s]["t"], "autore": ja[s]["u"],
                                "it": [{"t": tit[x]["t"], "autore": tit[x]["u"]} for x in lit.get(s, []) if x in tit][:1],
                                "en": [{"t": ten[x]["t"], "autore": ten[x]["u"]} for x in len_.get(s, []) if x in ten][:1]}

        G = []
        for g in json.loads(gp.read_text(encoding="utf-8")):
            key = f"{g['schema']}|{g['livello']}"
            sua = glosse.grammatica(GL, key) or g.get("spiegazione_it") or ""
            scelti = BOZZE_G["esempi"].get(key)
            es = g["esempi"][:3] if scelti is None else [f for f in map(frase, scelti) if f]
            r = {"s": g["schema"], "lv": g["livello"], "it": sua or BOZZE_G["spiegazioni"].get(key, "")}
            if not sua and r["it"]:
                r["b"] = 1                                   # bozza di Claude, da rivedere
            G.append({**r, "ex": [ex_rec(x) for x in es]})
        w(OUT / "grammatica.js", "/* Oku — punti grammaticali: schema e livello dalla lista jkindrix (bozza, CC BY-SA 4.0), "
          "esempi Tatoeba (CC BY 2.0 FR); spiegazioni italiane: con b:1 sono bozze scritte da Claude, le altre dell'autore */\nwindow.OKU_GRAM=" + js(G) + ";\n")
    cp = D / "calendario" / "stagioni.json"
    if cp.exists():
        c = json.loads(cp.read_text(encoding="utf-8"))
        C = {"sekki": [{"k": s["ja"], "r": s.get("kana"), "st": s.get("stagione"), "lon": s.get("longitudine_sole"),
                        "d": s.get("date_tipiche"), "n": s.get("nota"), "t": (s.get("testo_ja") or "")[:220],
                        "kigo": bool(s.get("kigo"))} for s in c["二十四節気"]],
             "ko": [{"k": k["ja"], "r": k["kana"], "s": k["setsuki"], "p": k["posizione"], "t": k["testo_ja"]}
                    for k in c["七十二候"]],
             "zas": [{"k": z["ja"], "r": z.get("kana"), "t": (z.get("testo_ja") or "")[:220]} for z in c["雑節"]]}
        w(OUT / "calendario.js", "/* Oku — calendario tradizionale (Wikipedia, CC BY-SA 4.0) */\nwindow.OKU_CAL=" + js(C) + ";\n")
    # il kana del percorso: trascrizione, origine, tratti, voce (scripts/kana.py, scripts/kana_voce.py)
    kp = D / "kana" / "kana.json"
    if kp.exists():
        kv = D / "audio" / "kana" / "indice.json"
        voce = json.loads(kv.read_text(encoding="utf-8")) if kv.exists() else {}
        K = [{k: v for k, v in x.items() if k not in ("oe",)} | ({"oe": x["oe"]} if x.get("oe") else {}) |
             ({"a": voce[x["c"]]} if x["c"] in voce else {}) for x in json.loads(kp.read_text(encoding="utf-8"))["kana"]]
        w(OUT / "kana.js", "/* Oku — kana: origini da en.wiktionary (Wiktextract), CC BY-SA 4.0; tratti KanjiVG, CC BY-SA 3.0; "
          "voce Open JTalk (HTS Mei, CC BY 3.0) */\nwindow.OKU_KANA=" + js(K) + ";\n")
        (APP / "audio" / "kana").mkdir(parents=True, exist_ok=True)
        for f in set(voce.values()):
            src = D / "audio" / "kana" / f
            if src.exists() and not (APP / "audio" / "kana" / f).exists():
                shutil.copy2(src, APP / "audio" / "kana" / f)
    czp = D / "canzoni" / "canzoni.json"
    if czp.exists():
        Z = [{"t": x["titolo"], "a": x["autore"], "ti": x["tipo"], "g": x["grafia"], "lv": x["lv_lettura"],
              "c4": x["copertura_con_furigana_pct"]["≤N4"], "f": x["testo_furigana"], "u": x["url"],
              "lic": x["licenza"]} for x in json.loads(czp.read_text(encoding="utf-8"))]
        w(OUT / "canzoni.js", "/* Oku — canzoni e filastrocche di pubblico dominio (Aozora Bunko, Wikisource) */\n"
          "window.OKU_CANZ=" + js(Z) + ";\n")
    idx = []
    for f in sorted((D / "temi").glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        voci = [[x["ja"], x.get("kana") or "", x["lv_lettura"], (x.get("testo_ja") or "")[:240], x.get("wp") or ""]
                for x in d["voci_wikipedia"] + d.get("voci_wikizionario", [])]
        lex = [[x["ja"], x.get("kana") or "", x.get("en") or "", x["lv_lettura"]] for x in d["lessico_jmdict"][:600]]
        w(OUT / f"tema-{d['tema']}.js", f"/* Oku — tema {d['tema']}: Wikipedia/Wikizionario (CC BY-SA 4.0), JMdict (CC BY-SA 4.0) */\n"
          f"(window.OKU_TEMA=window.OKU_TEMA||{{}})[{js(d['tema'])}]=" + js({"v": voci, "l": lex}) + ";\n")
        idx.append([d["tema"], len(voci), len(d["lessico_jmdict"])])
    w(OUT / "temi.js", "window.OKU_TEMI=" + js(idx) + ";\n")

    # ---------------------------------------------------------------- letture graduate (in pacchetti da ~1 MB)
    def bundles(prefix: str, items: list, size_kb: int = 900) -> list[int]:
        """Divide items [(id, payload)] in file da circa size_kb; restituisce l'indice del pacchetto per ogni item."""
        for old in OUT.glob(f"{prefix}-*.js"):
            old.unlink()
        where, cur, n, acc = [], {}, 0, 0
        for iid, payload in items:
            s = len(js(payload).encode("utf-8"))
            if cur and acc + s > size_kb * 1024:
                w(OUT / f"{prefix}-{n}.js", f"Object.assign(window.OKU_TESTI=window.OKU_TESTI||{{}},{js(cur)});\n")
                cur, n, acc = {}, n + 1, 0
            cur[iid] = payload
            acc += s
            where.append(n)
        if cur:
            w(OUT / f"{prefix}-{n}.js", f"Object.assign(window.OKU_TESTI=window.OKU_TESTI||{{}},{js(cur)});\n")
        return where

    ao_p = D / "letture" / "aozora.json"
    if ao_p.exists():
        ao = json.loads(ao_p.read_text(encoding="utf-8"))
        items = [(f"a{x['id']}", (ROOT / x["file_furigana"]).read_text(encoding="utf-8")) for x in ao]
        where = bundles("letture-aozora", items)
        A = [{"id": f"a{x['id']}", "b": f"letture-aozora-{where[i]}", "t": x["titolo"], "tk": x.get("titolo_kana"),
              "a": x["autore"], "c": x["caratteri"], "lv": x["lv_lettura"],
              "cov": {k[-1]: v for k, v in x["copertura_con_furigana_pct"].items()},
              "inc": x["incipit"][:90], "u": x["url"]} for i, x in enumerate(ao)]
    else:
        A = []
    ky_dir = D / "letture" / "kyoto"
    K = []
    if (ky_dir / "_indice.json").exists():
        idx_k = json.loads((ky_dir / "_indice.json").read_text(encoding="utf-8"))
        # selezione: brevi (≤ 12 frasi), leggibili (≥ 95% dei kanji entro N1), al massimo 1.500, varie per categoria
        cand = [x for x in idx_k if x["frasi"] <= 12 and x["copertura_kanji_pct"]["≤N1"] >= 95 and x["caratteri"] >= 120]
        cand.sort(key=lambda x: (-x["copertura_kanji_pct"]["≤N2"], x["caratteri"]))
        per_cat, sel = {}, []
        for x in cand:
            if per_cat.get(x["categoria"], 0) < 110 and len(sel) < 1500:
                per_cat[x["categoria"]] = per_cat.get(x["categoria"], 0) + 1
                sel.append(x)
        want = {x["id"] for x in sel}
        body = {}
        for f in sorted(ky_dir.glob("*.jsonl")):
            for line in f.open(encoding="utf-8"):
                a = json.loads(line)
                if a["id"] in want:
                    body[a["id"]] = [[s["ja"], s["en"]] for s in a["frasi"]]
        sel = [x for x in sel if x["id"] in body]
        where = bundles("letture-nict", [(f"k{x['id']}", body[x["id"]]) for x in sel])
        K = [{"id": f"k{x['id']}", "b": f"letture-nict-{where[i]}", "t": x["titolo"], "te": x["titolo_en"],
              "cat": x["categoria"], "c": x["caratteri"], "lv": x["lv_lettura"],
              "cov": {k[-1]: v for k, v in x["copertura_kanji_pct"].items()}, "inc": x["incipit"][:90]}
             for i, x in enumerate(sel)]
    w(OUT / "letture.js", "/* Oku — letture graduate: Aozora Bunko (pubblico dominio) e corpus NICT di Kyoto "
      "(CC BY-SA 3.0: «Japanese-English Bilingual Corpus of Wikipedia's Kyoto Articles», NICT) */\n"
      "window.OKU_LETTURE=" + js({"aozora": A, "nict": K}) + ";\n")

    # ---------------------------------------------------------------- dialetti NINJAL (per regione, in pacchetti)
    nj_p = D / "dialetti" / "ninjal.json"
    if nj_p.exists():
        nj = json.loads(nj_p.read_text(encoding="utf-8"))
        items = [(f"d{i}", [[b["dialetto"], b["standard"]] for b in r["battute"]]) for i, r in enumerate(nj)]
        where = bundles("dialetti", items)
        N = [{"id": f"d{i}", "b": f"dialetti-{where[i]}", "reg": r["regione"], "t": r["titolo"],
              "rac": r["raccolta"], "n": len(r["battute"]), "u": r["url"], "lic": r["licenza"]} for i, r in enumerate(nj)]
        w(OUT / "dialetti.js", "/* Oku — dialetti: 国立国語研究所 (NINJAL), 『方言談話資料』『方言録音資料シリーズ』, CC BY 4.0 */\n"
          "window.OKU_DIALETTI=" + js(N) + ";\n")
    import percorso
    percorso.main()                                          # 道: le lezioni dall'N4 all'N1
    shutil.copy2(ROOT / "LICENZE.md", APP / "LICENZE.md")   # online l'attribuzione delle fonti deve viaggiare con l'app
    print(f"audio sintetico copiato: {copiati} file nuovi · gruppi: " +
          ", ".join(f"{g} {len(v)}" for g, v in gruppi.items()))


if __name__ == "__main__":
    main()
