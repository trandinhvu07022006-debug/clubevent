@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Live.ps1" open
if errorlevel 1 pause
