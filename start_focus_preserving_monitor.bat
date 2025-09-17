@echo off
REM ClaudeQueue Focus-Preserving Health Monitor Startup
echo ===================================================
echo   ClaudeQueue Focus-Preserving Health Monitor
echo ===================================================
echo.
echo Starting background health monitoring...
echo - No disruptive popups
echo - System tray notifications for critical issues only  
echo - Silent logging to data/health_monitor.log
echo - Dashboard integration ready
echo.

cd /d "%~dp0"

REM Check if virtual environment exists and activate it
if exist ".venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
)

REM Start health monitor
echo Starting health monitor...
python start_health_monitor.py

echo.
echo Health monitor stopped.
pause