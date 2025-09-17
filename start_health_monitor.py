#!/usr/bin/env python3
"""
ClaudeQueue Focus-Preserving Health Monitor Startup
Standalone script to run the health monitor independently
"""

import sys
import os
import argparse
import logging
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.health_monitor import FocusPreservingHealthMonitor

def setup_logging(log_level: str = "INFO", log_file: str = None):
    """Setup logging configuration"""
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    handlers = [logging.StreamHandler()]
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="ClaudeQueue Focus-Preserving Health Monitor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic monitoring with system tray
  python start_health_monitor.py
  
  # Monitor with custom interval and no system tray
  python start_health_monitor.py --interval 60 --no-tray
  
  # Monitor with custom ClaudeQueue URL
  python start_health_monitor.py --url http://localhost:8080
  
  # Run with debug logging
  python start_health_monitor.py --log-level DEBUG
        """
    )
    
    parser.add_argument(
        "--url",
        default="http://localhost:7600",
        help="ClaudeQueue base URL (default: http://localhost:7600)"
    )
    
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Health check interval in seconds (default: 30)"
    )
    
    parser.add_argument(
        "--log-file",
        default="data/health_monitor.log",
        help="Log file path (default: data/health_monitor.log)"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    
    parser.add_argument(
        "--no-tray",
        action="store_true",
        help="Disable system tray icon"
    )
    
    parser.add_argument(
        "--daemon",
        action="store_true",
        help="Run as background daemon (no console output)"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    if args.daemon:
        # Only log to file when running as daemon
        setup_logging(args.log_level, args.log_file)
    else:
        setup_logging(args.log_level, args.log_file)
    
    logger = logging.getLogger(__name__)
    
    # Print startup information
    if not args.daemon:
        print("=" * 60)
        print("ClaudeQueue Focus-Preserving Health Monitor")
        print("=" * 60)
        print(f"Monitoring URL: {args.url}")
        print(f"Check interval: {args.interval} seconds")
        print(f"Log file: {args.log_file}")
        print(f"System tray: {'Disabled' if args.no_tray else 'Enabled'}")
        print(f"Log level: {args.log_level}")
        print()
        print("Features:")
        print("  * Silent background monitoring")
        print("  * Unobtrusive system tray notifications")
        print("  * Focus-preserving (no popups)")
        print("  * Dashboard integration ready")
        print("  * Hansen Health ecosystem compatible")
        print()
        print("Press Ctrl+C to stop monitoring...")
        print("=" * 60)
    
    # Ensure data directory exists
    data_dir = Path(args.log_file).parent
    data_dir.mkdir(exist_ok=True)
    
    # Create health monitor
    try:
        monitor = FocusPreservingHealthMonitor(
            base_url=args.url,
            check_interval=args.interval,
            log_file=args.log_file,
            enable_system_tray=not args.no_tray
        )
        
        logger.info("Starting focus-preserving health monitor...")
        monitor.start_monitoring()
        
        # Keep main thread alive
        try:
            while monitor.monitoring:
                time.sleep(1)
        except KeyboardInterrupt:
            if not args.daemon:
                print("\\nShutdown requested by user...")
            logger.info("Shutdown requested by user")
        
    except Exception as e:
        logger.error(f"Failed to start health monitor: {e}")
        if not args.daemon:
            print(f"Error: {e}")
        sys.exit(1)
    
    finally:
        try:
            monitor.stop_monitoring()
            if not args.daemon:
                print("Health monitor stopped successfully")
            logger.info("Health monitor stopped")
        except:
            pass

if __name__ == "__main__":
    main()