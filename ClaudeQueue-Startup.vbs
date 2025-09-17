REM Windows Startup Script for ClaudeQueue with Strategic Monitoring
REM Place this in Windows Startup folder: Win+R, type "shell:startup", paste this file

Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\Users\julia\OneDrive\Julian\PycharmProjects\ClaudeQueue"

REM Start ClaudeQueue main server (hidden)
WshShell.Run "python app.py", 0, False

REM Wait 10 seconds for startup
WScript.Sleep 10000

REM Start strategic monitor (hidden)
WshShell.Run "python core\auto_restart_monitor.py", 0, False

REM Optional: Show notification
WshShell.Popup "ClaudeQueue started with strategic monitoring!", 3, "ClaudeQueue Startup", 64