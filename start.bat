@echo off
cd /d "%~dp0"
set ALLOW_DEMO_LOGIN=false
if "%PORT%"=="" set PORT=8080
echo Starting LIFELINE GRAPH on http://localhost:%PORT% ...
where python >nul 2>nul
if %errorlevel%==0 (
  python server.py %PORT%
) else (
  "C:\Users\chakr\AppData\Local\Python\bin\python.exe" server.py %PORT%
)
pause
