#!/usr/bin/env python3
"""
User Frustration Detection System
Detects when users are getting frustrated with debugging iterations
Critical for preventing death spirals and escalating to different approaches
"""

import re
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from collections import deque

logger = logging.getLogger(__name__)

@dataclass
class FrustrationIndicator:
    """Single frustration indicator"""
    timestamp: str
    indicator_type: str
    severity: float  # 0.0 to 1.0
    content: str
    context: str

@dataclass
class FrustrationEvent:
    """Detected frustration event"""
    timestamp: str
    user_id: str
    frustration_level: float  # 0.0 to 1.0
    indicators: List[FrustrationIndicator]
    recommended_action: str
    escalation_needed: bool

class UserFrustrationDetector:
    """Detects user frustration from interaction patterns"""

    def __init__(self):
        self.interaction_history = deque(maxlen=50)  # Last 50 interactions
        self.frustration_patterns = self._init_patterns()
        self.user_baselines = {}  # User-specific baselines
        self.escalation_threshold = 0.7  # Frustration level requiring escalation

    def _init_patterns(self) -> Dict:
        """Initialize frustration detection patterns"""
        return {
            # Language degradation patterns
            "typos": {
                "pattern": r"\b\w*[a-z]{2}[a-z]*\w*\b",  # Detect likely typos
                "severity": 0.3,
                "description": "Increased typos indicate rushing/frustration"
            },
            "shortened_responses": {
                "pattern": r"^.{1,10}$",  # Very short responses
                "severity": 0.4,
                "description": "Increasingly brief responses"
            },
            "urgency_words": {
                "pattern": r"\b(urgent|asap|quickly|immediately|now|please help|frustrated|annoying)\b",
                "severity": 0.5,
                "description": "Urgency/frustration words"
            },
            "repetition": {
                "pattern": r"(.+?)\1{2,}",  # Repeated phrases
                "severity": 0.6,
                "description": "Repeated phrases indicate frustration"
            },
            "capitalization": {
                "pattern": r"\b[A-Z]{3,}\b",  # All caps words
                "severity": 0.7,
                "description": "All caps indicates shouting/frustration"
            },
            "negative_sentiment": {
                "pattern": r"\b(broken|doesn't work|failing|useless|terrible|awful|hate|annoyed)\b",
                "severity": 0.6,
                "description": "Negative sentiment about tools/process"
            },
            "giving_up": {
                "pattern": r"\b(give up|quit|stop|enough|done|forget it|never mind)\b",
                "severity": 0.9,
                "description": "User expressing desire to give up"
            }
        }

    def analyze_interaction(self, user_input: str, context: Dict = None) -> FrustrationEvent:
        """
        Analyze user interaction for frustration indicators

        Args:
            user_input: User's message/input
            context: Additional context (timestamp, session info, etc.)

        Returns:
            FrustrationEvent with detected frustration level and recommendations
        """
        timestamp = datetime.now().isoformat()
        user_id = context.get('user_id', 'default') if context else 'default'

        # Store interaction in history
        interaction = {
            'timestamp': timestamp,
            'content': user_input,
            'context': context or {}
        }
        self.interaction_history.append(interaction)

        # Detect frustration indicators
        indicators = self._detect_indicators(user_input, context or {})

        # Calculate overall frustration level
        frustration_level = self._calculate_frustration_level(indicators, user_id)

        # Determine recommended action
        recommended_action = self._get_recommended_action(frustration_level, indicators)

        # Check if escalation is needed
        escalation_needed = frustration_level >= self.escalation_threshold

        frustration_event = FrustrationEvent(
            timestamp=timestamp,
            user_id=user_id,
            frustration_level=frustration_level,
            indicators=indicators,
            recommended_action=recommended_action,
            escalation_needed=escalation_needed
        )

        # Log significant frustration events
        if frustration_level > 0.5:
            logger.warning(f"High frustration detected (level: {frustration_level:.2f}): {user_input[:100]}")

        return frustration_event

    def _detect_indicators(self, user_input: str, context: Dict) -> List[FrustrationIndicator]:
        """Detect frustration indicators in user input"""
        indicators = []
        timestamp = datetime.now().isoformat()

        # Check against patterns
        for pattern_name, pattern_info in self.frustration_patterns.items():
            matches = re.findall(pattern_info["pattern"], user_input, re.IGNORECASE)
            if matches:
                indicator = FrustrationIndicator(
                    timestamp=timestamp,
                    indicator_type=pattern_name,
                    severity=pattern_info["severity"],
                    content=str(matches),
                    context=pattern_info["description"]
                )
                indicators.append(indicator)

        # Check temporal patterns (requires history)
        temporal_indicators = self._detect_temporal_patterns(user_input, context)
        indicators.extend(temporal_indicators)

        return indicators

    def _detect_temporal_patterns(self, user_input: str, context: Dict) -> List[FrustrationIndicator]:
        """Detect frustration patterns over time"""
        indicators = []
        timestamp = datetime.now().isoformat()

        if len(self.interaction_history) < 3:
            return indicators

        recent_interactions = list(self.interaction_history)[-5:]  # Last 5 interactions

        # 1. Decreasing message length over time
        lengths = [len(interaction['content']) for interaction in recent_interactions]
        if len(lengths) >= 3:
            # Check if messages are getting shorter
            recent_trend = sum(lengths[-2:]) / 2
            earlier_trend = sum(lengths[:-2]) / max(len(lengths[:-2]), 1)
            if recent_trend < earlier_trend * 0.7:  # 30% decrease
                indicators.append(FrustrationIndicator(
                    timestamp=timestamp,
                    indicator_type="decreasing_length",
                    severity=0.5,
                    content=f"Message length decreasing: {earlier_trend:.1f} -> {recent_trend:.1f}",
                    context="Messages getting shorter over time"
                ))

        # 2. Repeated similar requests (sign of not getting what they want)
        recent_contents = [interaction['content'].lower() for interaction in recent_interactions]
        for i in range(len(recent_contents) - 1):
            for j in range(i + 1, len(recent_contents)):
                similarity = self._calculate_similarity(recent_contents[i], recent_contents[j])
                if similarity > 0.7:  # High similarity
                    indicators.append(FrustrationIndicator(
                        timestamp=timestamp,
                        indicator_type="repeated_requests",
                        severity=0.6,
                        content=f"Similar request repeated: {similarity:.2f} similarity",
                        context="User repeating similar requests"
                    ))

        # 3. Increasing frequency of interactions (impatience)
        if len(recent_interactions) >= 3:
            time_gaps = []
            for i in range(1, len(recent_interactions)):
                prev_time = datetime.fromisoformat(recent_interactions[i-1]['timestamp'])
                curr_time = datetime.fromisoformat(recent_interactions[i]['timestamp'])
                gap = (curr_time - prev_time).total_seconds()
                time_gaps.append(gap)

            if time_gaps and min(time_gaps) < 30:  # Very quick succession
                indicators.append(FrustrationIndicator(
                    timestamp=timestamp,
                    indicator_type="rapid_succession",
                    severity=0.4,
                    content=f"Rapid messages: {min(time_gaps):.1f}s minimum gap",
                    context="User sending messages in rapid succession"
                ))

        return indicators

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text strings"""
        words1 = set(text1.split())
        words2 = set(text2.split())
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union) if union else 0

    def _calculate_frustration_level(self, indicators: List[FrustrationIndicator], user_id: str) -> float:
        """Calculate overall frustration level from indicators"""
        if not indicators:
            return 0.0

        # Weight indicators by recency and severity
        total_weighted_severity = 0.0
        total_weight = 0.0

        for indicator in indicators:
            # Recent indicators have higher weight
            age_minutes = (datetime.now() - datetime.fromisoformat(indicator.timestamp)).total_seconds() / 60
            recency_weight = max(0.1, 1.0 - (age_minutes / 60))  # Decay over 1 hour

            weight = indicator.severity * recency_weight
            total_weighted_severity += weight
            total_weight += recency_weight

        base_frustration = total_weighted_severity / max(total_weight, 1.0)

        # Apply temporal escalation (frustration builds over time)
        temporal_multiplier = min(2.0, 1.0 + (len(indicators) * 0.1))

        # User-specific baseline adjustment
        baseline = self.user_baselines.get(user_id, 0.0)
        adjusted_frustration = min(1.0, (base_frustration * temporal_multiplier) + baseline)

        return adjusted_frustration

    def _get_recommended_action(self, frustration_level: float, indicators: List[FrustrationIndicator]) -> str:
        """Get recommended action based on frustration level"""
        if frustration_level < 0.3:
            return "Continue current approach"

        elif frustration_level < 0.5:
            return "Consider alternative debugging approach"

        elif frustration_level < 0.7:
            return "Switch to different debugging tool/method immediately"

        elif frustration_level < 0.9:
            return "Escalate to browser-first debugging or ask for clarification"

        else:
            return "URGENT: Stop current approach, ask user for preferences, or suggest break"

    def update_user_baseline(self, user_id: str, baseline_adjustment: float):
        """Update user's frustration baseline"""
        current_baseline = self.user_baselines.get(user_id, 0.0)
        new_baseline = max(0.0, min(1.0, current_baseline + baseline_adjustment))
        self.user_baselines[user_id] = new_baseline

    def get_frustration_history(self, user_id: str = None, hours: int = 24) -> List[Dict]:
        """Get frustration history for analysis"""
        cutoff_time = datetime.now() - timedelta(hours=hours)

        history = []
        for interaction in self.interaction_history:
            interaction_time = datetime.fromisoformat(interaction['timestamp'])
            if interaction_time > cutoff_time:
                if user_id is None or interaction.get('context', {}).get('user_id') == user_id:
                    history.append(interaction)

        return history

    def detect_death_spiral_warning(self) -> Optional[Dict]:
        """Detect if user is entering a death spiral pattern"""
        if len(self.interaction_history) < 5:
            return None

        recent_interactions = list(self.interaction_history)[-10:]  # Last 10 interactions

        # Analyze for death spiral indicators
        spiral_indicators = {
            "repetitive_approaches": 0,
            "increasing_frustration": 0,
            "tool_switching": 0,
            "time_span_minutes": 0
        }

        # Check time span
        if len(recent_interactions) >= 2:
            start_time = datetime.fromisoformat(recent_interactions[0]['timestamp'])
            end_time = datetime.fromisoformat(recent_interactions[-1]['timestamp'])
            spiral_indicators["time_span_minutes"] = (end_time - start_time).total_seconds() / 60

        # Check for repetitive content
        contents = [interaction['content'].lower() for interaction in recent_interactions]
        unique_ratio = len(set(contents)) / len(contents)
        if unique_ratio < 0.7:  # Less than 70% unique content
            spiral_indicators["repetitive_approaches"] = 1

        # Check frustration trend
        frustration_levels = []
        for interaction in recent_interactions:
            event = self.analyze_interaction(interaction['content'], interaction.get('context', {}))
            frustration_levels.append(event.frustration_level)

        if len(frustration_levels) >= 3:
            if frustration_levels[-1] > frustration_levels[0] * 1.5:  # 50% increase
                spiral_indicators["increasing_frustration"] = 1

        # Check for tool/approach switching keywords
        tool_keywords = ['try', 'use', 'switch', 'different', 'another', 'alternative']
        tool_switches = sum(1 for content in contents if any(keyword in content for keyword in tool_keywords))
        if tool_switches >= 3:
            spiral_indicators["tool_switching"] = 1

        # Calculate death spiral risk
        risk_score = sum(spiral_indicators.values()) / 4.0

        if risk_score >= 0.75:  # High risk
            return {
                "risk_level": "HIGH",
                "risk_score": risk_score,
                "indicators": spiral_indicators,
                "recommendation": "STOP current approach immediately. Switch to browser-first debugging or ask for user guidance.",
                "time_in_spiral": spiral_indicators["time_span_minutes"]
            }
        elif risk_score >= 0.5:  # Medium risk
            return {
                "risk_level": "MEDIUM",
                "risk_score": risk_score,
                "indicators": spiral_indicators,
                "recommendation": "Consider switching approaches soon. Monitor user responses closely.",
                "time_in_spiral": spiral_indicators["time_span_minutes"]
            }

        return None

# Global frustration detector instance
frustration_detector = UserFrustrationDetector()

def analyze_user_frustration(user_input: str, context: Dict = None) -> FrustrationEvent:
    """Convenience function for frustration analysis"""
    return frustration_detector.analyze_interaction(user_input, context)

def check_death_spiral_risk() -> Optional[Dict]:
    """Convenience function to check death spiral risk"""
    return frustration_detector.detect_death_spiral_warning()

# Example usage:
# frustration_event = analyze_user_frustration("This is so frustrating! The same error keeps happening!")
# if frustration_event.escalation_needed:
#     print(f"ESCALATION NEEDED: {frustration_event.recommended_action}")
#
# spiral_warning = check_death_spiral_risk()
# if spiral_warning:
#     print(f"DEATH SPIRAL DETECTED: {spiral_warning['recommendation']}")