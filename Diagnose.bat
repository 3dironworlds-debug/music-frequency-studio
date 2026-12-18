@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo The program is not installed. Run Install_and_Run.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" diagnostics.py --full
pause
