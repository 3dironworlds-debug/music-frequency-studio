@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
    call Install_and_Run.bat
    exit /b %errorlevel%
)
".venv\Scripts\python.exe" app.py
if errorlevel 1 pause
