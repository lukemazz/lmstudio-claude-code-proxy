@echo off
setlocal enabledelayedexpansion

echo ========================================
echo  LM Studio + Claude Code Setup (Windows)
echo ========================================
echo.
echo This tool runs via WSL (Windows Subsystem for Linux).
echo.

REM Check if WSL is installed
wsl --status >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] WSL is not installed or not running.
    echo.
    echo Please install WSL by opening PowerShell as Administrator and running:
    echo.
    echo     wsl --install
    echo.
    echo Then restart your computer and run this script again.
    echo.
    echo For more info: https://learn.microsoft.com/en-us/windows/wsl/install
    pause
    exit /b 1
)

echo [OK] WSL detected.
echo.

REM Convert Windows path to WSL path
for /f "delims=" %%i in ('wsl wslpath -u "%~dp0"') do set WSL_PATH=%%i

REM Remove trailing slash if present, then add it back cleanly
set WSL_PATH=!WSL_PATH:/=\/!

echo Starting setup in WSL...
echo.

wsl bash "%WSL_PATH:\/=/%setup-proxy.sh"

echo.
pause
