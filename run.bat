@echo off
title DMF Skill Development Center
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else (
    python main.py
)
if errorlevel 1 (
    echo.
    echo ERROR: Could not start application.
    echo Make sure Python is installed and run:
    echo   pip install -r requirements.txt
    if exist ".venv\Scripts\python.exe" echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
)
