@echo off
echo Stopping any existing Flask servers...
taskkill /F /IM python.exe 2>nul
timeout /t 2 >nul

echo.
echo Starting Flask server with Bloomberg Python...
cd /d "%~dp0..\src"
"C:\blp\bqnt\bootstrapper\python.exe" app.py

pause
