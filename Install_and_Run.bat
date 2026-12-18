@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title Iron Crow Music Frequency Studio v1.1 - Installer
set "PYTHONUTF8=1"

call :find_python
if errorlevel 1 goto :no_python

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo [1/5] Creating a private Python environment...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 goto :failed
)

echo.
echo [2/5] Updating installer tools...
".venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto :failed

echo.
echo [3/5] Installing application dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo [4/5] Checking the installation...
".venv\Scripts\python.exe" diagnostics.py
if errorlevel 1 goto :failed

echo.
echo [5/5] Starting Music Frequency Studio...
start "" ".venv\Scripts\pythonw.exe" app.py
exit /b 0

:find_python
py -3.13 -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3.13"
    exit /b 0
)
py -3.12 -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3.12"
    exit /b 0
)
py -3.11 -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3.11"
    exit /b 0
)
python -c "import sys; assert (3,11) <= sys.version_info[:2] < (3,14) and sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    exit /b 0
)
exit /b 1

:no_python
cls
echo Python 64-bit version 3.11, 3.12 or 3.13 was not found.
echo.
echo Install Python from python.org and enable:
echo     Add python.exe to PATH
echo.
pause
exit /b 1

:failed
echo.
echo Installation or diagnostic check failed.
echo Run Repair_and_Run.bat or Diagnose.bat and review the displayed error.
pause
exit /b 1
