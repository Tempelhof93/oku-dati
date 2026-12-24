"""Estensione del vocabolario: parole frequenti di JMdict che NON sono nelle liste Waller.

Uso:  python -I -X utf8 scripts/estensione.py      (dopo build.py; rilanciabile)

Perché: le liste Waller N5–N1 hanno ~8.300 parole; per N1 si stimano di solito ~10.000. Qui si aggiungono le
parole più frequenti nei giornali (JMdict nf01–nf24, cioè le prime ~12.000) che mancano nelle liste.

Il LIVELLO È UNA STIMA, e i record lo dicono (lv_stimato: true): è il livello Waller del kanji più difficile
della parola, cioè da quando la parola è LEGGIBILE, non a che livello JLPT appartiene (nessuna fonte aperta
lo stabilisce). lv 0 = contiene kanji fuori dalle liste JLPT. Le parole in soli kana valgono «N5» (leggibili
da subito) e sono marcate a parte (lv_stima: "solo kana").

Tutto resta SEPARATO dalle liste Waller: BANK_EST (non BANK), LETT_EST, ACCENTO_EST, RELAZIONI_EST, file in
data/estensione/. Per usarle nell'app basta, quando lo si decide, BANK.push(...BANK_EST).
Glosse italiane: campo m vuoto; da scrivere in glosse-estensione-N*.tsv (con colonna per correggere il livello).

Criteri di scelta (riproducibili):
  - almeno una forma «common» in JMdict e frequenza nf ≤ 24 sulla forma scelta;
  - forma scelta: la prima scrittura con kanji non marcata come rara/irregolare/solo-ricerca (rK, iK, oK, sK),
    e la prima lettura che le si applica non marcata (rk, ik, ok, sk);
  - escluse se la voce JMdict o la coppia scrittura/lettura sono già in una lista Waller;
  - escluse se il primo senso è arcaico, obsoleto, raro, datato, volgare, spregiativo, o un nome proprio
    (organizzazione, azienda, prodotto, opera, persona, luogo, cognome).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
from build import (JMD_ZIP, MAN, S_JMD, S_WK, Ctx, build_accent, freq_key, header, js, load_furigana,  # noqa: E402
                   load_wikt_it, morae, obj_block, public, senses_for, write_tsv)
from temi import level_for, load_levels  # noqa: E402
from vocabolario import EST, EST_LIVELLI, est_file  # noqa: E402
import glosse  # noqa: E402

ROOT = build.ROOT
ESCLUSI_MISC = {"arch", "obs", "rare", "dated", "vulg", "X", "derog", "organization", "company", "product",
                "work", "person", "place", "surname"}
NF_MAX = 24
S_EST = f"stima:kanji più difficile ({S_WK} + livello delle parole waller-v per i kanji fuori lista)"
KANJI_RE = re.compile(r"[㐀-䶿一-鿿豈-﫿]")


def choose_forms(e: dict) -> tuple[str | None, str] | None:
    bad_k, bad_r = {"rK", "iK", "oK", "sK"}, {"rk", "ik", "ok", "sk"}
    ks = [x for x in e["kanji"] if not set(x["tags"]) & bad_k]
    k = (next((x for x in ks if x["common"]), None) or (ks[0] if ks else None))
    if e["kanji"] and not k:
        return None
    kt = k["text"] if k else None
    rs = [x for x in e["kana"] if not set(x["tags"]) & bad_r and (kt is None or "*" in x["appliesToKanji"]
                                                                 or kt in x["appliesToKanji"])]
    if not rs:
        return None
    r = next((x for x in rs if x["common"]), rs[0])
    return kt, r["text"]


def main():
    c = Ctx()
    kanji_lv, _ = load_levels()   # liste Waller dei kanji + kanji usati nelle parole Waller (分, 的…)
    waller_ids = {row["jmdict_seq"] for rows in c.wv.values() for row in rows}
    waller_pairs = {((row["kanji"].strip() or row["kana"].strip()), row["kana"].strip())
                    for rows in c.wv.values() for row in rows}
    bank, seen, skip = [], set(), Counter()
    for e in c.jmd.values():
        if not any(x["common"] for x in e["kanji"] + e["kana"]):
            continue
        if e["id"] in waller_ids:
            skip["già in Waller (voce)"] += 1
            continue
        forms = choose_forms(e)
        if not forms:
            skip["nessuna forma regolare"] += 1
            continue
        k, r = forms
        pairs = {(x["text"], y["text"]) for x in e["kanji"] for y in e["kana"]} | {(y["text"], y["text"]) for y in e["kana"]}
        if pairs & waller_pairs:
            skip["già in Waller (coppia)"] += 1
            continue
        pri = c.pri.get(e["id"], {}).get(k or r, [])
        nf = next((int(t[2:]) for t in pri if t.startswith("nf")), None)
        if nf is None or nf > NF_MAX:
            skip["meno frequenti (nf > 24 o assente)"] += 1
            continue
        ss = senses_for(e, k, r)
        if not ss:
            skip["nessun senso applicabile"] += 1
            continue
        if set(ss[0]["misc"]) & ESCLUSI_MISC:
            skip["primo senso arcaico/raro/nome proprio"] += 1
            continue
        kk = k or r
        if (kk, r) in seen:
            skip["doppione"] += 1
            continue
        seen.add((kk, r))
        ks, lv = level_for(kk, kanji_lv)
        hardest = ""
        if ks:
            lvs = {ch: kanji_lv.get(ch) or 0 for ch in ks}
            hardest = min(lvs, key=lambda ch: lvs[ch] if lvs[ch] else -1)
        en = "; ".join(g["text"] for g in ss[0]["gloss"])
        en_long = " ".join(f"{j + 1}) " + "; ".join(g["text"] for g in s["gloss"]) for j, s in enumerate(ss[:3]))
        rec = {"k": kk, "r": r, "m": glosse.parola(build.G, kk, r), "v": 0, "lv": lv, "en": en, "src": S_JMD, "lv_src": S_EST,
               "lv_stimato": True, "id": e["id"], "freq": f"nf{nf:02d}"}
        if not ks:
            rec["lv_stima"] = "solo kana"
        rec.update({"_en_long": en_long, "_pos": ss[0]["partOfSpeech"], "_uk": "uk" in ss[0]["misc"],
                    "_pri": pri, "_hardest": hardest})
        bank.append(rec)
    bank.sort(key=lambda b: (-b["lv"] if b["lv"] else -0.5, freq_key(b["_pri"]), b["k"]))

    # accento (Kanjium + Wikizionario, stessa regola delle liste Waller)
    acc_rep = {}
    acc = build_accent(c, bank, acc_rep)
    for a in acc:   # le scelte dell'autore sulle discordanze (Scrittoio) prevalgono
        ch = build.G["accento"].get(a["b"]["k"] + "|" + a["b"]["r"])
        if ch and isinstance(ch.get("n"), int):
            a["n"], a["how"], a["verificato"] = ch["n"], "scelta dell'autore fra Kanjium e Wikizionario", "autore"
            a.pop("wikt", None)
    acc_by = {f"{a['b']['k']}|{a['b']['r']}": a for a in acc}
    furi = load_furigana()
    rif_it = load_wikt_it()

    # relazioni: verso tutte le parole (liste Waller + estensione)
    from vocabolario import waller
    every = [(k, r) for k, r, _ in waller()] + [(b["k"], b["r"]) for b in bank]
    by_k, by_r = defaultdict(list), defaultdict(list)
    for k, r in every:
        by_k[k].append((k, r))
        by_r[r].append((k, r))

    def resolve(ref: list) -> list[str]:
        cands = by_k.get(ref[0], []) or by_r.get(ref[0], [])
        if len(ref) > 1 and isinstance(ref[1], str):
            cands = [x for x in cands if x[1] == ref[1]]
        return [f"{k}|{r}" for k, r in cands]

    EST.mkdir(parents=True, exist_ok=True)
    for old in EST.glob("vocab-est-*.js"):
        old.unlink()
    per_lv = defaultdict(list)
    for b in bank:
        per_lv[b["lv"]].append(b)
    stats = {}
    for n in EST_LIVELLI:
        bs = per_lv.get(n, [])
        nome = f"N{n}" if n else "oltre N1"
        lett, rel = {}, {}
        for b in bs:
            if b["k"] != b["r"] and b["k"] not in lett:
                lett[b["k"]] = b["r"]
            e = c.jmd[b["id"]]
            ss = senses_for(e, b["k"] if b["k"] != b["r"] else None, b["r"])
            me = f"{b['k']}|{b['r']}"
            corr = [x for x in dict.fromkeys(x for s in ss for ref in s["related"] for x in resolve(ref)) if x != me]
            contr = [x for x in dict.fromkeys(x for s in ss for ref in s["antonym"] for x in resolve(ref)) if x != me]
            if corr or contr:
                rel[me] = {**({"correlate": corr} if corr else {}), **({"contrari": contr} if contr else {}),
                           "src": S_JMD}
        fg = {f"{b['k']}|{b['r']}": furi[(b["k"], b["r"])] for b in bs if (b["k"], b["r"]) in furi}
        ac = {kr: a["n"] for kr, a in acc_by.items() if a["b"]["lv"] == n}
        meta = {kr: {"src": a.get("src", build.S_KJM), "raw": a["raw"], "alt": a["alt"], "scelta": a["how"],
                     "more": morae(a["b"]["r"]), **({"verificato": a["verificato"]} if a.get("verificato") else {}),
                     **({"wikizionario": a["wikt"]} if a.get("wikt") else {})}
                for kr, a in acc_by.items() if a["b"]["lv"] == n}
        s = header(f"estensione del vocabolario, livello stimato {nome}", [JMD_ZIP, "edrdg/JMdict_e.gz",
                                                                            "waller/kanji-data.json",
                                                                            "kanjium/accents.txt"])
        s = s.replace("scripts/build.py", "scripts/estensione.py")
        s += (f"\n// Parole frequenti di JMdict (nf ≤ {NF_MAX}) che NON sono nelle liste Waller.\n"
              f"// LIVELLO STIMATO ({nome}): livello del kanji più difficile = da quando la parola è leggibile,\n"
              "// non il suo livello JLPT (nessuna fonte aperta lo dà). Separate da BANK: per usarle, BANK.push(...BANK_EST).\n"
              "// BANK_EST: m = glossa italiana (da scrivere); en, src, lv_src, id, freq = provenienza\n"
              "globalThis.BANK_EST = globalThis.BANK_EST || [];\nBANK_EST.push(\n")
        s += ",\n".join("  " + js(public(b)) for b in bs) + "\n);\n"
        s += "\n// LETT_EST[parola] = lettura in kana\n" + obj_block("LETT_EST", lett, True)
        if fg:
            s += ("\n// FURIGANA[\"parola|lettura\"] = [[testo, lettura o null], ...] da JmdictFurigana (CC BY-SA 4.0)\n"
                  + obj_block("FURIGANA", fg, True))
        s += ("\n// ACCENTO_EST[\"parola|lettura\"] = schemaTonale (0 = piatto; n = discesa dopo la n-esima mora)\n"
              + obj_block("ACCENTO_EST", ac, True) + "\n" + obj_block("ACCENTO_EST_META", meta, True))
        s += ("\n// RELAZIONI_EST[\"parola|lettura\"] = {correlate, contrari} verso parole Waller o dell'estensione\n"
              + obj_block("RELAZIONI_EST", rel, True))
        est_file(n).write_text(s, encoding="utf-8")
        tsv = ROOT / f"glosse-estensione-{'N' + str(n) if n else 'oltre-N1'}.tsv"
        write_tsv(tsv, ["parola", "lettura", "livello_stimato", "kanji_più_difficile", "significato_en", "frequenza",
                        "nota", "rif_it_wikizionario (solo riferimento, per pagina: può mescolare significati)",
                        "livello_tuo (se diverso dalla stima)", "glossa_it"],
                  [[b["k"], b["r"], nome, b["_hardest"], b["_en_long"], " ".join(b["_pri"]),
                    "; ".join(x for x in ["di solito scritta in kana" if b["_uk"] else "",
                                          "solo kana" if b.get("lv_stima") else ""] if x),
                    "; ".join(rif_it.get(b["k"], [])), "", b["m"]] for b in bs])
        stats[nome] = {"parole": len(bs), "solo_kana": sum(1 for b in bs if b.get("lv_stima")),
                       "furigana": len(fg), "accento": len(ac),
                       "accento_verificato": sum(1 for v in meta.values() if v.get("verificato")),
                       "relazioni": len(rel), "esempi_parole": [b["k"] for b in bs[:12]]}

    L = ["# Estensione del vocabolario — riepilogo\n",
         f"Generato da `scripts/estensione.py`. Fonti: {S_JMD}, frequenza da JMdict_e ({build.S_JMDX}), "
         f"livelli dei kanji da {S_WK}.\n",
         f"Parole frequenti di JMdict (nf ≤ {NF_MAX}) fuori dalle liste Waller: **{len(bank)}**. "
         "Il livello è **stimato** dal kanji più difficile (da quando la parola è leggibile), non è un livello JLPT.\n",
         "| livello stimato | parole | di cui solo kana | furigana | accento | accento verificato | correlate/contrari | prime parole (per frequenza) |",
         "|---|---|---|---|---|---|---|---|"]
    for nome, v in stats.items():
        L.append(f"| {nome} | {v['parole']} | {v['solo_kana']} | {v['furigana']} | {v['accento']} | "
                 f"{v['accento_verificato']} | {v['relazioni']} | {' '.join(v['esempi_parole'])} |")
    L.append(f"\nScartate: {dict(skip)}.")
    L.append(f"\nAccento: {acc_rep['accento_trovati']} trovati (di cui {acc_rep['accento_da_wikizionario']} dal solo "
             f"Wikizionario), {acc_rep['accento_assenti']} assenti, {len(acc_rep['accento_non_risolti'])} non risolti "
             f"per categoria; concordi col Wikizionario {acc_rep['accento_concordi']}, su una variante "
             f"{acc_rep['accento_varianti']}, discordi {len(acc_rep['accento_discordi'])}.")
    if acc_rep["accento_discordi"]:
        L.append("\nDiscordanze Kanjium ↔ Wikizionario (tenuto Kanjium, da decidere in revisione):\n")
        L += [f"- {x}" for x in acc_rep["accento_discordi"]]
    # kanji usati nelle parole Waller ma assenti dalle liste Waller dei kanji (non sono in KJ): decisione editoriale
    from temi import kanji_fuori_liste
    from vocabolario import waller
    fuori = kanji_fuori_liste()
    uso = defaultdict(list)
    for k, r, n in waller():
        for ch in dict.fromkeys(KANJI_RE.findall(k)):
            if ch in fuori:
                uso[ch].append(f"{k}（N{n}）")
    write_tsv(EST / "kanji-fuori-liste.tsv",
              ["kanji", "livello_di_lettura_assegnato", "on", "kun", "significato_en", "frequenza_rango", "tratti",
               "parole_waller_che_lo_usano", "n_parole", "aggiungere_a_KJ (sì/no)"],
              [[ch, f"N{lv}", "、".join(c.kd2.get(ch, {}).get("on", [])), "、".join(c.kd2.get(ch, {}).get("kun", [])),
                "; ".join(c.kd2.get(ch, {}).get("en", [])), c.kd2.get(ch, {}).get("freq") or "",
                c.kd2.get(ch, {}).get("tratti") or "", " ".join(uso[ch][:6]), len(uso[ch]), ""]
               for ch, lv in fuori.items()])
    # …più i kanji che servono solo alle parole dell'estensione (阪, 韓, 狼…): nessuna lista li usa, livello 0 = oltre N1
    in_liste = set(c.wk) | set(fuori)
    uso_est = defaultdict(list)
    for b in bank:
        for ch in dict.fromkeys(KANJI_RE.findall(b["k"])):
            if ch not in in_liste:
                uso_est[ch].append(b["k"])
    oltre = {ch: 0 for ch in uso_est}
    # …e la loro estensione di KJ (separata: KJ_EST), con livello STIMATO = lista più facile che li usa
    KJ, META, COMP, COMP_SRC = {}, {}, {}, {}
    for ch, lv in sorted({**fuori, **oltre}.items(), key=lambda kv: (-kv[1], c.kd2.get(kv[0], {}).get("freq") or 9999, kv[0])):
        x = c.kd2.get(ch)
        if not x:
            continue   # un kanji assente da KANJIDIC2 non si inventa
        KJ[ch] = [0, glosse.kanji(build.G, ch), lv]
        META[ch] = {"src": build.S_KD2, "lv_src": "stima: lista Waller più facile che usa il kanji in una parola "
                                                  f"({build.S_WV})" if lv else "fuori da tutte le liste: solo in parole dell'estensione", "lv_stimato": True, "en": x["en"], "on": x["on"],
                    "kun": x["kun"], "tratti": x["tratti"], "grado": x["grado"], "freq": x["freq"],
                    "jlpt_old": x["jlpt_old"], "parole_waller": uso[ch][:8], **({} if lv else {"parole_estensione": uso_est[ch][:8]})}
        if ch in c.krad:
            COMP[ch], COMP_SRC[ch] = c.krad[ch], build.S_KRAD
    s = header("estensione dei kanji (usati nelle parole Waller, fuori dalle liste dei kanji)",
               ["edrdg/kanjidic2.xml.gz", "edrdg/kradzip.zip", "waller/n5.csv"]).replace("scripts/build.py",
                                                                                         "scripts/estensione.py")
    s += ("\n// KJ_EST[kanji] = [volume, glossa italiana (da scrivere), livello STIMATO]: stesso schema di KJ, separato.\n"
          "// Per usarli nell'app: Object.assign(KJ, KJ_EST); Object.assign(COMP, COMP_EST).\n")
    s += obj_block("KJ_EST", KJ, True) + "\n" + obj_block("COMP_EST", COMP, True) + "\n"
    s += obj_block("KJ_META", META, True) + "\n" + obj_block("COMP_SRC", COMP_SRC, True)
    (EST / "kanji-est.js").write_text(s, encoding="utf-8")
    # indice kanji → parole dell'estensione (come KANJI_PAROLE per le liste Waller)
    kp = defaultdict(list)
    for b in sorted(bank, key=lambda b: (-b["lv"] if b["lv"] else 1, freq_key(b["_pri"]))):
        for ch in dict.fromkeys(KANJI_RE.findall(b["k"])):
            if len(kp[ch]) < 40:
                kp[ch].append(f"{b['k']}|{b['r']}|{'N' + str(b['lv']) if b['lv'] else 'oltre N1'}")
    s = header("indice kanji → parole dell'estensione", [JMD_ZIP]).replace("scripts/build.py", "scripts/estensione.py")
    s += "\n// KANJI_PAROLE_EST[kanji] = [\"parola|lettura|livello stimato\", ...] (max 40, dal livello più facile)\n"
    (EST / "kanji-parole-est.js").write_text(s + obj_block("KANJI_PAROLE_EST", dict(kp), True), encoding="utf-8")
    write_tsv(ROOT / "glosse-kanji-estensione.tsv",
              ["kanji", "on", "kun", "significato_en", "frequenza_rango", "tratti", "livello_stimato",
               "parole_waller", "livello_tuo (se diverso)", "glossa_it"],
              [[k, "、".join(META[k]["on"]), "、".join(META[k]["kun"]), "; ".join(META[k]["en"]), META[k]["freq"] or "",
                META[k]["tratti"], f"N{KJ[k][2]}" if KJ[k][2] else "oltre N1", " ".join((META[k]["parole_waller"] or META[k].get("parole_estensione", []))[:4]), "", KJ[k][1]] for k in KJ])
    # componenti nuovi: quelli non già in coda né usati dai kanji N5/N4 (già glossati in Oku)
    cq = ROOT / "data" / "comp-glosse-da-scrivere.tsv"
    queued = {l.split("\t", 1)[0] for l in cq.read_text(encoding="utf-8").splitlines()[1:]} if cq.exists() else set()
    low = {p for k, lv in c.wk.items() if lv in (4, 5) for p in c.krad.get(k, [])}
    new_comp = defaultdict(list)
    for k, v in COMP.items():
        for p in v:
            if p not in queued and p not in low:
                new_comp[p].append(k)
    write_tsv(EST / "comp-glosse-estensione.tsv",
              ["componente", "forma_unicode", "nota", "significato_en_kd2", "n_kanji", "esempi", "glossa_it"],
              [[p, c.stand.get(p, ""), f"in KRADFILE «{p}» sta per {c.stand[p]}" if p in c.stand else "",
                "" if p in c.stand else "; ".join(c.kd2.get(p, {}).get("en", [])), len(ks), "".join(ks[:8]), ""]
               for p, ks in sorted(new_comp.items(), key=lambda kv: (-len(kv[1]), kv[0]))])
    L.append(f"\nKanji usati nelle parole Waller ma assenti dalle liste Waller dei kanji: **{len(fuori)}** "
             f"({' '.join(f'N{n} {sum(1 for v in fuori.values() if v == n)}' for n in (5, 4, 3, 2, 1))}). "
             f"Kanji usati solo nelle parole dell'estensione (oltre N1): **{len(oltre)}**. "
             f"Per il livello di lettura valgono la lista più facile che li usa. Estensione di KJ: **{len(KJ)}** in "
             f"`data/estensione/kanji-est.js` (KJ_EST, COMP_EST {len(COMP)}), glosse da scrivere in "
             f"`glosse-kanji-estensione.tsv`, componenti nuovi {len(new_comp)} in `comp-glosse-estensione.tsv`. "
             "Elenco con le parole che li usano: `data/estensione/kanji-fuori-liste.tsv`.")
    (EST / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:12 + len(stats)]))


if __name__ == "__main__":
    main()
