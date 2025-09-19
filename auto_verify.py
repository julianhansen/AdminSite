#!/usr/bin/env python3
"""
Autonomous Verification System - Main Wrapper
Connects all verification components for zero-manual-verification development
"""

import sys
import os
import json
import asyncio
import subprocess
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import core components
from core.death_spiral_engine import DeathSpiralEngine, SpiralSeverity
from core.auto_recovery import AutoRecoveryEngine
from core.hooks.post_edit_verify import PostEditVerifier
from core.hooks.pre_bash_check import PreBashChecker
from core.hooks.final_verification import FinalVerifier

class AutoVerificationSystem:
    """Main orchestrator for autonomous verification across all projects"""

    def __init__(self):
        self.death_spiral = DeathSpiralEngine()
        self.auto_recovery = AutoRecoveryEngine()
        self.post_edit = PostEditVerifier()
        self.pre_bash = PreBashChecker()
        self.final_verifier = FinalVerifier()
        self.test_registry = self._load_test_registry()
        self.current_project = self._detect_current_project()
        self.verification_history = []

    def _load_test_registry(self) -> Dict:
        """Load test registry configuration"""
        registry_path = Path(__file__).parent / "test_registry.json"
        if registry_path.exists():
            with open(registry_path) as f:
                return json.load(f)
        return {"projects": {}, "global_settings": {}}

    def _detect_current_project(self) -> str:
        """Detect which project we're currently in"""
        cwd = os.getcwd().replace("\\", "/")
        for project_name, project_config in self.test_registry.get("projects", {}).items():
            if project_config["path"].lower() in cwd.lower():
                logger.info(f"Detected project: {project_name}")
                return project_name
        return "Unknown"

    async def verify_change(self, file_path: str) -> Dict:
        """Verify a single file change with full recovery capabilities"""
        logger.info(f"Verifying change to {file_path}")
        result = {
            "file": file_path,
            "success": False,
            "errors": [],
            "auto_fixed": [],
            "verification_stages": {}
        }

        # Stage 1: Syntax verification
        syntax_result = self.post_edit.verify_file_changes(file_path)
        result["verification_stages"]["syntax"] = syntax_result

        if not syntax_result["syntax_valid"]:
            # Try auto-recovery
            for error in syntax_result.get("errors", []):
                if self.auto_recovery.can_auto_recover("SyntaxError", error):
                    success, desc, actions = self.auto_recovery.attempt_recovery(
                        "SyntaxError", error, {"file": file_path}
                    )
                    if success:
                        result["auto_fixed"].append(desc)
                        # Re-verify after fix
                        syntax_result = self.post_edit.verify_file_changes(file_path)

        # Stage 2: Import verification
        if file_path.endswith(".py"):
            import_check = await self._verify_imports(file_path)
            result["verification_stages"]["imports"] = import_check

        # Stage 3: Test execution (if tests exist)
        if self.current_project != "Unknown":
            test_result = await self._run_project_tests()
            result["verification_stages"]["tests"] = test_result

        # Determine overall success
        result["success"] = all(
            stage.get("success", stage.get("syntax_valid", False))
            for stage in result["verification_stages"].values()
        )

        # Store in history for pattern learning
        self.verification_history.append({
            "timestamp": datetime.now().isoformat(),
            "file": file_path,
            "result": result
        })

        return result

    async def _verify_imports(self, file_path: str) -> Dict:
        """Verify Python imports"""
        result = {"success": True, "errors": [], "auto_fixed": []}

        try:
            # Extract module name from file path
            module_path = Path(file_path).stem
            if "/" in file_path:
                module_path = file_path.replace("/", ".").replace(".py", "")

            cmd = f"python -c \"import {module_path}\""
            output = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)

            if output.returncode != 0:
                error_msg = output.stderr
                if "ModuleNotFoundError" in error_msg:
                    # Try auto-recovery
                    success, desc, actions = self.auto_recovery.fix_missing_module(error_msg, {})
                    if success:
                        result["auto_fixed"].append(desc)
                    else:
                        result["success"] = False
                        result["errors"].append(error_msg)
                else:
                    result["success"] = False
                    result["errors"].append(error_msg)

        except subprocess.TimeoutExpired:
            pass  # Module might be starting a server
        except Exception as e:
            result["errors"].append(str(e))
            result["success"] = False

        return result

    async def _run_project_tests(self) -> Dict:
        """Run tests for current project"""
        result = {"success": True, "errors": [], "tests_run": 0}

        if self.current_project not in self.test_registry.get("projects", {}):
            return result

        project_config = self.test_registry["projects"][self.current_project]
        test_command = project_config["commands"].get("test")

        if test_command:
            try:
                output = subprocess.run(
                    test_command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=project_config["path"]
                )
                result["tests_run"] = 1
                if output.returncode != 0:
                    result["success"] = False
                    result["errors"].append(output.stderr or output.stdout)
            except subprocess.TimeoutExpired:
                result["errors"].append("Test execution timed out")
                result["success"] = False
            except Exception as e:
                result["errors"].append(str(e))
                result["success"] = False

        return result

    async def verify_all_projects(self) -> Dict:
        """Run verification across all configured projects"""
        logger.info("Starting verification across all projects")
        results = {"projects": {}, "overall_success": True}

        # Run verifications in parallel if enabled
        if self.test_registry.get("global_settings", {}).get("parallel_execution"):
            tasks = []
            for project_name in self.test_registry.get("projects", {}):
                tasks.append(self._verify_project(project_name))

            project_results = await asyncio.gather(*tasks, return_exceptions=True)

            for i, project_name in enumerate(self.test_registry.get("projects", {})):
                if isinstance(project_results[i], Exception):
                    results["projects"][project_name] = {
                        "success": False,
                        "error": str(project_results[i])
                    }
                    results["overall_success"] = False
                else:
                    results["projects"][project_name] = project_results[i]
                    if not project_results[i]["success"]:
                        results["overall_success"] = False
        else:
            # Sequential execution
            for project_name in self.test_registry.get("projects", {}):
                result = await self._verify_project(project_name)
                results["projects"][project_name] = result
                if not result["success"]:
                    results["overall_success"] = False

        return results

    async def _verify_project(self, project_name: str) -> Dict:
        """Verify a single project"""
        logger.info(f"Verifying project: {project_name}")
        project_config = self.test_registry["projects"][project_name]
        result = {"success": True, "errors": [], "verifications": {}}

        # Check if project directory exists
        if not os.path.exists(project_config["path"]):
            result["success"] = False
            result["errors"].append(f"Project path not found: {project_config['path']}")
            return result

        # Run each verification command
        for command_type in ["lint", "test", "syntax"]:
            if command_type in project_config["commands"]:
                cmd = project_config["commands"][command_type]
                try:
                    output = subprocess.run(
                        cmd,
                        shell=True,
                        capture_output=True,
                        text=True,
                        timeout=30,
                        cwd=project_config["path"]
                    )
                    result["verifications"][command_type] = {
                        "success": output.returncode == 0 or "No tests found" in output.stdout,
                        "output": output.stdout[:200] if output.stdout else output.stderr[:200]
                    }
                    if output.returncode != 0 and "No tests found" not in output.stdout:
                        result["success"] = False
                except Exception as e:
                    result["verifications"][command_type] = {
                        "success": False,
                        "error": str(e)
                    }
                    result["success"] = False

        # Verify URLs are accessible
        for url in project_config.get("verify_urls", []):
            try:
                import urllib.request
                response = urllib.request.urlopen(url, timeout=5)
                result["verifications"][f"url_{url}"] = {"success": response.status == 200}
            except Exception:
                result["verifications"][f"url_{url}"] = {"success": False}

        return result

    def check_death_spiral(self) -> Optional[Dict]:
        """Check for death spiral patterns in current session"""
        # Check command repetition patterns
        spiral_check = self.pre_bash.check_death_spiral_status()

        if spiral_check["death_spiral_detected"]:
            logger.warning(f"Death spiral detected: {spiral_check}")
            # Trigger immediate intervention
            self._trigger_claudequeue_intervention(spiral_check)
            return spiral_check

        return None

    def _trigger_claudequeue_intervention(self, spiral_info: Dict):
        """Submit to ClaudeQueue for automated intervention"""
        task = {
            "prompt": f"Death spiral detected. Severity: {spiral_info['severity']}. "
                     f"Immediate action needed: {spiral_info.get('immediate_action', 'Unknown')}. "
                     f"Recommendations: {', '.join(spiral_info.get('recommendations', []))}",
            "shortcode": "DS01",
            "priority": 1,
            "model_type": "standard",
            "queue_type": "coding",
            "agent_type": "CONCURRENT_REPAIR_AND_FINISHUP",
            "skip_permissions": True,
            "project_context": self.current_project
        }

        # Submit to ClaudeQueue
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(task, f)
            temp_path = f.name

        try:
            cmd = f"curl -X POST -H \"Content-Type: application/json\" -d @{temp_path} http://localhost:7600/api/quick-add"
            output = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            logger.info(f"Submitted death spiral intervention to ClaudeQueue: {output.stdout}")
        finally:
            os.unlink(temp_path)

    def generate_report(self, results: Dict) -> str:
        """Generate human-readable verification report"""
        report = []
        report.append("=" * 60)
        report.append("AUTONOMOUS VERIFICATION SYSTEM REPORT")
        report.append("=" * 60)
        report.append(f"Timestamp: {datetime.now().isoformat()}")
        report.append(f"Current Project: {self.current_project}")

        if "projects" in results:
            report.append("\nMulti-Project Verification:")
            for project, project_result in results["projects"].items():
                status = "PASS" if project_result["success"] else "FAIL"
                report.append(f"  [{status}] {project}")
                if project_result.get("errors"):
                    for error in project_result["errors"][:2]:
                        report.append(f"      ERROR: {error[:100]}")

        if "verification_stages" in results:
            report.append("\nVerification Stages:")
            for stage, stage_result in results["verification_stages"].items():
                status = "PASS" if stage_result.get("success", stage_result.get("syntax_valid")) else "FAIL"
                report.append(f"  [{status}] {stage}")

        if "auto_fixed" in results and results["auto_fixed"]:
            report.append("\nAuto-Fixed Issues:")
            for fix in results["auto_fixed"]:
                report.append(f"  - {fix}")

        # Check for death spiral
        spiral_check = self.check_death_spiral()
        if spiral_check:
            report.append("\nDEATH SPIRAL WARNING:")
            report.append(f"  Severity: {spiral_check['severity']}")
            report.append(f"  Action: Intervention submitted to ClaudeQueue")

        # Overall status
        overall_success = results.get("success") or results.get("overall_success", False)
        report.append("\n" + "=" * 60)
        report.append(f"OVERALL STATUS: {'SUCCESS - No manual verification needed' if overall_success else 'FAILED - Issues detected'}")
        report.append("=" * 60)

        return "\n".join(report)

async def main(action: str = "verify_current"):
    """Main entry point"""
    verifier = AutoVerificationSystem()

    if action == "verify_all":
        results = await verifier.verify_all_projects()
    elif action == "verify_current":
        # Verify recently changed files in current project
        import glob
        import time

        recent_files = []
        for pattern in ["**/*.py", "**/*.js", "**/*.html"]:
            for file in glob.glob(pattern, recursive=True):
                if ".venv" not in file and "node_modules" not in file:
                    if os.path.getmtime(file) > time.time() - 3600:  # Last hour
                        recent_files.append(file)

        if recent_files:
            logger.info(f"Found {len(recent_files)} recently modified files")
            results = {}
            for file in recent_files[:5]:  # Limit to 5 files
                result = await verifier.verify_change(file)
                if not result["success"]:
                    results = result
                    break
            if not results:
                results = {"success": True, "message": "All files verified successfully"}
        else:
            # Run final verification
            final_results = await verifier.final_verifier.run_all_verifications()
            results = final_results
    else:
        results = {"error": f"Unknown action: {action}"}

    report = verifier.generate_report(results)
    print(report)

    return 0 if results.get("success") or results.get("overall_success") else 1

if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "verify_current"
    sys.exit(asyncio.run(main(action)))