@echo off
setlocal
cd /d "%~dp0"
echo This removes only the local virtual environment and build folders.
choice /C YN /M "Continue"
if errorlevel 2 exit /b 0
if exist .venv rmdir /S /Q .venv
if exist build rmdir /S /Q build
if exist dist rmdir /S /Q dist
if exist MusicFrequencyStudio.spec del /Q MusicFrequencyStudio.spec
echo Local installation removed.
pause
