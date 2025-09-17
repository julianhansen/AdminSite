#!/usr/bin/env python3
"""
ClaudeQueue Auto-Restart Monitor
Monitors for 5-hour API limits and handles automatic recovery
"""

import time
import subprocess
import requests
import json
import logging
import os
import signal
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

class APILimitMonitor:
    def __init__(self, check_interval: int = 300):  # 5 minutes
        self.check_interval = check_interval
        self.base_url = "http://localhost:7600"
        self.monitoring = False

        # Strategic wake-up times (1 minute after each 5-hour window)
        self.wake_up_times = [
            (21, 1),  # 9:01 PM
            (2, 1),   # 2:01 AM
            (7, 1),   # 7:01 AM
            (12, 1),  # 12:01 PM
            (17, 1)   # 5:01 PM
        ]

    def check_api_status(self) -> bool:
        """Check if ClaudeQueue API is responding"""
        try:
            response = requests.get(f"{self.base_url}/api/status", timeout=10)
            return response.status_code == 200
        except requests.RequestException:
            return False

    def check_for_5hour_limit(self) -> bool:
        """Check recent executions for 5-hour limit messages"""
        try:
            response = requests.get(f"{self.base_url}/api/executions?limit=3", timeout=10)
            if response.status_code != 200:
                return False

            data = response.json()
            executions = data.get('executions', [])

            # Check last 3 executions for 5-hour limit
            for exec_data in executions:
                stdout_log = exec_data.get('stdout_log', '').lower()
                stderr_log = exec_data.get('stderr_log', '').lower()
                error_msg = exec_data.get('error_message', '').lower()

                limit_indicators = ['5-hour limit', '5 hour limit', 'resets 9pm', 'limit reached']

                if any(indicator in log for log in [stdout_log, stderr_log, error_msg]
                       for indicator in limit_indicators):
                    return True

            return False

        except requests.RequestException as e:
            logger.warning(f"Failed to check executions: {e}")
            return False

    def is_strategic_wake_up_time(self) -> bool:
        """Check if current time is a strategic wake-up time"""
        now = datetime.now()
        current_hour = now.hour
        current_minute = now.minute

        for wake_hour, wake_minute in self.wake_up_times:
            if current_hour == wake_hour and current_minute == wake_minute:
                return True

        return False

    def get_window_strategy(self, hour: int) -> str:
        """Get recommended strategy for current time window"""
        window_strategies = {
            21: "🌙 PRIME CODING (3h safe window)",
            2: "🔧 CODING CONTINUES (4h safe window)",
            7: "⚡ MIXED TASKS (4h window)",
            12: "📋 PLANNING SAFE ZONE (4h window)",
            17: "⚠️ MIXED WITH CAUTION (3h window)"
        }

        # Find the current window
        for start_hour in [17, 12, 7, 2, 21]:
            if hour >= start_hour or (start_hour == 21 and hour < 7):
                return window_strategies.get(start_hour, "🔄 MIXED TASKS")

        return "🔄 MIXED TASKS"

    def send_wake_up_task(self, is_strategic: bool = False) -> bool:
        """Send a wake-up task to new Claude session"""
        try:
            now = datetime.now()
            strategy = self.get_window_strategy(now.hour)

            if is_strategic:
                prompt = f"""🕒 STRATEGIC WINDOW RESET - {now.strftime('%H:%M')}

**New 5-Hour Window Started!**

⏰ Reset time: {now.strftime('%Y-%m-%d %H:%M')}
🎯 Window strategy: {strategy}
🔄 Auto-wake system: Active

**Strategic Recommendations:**
{strategy}

Ready for optimal task scheduling in this window!"""
            else:
                prompt = f"""🔄 AUTO-RESTART COMPLETE!

ClaudeQueue recovered from 5-hour API limit.

⏰ Recovery time: {now.strftime('%Y-%m-%d %H:%M:%S')}
🎯 Current window: {strategy}
🚀 System status: Ready for new tasks
💡 Monitoring: Active

This confirms the auto-restart system is working correctly!"""

            wake_up_data = {
                "prompt": prompt,
                "queue_type": "coding",
                "priority": 1,
                "shortcode": f"WAKE{int(time.time())}",
                "skip_permissions": True,
                "project_context": "general"
            }

            response = requests.post(
                f"{self.base_url}/api/quick-add",
                json=wake_up_data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )

            return response.status_code == 200

        except requests.RequestException as e:
            logger.error(f"Failed to send wake-up task: {e}")
            return False

    def restart_claudequeue(self) -> bool:
        """Restart ClaudeQueue process"""
        try:
            logger.info("🔄 Initiating ClaudeQueue restart for 5-hour limit recovery...")

            # Find and terminate existing ClaudeQueue processes
            if os.name == 'nt':  # Windows
                subprocess.run(['taskkill', '/f', '/im', 'python.exe', '/fi', 'WINDOWTITLE eq ClaudeQueue*'],
                             capture_output=True, check=False)
            else:  # Unix-like
                subprocess.run(['pkill', '-f', 'claudequeue'], capture_output=True, check=False)

            # Wait for cleanup
            time.sleep(5)

            # Start new ClaudeQueue instance
            script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            app_path = os.path.join(script_dir, 'app.py')

            if os.name == 'nt':  # Windows
                subprocess.Popen(['python', app_path], cwd=script_dir, creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:  # Unix-like
                subprocess.Popen(['python3', app_path], cwd=script_dir)

            # Wait for startup
            logger.info("⏳ Waiting for ClaudeQueue to start...")
            for _ in range(20):  # Wait up to 20 seconds
                time.sleep(1)
                if self.check_api_status():
                    logger.info("✅ ClaudeQueue restarted successfully!")

                    # Send wake-up task
                    time.sleep(2)  # Brief pause before sending wake-up
                    if self.send_wake_up_task():
                        logger.info("📨 Wake-up task sent successfully!")

                    return True

            logger.error("❌ ClaudeQueue failed to start after restart")
            return False

        except Exception as e:
            logger.error(f"Failed to restart ClaudeQueue: {e}")
            return False

    def run_monitor(self):
        """Main monitoring loop"""
        logger.info("🔍 Starting ClaudeQueue 5-hour limit monitor...")
        logger.info(f"⚙️ Check interval: {self.check_interval} seconds")

        self.monitoring = True

        while self.monitoring:
            try:
                # Check if ClaudeQueue is running
                if not self.check_api_status():
                    logger.warning("⚠️ ClaudeQueue API not responding")
                    time.sleep(30)  # Wait before next check
                    continue

                # Check for strategic wake-up time (2:01, 7:01, 12:01, 17:01, 21:01)
                if self.is_strategic_wake_up_time():
                    logger.info("🕒 Strategic wake-up time reached!")
                    if self.send_wake_up_task(is_strategic=True):
                        logger.info("📨 Strategic wake-up task sent successfully!")
                    time.sleep(120)  # Wait 2 minutes to avoid duplicate wake-ups
                    continue

                # Check for 5-hour limit
                if self.check_for_5hour_limit():
                    logger.warning("🚨 5-HOUR API LIMIT DETECTED!")

                    # Attempt restart
                    if self.restart_claudequeue():
                        logger.info("✅ Auto-restart completed successfully")
                        # Wait longer after restart
                        time.sleep(self.check_interval * 2)
                    else:
                        logger.error("❌ Auto-restart failed")
                        time.sleep(60)  # Wait before next attempt
                else:
                    # Normal monitoring
                    logger.debug(f"✅ No issues detected at {datetime.now().strftime('%H:%M:%S')}")

                time.sleep(self.check_interval)

            except KeyboardInterrupt:
                logger.info("🛑 Monitor stopped by user")
                break
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                time.sleep(60)  # Wait before retrying

    def stop_monitor(self):
        """Stop the monitoring loop"""
        self.monitoring = False

def main():
    """Run the monitor as a standalone service"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('auto_restart_monitor.log'),
            logging.StreamHandler()
        ]
    )

    monitor = APILimitMonitor(check_interval=300)  # Check every 5 minutes

    try:
        monitor.run_monitor()
    except KeyboardInterrupt:
        print("\\n🛑 Shutting down monitor...")
    finally:
        monitor.stop_monitor()

if __name__ == "__main__":
    main()