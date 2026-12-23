@echo off
powershell.exe -NoProfile -File "%~dp0control.ps1" -Action Backup
exit /b %ERRORLEVEL%
