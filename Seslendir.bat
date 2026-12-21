@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
where py >nul 2>nul
if errorlevel 1 (
  python -X utf8 Seslendir.py
) else (
  py -3 -X utf8 Seslendir.py
)
set "result=%errorlevel%"
pause
exit /b %result%
