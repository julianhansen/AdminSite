@echo off
REM Autonomous Verification System - Quick Launch Script

echo ============================================================
echo AUTONOMOUS VERIFICATION SYSTEM
echo ============================================================
echo.

if "%1"=="" (
    echo Running verification for current project changes...
    python auto_verify.py verify_current
) else if "%1"=="all" (
    echo Running verification for ALL projects...
    python auto_verify.py verify_all
) else (
    echo Usage: verify.bat [all]
    echo   verify.bat        - Verify recent changes in current project
    echo   verify.bat all    - Verify all configured projects
)

echo.
echo ============================================================
echo Verification complete. Check report above for details.
echo ============================================================