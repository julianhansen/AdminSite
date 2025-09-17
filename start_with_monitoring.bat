@echo off
REM ClaudeQueue with Strategic Monitoring Startup
echo Starting ClaudeQueue with Strategic 5-Hour Monitoring...
echo Current time: %date% %time%

cd /d "C:\Users\julia\OneDrive\Julian\PycharmProjects\ClaudeQueue"

REM Start ClaudeQueue in one window
start "ClaudeQueue-Main" python app.py

REM Wait for ClaudeQueue to start
timeout /t 10

REM Start the strategic monitor in another window
start "ClaudeQueue-Monitor" python core\auto_restart_monitor.py

echo Both services started!
echo - ClaudeQueue: http://localhost:7600
echo - Strategic Monitor: Running in background
pause