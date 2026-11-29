@echo off
rem Oku: aggiornamento mensile dei dati (richiesto dalla licenza EDRDG, vedi LICENZE.md).
rem Lanciato dall'attivita' pianificata "Oku - aggiornamento dati". Registro: work\aggiornamento.log
cd /d "%~dp0.."
echo ===== %date% %time% ===== >> work\aggiornamento.log
"C:\Python313\python.exe" -I -X utf8 scripts\tutto.py --refresh >> work\aggiornamento.log 2>&1
echo uscita %errorlevel% >> work\aggiornamento.log
