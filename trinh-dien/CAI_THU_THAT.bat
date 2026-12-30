@echo off
rem Bat gui OTP qua Gmail that. Them --off de tat va xoa mat khau da luu.
call "%~dp0_python.bat" || (pause & exit /b 1)
"%KMG_PY%" -B -m deployment.v800.mail_setup %*
set "KMG_RESULT=%ERRORLEVEL%"
if not defined KMG_NO_PAUSE pause
exit /b %KMG_RESULT%
