#!/usr/bin/env python3
"""
ClaudeQueue Activity Pattern Learning System
Created: September 2025

Purpose: Learn user activity patterns to optimize task scheduling
Simplified version for new ClaudeQueue structure

Dependencies:
- psutil (for system monitoring)
- datetime (for time-based patterns)
"""

import datetime
import json
import threading
import time
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
from collections import defaultdict

logger = logging.getLogger(__name__)

class ActivityPattern:
    """Simple activity pattern tracker"""
    
    def __init__(self, db=None):
        self.db = db
        self.patterns = defaultdict(list)
        self.monitoring = False
        self.monitor_thread = None
    
    def start_monitoring(self):
        """Start activity monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("Activity pattern monitoring started")
    
    def stop_monitoring(self):
        """Stop activity monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("Activity pattern monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                self._record_activity_snapshot()
                time.sleep(300)  # Record every 5 minutes
            except Exception as e:
                logger.error(f"Error in activity monitoring: {e}")
                time.sleep(60)  # Wait a minute before retrying
    
    def _record_activity_snapshot(self):
        """Record current activity snapshot"""
        try:
            now = datetime.datetime.now()
            hour = now.hour
            day_of_week = now.weekday()
            
            # Simple time-based patterns
            if hour >= 9 and hour <= 17:
                pattern_key = f"work_hours_{day_of_week}"
            elif hour >= 18 and hour <= 22:
                pattern_key = f"evening_{day_of_week}"
            else:
                pattern_key = f"off_hours_{day_of_week}"
            
            self.patterns[pattern_key].append(now.isoformat())
            
            # Store in database if available
            if self.db:
                self._store_pattern(pattern_key, now)
                
        except Exception as e:
            logger.warning(f"Error recording activity snapshot: {e}")
    
    def _store_pattern(self, pattern_key: str, timestamp: datetime.datetime):
        """Store pattern in database"""
        try:
            with self.db.get_connection() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO activity_patterns (
                        pattern_type, pattern_key, pattern_data, last_updated, last_triggered
                    ) VALUES (?, ?, ?, ?, ?)
                """, (
                    'time_of_day', pattern_key, 
                    json.dumps({'last_seen': timestamp.isoformat()}),
                    timestamp.isoformat(), timestamp.isoformat()
                ))
        except Exception as e:
            logger.warning(f"Error storing pattern: {e}")
    
    def get_best_execution_time(self, preferred_hour: int = None) -> datetime.datetime:
        """Get recommended execution time based on patterns"""
        now = datetime.datetime.now()
        
        if preferred_hour is not None:
            # Use preferred hour
            next_run = now.replace(hour=preferred_hour, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += datetime.timedelta(days=1)
            return next_run
        
        # Default to next work hour
        if now.hour < 9:
            return now.replace(hour=9, minute=0, second=0, microsecond=0)
        elif now.hour >= 17:
            next_day = now + datetime.timedelta(days=1)
            return next_day.replace(hour=9, minute=0, second=0, microsecond=0)
        else:
            # Execute in next hour during work time
            return now.replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=1)
    
    def suggest_optimal_schedule(self, task_type: str = 'general') -> Dict[str, Any]:
        """Suggest optimal schedule for a task type"""
        return {
            'recommended_time': self.get_best_execution_time(),
            'confidence': 0.5,
            'reasoning': f"Based on general work hour patterns for {task_type} tasks"
        }

# Global pattern learner instance
_pattern_learner = None

def get_pattern_learner(db=None):
    """Get singleton pattern learner instance"""
    global _pattern_learner
    if _pattern_learner is None:
        _pattern_learner = ActivityPattern(db)
    return _pattern_learner