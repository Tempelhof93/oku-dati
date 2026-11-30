@echo off
rem Oku sul PC, con il server (account e 文通): doppio clic e si apre nel browser.
rem Il server tiene i dati in server\dati\oku.sqlite; per chiudere tutto, chiudi le due finestre nere.
cd /d "%~dp0.."
start "Oku - server" cmd /k node server\oku-server.mjs
start "Oku - sito" cmd /k python -m http.server 8765 --bind 127.0.0.1 --directory app
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8765/
