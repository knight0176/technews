@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ========================================================
echo   TechNews Daily Report + Email (HN/RSS/GitHub/YouTube/IG/X)
echo ========================================================
echo.

python main.py --daily --send-email

echo.
echo --------------------------------------------------------
echo Press any key to close...
pause >nul
