@echo off
REM ClaudeQueue Todo CLI Command Wrapper
REM Usage: /todo "description" workflow_type priority

setlocal

REM Get the directory where this batch file is located
set "SCRIPT_DIR=%~dp0"

REM Set Python interpreter (try virtual environment first, then system Python)
set "PYTHON_EXE="
if exist "%SCRIPT_DIR%..\\.venv\\Scripts\\python.exe" (
    set "PYTHON_EXE=%SCRIPT_DIR%..\\.venv\\Scripts\\python.exe"
) else if exist "%SCRIPT_DIR%..\\.venv\\Scripts\\python3.exe" (
    set "PYTHON_EXE=%SCRIPT_DIR%..\\.venv\\Scripts\\python3.exe"
) else (
    where python >nul 2>&1
    if !errorlevel! == 0 (
        set "PYTHON_EXE=python"
    ) else (
        where python3 >nul 2>&1
        if !errorlevel! == 0 (
            set "PYTHON_EXE=python3"
        ) else (
            echo Error: Python not found. Please install Python or activate the virtual environment.
            exit /b 1
        )
    )
)

REM Execute the Python CLI script with all arguments
"%PYTHON_EXE%" "%SCRIPT_DIR%todo_cli.py" %*

endlocal