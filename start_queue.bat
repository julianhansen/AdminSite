@echo off
REM Start ClaudeQueue Server

echo ============================================================
echo Starting ClaudeQueue Server
echo ============================================================

REM Activate virtual environment if it exists
if exist .venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
)

REM Start the server
python start_queue.py

pause