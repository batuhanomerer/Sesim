@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
 echo Once Kur.cmd dosyasini calistirin.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" desktop.py %*
if errorlevel 1 pause
