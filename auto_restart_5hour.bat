@echo off
REM ClaudeQueue Auto-Restart System for 5-Hour API Limit Recovery
REM This script monitors for 5-hour API limits and auto-restarts ClaudeQueue

echo Starting ClaudeQueue Auto-Restart Monitor...
echo Current time: %date% %time%
echo.

:loop
    echo [%date% %time%] Checking ClaudeQueue status...

    REM Check if ClaudeQueue is running by testing the API endpoint
    curl -s -o nul -w "%%{http_code}" http://localhost:7600/api/status > temp_status.txt
    set /p STATUS=<temp_status.txt
    del temp_status.txt

    if "%STATUS%"=="200" (
        echo [%date% %time%] ClaudeQueue is running - Status 200

        REM Check recent execution for 5-hour limit message
        curl -s "http://localhost:7600/api/executions?limit=1" > recent_exec.json
        findstr /i "5-hour limit" recent_exec.json > nul
        if !errorlevel! == 0 (
            echo [%date% %time%] *** 5-HOUR LIMIT DETECTED ***
            echo [%date% %time%] Initiating auto-restart sequence...

            REM Kill existing ClaudeQueue processes
            taskkill /f /im python.exe /fi "WINDOWTITLE eq ClaudeQueue*" 2>nul
            timeout /t 5

            REM Start new ClaudeQueue instance
            echo [%date% %time%] Starting fresh ClaudeQueue instance...
            start "ClaudeQueue-AutoRestart" /d "%~dp0" python app.py

            REM Wait for startup
            timeout /t 10

            REM Send wake-up message to new instance
            echo [%date% %time%] Sending wake-up message to new Claude session...
            curl -X POST http://localhost:7600/api/quick-add -H "Content-Type: application/json" -d "{\"prompt\": \"Auto-restart complete! ClaudeQueue recovered from 5-hour API limit. System is ready for new tasks. Time: %date% %time%\", \"queue_type\": \"coding\", \"priority\": 1, \"shortcode\": \"WAKE%RANDOM%\", \"skip_permissions\": true}"

            echo [%date% %time%] Auto-restart sequence completed!
        ) else (
            echo [%date% %time%] No 5-hour limit detected - continuing monitoring...
        )
        del recent_exec.json 2>nul

    ) else (
        echo [%date% %time%] ClaudeQueue not responding - Status: %STATUS%
        echo [%date% %time%] Attempting to start ClaudeQueue...
        start "ClaudeQueue-Monitor" /d "%~dp0" python app.py
    )

    echo [%date% %time%] Waiting 5 minutes before next check...
    timeout /t 300
    goto loop