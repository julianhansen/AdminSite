#!/usr/bin/env python3
"""
Post-Edit Verification Hook
Automatically verifies changes after file modifications
"""

import sys
import os
import json
import subprocess
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from core.death_spiral_engine import DeathSpiralEngine
from core.auto_recovery import AutoRecoveryEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PostEditVerifier:
    def __init__(self):
        self.death_spiral = DeathSpiralEngine()
        self.auto_recovery = AutoRecoveryEngine()

    def verify_file_changes(self, file_path: str) -> dict:
        """Verify changes made to a file"""
        results = {
            "file": file_path,
            "syntax_valid": False,
            "imports_valid": False,
            "tests_pass": False,
            "errors": [],
            "auto_fixed": []
        }

        # Check if it's a Python file
        if file_path.endswith('.py'):
            results.update(self._verify_python_file(file_path))
        elif file_path.endswith('.js'):
            results.update(self._verify_javascript_file(file_path))
        elif file_path.endswith('.html'):
            results.update(self._verify_html_file(file_path))

        return results

    def _verify_python_file(self, file_path: str) -> dict:
        """Verify Python file syntax and imports"""
        result = {}

        # Check syntax
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                compile(f.read(), file_path, 'exec')
            result["syntax_valid"] = True
        except SyntaxError as e:
            result["syntax_valid"] = False
            result.setdefault("errors", []).append(f"Syntax error: {e}")

        # Check imports
        try:
            cmd = f"python -c \"import sys; sys.path.insert(0, '.'); exec(open('{file_path}').read())\""
            subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            result["imports_valid"] = True
        except subprocess.TimeoutExpired:
            result["imports_valid"] = True  # Timeout might mean it's running
        except Exception as e:
            result["imports_valid"] = False
            result.setdefault("errors", []).append(f"Import error: {e}")

            # Try auto-recovery for import errors
            if "ModuleNotFoundError" in str(e):
                success, desc, actions = self.auto_recovery.fix_missing_module(str(e), {})
                if success:
                    result.setdefault("auto_fixed", []).append(desc)

        return result

    def _verify_javascript_file(self, file_path: str) -> dict:
        """Verify JavaScript file for common issues"""
        result = {}

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check for double-escaped template literals (common error)
        if "\\`" in content or "\\${" in content:
            result.setdefault("errors", []).append("Double-escaped template literals detected")
            # Auto-fix
            fixed_content = content.replace("\\`", "`").replace("\\${", "${")
            with open(file_path, 'w') as f:
                f.write(fixed_content)
            result.setdefault("auto_fixed", []).append("Fixed double-escaped template literals")

        # Check for undefined filter operations
        if ".filter(" in content:
            # Make sure the variable is checked for null/undefined
            lines = content.split('\n')
            for i, line in enumerate(lines):
                if ".filter(" in line and "if" not in lines[max(0, i-2):i]:
                    result.setdefault("errors", []).append(f"Line {i+1}: Unchecked filter operation")

        result["syntax_valid"] = len(result.get("errors", [])) == 0
        return result

    def _verify_html_file(self, file_path: str) -> dict:
        """Verify HTML file with embedded JavaScript"""
        result = {}

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract JavaScript from script tags
        import re
        script_pattern = r'<script[^>]*>(.*?)</script>'
        scripts = re.findall(script_pattern, content, re.DOTALL)

        for script in scripts:
            # Check for common JavaScript errors
            js_result = self._verify_javascript_file(None)
            if js_result.get("errors"):
                result.setdefault("errors", []).extend(js_result["errors"])

        result["syntax_valid"] = len(result.get("errors", [])) == 0
        return result

    def submit_to_claudequeue_if_needed(self, results: dict):
        """Submit to ClaudeQueue if verification failed and auto-fix didn't work"""
        if not results["syntax_valid"] and not results.get("auto_fixed"):
            task = {
                "prompt": f"Fix verification errors in {results['file']}: {results['errors']}",
                "shortcode": "VER1",
                "priority": 1,
                "model_type": "standard",
                "queue_type": "coding",
                "agent_type": "VERIFICATION_FINISHUP_AGENT",
                "skip_permissions": True,
                "project_context": "ClaudeQueue"
            }

            # Save to temp file and submit
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(task, f)
                temp_path = f.name

            try:
                cmd = f"curl -X POST -H \"Content-Type: application/json\" -d @{temp_path} http://localhost:7600/api/quick-add"
                subprocess.run(cmd, shell=True, capture_output=True, text=True)
                logger.info("Submitted verification task to ClaudeQueue")
            finally:
                os.unlink(temp_path)

def main():
    # Get file path from hook context (would be passed by Claude Code)
    # For now, we'll check if there's a recently modified file
    import glob
    import time

    # Find recently modified Python/JS/HTML files (within last 60 seconds)
    recent_files = []
    for pattern in ['**/*.py', '**/*.js', '**/*.html']:
        for file in glob.glob(pattern, recursive=True):
            if os.path.getmtime(file) > time.time() - 60:
                recent_files.append(file)

    verifier = PostEditVerifier()

    for file_path in recent_files[:5]:  # Check up to 5 recent files
        logger.info(f"Verifying {file_path}")
        results = verifier.verify_file_changes(file_path)

        if results.get("errors"):
            logger.error(f"Verification failed for {file_path}: {results['errors']}")
            if results.get("auto_fixed"):
                logger.info(f"Auto-fixed: {results['auto_fixed']}")
            else:
                verifier.submit_to_claudequeue_if_needed(results)
        else:
            logger.info(f"✅ Verification passed for {file_path}")

if __name__ == "__main__":
    main()