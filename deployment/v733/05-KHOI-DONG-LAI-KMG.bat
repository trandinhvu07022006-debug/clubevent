@echo off
powershell.exe -NoProfile -File "%~dp0control.ps1" -Action Restart
exit /b %ERRORLEVEL%
