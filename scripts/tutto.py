"""Rigenera tutti i dati di Oku dalle fonti locali (e, con --refresh, riscarica le fonti).

Uso:
    python -I -X utf8 scripts/tutto.py                # rigenera da sources/ (veloce, usa la cache HTTP)
    python -I -X utf8 scripts/tutto.py --refresh      # riscarica le fonti, poi rigenera
    python -I -X utf8 scripts/tutto.py --livelli 3 2  # livelli JLPT da costruire (default: 3)

La licenza EDRDG chiede un aggiornamento regolare dei dati (vedi LICENZE.md): basta lanciare
questo script con --refresh una volta al mese. Per i temi da Wikipedia/Wikidata, cancellare
work/http/ forza il riscaricamento delle pagine (lento: le richieste sono volutamente diradate).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"


def run(*args: str) -> None:
    print(f"\n### {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, "-I", "-X", "utf8", *args], cwd=ROOT, check=True)


def main() -> None:
    argv = sys.argv[1:]
    livelli = ["5", "4", "3", "2", "1"]
    if "--livelli" in argv:
        i = argv.index("--livelli")
        livelli = [a for a in argv[i + 1:] if a.isdigit()]
    if "--refresh" in argv:
        run(str(S / "fetch_sources.py"), "--refresh")
    else:
        run(str(S / "fetch_sources.py"))
    run(str(S / "build.py"), *livelli)       # prima passata: serve a wikt_accento per sapere quali parole cercare
    run(str(S / "estensione.py"))            # idem per le parole frequenti fuori dalle liste Waller
    run(str(S / "wikt_accento.py"))          # accento dal Wikizionario (seconda fonte)
    run(str(S / "build.py"), *livelli)       # kanji, vocabolario, accento verificato, furigana, glosse da scrivere
    run(str(S / "estensione.py"))            # estensione del vocabolario (livello stimato, separata da BANK)
    run(str(S / "temi.py"))                  # temi (Wikipedia/Wikidata/JMdict)
    run(str(S / "kigo.py"))                  # kigo (Wikizionario), rifà anche l'indice dei temi
    run(str(S / "tatoeba.py"))               # frasi d'esempio (anche per le voci dei temi)
    run(str(S / "grammatica.py"))           # ossatura della grammatica + esempi
    run(str(S / "kanjivg.py"))               # ordine dei tratti
    run(str(S / "classici.py"))              # 百人一首, Bashō, zuihitsu
    run(str(S / "ninjal.py"))                # dialetti
    run(str(S / "cronologia.py"))            # ere, periodi, imperatori, shōgun (Wikidata)
    run(str(S / "aozora.py"))                # letture graduate (Aozora Bunko)
    run(str(S / "canzoni.py"))               # 唱歌, 童謡, 民謡 (Aozora + Wikisource)
    run(str(S / "calendario.py"))            # 二十四節気, 七十二候, 雑節
    run(str(S / "kana.py"))                  # hiragana e katakana: origini, tratti (la voce: kana_voce.py nel venv TTS)
    run(str(S / "prefetture.py"))            # 47 prefetture collegate a temi, dialetti, canzoni
    run(str(S / "jigen.py"))                 # origine dei kanji (字源)
    run(str(S / "jigen_en.py"))              # …e dal Wikizionario inglese per quelli che mancano (lento, con cache)
    run(str(S / "wiki_it.py"))               # Wikipedia italiana: SOLO testo di consultazione (data/riferimento-it/)
    if (ROOT / "sources/nict/wiki_corpus_2.01.tar.gz").exists():
        run(str(S / "nict.py"))              # letture N1 (corpus NICT di Kyoto, statico dal 2011)
    run(str(S / "audio.py"))                 # indice dell'audio umano (Wikimedia Commons)
    if (ROOT / "data/audio/umano").exists():   # se l'audio umano è stato scaricato (audio_scarica.py, a mano)
        run(str(S / "audio_scarica.py"), "--solo-indice")   # rimette nell'indice i file Opus già fatti
    venv = ROOT / "work/venv-tts/Scripts/python.exe"
    if venv.exists():                        # audio sintetico: serve l'ambiente con Open JTalk
        print("\n### tts.py (ambiente work/venv-tts)", flush=True)
        subprocess.run([str(venv), "-X", "utf8", str(S / "tts.py")], cwd=ROOT, check=True)
    run(str(S / "riepilogo.py"))             # CONTENUTI.md
    run(str(S / "copertura.py"))             # COPERTURA.md
    run(str(S / "revisione.py"))             # REVISIONE-campione.tsv
    run(str(S / "numeri.py"))                # NUMERI.md
    run(str(S / "app_dati.py"))              # dati per l'app (app/dati, app/audio)
    run(str(S / "app_integra.py"))           # app/index.html = artifact originale + dati


if __name__ == "__main__":
    main()
