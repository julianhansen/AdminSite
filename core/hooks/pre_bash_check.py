#!/usr/bin/env python3
"""
Pre-Bash Execution Check
Detects death spiral patterns before running commands
"""

import sys
import os
import json
import re
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from core.death_spiral_engine import DeathSpiralEngine, SpiralSeverity

class PreBashChecker:
    def __init__(self):
        self.death_spiral = DeathSpiralEngine()
        self.dangerous_patterns = [
            (r"rm -rf /", "Dangerous recursive deletion"),
            (r"curl.*\|.*bash", "Piping untrusted script to bash"),
            (r"sudo.*-S", "Password piping to sudo"),
            (r"chmod 777", "Overly permissive permissions"),
        ]
        self.repetitive_commands = {}
        self.session_start = datetime.now()

    def check_command(self, command: str) -> dict:
        """Check if command should be blocked or warned about"""
        result = {
            "allow": True,
            "warnings": [],
            "death_spiral_risk": False,
            "alternative_suggestion": None
        }

        # Check for dangerous patterns
        for pattern, warning in self.dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                result["warnings"].append(warning)
                result["allow"] = False

        # Check for repetitive commands (death spiral indicator)
        cmd_base = command.split()[0] if command else ""
        if cmd_base in self.repetitive_commands:
            self.repetitive_commands[cmd_base]["count"] += 1
            last_time = self.repetitive_commands[cmd_base]["last_time"]

            # If same command run more than 3 times in 5 minutes
            if (self.repetitive_commands[cmd_base]["count"] > 3 and
                datetime.now() - last_time < timedelta(minutes=5)):
                result["death_spiral_risk"] = True
                result["warnings"].append(f"Command '{cmd_base}' repeated {self.repetitive_commands[cmd_base]['count']} times - possible death spiral")
                result["alternative_suggestion"] = self._suggest_alternative(command)
        else:
            self.repetitive_commands[cmd_base] = {
                "count": 1,
                "last_time": datetime.now(),
                "first_command": command
            }

        # Check specific death spiral patterns
        if self._is_cache_clearing_loop(command):
            result["death_spiral_risk"] = True
            result["warnings"].append("Cache clearing rarely fixes issues - check browser console instead")
            result["alternative_suggestion"] = "Use mcp__playwright to check browser console for JavaScript errors"

        if self._is_server_restart_loop(command):
            result["death_spiral_risk"] = True
            result["warnings"].append("Multiple server restarts detected - check if correct file is running")
            result["alternative_suggestion"] = "Verify which server file is actually running with: ps aux | grep python"

        return result

    def _is_cache_clearing_loop(self, command: str) -> bool:
        """Detect cache clearing attempts"""
        cache_patterns = [
            "clear.*cache",
            "rm.*cache",
            "delete.*cache",
            "browser.*cache"
        ]
        return any(re.search(pattern, command, re.IGNORECASE) for pattern in cache_patterns)

    def _is_server_restart_loop(self, command: str) -> bool:
        """Detect repeated server restart attempts"""
        restart_patterns = [
            "python.*app\\.py",
            "python.*main\\.py",
            "python.*server\\.py",
            "flask run",
            "uvicorn.*reload",
            "kill.*python"
        ]

        for pattern in restart_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                # Check if this is a repeated restart
                for cmd_base, info in self.repetitive_commands.items():
                    if "python" in cmd_base or "kill" in cmd_base or "flask" in cmd_base:
                        if info["count"] > 2:
                            return True
        return False

    def _suggest_alternative(self, command: str) -> str:
        """Suggest alternative approach based on command pattern"""
        suggestions = {
            "cache": "Check browser console with mcp__playwright__console_logs()",
            "restart": "Verify running process with 'ps aux | grep python' and check correct file",
            "npm": "Check package.json and node_modules first",
            "pip": "Verify virtual environment is activated and requirements.txt is updated",
            "curl": "Test endpoint in browser first with mcp__playwright__navigate()",
            "git": "Check git status before making changes"
        }

        for key, suggestion in suggestions.items():
            if key in command.lower():
                return suggestion

        return "Consider using verification tools before repeating command"

    def check_death_spiral_status(self) -> dict:
        """Check overall death spiral status for current session"""
        session_duration = (datetime.now() - self.session_start).seconds / 60  # minutes

        # Analyze command patterns
        total_commands = sum(info["count"] for info in self.repetitive_commands.values())
        repeated_commands = sum(1 for info in self.repetitive_commands.values() if info["count"] > 2)

        # Simple death spiral detection based on patterns
        death_spiral_detected = False
        severity = "low"
        recommendations = []
        immediate_action = "Continue monitoring"

        # Check for death spiral indicators
        if repeated_commands > 3:
            death_spiral_detected = True
            severity = "high"
            recommendations.append("Multiple repeated commands detected")
            immediate_action = "Change approach - too many repeated attempts"

        if session_duration > 30 and total_commands > 20:
            death_spiral_detected = True
            severity = "critical" if session_duration > 45 else "high"
            recommendations.append(f"Long session with many commands: {session_duration:.0f} minutes, {total_commands} commands")
            immediate_action = "Session too long - consider break or different approach"

        # Check command diversity
        if total_commands > 10:
            diversity = len(self.repetitive_commands) / total_commands
            if diversity < 0.3:  # Less than 30% diversity
                death_spiral_detected = True
                severity = "medium" if severity == "low" else severity
                recommendations.append(f"Low command diversity: {diversity:.1%}")
                immediate_action = "Try different tools and approaches"

        if death_spiral_detected:
            return {
                "death_spiral_detected": True,
                "severity": severity,
                "recommendations": recommendations,
                "immediate_action": immediate_action
            }

        return {"death_spiral_detected": False}

def main(command: str = None):
    """Main entry point for hook"""
    checker = PreBashChecker()

    # Get command from argument or environment
    if not command:
        command = os.environ.get("CLAUDE_HOOK_COMMAND", "")

    if command:
        result = checker.check_command(command)

        if not result["allow"]:
            print(f"❌ BLOCKED: {result['warnings']}")
            sys.exit(1)

        if result["death_spiral_risk"]:
            print(f"⚠️ DEATH SPIRAL RISK: {result['warnings']}")
            if result["alternative_suggestion"]:
                print(f"💡 SUGGESTION: {result['alternative_suggestion']}")

        # Check overall session status
        spiral_status = checker.check_death_spiral_status()
        if spiral_status["death_spiral_detected"]:
            print(f"🚨 DEATH SPIRAL DETECTED (Severity: {spiral_status['severity']})")
            print(f"📋 Recommendations: {', '.join(spiral_status['recommendations'])}")
            print(f"⚡ Immediate Action: {spiral_status['immediate_action']}")

            # Submit to ClaudeQueue for intervention
            from post_edit_verify import PostEditVerifier
            verifier = PostEditVerifier()
            verifier.submit_to_claudequeue_if_needed({
                "file": "session",
                "syntax_valid": False,
                "errors": [f"Death spiral detected: {spiral_status['immediate_action']}"]
            })

    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))