@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
py -3.12 -m venv .venv || goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" setup_models.py || goto fail
echo Kurulum tamamlandi. Baslat.cmd dosyasini acin.
pause
exit /b 0
:fail
echo Kurulum basarisiz. Python 3.12 ve internet baglantisini kontrol edin.
pause
exit /b 1
