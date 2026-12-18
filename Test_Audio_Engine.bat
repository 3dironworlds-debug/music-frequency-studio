@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo First run Install_and_Run.bat.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" self_test.py
pause
