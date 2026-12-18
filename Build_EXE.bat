@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title Build Music Frequency Studio EXE v1.1

if not exist ".venv\Scripts\python.exe" (
    echo First run Install_and_Run.bat once.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pyinstaller
if errorlevel 1 goto :failed

".venv\Scripts\pyinstaller.exe" --noconfirm --clean --windowed ^
  --name "MusicFrequencyStudio" ^
  --icon "frequency_studio\assets\app_icon.ico" ^
  --add-data "frequency_studio\assets;frequency_studio\assets" ^
  --collect-all imageio_ffmpeg ^
  --collect-all pyqtgraph ^
  app.py
if errorlevel 1 goto :failed

echo.
echo Build completed:
echo dist\MusicFrequencyStudio\MusicFrequencyStudio.exe
pause
exit /b 0

:failed
echo.
echo EXE build failed. Review the output above.
pause
exit /b 1
