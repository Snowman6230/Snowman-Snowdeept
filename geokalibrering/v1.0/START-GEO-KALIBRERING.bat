@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title SNOWMAN Base - GEO-kalibrering
rem SNOWMAN by Alpindata - Copyright 2026 Hans Petter Brunstad Sorensen (Alpindata). Alle rettar reserverte. Sjaa LICENSE.
rem Startar GEO-kalibreringa og opnar sida i nettlesaren. Forste gong: lagar .venv og installerer RTKLIB (pyrtklib5).
rem Fila MAA ha Windows-linjeskift (CRLF) - sjaa .gitattributes.
if exist ".venv\Scripts\python.exe" goto start
echo Installerer GEO-kalibreringa første gong (krev nett) ...
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
  echo Fann ikkje Python 3.10 eller nyare. Last ned frå https://www.python.org/downloads/windows/
  echo Hak av for «Add python.exe to PATH» under installasjonen, og start denne fila på nytt.
  pause
  exit /b 1
)
%PY% -m venv .venv
if not exist ".venv\Scripts\python.exe" (
  echo Klarte ikkje å lage Python-miljøet ^(.venv^). Sjekk at Python er 3.10 eller nyare.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
:start
".venv\Scripts\python.exe" geo_kalibrering.py %*
pause
