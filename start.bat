@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3.13 -m venv .venv
    if errorlevel 1 (
        echo.
        echo Python 3.13 was not found. Please install Python 3.13 and try again.
        pause
        exit /b 1
    )
)

echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Failed to install dependencies.
    pause
    exit /b 1
)

echo Starting Fairy Online...
".venv\Scripts\python.exe" fairy_online.py
if errorlevel 1 (
    echo.
    echo The game stopped with an error.
    pause
)

endlocal
