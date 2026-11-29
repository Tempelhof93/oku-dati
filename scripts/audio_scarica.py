"""Scarica le registrazioni con voce umana (indice di audio.py) e le converte in Opus per l'app.

Uso:  python -I -X utf8 scripts/audio_scarica.py      (dopo audio.py; rilanciabile: salta i file già fatti)
      python -I -X utf8 scripts/audio_scarica.py --solo-indice   (non scarica: rimette nell'indice i file già fatti)

ATTENZIONE: upload.wikimedia.org rallenta molto i client senza contatto nello User-Agent (Retry-After 600 s dopo
pochi file). Per scaricare tutto serve uno User-Agent con un contatto (email o URL), da decidere con Giorgio.

- Originali da upload.wikimedia.org, uno al secondo, in work/audio-originali/ (cache rigenerabile).
- Conversione con ffmpeg: mono, silenzio iniziale e finale tolto, volume uniformato (loudnorm), Opus 32 kbps.
- Licenza e autore restano nell'indice: data/audio/indice.json riceve il campo "opus" (percorso del file).
Uscita: data/audio/umano/<hash>.opus
"""
from __future__ import annotations

import hashlib
import os
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wiki import UA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
IDX = ROOT / "data" / "audio" / "indice.json"
OUT = ROOT / "data" / "audio" / "umano"
CACHE = ROOT / "work" / "audio-originali"
PAUSA = 1.0
FFMPEG = shutil.which("ffmpeg") or str(next(Path.home().glob(
    "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe")))
FILTRO = ("silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
          "silenceremove=start_periods=1:start_threshold=-50dB,areverse,loudnorm=I=-18:TP=-2")


def user_agent() -> str:
    """Wikimedia chiede un contatto nello User-Agent per gli scaricamenti in blocco: lo si imposta nella
    variabile d'ambiente OKU_CONTATTO (lo fa Giorgio; non sta negli script né nei dati)."""
    c = os.environ.get("OKU_CONTATTO", "").strip()
    return f"oku-data/1.0 ({c}; personal language-study app) python-urllib" if c else UA


def scarica(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size:
        return
    for tentativo in range(5):
        time.sleep(PAUSA)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
            with urllib.request.urlopen(req, timeout=120) as r:
                dest.write_bytes(r.read())
            return
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and tentativo < 4:
                wait = int(e.headers.get("Retry-After") or 30)
                print(f"  [rete] {e.code}: riprovo tra {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    d = json.loads(IDX.read_text(encoding="utf-8"))
    par = d["parole"]
    fatti = errori = 0
    for i, (kr, v) in enumerate(sorted(par.items()), 1):
        url = v["url"].split("?", 1)[0]
        h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
        dest = OUT / f"{h}.opus"
        if dest.exists() and dest.stat().st_size:   # già convertito (audio.py riscrive l'indice: si rimette il campo)
            v["opus"], v["opus_byte"] = f"data/audio/umano/{h}.opus", dest.stat().st_size
            continue
        if "--solo-indice" in sys.argv:   # dentro tutto.py: niente download (Commons limita i client generici)
            continue
        orig = CACHE / (h + "." + url.rsplit(".", 1)[-1].lower())
        try:
            scarica(url, orig)
            subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-i", str(orig), "-ac", "1", "-af", FILTRO,
                            "-c:a", "libopus", "-b:a", "32k", str(dest)], check=True)
        except Exception as e:  # noqa: BLE001  un file che fallisce non ferma gli altri
            errori += 1
            print(f"  errore {kr}: {e}", flush=True)
            continue
        v["opus"] = f"data/audio/umano/{h}.opus"
        v["opus_byte"] = dest.stat().st_size
        fatti += 1
        if fatti % 200 == 0:
            print(f"  {i}/{len(par)}", flush=True)
            IDX.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
    IDX.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
    con = [v for v in par.values() if v.get("opus")]
    print(f"convertiti ora {fatti}, errori {errori} · con Opus {len(con)}/{len(par)} · "
          f"peso {sum(v['opus_byte'] for v in con) / 2**20:.1f} MB")


if __name__ == "__main__":
    main()
