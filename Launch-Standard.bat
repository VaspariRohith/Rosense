@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist SDL3.dll goto setup
if not exist .python-path goto setup
set /p "ROSENSE_PYTHON="<.python-path
if not exist "%ROSENSE_PYTHON%" goto setup
"%ROSENSE_PYTHON%" app.py --standard
if errorlevel 1 pause
exit /b
:setup
echo Run Setup.bat first to validate Python and SDL.
pause
exit /b 1
