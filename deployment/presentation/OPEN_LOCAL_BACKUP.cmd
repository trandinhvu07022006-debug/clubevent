@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Demo.ps1" open
if errorlevel 1 pause
