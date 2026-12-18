@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"

if not exist ".venv\Scripts\python.exe" (
    call Install_and_Run.bat
    exit /b %errorlevel%
)

".venv\Scripts\python.exe" diagnostics.py > "%TEMP%\MusicFrequencyStudio_diagnostic.txt" 2>&1
if errorlevel 1 (
    echo The program installation is damaged or incomplete.
    echo.
    type "%TEMP%\MusicFrequencyStudio_diagnostic.txt"
    echo.
    echo Run Repair_and_Run.bat.
    pause
    exit /b 1
)

start "" ".venv\Scripts\pythonw.exe" app.py
exit /b 0
