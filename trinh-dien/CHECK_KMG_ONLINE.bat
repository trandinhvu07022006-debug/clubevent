@echo off
set "KMG_V800_ONLINE=1"
call "%~dp0_python.bat" || (pause & exit /b 1)
"%KMG_PY%" -B -m deployment.v800.online check %*
set "KMG_RESULT=%ERRORLEVEL%"
if not defined KMG_NO_PAUSE pause
exit /b %KMG_RESULT%
