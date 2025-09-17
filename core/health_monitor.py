#!/usr/bin/env python3
"""
ClaudeQueue Focus-Preserving Health Monitor
Background health monitoring with system tray notifications and silent logging
"""

import time
import json
import logging
import threading
import requests
import psutil
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
import queue
import subprocess

try:
    import pystray
    from pystray import MenuItem, Icon
    from PIL import Image, ImageDraw
    SYSTEM_TRAY_AVAILABLE = True
except ImportError:
    SYSTEM_TRAY_AVAILABLE = False

logger = logging.getLogger(__name__)

class HealthStatus:
    """Health status levels"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    OFFLINE = "offline"

class HealthMetric:
    """Individual health metric"""
    def __init__(self, name: str, value: Any, status: str, message: str = "", timestamp: datetime = None):
        self.name = name
        self.value = value
        self.status = status
        self.message = message
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> Dict:
        return {
            'name': self.name,
            'value': self.value,
            'status': self.status,
            'message': self.message,
            'timestamp': self.timestamp.isoformat()
        }

class FocusPreservingHealthMonitor:
    """
    Background health monitor that preserves user focus
    - No popup notifications (disruptive)
    - System tray notifications (unobtrusive) for critical issues only
    - Silent logging (background operation)
    - Dashboard integration for viewing health status
    """
    
    def __init__(self, 
                 base_url: str = "http://localhost:7600",
                 check_interval: int = 30,
                 log_file: str = None,
                 enable_system_tray: bool = True):
        
        self.base_url = base_url
        self.check_interval = check_interval
        self.enable_system_tray = enable_system_tray and SYSTEM_TRAY_AVAILABLE
        
        # Setup logging
        self.log_file = Path(log_file) if log_file else Path("data/health_monitor.log")
        self.log_file.parent.mkdir(exist_ok=True)
        
        self.setup_logging()
        
        # Health status tracking
        self.current_status = HealthStatus.OFFLINE
        self.metrics: Dict[str, HealthMetric] = {}
        self.status_history: List[Dict] = []
        self.last_critical_alert = None
        
        # Threading
        self.monitoring = False
        self.monitor_thread = None
        self.notification_queue = queue.Queue()
        
        # System tray
        self.tray_icon = None
        self.tray_thread = None
        
        # Health check thresholds
        self.thresholds = {
            'cpu_usage': {'warning': 80.0, 'critical': 95.0},
            'memory_usage': {'warning': 85.0, 'critical': 95.0},
            'disk_usage': {'warning': 85.0, 'critical': 95.0},
            'response_time': {'warning': 5.0, 'critical': 10.0},
            'queue_backlog': {'warning': 50, 'critical': 100},
            'failed_tasks_ratio': {'warning': 0.1, 'critical': 0.3}  # 10% warning, 30% critical
        }
        
        logger.info("FocusPreservingHealthMonitor initialized")
        logger.info(f"System tray available: {self.enable_system_tray}")
    
    def setup_logging(self):
        """Setup dedicated health monitoring logging"""
        health_logger = logging.getLogger('claudequeue.health')
        health_logger.setLevel(logging.INFO)
        
        # Create file handler
        file_handler = logging.FileHandler(self.log_file)
        file_handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        
        # Avoid duplicate handlers
        if not health_logger.handlers:
            health_logger.addHandler(file_handler)
    
    def create_system_tray_icon(self, status: str = HealthStatus.HEALTHY) -> Image.Image:
        """Create system tray icon based on health status"""
        width = height = 64
        image = Image.new('RGBA', (width, height), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)
        
        # Color based on status
        colors = {
            HealthStatus.HEALTHY: (0, 255, 0),      # Green
            HealthStatus.WARNING: (255, 165, 0),    # Orange
            HealthStatus.CRITICAL: (255, 0, 0),     # Red
            HealthStatus.OFFLINE: (128, 128, 128)   # Gray
        }
        
        color = colors.get(status, colors[HealthStatus.OFFLINE])
        
        # Draw a simple circle
        margin = 8
        draw.ellipse(
            [(margin, margin), (width - margin, height - margin)],
            fill=color,
            outline=(0, 0, 0),
            width=2
        )
        
        # Add "CQ" text
        draw.text((20, 20), "CQ", fill=(255, 255, 255))
        
        return image
    
    def start_system_tray(self):
        """Start system tray icon"""
        if not self.enable_system_tray:
            return
        
        def create_menu():
            return pystray.Menu(
                MenuItem("ClaudeQueue Health", None, enabled=False),
                MenuItem(f"Status: {self.current_status.title()}", None, enabled=False),
                pystray.Menu.SEPARATOR,
                MenuItem("Open Dashboard", self.open_dashboard),
                MenuItem("View Logs", self.open_log_file),
                pystray.Menu.SEPARATOR,
                MenuItem("Exit Monitor", self.stop_monitoring)
            )
        
        try:
            icon_image = self.create_system_tray_icon(self.current_status)
            self.tray_icon = Icon(
                "ClaudeQueue Health Monitor",
                icon_image,
                menu=create_menu()
            )
            
            # Run tray icon in separate thread
            self.tray_thread = threading.Thread(target=self.tray_icon.run, daemon=True)
            self.tray_thread.start()
            
            logger.info("System tray icon started")
        except Exception as e:
            logger.warning(f"Failed to start system tray: {e}")
            self.enable_system_tray = False
    
    def update_system_tray_icon(self, status: str):
        """Update system tray icon to reflect current status"""
        if not self.enable_system_tray or not self.tray_icon:
            return
        
        try:
            new_icon = self.create_system_tray_icon(status)
            self.tray_icon.icon = new_icon
        except Exception as e:
            logger.warning(f"Failed to update system tray icon: {e}")
    
    def open_dashboard(self, icon=None, item=None):
        """Open ClaudeQueue dashboard in browser"""
        try:
            if os.name == 'nt':  # Windows
                os.startfile(self.base_url)
            else:  # Unix-like
                subprocess.Popen(['xdg-open', self.base_url])
        except Exception as e:
            logger.error(f"Failed to open dashboard: {e}")
    
    def open_log_file(self, icon=None, item=None):
        """Open health monitor log file"""
        try:
            if os.name == 'nt':  # Windows
                os.startfile(self.log_file)
            else:  # Unix-like
                subprocess.Popen(['xdg-open', str(self.log_file)])
        except Exception as e:
            logger.error(f"Failed to open log file: {e}")
    
    def check_api_health(self) -> HealthMetric:
        """Check ClaudeQueue API health"""
        try:
            start_time = time.time()
            response = requests.get(f"{self.base_url}/api/status", timeout=10)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                if response_time > self.thresholds['response_time']['critical']:
                    status = HealthStatus.CRITICAL
                    message = f"API responding but slow ({response_time:.2f}s)"
                elif response_time > self.thresholds['response_time']['warning']:
                    status = HealthStatus.WARNING
                    message = f"API response time elevated ({response_time:.2f}s)"
                else:
                    status = HealthStatus.HEALTHY
                    message = f"API responding normally ({response_time:.2f}s)"
                
                return HealthMetric("api_health", response_time, status, message)
            else:
                return HealthMetric("api_health", response.status_code, HealthStatus.CRITICAL,
                                  f"API returned status {response.status_code}")
        
        except requests.Timeout:
            return HealthMetric("api_health", "timeout", HealthStatus.CRITICAL, "API request timeout")
        except requests.ConnectionError:
            return HealthMetric("api_health", "offline", HealthStatus.OFFLINE, "API not responding")
        except Exception as e:
            return HealthMetric("api_health", "error", HealthStatus.CRITICAL, f"API check failed: {e}")
    
    def check_system_resources(self) -> List[HealthMetric]:
        """Check system resource utilization"""
        metrics = []
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent > self.thresholds['cpu_usage']['critical']:
                cpu_status = HealthStatus.CRITICAL
            elif cpu_percent > self.thresholds['cpu_usage']['warning']:
                cpu_status = HealthStatus.WARNING
            else:
                cpu_status = HealthStatus.HEALTHY
            
            metrics.append(HealthMetric("cpu_usage", cpu_percent, cpu_status,
                                      f"CPU usage at {cpu_percent:.1f}%"))
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            if memory_percent > self.thresholds['memory_usage']['critical']:
                memory_status = HealthStatus.CRITICAL
            elif memory_percent > self.thresholds['memory_usage']['warning']:
                memory_status = HealthStatus.WARNING
            else:
                memory_status = HealthStatus.HEALTHY
            
            metrics.append(HealthMetric("memory_usage", memory_percent, memory_status,
                                      f"Memory usage at {memory_percent:.1f}%"))
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            if disk_percent > self.thresholds['disk_usage']['critical']:
                disk_status = HealthStatus.CRITICAL
            elif disk_percent > self.thresholds['disk_usage']['warning']:
                disk_status = HealthStatus.WARNING
            else:
                disk_status = HealthStatus.HEALTHY
            
            metrics.append(HealthMetric("disk_usage", disk_percent, disk_status,
                                      f"Disk usage at {disk_percent:.1f}%"))
            
        except Exception as e:
            metrics.append(HealthMetric("system_resources", "error", HealthStatus.WARNING,
                                      f"Failed to check system resources: {e}"))
        
        return metrics
    
    def check_queue_health(self) -> List[HealthMetric]:
        """Check ClaudeQueue-specific health metrics"""
        metrics = []
        
        try:
            # Get queue status
            response = requests.get(f"{self.base_url}/api/status", timeout=5)
            if response.status_code != 200:
                metrics.append(HealthMetric("queue_health", "api_error", HealthStatus.CRITICAL,
                                          "Cannot retrieve queue status"))
                return metrics
            
            data = response.json()
            
            # Check queue backlog
            total_pending = data.get('pending_tasks', 0)
            if total_pending > self.thresholds['queue_backlog']['critical']:
                backlog_status = HealthStatus.CRITICAL
                backlog_message = f"High task backlog: {total_pending} pending tasks"
            elif total_pending > self.thresholds['queue_backlog']['warning']:
                backlog_status = HealthStatus.WARNING
                backlog_message = f"Elevated task backlog: {total_pending} pending tasks"
            else:
                backlog_status = HealthStatus.HEALTHY
                backlog_message = f"Normal task backlog: {total_pending} pending tasks"
            
            metrics.append(HealthMetric("queue_backlog", total_pending, backlog_status, backlog_message))
            
            # Check recent task failure rate
            try:
                exec_response = requests.get(f"{self.base_url}/api/executions?limit=20", timeout=5)
                if exec_response.status_code == 200:
                    exec_data = exec_response.json()
                    executions = exec_data.get('executions', [])
                    
                    if executions:
                        failed_count = sum(1 for exec in executions if exec.get('exit_code', 0) != 0)
                        failure_ratio = failed_count / len(executions)
                        
                        if failure_ratio > self.thresholds['failed_tasks_ratio']['critical']:
                            failure_status = HealthStatus.CRITICAL
                            failure_message = f"High task failure rate: {failure_ratio:.1%}"
                        elif failure_ratio > self.thresholds['failed_tasks_ratio']['warning']:
                            failure_status = HealthStatus.WARNING
                            failure_message = f"Elevated task failure rate: {failure_ratio:.1%}"
                        else:
                            failure_status = HealthStatus.HEALTHY
                            failure_message = f"Normal task failure rate: {failure_ratio:.1%}"
                        
                        metrics.append(HealthMetric("task_failure_rate", failure_ratio, failure_status, failure_message))
                    else:
                        metrics.append(HealthMetric("task_failure_rate", 0, HealthStatus.HEALTHY, "No recent executions"))
            
            except Exception as e:
                metrics.append(HealthMetric("task_failure_rate", "error", HealthStatus.WARNING,
                                          f"Could not check task failure rate: {e}"))
        
        except Exception as e:
            metrics.append(HealthMetric("queue_health", "error", HealthStatus.CRITICAL,
                                      f"Queue health check failed: {e}"))
        
        return metrics
    
    def perform_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check"""
        health_check_start = time.time()
        
        # Collect all metrics
        all_metrics = []
        
        # API health
        api_metric = self.check_api_health()
        all_metrics.append(api_metric)
        
        # System resources (only if API is responding)
        if api_metric.status != HealthStatus.OFFLINE:
            all_metrics.extend(self.check_system_resources())
            all_metrics.extend(self.check_queue_health())
        
        # Update metrics dictionary
        for metric in all_metrics:
            self.metrics[metric.name] = metric
        
        # Determine overall status
        if any(m.status == HealthStatus.CRITICAL for m in all_metrics):
            overall_status = HealthStatus.CRITICAL
        elif any(m.status == HealthStatus.OFFLINE for m in all_metrics):
            overall_status = HealthStatus.OFFLINE
        elif any(m.status == HealthStatus.WARNING for m in all_metrics):
            overall_status = HealthStatus.WARNING
        else:
            overall_status = HealthStatus.HEALTHY
        
        # Update current status
        previous_status = self.current_status
        self.current_status = overall_status
        
        # Log status change
        if previous_status != overall_status:
            health_logger = logging.getLogger('claudequeue.health')
            health_logger.info(f"Health status changed from {previous_status} to {overall_status}")
        
        # Update system tray icon
        self.update_system_tray_icon(overall_status)
        
        # Check if critical alert should be sent
        self.check_critical_alert(all_metrics)
        
        # Create health check result
        health_check_duration = time.time() - health_check_start
        result = {
            'timestamp': datetime.now().isoformat(),
            'status': overall_status,
            'metrics': [m.to_dict() for m in all_metrics],
            'check_duration': health_check_duration
        }
        
        # Add to history (keep last 100 checks)
        self.status_history.append(result)
        if len(self.status_history) > 100:
            self.status_history.pop(0)
        
        return result
    
    def check_critical_alert(self, metrics: List[HealthMetric]):
        """Check if a critical alert should be sent (unobtrusive)"""
        critical_metrics = [m for m in metrics if m.status == HealthStatus.CRITICAL]
        
        if critical_metrics and self.enable_system_tray:
            # Only send alert if:
            # 1. There are critical metrics
            # 2. No critical alert was sent in the last 10 minutes
            now = datetime.now()
            if (self.last_critical_alert is None or 
                (now - self.last_critical_alert) > timedelta(minutes=10)):
                
                self.send_system_tray_notification(critical_metrics)
                self.last_critical_alert = now
    
    def send_system_tray_notification(self, critical_metrics: List[HealthMetric]):
        """Send unobtrusive system tray notification for critical issues"""
        if not self.enable_system_tray or not self.tray_icon:
            return
        
        try:
            # Create notification message
            issues = [f"• {m.name}: {m.message}" for m in critical_metrics[:3]]  # Limit to 3 issues
            if len(critical_metrics) > 3:
                issues.append(f"• ... and {len(critical_metrics) - 3} more issues")
            
            message = "\\n".join(issues)
            
            # Show notification (non-blocking, unobtrusive)
            self.tray_icon.notify(
                title="ClaudeQueue Critical Alert",
                message=message,
                timeout=10  # Auto-dismiss after 10 seconds
            )
            
            health_logger = logging.getLogger('claudequeue.health')
            health_logger.warning(f"Critical alert sent: {len(critical_metrics)} issues detected")
            
        except Exception as e:
            logger.error(f"Failed to send system tray notification: {e}")
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get current health status for dashboard integration"""
        return {
            'status': self.current_status,
            'metrics': {name: metric.to_dict() for name, metric in self.metrics.items()},
            'last_check': self.status_history[-1] if self.status_history else None,
            'history': self.status_history[-10:],  # Last 10 checks
            'monitoring': self.monitoring
        }
    
    def start_monitoring(self):
        """Start background health monitoring"""
        if self.monitoring:
            logger.warning("Health monitoring already running")
            return
        
        self.monitoring = True
        
        # Start system tray
        if self.enable_system_tray:
            self.start_system_tray()
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        logger.info("Focus-preserving health monitoring started")
        logger.info(f"Check interval: {self.check_interval} seconds")
        logger.info(f"Log file: {self.log_file}")
    
    def _monitor_loop(self):
        """Main monitoring loop (runs in background thread)"""
        health_logger = logging.getLogger('claudequeue.health')
        health_logger.info("Health monitoring loop started")
        
        while self.monitoring:
            try:
                # Perform health check
                result = self.perform_health_check()
                
                # Log health status (silent logging)
                health_logger.info(f"Health check completed - Status: {result['status']}")
                
                # Log any warnings or critical issues
                for metric in result['metrics']:
                    if metric['status'] in [HealthStatus.WARNING, HealthStatus.CRITICAL]:
                        health_logger.warning(f"{metric['name']}: {metric['message']}")
                
                # Wait for next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                health_logger.error(f"Health monitoring error: {e}")
                time.sleep(60)  # Wait longer on error
        
        health_logger.info("Health monitoring loop stopped")
    
    def stop_monitoring(self, icon=None, item=None):
        """Stop health monitoring"""
        self.monitoring = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        if self.tray_icon:
            self.tray_icon.stop()
        
        logger.info("Focus-preserving health monitoring stopped")

def main():
    """Run health monitor as standalone service"""
    import argparse
    
    parser = argparse.ArgumentParser(description="ClaudeQueue Focus-Preserving Health Monitor")
    parser.add_argument("--url", default="http://localhost:7600", help="ClaudeQueue base URL")
    parser.add_argument("--interval", type=int, default=30, help="Check interval in seconds")
    parser.add_argument("--log-file", default="data/health_monitor.log", help="Log file path")
    parser.add_argument("--no-tray", action="store_true", help="Disable system tray icon")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(args.log_file),
            logging.StreamHandler()
        ]
    )
    
    # Create and start monitor
    monitor = FocusPreservingHealthMonitor(
        base_url=args.url,
        check_interval=args.interval,
        log_file=args.log_file,
        enable_system_tray=not args.no_tray
    )
    
    try:
        monitor.start_monitoring()
        
        # Keep main thread alive
        while monitor.monitoring:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\\nStopping health monitor...")
    finally:
        monitor.stop_monitoring()

if __name__ == "__main__":
    main()