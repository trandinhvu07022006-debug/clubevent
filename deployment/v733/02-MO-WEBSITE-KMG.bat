@echo off
powershell.exe -NoProfile -File "%~dp0control.ps1" -Action Open
exit /b %ERRORLEVEL%
