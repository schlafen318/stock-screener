@echo off
cd /d "%~dp0..\src"
echo Running debug analysis...
python debug_analysis.py
pause
