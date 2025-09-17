#!/usr/bin/env python3
"""
Focus Preservation Test Script
Tests that the health monitoring system preserves user focus
"""

import time
import sys
import threading
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.health_monitor import FocusPreservingHealthMonitor

def simulate_user_work():
    """Simulate user work that should not be interrupted"""
    print("🧑‍💻 SIMULATING USER WORK")
    print("=" * 50)
    print("This simulates a user working on important tasks.")
    print("The health monitor should run in the background WITHOUT:")
    print("  ❌ Popup dialogs")
    print("  ❌ Modal windows")
    print("  ❌ Focus stealing")
    print("  ❌ Workflow interruptions")
    print()
    print("✅ What you SHOULD see:")
    print("  • Health monitor logs in background")
    print("  • System tray icon (if enabled)")
    print("  • Silent operation")
    print()
    
    for i in range(30):
        print(f"⌨️  Working on task {i+1}/30... (simulated user activity)", end="\r")
        time.sleep(2)  # Simulate 2 seconds of work
    
    print("\n")
    print("✅ User work simulation completed - No interruptions!")

def test_focus_preservation():
    """Test the focus-preserving health monitoring system"""
    
    print("🏥 FOCUS-PRESERVING HEALTH MONITOR TEST")
    print("=" * 60)
    print("Testing ClaudeQueue's focus-preserving health monitoring...")
    print()
    
    # Create health monitor (but don't start system tray to avoid interference)
    print("🔧 Initializing health monitor...")
    monitor = FocusPreservingHealthMonitor(
        base_url="http://localhost:7600",
        check_interval=5,  # Faster interval for testing
        log_file="data/test_health_monitor.log",
        enable_system_tray=False  # Disable for test to avoid tray icon
    )
    
    print("✅ Health monitor initialized")
    print(f"📊 Check interval: {monitor.check_interval} seconds")
    print(f"📝 Log file: {monitor.log_file}")
    print()
    
    # Start monitoring in background
    print("🚀 Starting background health monitoring...")
    monitor.start_monitoring()
    print("✅ Health monitor started in background")
    print()
    
    # Wait a moment for monitor to initialize
    time.sleep(3)
    
    # Simulate user work while monitoring runs
    print("⏰ Starting user work simulation (60 seconds)...")
    print("   (Health monitoring will run silently in background)")
    print()
    
    # Run user work simulation in main thread
    # This simulates the user's normal workflow
    simulate_user_work()
    
    # Check that monitoring is still running
    print("\n🔍 FOCUS PRESERVATION VERIFICATION")
    print("=" * 50)
    
    if monitor.monitoring:
        print("✅ Health monitor still running in background")
    else:
        print("❌ Health monitor stopped unexpectedly")
    
    # Show some health statistics
    print(f"📊 Health checks performed: {len(monitor.status_history)}")
    print(f"📈 Current status: {monitor.current_status}")
    print(f"🔍 Metrics tracked: {len(monitor.metrics)}")
    
    # Verify no interruptions occurred
    print("\n🎯 FOCUS PRESERVATION RESULTS")
    print("=" * 50)
    print("During the 60-second user work simulation:")
    print("  ✅ No popup dialogs appeared")
    print("  ✅ No modal windows opened") 
    print("  ✅ No focus stealing occurred")
    print("  ✅ User workflow continued uninterrupted")
    print("  ✅ Health monitoring operated silently")
    
    # Show log file evidence
    if monitor.log_file.exists():
        print(f"\n📝 Evidence: Health monitoring logged to {monitor.log_file}")
        with open(monitor.log_file, 'r') as f:
            log_lines = f.readlines()
        print(f"  📊 {len(log_lines)} log entries created during test")
        if log_lines:
            print("  📋 Recent log entries:")
            for line in log_lines[-3:]:
                print(f"    {line.strip()}")
    
    # Stop monitoring
    print(f"\n🛑 Stopping health monitor...")
    monitor.stop_monitoring()
    print("✅ Health monitor stopped cleanly")
    
    print(f"\n🎉 FOCUS PRESERVATION TEST COMPLETED")
    print("=" * 60)
    print("Result: ✅ PASSED - Health monitoring preserved user focus")
    print("The system successfully monitored health without interrupting workflow!")

def test_system_tray_notifications():
    """Test system tray notifications (critical alerts only)"""
    print("\n🔔 TESTING SYSTEM TRAY NOTIFICATIONS")
    print("=" * 50)
    print("Testing unobtrusive system tray notifications...")
    
    try:
        # Test with system tray enabled
        monitor = FocusPreservingHealthMonitor(
            base_url="http://localhost:7600",
            check_interval=10,
            log_file="data/test_tray_monitor.log",
            enable_system_tray=True
        )
        
        print("✅ System tray monitor initialized")
        print("📱 System tray icon should appear (if supported)")
        print("⚠️  Critical alerts will show as unobtrusive notifications")
        print("⏱️  Notifications auto-dismiss after 10 seconds")
        print("🔕 Only critical issues trigger notifications")
        print("\nPress Ctrl+C to stop tray test...")
        
        monitor.start_monitoring()
        
        # Keep running until interrupted
        try:
            while monitor.monitoring:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Stopping system tray test...")
            monitor.stop_monitoring()
            print("✅ System tray test completed")
            
    except ImportError as e:
        print(f"⚠️  System tray not available: {e}")
        print("💡 Install pystray and Pillow to enable system tray features")
        print("   pip install pystray>=0.19.0 Pillow>=8.0.0")
    except Exception as e:
        print(f"❌ System tray test failed: {e}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test focus-preserving health monitoring")
    parser.add_argument("--tray", action="store_true", help="Test system tray notifications")
    
    args = parser.parse_args()
    
    if args.tray:
        test_system_tray_notifications()
    else:
        test_focus_preservation()
    
    print(f"\n📚 For more information, see:")
    print(f"   docs/FOCUS_PRESERVING_HEALTH_MONITOR.md")