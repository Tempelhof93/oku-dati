"""Materiale tematico per Oku: cucina, bonsai, origami, filosofia, poesia, storia, dialetti, manga, …

Uso:
    python -I -X utf8 scripts/temi.py            # tutti i temi
    python -I -X utf8 scripts/temi.py cucina     # un tema

Tre fonti per tema, ognuna col suo `src`:
  jmd   JMdict (etichette di ambito/dialetto/registro)                CC BY-SA 4.0
  jawp  Wikipedia giapponese: titoli delle categorie, lettura e prima
        frase dell'articolo (testo CC BY-SA 4.0, attribuzione per URL)
  wd    Wikidata: etichette en/it (it = solo riferimento, NON glossa),
        nome in kana (P1814), date (P569/P570/P571/P580/P582)            CC0

Ogni voce è collegata ai kanji che contiene e al livello JLPT minimo per leggerla
(il livello del kanji più difficile; 0 = contiene kanji oltre N1; 5 = solo kana).
Le risposte HTTP sono in cache (work/http): rilanciare costa zero richieste.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"
OUT = ROOT / "data" / "temi"
MAN = json.loads((SRC / "MANIFEST.json").read_text(encoding="utf-8"))["file"]
JMD_ZIP = next(k for k in MAN if k.startswith("jmdict-simplified/"))
TODAY = date.today().isoformat()
S_JMD = f"jmd:{MAN[JMD_ZIP]['data']}"
S_JAWP = f"jawp:{TODAY}"
S_WD = f"wd:{TODAY}"

# tema: (categorie jawiki con profondità, filtri JMdict)
#   filtri JMdict: ("field"|"misc"|"dialect", etichetta) oppure ("gloss", regex sulla glossa inglese)
TEMI = {
    "cucina": ([("日本の料理", 0), ("和菓子", 1), ("日本の麺料理", 0), ("寿司", 0), ("郷土料理", 1), ("日本の食文化", 0),
                ("日本の調味料", 0), ("漬物", 0), ("日本の鍋料理", 0)],
               [("field", "food")]),
    "bonsai-giardino": ([("盆栽", 1), ("日本庭園", 1)],
                        [("field", "gardn"), ("gloss", r"\bbonsai\b"), ("gloss", r"\bJapanese garden")]),
    "origami": ([("折り紙", 2), ("折り紙作家", 0)], [("gloss", r"\borigami\b|paper folding")]),
    "filosofia-religione": ([("日本の哲学", 1), ("日本の思想史", 1), ("日本の哲学者", 0), ("禅宗", 1), ("日本の仏教", 0),
                             ("神道", 0), ("日本の美学", 1)],
                            [("field", "phil"), ("field", "Buddh"), ("field", "Shinto")]),
    "poesia": ([("和歌", 1), ("俳諧", 1), ("俳句", 1), ("季語", 1), ("百人一首", 1), ("日本の詩", 0), ("平安時代の歌人", 0)],
               [("misc", "poet"), ("gloss", r"\b(haiku|waka|tanka|renga|haikai)\b|season word|kigo")]),
    "storia": ([("日本の元号", 0), ("日本の時代区分", 0), ("戦国大名", 0), ("日本の城", 0), ("江戸時代", 0),
                ("明治時代", 0), ("戦国時代 (日本)", 0)],
               [("misc", "hist")]),
    "dialetti": ([("日本語の方言", 1)],
                 [("dialect", t) for t in ("ksb", "osb", "kyb", "ktb", "thb", "tsug", "hob", "nab", "tsb", "kyu", "rkb")]),
    "manga-anime": ([("漫画用語", 1), ("漫画・アニメの表現", 1), ("漫画のジャンル", 0), ("漫画の形式", 0),
                     ("漫画制作", 0), ("同人", 0)],
                    [("misc", "m-sl"), ("field", "manga"), ("gloss", r"\b(manga|anime)\b")]),
    "onomatopee": ([("オノマトペ", 0)], [("misc", "on-mim")]),
    "mito-folklore": ([("日本の妖怪", 1), ("日本の神", 0), ("日本神話", 1), ("日本の伝説", 0), ("日本の民話", 0)],
                      [("field", "jpmyth"), ("misc", "dei"), ("gloss", r"\byokai\b|\byōkai\b")]),
    # musica, abbigliamento e scrittura hanno ora un tema proprio: 和楽器, 和服 e 書 sono stati spostati lì
    "arti-tradizionali": ([("茶道", 1), ("華道", 1), ("能", 1), ("歌舞伎", 1), ("日本の伝統芸能", 0),
                           ("日本の伝統工芸", 1), ("日本刀", 1), ("落語", 0)],
                          [("field", "noh"), ("field", "kabuki"), ("field", "hanaf"),
                           ("gloss", r"tea ceremony|ikebana|flower arrangement")]),
    "musica": ([("和楽器", 1), ("雅楽", 0), ("日本の民謡", 1), ("日本の民謡の楽曲", 0), ("学校唱歌", 0),
                ("日本の童歌", 0), ("長唄", 0), ("声明", 0), ("演歌", 0), ("音頭", 0), ("日本の音楽史", 0),
                ("浪曲", 0)],
               [("field", "music")]),
    "abbigliamento": ([("和服", 1), ("和裁", 0)],
                      [("gloss", r"\bkimono\b|\bobi\b|hakama|yukata|haori|\bgeta\b|\bzori\b|\btabi\b|"
                                 r"(traditional|Japanese) (clothing|dress|garment)")]),
    "architettura": ([("日本の建築様式", 1), ("神社建築", 1), ("寺院建築", 1), ("日本の民家", 1), ("日本の住宅", 1),
                      ("日本の建築史", 0)],
                     [("field", "archit")]),
    "scrittura-calligrafia": ([("書", 0), ("仮名", 1), ("漢字", 1), ("日本の書家", 0), ("印章", 0), ("書道家系", 0)],
                              [("gloss", r"calligraphy|\binkstone|ink ?stick|writing brush|stroke order|"
                                         r"radical \(kanji\)")]),
    "simboli-stemmi": ([("家紋", 1), ("日本の都道府県の象徴", 1)], [("gloss", r"family crest|\bkamon\b")]),
    "budo-giochi": ([("武道", 1)], [("field", "MA"), ("field", "sumo"), ("field", "go"), ("field", "shogi")]),
    "feste-calendario": ([("日本の祭り", 1), ("年中行事", 1)], [("gloss", r"festival|\bmatsuri\b|seasonal festival")]),
    # lessici della lingua (solo JMdict)
    "proverbi": ([], [("misc", "proverb")]),
    "yojijukugo": ([], [("misc", "yoji")]),
    "keigo": ([], [("misc", "hon"), ("misc", "hum"), ("misc", "pol")]),
    "arcaismi": ([], [("misc", "arch")]),
    "gergo": ([], [("misc", "sl"), ("misc", "net-sl"), ("misc", "col")]),
    "contatori": ([], [("partOfSpeech", "ctr")]),
}

# pagine in più per tema, senza una categoria adatta (quelle che non esistono vengono saltate)
TITOLI_EXTRA = {
    "musica": ["都節音階", "律音階", "民謡音階", "琉球音階", "ヨナ抜き音階", "陰旋法", "陽旋法", "呂旋法", "律旋法",
               "十二律", "五音音階", "日本の音楽", "邦楽", "箏曲", "三味線音楽", "地歌", "義太夫節", "端唄", "小唄",
               "詩吟", "御詠歌", "童謡", "唱歌", "文部省唱歌", "子守唄", "わらべうた", "間 (音楽)", "序破急"],
    "scrittura-calligrafia": ["書道", "平仮名", "片仮名", "万葉仮名", "変体仮名", "筆順", "部首", "楷書体", "行書体",
                              "草書体", "篆書体", "隷書体", "文房四宝", "硯", "墨", "筆", "和紙", "落款", "書き初め"],
    "abbigliamento": ["着物", "帯 (服飾)", "袴", "浴衣", "羽織", "下駄", "草履", "足袋", "十二単", "振袖", "留袖", "法被"],
    "architettura": ["日本建築", "書院造", "寝殿造", "数寄屋造", "合掌造り", "町家", "床の間", "障子", "襖", "畳",
                     "縁側", "鳥居", "五重塔", "天守", "瓦"],
    "origami": ["折り紙", "折り鶴", "千羽鶴", "吉澤章", "ユニット折り紙", "折り紙の数学"],
    "manga-anime": ["漫画", "アニメ", "日本のアニメ", "コマ (漫画)", "吹き出し", "スクリーントーン", "効果線",
                    "描き文字", "少年漫画", "少女漫画", "青年漫画", "劇画", "四コマ漫画", "同人誌", "コミックマーケット",
                    "声優", "セル画", "作画監督"],
    "onomatopee": ["オノマトペ", "擬音語", "擬態語", "擬声語"],
}

MAX_PAGINE = 600
KANJI_RE = re.compile(r"[㐀-䶿一-鿿豈-﫿々]")
KANA_ONLY = re.compile(r"^[ぁ-ゖァ-ヺーゝゞ・]+$")
SKIP_TITLE = re.compile(r"一覧|年表|^Template:|の歴史$|^List|曖昧さ回避")


# ---------------------------------------------------------------- fonti locali

def load_jmd():
    z = zipfile.ZipFile(SRC / JMD_ZIP)
    words = json.load(z.open(z.namelist()[0]))["words"]
    by_form = defaultdict(list)
    for w in words:
        for x in w["kanji"] + w["kana"]:
            by_form[x["text"]].append(w)
    return words, by_form


def load_levels():
    wk = json.loads((SRC / "waller/kanji-data.json").read_text(encoding="utf-8"))
    kanji_lv = {k: v["jlpt_new"] for k, v in wk.items() if v.get("jlpt_new")}
    import csv
    vocab_lv = {}
    for n in (5, 4, 3, 2, 1):
        with (SRC / f"waller/n{n}.csv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                vocab_lv.setdefault((r["kanji"] or r["kana"], r["kana"]), n)
    # 327 kanji (分, 無, 的, 可, 身…) compaiono nelle parole Waller ma non nelle liste Waller dei kanji:
    # per il LIVELLO DI LETTURA valgono il livello della lista più facile che li usa (分 → N5 per 自分).
    # Non entrano in KJ (le liste dei kanji restano quelle di Waller): vedi kanji_fuori_liste().
    for (k, _), n in vocab_lv.items():
        for ch in KANJI_RE.findall(k.replace("々", "")):
            if ch not in kanji_lv or (ch in _FUORI and n > kanji_lv[ch]):
                if ch not in kanji_lv:
                    _FUORI.add(ch)
                kanji_lv[ch] = n
    return kanji_lv, vocab_lv


_FUORI: set = set()


def kanji_fuori_liste() -> dict:
    """Kanji usati nelle parole Waller ma assenti dalle liste Waller dei kanji → livello di lettura assegnato."""
    kanji_lv, _ = load_levels()
    return {k: kanji_lv[k] for k in sorted(_FUORI, key=lambda c: (-kanji_lv[c], c))}


_VARIANTS: dict | None = None


def variant_map() -> dict:
    """Forma antica/variante → forma moderna con livello JLPT, dalle <variant> di KANJIDIC2.
    Serve solo al calcolo del livello: i testi restano nella grafia originale."""
    global _VARIANTS
    if _VARIANTS is not None:
        return _VARIANTS
    sha = MAN["edrdg/kanjidic2.xml.gz"]["sha256"][:12]
    cache = ROOT / "work" / f"kd2-varianti-{sha}.json"
    if cache.exists():
        _VARIANTS = json.loads(cache.read_text(encoding="utf-8"))
        return _VARIANTS
    import gzip
    import xml.etree.ElementTree as ET
    by_code, var = {}, {}
    with gzip.open(SRC / "edrdg/kanjidic2.xml.gz", "rb") as f:
        for _, el in ET.iterparse(f):
            if el.tag != "character":
                continue
            lit = el.findtext("literal")
            for c in el.iterfind("codepoint/cp_value"):
                by_code[(c.get("cp_type"), c.text)] = lit
            var[lit] = [(v.get("var_type"), v.text) for v in el.iterfind("misc/variant")]
            el.clear()
    wk = json.loads((SRC / "waller/kanji-data.json").read_text(encoding="utf-8"))
    graded = {k for k, v in wk.items() if v.get("jlpt_new")}
    out = {}
    for lit, vs in var.items():
        if lit in graded:
            continue
        for v in vs:
            tgt = by_code.get(v)
            if tgt in graded:
                out[lit] = tgt
                break
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    _VARIANTS = out
    return out


def level_for(text: str, kanji_lv: dict) -> tuple[list[str], int]:
    """Kanji della voce (nella grafia originale) e livello minimo per leggerla.
    Una variante antica (戶, 靑, 瀧…) vale il livello della sua forma moderna."""
    ks = list(dict.fromkeys(KANJI_RE.findall(text.replace("々", ""))))
    if not ks:
        return [], 5
    vm = variant_map()
    lvs = [kanji_lv.get(k) or kanji_lv.get(vm.get(k, ""), 0) for k in ks]
    return ks, (0 if 0 in lvs else min(lvs))


# ---------------------------------------------------------------- JMdict

def jmd_items(words, filters, kanji_lv, vocab_lv) -> list[dict]:
    out = []
    for w in words:
        hit_tags, hit_sense = [], None
        for s in w["sense"]:
            gl = " ; ".join(g["text"] for g in s["gloss"])
            for kind, t in filters:
                ok = (re.search(t, gl, re.I) if kind == "gloss" else t in s[kind])
                if ok:
                    hit_tags.append(t if kind != "gloss" else "gloss")
                    hit_sense = hit_sense or s
        if not hit_sense:
            continue
        k = w["kanji"][0]["text"] if w["kanji"] else w["kana"][0]["text"]
        kana = [x for x in w["kana"] if not w["kanji"] or "*" in x["appliesToKanji"] or k in x["appliesToKanji"]]
        r = (kana or w["kana"])[0]["text"]
        ks, lv = level_for(k, kanji_lv)
        out.append({"ja": k, "kana": r, "kana_src": S_JMD, "en": "; ".join(g["text"] for g in hit_sense["gloss"]),
                    "it_rif": "", "jmd_id": w["id"], "etichette": sorted(set(hit_tags)),
                    "comune": any(x["common"] for x in w["kanji"] + w["kana"]),
                    "kanji": ks, "lv_lettura": lv, "lv_parola": vocab_lv.get((k, r)), "src": S_JMD})
    out.sort(key=lambda x: (not x["comune"], -x["lv_lettura"] if x["lv_lettura"] else 9, x["kana"]))
    return out


# ---------------------------------------------------------------- Wikipedia + Wikidata

# dopo il titolo: «（よみ、…）» oppure «（変種、よみ）»; spazi ammessi
READING_RE = re.compile(r"[』」]?\s*[（(](?:[^（）()、,]{1,12}[、,]\s*)?([ぁ-ゖァ-ヺー・ 　]+?)\s*[、,）)/／]")


def chunks(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def wp_pages(cats) -> dict[str, list[str]]:
    pages = {}
    for cat, depth in cats:
        print(f"   categoria {cat} (profondità {depth})", flush=True)
        for t, cs in wiki.category_members("ja", cat, depth).items():
            if not SKIP_TITLE.search(t):
                pages.setdefault(t, []).extend(cs)
    return pages


def wp_details(titles: list[str]) -> dict[str, dict]:
    det = {}
    print(f"   {len(titles)} pagine: estratti e Wikidata…", flush=True)
    for ch in chunks(titles, 20):
        r = wiki.api("ja", action="query", prop="extracts|pageprops", exintro="1", explaintext="1",
                     exsentences="2", ppprop="wikibase_item", titles="|".join(ch), redirects="1")
        for p in r["query"].get("pages", []):
            if p.get("missing"):
                continue
            det[p["title"]] = {"extract": (p.get("extract") or "").strip(),
                               "qid": p.get("pageprops", {}).get("wikibase_item")}
    return det


def wd_details(qids: list[str]) -> dict[str, dict]:
    out = {}
    for ch in chunks([q for q in qids if q], 50):
        url_params = dict(action="wbgetentities", ids="|".join(ch), props="labels|sitelinks|claims",
                          languages="ja|it|en", sitefilter="itwiki|enwiki")
        r = wiki.api_wd(**url_params)
        for q, e in r.get("entities", {}).items():
            cl = e.get("claims", {})

            def time(p):
                try:
                    return cl[p][0]["mainsnak"]["datavalue"]["value"]["time"][:5].lstrip("+")
                except (KeyError, IndexError, TypeError):
                    return None

            def string(p):
                try:
                    return cl[p][0]["mainsnak"]["datavalue"]["value"]
                except (KeyError, IndexError, TypeError):
                    return None

            lab = e.get("labels", {})
            sl = e.get("sitelinks", {})
            out[q] = {"en": lab.get("en", {}).get("value", ""), "it": lab.get("it", {}).get("value", ""),
                      "itwiki": sl.get("itwiki", {}).get("title"), "enwiki": sl.get("enwiki", {}).get("title"),
                      "kana": string("P1814"),
                      "date": {k: v for k, v in (("nascita", time("P569")), ("morte", time("P570")),
                                                  ("origine", time("P571")), ("inizio", time("P580")),
                                                  ("fine", time("P582"))) if v}}
    return out


def clean_title(t: str) -> str:
    return re.sub(r"\s*\(.*?\)$", "", t).strip()


def wp_items(cats, by_form, kanji_lv, vocab_lv, titles: list[str] | None = None) -> list[dict]:
    """Voci da categorie jawiki (`cats`) oppure da un elenco esplicito di titoli (`titles`)."""
    pages = wp_pages(cats) if cats else {}
    for t in titles or []:
        pages.setdefault(t, []).append("(elenco)")
    if len(pages) > MAX_PAGINE:
        # precedenza: titoli che sono parole di JMdict, poi i più corti (termini più che nomi propri)
        keep = sorted(pages, key=lambda t: (clean_title(t) not in by_form, len(t), t))[:MAX_PAGINE]
        print(f"   {len(pages)} pagine: tengo le prime {MAX_PAGINE}", flush=True)
        pages = {t: pages[t] for t in keep}
    det = wp_details(sorted(pages))
    wd = wd_details(sorted({d["qid"] for d in det.values() if d["qid"]}))
    out = []
    for t, d in det.items():
        ja = clean_title(t)
        ex = d["extract"]
        mt = re.search(r"[ 　]*".join(map(re.escape, ja)), ex[:200])  # «重森 三玲» = 重森三玲
        # prima del titolo solo punteggiatura: altrimenti la lettura è di un nome più lungo (琴ノ浦 温山荘園)
        ok = mt is not None and not ex[:mt.start()].strip(" 　]】」』「『[")
        m = READING_RE.match(ex, mt.end()) if ok else None
        wp_kana = m.group(1).replace(" ", "").replace("　", "") if m else None
        w = wd.get(d["qid"] or "", {})
        kana, ksrc = None, None
        if KANA_ONLY.match(ja):
            kana, ksrc = ja, "titolo"
        else:
            jm = [x for x in by_form.get(ja, []) if any(k["text"] == ja for k in x["kanji"])]
            jm_readings = list(dict.fromkeys(r["text"] for x in jm for r in x["kana"]
                                             if "*" in r["appliesToKanji"] or ja in r["appliesToKanji"]))
            if wp_kana and (not jm_readings or wp_kana in jm_readings):
                kana, ksrc = wp_kana, S_JAWP + (" = " + S_JMD if wp_kana in jm_readings else "")
            elif len(jm_readings) == 1:
                kana, ksrc = jm_readings[0], S_JMD
            elif w.get("kana"):
                kana, ksrc = w["kana"], S_WD
            # altrimenti: nessuna lettura. Non si inventa.
        ks, lv = level_for(ja, kanji_lv)
        out.append({"ja": ja, "kana": kana, "kana_src": ksrc, "en": w.get("en", ""), "it_rif": w.get("it", ""),
                    "qid": d["qid"], "wp": f"https://ja.wikipedia.org/wiki/{t.replace(' ', '_')}",
                    "itwiki": w.get("itwiki"), "categorie": sorted(set(pages.get(t, []))),
                    "testo_ja": ex, "date": w.get("date", {}), "kanji": ks, "lv_lettura": lv,
                    "lv_parola": vocab_lv.get((ja, kana)) if kana else None,
                    "src": S_JAWP + (" " + S_WD if d["qid"] else "")})
    out.sort(key=lambda x: (x["kana"] is None, x["kana"] or x["ja"]))
    return out


# ---------------------------------------------------------------- main

def main():
    want = sys.argv[1:] or list(TEMI)
    OUT.mkdir(parents=True, exist_ok=True)
    print("carico JMdict e livelli…")
    words, by_form = load_jmd()
    kanji_lv, vocab_lv = load_levels()
    summary = {}
    for tema in want:
        cats, filters = TEMI[tema]
        print(f"== {tema}")
        lex = jmd_items(words, filters, kanji_lv, vocab_lv) if filters else []
        extra = TITOLI_EXTRA.get(tema, [])
        enc = wp_items(cats, by_form, kanji_lv, vocab_lv, extra) if cats or extra else []
        (OUT / f"{tema}.json").write_text(json.dumps(
            {"tema": tema, "generato": TODAY, "lessico_jmdict": lex, "voci_wikipedia": enc},
            ensure_ascii=False, indent=1), encoding="utf-8")
        summary[tema] = (len(lex), len(enc), sum(1 for e in enc if e["kana"]))
        print(f"   JMdict {len(lex)} · Wikipedia {len(enc)} (con lettura {summary[tema][2]})")
    write_index()


def write_index():
    """Indice incrociato kanji → temi, e riepilogo, su tutti i file di tema presenti."""
    by_kanji = defaultdict(lambda: defaultdict(list))
    rows = []
    for f in sorted(OUT.glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        lex, enc = d["lessico_jmdict"], d["voci_wikipedia"] + d.get("voci_wikizionario", [])
        for x in lex + enc:
            for k in x["kanji"]:
                if len(by_kanji[k][d["tema"]]) < 12:
                    by_kanji[k][d["tema"]].append(x["ja"])
        lv = defaultdict(int)
        for x in lex + enc:
            lv[x["lv_lettura"]] += 1
        rows.append((d["tema"], len(lex), len(enc), sum(1 for e in enc if e["kana"]),
                     sum(1 for e in enc if e["testo_ja"]), lv))
    (OUT / "_kanji-temi.json").write_text(json.dumps(by_kanji, ensure_ascii=False, indent=0), encoding="utf-8")
    L = [f"# Temi — riepilogo\n\nGenerato da `scripts/temi.py` il {TODAY}.\n",
         "`lv_lettura` = livello del kanji più difficile della voce (5…1; 0 = kanji oltre N1).\n",
         "| tema | lessico JMdict | voci Wikipedia | con lettura | con testo | leggibili a N5·N4·N3·N2·N1 | oltre N1 |",
         "|---|---|---|---|---|---|---|"]
    for t, a, b, c, e, lv in rows:
        L.append(f"| {t} | {a} | {b} | {c} | {e} | {lv[5]}·{lv[4]}·{lv[3]}·{lv[2]}·{lv[1]} | {lv[0]} |")
    (OUT / "_INDICE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
