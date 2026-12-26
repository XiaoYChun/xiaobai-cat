@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "main.py"
) else (
    echo [Error] Virtual environment not found at .venv\Scripts\pythonw.exe
    pause
)
