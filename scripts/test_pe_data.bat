@echo off
cd /d C:\Users\stephanie.leung
echo Testing Forward P/E data availability for indices...
echo.
"C:\blp\bqnt\bootstrapper\python.exe" test_pe_availability.py
echo.
pause
