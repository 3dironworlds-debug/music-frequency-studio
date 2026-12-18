@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo The program is not installed. Run Install_and_Run.bat first.
    pause
    exit /b 1
)
set "QT_QPA_PLATFORM=offscreen"
".venv\Scripts\python.exe" ui_self_test.py
set "RESULT=%ERRORLEVEL%"
echo.
if "%RESULT%"=="0" (
    echo All UI buttons, analysis thread and conversion thread passed.
) else (
    echo The full test failed. Run Repair_and_Run.bat.
)
pause
exit /b %RESULT%
