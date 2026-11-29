"""Conversione dei dati di Oku, livello per livello.

Uso:
    python -I -X utf8 scripts/build.py 3            # costruisce N3
    python -I -X utf8 scripts/build.py 3 2          # N3 e N2 (tono.js e comp-glosse cumulativi)
    python -I -X utf8 scripts/build.py 3 --oku percorso/oku.html   # controlli anche contro Oku

Legge solo i file locali in sources/ (vedi fetch_sources.py e sources/MANIFEST.json).
Nessuna glossa italiana viene prodotta: i campi italiani restano stringhe vuote.

Ruoli delle fonti:
  kd2      KANJIDIC2 XML (EDRDG)            significati, letture, tratti dei kanji
  krad     KRADFILE (EDRDG)                 scomposizione in componenti
  jmd      JMdict via jmdict-simplified     letture e significati del vocabolario
  kanjium  Kanjium accents.txt              accento tonale
  waller-k / waller-v                       SOLO l'assegnazione al livello N5-N1
  jmdx     JMdict_e XML (EDRDG)             SOLO la colonna frequenza dei TSV
  controprova (jkindrix)                    SOLO confronto, mai copiata
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import glosse  # noqa: E402  le glosse italiane scritte da Giorgio (glosse/it.json): si leggono, non si inventano
G = glosse.load()
SRC = ROOT / "sources"
OUT = ROOT / "data"
WORK = ROOT / "work"

MAN = json.loads((SRC / "MANIFEST.json").read_text(encoding="utf-8"))["file"]


def d(rel: str) -> str:
    return MAN[rel]["data"]


JMD_ZIP = next(k for k in MAN if k.startswith("jmdict-simplified/"))
S_KD2 = f"kd2:{d('edrdg/kanjidic2.xml.gz')}"
S_KRAD = f"krad:{d('edrdg/kradzip.zip')}"
S_JMD = f"jmd:{d(JMD_ZIP)}"
S_JMDX = f"jmdx:{d('edrdg/JMdict_e.gz')}"
S_KJM = f"kanjium:{d('kanjium/accents.txt')}"
S_WK = f"waller-k:{d('waller/kanji-data.json')}"
S_WV = f"waller-v:{d('waller/n3.csv')}"

# ---------------------------------------------------------------- kana

SMALL = set("ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ")
KANA_RE = re.compile(r"^[ぁ-ゖゝゞァ-ヺーヽヾ]+$")
# Notazione KANJIDIC2: "-" segna una lettura usata come affisso (王 -ノウ in 親王),
# "." separa l'okurigana nelle kun (つ.ぐ). Sono kana più segni della fonte, non errori.
KUN_RE = re.compile(r"^-?[ぁ-ゖァ-ヺー]+(\.[ぁ-ゖ]+)?-?$")


def is_kana(s: str) -> bool:
    return bool(KANA_RE.match(s))


def morae(s: str) -> int:
    return sum(1 for ch in s if ch not in SMALL)


def kata2hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


# ---------------------------------------------------------------- fonti


def load_kd2() -> dict:
    out = {}
    with gzip.open(SRC / "edrdg/kanjidic2.xml.gz", "rb") as f:
        for _, el in ET.iterparse(f):
            if el.tag != "character":
                continue
            lit = el.findtext("literal")
            misc = el.find("misc")
            rec = {
                "tratti": int(misc.findtext("stroke_count")),
                "grado": int(misc.findtext("grade")) if misc.findtext("grade") else None,
                "freq": int(misc.findtext("freq")) if misc.findtext("freq") else None,
                "jlpt_old": int(misc.findtext("jlpt")) if misc.findtext("jlpt") else None,
                "on": [], "kun": [], "en": [],
            }
            for g in el.iterfind("reading_meaning/rmgroup"):
                for r in g.iterfind("reading"):
                    if r.get("r_type") == "ja_on":
                        rec["on"].append(r.text)
                    elif r.get("r_type") == "ja_kun":
                        rec["kun"].append(r.text)
                for m in g.iterfind("meaning"):
                    if m.get("m_lang") is None:
                        rec["en"].append(m.text)
            out[lit] = rec
            el.clear()
    return out


def load_krad() -> tuple[dict, dict]:
    z = zipfile.ZipFile(SRC / "edrdg/kradzip.zip")
    comp = {}
    for line in z.read("kradfile").decode("euc_jp").splitlines():
        if line.startswith("#") or " : " not in line:
            continue
        k, rest = line.split(" : ", 1)
        comp[k] = rest.split()
    # caratteri "sostituti" dichiarati in kradintro: es. 化 sta per ⺅
    stand = {}
    for line in z.read("kradintro").decode("euc_jp").splitlines():
        m = re.match(r"#\s+(\S)\s+U\+([0-9A-F]+)", line)
        if m:
            stand[m.group(1)] = chr(int(m.group(2), 16))
    return comp, stand


def load_jmd() -> tuple[dict, dict]:
    z = zipfile.ZipFile(SRC / JMD_ZIP)
    words = json.load(z.open(z.namelist()[0]))["words"]
    by_id = {w["id"]: w for w in words}
    by_form = defaultdict(list)
    for w in words:
        for x in w["kanji"] + w["kana"]:
            by_form[x["text"]].append(w)
    return by_id, by_form


def load_jmd_priority() -> dict:
    """seq -> {forma: [tag di priorità]} dall'XML originale. Cache in work/."""
    sha = MAN["edrdg/JMdict_e.gz"]["sha256"][:12]
    cache = WORK / f"jmdx-pri-{sha}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    pri = {}
    with gzip.open(SRC / "edrdg/JMdict_e.gz", "rb") as f:
        for _, el in ET.iterparse(f):
            if el.tag != "entry":
                continue
            forms = {}
            for k in el.iterfind("k_ele"):
                forms[k.findtext("keb")] = [p.text for p in k.iterfind("ke_pri")]
            for r in el.iterfind("r_ele"):
                forms[r.findtext("reb")] = [p.text for p in r.iterfind("re_pri")]
            pri[el.findtext("ent_seq")] = forms
            el.clear()
    WORK.mkdir(exist_ok=True)
    cache.write_text(json.dumps(pri, ensure_ascii=False), encoding="utf-8")
    return pri


def load_kanjium() -> dict:
    out = defaultdict(list)
    for line in (SRC / "kanjium/accents.txt").read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if len(p) == 3:
            out[(p[0], p[1])].append(p[2])
    return out


def load_waller_kanji() -> dict:
    data = json.loads((SRC / "waller/kanji-data.json").read_text(encoding="utf-8"))
    # SOLO jlpt_new: i campi wk_* (WaniKani) hanno licenza incompatibile e non vengono letti
    return {k: v["jlpt_new"] for k, v in data.items() if v.get("jlpt_new")}


def load_kanjialive_radicals() -> dict:
    """Radicali Kanji alive (CC BY 4.0): nome giapponese, significato, posizione. Solo riferimento
    per chi scrive COMP_GLOSS. Chiavi: carattere originale e sua forma NFKC (⼀ → 一)."""
    p = SRC / "kanjialive/japanese-radicals.csv"
    if not p.exists():
        return {}
    out = {}
    with p.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = {"nome": r["Reading"], "en": r["Meaning"], "posizione": r["Position-J"]}
            for key in (r["Radical"], unicodedata.normalize("NFKC", r["Radical"])):
                if key and not ("" <= key <= ""):
                    out.setdefault(key, v)
    return out


def load_waller_vocab(n: int) -> list[dict]:
    with (SRC / f"waller/n{n}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- accento

JMD2KJM = {"名": ("n", "n-adv", "n-t", "n-suf", "n-pref", "adj-no", "n-pr"), "副": ("adv", "adv-to"),
           "形動": ("adj-na",), "代": ("pn",), "感": ("int",), "形": ("adj-i", "adj-ix"),
           "動": ("v",), "接": ("conj",), "連体": ("adj-pn",)}


def kjm_labels(pos: list[str]) -> set[str]:
    lab = set()
    for p in pos:
        for k, v in JMD2KJM.items():
            if p in v or (k == "動" and p.startswith("v")):
                lab.add(k)
    return lab


def parse_accent(raw: str) -> list[tuple[set | None, int]]:
    segs, cur = [], None
    for t in raw.split(","):
        m = re.fullmatch(r"(?:\(([^)]*)\))?(\d+)", t)
        if not m:
            raise ValueError(raw)
        if m.group(1):
            cur = set(m.group(1).split(";"))
        segs.append((cur, int(m.group(2))))
    return segs


def pick_accent(raws: list[str], pos: list[str]):
    raw = raws[0]
    segs = parse_accent(raw)
    nums = [n for _, n in segs]
    if all(ps is None for ps, _ in segs):
        how = "unico" if len(nums) == 1 else "primo di più varianti"
        return nums[0], raw, nums[1:], how
    lab = kjm_labels(pos)
    cand = [n for ps, n in segs if ps and ps & lab]
    if cand:
        return cand[0], raw, [n for n in nums if n != cand[0]], "per categoria (" + ",".join(sorted(lab)) + ")"
    return None, raw, nums, "categoria non risolta"


# ---------------------------------------------------------------- build


def applies(lst: list[str], form: str | None) -> bool:
    return form is None or "*" in lst or form in lst


def senses_for(e: dict, k: str | None, r: str) -> list[dict]:
    return [s for s in e["sense"] if applies(s["appliesToKana"], r) and (k is None or applies(s["appliesToKanji"], k))]


def entry_ok(e: dict, k: str | None, r: str) -> bool:
    if k and k not in [x["text"] for x in e["kanji"]]:
        return False
    kana = [x for x in e["kana"] if x["text"] == r]
    return bool(kana) and (k is None or applies(kana[0]["appliesToKanji"], k))


def freq_key(tags: list[str]) -> tuple:
    nf = next((int(t[2:]) for t in tags if t.startswith("nf")), 99)
    first = any(t in tags for t in ("news1", "ichi1", "spec1", "gai1"))
    second = any(t in tags for t in ("news2", "ichi2", "spec2", "gai2"))
    return (nf, 0 if first else 1 if second else 2)


class Ctx:
    def __init__(self):
        print("carico le fonti…")
        self.kd2 = load_kd2()
        self.krad, self.stand = load_krad()
        self.jmd, self.jmd_form = load_jmd()
        self.pri = load_jmd_priority()
        self.kjm = load_kanjium()
        self.wk = load_waller_kanji()
        self.wv = {n: load_waller_vocab(n) for n in (5, 4, 3, 2, 1)}


def build_kanji(c: Ctx, n: int, rep: dict) -> dict:
    chars = sorted((k for k, lv in c.wk.items() if lv == n),
                   key=lambda k: (c.kd2.get(k, {}).get("freq") or 9999, k))
    KJ, META, COMP, COMP_SRC = {}, {}, {}, {}
    rep["kanji_waller"] = len(chars)
    rep["kanji_assenti_kd2"] = [k for k in chars if k not in c.kd2]
    rep["kanji_senza_krad"] = [k for k in chars if k not in c.krad]
    for k in chars:
        if k not in c.kd2:
            continue  # una riga mancante è accettabile, una inventata no
        x = c.kd2[k]
        KJ[k] = [0, glosse.kanji(G, k), n]
        META[k] = {"src": S_KD2, "lv_src": S_WK, "en": x["en"], "on": x["on"], "kun": x["kun"],
                   "tratti": x["tratti"], "grado": x["grado"], "freq": x["freq"], "jlpt_old": x["jlpt_old"]}
        if k in c.krad:
            COMP[k] = c.krad[k]
            COMP_SRC[k] = S_KRAD
    rep["jlpt_old"] = Counter(META[k]["jlpt_old"] for k in META)
    return {"KJ": KJ, "META": META, "COMP": COMP, "COMP_SRC": COMP_SRC}


def build_vocab(c: Ctx, n: int, rep: dict, disc: list) -> list[dict]:
    lower = {(r["kanji"], r["kana"]) for m in range(5, n, -1) for r in c.wv[m]}
    bank, seen, missing, dup_lower, dup_same = [], set(), [], [], 0
    for i, row in enumerate(c.wv[n]):
        k = row["kanji"].strip() or None
        r = row["kana"].strip()
        if (row["kanji"], row["kana"]) in lower:
            dup_lower.append(k or r)
            continue
        e = c.jmd.get(row["jmdict_seq"])
        if not (e and entry_ok(e, k, r)):
            cands = [x for x in c.jmd_form.get(k or r, []) if entry_ok(x, k, r)]
            cands = list({x["id"]: x for x in cands}.values())
            if len(cands) == 1:
                disc.append({"tipo": "Waller ↔ JMdict", "voce": f"{k or ''} {r}",
                             "aggregato": f"Waller indica JMdict #{row['jmdict_seq']}",
                             "originale": f"in JMdict la coppia {k or ''}/{r} è nella voce #{cands[0]['id']}",
                             "risoluzione": "usata la voce JMdict che contiene davvero la coppia"})
                e = cands[0]
            else:
                missing.append(f"{k or ''} {r} (#{row['jmdict_seq']}, {len(cands)} candidati)")
                continue
        if (k, r) in seen:
            dup_same += 1
            continue
        seen.add((k, r))
        ss = senses_for(e, k, r)
        if not ss:
            missing.append(f"{k or ''} {r} (nessun senso applicabile)")
            continue
        en = "; ".join(g["text"] for g in ss[0]["gloss"])
        en_long = " ".join(f"{j + 1}) " + "; ".join(g["text"] for g in s["gloss"]) for j, s in enumerate(ss[:3]))
        pri = c.pri.get(e["id"], {}).get(k or r, [])
        bank.append({"k": k or r, "r": r, "m": glosse.parola(G, k or r, r), "v": 0, "lv": n, "en": en, "src": S_JMD, "lv_src": S_WV,
                     "id": e["id"], "_en_long": en_long, "_pos": ss[0]["partOfSpeech"],
                     "_uk": "uk" in ss[0]["misc"], "_pri": pri, "_ord": i})
    rep["vocab_waller"] = len(c.wv[n])
    rep["vocab_mancanti"] = missing
    rep["vocab_gia_in_livelli_inferiori"] = dup_lower
    rep["vocab_duplicati_interni"] = dup_same
    return bank


def load_wikt_accents() -> tuple[dict, str | None]:
    """Accenti di Tokyo dal Wikizionario giapponese (scripts/wikt_accento.py). Seconda fonte, indipendente."""
    p = SRC / "wiktionary/accenti.json"
    if not p.exists():
        return {}, None
    d = json.loads(p.read_text(encoding="utf-8"))
    return d["accenti"], f"jawt:{d['meta']['estratto']}"


def build_accent(c: Ctx, bank: list[dict], rep: dict) -> list[dict]:
    found, notfound, unresolved, dupl = [], 0, [], 0
    wk, s_jawt = load_wikt_accents()
    da_wikt, concordi, varianti, discordi = 0, 0, 0, []
    for b in bank:
        w = wk.get(f"{b['k']}|{b['r']}")
        keys = [(b["k"], b["r"])]
        if b["k"] == b["r"] and kata2hira(b["r"]) != b["r"]:
            keys.append((b["k"], kata2hira(b["r"])))
        raws = next((c.kjm[x] for x in keys if x in c.kjm), None)
        if not raws:
            if w and 0 <= w["tokyo"][0] <= morae(b["r"]):   # Kanjium non ce l'ha: Wikizionario
                found.append({"b": b, "n": w["tokyo"][0], "raw": f"wikt acc={','.join(map(str, w['tokyo']))}",
                              "alt": w["tokyo"][1:], "how": "dal Wikizionario (assente in Kanjium)", "src": s_jawt})
                da_wikt += 1
            else:
                notfound += 1
            continue
        dupl += len(raws) > 1
        num, raw, alt, how = pick_accent(raws, b["_pos"])
        if num is None:
            unresolved.append(f"{b['k']} {b['r']} «{raw}» pos={','.join(b['_pos'])}")
            continue
        rec = {"b": b, "n": num, "raw": raw, "alt": alt, "how": how, "src": S_KJM}
        if w:   # due fonti indipendenti: concordano se il numero scelto è tra quelli del Wikizionario
            if num in w["tokyo"]:
                concordi += 1
                rec["verificato"] = s_jawt
            elif any(x in w["tokyo"] for x in alt):   # il Wikizionario conferma un'altra variante di Kanjium
                varianti += 1
                rec["verificato"] = s_jawt + " (su una variante)"
                rec["wikt"] = w["tokyo"]
            else:
                discordi.append(f"{b['k']} {b['r']}: Kanjium «{raw}» → {num}, Wikizionario {w['tokyo']}")
                rec["wikt"] = w["tokyo"]
        found.append(rec)
    rep["accento_da_wikizionario"] = da_wikt
    rep["accento_concordi"] = concordi
    rep["accento_varianti"] = varianti
    rep["accento_discordi"] = discordi
    rep["accento_trovati"] = len(found)
    rep["accento_assenti"] = notfound
    rep["accento_non_risolti"] = unresolved
    rep["accento_righe_multiple"] = dupl
    rep["accento_scelta"] = Counter(a["how"].split(" (")[0] for a in found)
    return found


# ---------------------------------------------------------------- scrittura


def js(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def header(title: str, fonti: list[str]) -> str:
    lines = [f"// Oku — {title}", "// Generato da scripts/build.py: NON modificare a mano, rilanciare lo script.",
             "// Licenza: CC BY-SA 4.0. Fonti e attribuzioni: LICENZE.md", "// Fonti:"]
    for rel in fonti:
        m = MAN[rel]
        lines.append(f"//   {rel}  data {m['data']}  sha256 {m['sha256'][:16]}…")
    return "\n".join(lines) + "\n"


def obj_block(name: str, d: dict, assign_global: bool = False) -> str:
    body = ",\n".join(f"  {js(k)}: {js(v)}" for k, v in d.items())
    if assign_global:
        return f"globalThis.{name} = Object.assign(globalThis.{name} || {{}}, {{\n{body}\n}});\n"
    return f"Object.assign({name}, {{\n{body}\n}});\n"


GIA_IN_OKU = {5, 4}   # livelli i cui KJ e COMP sono già nell'app: si producono solo i metadati (letture)
VOCAB_GIA_IN_OKU = {5}  # livelli il cui vocabolario (BANK, LETT, TONO) è già nell'app: solo furigana e accento


def write_kanji_js(n: int, K: dict) -> None:
    s = header(f"kanji N{n}", ["edrdg/kanjidic2.xml.gz", "edrdg/kradzip.zip", "waller/kanji-data.json"])
    if n in GIA_IN_OKU:
        s += (f"\n// N{n}: KJ e COMP sono già in Oku e NON vengono riscritti (eviterebbe duplicati).\n"
              "// Qui solo KJ_META: letture on/kun, significato inglese, tratti, provenienza.\n")
        s += obj_block("KJ_META", K["META"], True)
        (OUT / f"n{n}.js").write_text(s, encoding="utf-8")
        return
    s += "\n// KJ[kanji] = [volume, glossa italiana (da scrivere), livello]\n" + obj_block("KJ", K["KJ"])
    s += "\n// COMP[kanji] = componenti KRADFILE (caratteri sostituti come nell'originale, vedi comp-glosse)\n"
    s += obj_block("COMP", K["COMP"])
    s += "\n// Metadati, non letti dall'app: provenienza e significato inglese per chi scrive le glosse\n"
    s += obj_block("KJ_META", K["META"], True) + "\n" + obj_block("COMP_SRC", K["COMP_SRC"], True)
    (OUT / f"n{n}.js").write_text(s, encoding="utf-8")


def public(b: dict) -> dict:
    return {k: v for k, v in b.items() if not k.startswith("_")}


def write_vocab_js(n: int, bank: list[dict], lett: dict, lett_src: dict) -> None:
    s = header(f"vocabolario N{n}", [JMD_ZIP, f"waller/n{n}.csv"])
    s += "\n// BANK: m = glossa italiana (da scrivere); en, src, lv_src, id = provenienza\nBANK.push(\n"
    s += ",\n".join("  " + js(public(b)) for b in bank) + "\n);\n"
    s += "\n// LETT[parola] = lettura in kana\n" + obj_block("LETT", lett)
    s += "\n" + obj_block("LETT_SRC", lett_src, True)
    furi = load_furigana()
    fg = {f"{b['k']}|{b['r']}": furi[(b["k"], b["r"])] for b in bank if (b["k"], b["r"]) in furi}
    if fg:
        s += ("\n// FURIGANA[\"parola|lettura\"] = [[testo, lettura o null], ...] da JmdictFurigana (CC BY-SA 4.0)\n"
              + obj_block("FURIGANA", fg, True))
    (OUT / f"vocab-n{n}.js").write_text(s, encoding="utf-8")


def load_wikt_it() -> dict:
    """Traduzioni italiane del Wikizionario per pagina (solo riferimento nei TSV, mai nei dati dell'app)."""
    p = SRC / "wiktionary/traduzioni-it.json"
    return json.loads(p.read_text(encoding="utf-8"))["traduzioni"] if p.exists() else {}


def write_relations(c: Ctx, bank: list[dict]) -> None:
    """Parole correlate e contrari da JMdict (campi related/antonym), solo fra parole dei livelli N5–N1."""
    by_k, by_r = defaultdict(list), defaultdict(list)
    for b in bank:
        by_k[b["k"]].append(b)
        by_r[b["r"]].append(b)

    def resolve(ref: list) -> list[str]:
        text = ref[0]
        reading = ref[1] if len(ref) > 1 and isinstance(ref[1], str) else None
        cands = by_k.get(text, []) or by_r.get(text, [])
        if reading:
            cands = [b for b in cands if b["r"] == reading]
        return [f"{b['k']}|{b['r']}" for b in cands]

    rel = {}
    for b in bank:
        e = c.jmd.get(b["id"])
        if not e:
            continue
        ss = senses_for(e, b["k"] if b["k"] != b["r"] else None, b["r"])
        corr = list(dict.fromkeys(x for s in ss for ref in s["related"] for x in resolve(ref)))
        contr = list(dict.fromkeys(x for s in ss for ref in s["antonym"] for x in resolve(ref)))
        me = f"{b['k']}|{b['r']}"
        corr, contr = [x for x in corr if x != me], [x for x in contr if x != me]
        if corr or contr:
            rel[me] = {**({"correlate": corr} if corr else {}), **({"contrari": contr} if contr else {}),
                       "src": S_JMD}
    s = header("parole correlate e contrari", [JMD_ZIP])
    s += ("\n// RELAZIONI[\"parola|lettura\"] = {correlate: [...], contrari: [...]}, dai campi xref/ant di JMdict;\n"
          "// solo collegamenti fra parole dei livelli N5–N1 (le altre non sono nell'app).\n")
    (OUT / "relazioni.js").write_text(s + obj_block("RELAZIONI", rel, True), encoding="utf-8")
    print(f"relazioni: {len(rel)} parole, contrari {sum(1 for v in rel.values() if 'contrari' in v)}")


def write_kanji_words(bank: list[dict]) -> None:
    """Per ogni kanji, le parole del vocabolario che lo contengono: prima i livelli più facili, poi per frequenza."""
    idx = defaultdict(list)
    for b in bank:   # bank è già ordinato per livello costruito e frequenza
        for ch in dict.fromkeys(re.findall(r"[㐀-鿿豈-﫿]", b["k"])):
            idx[ch].append((b["lv"], f"{b['k']}|{b['r']}|N{b['lv']}"))
    out = {k: [x for _, x in sorted(v, key=lambda t: -t[0])][:40] for k, v in idx.items()}
    s = header("indice kanji → parole", [JMD_ZIP])
    s += "\n// KANJI_PAROLE[kanji] = [\"parola|lettura|livello\", ...] (max 40, dal livello più facile)\n"
    (OUT / "kanji-parole.js").write_text(s + obj_block("KANJI_PAROLE", out, True), encoding="utf-8")
    print(f"indice kanji→parole: {len(out)} kanji")


def write_regional_accents(bank: list[dict], acc: list[dict]) -> None:
    """Accento di Tokyo accanto a quello regionale (soprattutto 京阪, Kyoto–Osaka) dal Wikizionario: tema dialetti."""
    p = SRC / "wiktionary/accenti-regionali.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    tokyo = {f"{a['b']['k']}|{a['b']['r']}": a["n"] for a in acc}
    out = []
    for b in bank:
        kr = f"{b['k']}|{b['r']}"
        if kr in d["accenti"]:
            out.append({"k": b["k"], "r": b["r"], "lv": b["lv"], "en": b["en"], "tokyo": tokyo.get(kr),
                        "regioni": d["accenti"][kr]["regioni"], "src": f"jawt:{d['meta']['estratto']}"})
    (ROOT / "data" / "dialetti").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "dialetti" / "accento-regionale.json").write_text(json.dumps(
        {"nota": "tokyo = schemaTonale scelto per l'app; regioni[].contorno = segmenti divisi dove cambia "
                 "l'altezza (modello ja-accent-common del Wikizionario); tipo = heiban/atamadaka/nakadaka/odaka",
         "voci": out}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"accento regionale: {len(out)} parole")


def write_supplement(n: int, bank: list[dict], acc: list[dict]) -> None:
    """Per un livello il cui vocabolario è già in Oku: solo furigana e accento, chiave "parola|lettura"."""
    furi = load_furigana()
    fg = {f"{b['k']}|{b['r']}": furi[(b["k"], b["r"])] for b in bank if (b["k"], b["r"]) in furi}
    ac = {f"{a['b']['k']}|{a['b']['r']}": a["n"] for a in acc}
    meta = {f"{a['b']['k']}|{a['b']['r']}": {"src": a.get("src", S_KJM), "raw": a["raw"], "alt": a["alt"],
                                            "scelta": a["how"], "more": morae(a["b"]["r"]),
                                            **({"verificato": a["verificato"]} if a.get("verificato") else {}),
                                            **({"wikizionario": a["wikt"]} if a.get("wikt") else {})}
            for a in acc}
    s = header(f"supplemento N{n}: furigana e accento", [JMD_ZIP, f"waller/n{n}.csv", "kanjium/accents.txt"])
    s += (f"\n// Il vocabolario N{n} è già in Oku: qui NON ci sono BANK/LETT/TONO, solo dati da agganciare alle\n"
          f"// parole esistenti con la chiave \"parola|lettura\" (lista di riferimento: Waller N{n}).\n"
          "// FURIGANA[\"parola|lettura\"] = [[testo, lettura o null], ...]  (JmdictFurigana)\n")
    s += obj_block("FURIGANA", fg, True)
    s += "\n// ACCENTO[\"parola|lettura\"] = schemaTonale (0 = piatto; n = discesa dopo la n-esima mora)\n"
    s += obj_block("ACCENTO", ac, True) + "\n" + obj_block("ACCENTO_META", meta, True)
    (OUT / f"n{n}-supplemento.js").write_text(s, encoding="utf-8")


_FURI = None


def load_furigana() -> dict:
    """(scrittura, lettura) -> [[segmento, lettura o None], ...]. JmdictFurigana, licenza di JMdict."""
    global _FURI
    if _FURI is None:
        p = SRC / "jmdictfurigana/JmdictFurigana.json.zip"
        _FURI = {}
        if p.exists():
            z = zipfile.ZipFile(p)
            for x in json.loads(z.read(z.namelist()[0]).decode("utf-8-sig")):
                _FURI[(x["text"], x["reading"])] = [[f["ruby"], f.get("rt")] for f in x["furigana"]]
    return _FURI


def write_tono(acc: list[dict]) -> int:
    groups = defaultdict(list)
    meta = {}
    for a in acc:
        b = a["b"]
        groups[b["r"]].append([b["k"], a["n"], ""])
        meta[f"{b['r']}|{b['k']}"] = {"src": a.get("src", S_KJM), "raw": a["raw"], "alt": a["alt"],
                                      "scelta": a["how"], "en": b["en"], "lv": b["lv"], "more": morae(b["r"]),
                                      **({"verificato": a["verificato"]} if a.get("verificato") else {}),
                                      **({"wikizionario": a["wikt"]} if a.get("wikt") else {})}
    order = sorted(groups, key=lambda r: (-len(groups[r]), r))
    s = header("accento tonale", ["kanjium/accents.txt", JMD_ZIP])
    s += ("\n// TONO: schemaTonale 0 = piatto, n = discesa dopo la n-esima mora; glossa italiana da scrivere.\n"
          "// Prima i gruppi di omofoni (≥2 parole), poi le parole singole.\nTONO.push(\n")
    s += ",\n".join("  " + js({"k": r, "w": groups[r]}) for r in order) + "\n);\n\n"
    s += obj_block("TONO_META", meta, True)
    (OUT / "tono.js").write_text(s, encoding="utf-8")
    return sum(1 for r in groups if len(groups[r]) > 1)


def write_tsv(path: Path, head: list[str], rows: list[list]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


# ---------------------------------------------------------------- controprova


class Controprova:
    def __init__(self):
        p = SRC / "controprova"
        self.kanji = {x["character"]: x for x in json.loads((p / "kanji.json").read_text(encoding="utf-8"))["kanji"]}
        self.rad = json.loads((p / "radicals.json").read_text(encoding="utf-8"))["kanji_to_radicals"]
        self.words = {w["id"]: w for w in json.loads((p / "words.json").read_text(encoding="utf-8"))["words"]}
        self.pitch = defaultdict(list)
        for e in json.loads((p / "pitch-accent.json").read_text(encoding="utf-8"))["entries"]:
            self.pitch[(e["word"], e["reading"])].append(e["pitch_positions"])
        self.jlpt = {}
        for e in json.loads((p / "jlpt-classifications.json").read_text(encoding="utf-8"))["classifications"]:
            self.jlpt.setdefault((e["kind"], e["text"], e["reading"]), e["level"])
            if e["kind"] == "kanji":
                self.jlpt.setdefault(("kanji", e["text"]), e["level"])


def compare(cp: Controprova, n: int, K: dict, bank: list, acc: list, disc: list) -> dict:
    res = {}
    # kanji
    ok = ko = absent = 0
    for k, m in K["META"].items():
        x = cp.kanji.get(k)
        if not x:
            absent += 1
            continue
        diffs = []
        if x.get("jlpt_waller") != f"N{n}":
            diffs.append(("livello", f"N{n}", x.get("jlpt_waller")))
        if x["stroke_count"] != m["tratti"]:
            diffs.append(("tratti", m["tratti"], x["stroke_count"]))
        if x["readings"].get("on", []) != m["on"]:
            diffs.append(("on", m["on"], x["readings"].get("on", [])))
        if x["readings"].get("kun", []) != m["kun"]:
            diffs.append(("kun", m["kun"], x["readings"].get("kun", [])))
        if x["meanings"].get("en", []) != m["en"]:
            diffs.append(("en", m["en"], x["meanings"].get("en", [])))
        if k in K["COMP"] and sorted(cp.rad.get(k, [])) != sorted(K["COMP"][k]):
            diffs.append(("componenti", K["COMP"][k], cp.rad.get(k)))
        if diffs:
            ko += 1
            for f, ours, theirs in diffs:
                disc.append({"tipo": f"kanji · {f}", "voce": k, "aggregato": js(theirs), "originale": js(ours),
                             "risoluzione": "tenuto il valore letto dal file originale"})
        else:
            ok += 1
    res["kanji"] = (ok, ko, absent)
    # vocabolario: lettura e livello
    ok = ko = absent = 0
    for b in bank:
        w = cp.words.get(b["id"])
        lvl = cp.jlpt.get(("vocab", b["k"], b["r"]))
        if not w and not lvl:
            absent += 1
            continue
        diffs = []
        if w and b["r"] not in [x["text"] for x in w["kana"]]:
            diffs.append(("lettura", b["r"], [x["text"] for x in w["kana"]]))
        if w and b["k"] != b["r"] and b["k"] not in [x["text"] for x in w["kanji"]]:
            diffs.append(("scrittura", b["k"], [x["text"] for x in w["kanji"]]))
        if lvl and lvl != f"N{n}":
            diffs.append(("livello", f"N{n}", lvl))
        if diffs:
            ko += 1
            for f, ours, theirs in diffs:
                disc.append({"tipo": f"parola · {f}", "voce": f"{b['k']} {b['r']} #{b['id']}", "aggregato": js(theirs),
                             "originale": js(ours), "risoluzione": "tenuto il valore letto dal file originale"})
        else:
            ok += 1
    res["vocab"] = (ok, ko, absent)
    # accento
    ok = ko = absent = 0
    for a in acc:
        b = a["b"]
        theirs = cp.pitch.get((b["k"], b["r"]))
        if not theirs:
            absent += 1
            continue
        if theirs[0] and theirs[0][0] == a["n"]:
            ok += 1
        else:
            ko += 1
            disc.append({"tipo": "accento", "voce": f"{b['k']} {b['r']}", "aggregato": js(theirs),
                         "originale": f"«{a['raw']}» → {a['n']} ({a['how']})",
                         "risoluzione": "tenuto il valore letto da accents.txt"})
    res["accento"] = (ok, ko, absent)
    return res


# ---------------------------------------------------------------- controlli


def oku_keys(path: Path | None) -> tuple[set, set]:
    """Chiavi di KJ e COMP_GLOSS già presenti in Oku (estrazione grezza dal sorgente HTML)."""
    if not path:
        return set(), set()
    t = path.read_text(encoding="utf-8")

    def block(name):
        m = re.search(name + r"\s*=\s*\{(.*?)\n\s*\}", t, re.S)
        return set(re.findall(r"[\"']?([^\s\"':,{}]+)[\"']?\s*:", m.group(1))) if m else set()

    return block(r"\bKJ"), block(r"\bCOMP_GLOSS")


def checks(c: Ctx, levels: dict, acc: list, oku_kj: set, oku_cg: set, comp_queue: set) -> dict:
    out = {}
    # 1 duplicati fra livelli (livelli costruiti + N5/N4 di Waller + Oku se disponibile)
    seen = defaultdict(set)
    for n, L in levels.items():
        for k in L["K"]["KJ"]:
            seen[k].add(f"N{n}")
    for k, lv in c.wk.items():
        if lv in (5, 4):
            seen[k].add(f"N{lv}")
    built = {k for L in levels.values() for k in L["K"]["KJ"]}
    out["1 kanji duplicati fra livelli"] = (
        [f"{k}: {sorted(v)}" for k, v in seen.items() if len(v) > 1]
        + [f"{k}: già in Oku" for k in sorted(built & oku_kj)])
    # 2 componenti con glossa o in coda
    comps = {p for n, L in levels.items() if n not in GIA_IN_OKU for v in L["K"]["COMP"].values() for p in v}
    out["2 componenti senza glossa né in coda"] = sorted(comps - oku_cg - comp_queue)
    # 3 letture in soli kana
    bad = []
    for n, L in levels.items():
        bad += [f"BANK {b['k']} «{b['r']}»" for b in L["bank"] if not is_kana(b["r"])]
        bad += [f"LETT {k} «{v}»" for k, v in L["lett"].items() if not is_kana(v)]
        for k, m in L["K"]["META"].items():
            bad += [f"KJ_META {k} on «{x}»" for x in m["on"] if not KUN_RE.match(x)]
            bad += [f"KJ_META {k} kun «{x}»" for x in m["kun"] if not KUN_RE.match(x)]
    bad += [f"TONO «{a['b']['r']}»" for a in acc if not is_kana(a["b"]["r"])]
    out["3 letture non in soli kana"] = bad
    # 4 src vuoti
    empty = []
    for n, L in levels.items():
        empty += [f"KJ {k}" for k in L["K"]["KJ"] if not L["K"]["META"].get(k, {}).get("src")]
        empty += [f"COMP {k}" for k in L["K"]["COMP"] if not L["K"]["COMP_SRC"].get(k)]
        empty += [f"BANK {b['k']}" for b in L["bank"] if not b.get("src")]
        empty += [f"LETT {k}" for k in L["lett"] if not L["lett_src"].get(k)]
    out["4 record con src vuoto"] = empty + [f"TONO {a['b']['k']}" for a in acc if not S_KJM]
    # 5 accento entro le more
    out["5 schemaTonale fuori da 0..more"] = [f"{a['b']['k']} {a['b']['r']} n={a['n']} more={morae(a['b']['r'])}"
                                             for a in acc if not 0 <= a["n"] <= morae(a["b"]["r"])]
    return out


# ---------------------------------------------------------------- main


def main() -> None:
    args = sys.argv[1:]
    oku = None
    if "--oku" in args:
        i = args.index("--oku")
        oku = Path(args[i + 1])
        del args[i:i + 2]
    nums = [int(a) for a in args] or [3]
    OUT.mkdir(exist_ok=True)
    c = Ctx()
    cp = Controprova()
    disc, levels, rep_all = [], {}, {}
    for n in nums:
        rep = {}
        K = build_kanji(c, n, rep)
        bank = build_vocab(c, n, rep, disc)
        bank.sort(key=lambda b: (freq_key(b["_pri"]), b["_ord"]))
        lett, lett_src, lett_conf = {}, {}, []
        for b in bank:
            if b["k"] != b["r"]:
                if b["k"] in lett and lett[b["k"]] != b["r"]:
                    lett_conf.append(f"{b['k']}: {lett[b['k']]} / {b['r']}")
                    continue
                lett[b["k"]] = b["r"]
                lett_src[b["k"]] = S_JMD
        rep["lett_conflitti"] = lett_conf
        levels[n] = {"K": K, "bank": bank, "lett": lett, "lett_src": lett_src, "rep": rep}
        write_kanji_js(n, K)
        if n in VOCAB_GIA_IN_OKU:
            continue   # vocabolario già in Oku: niente BANK/LETT né glosse da scrivere (vedi n5-supplemento.js)
        write_vocab_js(n, bank, lett, lett_src)
        # glosse da scrivere
        rif_it = load_wikt_it()
        write_tsv(ROOT / f"glosse-da-scrivere-N{n}.tsv",
                  ["parola", "lettura", "significato_en", "frequenza", "nota",
                   "rif_it_wikizionario (solo riferimento, per pagina: può mescolare significati)", "glossa_it"],
                  [[b["k"], b["r"], b["_en_long"], " ".join(b["_pri"]),
                    "di solito scritta in kana" if b["_uk"] else "", "; ".join(rif_it.get(b["k"], [])), b["m"]]
                   for b in bank])
        ks = sorted(K["META"], key=lambda k: (K["META"][k]["freq"] or 9999, k))
        write_tsv(ROOT / f"glosse-kanji-da-scrivere-N{n}.tsv",
                  ["kanji", "on", "kun", "significato_en", "frequenza_rango", "tratti", "glossa_it"],
                  [[k, "、".join(K["META"][k]["on"]), "、".join(K["META"][k]["kun"]), "; ".join(K["META"][k]["en"]),
                    K["META"][k]["freq"] or "", K["META"][k]["tratti"], glosse.kanji(G, k)] for k in ks])

    all_bank = [b for L in levels.values() for b in L["bank"]]
    write_relations(c, all_bank)
    write_kanji_words(all_bank)
    acc_rep = {}
    acc = build_accent(c, all_bank, acc_rep)
    # le scelte dell'autore sulle discordanze di accento (Scrittoio → glosse/it.json) prevalgono
    for a in acc:
        ch = G["accento"].get(f"{a['b']['k']}|{a['b']['r']}")
        if ch and isinstance(ch.get("n"), int):
            a["n"], a["how"], a["verificato"] = ch["n"], "scelta dell'autore fra Kanjium e Wikizionario", "autore"
            a.pop("wikt", None)
    write_regional_accents(all_bank, acc)
    homophone_groups = write_tono([a for a in acc if a["b"]["lv"] not in VOCAB_GIA_IN_OKU])
    for n in VOCAB_GIA_IN_OKU & set(levels):
        write_supplement(n, levels[n]["bank"], [a for a in acc if a["b"]["lv"] == n])

    # coda componenti (cumulativa sui livelli costruiti)
    use = defaultdict(list)
    for n, L in levels.items():
        if n in GIA_IN_OKU:   # componenti di N5/N4: già glossati in Oku
            continue
        for k, v in L["K"]["COMP"].items():
            for p in v:
                use[p].append(k)
    low_comp = {p for k, lv in c.wk.items() if lv in (4, 5) for p in c.krad.get(k, [])}
    rad = load_kanjialive_radicals()
    rows = []
    for p in sorted(use, key=lambda p: (-len(use[p]), p)):
        st = c.stand.get(p)
        en = "" if st else "; ".join(c.kd2.get(p, {}).get("en", []))
        nota = f"in KRADFILE «{p}» sta per {st} (U+{ord(st):04X})" if st else ""
        ka = next((rad[x] for x in (st, p, unicodedata.normalize("NFKC", st or p)) if x and x in rad), None)
        rows.append([p, st or "", nota, en, ka["nome"] if ka else "", ka["en"] if ka else "",
                     ka["posizione"] if ka else "", len(use[p]), "".join(use[p][:8]),
                     "sì" if p in low_comp else "", ""])
    write_tsv(OUT / "comp-glosse-da-scrivere.tsv",
              ["componente", "forma_unicode", "nota", "significato_en_kd2", "nome_radicale_ja (kanjialive)",
               "significato_en (kanjialive)", "posizione (kanjialive)", "n_kanji", "esempi",
               "usato_anche_in_N5_N4", "glossa_it"], rows)
    comp_queue = set(use)

    oku_kj, oku_cg = oku_keys(oku)
    chk = checks(c, levels, acc, oku_kj, oku_cg, comp_queue)
    cmp = {}
    for n, L in levels.items():
        accn = [a for a in acc if a["b"]["lv"] == n]
        cmp[n] = compare(cp, n, L["K"], L["bank"], accn, disc)

    for x in acc_rep.get("accento_discordi", []):
        voce, _, resto = x.partition(": ")
        kj, _, wt_ = resto.partition(", Wikizionario ")
        disc.append({"tipo": "accento · Kanjium ↔ Wikizionario", "voce": voce, "aggregato": f"Wikizionario {wt_}",
                     "originale": kj, "risoluzione": "da decidere in revisione (tenuto Kanjium)"})
    write_reports(levels, acc_rep, homophone_groups, chk, cmp, disc, oku)


def write_reports(levels, acc_rep, hg, chk, cmp, disc, oku) -> None:
    today = date.today().isoformat()
    L = []
    L.append(f"# RAPPORTO — conversione dati Oku\n\nGenerato da `scripts/build.py` il {today}. "
             "Rilanciare lo script per rigenerarlo.\n")
    L.append("Fonti (data del contenuto): " + " · ".join([S_KD2, S_KRAD, S_JMD, S_KJM, S_WK, S_WV, S_JMDX]) + "\n")
    if not oku:
        L.append("> Oku (il file HTML) non è stato fornito: i controlli 1 e 2 sono fatti contro le liste "
                 "Waller N5/N4, non contro i dati reali dell'app. Rilanciare con `--oku <file>`.\n")
    for n, Lv in levels.items():
        r = Lv["rep"]
        kj, vb, ac = cmp[n]["kanji"], cmp[n]["vocab"], cmp[n]["accento"]
        L.append(f"\n## N{n}\n")
        L.append("| | voci | coincidono con la controprova | divergono | assenti nella controprova |\n|---|---|---|---|---|")
        L.append(f"| kanji (KJ + COMP) | {len(Lv['K']['KJ'])} | {kj[0]} | {kj[1]} | {kj[2]} |")
        L.append(f"| vocabolario (BANK) | {len(Lv['bank'])} | {vb[0]} | {vb[1]} | {vb[2]} |")
        L.append(f"| accento (TONO) | {ac[0] + ac[1] + ac[2]} | {ac[0]} | {ac[1]} | {ac[2]} |\n")
        L.append(f"- Kanji assegnati a N{n} da Waller: {r['kanji_waller']}; assenti in KANJIDIC2: "
                 f"{r['kanji_assenti_kd2'] or 'nessuno'}; senza scomposizione KRADFILE: {r['kanji_senza_krad'] or 'nessuno'}.")
        L.append(f"- Vecchio livello JLPT (KANJIDIC2) dei kanji N{n}: "
                 + ", ".join(f"{k if k else 'nessuno'}: {v}" for k, v in sorted(r["jlpt_old"].items(), key=lambda x: (x[0] is None, x[0]))) + ".")
        L.append(f"- Righe Waller N{n}: {r['vocab_waller']}; già presenti in un livello inferiore (escluse): "
                 f"{len(r['vocab_gia_in_livelli_inferiori'])}; duplicate: {r['vocab_duplicati_interni']}; "
                 f"non risolte in JMdict (escluse, non inventate): {len(r['vocab_mancanti'])}.")
        for x in r["vocab_mancanti"]:
            L.append(f"  - {x}")
        if r["vocab_gia_in_livelli_inferiori"]:
            L.append(f"  - già in livelli inferiori: {' '.join(r['vocab_gia_in_livelli_inferiori'])}")
        L.append(f"- LETT: {len(Lv['lett'])} voci; scritture con due letture (tenuta la più frequente): "
                 f"{', '.join(r['lett_conflitti']) or 'nessuna'}.")
        L.append(f"- Glosse da scrivere: `glosse-da-scrivere-N{n}.tsv` ({len(Lv['bank'])} parole), "
                 f"`glosse-kanji-da-scrivere-N{n}.tsv` ({len(Lv['K']['KJ'])} kanji).")
    L.append("\n## Accento (tono.js, cumulativo)\n")
    L.append(f"- Parole con accento: {acc_rep['accento_trovati']} (di cui {acc_rep['accento_da_wikizionario']} dal "
             f"Wikizionario perché assenti in Kanjium); ancora senza accento: {acc_rep['accento_assenti']}; "
             f"gruppi di omofoni con ≥2 parole: {hg}.")
    nd = len(acc_rep["accento_discordi"])
    nv = acc_rep.get("accento_varianti", 0)
    tot2 = acc_rep["accento_concordi"] + nv + nd
    if tot2:
        L.append(f"- **Verifica su due fonti indipendenti** (Kanjium e Wikizionario): {tot2} parole presenti in "
                 f"entrambe; concordano {acc_rep['accento_concordi']} ({100 * acc_rep['accento_concordi'] / tot2:.1f}%); "
                 f"in {nv} il Wikizionario conferma un'altra delle varianti date da Kanjium; divergono davvero {nd} "
                 f"({100 * nd / tot2:.1f}%). Le divergenze sono in `discrepanze.md` (sezione «accento · Kanjium ↔ "
                 "Wikizionario»): non si sceglie in automatico, restano con il valore di Kanjium e il campo "
                 "`wikizionario` nei TONO_META, da decidere in revisione.")
    L.append("- Come è stato scelto il numero: " + ", ".join(f"{k}: {v}" for k, v in acc_rep["accento_scelta"].items()) + ".")
    L.append(f"- Righe Kanjium multiple per la stessa parola (usata la prima): {acc_rep['accento_righe_multiple']}.")
    L.append(f"- Accento per categoria grammaticale non risolvibile (escluse): {len(acc_rep['accento_non_risolti'])}")
    for x in acc_rep["accento_non_risolti"]:
        L.append(f"  - {x}")
    L.append("\n## Controlli automatici\n")
    for name, bad in chk.items():
        L.append(f"- **{name}**: {'OK' if not bad else f'{len(bad)} casi'}")
        for x in bad[:30]:
            L.append(f"  - {x}")
    L.append("- **6 confronto con la controprova**: vedi le tabelle per livello e `discrepanze.md`.\n")
    L.append("\n## Cosa significa «verificato su due fonti»\n")
    L.append("La controprova (jkindrix/japanese-language-data) legge **le stesse fonti** per altra strada: "
             "KANJIDIC2 e JMdict tramite jmdict-simplified, KRADFILE, Kanjium, Waller. Una coincidenza quindi "
             "conferma che **la conversione** è corretta (parsing, codifiche, join per ID), non che il dato "
             "sia vero. Livelli e accento hanno di fatto una sola origine: nessuna fonte indipendente li conferma.")
    (ROOT / "RAPPORTO.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    D = [f"# Discrepanze con la controprova\n\nGenerato da `scripts/build.py` il {today}. Ogni divergenza è "
         "risolta tornando al file originale (KANJIDIC2, KRADFILE, JMdict, accents.txt), mai dando ragione "
         "all'aggregato. Le note sulle cause sono in fondo.\n"]
    by = defaultdict(list)
    for x in disc:
        by[x["tipo"]].append(x)
    for t in sorted(by):
        D.append(f"\n## {t} ({len(by[t])})\n\n| voce | controprova | file originale | risoluzione |\n|---|---|---|---|")
        for x in by[t]:
            D.append(f"| {x['voce']} | {x['aggregato']} | {x['originale']} | {x['risoluzione']} |")
    notes = ROOT / "scripts" / "discrepanze-note.md"
    if notes.exists():
        D.append("\n" + notes.read_text(encoding="utf-8"))
    (ROOT / "discrepanze.md").write_text("\n".join(D) + "\n", encoding="utf-8")
    print((ROOT / "RAPPORTO.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
