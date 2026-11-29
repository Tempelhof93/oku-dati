@echo off
rem Scarica e converte l'audio con voce umana (Wikimedia Commons). Serve la variabile OKU_CONTATTO.
rem Una volta sola, da un terminale:  setx OKU_CONTATTO "tuo indirizzo email"   (poi riaprire il terminale)
if "%OKU_CONTATTO%"=="" (
  echo Imposta prima OKU_CONTATTO:  setx OKU_CONTATTO "tuo indirizzo email"  e poi riapri questo file.
  pause
  exit /b 1
)
cd /d "%~dp0.."
python -I -X utf8 -u scripts\audio_scarica.py
pause
