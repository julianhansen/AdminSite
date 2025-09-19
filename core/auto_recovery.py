#!/usr/bin/env python3
"""
Automated Recovery Actions for Common Error Patterns
Uses MCP memory to store and apply known solutions to recurring errors
"""

import os
import subprocess
import re
import logging
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

class AutoRecoveryEngine:
    """Engine for automatic error recovery based on learned patterns"""

    def __init__(self):
        self.recovery_patterns = {
            'ModuleNotFoundError': self.fix_missing_module,
            'ImportError': self.fix_import_error,
            'FileNotFoundError': self.fix_missing_file,
            'PermissionError': self.fix_permission_error,
            'ConnectionError': self.fix_connection_error,
            'AttributeError': self.fix_attribute_error,
            'KeyError': self.fix_key_error,
            'ValueError': self.fix_value_error,
        }

    def can_auto_recover(self, error_type: str, error_message: str) -> bool:
        """Check if we can automatically recover from this error"""
        return error_type in self.recovery_patterns

    def attempt_recovery(self, error_type: str, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """
        Attempt automatic recovery for the given error
        Returns: (success, description, actions_taken)
        """
        if not self.can_auto_recover(error_type, error_message):
            return False, f"No auto-recovery available for {error_type}", []

        try:
            recovery_func = self.recovery_patterns[error_type]
            return recovery_func(error_message, context)

        except Exception as e:
            logger.error(f"Auto-recovery failed for {error_type}: {e}")
            return False, f"Auto-recovery failed: {str(e)}", []

    def fix_missing_module(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix ModuleNotFoundError by installing missing packages"""
        # Extract module name from error message
        module_match = re.search(r"No module named ['\"]([^'\"]+)['\"]", error_message)
        if not module_match:
            return False, "Could not extract module name from error", []

        module_name = module_match.group(1)
        actions_taken = []

        # Common module name mappings
        package_mappings = {
            'cv2': 'opencv-python',
            'PIL': 'Pillow',
            'sklearn': 'scikit-learn',
            'yaml': 'PyYAML',
            'dotenv': 'python-dotenv',
            'mysql': 'mysql-connector-python',
            'psycopg2': 'psycopg2-binary',
            'bs4': 'beautifulsoup4',
            'requests_oauthlib': 'requests-oauthlib',
        }

        package_name = package_mappings.get(module_name, module_name)

        try:
            # Try to install the package
            result = subprocess.run(
                ['pip', 'install', package_name],
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode == 0:
                actions_taken.append(f"Installed package: {package_name}")

                # Also add to requirements.txt if it exists
                project_root = context.get('file_path', '').split(os.sep)[:-1]
                if project_root:
                    req_file = os.path.join(os.sep.join(project_root), 'requirements.txt')
                    if os.path.exists(req_file):
                        with open(req_file, 'a') as f:
                            f.write(f"\n{package_name}\n")
                        actions_taken.append(f"Added {package_name} to requirements.txt")

                return True, f"Successfully installed {package_name}", actions_taken
            else:
                return False, f"Failed to install {package_name}: {result.stderr}", actions_taken

        except subprocess.TimeoutExpired:
            return False, f"Package installation timed out for {package_name}", actions_taken
        except Exception as e:
            return False, f"Installation error: {str(e)}", actions_taken

    def fix_import_error(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix ImportError by checking virtual environment and dependencies"""
        actions_taken = []

        # Check if we're in a virtual environment
        if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
            actions_taken.append("Warning: Not in virtual environment")

        # Try to extract module name and treat as missing module
        if "No module named" in error_message:
            return self.fix_missing_module(error_message, context)

        # Check for circular imports
        if "circular import" in error_message.lower():
            return False, "Circular import detected - requires manual code restructuring", actions_taken

        return False, "Could not determine specific ImportError cause", actions_taken

    def fix_missing_file(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix FileNotFoundError by checking alternative locations"""
        # Extract file path from error message
        file_match = re.search(r"['\"]([^'\"]*)['\"]", error_message)
        if not file_match:
            return False, "Could not extract file path from error", []

        missing_file = file_match.group(1)
        actions_taken = []

        # Common alternative locations to check
        alternative_paths = []
        file_name = os.path.basename(missing_file)

        # If context provides a project path, check common subdirectories
        if 'file_path' in context:
            project_root = os.path.dirname(context['file_path'])
            alternative_paths.extend([
                os.path.join(project_root, file_name),
                os.path.join(project_root, 'config', file_name),
                os.path.join(project_root, 'data', file_name),
                os.path.join(project_root, 'templates', file_name),
                os.path.join(project_root, 'static', file_name),
            ])

        # Check if file exists in alternative locations
        for alt_path in alternative_paths:
            if os.path.exists(alt_path):
                actions_taken.append(f"Found file at alternative location: {alt_path}")

                # If it's a config file, we might be able to copy it
                if file_name.endswith(('.json', '.yaml', '.yml', '.ini', '.cfg')):
                    try:
                        import shutil
                        shutil.copy2(alt_path, missing_file)
                        actions_taken.append(f"Copied {alt_path} to {missing_file}")
                        return True, f"File copied to expected location", actions_taken
                    except Exception as e:
                        actions_taken.append(f"Failed to copy file: {str(e)}")

                return False, f"File found but could not fix automatically", actions_taken

        # Try to create directory if missing
        missing_dir = os.path.dirname(missing_file)
        if missing_dir and not os.path.exists(missing_dir):
            try:
                os.makedirs(missing_dir, exist_ok=True)
                actions_taken.append(f"Created directory: {missing_dir}")

                # Create empty file if it's a log file
                if file_name.endswith('.log'):
                    Path(missing_file).touch()
                    actions_taken.append(f"Created empty log file: {missing_file}")
                    return True, "Created missing log file", actions_taken

            except Exception as e:
                actions_taken.append(f"Failed to create directory: {str(e)}")

        return False, "Could not locate or create missing file", actions_taken

    def fix_permission_error(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix PermissionError by adjusting file permissions"""
        # Extract file path from error message
        file_match = re.search(r"['\"]([^'\"]*)['\"]", error_message)
        if not file_match:
            return False, "Could not extract file path from error", []

        file_path = file_match.group(1)
        actions_taken = []

        try:
            # Check if file exists
            if not os.path.exists(file_path):
                return False, f"File does not exist: {file_path}", actions_taken

            # Try to fix permissions (Windows and Unix)
            if os.name == 'nt':  # Windows
                import stat
                # Add write permission for owner
                current_mode = os.stat(file_path).st_mode
                new_mode = current_mode | stat.S_IWRITE
                os.chmod(file_path, new_mode)
                actions_taken.append(f"Added write permission to {file_path}")
            else:  # Unix-like
                os.chmod(file_path, 0o644)  # rw-r--r--
                actions_taken.append(f"Set permissions to 644 for {file_path}")

            return True, "Fixed file permissions", actions_taken

        except Exception as e:
            return False, f"Failed to fix permissions: {str(e)}", actions_taken

    def fix_connection_error(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix ConnectionError by restarting services or checking connectivity"""
        actions_taken = []

        # Extract connection details
        if "localhost" in error_message or "127.0.0.1" in error_message:
            # Local service connection issue
            port_match = re.search(r"(?:localhost|127\.0\.0\.1):(\d+)", error_message)
            if port_match:
                port = port_match.group(1)
                actions_taken.append(f"Detected local service connection issue on port {port}")

                # Common port mappings to services
                service_mappings = {
                    '7600': 'ClaudeQueue',
                    '8080': 'HansenHealth',
                    '5000': 'Flask app',
                    '3000': 'React app',
                    '8123': 'Home Assistant',
                }

                service_name = service_mappings.get(port, f"Service on port {port}")
                actions_taken.append(f"Identified service: {service_name}")

                # For ClaudeQueue, we can try to start it
                if port == '7600':
                    try:
                        # Check if ClaudeQueue is running
                        result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
                        if f":{port}" not in result.stdout:
                            actions_taken.append("ClaudeQueue not running - attempting to start")
                            # Note: This would need project-specific startup logic
                            return False, "ClaudeQueue needs manual restart", actions_taken
                        else:
                            actions_taken.append("ClaudeQueue is running but not responding")

                    except Exception as e:
                        actions_taken.append(f"Failed to check service status: {str(e)}")

        return False, "Connection error requires manual intervention", actions_taken

    def fix_attribute_error(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix AttributeError by checking for common issues"""
        actions_taken = []

        # Common AttributeError patterns
        if "NoneType" in error_message:
            actions_taken.append("NoneType AttributeError detected - likely uninitialized variable")
            return False, "NoneType error requires code review", actions_taken

        # Module attribute errors often indicate version mismatches
        if "module" in error_message and "has no attribute" in error_message:
            actions_taken.append("Module attribute error - possible version mismatch")

            # Extract module name
            module_match = re.search(r"module '([^']+)'", error_message)
            if module_match:
                module_name = module_match.group(1)
                actions_taken.append(f"Affected module: {module_name}")

                # Suggest updating the module
                try:
                    result = subprocess.run(
                        ['pip', 'install', '--upgrade', module_name],
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    if result.returncode == 0:
                        actions_taken.append(f"Updated module: {module_name}")
                        return True, f"Updated {module_name} to latest version", actions_taken
                except Exception as e:
                    actions_taken.append(f"Failed to update module: {str(e)}")

        return False, "AttributeError requires manual code review", actions_taken

    def fix_key_error(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix KeyError by providing default values or checking data structure"""
        actions_taken = []

        # Extract key name from error message
        key_match = re.search(r"KeyError: ['\"]([^'\"]+)['\"]", error_message)
        if key_match:
            missing_key = key_match.group(1)
            actions_taken.append(f"Missing key detected: {missing_key}")

            # For configuration-related KeyErrors, suggest default values
            config_keys = ['SECRET_KEY', 'DATABASE_URL', 'API_KEY', 'DEBUG', 'PORT']
            if missing_key in config_keys:
                actions_taken.append(f"Configuration key missing: {missing_key}")
                return False, f"Missing configuration key '{missing_key}' - check .env file", actions_taken

        return False, "KeyError requires manual data structure review", actions_taken

    def fix_value_error(self, error_message: str, context: Dict) -> Tuple[bool, str, List[str]]:
        """Fix ValueError by validating and correcting data formats"""
        actions_taken = []

        # Common ValueError patterns
        if "invalid literal" in error_message:
            actions_taken.append("Invalid literal detected - data type conversion issue")

        elif "empty range" in error_message:
            actions_taken.append("Empty range error - check loop conditions")

        elif "could not convert" in error_message:
            actions_taken.append("Type conversion error detected")

        # Most ValueErrors require manual data validation
        return False, "ValueError requires manual data validation", actions_taken

# Global auto-recovery engine instance
auto_recovery = AutoRecoveryEngine()

def attempt_auto_recovery(error_type: str, error_message: str, context: Dict = None) -> Tuple[bool, str, List[str]]:
    """Convenience function for attempting auto-recovery"""
    return auto_recovery.attempt_recovery(error_type, error_message, context or {})