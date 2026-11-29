"""La voce di ogni suono del kana, per il percorso di Oku.

Uso (con l'ambiente separato che contiene Open JTalk):
    work/venv-tts/Scripts/python.exe -X utf8 scripts/kana_voce.py
Motore e voce come scripts/tts.py: Open JTalk, voce HTS «Mei» (Nagoya Institute of Technology, CC BY 3.0).
Un file per suono, chiamato con la trascrizione (ka.ogg, kya.ogg, fa.ogg): じ e ぢ, ず e づ suonano uguali e lo
condividono; ゐ e ゑ (storici) non hanno voce propria.
Uscita: data/audio/kana/<romaji>.ogg e data/audio/kana/indice.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pyopenjtalk  # noqa: E402
import tts  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "audio" / "kana"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    voci = json.loads((ROOT / "data" / "kana" / "kana.json").read_text(encoding="utf-8"))["kana"]
    indice, fatti = {}, 0
    for v in voci:
        if v.get("storico") or v["tipo"] in ("sokuon", "chouon"):
            continue
        nome = v["r"].replace("'", "") + ".ogg"
        indice[v["c"]] = nome
        dest = OUT / nome
        if dest.exists():
            continue
        wav, sr = pyopenjtalk.tts(v["c"])
        tts.to_opus(wav, sr, dest)
        fatti += 1
    (OUT / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"voce del kana: {len(indice)} kana, {len(set(indice.values()))} suoni, {fatti} file nuovi")


if __name__ == "__main__":
    main()
