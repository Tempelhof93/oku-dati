@echo off
rem Oku: aggiornamento mensile (la licenza EDRDG chiede dati aggiornati, vedi LICENZE.md).
rem Lanciato dall'attivita' pianificata "Oku - aggiornamento dati". Registro: work\aggiornamento.log
rem 1. glosse dello Scrittoio dal Gist  2. fonti riscaricate e dati rigenerati  3. sito ripubblicato su GitHub
cd /d "%~dp0.."
echo ===== %date% %time% ===== >> work\aggiornamento.log
"C:\Python313\python.exe" -I -X utf8 scripts\glosse.py >> work\aggiornamento.log 2>&1
"C:\Python313\python.exe" -I -X utf8 scripts\tutto.py --refresh >> work\aggiornamento.log 2>&1
if errorlevel 1 (echo tutto.py non riuscito: niente pubblicazione >> work\aggiornamento.log & exit /b 1)
"C:\Python313\python.exe" -I -X utf8 scripts\pubblica.py --rapido "Aggiornamento mensile dei dati" >> work\aggiornamento.log 2>&1
echo uscita %errorlevel% >> work\aggiornamento.log
