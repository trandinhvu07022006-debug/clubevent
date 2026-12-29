@echo off
rem Chuan bi Python rieng cho ban trinh dien V8. Cac tep khac goi tep nay.
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0.."
set "KMG_VENV=%LOCALAPPDATA%\KMG\demo-v800-python"
set "KMG_PY=%KMG_VENV%\Scripts\python.exe"
if exist "%KMG_VENV%\ready.txt" exit /b 0
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
echo Chuan bi thu vien Python lan dau, can Internet...
%PY% -m venv "%KMG_VENV%" || goto :fail
"%KMG_PY%" -m pip install --quiet --disable-pip-version-check -r requirements.txt waitress "redis>=5" || goto :fail
echo ok> "%KMG_VENV%\ready.txt"
exit /b 0
:fail
echo [LOI] Khong chuan bi duoc thu vien Python. Kiem tra Internet roi chay lai.
exit /b 1
