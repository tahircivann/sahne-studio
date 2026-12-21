@echo off
cd /d "%~dp0"
set "PYTHONUTF8=1"
where py >nul 2>nul
if errorlevel 1 (
  python kur.py && python studio.py --open
) else (
  py -3 kur.py && py -3 studio.py --open
)
if errorlevel 1 pause
