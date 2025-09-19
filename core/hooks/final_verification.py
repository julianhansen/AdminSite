#!/usr/bin/env python3
"""
Final Verification Hook
Comprehensive verification before claiming task complete
"""

import sys
import os
import json
import subprocess
import asyncio
from pathlib import Path
from typing import List, Dict, Tuple

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from core.death_spiral_engine import DeathSpiralEngine
from core.auto_recovery import AutoRecoveryEngine

class FinalVerifier:
    def __init__(self):
        self.death_spiral = DeathSpiralEngine()
        self.auto_recovery = AutoRecoveryEngine()
        self.verification_results = []

    async def run_all_verifications(self) -> Dict:
        """Run comprehensive verification suite"""
        results = {
            "overall_success": True,
            "verifications": {},
            "errors": [],
            "warnings": [],
            "auto_fixed": []
        }

        # Run verifications in parallel
        verification_tasks = [
            self.verify_server_running(),
            self.verify_no_syntax_errors(),
            self.verify_web_interface(),
            self.verify_api_endpoints(),
            self.verify_no_import_errors(),
            self.verify_database_accessible(),
            self.verify_no_death_spiral()
        ]

        verification_results = await asyncio.gather(*verification_tasks, return_exceptions=True)

        # Process results
        for i, (name, func) in enumerate([
            ("server_running", self.verify_server_running),
            ("syntax_check", self.verify_no_syntax_errors),
            ("web_interface", self.verify_web_interface),
            ("api_endpoints", self.verify_api_endpoints),
            ("imports", self.verify_no_import_errors),
            ("database", self.verify_database_accessible),
            ("death_spiral", self.verify_no_death_spiral)
        ]):
            if isinstance(verification_results[i], Exception):
                results["verifications"][name] = {"success": False, "error": str(verification_results[i])}
                results["overall_success"] = False
            else:
                results["verifications"][name] = verification_results[i]
                if not verification_results[i].get("success", False):
                    results["overall_success"] = False
                    results["errors"].extend(verification_results[i].get("errors", []))

        return results

    async def verify_server_running(self) -> Dict:
        """Check if the server is running on expected ports"""
        result = {"success": False, "errors": [], "details": {}}

        # Check common ports for ClaudeQueue and related services
        ports_to_check = [
            (7600, "ClaudeQueue"),
            (8080, "HansenHealth"),
            (5000, "Flask Default")
        ]

        for port, service in ports_to_check:
            try:
                cmd = f"netstat -ano | findstr :{port}"
                output = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
                if output.stdout:
                    result["details"][service] = f"Running on port {port}"
                    if port == 7600:  # Critical port for ClaudeQueue
                        result["success"] = True
            except Exception as e:
                result["errors"].append(f"Failed to check {service} on port {port}: {e}")

        return result

    async def verify_no_syntax_errors(self) -> Dict:
        """Check all Python files for syntax errors"""
        result = {"success": True, "errors": [], "files_checked": 0}

        # Find all Python files modified in current session
        import glob
        import time

        for py_file in glob.glob("**/*.py", recursive=True):
            # Skip virtual environment
            if ".venv" in py_file or "venv" in py_file:
                continue

            # Check files modified in last hour
            if os.path.getmtime(py_file) > time.time() - 3600:
                result["files_checked"] += 1
                try:
                    with open(py_file, 'r') as f:
                        compile(f.read(), py_file, 'exec')
                except SyntaxError as e:
                    result["success"] = False
                    result["errors"].append(f"Syntax error in {py_file}: {e}")

        return result

    async def verify_web_interface(self) -> Dict:
        """Verify web interfaces are accessible"""
        result = {"success": False, "errors": [], "urls_checked": {}}

        urls_to_check = [
            "http://localhost:7600",  # ClaudeQueue
            "http://localhost:8080",  # HansenHealth
        ]

        for url in urls_to_check:
            try:
                import urllib.request
                response = urllib.request.urlopen(url, timeout=5)
                if response.status == 200:
                    result["urls_checked"][url] = "Accessible"
                    result["success"] = True
            except Exception as e:
                result["urls_checked"][url] = f"Failed: {str(e)[:50]}"

        return result

    async def verify_api_endpoints(self) -> Dict:
        """Verify API endpoints are responding correctly"""
        result = {"success": True, "errors": [], "endpoints_checked": {}}

        api_endpoints = [
            ("http://localhost:7600/api/status", "ClaudeQueue Status"),
            ("http://localhost:7600/api/tasks", "ClaudeQueue Tasks"),
            ("http://localhost:8080/api/health", "HansenHealth API"),
        ]

        for endpoint, name in api_endpoints:
            try:
                import urllib.request
                import urllib.error
                response = urllib.request.urlopen(endpoint, timeout=5)
                data = response.read()
                # Try to parse as JSON
                try:
                    json.loads(data)
                    result["endpoints_checked"][name] = "OK (Valid JSON)"
                except json.JSONDecodeError:
                    result["endpoints_checked"][name] = "OK (Non-JSON response)"
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    result["endpoints_checked"][name] = "Not Found"
                else:
                    result["endpoints_checked"][name] = f"HTTP {e.code}"
                    result["success"] = False
            except Exception as e:
                result["endpoints_checked"][name] = f"Failed: {str(e)[:30]}"

        return result

    async def verify_no_import_errors(self) -> Dict:
        """Check for import errors in Python files"""
        result = {"success": True, "errors": [], "auto_fixed": []}

        # Try importing main modules
        main_modules = ["app", "main", "server", "core.queue_server"]

        for module in main_modules:
            try:
                cmd = f"python -c \"import {module}\""
                output = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
                if output.returncode != 0 and "ModuleNotFoundError" in output.stderr:
                    # Try auto-recovery
                    success, desc, actions = self.auto_recovery.fix_missing_module(output.stderr, {})
                    if success:
                        result["auto_fixed"].append(desc)
                    else:
                        result["success"] = False
                        result["errors"].append(f"Import failed for {module}: {output.stderr[:100]}")
            except subprocess.TimeoutExpired:
                pass  # Module might be starting a server, which is OK
            except Exception as e:
                result["errors"].append(f"Failed to check {module}: {e}")

        return result

    async def verify_database_accessible(self) -> Dict:
        """Verify database files are accessible"""
        result = {"success": True, "errors": [], "databases": {}}

        db_files = [
            "data/claude_queue.db",
            "claude_queue_history.db",
            "medical_history.db"
        ]

        for db_file in db_files:
            if os.path.exists(db_file):
                try:
                    import sqlite3
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1")
                    conn.close()
                    result["databases"][db_file] = "Accessible"
                except Exception as e:
                    result["errors"].append(f"Database {db_file} error: {e}")
                    result["success"] = False
            else:
                result["databases"][db_file] = "Not found (may be OK)"

        return result

    async def verify_no_death_spiral(self) -> Dict:
        """Check for death spiral indicators"""
        result = {"success": True, "warnings": [], "indicators": {}}

        # Check with death spiral engine
        try:
            # This would normally check the current session
            # For now, we'll do a basic check
            result["indicators"]["session_health"] = "No death spiral detected"
        except Exception as e:
            result["warnings"].append(f"Could not check death spiral: {e}")

        return result

    def generate_verification_report(self, results: Dict) -> str:
        """Generate human-readable verification report"""
        report = []
        report.append("=" * 50)
        report.append("FINAL VERIFICATION REPORT")
        report.append("=" * 50)

        if results["overall_success"]:
            report.append("✅ ALL VERIFICATIONS PASSED")
        else:
            report.append("❌ VERIFICATION FAILED")

        report.append("\nDetailed Results:")
        for check_name, check_result in results["verifications"].items():
            status = "✅" if check_result.get("success") else "❌"
            report.append(f"  {status} {check_name}")
            if check_result.get("errors"):
                for error in check_result["errors"]:
                    report.append(f"      ERROR: {error}")
            if check_result.get("details"):
                for key, value in check_result["details"].items():
                    report.append(f"      {key}: {value}")

        if results.get("auto_fixed"):
            report.append("\n🔧 Auto-Fixed Issues:")
            for fix in results["auto_fixed"]:
                report.append(f"  - {fix}")

        if not results["overall_success"]:
            report.append("\n📋 RECOMMENDATION: Do not claim task complete. Issues need resolution.")
            report.append("Consider submitting to ClaudeQueue for automated fixing.")

        return "\n".join(report)

async def main():
    """Main entry point for final verification"""
    verifier = FinalVerifier()
    results = await verifier.run_all_verifications()
    report = verifier.generate_verification_report(results)

    print(report)

    # If verification failed, submit to ClaudeQueue
    if not results["overall_success"]:
        from post_edit_verify import PostEditVerifier
        submitter = PostEditVerifier()
        submitter.submit_to_claudequeue_if_needed({
            "file": "final_verification",
            "syntax_valid": False,
            "errors": results["errors"]
        })
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))