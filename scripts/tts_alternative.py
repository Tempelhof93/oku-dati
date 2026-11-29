"""Voce sintetica delle discordanze di accento in tutte le versioni candidate (Kanjium e Wikizionario).

Uso:  work/venv-tts/Scripts/python.exe -X utf8 scripts/tts_alternative.py      (dopo build.py ed estensione.py)

Nello Scrittoio, per ogni parola su cui le due fonti non concordano, si ascoltano le versioni e si sceglie.
Scrive data/audio/tts-alt/<hash>-<n>.opus e data/audio/tts-alt.json {"parola|lettura": {n: percorso}}.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pyopenjtalk  # noqa: E402
from tts import labels_with_accent, to_opus  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "audio" / "tts-alt"


def discordanze() -> list[tuple[str, str, list[int]]]:
    out = []
    t = (ROOT / "discrepanze.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^\| (\S+) (\S+) \| Wikizionario \[([\d, ]+)\] \| Kanjium «[^»]+» → (\d+) \|", t, re.M):
        out.append((m.group(1), m.group(2), [int(m.group(4))] + [int(x) for x in m.group(3).split(",")]))
    t = (ROOT / "data" / "estensione" / "_RIEPILOGO.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^- (\S+) (\S+): Kanjium «[^»]+» → (\d+), Wikizionario \[([\d, ]+)\]", t, re.M):
        out.append((m.group(1), m.group(2), [int(m.group(3))] + [int(x) for x in m.group(4).split(",")]))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = {}
    for k, r, cand in discordanze():
        kr = f"{k}|{r}"
        idx[kr] = {}
        for n in dict.fromkeys(cand):
            name = hashlib.sha1(kr.encode("utf-8")).hexdigest()[:12] + f"-{n}.opus"
            dest = OUT / name
            if not dest.exists():
                wav, sr = pyopenjtalk.synthesize(labels_with_accent(r, n))
                to_opus(wav, sr, dest)
            idx[kr][str(n)] = f"data/audio/tts-alt/{name}"
    (ROOT / "data" / "audio" / "tts-alt.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"discordanze: {len(idx)} · file: {sum(len(v) for v in idx.values())}")


if __name__ == "__main__":
    main()
