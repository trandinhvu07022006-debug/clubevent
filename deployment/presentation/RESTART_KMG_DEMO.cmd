@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Live.ps1" restart
if errorlevel 1 pause
