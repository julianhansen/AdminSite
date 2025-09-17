# ClaudeQueue Project Activation Script
Write-Host "[QUEUE] " -ForegroundColor Blue -NoNewline
Write-Host "CLAUDEQUEUE PROJECT" -ForegroundColor White -BackgroundColor DarkBlue
Write-Host "Virtual Environment: .venv" -ForegroundColor Yellow
Write-Host "Queue Management | AI Task Processing" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Gray

# Activate virtual environment if it exists
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    & ".\.venv\Scripts\Activate.ps1"
    Write-Host "Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "Virtual environment not found at .\.venv" -ForegroundColor Yellow
}

Write-Host "Terminal ready for ClaudeQueue development!" -ForegroundColor Cyan

# Set terminal window title
$Host.UI.RawUI.WindowTitle = "🤖 ClaudeQueue AI Processing"

# Set custom emoji prompt with colors
function global:prompt {
    $esc = [char]27
    "${esc}[1;34m🤖 ClaudeQueue${esc}[0m ${esc}[33m$(Split-Path -Leaf (Get-Location))${esc}[0m> "
}