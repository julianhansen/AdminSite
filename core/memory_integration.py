#!/usr/bin/env python3
"""
MCP Memory Integration for ClaudeQueue
Stores patterns and learnings from phantom fixes and death spirals
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

def store_phantom_fix_pattern(phantom_fix):
    """Store phantom fix pattern in MCP memory for learning"""
    try:
        # Create entity for this phantom fix pattern
        entities = [{
            "name": f"phantom_fix_{phantom_fix.timestamp.replace(':', '_')}",
            "entityType": "phantom_fix_pattern",
            "observations": [
                f"Agent claimed: {phantom_fix.agent_claim}",
                f"Expected changes: {phantom_fix.expected_change}",
                f"Actual outcome: {phantom_fix.actual_change}",
                f"Confidence: {phantom_fix.confidence}",
                f"Time wasted: {phantom_fix.time_wasted} seconds",
                f"Detection timestamp: {phantom_fix.timestamp}"
            ]
        }]

        # Import MCP memory functions
        from mcp__memory__create_entities import mcp__memory__create_entities
        result = mcp__memory__create_entities(entities=entities)

        logger.info(f"Stored phantom fix pattern in MCP memory: {phantom_fix.agent_claim}")
        return result

    except Exception as e:
        logger.error(f"Failed to store phantom fix pattern in MCP memory: {e}")
        return None

def store_death_spiral_pattern(spiral_data: Dict):
    """Store death spiral pattern in MCP memory with fallback"""
    try:
        spiral_id = f"death_spiral_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        entities = [{
            "name": spiral_id,
            "entityType": "death_spiral_pattern",
            "observations": [
                f"Problem type: {spiral_data.get('problem_type', 'unknown')}",
                f"Iterations: {spiral_data.get('iterations', 0)}",
                f"Time wasted: {spiral_data.get('time_wasted', 0)} minutes",
                f"Failed approaches: {'; '.join(spiral_data.get('failed_approaches', []))}",
                f"Working solution: {spiral_data.get('working_solution', 'none')}",
                f"User frustration indicators: {'; '.join(spiral_data.get('frustration_indicators', []))}",
                f"Detection timestamp: {datetime.now().isoformat()}"
            ]
        }]

        from mcp__memory__create_entities import mcp__memory__create_entities
        result = mcp__memory__create_entities(entities=entities)

        logger.info(f"Stored death spiral pattern in MCP memory: {spiral_data.get('problem_type')}")
        return result

    except Exception as e:
        logger.error(f"Failed to store death spiral pattern in MCP memory: {e}")
        # Fallback: just log the pattern locally
        logger.info(f"Fallback storage for death spiral pattern: {spiral_data}")
        return {"success": False, "fallback": True}

def store_user_preference(preference_type: str, preference_value: str, context: str = ""):
    """Store user preference in MCP memory"""
    try:
        pref_id = f"user_pref_{preference_type}_{datetime.now().strftime('%Y%m%d')}"

        entities = [{
            "name": pref_id,
            "entityType": "user_preference",
            "observations": [
                f"Preference type: {preference_type}",
                f"Preference value: {preference_value}",
                f"Context: {context}",
                f"Recorded: {datetime.now().isoformat()}"
            ]
        }]

        from mcp__memory__create_entities import mcp__memory__create_entities
        result = mcp__memory__create_entities(entities=entities)

        logger.info(f"Stored user preference in MCP memory: {preference_type} = {preference_value}")
        return result

    except Exception as e:
        logger.error(f"Failed to store user preference in MCP memory: {e}")
        return None

def get_similar_patterns(pattern_type: str, query: str) -> List[Dict]:
    """Retrieve similar patterns from MCP memory"""
    try:
        from mcp__memory__search_nodes import mcp__memory__search_nodes
        search_query = f"{pattern_type} {query}"
        result = mcp__memory__search_nodes(query=search_query)

        if result and 'nodes' in result:
            return result['nodes']
        return []

    except Exception as e:
        logger.error(f"Failed to search MCP memory for patterns: {e}")
        return []

def get_user_preferences(preference_type: str = None) -> List[Dict]:
    """Get user preferences from MCP memory with fallback"""
    try:
        # Try MCP memory first (only works in Claude Code environment)
        from mcp__memory__search_nodes import mcp__memory__search_nodes
        query = f"user_preference {preference_type}" if preference_type else "user_preference"
        result = mcp__memory__search_nodes(query=query)

        if result and 'nodes' in result:
            return result['nodes']
        return []

    except Exception as e:
        logger.error(f"Failed to get user preferences from MCP memory: {e}")
        # Fallback to hardcoded preferences when MCP unavailable
        return _get_fallback_preferences(preference_type)

def _get_fallback_preferences(preference_type: str = None) -> List[Dict]:
    """Fallback preferences when MCP memory is unavailable"""
    fallback_prefs = {
        "death_spiral_pattern": [
            {
                "observations": [
                    "Multiple iterations using same debugging approach",
                    "Agent reports success but problem persists",
                    "User frustration indicators increasing",
                    "JavaScript errors not checked in browser console",
                    "Cache clearing attempted repeatedly",
                    "Template literal syntax errors in JavaScript",
                    "No browser dev tools usage for web issues",
                    "Server logs checked instead of client-side debugging"
                ]
            }
        ],
        "cache_clearing": [{"observations": ["never_works"]}],
        "debugging_approach": [{"observations": ["browser_first"]}],
        "iteration_limit": [{"observations": ["2_max_same_approach"]}]
    }

    if preference_type:
        return fallback_prefs.get(preference_type, [])
    return fallback_prefs

def store_debugging_success(success_data: Dict):
    """Store successful debugging patterns for future reference"""
    try:
        success_id = f"debug_success_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        entities = [{
            "name": success_id,
            "entityType": "debugging_success",
            "observations": [
                f"Problem type: {success_data.get('problem_type', 'unknown')}",
                f"Solution approach: {success_data.get('solution_approach', 'unknown')}",
                f"Tools used: {'; '.join(success_data.get('tools_used', []))}",
                f"Time to solution: {success_data.get('time_to_solution', 0)} minutes",
                f"Key insight: {success_data.get('key_insight', 'none')}",
                f"Preventable with: {success_data.get('prevention_method', 'unknown')}",
                f"Success timestamp: {datetime.now().isoformat()}"
            ]
        }]

        from mcp__memory__create_entities import mcp__memory__create_entities
        result = mcp__memory__create_entities(entities=entities)

        logger.info(f"Stored debugging success pattern: {success_data.get('problem_type')}")
        return result

    except Exception as e:
        logger.error(f"Failed to store debugging success in MCP memory: {e}")
        return None

# Initialize critical user preferences
def initialize_user_preferences():
    """Initialize known user preferences in MCP memory"""
    preferences = [
        ("cache_clearing", "never_works", "Julian explicitly stated cache clearing never works for him"),
        ("debugging_approach", "browser_first", "Use browser dev tools before server-side debugging for web issues"),
        ("template_literals", "double_backslash_common", "JavaScript in Python templates often has double backslash issues"),
        ("iteration_limit", "2_max_same_approach", "Maximum 2 iterations using same debugging approach"),
        ("time_limit", "5_minutes_per_approach", "Maximum 5 minutes per debugging approach"),
        ("browser_dev_tools", "mandatory_web_issues", "Always use browser dev tools for web-related debugging"),
        ("console_errors", "check_first", "Always check browser console for JavaScript errors first"),
        ("network_tab", "check_requests", "Check network tab for failed requests and API errors")
    ]

    for pref_type, pref_value, context in preferences:
        store_user_preference(pref_type, pref_value, context)

if __name__ == "__main__":
    # Initialize user preferences on module load
    initialize_user_preferences()
    print("MCP Memory integration initialized with user preferences")