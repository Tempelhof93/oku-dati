"""Prova automatica dell'app prima di pubblicarla: tutte le sezioni, gli errori della pagina, l'accessibilità.

Uso:  python -I -X utf8 scripts/prova_app.py            (prova app/index.html, il sito)
      python -I -X utf8 scripts/prova_app.py --solo-passi   (senza il controllo di accessibilità, più veloce)

Avvia un piccolo server locale su app/, apre il sito in un browser automatico (playwright-cli), esegue
scripts/prova_app.js e scrive work/test/rapporto.md. Esce con codice 1 se un passo fallisce o se la pagina
registra errori: pubblica.py in quel caso non pubblica. Le violazioni di accessibilità sono riportate ma,
per ora, non bloccano (salvo quelle «critical»).
Serve: playwright-cli (npm, già installato) e work/test/axe.min.js (axe-core, MPL 2.0, solo per le prove).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "work" / "test"
CLI = shutil.which("playwright-cli") or shutil.which("playwright-cli.cmd")


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def cli(*args, timeout=600) -> str:
    r = subprocess.run([CLI, "-s=oku-prova", *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    return r.stdout + r.stderr


def main():
    if not CLI:
        sys.exit("playwright-cli non trovato: npm install -g @playwright/cli")
    TEST.mkdir(parents=True, exist_ok=True)
    axe = TEST / "axe.min.js"
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-I", "-m", "http.server", str(port), "--bind", "127.0.0.1",
                            "--directory", str(ROOT / "app")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # il server (文通 e account): nasce e muore con la prova
    sport = free_port()
    node = shutil.which("node")
    tmp = tempfile.mkdtemp(prefix="oku-prova-")     # un database usa e getta, con un account da attivare
    env = {**os.environ, "OKU_DB": str(Path(tmp) / "prova.sqlite"), "OKU_PORTA": str(sport), "OKU_ORIGINI": f"http://127.0.0.1:{port}"}
    codice, tomo = "", None
    if node:
        srvjs = str(ROOT / "server" / "oku-server.mjs")
        c = subprocess.run([node, srvjs, "crea-account", "--accesso", "prova", "--nome", "Prova"], env=env,
                           capture_output=True, text=True, encoding="utf-8")
        m = re.search(r"#attiva-(\w+)", c.stdout)
        codice = m.group(1) if m else ""
        tomo = subprocess.Popen([node, srvjs], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    try:
        time.sleep(1.5)
        code = (ROOT / "scripts" / "prova_app.js").read_text(encoding="utf-8")
        code = code.replace("__URL__", f"http://127.0.0.1:{port}/index.html").replace("__AXE__", axe.as_posix())
        code = code.replace("__SERVER__", f"http://127.0.0.1:{sport}" if tomo else "").replace("__CODICE__", codice)
        if "--solo-passi" in sys.argv or not axe.exists():
            code = code.replace("for (const tema of [\"light\", \"dark\"])", "for (const tema of [])")
            code = code.replace('await page.addScriptTag({path: "' + axe.as_posix() + '"});', "")
        js = TEST / "prova.js"
        js.write_text(code, encoding="utf-8")
        cli("open", "about:blank")
        raw = cli("run-code", f"--filename={js}")
        cli("close")
    finally:
        srv.terminate()
        if tomo:
            tomo.terminate()
            tomo.wait(timeout=10)
        shutil.rmtree(tmp, ignore_errors=True)
    start = raw.find('"{\\"errori')
    if start < 0:
        start = raw.find("{\"errori")
    try:
        txt = raw[start:].split("\n", 1)[0].strip()
        out = json.loads(json.loads(txt)) if txt.startswith('"') else json.loads(txt)
    except Exception:  # noqa: BLE001
        (TEST / "uscita-grezza.txt").write_text(raw, encoding="utf-8")
        sys.exit("risultato della prova illeggibile: vedi work/test/uscita-grezza.txt")
    falliti = [p for p in out["passi"] if p[1]]
    critiche = [(a["vista"], a["tema"], v["id"]) for a in out["a11y"] for v in a.get("violazioni", []) if v["impatto"] == "critical"]
    L = ["# Prova automatica dell'app\n", f"Passi: {len(out['passi'])} · falliti: {len(falliti)} · errori della pagina: {len(out['errori'])}\n"]
    L += [f"- {'❌' if e else '✅'} {n}" + (f" — {e}" if e else "") for n, e in out["passi"]]
    if out["errori"]:
        L += ["\n## Errori della pagina\n"] + [f"- {e}" for e in out["errori"][:30]]
    if out["a11y"]:
        L.append("\n## Accessibilità (axe-core, WCAG 2 A/AA)\n")
        for a in out["a11y"]:
            vs = a.get("violazioni")
            if vs is None:
                L.append(f"- {a['vista']} ({a['tema']}): errore {a.get('errore')}")
                continue
            L.append(f"- **{a['vista']}** ({a['tema']}): " + (", ".join(f"{v['id']} ×{v['n']} [{v['impatto']}]" for v in vs) or "nessuna violazione"))
            for v in vs:
                for ex in v["esempi"]:
                    L.append(f"    - {v['id']}: `{ex[:160]}`")
    (TEST / "rapporto.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:len(out["passi"]) + 3]))
    print(f"accessibilità: {sum(len(a.get('violazioni', [])) for a in out['a11y'])} tipi di violazione in "
          f"{len(out['a11y'])} viste (critiche: {len(critiche)}) · rapporto: work/test/rapporto.md")
    if falliti or out["errori"] or critiche:
        sys.exit(1)


if __name__ == "__main__":
    main()
