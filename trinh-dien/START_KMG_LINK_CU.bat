@echo off
rem Mo lai ban trinh dien an toan V7.3.6 tai https://kmg.vudz.workers.dev/ sau khi tat may.
chcp 65001 >nul
setlocal
set "SRC=D:/clubevent/kmg-v7368"
set "TOOLS=D:/clubevent/kmg-security-hardening/.local-pilot/security-qa"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%SRC%/deployment/access_c;%SRC%;%LOCALAPPDATA%/KMG/production-windows/packages;%TOOLS%/tools;%TOOLS%/release-deps"
cd /d "%SRC%" || exit /b 1
"D:\clubevent\clubevent\venv\Scripts\python.exe" -B "%LOCALAPPDATA%\KMG\full-demo-kmg-c\qa68\serve68.py" --check
set "KMG_RESULT=%ERRORLEVEL%"
if "%KMG_RESULT%"=="0" (echo DA MO: https://kmg.vudz.workers.dev/) else (echo [LOI] Chua mo duoc. Kiem tra Internet roi chay lai.)
if not defined KMG_NO_PAUSE pause
exit /b %KMG_RESULT%
