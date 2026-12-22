@echo off
powershell.exe -NoProfile -File "%~dp0control.ps1" -Action Backup
set "kmg_rc=%errorlevel%"
pause
exit /b %kmg_rc%
