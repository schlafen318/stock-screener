@echo off
echo Stopping any existing Flask servers...
taskkill /F /IM python.exe 2>nul
timeout /t 2 >nul

echo Starting Flask server...
cd /d "%~dp0..\src"
python app.py

pause
