# AdminSite P_PC Runner Setup Guide

## Overview
This document outlines the requirements for setting up the GitHub Actions self-hosted runner on P_PC for AdminSite deployment.

## Required P_PC Runner Configuration

### 1. Runner Registration
The P_PC machine needs a fourth GitHub Actions runner registered for AdminSite:

```bash
# Expected runner name pattern (to match other Hansen projects):
actions.runner.julianhansen-AdminSite.P_PC-AdminSite
```

### 2. Runner Labels
The runner must be configured with these labels:
- `self-hosted`
- `windows` 
- `production`

### 3. Deployment Target
- **Production Path**: `C:\AdminSite`
- **Port**: 9000
- **Service Type**: Python Flask application

### 4. Prerequisites on P_PC
- Python 3.8+ installed (same as other Hansen projects)
- Network access to GitHub
- Write permissions to `C:\AdminSite` directory
- Port 9000 available (not used by other services)

## Integration with Existing Infrastructure

### Hansen Project Runners Status
Current P_PC runners (should be maintained):
1. `actions.runner.julianhansen-hansenhealth.P_PC-Production` (port 8080)
2. `actions.runner.julianhansen-HomeAssistant.P_PC-HomeAssistant` (port 7500)
3. `actions.runner.julianhansen-HansenEmail.P_PC-HansenEmail` (port 8000)

### New Runner Required
4. `actions.runner.julianhansen-AdminSite.P_PC-AdminSite` (port 9000)

## Startup Script Integration

### Task Scheduler Addition
Add AdminSite to the Task Scheduler startup sequence:

**New Startup Script**: `G:\My Drive\Task_Scheduler\p_pc\AdminSite_Startup.bat`

**Content**:
```batch
@echo off
cd /d C:\AdminSite
start "AdminSite" python admin_site.py
timeout /t 3
```

### Verification Commands
After runner setup, verify deployment works:

```powershell
# Check runner service
Get-Service 'actions.runner.*AdminSite*'

# Test deployment
curl http://localhost:9000/health

# Check process
Get-Process | Where-Object {$_.ProcessName -eq "python" -and $_.MainWindowTitle -like "*AdminSite*"}
```

## Next Steps

1. **Register GitHub Runner**: Follow GitHub's self-hosted runner setup for AdminSite repository
2. **Configure Runner Service**: Ensure runner runs as Windows service
3. **Test Deployment**: Trigger a GitHub Actions deployment
4. **Add to Startup**: Include AdminSite in P_PC automated startup sequence
5. **Monitor Integration**: Verify AdminSite can manage other Hansen projects

## Troubleshooting

### Common Issues
- **Port 9000 in use**: Check for conflicting services
- **Python not found**: Verify Python paths in workflow
- **Permission denied**: Ensure runner has write access to C:\AdminSite
- **Service not starting**: Check `admin_actions.log` for errors

### Health Checks
- AdminSite dashboard: http://localhost:9000
- Health endpoint: http://localhost:9000/health
- API status: http://localhost:9000/api/status

---

**Note**: This setup completes the 4-project Hansen ecosystem with unified CI/CD deployment.