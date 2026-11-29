"""Audio sintetico per TUTTE le parole del vocabolario, con l'accento dei nostri dati.

Uso (con l'ambiente separato che contiene Open JTalk):
    work/venv-tts/Scripts/python.exe -X utf8 scripts/tts.py

Motore: Open JTalk (pyopenjtalk-plus). Voce: HTS «Mei», © Nagoya Institute of Technology, CC BY 3.0
(MMDAgent Project). Dizionario: NAIST-jdic, licenza BSD.
Accento: si sintetizza dalla LETTURA in kana (non dai kanji: niente letture sbagliate) imponendo lo
schemaTonale di TONO / ACCENTO (Kanjium o Wikizionario). Se la parola non ha accento nei nostri dati,
si usa la stima di Open JTalk e il record lo dice ("accento_origine": "stimato da Open JTalk").
Nota: pronunciati da soli, heiban (0) e odaka (n = more) suonano uguali, come nel parlato reale.
Uscita: data/audio/tts/<hash>.opus (mono, 24 kbps) e data/audio/tts-indice.json.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import wave
from collections import Counter
from pathlib import Path

import numpy as np
import pyopenjtalk

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
OUT = D / "audio" / "tts"
FFMPEG = shutil.which("ffmpeg") or str(next(Path.home().glob(
    "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe")))


def js_object(path: Path, name: str) -> dict:
    if not path.exists():
        return {}
    t = path.read_text(encoding="utf-8")
    m = re.search(r"(?:globalThis\.)?" + re.escape(name) + r"(?: = Object\.assign\(globalThis\." + re.escape(name)
                  + r" \|\| \{\},|,) \{\n(.*?)\n\}\);", t, re.S)
    return json.loads("{" + m.group(1) + "}") if m else {}


def vocab() -> list[tuple[str, str, int | str]]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from vocabolario import tutte
    return [(k, r, (f"est-N{n}" if n else "est-oltre") if est else n) for k, r, n, est in tutte()]


def kata(s: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in s)


def labels_with_accent(reading: str, acc: int) -> list[str]:
    nodes = pyopenjtalk.run_frontend(kata(reading))
    pron = "".join(n["pron"] for n in nodes).replace("’", "")
    node = dict(nodes[0])
    node.update({"string": kata(reading), "read": pron, "pron": pron, "acc": acc,
                 "mora_size": sum(n["mora_size"] for n in nodes), "chain_flag": -1,
                 "pos": "名詞", "pos_group1": "一般", "pos_group2": "*", "pos_group3": "*"})
    return pyopenjtalk.make_label([node])


def estimated(reading: str) -> tuple[list[str], int | None]:
    """Stima di Open JTalk; accento leggibile solo se la lettura forma un'unica frase accentuale."""
    labels = pyopenjtalk.make_label(pyopenjtalk.run_frontend(kata(reading)))
    fs = {m.group(1) for l in labels for m in [re.search(r"/F:(\d+_\d+)", l)] if m}
    if len(fs) == 1:
        mora, acc = map(int, next(iter(fs)).split("_"))
        return labels, (0 if acc == mora else acc)   # in isolamento odaka e heiban coincidono: si indica 0
    return labels, None


def to_opus(wav: np.ndarray, sr: int, dest: Path) -> int:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(np.clip(wav, -32768, 32767).astype(np.int16).tobytes())
    subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-f", "wav", "-i", "pipe:0", "-ac", "1",
                    "-c:a", "libopus", "-b:a", "24k", str(dest)], input=buf.getvalue(), check=True)
    return dest.stat().st_size


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tono = {f"{k.split('|')[1]}|{k.split('|')[0]}": v for k, v in js_object(D / "tono.js", "TONO_META").items()}
    acc_n5 = js_object(D / "n5-supplemento.js", "ACCENTO")
    meta_n5 = js_object(D / "n5-supplemento.js", "ACCENTO_META")
    for f in sorted((D / "estensione").glob("vocab-est-*.js")):   # estensione: stesso formato del supplemento N5
        acc_n5.update(js_object(f, "ACCENTO_EST"))
        meta_n5.update(js_object(f, "ACCENTO_EST_META"))
    tono_n = {}
    for line in (D / "tono.js").read_text(encoding="utf-8").split("TONO.push(\n", 1)[1].split("\n);", 1)[0].splitlines():
        g = json.loads(line.strip().rstrip(","))
        for k, n, _ in g["w"]:
            tono_n[f"{k}|{g['k']}"] = n
    idx_p = D / "audio" / "tts-indice.json"
    idx = json.loads(idx_p.read_text(encoding="utf-8"))["parole"] if idx_p.exists() else {}
    words = vocab()
    stats, done = Counter(), 0
    for k, r, lv in words:
        kr = f"{k}|{r}"
        if kr in tono_n:
            acc, origin = tono_n[kr], (tono.get(kr, {}).get("src") or "TONO")
        elif kr in acc_n5:
            acc, origin = acc_n5[kr], (meta_n5.get(kr, {}).get("src") or "ACCENTO N5")
        else:
            acc, origin = None, None
        name = hashlib.sha1(kr.encode("utf-8")).hexdigest()[:12] + ".opus"
        dest = OUT / name
        if kr in idx and dest.exists() and idx[kr].get("accento") == acc and acc is not None:
            stats["già fatto"] += 1
            continue
        try:
            if acc is not None:
                labels = labels_with_accent(r, acc)
            else:
                labels, acc = estimated(r)
                origin = "stimato da Open JTalk" if acc is not None else "Open JTalk (accento non determinato)"
            wav, sr = pyopenjtalk.synthesize(labels)
            size = to_opus(wav, sr, dest)
        except Exception as e:  # noqa: BLE001  una parola che fallisce non ferma le altre
            stats["errore"] += 1
            print(f"  errore {kr}: {e}", flush=True)
            continue
        idx[kr] = {"file": f"data/audio/tts/{name}", "lv": lv, "accento": acc, "accento_origine": origin,
                   "byte": size, "voce": "Open JTalk · HTS Mei (CC BY 3.0)"}
        stats[origin.split(":")[0] if origin else "?"] += 1
        done += 1
        if done % 500 == 0:
            print(f"  {done} file…", flush=True)
            idx_p.write_text(json.dumps({"parole": idx}, ensure_ascii=False, indent=0), encoding="utf-8")
    idx_p.write_text(json.dumps({"voce": "Open JTalk (pyopenjtalk-plus) · HTS voice Mei © Nagoya Institute of "
                                         "Technology, CC BY 3.0", "parole": idx}, ensure_ascii=False, indent=0),
                     encoding="utf-8")
    peso = sum(v["byte"] for v in idx.values())
    print(f"file: {len(idx)} · peso {peso / 2**20:.1f} MB · origine dell'accento: {dict(stats)}")


if __name__ == "__main__":
    main()
