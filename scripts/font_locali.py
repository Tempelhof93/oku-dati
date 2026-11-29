"""Scarica i font dell'app (Google Fonts, licenza SIL Open Font License) per servirli dal sito stesso.

Uso:  python -I -X utf8 scripts/font_locali.py

Perché: un sito pubblico che carica i font da fonts.googleapis.com comunica a Google l'indirizzo IP di ogni
visitatore; in Europa è considerato un trattamento di dati personali senza consenso. Ospitandoli sul sito, nessuna
richiesta esce verso terzi. L'artifact di claude.ai invece resta su Google Fonts (è l'unica fonte di fogli di stile
che l'artifact consente).

Scrive app/font/*.woff2 e app/font/font.css (stesse famiglie, pesi e sottoinsiemi unicode del CSS di Google).
"""
from __future__ import annotations

import hashlib
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app" / "font"
CSS_URL = ("https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;500;700"
           "&family=Shippori+Mincho:wght@500;600&display=swap")
# Google sceglie il formato dallo User-Agent: questo è quello di un browser moderno (nessun dato personale)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        return r.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    css = get(CSS_URL).decode("utf-8")
    urls = sorted(set(re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css)))
    print(f"file di font: {len(urls)}")
    for i, u in enumerate(urls, 1):
        name = hashlib.sha1(u.encode()).hexdigest()[:16] + ".woff2"
        dest = OUT / name
        if not dest.exists():
            dest.write_bytes(get(u))
        css = css.replace(u, name)
        if i % 100 == 0:
            print(f"  {i}/{len(urls)}")
    head = ("/* Font dell'app, ospitati sul sito. Zen Kaku Gothic New e Shippori Mincho: SIL Open Font License 1.1\n"
            "   (https://openfontlicense.org). Scaricati da Google Fonts con scripts/font_locali.py. */\n")
    (OUT / "font.css").write_text(head + css, encoding="utf-8")
    peso = sum(f.stat().st_size for f in OUT.glob("*.woff2")) / 2**20
    print(f"font.css scritto · {len(list(OUT.glob('*.woff2')))} file · {peso:.1f} MB")


if __name__ == "__main__":
    main()
