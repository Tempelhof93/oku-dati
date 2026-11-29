@echo off
rem Ricostruisce Oku e la pubblica su GitHub (sito e pipeline).
cd /d "%~dp0.."
set /p MSG=Descrizione dell'aggiornamento:
python -I -X utf8 scripts\pubblica.py "%MSG%"
pause
