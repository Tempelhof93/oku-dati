"""Le glosse italiane scritte da Giorgio: l'archivio permanente e la sua importazione dall'app.

Uso:
    python -I -X utf8 scripts/glosse.py                 # importa dal Gist dei progressi (serve gh collegato)
    python -I -X utf8 scripts/glosse.py --file f.json   # importa da un file esportato dall'app
    python -I -X utf8 scripts/glosse.py --stato         # solo i conteggi

L'archivio è glosse/it.json e NON viene mai rigenerato dagli script: build.py, estensione.py e app_dati.py lo
leggono per riempire i campi italiani (m del vocabolario, glossa dei kanji, colonna glossa_it dei TSV).
Contenuto (ogni voce porta l'istante t in millisecondi: all'importazione vince la più recente):
    parole     {"parola|lettura": {"m": glossa, "t": …}}
    kanji      {"kanji": {"m": glossa, "t": …}}
    revisione  {"id della riga del campione": {"esito": ok|errore|dubbio, "nota": …, "t": …}}
    accento    {"parola|lettura": {"n": schemaTonale scelto, "t": …}}
    grammatica {"schema|livello": {"m": spiegazione, "t": …}}
Nell'app le stesse cose stanno in ST.d().sc = {p, k, rv, ac, g} (lo Scrittoio), sincronizzate nel Gist.
Le glosse sono opera dell'autore: © Giorgio Berti, tutti i diritti riservati (vedi COPYRIGHT.md).
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "glosse" / "it.json"
GH = Path("C:/tools/gh/bin/gh.exe")
FILE = "oku-progressi.json"
SEZ = {"p": "parole", "k": "kanji", "rv": "revisione", "ac": "accento", "g": "grammatica"}


def load() -> dict:
    """L'archivio (vuoto se non esiste ancora)."""
    d = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    for s in SEZ.values():
        d.setdefault(s, {})
    return d


def parola(G: dict, k: str, r: str) -> str:
    return (G["parole"].get(f"{k}|{r}") or {}).get("m", "")


def kanji(G: dict, k: str) -> str:
    return (G["kanji"].get(k) or {}).get("m", "")


def grammatica(G: dict, key: str) -> str:
    return (G["grammatica"].get(key) or {}).get("m", "")


def merge(G: dict, sc: dict) -> dict:
    """Unisce lo Scrittoio dell'app (sc) nell'archivio: per ogni voce vince la più recente."""
    n = {}
    for short, sez in SEZ.items():
        n[sez] = 0
        for key, v in (sc.get(short) or {}).items():
            if not isinstance(v, dict):
                continue
            old = G[sez].get(key)
            if old is None or (v.get("t") or 0) > (old.get("t") or 0):
                if sez in ("parole", "kanji", "grammatica") and not (v.get("m") or "").strip():
                    if old is not None:      # glossa cancellata nell'app: si toglie anche qui
                        del G[sez][key]
                        n[sez] += 1
                    continue
                G[sez][key] = {kk: vv for kk, vv in v.items()}
                n[sez] += 1
    return n


def from_gist() -> dict | None:
    if not GH.exists():
        print("gh non trovato: salto l'importazione dal Gist")
        return None
    r = subprocess.run([str(GH), "api", "/gists?per_page=100"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(f"gh: {r.stderr.strip()[:200]}")
        return None
    g = next((x for x in json.loads(r.stdout) if FILE in (x.get("files") or {})), None)
    if not g:
        print("nessun Gist dei progressi di Oku")
        return None
    r = subprocess.run([str(GH), "api", f"/gists/{g['id']}"], capture_output=True, text=True, encoding="utf-8")
    f = json.loads(r.stdout)["files"][FILE]
    txt = f["content"]
    if f.get("truncated"):
        txt = subprocess.run([str(GH), "api", f["raw_url"]], capture_output=True, text=True, encoding="utf-8").stdout
    return json.loads(txt)


def stato(G: dict) -> str:
    return ", ".join(f"{s} {len(G[s])}" for s in SEZ.values())


def main():
    G = load()
    if "--stato" in sys.argv:
        print(stato(G))
        return
    if "--file" in sys.argv:
        o = json.loads(Path(sys.argv[sys.argv.index("--file") + 1]).read_text(encoding="utf-8"))
    else:
        o = from_gist()
    if o is None:
        return
    data = o.get("data", o)
    n = merge(G, data.get("sc") or {})
    if STORE.exists() and not any(n.values()):     # niente di nuovo: il file non si tocca
        print(f"nessuna glossa nuova · archivio: {stato(G)}")
        return
    G["aggiornato"] = datetime.now().isoformat(timespec="seconds")
    STORE.parent.mkdir(exist_ok=True)
    STORE.write_text(json.dumps(G, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"glosse importate: {n} · archivio: {stato(G)}")


if __name__ == "__main__":
    main()
