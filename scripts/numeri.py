"""Tutte le cifre del progetto in un file: NUMERI.md (per «fare il punto»).

Uso:  python -I -X utf8 scripts/numeri.py
Legge solo i file già prodotti (data/, sources/, i rapporti). Non scarica nulla.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copertura import js_object, words_by_level  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def size(p: Path) -> float:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 2**20 if p.exists() else 0.0


def tsv_rows(p: Path) -> int:
    return max(0, sum(1 for _ in p.open(encoding="utf-8")) - 1) if p.exists() else 0


def main():
    L = [f"# Oku — tutti i numeri\n\nGenerato da `scripts/numeri.py` il {date.today().isoformat()}. "
         "Dettagli: `RAPPORTO.md`, `COPERTURA.md`, `CONTENUTI.md`, `CATALOGO-FONTI.md`, `LICENZE.md`.\n"]

    # 1. livelli
    W = words_by_level()
    L.append("## 1. Livelli JLPT\n")
    L.append("| livello | kanji | parole | in Oku già prima | prodotto qui |")
    L.append("|---|---|---|---|---|")
    meta = {n: js_object(D / f"n{n}.js", "KJ_META") for n in (5, 4, 3, 2, 1)}
    note = {5: ("kanji, parole, glosse", "furigana + accento (supplemento)"),
            4: ("kanji, scomposizioni", "letture dei kanji, parole, furigana, accento"),
            3: ("—", "tutto"), 2: ("—", "tutto"), 1: ("—", "tutto")}
    for n in (5, 4, 3, 2, 1):
        L.append(f"| N{n} | {len(meta[n])} | {len(W[n])} | {note[n][0]} | {note[n][1]} |")
    L.append(f"| **totale** | {sum(len(m) for m in meta.values())} | {sum(len(w) for w in W.values())} | | |\n")
    from vocabolario import EST_LIVELLI, estensione
    E = Counter(n for _, _, n in estensione())
    if E:
        L.append("**Estensione** (parole frequenti di JMdict fuori dalle liste Waller, livello stimato dal kanji più "
                 "difficile, separate da BANK in `data/estensione/`): " +
                 ", ".join(f"{'N' + str(n) if n else 'oltre N1'} {E[n]}" for n in EST_LIVELLI) +
                 f" · totale **{sum(E.values())}** · vocabolario complessivo "
                 f"**{sum(len(w) for w in W.values()) + sum(E.values())}** parole.\n")
    fl = ROOT / "data" / "estensione" / "kanji-fuori-liste.tsv"
    if fl.exists():
        L.append(f"Kanji usati nelle parole Waller ma assenti dalle liste Waller dei kanji, ora in KJ_EST (livello stimato, separati da KJ): "
                 f"{tsv_rows(fl)} (`data/estensione/kanji-fuori-liste.tsv`).\n")

    # 2. copertura
    cop = ROOT / "COPERTURA.md"
    if cop.exists():
        L.append("## 2. Copertura del vocabolario\n")
        L += [l for l in cop.read_text(encoding="utf-8").splitlines() if l.startswith("|") or l.startswith("¹")]
        L.append("")

    # 3. verifiche
    L.append("## 3. Verifiche\n")
    rap = (ROOT / "RAPPORTO.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^- \*\*(\d .*?)\*\*: (.*)$", rap, re.M):
        L.append(f"- Controllo {m.group(1)}: {m.group(2)}")
    for m in re.finditer(r"^## N(\d)\n\n\|.*?\n\|.*?\n(\|.*?\n)(\|.*?\n)(\|.*?\n)", rap, re.M | re.S):
        rows = [r.strip("|\n").split("|") for r in m.groups()[1:]]
        L.append(f"- N{m.group(1)} contro la controprova: " + "; ".join(
            f"{r[0].strip()} {r[2].strip()}/{r[1].strip()} uguali" for r in rows))
    acc = re.search(r"\*\*Verifica su due fonti indipendenti\*\*[^:]*: (.*?)\. Le divergenze", rap)
    if acc:
        L.append(f"- Accento, Kanjium contro Wikizionario: {acc.group(1)}")
    kvg = (D / "tratti" / "_CONTROLLI.md")
    if kvg.exists():
        m = re.search(r"diverso da KANJIDIC2\*\* \(due fonti indipendenti\): (\d+)", kvg.read_text(encoding="utf-8"))
        L.append(f"- Numero di tratti, KanjiVG contro KANJIDIC2: {m.group(1) if m else '?'} differenze su 2.211 kanji")
    disc = (ROOT / "discrepanze.md").read_text(encoding="utf-8")
    L.append("- Discrepanze documentate: " + ", ".join(
        f"{t} {n}" for t, n in re.findall(r"^## (.+?) \((\d+)\)$", disc, re.M)) + "\n")

    # 4. contenuti
    con = ROOT / "CONTENUTI.md"
    if con.exists():
        L.append("## 4. Contenuti (leggibili per livello, cumulativo)\n")
        L += [l for l in con.read_text(encoding="utf-8").splitlines() if l.startswith("|")]
        L.append("")

    # 5. altri dati collegati
    L.append("## 5. Dati di collegamento\n")
    ex = load(D / "frasi" / "esempi-per-parola.json") or {}
    ext = load(D / "frasi" / "esempi-temi.json") or {}
    rel = js_object(D / "relazioni.js", "RELAZIONI")
    kp = js_object(D / "kanji-parole.js", "KANJI_PAROLE")
    gr = load(D / "grammatica" / "punti.json") or []
    ra = (load(D / "dialetti" / "accento-regionale.json") or {}).get("voci", [])
    tratti = sum(len(load(D / "tratti" / f"n{n}.json") or {}) for n in (5, 4, 3, 2, 1))
    nict_ex = sum(1 for v in ex.values() if v and str(v[0]["id"]).startswith("nict"))
    L += [f"- Parole con frasi d'esempio: {len(ex)} (di cui {nict_ex} dal corpus NICT); voci dei temi con esempi: {len(ext)}",
          f"- Parole con correlate/contrari: {len(rel)} (contrari: {sum(1 for v in rel.values() if 'contrari' in v)})",
          f"- Indice kanji → parole: {len(kp)} kanji",
          f"- Kanji con ordine dei tratti: {tratti}",
          f"- Punti grammaticali: {len(gr)} (con esempi: {sum(1 for g in gr if g['esempi'])}) — " +
          ", ".join(f"N{n} {sum(1 for g in gr if g['livello'] == n)}" for n in (5, 4, 3, 2, 1)),
          f"- Parole con accento regionale (soprattutto 京阪): {len(ra)}\n"]

    # 6. audio
    L.append("## 6. Audio\n")
    hu = (load(D / "audio" / "indice.json") or {}).get("parole", {})
    tt = (load(D / "audio" / "tts-indice.json") or {}).get("parole", {})
    lic = Counter(v["licenza"] for v in hu.values())
    orig = Counter((v["accento_origine"] or "?").split(":")[0] for v in tt.values())
    L += [f"- Voce umana (Wikimedia Commons, indice con URL): {len(hu)} parole, "
          f"{sum(v['byte'] or 0 for v in hu.values()) / 2**20:.0f} MB originali · licenze {dict(lic)} · "
          f"già convertite in Opus: {sum(1 for v in hu.values() if v.get('opus'))}",
          f"- Voce sintetica (Open JTalk, voce Mei CC BY 3.0, file Opus): {len(tt)} parole, "
          f"{sum(v['byte'] for v in tt.values()) / 2**20:.1f} MB · accento da: {dict(orig)}\n"]

    # 7. lavoro manuale
    L.append("## 7. Lavoro manuale (glosse e spiegazioni italiane)\n")
    L.append("| file | righe da scrivere |")
    L.append("|---|---|")
    tot = 0
    for p in sorted(ROOT.glob("glosse-*-N*.tsv")) + sorted(ROOT.glob("grammatica-da-scrivere-N*.tsv")) + \
            [D / "comp-glosse-da-scrivere.tsv", ROOT / "glosse-kanji-estensione.tsv",
             D / "estensione" / "comp-glosse-estensione.tsv"]:
        n = tsv_rows(p)
        tot += n
        L.append(f"| `{p.relative_to(ROOT).as_posix()}` | {n} |")
    L.append(f"| **totale** | **{tot}** |")
    L.append(f"\nCampione di revisione: `REVISIONE-campione.tsv`, {tsv_rows(ROOT / 'REVISIONE-campione.tsv')} voci.\n")

    # 8. fonti e disco
    man = load(ROOT / "sources" / "MANIFEST.json") or {"file": {}}
    L.append("## 8. Fonti e spazio su disco\n")
    L += [f"- File di fonte tracciati nel manifesto (sha256 + data): {len(man['file'])}; fonti nel catalogo «Fonti» "
          f"dell'app: {len(re.findall(r'nome:', (D / 'fonti.js').read_text(encoding='utf-8')))}",
          f"- `sources/` {size(ROOT / 'sources'):.0f} MB · `data/` {size(D):.0f} MB (di cui audio sintetico "
          f"{size(D / 'audio' / 'tts'):.0f} MB, letture NICT {size(D / 'letture' / 'kyoto'):.0f} MB) · cache `work/` "
          f"{size(ROOT / 'work'):.0f} MB (rigenerabile)",
          f"- Script di conversione: {len(list((ROOT / 'scripts').glob('*.py')))} (rigenerano tutto: `scripts/tutto.py`)"]
    (ROOT / "NUMERI.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
