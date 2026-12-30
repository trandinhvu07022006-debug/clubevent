@echo off
rem Chuan bi Python rieng cho ban trinh dien V8. Cac tep khac goi tep nay.
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0.."
rem Moi du lieu, thu vien va tep tam nam cung o dia voi ma nguon (D:\KMG), khong ghi vao o C.
set "KMG_DATA=%~d0\KMG"
set "TEMP=%KMG_DATA%\tmp"
set "TMP=%KMG_DATA%\tmp"
if not exist "%KMG_DATA%" (
    mkdir "%KMG_DATA%" || goto :fail
    icacls "%KMG_DATA%" /inheritance:r /grant:r "%USERDOMAIN%\%USERNAME%:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" >nul || goto :fail
)
if not exist "%TEMP%" mkdir "%TEMP%"
set "KMG_VENV=%KMG_DATA%\demo-v800-python"
set "KMG_PY=%KMG_VENV%\Scripts\python.exe"
if exist "%KMG_VENV%\ready.txt" goto :hand
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
echo Chuan bi thu vien Python lan dau, can Internet...
%PY% -m venv "%KMG_VENV%" || goto :fail
"%KMG_PY%" -m pip install --quiet --no-cache-dir --disable-pip-version-check -r requirements.txt waitress "redis>=5" || goto :fail
echo ok> "%KMG_VENV%\ready.txt"
:hand
rem Tim ban tay trong anh cho Music Coach. Khong cai duoc thi trang dung cach tu chi dau ngon.
rem Dung dung ban 0.10.33: cac ban tu 0.10.35 tu gui so lieu su dung ve Google.
if exist "%KMG_VENV%\mediapipe-0.10.33.txt" exit /b 0
echo Cai them phan nhan dien ban tay, chi mot lan...
"%KMG_PY%" -m pip install --quiet --no-cache-dir --disable-pip-version-check mediapipe==0.10.33
echo da thu> "%KMG_VENV%\mediapipe-0.10.33.txt"
exit /b 0
:fail
echo [LOI] Khong chuan bi duoc thu vien Python. Kiem tra Internet roi chay lai.
exit /b 1
