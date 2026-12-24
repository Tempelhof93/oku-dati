"""Pubblica Oku: ricostruisce l'app dai dati e carica su GitHub i due repository (sito e pipeline).

Uso:  python -I -X utf8 scripts/pubblica.py "messaggio del commit"
      python -I -X utf8 scripts/pubblica.py --solo-app "messaggio"      (salta il repository oku-dati)

Passi:
  0. glosse.py     → le glosse dello Scrittoio (dal Gist) in glosse/it.json; build.py ed estensione.py le usano
  1. app_dati.py    → app/dati/, app/audio/, LICENZE.md
  2. app_integra.py → app/index.html (sito) e work/artifact/index.html (versione per claude.ai)
  2b. prova_app.py → tutte le sezioni in un browser automatico: se qualcosa non va, si ferma (--senza-prove per saltarla)
  3. git commit + push di app/ (repository «oku», pubblicato su GitHub Pages)
  4. git commit + push della pipeline (repository «oku-dati»)
L'artifact di claude.ai non si aggiorna da qui: lo ripubblica Claude da work/artifact/index.html.
Se l'artifact è stato modificato su claude.ai, prima va riletto e salvato in app/originale/ (lo fa Claude).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"
FIRMA = "\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"


def run(cmd: list[str], cwd: Path) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"errore in {' '.join(cmd[:3])}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def push(repo: Path, msg: str) -> None:
    run(["git", "add", "-A"], repo)
    if not run(["git", "status", "--porcelain"], repo).strip():
        print(f"  {repo.name}: niente da pubblicare")
        return
    run(["git", "commit", "-q", "-m", msg + FIRMA], repo)
    run(["git", "push", "-q"], repo)
    print(f"  {repo.name}: pubblicato ({run(['git', 'log', '--oneline', '-1'], repo).strip()})")


def sito() -> None:
    """Il sito risponde davvero? Con il repository privato GitHub Pages è spento, e il push da solo non lo dice."""
    import urllib.error
    import urllib.request
    url = "https://tempelhof93.github.io/oku/"
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            print(f"Sito: {url} risponde ({r.status}); la versione nuova arriva in un paio di minuti")
    except urllib.error.HTTPError as e:
        print(f"ATTENZIONE: il codice è su GitHub, ma il sito NON è online ({url} risponde {e.code}). "
              "Repository privato o GitHub Pages spento.")
    except OSError as e:
        print(f"Sito non controllato (rete): {e}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    msg = args[0] if args else "Aggiornamento dei dati e dell'app"
    # 0. le glosse scritte nello Scrittoio (dal Gist) nell'archivio, poi i dati che le contengono
    passi = ["glosse.py", "build.py", "estensione.py", "app_dati.py", "app_integra.py"]
    if "--rapido" in sys.argv:        # solo l'app, senza riconvertire i dati
        passi = ["app_dati.py", "app_integra.py"]
    for s in passi:
        print(f"### {s}")
        args = ["5", "4", "3", "2", "1"] if s == "build.py" else []
        subprocess.run([sys.executable, "-I", "-X", "utf8", str(S / s), *args], cwd=ROOT, check=True)
    if "--senza-prove" not in sys.argv:   # se l'app è rotta, non va online
        print("### prova_app.py")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(S / "prova_app.py")], cwd=ROOT)   # anche l'accessibilità
        if r.returncode:
            sys.exit("Prova non superata: niente pubblicazione. Dettagli in work/test/rapporto.md")
    print("### GitHub")
    push(ROOT / "app", msg)
    if "--solo-app" not in sys.argv:
        push(ROOT, msg)
    sito()


if __name__ == "__main__":
    main()
