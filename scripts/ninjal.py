"""Dialetti giapponesi: trascrizioni NINJAL (CC BY 4.0), dialetto ↔ giapponese standard.

Uso:  python -I -X utf8 scripts/ninjal.py

Fonti (sources/ninjal/):
  S0010_01..10  『方言談話資料』 Texts of Tape-Recorded Conversations in Japanese Dialects (1978–1987)
  D0010_xx      『方言録音資料シリーズ』 Dialect Recordings Series (1965–1972; solo i volumi con testo)
Attribuzione richiesta: 国立国語研究所 (NINJAL), titolo della raccolta, licenza CC BY 4.0.
L'audio (wav, fino a ~1 GB a volume) non è scaricato: ogni battuta conserva l'ID per ritrovarlo.

Produce data/dialetti/ninjal.json: per registrazione → regione, titolo, parlanti, battute
[{id, parlante, dialetto (katakana), standard (giapponese comune), note}], e _RIEPILOGO.md.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from temi import level_for, load_levels  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "ninjal"
OUT = ROOT / "data" / "dialetti"
RACCOLTE = {"S0010": ("方言談話資料", "https://mmsrv.ninjal.ac.jp/hogendanwa_siryo/"),
            "D0010": ("方言録音資料シリーズ", "https://mmsrv.ninjal.ac.jp/hogenrokuon_siryo/")}


def zname(i: zipfile.ZipInfo) -> str:
    if i.flag_bits & 0x800:
        return i.filename
    try:
        return i.filename.encode("cp437").decode("cp932")
    except UnicodeError:
        return i.filename


def ztext(z: zipfile.ZipFile, i: zipfile.ZipInfo) -> str:
    b = z.read(i)
    for enc in ("utf-8-sig", "cp932", "utf-16"):
        try:
            return b.decode(enc)
        except UnicodeError:
            pass
    return b.decode("cp932", "replace")


LINE = re.compile(r"^(\d{5,})\|([^|]*)\|([^|]*)\|(.*)$")


def parse_notes(t: str) -> dict:
    notes = {}
    for m in re.finditer(r"［(\d+)］\s*([^\n［]+)", t):
        notes[m.group(1)] = m.group(2).strip()
    return notes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kanji_lv, _ = load_levels()
    recs, skipped = [], defaultdict(int)
    for zp in sorted(SRC.glob("*.zip")):
        code = zp.stem.split("_")[0]
        raccolta, url = RACCOLTE[code]
        z = zipfile.ZipFile(zp)
        files = {zname(i): i for i in z.infolist() if not i.is_dir() and zname(i).endswith(".txt")}
        for n, i in sorted(files.items()):
            if n.endswith("注.txt"):
                continue
            t = ztext(z, i)
            lines = t.splitlines()
            batt = []
            for l in lines:
                m = LINE.match(l.strip())
                if m:
                    batt.append({"id": m.group(1), "parlante": m.group(2), "dialetto": m.group(3).strip(),
                                 "standard": m.group(4).strip()})
            if not batt:
                skipped[zp.stem] += 1
                continue
            notes = parse_notes(ztext(z, files[n[:-4] + "注.txt"])) if n[:-4] + "注.txt" in files else {}
            for b in batt:
                refs = re.findall(r"［(\d+)］", b["dialetto"])
                b["note"] = {r: notes[r] for r in refs if r in notes}
                b["lv_standard"] = level_for(b["standard"], kanji_lv)[1]
            parts = n.split("/")
            head = [l.strip() for l in lines[:12] if l.strip()]
            speakers = [l for l in head if re.match(r"^[Ａ-Ｚ]　", l)]
            recs.append({"raccolta": raccolta, "volume": zp.stem, "file": n, "regione": parts[-2] if len(parts) > 1 else parts[0],
                         "titolo": head[0] if head else "", "parlanti": speakers, "battute": batt,
                         "url": url, "licenza": "CC BY 4.0", "src": f"ninjal:{zp.stem}"})
    (OUT / "ninjal.json").write_text(json.dumps(recs, ensure_ascii=False, indent=0), encoding="utf-8")
    by_reg = defaultdict(lambda: [0, 0])
    for r in recs:
        by_reg[r["regione"]][0] += 1
        by_reg[r["regione"]][1] += len(r["battute"])
    L = ["# Dialetti NINJAL — riepilogo\n",
         "Fonte: 国立国語研究所 (NINJAL), 『方言談話資料』 e 『方言録音資料シリーズ』, CC BY 4.0.\n",
         f"Registrazioni con testo: **{len(recs)}**, battute dialetto↔standard: **{sum(len(r['battute']) for r in recs)}**.\n",
         "| regione / volume | registrazioni | battute |", "|---|---|---|"]
    L += [f"| {k} | {a} | {b} |" for k, (a, b) in sorted(by_reg.items())]
    if skipped:
        L.append(f"\nFile senza battute nel formato `id|parlante|dialetto|standard` (introduzioni, indici…): "
                 + ", ".join(f"{k}: {v}" for k, v in skipped.items()))
    (OUT / "_RIEPILOGO.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:4]))
    print(f"regioni: {len(by_reg)}")


if __name__ == "__main__":
    main()
