#!/usr/bin/env python3
"""
Strategic 5-Hour Window Scheduler for ClaudeQueue
Smart scheduling based on 5-hour API limits and task risk profiles
"""

import time
import requests
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

class StrategicWindowScheduler:
    def __init__(self):
        self.base_url = "http://localhost:7600"

        # 5-hour window start times (London time)
        self.window_starts = [21, 2, 7, 12, 17]  # 9pm, 2am, 7am, 12pm, 5pm

        # Strategic scheduling preferences
        self.window_strategies = {
            # Hour 21-01: Prime coding time (3 hours)
            21: {"priority": "coding", "risk": "low", "duration": 3},
            # Hour 2-6: Coding continues (4 hours)
            2: {"priority": "coding", "risk": "low", "duration": 4},
            # Hour 7-11: Mixed tasks (4 hours)
            7: {"priority": "mixed", "risk": "medium", "duration": 4},
            # Hour 12-16: Planning/research safe zone (4 hours)
            12: {"priority": "planning", "risk": "low", "duration": 4},
            # Hour 17-20: Mixed with caution (3 hours)
            17: {"priority": "mixed", "risk": "high", "duration": 3}
        }

    def get_current_window_info(self) -> Dict:
        """Get current 5-hour window information"""
        now = datetime.now()
        current_hour = now.hour

        # Find the current window
        current_window_start = None
        for start_hour in reversed(self.window_starts):
            if current_hour >= start_hour:
                current_window_start = start_hour
                break

        # If no match, we're in the 21-01 window from previous day
        if current_window_start is None:
            current_window_start = 21

        strategy = self.window_strategies[current_window_start]

        # Calculate hours into current window
        if current_window_start == 21 and current_hour < 21:
            hours_elapsed = (current_hour + 24) - 21  # Handle overnight
        else:
            hours_elapsed = current_hour - current_window_start

        hours_remaining = strategy["duration"] - hours_elapsed

        return {
            "window_start": current_window_start,
            "hours_elapsed": hours_elapsed,
            "hours_remaining": max(0, hours_remaining),
            "strategy": strategy,
            "risk_level": strategy["risk"],
            "recommended_tasks": strategy["priority"]
        }

    def get_next_reset_time(self) -> datetime:
        """Calculate next 5-hour window reset"""
        now = datetime.now()

        # Find next window start
        for start_hour in self.window_starts:
            next_reset = now.replace(hour=start_hour, minute=1, second=0, microsecond=0)
            if next_reset > now:
                return next_reset

        # If no window today, get first window tomorrow
        tomorrow = now + timedelta(days=1)
        return tomorrow.replace(hour=self.window_starts[0], minute=1, second=0, microsecond=0)

    def should_schedule_wake_up(self) -> bool:
        """Check if we should schedule a wake-up task"""
        window_info = self.get_current_window_info()

        # Schedule wake-up if we're within 30 minutes of a reset
        next_reset = self.get_next_reset_time()
        time_to_reset = (next_reset - datetime.now()).total_seconds()

        return time_to_reset <= 1800  # 30 minutes

    def get_task_recommendation(self) -> Dict:
        """Get task scheduling recommendation based on current window"""
        window_info = self.get_current_window_info()

        recommendations = {
            "coding": {
                "queue_types": ["coding"],
                "recommended_tasks": ["Bug fixes", "Feature implementation", "Refactoring"],
                "avoid_tasks": ["Large architectural changes"],
                "max_duration": "Long tasks OK"
            },
            "planning": {
                "queue_types": ["planning"],
                "recommended_tasks": ["Research", "Analysis", "Documentation", "Planning"],
                "avoid_tasks": ["Critical production changes"],
                "max_duration": "Any duration"
            },
            "mixed": {
                "queue_types": ["coding", "planning"],
                "recommended_tasks": ["Small fixes", "Quick analysis", "Testing"],
                "avoid_tasks": ["Complex multi-file changes"],
                "max_duration": "Medium tasks preferred"
            }
        }

        base_rec = recommendations.get(window_info["recommended_tasks"], recommendations["mixed"])

        return {
            **window_info,
            **base_rec,
            "warning": self._get_risk_warning(window_info)
        }

    def _get_risk_warning(self, window_info: Dict) -> Optional[str]:
        """Generate risk warning based on window state"""
        if window_info["risk_level"] == "high":
            return f"⚠️ HIGH RISK: Only {window_info['hours_remaining']}h remaining in window"
        elif window_info["hours_remaining"] <= 1:
            return f"🚨 CRITICAL: <1h remaining - avoid complex tasks"
        elif window_info["risk_level"] == "medium" and window_info["hours_remaining"] <= 2:
            return f"⚡ CAUTION: {window_info['hours_remaining']}h remaining - prefer simple tasks"

        return None

    def schedule_strategic_wake_up(self) -> bool:
        """Schedule wake-up task at optimal time"""
        next_reset = self.get_next_reset_time()

        wake_up_data = {
            "prompt": f"""🕒 STRATEGIC WINDOW RESET - {next_reset.strftime('%H:%M')}

**New 5-Hour Window Started!**

⏰ Reset time: {next_reset.strftime('%Y-%m-%d %H:%M')}
🎯 Window strategy: {self.get_task_recommendation()['recommended_tasks']}
🛡️ Risk level: {self.get_task_recommendation()['risk_level']}

**Recommended focus:**
{', '.join(self.get_task_recommendation()['recommended_tasks'])}

Ready for optimal task scheduling in this window!""",

            "queue_type": "coding",
            "priority": 1,
            "shortcode": f"RESET{next_reset.hour:02d}",
            "skip_permissions": True,
            "project_context": "general"
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/quick-add",
                json=wake_up_data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            return response.status_code == 200
        except requests.RequestException as e:
            logger.error(f"Failed to schedule strategic wake-up: {e}")
            return False

    def get_status_report(self) -> str:
        """Generate current status report"""
        recommendation = self.get_task_recommendation()
        next_reset = self.get_next_reset_time()

        report = f"""
📊 STRATEGIC WINDOW STATUS

🕒 Current Window: {recommendation['window_start']:02d}:00 strategy
⏱️ Time in window: {recommendation['hours_elapsed']}h elapsed, {recommendation['hours_remaining']}h remaining
🎯 Recommended focus: {recommendation['recommended_tasks'].upper()}
🛡️ Risk level: {recommendation['risk_level'].upper()}

📅 Next reset: {next_reset.strftime('%Y-%m-%d %H:%M')} ({(next_reset - datetime.now()).total_seconds()/3600:.1f}h)

✅ Recommended tasks: {', '.join(recommendation['recommended_tasks'])}
❌ Avoid: {', '.join(recommendation['avoid_tasks'])}

{recommendation['warning'] or '✅ Safe operating window'}
"""
        return report

def main():
    """Test the strategic scheduler"""
    scheduler = StrategicWindowScheduler()

    print("🎯 STRATEGIC 5-HOUR WINDOW SCHEDULER")
    print("="*50)
    print(scheduler.get_status_report())

    recommendation = scheduler.get_task_recommendation()
    print(f"\n🔍 DETAILED RECOMMENDATION:")
    print(f"Queue types: {recommendation['queue_types']}")
    print(f"Max duration: {recommendation['max_duration']}")

if __name__ == "__main__":
    main()