@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ========================================================
echo   TechNews Daily Report (HN/RSS/GitHub/YouTube/IG/X)
echo ========================================================
echo.

if "%1"=="--email" (
    echo Sending email report...
    echo.
    python main.py --daily --send-email
) else (
    python main.py --daily
)

echo.
echo --------------------------------------------------------
echo Press any key to close...
pause >nul
