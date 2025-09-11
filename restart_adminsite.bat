@echo off
REM AdminSite Restart Script for P_PC Production
REM Port: 9000 | Domain: paultons.us.kg (admin subdomain)

echo Starting AdminSite restart sequence...

REM Kill any existing AdminSite processes
echo Stopping existing AdminSite services...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *AdminSite*" 2>nul
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *Admin*" 2>nul

REM Kill processes on port 9000 specifically
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :9000') do (
    echo Killing process %%a on port 9000
    taskkill /F /PID %%a 2>nul
)

REM Wait for cleanup
timeout /t 3 /nobreak >nul

REM Change to AdminSite directory
cd /d C:\AdminSite

REM Check if main file exists
if not exist "admin_site.py" (
    echo ERROR: admin_site.py not found in C:\AdminSite
    pause
    exit /b 1
)

REM Find Python executable
set PYTHON_EXE=
for %%p in (
    "C:\Python312\python.exe"
    "C:\Python311\python.exe"
    "C:\Python310\python.exe"
    "C:\Python39\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
) do (
    if exist "%%~p" (
        set PYTHON_EXE=%%~p
        goto :found_python
    )
)

echo ERROR: Python executable not found
pause
exit /b 1

:found_python
echo Found Python at: %PYTHON_EXE%

REM Start AdminSite
echo Starting AdminSite on port 9000...
start "AdminSite" "%PYTHON_EXE%" admin_site.py

REM Wait and verify
timeout /t 5 /nobreak >nul

REM Check if service is responding
curl -s -o nul -w "%%{http_code}" http://localhost:9000/health | findstr "200" >nul
if %errorlevel% == 0 (
    echo ✅ AdminSite started successfully on port 9000
    echo Access at: http://localhost:9000
) else (
    echo ⚠️ AdminSite may still be starting...
    echo Check manually at: http://localhost:9000
)

echo AdminSite restart completed
pause