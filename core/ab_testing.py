#!/usr/bin/env python3
"""
A/B Testing Framework for ClaudeQueue
Enables empirical testing of different approaches (text expansions, agents, etc.)
"""

import json
import random
import sqlite3
import datetime
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class Variant(Enum):
    """Test variants"""
    A = "A"
    B = "B"
    CONTROL = "control"

@dataclass
class ABTest:
    """A/B Test configuration"""
    test_id: str
    name: str
    description: str
    variants: Dict[str, Dict[str, Any]]  # variant_name -> configuration
    metrics_to_track: List[str]
    created_at: str
    status: str = "active"  # active, completed, cancelled

@dataclass
class TestResult:
    """Results for a single test execution"""
    test_id: str
    task_id: int
    variant: str
    metrics: Dict[str, Any]
    started_at: str
    completed_at: Optional[str]
    success: bool
    error_message: Optional[str] = None

class ABTestManager:
    """Manages A/B testing for ClaudeQueue tasks"""

    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            project_root = Path(__file__).parent.parent
            db_path = project_root / "data" / "claude_queue.db"
        self.db_path = db_path
        self._init_ab_tables()

    def _init_ab_tables(self):
        """Initialize A/B testing tables"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                -- A/B Tests configuration
                CREATE TABLE IF NOT EXISTS ab_tests (
                    test_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    variants TEXT NOT NULL, -- JSON: {"A": {...config...}, "B": {...}}
                    metrics_to_track TEXT, -- JSON: ["time_to_completion", "death_spirals", ...]
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled'))
                );

                -- A/B Test results
                CREATE TABLE IF NOT EXISTS ab_test_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_id TEXT NOT NULL,
                    task_id INTEGER,
                    variant TEXT NOT NULL,
                    metrics TEXT, -- JSON: {"time_to_completion": 123, ...}
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    success BOOLEAN DEFAULT 0,
                    error_message TEXT,

                    FOREIGN KEY (test_id) REFERENCES ab_tests(test_id),
                    FOREIGN KEY (task_id) REFERENCES tasks(id)
                );

                -- Add A/B columns to tasks table if not exists
                PRAGMA table_info(tasks);
            """)

            # Check if ab_test_id column exists in tasks
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(tasks)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'ab_test_id' not in columns:
                cursor.execute("ALTER TABLE tasks ADD COLUMN ab_test_id TEXT")
                cursor.execute("ALTER TABLE tasks ADD COLUMN ab_variant TEXT")
                cursor.execute("ALTER TABLE tasks ADD COLUMN ab_metrics TEXT")  # JSON
                conn.commit()
                logger.info("Added A/B testing columns to tasks table")

    def create_test(self,
                   name: str,
                   description: str,
                   variants: Dict[str, Dict[str, Any]],
                   metrics_to_track: Optional[List[str]] = None) -> str:
        """Create a new A/B test"""

        # Default metrics if none specified
        if metrics_to_track is None:
            metrics_to_track = [
                "time_to_completion",
                "death_spirals_detected",
                "auto_fixes_applied",
                "verification_failures",
                "manual_interventions",
                "discovery_hits",
                "phantom_fixes_caught"
            ]

        # Generate unique test ID
        test_id = f"AB_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(1000, 9999)}"

        test = ABTest(
            test_id=test_id,
            name=name,
            description=description,
            variants=variants,
            metrics_to_track=metrics_to_track,
            created_at=datetime.datetime.now().isoformat(),
            status="active"
        )

        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO ab_tests (test_id, name, description, variants, metrics_to_track, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                test.test_id,
                test.name,
                test.description,
                json.dumps(test.variants),
                json.dumps(test.metrics_to_track),
                test.status
            ))

        logger.info(f"Created A/B test: {test_id} - {name}")
        return test_id

    def assign_variant(self, test_id: str) -> str:
        """Randomly assign a variant for a test"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT variants FROM ab_tests WHERE test_id = ?", (test_id,))
            row = cursor.fetchone()

            if not row:
                raise ValueError(f"Test {test_id} not found")

            variants = json.loads(row[0])
            variant = random.choice(list(variants.keys()))

            logger.info(f"Assigned variant {variant} for test {test_id}")
            return variant

    def track_metric(self, test_id: str, task_id: int, metric_name: str, value: Any):
        """Track a metric for a test execution"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Get existing metrics for this task
            cursor.execute("""
                SELECT ab_metrics FROM tasks WHERE id = ? AND ab_test_id = ?
            """, (task_id, test_id))

            row = cursor.fetchone()
            if row and row[0]:
                metrics = json.loads(row[0])
            else:
                metrics = {}

            # Update metric
            metrics[metric_name] = value
            metrics['last_updated'] = datetime.datetime.now().isoformat()

            # Save back to database
            cursor.execute("""
                UPDATE tasks SET ab_metrics = ? WHERE id = ? AND ab_test_id = ?
            """, (json.dumps(metrics), task_id, test_id))

            logger.debug(f"Tracked metric {metric_name}={value} for task {task_id} in test {test_id}")

    def record_result(self, test_id: str, task_id: int, variant: str,
                     metrics: Dict[str, Any], success: bool, error_message: Optional[str] = None):
        """Record final results for a test execution"""

        result = TestResult(
            test_id=test_id,
            task_id=task_id,
            variant=variant,
            metrics=metrics,
            started_at=metrics.get('started_at', datetime.datetime.now().isoformat()),
            completed_at=datetime.datetime.now().isoformat(),
            success=success,
            error_message=error_message
        )

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO ab_test_results
                (test_id, task_id, variant, metrics, completed_at, success, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                result.test_id,
                result.task_id,
                result.variant,
                json.dumps(result.metrics),
                result.completed_at,
                result.success,
                result.error_message
            ))

        logger.info(f"Recorded result for test {test_id}, task {task_id}, variant {variant}")

    def get_results(self, test_id: str) -> Dict[str, Any]:
        """Get aggregated results for a test"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Get test configuration
            cursor.execute("SELECT * FROM ab_tests WHERE test_id = ?", (test_id,))
            test_row = cursor.fetchone()
            if not test_row:
                raise ValueError(f"Test {test_id} not found")

            # Get all results
            cursor.execute("""
                SELECT variant, metrics, success,
                       julianday(completed_at) - julianday(started_at) as duration_days
                FROM ab_test_results
                WHERE test_id = ?
            """, (test_id,))

            results = cursor.fetchall()

            # Aggregate by variant
            variant_stats = {}
            for variant, metrics_json, success, duration_days in results:
                if variant not in variant_stats:
                    variant_stats[variant] = {
                        'total_runs': 0,
                        'successful_runs': 0,
                        'metrics': {},
                        'durations': []
                    }

                variant_stats[variant]['total_runs'] += 1
                if success:
                    variant_stats[variant]['successful_runs'] += 1

                if duration_days:
                    # Convert to seconds
                    duration_seconds = duration_days * 24 * 60 * 60
                    variant_stats[variant]['durations'].append(duration_seconds)

                # Aggregate metrics
                if metrics_json:
                    metrics = json.loads(metrics_json)
                    for key, value in metrics.items():
                        if key not in variant_stats[variant]['metrics']:
                            variant_stats[variant]['metrics'][key] = []
                        if isinstance(value, (int, float)):
                            variant_stats[variant]['metrics'][key].append(value)

            # Calculate averages
            for variant in variant_stats:
                stats = variant_stats[variant]
                stats['success_rate'] = stats['successful_runs'] / max(stats['total_runs'], 1)

                if stats['durations']:
                    stats['avg_duration'] = sum(stats['durations']) / len(stats['durations'])
                else:
                    stats['avg_duration'] = 0

                # Average each metric
                for metric_name in stats['metrics']:
                    values = stats['metrics'][metric_name]
                    if values:
                        stats['metrics'][metric_name] = {
                            'avg': sum(values) / len(values),
                            'min': min(values),
                            'max': max(values),
                            'count': len(values)
                        }

            return {
                'test_id': test_id,
                'test_name': test_row[1],
                'variants': json.loads(test_row[3]),
                'variant_stats': variant_stats,
                'status': test_row[6]
            }

    def complete_test(self, test_id: str):
        """Mark a test as completed"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE ab_tests SET status = 'completed' WHERE test_id = ?
            """, (test_id,))
        logger.info(f"Completed A/B test {test_id}")

    def get_active_tests(self) -> List[Dict[str, Any]]:
        """Get all active A/B tests"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT test_id, name, description, created_at
                FROM ab_tests
                WHERE status = 'active'
                ORDER BY created_at DESC
            """)

            tests = []
            for row in cursor.fetchall():
                tests.append({
                    'test_id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'created_at': row[3]
                })

            return tests

# Text Expansion Variants for Testing
TEXT_EXPANSION_VARIANTS = {
    "A": {
        "name": "Discovery & Verification Focus",
        "expansion": "Please start planning with COORDINATOR_AGENT using discovery-first protocol to prevent duplicates. Include autonomous verification (auto_verify.py) and death spiral detection. Route to specialists and ensure VERIFICATION_FINISHUP_AGENT confirms all fixes actually work.",
        "focus": ["discovery", "verification", "death_spiral"]
    },
    "B": {
        "name": "Proactive Prevention Focus",
        "expansion": "Plan using COORDINATOR_AGENT with mandatory pre-checks: 1) DISCOVERY_AGENT for existing solutions, 2) death_spiral_engine.py for pattern detection, 3) auto_verify.py for zero-manual verification. End with VERIFICATION_FINISHUP_AGENT to prevent phantom fixes.",
        "focus": ["pre_checks", "pattern_detection", "phantom_prevention"]
    }
}

if __name__ == "__main__":
    # Example usage
    manager = ABTestManager()

    # Create a test for text expansions
    test_id = manager.create_test(
        name="Text Expansion Comparison",
        description="Compare discovery-focused vs prevention-focused text expansions",
        variants=TEXT_EXPANSION_VARIANTS
    )

    print(f"Created A/B test: {test_id}")

    # Simulate assigning variants
    for i in range(10):
        variant = manager.assign_variant(test_id)
        print(f"Task {i+1} assigned variant: {variant}")