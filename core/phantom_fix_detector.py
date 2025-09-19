#!/usr/bin/env python3
"""
Phantom Fix Detector - Detects When Agents Report Success But Nothing Changes
Critical for preventing death spirals where agents claim fixes but problems persist
"""

import os
import subprocess
import hashlib
import json
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class SystemSnapshot:
    """Snapshot of system state for comparison"""
    timestamp: str
    file_hashes: Dict[str, str]
    process_states: Dict[str, bool]
    network_ports: Set[int]
    service_responses: Dict[str, str]
    error_logs: List[str]

@dataclass
class PhantomFixEvent:
    """Record of detected phantom fix"""
    timestamp: str
    agent_claim: str
    expected_change: str
    actual_change: str
    confidence: float
    iteration_count: int
    time_wasted: int

class PhantomFixDetector:
    """Detects when agents report success but system state doesn't change"""

    def __init__(self):
        self.snapshots = {}
        self.phantom_fixes = []
        self.watch_paths = [
            "C:/Users/julia/OneDrive/Julian/PycharmProjects",
            "C:/Users/julia/.claude/agents"
        ]
        self.critical_services = {
            "ClaudeQueue": "http://localhost:7600",
            "HansenHealth": "http://localhost:8080",
            "HomeAssistant": "http://localhost:8123"
        }

    def create_snapshot(self, label: str = None) -> SystemSnapshot:
        """Create comprehensive system snapshot"""
        timestamp = datetime.now().isoformat()

        # File system state
        file_hashes = self._get_file_hashes()

        # Process states
        process_states = self._get_process_states()

        # Network state
        network_ports = self._get_active_ports()

        # Service responses
        service_responses = self._get_service_responses()

        # Recent error logs
        error_logs = self._get_recent_errors()

        snapshot = SystemSnapshot(
            timestamp=timestamp,
            file_hashes=file_hashes,
            process_states=process_states,
            network_ports=network_ports,
            service_responses=service_responses,
            error_logs=error_logs
        )

        if label:
            self.snapshots[label] = snapshot

        return snapshot

    def detect_phantom_fix(self,
                          before_snapshot: SystemSnapshot,
                          after_snapshot: SystemSnapshot,
                          agent_claim: str,
                          expected_changes: List[str]) -> Optional[PhantomFixEvent]:
        """
        Detect if agent claimed success but no meaningful change occurred

        Args:
            before_snapshot: System state before agent action
            after_snapshot: System state after agent action
            agent_claim: What the agent claimed to fix
            expected_changes: List of expected system changes

        Returns:
            PhantomFixEvent if phantom fix detected, None otherwise
        """

        # Calculate actual changes
        actual_changes = self._compare_snapshots(before_snapshot, after_snapshot)

        # Check if expected changes occurred
        phantom_indicators = []

        # 1. No file changes when file modifications expected
        if any("file" in change.lower() for change in expected_changes):
            if not actual_changes.get("files_changed"):
                phantom_indicators.append("Expected file changes but no files modified")

        # 2. No service state changes when service fixes expected
        if any("service" in change.lower() or "server" in change.lower() for change in expected_changes):
            if not actual_changes.get("services_changed"):
                phantom_indicators.append("Expected service changes but services unchanged")

        # 3. Same errors still present after "fix"
        if actual_changes.get("persistent_errors"):
            phantom_indicators.append(f"Same errors still present: {actual_changes['persistent_errors']}")

        # 4. No network state changes when connectivity fixes expected
        if any("connection" in change.lower() or "port" in change.lower() for change in expected_changes):
            if not actual_changes.get("network_changed"):
                phantom_indicators.append("Expected network changes but network state unchanged")

        # 5. Service still returning same error responses
        if actual_changes.get("same_error_responses"):
            phantom_indicators.append(f"Services still returning errors: {actual_changes['same_error_responses']}")

        # Calculate confidence of phantom fix
        confidence = len(phantom_indicators) / max(len(expected_changes), 1)

        if confidence > 0.5:  # More than half the expected changes didn't occur
            return PhantomFixEvent(
                timestamp=datetime.now().isoformat(),
                agent_claim=agent_claim,
                expected_change="; ".join(expected_changes),
                actual_change=json.dumps(actual_changes),
                confidence=confidence,
                iteration_count=0,  # Set by caller
                time_wasted=0  # Set by caller
            )

        return None

    def _get_file_hashes(self) -> Dict[str, str]:
        """Get MD5 hashes of important files"""
        file_hashes = {}

        for watch_path in self.watch_paths:
            if not os.path.exists(watch_path):
                continue

            for root, dirs, files in os.walk(watch_path):
                # Skip unimportant directories
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__', 'node_modules']]

                for file in files:
                    if file.endswith(('.py', '.js', '.html', '.css', '.json', '.md', '.yaml', '.yml')):
                        file_path = os.path.join(root, file)
                        try:
                            with open(file_path, 'rb') as f:
                                file_hash = hashlib.md5(f.read()).hexdigest()
                                rel_path = os.path.relpath(file_path, watch_path)
                                file_hashes[rel_path] = file_hash
                        except (OSError, IOError):
                            continue

        return file_hashes

    def _get_process_states(self) -> Dict[str, bool]:
        """Check if critical processes are running"""
        process_states = {}

        try:
            result = subprocess.run(['tasklist'], capture_output=True, text=True)
            running_processes = result.stdout.lower()

            process_states['python'] = 'python' in running_processes
            process_states['node'] = 'node' in running_processes
            process_states['nginx'] = 'nginx' in running_processes

        except Exception as e:
            logger.warning(f"Failed to get process states: {e}")

        return process_states

    def _get_active_ports(self) -> Set[int]:
        """Get list of active network ports"""
        active_ports = set()

        try:
            result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        address = parts[1]
                        if ':' in address:
                            port_str = address.split(':')[-1]
                            try:
                                port = int(port_str)
                                active_ports.add(port)
                            except ValueError:
                                continue
        except Exception as e:
            logger.warning(f"Failed to get active ports: {e}")

        return active_ports

    def _get_service_responses(self) -> Dict[str, str]:
        """Get HTTP responses from critical services"""
        service_responses = {}

        for service_name, url in self.critical_services.items():
            try:
                import requests
                response = requests.get(url, timeout=5)
                service_responses[service_name] = f"{response.status_code}:{response.text[:100]}"
            except Exception as e:
                service_responses[service_name] = f"ERROR:{str(e)[:100]}"

        return service_responses

    def _get_recent_errors(self) -> List[str]:
        """Get recent error log entries"""
        error_logs = []

        # Check common log locations
        log_paths = [
            "C:/Users/julia/OneDrive/Julian/PycharmProjects/ClaudeQueue/logs",
            "C:/Users/julia/OneDrive/Julian/PycharmProjects/HansenHealth/logs",
            "C:/temp/logs"
        ]

        cutoff_time = datetime.now() - timedelta(minutes=5)

        for log_dir in log_paths:
            if not os.path.exists(log_dir):
                continue

            for log_file in os.listdir(log_dir):
                if log_file.endswith('.log'):
                    log_path = os.path.join(log_dir, log_file)
                    try:
                        mod_time = datetime.fromtimestamp(os.path.getmtime(log_path))
                        if mod_time > cutoff_time:
                            with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                                lines = f.readlines()[-50:]  # Last 50 lines
                                for line in lines:
                                    if any(keyword in line.upper() for keyword in ['ERROR', 'EXCEPTION', 'CRITICAL']):
                                        error_logs.append(line.strip())
                    except Exception:
                        continue

        return error_logs[-20:]  # Return last 20 errors

    def _compare_snapshots(self, before: SystemSnapshot, after: SystemSnapshot) -> Dict:
        """Compare two snapshots and return differences"""
        changes = {
            "files_changed": [],
            "services_changed": [],
            "network_changed": False,
            "persistent_errors": [],
            "same_error_responses": [],
            "new_errors": []
        }

        # File changes
        for file_path, after_hash in after.file_hashes.items():
            before_hash = before.file_hashes.get(file_path)
            if before_hash != after_hash:
                changes["files_changed"].append(file_path)

        # New files
        for file_path in after.file_hashes:
            if file_path not in before.file_hashes:
                changes["files_changed"].append(f"NEW:{file_path}")

        # Service changes
        for service, after_response in after.service_responses.items():
            before_response = before.service_responses.get(service, "")
            if before_response != after_response:
                changes["services_changed"].append(f"{service}: {before_response} -> {after_response}")

        # Network changes
        if before.network_ports != after.network_ports:
            changes["network_changed"] = True

        # Persistent errors (same errors in both snapshots)
        before_errors_set = set(before.error_logs)
        after_errors_set = set(after.error_logs)
        persistent = before_errors_set.intersection(after_errors_set)
        if persistent:
            changes["persistent_errors"] = list(persistent)[:5]  # Limit to 5

        # Services still returning error responses
        for service, response in after.service_responses.items():
            if response.startswith("ERROR:") and before.service_responses.get(service, "").startswith("ERROR:"):
                changes["same_error_responses"].append(service)

        # New errors
        new_errors = after_errors_set - before_errors_set
        if new_errors:
            changes["new_errors"] = list(new_errors)[:5]  # Limit to 5

        return changes

    def record_phantom_fix(self, phantom_fix: PhantomFixEvent):
        """Record a detected phantom fix for analysis"""
        self.phantom_fixes.append(phantom_fix)

        # Log the phantom fix
        logger.warning(f"PHANTOM FIX DETECTED: {phantom_fix.agent_claim}")
        logger.warning(f"Expected: {phantom_fix.expected_change}")
        logger.warning(f"Actual: {phantom_fix.actual_change}")
        logger.warning(f"Confidence: {phantom_fix.confidence:.2f}")

    def get_phantom_fix_stats(self) -> Dict:
        """Get statistics about phantom fixes"""
        if not self.phantom_fixes:
            return {"total": 0, "patterns": []}

        total = len(self.phantom_fixes)
        avg_confidence = sum(pf.confidence for pf in self.phantom_fixes) / total
        total_time_wasted = sum(pf.time_wasted for pf in self.phantom_fixes)

        # Common patterns
        patterns = {}
        for pf in self.phantom_fixes:
            claim_words = pf.agent_claim.lower().split()[:3]  # First 3 words
            pattern = " ".join(claim_words)
            patterns[pattern] = patterns.get(pattern, 0) + 1

        return {
            "total": total,
            "avg_confidence": avg_confidence,
            "total_time_wasted": total_time_wasted,
            "common_patterns": sorted(patterns.items(), key=lambda x: x[1], reverse=True)[:5]
        }

# Usage Context Manager for Easy Detection
class PhantomFixContext:
    """Context manager for phantom fix detection around agent actions"""

    def __init__(self, detector: PhantomFixDetector, agent_claim: str, expected_changes: List[str]):
        self.detector = detector
        self.agent_claim = agent_claim
        self.expected_changes = expected_changes
        self.before_snapshot = None
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        self.before_snapshot = self.detector.create_snapshot()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        after_snapshot = self.detector.create_snapshot()

        phantom_fix = self.detector.detect_phantom_fix(
            self.before_snapshot,
            after_snapshot,
            self.agent_claim,
            self.expected_changes
        )

        if phantom_fix:
            phantom_fix.time_wasted = int(time.time() - self.start_time)
            self.detector.record_phantom_fix(phantom_fix)

            # Store in MCP memory for learning
            try:
                from core.memory_integration import store_phantom_fix_pattern
                store_phantom_fix_pattern(phantom_fix)
            except ImportError:
                pass  # MCP memory not available

# Global detector instance
phantom_detector = PhantomFixDetector()

def detect_phantom_fix(agent_claim: str, expected_changes: List[str]) -> PhantomFixContext:
    """Convenience function to create phantom fix detection context"""
    return PhantomFixContext(phantom_detector, agent_claim, expected_changes)

# Example Usage:
# with detect_phantom_fix("Fixed navigation bug", ["Modified navigation.js", "Service responds correctly"]):
#     # Agent performs the "fix"
#     pass
# # Phantom fix automatically detected and recorded