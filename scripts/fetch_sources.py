"""Scarica le fonti di Oku in sources/ (una volta sola) e scrive sources/MANIFEST.json.

Uso:
    python -I -X utf8 scripts/fetch_sources.py            # scarica solo ciò che manca
    python -I -X utf8 scripts/fetch_sources.py --refresh  # riscarica tutto

Per aggiornare una fonte GitHub: cambiare qui il commit fissato (sha) e la sua data,
poi lanciare con --refresh. Il manifesto registra url, sha256 e data di ogni file:
è la catena di provenienza che i campi `src` dei record richiamano.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"

GH = "https://raw.githubusercontent.com"

# Commit fissati (pin). Data = data del commit, usata nei campi src.
KANJIUM = ("685d4d723d6d20bf9beb169103aeac188eb067ad", "2024-06-16")
WALLER_VOCAB = ("b062d4e38c4bdd0950ae1d4ec55f04b176182e03", "2025-08-26")
WALLER_KANJI = ("00fd7079c3890f430759536f91aa5e854ec0ca4f", "2026-02-27")
CONTROPROVA = ("04014e06019fc9d4af76e6dbb64ec709fe863c4d", "2026-04-14")
JMDICT_SIMPLIFIED_TAG = "3.6.2+20261109214828"
KANJIVG_TAG = "r20260714"
JMDICTFURIGANA_TAG = "2.3.1+2026-10-25"
KANJIALIVE = "master"
TATOEBA = "https://downloads.tatoeba.org/exports/per_language"
NINJAL = [("hogendanwa_siryo", f"S0010_{i:02d}") for i in range(1, 11)] +          [("hogenrokuon_siryo", f"D0010_{i:02d}") for i in (1, 2, 3, 4, 5, 8, 11)]

FILES = [
    # (percorso locale, url, ruolo)
    ("edrdg/kanjidic2.xml.gz", "http://ftp.edrdg.org/pub/Nihongo/kanjidic2.xml.gz", "verita"),
    ("edrdg/kradzip.zip", "http://ftp.edrdg.org/pub/Nihongo/kradzip.zip", "verita"),
    ("edrdg/JMdict_e.gz", "http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz", "solo-frequenza"),
    (f"jmdict-simplified/jmdict-eng-{JMDICT_SIMPLIFIED_TAG}.json.zip",
     "https://github.com/scriptin/jmdict-simplified/releases/download/"
     f"{JMDICT_SIMPLIFIED_TAG.replace('+', '%2B')}/jmdict-eng-{JMDICT_SIMPLIFIED_TAG}.json.zip", "vocabolario"),
    ("kanjium/accents.txt", f"{GH}/mifunetoshiro/kanjium/{KANJIUM[0]}/data/source_files/raw/accents.txt", "accento"),
    *[(f"waller/n{n}.csv", f"{GH}/stephenmk/yomitan-jlpt-vocab/{WALLER_VOCAB[0]}/original_data/n{n}.csv", "livelli")
      for n in (5, 4, 3, 2, 1)],
    ("waller/kanji-data.json", f"{GH}/davidluzgouveia/kanji-data/{WALLER_KANJI[0]}/kanji.json", "livelli"),
    *[(f"controprova/{Path(p).name}", f"{GH}/jkindrix/japanese-language-data/{CONTROPROVA[0]}/{p}", "controprova")
      for p in ("data/core/kanji.json", "data/core/words.json", "data/core/radicals.json",
                "data/enrichment/pitch-accent.json", "data/enrichment/jlpt-classifications.json")],
    # --- contenuti (vedi CATALOGO-FONTI.md)
    *[(f"tatoeba/{Path(f).name}", f"{TATOEBA}/{f}", "frasi")
      for f in ("jpn/jpn_sentences_detailed.tsv.bz2", "ita/ita_sentences_detailed.tsv.bz2",
                "eng/eng_sentences_detailed.tsv.bz2", "jpn/jpn-ita_links.tsv.bz2",
                "jpn/jpn-eng_links.tsv.bz2", "jpn/jpn_transcriptions.tsv.bz2")],
    (f"kanjivg/kanjivg-{KANJIVG_TAG[1:]}.xml.gz",
     f"https://github.com/KanjiVG/kanjivg/releases/download/{KANJIVG_TAG}/kanjivg-{KANJIVG_TAG[1:]}.xml.gz", "tratti"),
    ("jmdictfurigana/JmdictFurigana.json.zip",
     f"https://github.com/Doublevil/JmdictFurigana/releases/download/{JMDICTFURIGANA_TAG.replace('+', '%2B')}/JmdictFurigana.json.zip",
     "furigana"),
    *[(f"kanjialive/{f}", f"{GH}/kanjialive/kanji-data-media/{KANJIALIVE}/language-data/{f}", "radicali")
      for f in ("japanese-radicals.csv", "ka_data.csv", "README.md")],
    *[(f"ninjal/{z}.zip", f"https://mmsrv.ninjal.ac.jp/{page}/data/{z}.zip", "dialetti") for page, z in NINJAL],
]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "oku-data-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=600) as r, dest.open("wb") as f:
        lm = r.headers.get("Last-Modified")
        while b := r.read(1 << 20):
            f.write(b)
    if lm:  # data del server, usata come data della fonte quando il file non ne contiene una
        import email.utils
        import os
        t = email.utils.parsedate_to_datetime(lm).timestamp()
        os.utime(dest, (t, t))


def data_date(rel: str, p: Path) -> str:
    """Data del contenuto, letta dentro il file quando possibile."""
    if rel.endswith("kanjidic2.xml.gz"):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            for line in f:
                m = re.search(r"<date_of_creation>(.+?)</date_of_creation>", line)
                if m:
                    return m.group(1)
    if rel.endswith("JMdict_e.gz"):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            for line in f:
                m = re.search(r"JMdict created: (\S+)", line)
                if m:
                    return m.group(1)
    if rel.endswith("kradzip.zip"):
        y, mo, d, *_ = zipfile.ZipFile(p).getinfo("kradfile").date_time
        return f"{y:04d}-{mo:02d}-{d:02d}"
    if "jmdict-simplified" in rel:
        z = zipfile.ZipFile(p)
        with z.open(z.namelist()[0]) as f:
            m = re.search(rb'"dictDate"\s*:\s*"([^"]+)"', f.read(4000))
        return m.group(1).decode()
    if rel.startswith("kanjium/"):
        return KANJIUM[1]
    if rel.startswith("waller/n"):
        return WALLER_VOCAB[1]
    if rel.startswith("waller/kanji"):
        return WALLER_KANJI[1]
    if rel.startswith("controprova/"):
        return CONTROPROVA[1]
    if rel.startswith("kanjivg/"):
        return f"{KANJIVG_TAG[1:5]}-{KANJIVG_TAG[5:7]}-{KANJIVG_TAG[7:9]}"
    if rel.startswith("jmdictfurigana/"):
        return JMDICTFURIGANA_TAG.split("+")[1]
    # tatoeba, ninjal, kanjialive: data del file (Last-Modified del server, o del download)
    return datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).date().isoformat()


def main() -> None:
    refresh = "--refresh" in sys.argv
    manifest = {"generato": datetime.now(timezone.utc).isoformat(timespec="seconds"), "file": {}}
    for rel, url, ruolo in FILES:
        p = SRC / rel
        if refresh or not p.exists():
            print("scarico", rel)
            download(url, p)
        manifest["file"][rel] = {
            "url": url, "ruolo": ruolo, "byte": p.stat().st_size,
            "sha256": sha256(p), "data": data_date(rel, p),
        }
    manifest["commit"] = {"kanjium": KANJIUM, "waller_vocab": WALLER_VOCAB,
                          "waller_kanji": WALLER_KANJI, "controprova": CONTROPROVA}
    (SRC / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for rel, m in manifest["file"].items():
        print(f"{m['data']}  {rel}")


if __name__ == "__main__":
    main()
