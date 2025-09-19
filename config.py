#!/usr/bin/env python3
"""
ClaudeQueue Configuration
Central configuration for the ClaudeQueue task automation system
"""

import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)

# Server Configuration
PORT = int(os.getenv("CLAUDEQUEUE_PORT", 7600))  # Changed from 7601 - old error system removed
HOST = os.getenv("CLAUDEQUEUE_HOST", "0.0.0.0")
DEBUG = os.getenv("CLAUDEQUEUE_DEBUG", "true").lower() == "true"

# Environment
ENVIRONMENT = os.getenv("CLAUDEQUEUE_ENV", "development")

# Database Configuration
DATABASE_URL = DATA_DIR / "claude_queue.db"

# Project Integration Paths
PROJECTS = {
    "homeassistant": {
        "path": "../HomeAssistant",
        "name": "[HOME] HomeAssistant",
        "description": "Home automation and IoT management"
    },
    "medical": {
        "path": "../HansenHealth",
        "name": "[MEDICAL] Medical/Health",
        "description": "Health data monitoring and analysis"
    },
    "hansenemail": {
        "path": "../HansenEmail",
        "name": "[EMAIL] HansenEmail",
        "description": "Email processing and management"
    },
    "general": {
        "path": ".",
        "name": "[GENERAL] General",
        "description": "General purpose tasks"
    }
}

# Claude CLI Configuration
CLAUDE_MODELS = {
    "standard": "claude-3-5-sonnet-20241022",
    "opus": "claude-3-opus-20240229",
    "haiku": "claude-3-haiku-20240307"
}

# Feature Flags
FEATURES = {
    "enable_scheduling": True,
    "enable_patterns": True,
    "enable_webhooks": True,
    "enable_statistics": True,
    "enable_usage_limits": True,
    "enable_agents": True
}

# Usage Limits (5-hour windows)
USAGE_LIMITS = {
    "reset_hour": 16,  # 4pm base time
    "window_hours": 5,
    "default_token_budget": 100000,
    "warning_threshold": 0.8  # Warn at 80% usage
}

# Security
SECRET_KEY = os.getenv("CLAUDEQUEUE_SECRET", "dev-key-change-in-production")
ALLOWED_ORIGINS = os.getenv("CLAUDEQUEUE_ORIGINS", "*").split(",")

# Logging
LOG_LEVEL = os.getenv("CLAUDEQUEUE_LOG_LEVEL", "INFO")
LOG_FILE = DATA_DIR / "claude_queue.log"

print(f"ClaudeQueue Configuration Loaded")
print(f"- Environment: {ENVIRONMENT}")
print(f"- Port: {PORT}")
print(f"- Database: {DATABASE_URL}")
print(f"- Projects: {len(PROJECTS)} configured")