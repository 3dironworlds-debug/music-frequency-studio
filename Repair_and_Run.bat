@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title Repair Music Frequency Studio

echo This will recreate the private Python environment.
if exist ".venv" rmdir /S /Q ".venv"
if exist "build" rmdir /S /Q "build"
if exist "dist" rmdir /S /Q "dist"
call Install_and_Run.bat
exit /b %errorlevel%
