#!/usr/bin/env python3
"""
Metrics Collection for A/B Testing
Integrates with existing verification and monitoring systems
"""

import time
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from threading import Lock

# Import existing monitoring systems
import sys
sys.path.append(str(Path(__file__).parent.parent))

from core.death_spiral_engine import DeathSpiralEngine
from core.auto_recovery import AutoRecoveryEngine
from core.frustration_detector import FrustrationDetector
from core.phantom_fix_detector import PhantomFixDetector

logger = logging.getLogger(__name__)

class ABMetricsCollector:
    """Collects metrics for A/B test execution"""

    def __init__(self, test_id: str, task_id: int, variant: str):
        self.test_id = test_id
        self.task_id = task_id
        self.variant = variant
        self.metrics = {
            'test_id': test_id,
            'task_id': task_id,
            'variant': variant,
            'started_at': datetime.now().isoformat(),
            'completed_at': None,

            # Time metrics
            'time_to_completion': None,
            'time_in_planning': 0,
            'time_in_execution': 0,
            'time_in_verification': 0,

            # Death spiral metrics
            'death_spirals_detected': 0,
            'death_spiral_severity': [],
            'iteration_count': 0,
            'repeated_approaches': 0,

            # Auto-recovery metrics
            'auto_fixes_applied': 0,
            'auto_fixes_successful': 0,
            'auto_fixes_failed': 0,
            'recovery_patterns_used': [],

            # Verification metrics
            'verification_failures': 0,
            'verification_passes': 0,
            'syntax_errors': 0,
            'import_errors': 0,
            'test_failures': 0,

            # Discovery metrics
            'discovery_hits': 0,
            'existing_solutions_found': [],
            'duplicates_prevented': 0,

            # Phantom fix metrics
            'phantom_fixes_caught': 0,
            'false_success_claims': 0,

            # User intervention metrics
            'manual_interventions': 0,
            'user_corrections': 0,
            'frustration_events': 0,

            # Command metrics
            'total_commands': 0,
            'unique_commands': 0,
            'failed_commands': 0
        }

        self.start_time = time.time()
        self._lock = Lock()

        # Initialize monitoring engines
        self.death_spiral = DeathSpiralEngine()
        self.auto_recovery = AutoRecoveryEngine()
        self.frustration_detector = FrustrationDetector()
        self.phantom_detector = PhantomFixDetector()

    def track_time_metric(self, phase: str, duration: float):
        """Track time spent in different phases"""
        with self._lock:
            if phase == "planning":
                self.metrics['time_in_planning'] += duration
            elif phase == "execution":
                self.metrics['time_in_execution'] += duration
            elif phase == "verification":
                self.metrics['time_in_verification'] += duration

    def track_death_spiral(self, severity: str = "low", details: Optional[Dict] = None):
        """Track death spiral detection"""
        with self._lock:
            self.metrics['death_spirals_detected'] += 1
            self.metrics['death_spiral_severity'].append(severity)

            if details:
                self.metrics['iteration_count'] = details.get('iterations', 0)
                self.metrics['repeated_approaches'] = details.get('repeated_approaches', 0)

            logger.info(f"Death spiral detected for {self.variant}: severity={severity}")

    def track_auto_recovery(self, pattern: str, success: bool):
        """Track auto-recovery attempts"""
        with self._lock:
            self.metrics['auto_fixes_applied'] += 1

            if success:
                self.metrics['auto_fixes_successful'] += 1
            else:
                self.metrics['auto_fixes_failed'] += 1

            if pattern not in self.metrics['recovery_patterns_used']:
                self.metrics['recovery_patterns_used'].append(pattern)

            logger.info(f"Auto-recovery for {self.variant}: pattern={pattern}, success={success}")

    def track_verification(self, result: str, error_type: Optional[str] = None):
        """Track verification results"""
        with self._lock:
            if result == "pass":
                self.metrics['verification_passes'] += 1
            else:
                self.metrics['verification_failures'] += 1

                if error_type == "syntax":
                    self.metrics['syntax_errors'] += 1
                elif error_type == "import":
                    self.metrics['import_errors'] += 1
                elif error_type == "test":
                    self.metrics['test_failures'] += 1

    def track_discovery(self, found_existing: bool, solution_description: Optional[str] = None):
        """Track discovery results"""
        with self._lock:
            if found_existing:
                self.metrics['discovery_hits'] += 1
                if solution_description:
                    self.metrics['existing_solutions_found'].append(solution_description)
                self.metrics['duplicates_prevented'] += 1

            logger.info(f"Discovery for {self.variant}: found_existing={found_existing}")

    def track_phantom_fix(self, caught: bool = True):
        """Track phantom fix detection"""
        with self._lock:
            if caught:
                self.metrics['phantom_fixes_caught'] += 1
            self.metrics['false_success_claims'] += 1

            logger.info(f"Phantom fix for {self.variant}: caught={caught}")

    def track_user_intervention(self, intervention_type: str = "manual"):
        """Track when user needs to intervene"""
        with self._lock:
            self.metrics['manual_interventions'] += 1

            if intervention_type == "correction":
                self.metrics['user_corrections'] += 1
            elif intervention_type == "frustration":
                self.metrics['frustration_events'] += 1

    def track_command(self, command: str, success: bool):
        """Track command execution"""
        with self._lock:
            self.metrics['total_commands'] += 1

            if not success:
                self.metrics['failed_commands'] += 1

    def finalize(self, success: bool = True) -> Dict[str, Any]:
        """Finalize metrics collection"""
        with self._lock:
            end_time = time.time()
            self.metrics['completed_at'] = datetime.now().isoformat()
            self.metrics['time_to_completion'] = end_time - self.start_time
            self.metrics['success'] = success

            # Calculate unique commands (would need command history)
            # For now, estimate based on total
            self.metrics['unique_commands'] = min(
                self.metrics['total_commands'],
                int(self.metrics['total_commands'] * 0.7)  # Rough estimate
            )

            logger.info(f"Finalized metrics for {self.variant}: success={success}, time={self.metrics['time_to_completion']:.2f}s")

        return self.metrics

    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot"""
        with self._lock:
            return self.metrics.copy()

    def integrate_with_verification(self, verification_results: Dict):
        """Integrate results from auto_verify.py"""
        if verification_results.get('overall_success'):
            self.track_verification("pass")
        else:
            self.track_verification("fail")

            # Track specific errors
            for error in verification_results.get('errors', []):
                if 'syntax' in error.lower():
                    self.track_verification("fail", "syntax")
                elif 'import' in error.lower():
                    self.track_verification("fail", "import")

        # Track auto-fixes
        for fix in verification_results.get('auto_fixed', []):
            self.track_auto_recovery(fix, True)

    def integrate_with_death_spiral_detection(self, session_data: Dict):
        """Integrate with death spiral engine"""
        if session_data.get('death_spiral_detected'):
            self.track_death_spiral(
                severity=session_data.get('severity', 'medium'),
                details={
                    'iterations': session_data.get('total_iterations', 0),
                    'repeated_approaches': session_data.get('repeated_commands', 0)
                }
            )

    def compare_variants(self, other_collector: 'ABMetricsCollector') -> Dict[str, Any]:
        """Compare metrics between two variants"""
        comparison = {
            'variant_a': self.variant,
            'variant_b': other_collector.variant,
            'metrics_comparison': {}
        }

        # Compare key metrics
        key_metrics = [
            'time_to_completion',
            'death_spirals_detected',
            'auto_fixes_applied',
            'verification_failures',
            'discovery_hits',
            'phantom_fixes_caught',
            'manual_interventions'
        ]

        for metric in key_metrics:
            a_value = self.metrics.get(metric, 0)
            b_value = other_collector.metrics.get(metric, 0)

            if isinstance(a_value, (int, float)) and isinstance(b_value, (int, float)):
                if a_value == 0 and b_value == 0:
                    winner = "tie"
                elif a_value == 0:
                    winner = self.variant
                elif b_value == 0:
                    winner = other_collector.variant
                else:
                    # For most metrics, lower is better
                    if metric in ['discovery_hits', 'auto_fixes_successful', 'verification_passes']:
                        # For these, higher is better
                        winner = self.variant if a_value > b_value else other_collector.variant
                    else:
                        winner = self.variant if a_value < b_value else other_collector.variant

                comparison['metrics_comparison'][metric] = {
                    self.variant: a_value,
                    other_collector.variant: b_value,
                    'winner': winner,
                    'difference': abs(a_value - b_value)
                }

        return comparison


class MetricsAggregator:
    """Aggregates metrics across multiple test runs"""

    def __init__(self):
        self.collectors = {}  # task_id -> ABMetricsCollector

    def create_collector(self, test_id: str, task_id: int, variant: str) -> ABMetricsCollector:
        """Create a new metrics collector for a task"""
        collector = ABMetricsCollector(test_id, task_id, variant)
        self.collectors[task_id] = collector
        return collector

    def get_collector(self, task_id: int) -> Optional[ABMetricsCollector]:
        """Get collector for a task"""
        return self.collectors.get(task_id)

    def aggregate_by_variant(self, test_id: str) -> Dict[str, Dict[str, Any]]:
        """Aggregate metrics by variant for a test"""
        variant_metrics = {}

        for task_id, collector in self.collectors.items():
            if collector.test_id != test_id:
                continue

            variant = collector.variant
            if variant not in variant_metrics:
                variant_metrics[variant] = {
                    'count': 0,
                    'total_time': 0,
                    'total_death_spirals': 0,
                    'total_auto_fixes': 0,
                    'total_interventions': 0,
                    'success_count': 0
                }

            metrics = collector.get_current_metrics()
            variant_metrics[variant]['count'] += 1

            if metrics.get('time_to_completion'):
                variant_metrics[variant]['total_time'] += metrics['time_to_completion']

            variant_metrics[variant]['total_death_spirals'] += metrics.get('death_spirals_detected', 0)
            variant_metrics[variant]['total_auto_fixes'] += metrics.get('auto_fixes_applied', 0)
            variant_metrics[variant]['total_interventions'] += metrics.get('manual_interventions', 0)

            if metrics.get('success'):
                variant_metrics[variant]['success_count'] += 1

        # Calculate averages
        for variant, stats in variant_metrics.items():
            count = max(stats['count'], 1)
            stats['avg_time'] = stats['total_time'] / count
            stats['avg_death_spirals'] = stats['total_death_spirals'] / count
            stats['avg_auto_fixes'] = stats['total_auto_fixes'] / count
            stats['avg_interventions'] = stats['total_interventions'] / count
            stats['success_rate'] = stats['success_count'] / count

        return variant_metrics


# Global metrics aggregator
metrics_aggregator = MetricsAggregator()

if __name__ == "__main__":
    # Example usage
    collector_a = ABMetricsCollector("test_123", 1, "A")
    collector_b = ABMetricsCollector("test_123", 2, "B")

    # Simulate metrics collection
    collector_a.track_death_spiral("medium")
    collector_a.track_auto_recovery("import_fix", True)
    collector_a.track_verification("pass")

    collector_b.track_death_spiral("high")
    collector_b.track_death_spiral("low")
    collector_b.track_verification("fail", "syntax")
    collector_b.track_manual_intervention()

    # Finalize and compare
    collector_a.finalize(success=True)
    collector_b.finalize(success=False)

    comparison = collector_a.compare_variants(collector_b)
    print(json.dumps(comparison, indent=2))