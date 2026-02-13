@echo off
echo Searching for Python installations...
echo.

echo Checking common locations:
if exist "C:\Python*\python.exe" (
    echo Found in C:\Python*
    dir /s /b "C:\Python*\python.exe"
)

if exist "C:\Program Files\Python*\python.exe" (
    echo Found in Program Files
    dir /s /b "C:\Program Files\Python*\python.exe"
)

if exist "%LOCALAPPDATA%\Programs\Python\*\python.exe" (
    echo Found in LocalAppData
    dir /s /b "%LOCALAPPDATA%\Programs\Python\*\python.exe"
)

echo.
echo Checking PATH:
where python 2>nul
if %errorlevel% equ 0 (
    echo Python is already in PATH
) else (
    echo Python is NOT in PATH
)

echo.
echo Checking what python command points to:
python --version 2>nul
if %errorlevel% neq 0 (
    echo Python command not working
)

pause
