#!/usr/bin/env python3
"""
Death Spiral Detection Engine
Comprehensive system to detect and prevent debugging death spirals
Combines phantom fix detection, user frustration monitoring, and iteration limits
"""

import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from .phantom_fix_detector import phantom_detector, PhantomFixEvent
from .frustration_detector import frustration_detector, FrustrationEvent
from .memory_integration import store_death_spiral_pattern, get_user_preferences

logger = logging.getLogger(__name__)

class SpiralSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class DebuggingSession:
    """Represents a debugging session"""
    session_id: str
    start_time: datetime
    problem_description: str
    attempts: List[Dict]
    user_id: str
    max_iterations: int = 2
    max_time_minutes: int = 30

@dataclass
class SpiralDetection:
    """Death spiral detection result"""
    detected: bool
    severity: SpiralSeverity
    session_id: str
    indicators: List[str]
    recommendations: List[str]
    time_wasted: int
    iterations_wasted: int
    immediate_action: str

class DeathSpiralEngine:
    """Comprehensive death spiral detection and prevention system"""

    def __init__(self):
        self.active_sessions = {}
        self.spiral_history = []
        self.iteration_limits = {
            "same_approach": 2,
            "total_session": 7,
            "time_per_approach": 5,  # minutes
            "total_session_time": 30  # minutes
        }
        self.critical_patterns = self._load_critical_patterns()

    def _load_critical_patterns(self) -> List[str]:
        """Load critical death spiral patterns from MCP memory"""
        try:
            patterns = get_user_preferences("death_spiral_pattern")
            return [p.get('observations', []) for p in patterns]
        except Exception:
            # Default critical patterns based on the 43-minute failure analysis
            return [
                "Multiple iterations using same debugging approach",
                "Agent reports success but problem persists",
                "User frustration indicators increasing",
                "JavaScript errors not checked in browser console",
                "Cache clearing attempted repeatedly",
                "Template literal syntax errors in JavaScript",
                "No browser dev tools usage for web issues",
                "Server logs checked instead of client-side debugging"
            ]

    def start_debugging_session(self,
                               problem_description: str,
                               user_id: str = "default",
                               max_iterations: int = None,
                               max_time_minutes: int = None) -> str:
        """Start a new debugging session with death spiral monitoring"""

        session_id = f"debug_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(problem_description) % 1000}"

        session = DebuggingSession(
            session_id=session_id,
            start_time=datetime.now(),
            problem_description=problem_description,
            attempts=[],
            user_id=user_id,
            max_iterations=max_iterations or self.iteration_limits["same_approach"],
            max_time_minutes=max_time_minutes or self.iteration_limits["total_session_time"]
        )

        self.active_sessions[session_id] = session

        logger.info(f"Started debugging session {session_id}: {problem_description[:100]}")
        return session_id

    def record_debugging_attempt(self,
                                session_id: str,
                                approach: str,
                                tools_used: List[str],
                                agent_claim: str,
                                expected_outcome: str,
                                user_feedback: str = "") -> SpiralDetection:
        """
        Record a debugging attempt and check for death spiral indicators

        Args:
            session_id: Active debugging session ID
            approach: Debugging approach taken (e.g., "server_logs", "browser_console")
            tools_used: List of tools/commands used
            agent_claim: What the agent claimed to accomplish
            expected_outcome: Expected result of the debugging attempt
            user_feedback: User's response/feedback to the attempt

        Returns:
            SpiralDetection with death spiral analysis
        """

        if session_id not in self.active_sessions:
            logger.warning(f"Unknown session ID: {session_id}")
            return self._create_no_spiral_detection(session_id)

        session = self.active_sessions[session_id]

        # Record the attempt
        attempt = {
            "timestamp": datetime.now().isoformat(),
            "approach": approach,
            "tools_used": tools_used,
            "agent_claim": agent_claim,
            "expected_outcome": expected_outcome,
            "user_feedback": user_feedback,
            "iteration_in_approach": self._count_approach_iterations(session, approach)
        }

        session.attempts.append(attempt)

        # Analyze for death spiral
        spiral_detection = self._analyze_death_spiral(session, attempt)

        # Store pattern if spiral detected
        if spiral_detection.detected:
            self._store_spiral_pattern(session, spiral_detection)

        return spiral_detection

    def _count_approach_iterations(self, session: DebuggingSession, approach: str) -> int:
        """Count how many times this approach has been tried"""
        return sum(1 for attempt in session.attempts if attempt["approach"] == approach) + 1

    def _analyze_death_spiral(self, session: DebuggingSession, latest_attempt: Dict) -> SpiralDetection:
        """Comprehensive death spiral analysis"""

        indicators = []
        severity = SpiralSeverity.LOW
        recommendations = []
        immediate_action = "Continue current approach"

        # 1. Iteration limit checks
        approach_iterations = latest_attempt["iteration_in_approach"]
        total_iterations = len(session.attempts)

        if approach_iterations > self.iteration_limits["same_approach"]:
            indicators.append(f"Same approach tried {approach_iterations} times (limit: {self.iteration_limits['same_approach']})")
            severity = SpiralSeverity.HIGH
            recommendations.append("STOP: Switch to different debugging approach immediately")
            immediate_action = "Switch debugging approach - iteration limit exceeded"

        if total_iterations > self.iteration_limits["total_session"]:
            indicators.append(f"Total iterations: {total_iterations} (limit: {self.iteration_limits['total_session']})")
            severity = SpiralSeverity.CRITICAL
            recommendations.append("ESCALATE: Total iteration limit exceeded")
            immediate_action = "ESCALATE: Session has exceeded maximum iterations"

        # 2. Time limit checks
        session_duration = (datetime.now() - session.start_time).total_seconds() / 60
        if session_duration > session.max_time_minutes:
            indicators.append(f"Session duration: {session_duration:.1f} minutes (limit: {session.max_time_minutes})")
            severity = SpiralSeverity.HIGH
            recommendations.append("TIME LIMIT: Consider breaking or different approach")
            immediate_action = "Time limit exceeded - consider break or escalation"

        # 3. Phantom fix detection
        phantom_fixes = self._detect_phantom_fixes_in_session(session)
        if phantom_fixes:
            indicators.append(f"Phantom fixes detected: {len(phantom_fixes)}")
            if len(phantom_fixes) >= 2:
                severity = SpiralSeverity.HIGH
                recommendations.append("Multiple phantom fixes - verify changes actually work")

        # 4. User frustration analysis
        if latest_attempt["user_feedback"]:
            frustration_event = frustration_detector.analyze_interaction(
                latest_attempt["user_feedback"],
                {"session_id": session.session_id, "user_id": session.user_id}
            )

            if frustration_event.frustration_level > 0.7:
                indicators.append(f"High user frustration detected: {frustration_event.frustration_level:.2f}")
                severity = SpiralSeverity.HIGH
                recommendations.append(frustration_event.recommended_action)

        # 5. Check for critical anti-patterns
        anti_patterns = self._detect_anti_patterns(session, latest_attempt)
        if anti_patterns:
            indicators.extend(anti_patterns)
            if len(anti_patterns) >= 2:
                severity = SpiralSeverity.MEDIUM

        # 6. Web debugging specific checks
        if self._is_web_issue(session.problem_description):
            web_violations = self._check_web_debug_protocol(session)
            if web_violations:
                indicators.extend(web_violations)
                severity = max(severity, SpiralSeverity.MEDIUM)
                recommendations.append("MANDATORY: Use browser dev tools for web issues")

        # Determine overall detection
        detected = len(indicators) > 0 and severity != SpiralSeverity.LOW

        return SpiralDetection(
            detected=detected,
            severity=severity,
            session_id=session.session_id,
            indicators=indicators,
            recommendations=recommendations,
            time_wasted=int(session_duration),
            iterations_wasted=total_iterations,
            immediate_action=immediate_action
        )

    def _detect_phantom_fixes_in_session(self, session: DebuggingSession) -> List[PhantomFixEvent]:
        """Check for phantom fixes in the current session"""
        phantom_fixes = []

        for attempt in session.attempts:
            # Check if agent claimed success but user feedback indicates failure
            agent_claim = attempt.get("agent_claim", "").lower()
            user_feedback = attempt.get("user_feedback", "").lower()

            success_claims = ["fixed", "resolved", "completed", "done", "success"]
            failure_indicators = ["still", "not working", "same error", "problem persists", "didn't work"]

            claimed_success = any(word in agent_claim for word in success_claims)
            user_indicates_failure = any(phrase in user_feedback for phrase in failure_indicators)

            if claimed_success and user_indicates_failure:
                phantom_fix = PhantomFixEvent(
                    timestamp=attempt["timestamp"],
                    agent_claim=attempt["agent_claim"],
                    expected_change=attempt["expected_outcome"],
                    actual_change="User reports problem persists",
                    confidence=0.8,
                    iteration_count=len(session.attempts),
                    time_wasted=int((datetime.now() - session.start_time).total_seconds() / 60)
                )
                phantom_fixes.append(phantom_fix)

        return phantom_fixes

    def _detect_anti_patterns(self, session: DebuggingSession, latest_attempt: Dict) -> List[str]:
        """Detect known anti-patterns from the 43-minute failure analysis"""
        anti_patterns = []

        # Pattern 1: Cache clearing for Julian (never works)
        if "cache" in latest_attempt["approach"].lower() or any("cache" in tool.lower() for tool in latest_attempt["tools_used"]):
            anti_patterns.append("Cache clearing attempted (Julian preference: never works)")

        # Pattern 2: Server-side debugging for web issues
        if self._is_web_issue(session.problem_description):
            server_tools = ["tail", "grep", "log", "server", "backend"]
            if any(tool in " ".join(latest_attempt["tools_used"]).lower() for tool in server_tools):
                anti_patterns.append("Server-side debugging for web issue (should use browser first)")

        # Pattern 3: Same approach repeated multiple times
        approach_count = self._count_approach_iterations(session, latest_attempt["approach"])
        if approach_count > 2:
            anti_patterns.append(f"Same approach repeated {approach_count} times")

        # Pattern 4: No browser tools for JavaScript errors
        if "javascript" in session.problem_description.lower() or "js" in session.problem_description.lower():
            browser_tools = ["browser", "console", "devtools", "dev tools", "inspect"]
            if not any(tool in " ".join(latest_attempt["tools_used"]).lower() for tool in browser_tools):
                anti_patterns.append("JavaScript issue without browser dev tools")

        # Pattern 5: Template literal issues (common in Julian's projects)
        if "template" in session.problem_description.lower() and "javascript" in session.problem_description.lower():
            if "backslash" not in " ".join(latest_attempt["tools_used"]).lower():
                anti_patterns.append("Template literal issue without checking escape sequences")

        return anti_patterns

    def _is_web_issue(self, problem_description: str) -> bool:
        """Determine if this is a web-related issue"""
        web_keywords = ["html", "css", "javascript", "browser", "website", "web", "frontend", "ui", "dom"]
        return any(keyword in problem_description.lower() for keyword in web_keywords)

    def _check_web_debug_protocol(self, session: DebuggingSession) -> List[str]:
        """Check compliance with mandatory web debugging protocol"""
        violations = []

        # Check if browser tools were used
        all_tools = []
        for attempt in session.attempts:
            all_tools.extend(attempt["tools_used"])

        browser_tools = ["browser", "console", "devtools", "dev tools", "inspect", "network tab"]
        browser_tools_used = any(tool in " ".join(all_tools).lower() for tool in browser_tools)

        if not browser_tools_used:
            violations.append("MANDATORY VIOLATION: No browser dev tools used for web issue")

        # Check if console errors were checked
        console_checks = ["console", "error", "javascript error", "js error"]
        console_checked = any(check in " ".join(all_tools).lower() for check in console_checks)

        if not console_checked:
            violations.append("Browser console errors not checked (mandatory for web issues)")

        return violations

    def _store_spiral_pattern(self, session: DebuggingSession, detection: SpiralDetection):
        """Store death spiral pattern in MCP memory"""
        try:
            spiral_data = {
                "problem_type": session.problem_description[:100],
                "iterations": len(session.attempts),
                "time_wasted": detection.time_wasted,
                "failed_approaches": [attempt["approach"] for attempt in session.attempts],
                "working_solution": "none",  # Update when solution found
                "frustration_indicators": detection.indicators,
                "severity": detection.severity.value
            }

            store_death_spiral_pattern(spiral_data)

        except Exception as e:
            logger.error(f"Failed to store spiral pattern: {e}")

    def _create_no_spiral_detection(self, session_id: str) -> SpiralDetection:
        """Create a no-spiral detection result"""
        return SpiralDetection(
            detected=False,
            severity=SpiralSeverity.LOW,
            session_id=session_id,
            indicators=[],
            recommendations=[],
            time_wasted=0,
            iterations_wasted=0,
            immediate_action="Continue current approach"
        )

    def end_debugging_session(self, session_id: str, solution_found: bool = False, final_solution: str = ""):
        """End a debugging session and record results"""
        if session_id not in self.active_sessions:
            return

        session = self.active_sessions[session_id]
        session_duration = (datetime.now() - session.start_time).total_seconds() / 60

        # Record session completion
        session_summary = {
            "session_id": session_id,
            "duration_minutes": session_duration,
            "total_attempts": len(session.attempts),
            "solution_found": solution_found,
            "final_solution": final_solution,
            "approaches_tried": list(set(attempt["approach"] for attempt in session.attempts))
        }

        self.spiral_history.append(session_summary)

        logger.info(f"Debugging session {session_id} ended: {session_duration:.1f}m, {len(session.attempts)} attempts")

        # Clean up
        del self.active_sessions[session_id]

    def get_spiral_statistics(self) -> Dict:
        """Get statistics about death spirals"""
        if not self.spiral_history:
            return {"total_sessions": 0}

        total_sessions = len(self.spiral_history)
        avg_duration = sum(s["duration_minutes"] for s in self.spiral_history) / total_sessions
        avg_attempts = sum(s["total_attempts"] for s in self.spiral_history) / total_sessions
        success_rate = sum(1 for s in self.spiral_history if s["solution_found"]) / total_sessions

        return {
            "total_sessions": total_sessions,
            "avg_duration_minutes": avg_duration,
            "avg_attempts": avg_attempts,
            "success_rate": success_rate,
            "current_active_sessions": len(self.active_sessions)
        }

# Global death spiral engine instance
death_spiral_engine = DeathSpiralEngine()

# Convenience functions
def start_debugging_session(problem_description: str, user_id: str = "default") -> str:
    """Start monitoring a debugging session for death spirals"""
    return death_spiral_engine.start_debugging_session(problem_description, user_id)

def record_debugging_attempt(session_id: str, approach: str, tools_used: List[str],
                           agent_claim: str, expected_outcome: str, user_feedback: str = "") -> SpiralDetection:
    """Record a debugging attempt and check for death spiral"""
    return death_spiral_engine.record_debugging_attempt(
        session_id, approach, tools_used, agent_claim, expected_outcome, user_feedback
    )

def end_debugging_session(session_id: str, solution_found: bool = False, final_solution: str = ""):
    """End debugging session"""
    death_spiral_engine.end_debugging_session(session_id, solution_found, final_solution)

# Example usage:
# session_id = start_debugging_session("JavaScript template literal error in navigation component")
#
# detection = record_debugging_attempt(
#     session_id,
#     approach="check_server_logs",
#     tools_used=["tail", "grep"],
#     agent_claim="Fixed navigation issue",
#     expected_outcome="Navigation should work correctly",
#     user_feedback="Still not working, same error"
# )
#
# if detection.detected:
#     print(f"DEATH SPIRAL DETECTED: {detection.immediate_action}")
#     print(f"Recommendations: {detection.recommendations}")
#
# end_debugging_session(session_id, solution_found=True, final_solution="Used browser dev tools to find double backslash issue")