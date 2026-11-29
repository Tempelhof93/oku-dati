"""Le 47 prefetture come snodo: dati di base e collegamenti a dialetti, cucina, feste, storia, canzoni.

Uso:  python -I -X utf8 scripts/prefetture.py     (dopo temi.py, ninjal.py, canzoni.py)

Fonti:
  Wikipedia giapponese  categoria 「日本の都道府県」: lettura e prima frase (CC BY-SA 4.0)
  Wikidata (CC0)        capoluogo (P36), regione (P361), popolazione (P1082), superficie (P2046), ISO (P300)
Collegamenti (calcolati, nessuna fonte nuova):
  - voci di tutti i temi il cui testo o le cui categorie nominano la prefettura (nome completo: 青森県, 北海道…)
    o il suo capoluogo;
  - registrazioni dialettali NINJAL della prefettura;
  - canzoni (民謡…) di Wikisource classificate sotto la prefettura.
Scrive data/geografia/prefetture.json e data/geografia/_RIEPILOGO.md.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki  # noqa: E402
from temi import load_jmd, load_levels, wp_items  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
OUT = D / "geografia"
TODAY = date.today().isoformat()
S_WD = f"wd:{TODAY}"
MAX_LINK = 30


def claims(qids: list[str]) -> dict:
    out = {}
    for i in range(0, len(qids), 50):
        r = wiki.api_wd(action="wbgetentities", ids="|".join(qids[i:i + 50]), props="claims|labels",
                        languages="ja|en|it")
        out.update(r.get("entities", {}))
    return out


def val(e: dict, p: str):
    """Valore del claim più recente (o preferito) della proprietà p."""
    cs = e.get("claims", {}).get(p, [])
    if not cs:
        return None
    pref = [c for c in cs if c.get("rank") == "preferred"] or cs
    best = None
    for c in pref:
        dv = c["mainsnak"].get("datavalue", {}).get("value")
        if dv is None:
            continue
        when = ""
        for q in c.get("qualifiers", {}).get("P585", []):   # data della misura (popolazione)
            when = q.get("datavalue", {}).get("value", {}).get("time", "")
        if best is None or when > best[0]:
            best = (when, dv)
    return best[1] if best else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    _, by_form = load_jmd()
    kanji_lv, vocab_lv = load_levels()
    items = [x for x in wp_items([("日本の都道府県", 0)], by_form, kanji_lv, vocab_lv)
             if re.search(r"(都|道|府|県)$", x["ja"])]
    ents = claims([x["qid"] for x in items if x["qid"]])
    ref_ids = set()
    for e in ents.values():
        for p in ("P36", "P361"):
            v = val(e, p)
            if isinstance(v, dict) and v.get("id"):
                ref_ids.add(v["id"])
    refs = claims(sorted(ref_ids))
    lab = lambda q: refs.get(q, {}).get("labels", {}).get("ja", {}).get("value")  # noqa: E731

    prefs = []
    for x in items:
        e = ents.get(x["qid"] or "", {})
        cap, reg = val(e, "P36"), val(e, "P361")
        pop, area = val(e, "P1082"), val(e, "P2046")
        prefs.append({**{k: x[k] for k in ("ja", "kana", "kana_src", "en", "it_rif", "qid", "wp", "itwiki", "testo_ja",
                                           "kanji", "lv_lettura")},
                      "capoluogo": lab(cap["id"]) if isinstance(cap, dict) else None,
                      "regione": lab(reg["id"]) if isinstance(reg, dict) else None,
                      "popolazione": int(float(pop["amount"])) if isinstance(pop, dict) else None,
                      "superficie_km2": round(float(area["amount"]), 1) if isinstance(area, dict) else None,
                      "iso": val(e, "P300"), "src": x["src"]})

    # collegamenti dai temi: nome completo della prefettura o del capoluogo nel testo o nelle categorie
    def names(p):
        ns = [p["ja"]]
        if p["capoluogo"] and len(p["capoluogo"]) >= 2 and p["capoluogo"] not in ("新宿区",):
            ns.append(p["capoluogo"])
        return ns

    pat = {p["ja"]: re.compile("|".join(map(re.escape, names(p)))) for p in prefs}
    links = defaultdict(lambda: defaultdict(list))
    for f in sorted((D / "temi").glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for x in d["voci_wikipedia"]:
            hay = (x.get("testo_ja") or "") + " " + " ".join(x.get("categorie", []))
            for pj, rx in pat.items():
                if x["ja"] != pj and rx.search(hay) and len(links[pj][d["tema"]]) < MAX_LINK:
                    links[pj][d["tema"]].append({"ja": x["ja"], "kana": x.get("kana"), "lv_lettura": x["lv_lettura"]})
    # dialetti NINJAL: il nome della registrazione contiene il nome breve della prefettura (山形, 鹿児島…)
    nj = json.loads((D / "dialetti" / "ninjal.json").read_text(encoding="utf-8")) if (D / "dialetti" / "ninjal.json").exists() else []
    stem = {p["ja"]: (p["ja"] if p["ja"] == "北海道" else p["ja"][:-1]) for p in prefs}
    for r in nj:
        for pj, s in stem.items():
            if s in r["regione"] and not (s == "京都" and "東京" in r["regione"]):
                links[pj]["registrazioni_dialettali"].append({"titolo": r["titolo"], "regione": r["regione"],
                                                              "volume": r["volume"], "src": r["src"]})
    # canzoni di Wikisource classificate sotto la prefettura (ソーラン節 → 北海道)
    cz = D / "canzoni" / "canzoni.json"
    for x in (json.loads(cz.read_text(encoding="utf-8")) if cz.exists() else []):
        for pj, s in stem.items():
            if any(c in (pj, s) or c.startswith(pj) for c in x.get("categorie", [])):
                links[pj]["canzoni"].append({"titolo": x["titolo"], "id": x["id"], "tipo": x["tipo"]})
    # regione: la categoria della prefettura è sottocategoria della categoria della regione (Wikidata P361 è
    # incompleto); 北海道 è insieme prefettura e regione
    regioni = ["北海道地方", "東北地方", "関東地方", "中部地方", "近畿地方", "中国地方", "四国地方", "九州地方"]
    sub = {}
    for rg in regioni[1:]:
        for r in wiki.api_all("ja", "cmcontinue", action="query", list="categorymembers", cmtitle=f"Category:{rg}",
                              cmtype="subcat", cmlimit="500"):
            for m in r["query"]["categorymembers"]:
                sub.setdefault(m["title"].split(":", 1)[1], rg)
    for p in prefs:
        rg = "北海道地方" if p["ja"] == "北海道" else sub.get(p["ja"])
        if rg:
            p["regione_src"] = f"jawp:{TODAY} (categoria)"
            if p["regione"] and p["regione"] != rg:
                p["regione_wikidata"] = p["regione"]
            p["regione"] = rg
        p["collegamenti"] = {k: v for k, v in links[p["ja"]].items()}
    prefs.sort(key=lambda p: p["iso"] or p["ja"])
    (OUT / "prefetture.json").write_text(json.dumps(
        {"nota": "collegamenti = voci dei temi che nominano la prefettura o il capoluogo (max 30 per tema), "
                 "registrazioni NINJAL, canzoni. it_rif = etichetta italiana di Wikidata, solo riferimento.",
         "generato": TODAY, "prefetture": prefs}, ensure_ascii=False, indent=1), encoding="utf-8")
    L = [f"# Prefetture — riepilogo\n\nGenerato da `scripts/prefetture.py` il {TODAY}. Prefetture: **{len(prefs)}** "
         f"(con lettura {sum(1 for p in prefs if p['kana'])}, capoluogo {sum(1 for p in prefs if p['capoluogo'])}, "
         f"regione {sum(1 for p in prefs if p['regione'])}).\n",
         "| ISO | prefettura | lettura | capoluogo | regione | collegamenti (per tema) |", "|---|---|---|---|---|---|"]
    for p in prefs:
        c = p["collegamenti"]
        L.append(f"| {p['iso'] or ''} | {p['ja']} | {p['kana'] or '—'} | {p['capoluogo'] or '—'} | {p['regione'] or '—'} | "
                 + ", ".join(f"{k} {len(v)}" for k, v in sorted(c.items(), key=lambda kv: -len(kv[1]))) + " |")
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:6]))


if __name__ == "__main__":
    main()
