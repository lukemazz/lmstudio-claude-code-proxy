@echo off
setlocal enabledelayedexpansion

echo ========================================
echo  LM Studio Proxy - Starting (Windows)
echo ========================================
echo.

REM Check if WSL is installed
wsl --status >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] WSL is not installed.
    echo Please run setup.bat first.
    pause
    exit /b 1
)

REM Convert Windows path to WSL path
for /f "delims=" %%i in ('wsl wslpath -u "%~dp0"') do set WSL_PATH=%%i

echo Starting proxy in WSL...
echo Press Ctrl+C to stop.
echo.

wsl bash "%WSL_PATH%start-proxy.sh"

pause
