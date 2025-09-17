"""
ClaudeQueue History Capture Middleware
Created: September 2025

Purpose: Middleware layer to capture comprehensive execution history
- Integrates with existing ClaudeTaskExecutor
- Captures all execution phases and details
- Enhances prompts and tracks improvements
- Logs verification results and outcomes
- Provides comprehensive audit trail
"""

import json
import logging
import time
import os
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import difflib
import subprocess
import re

from claude_queue_history_database import HistoryDatabaseManager

logger = logging.getLogger(__name__)

class HistoryCaptureMiddleware:
    """Middleware to capture comprehensive execution history"""
    
    def __init__(self, db_path: str = "claude_queue_history.db"):
        self.history_db = HistoryDatabaseManager(db_path)
        self.current_run_id = None
        self.step_counter = 0
        self.start_time = None
        self.file_snapshots = {}  # Track file states before execution
        
    def initialize(self):
        """Initialize the middleware and database"""
        try:
            self.history_db.initialize_database()
            logger.info("History capture middleware initialized")
        except Exception as e:
            logger.error(f"Failed to initialize history middleware: {e}")
            raise
    
    def start_execution_capture(self, task: Dict[str, Any]) -> str:
        """Start capturing a new execution run"""
        try:
            # Extract task information
            user_request = task.get('prompt', 'No prompt provided')
            working_directory = task.get('working_directory', str(Path.cwd()))
            
            # Analyze task complexity and type
            task_analysis = self._analyze_task_complexity(user_request)
            
            # Enhance the prompt if needed
            enhanced_prompt = self._enhance_prompt(user_request, task_analysis)
            
            # Start the run
            self.current_run_id = self.history_db.start_execution_run(
                user_request=user_request,
                enhanced_prompt=enhanced_prompt,
                task_type=task_analysis['type'],
                complexity_score=task_analysis['complexity'],
                working_directory=working_directory
            )
            
            self.step_counter = 0
            self.start_time = datetime.now()
            
            # Take initial file snapshots
            self._take_file_snapshots(working_directory)
            
            # Log prompt enhancement if it occurred
            if enhanced_prompt != user_request:
                self._log_prompt_enhancement(user_request, enhanced_prompt, task_analysis)
            
            # Log initial execution step
            self._log_step("initialization", "Starting task execution", True,
                          f"Task: {task_analysis['type']}, Complexity: {task_analysis['complexity']}")
            
            logger.info(f"Started execution capture for run {self.current_run_id}")
            return self.current_run_id
            
        except Exception as e:
            logger.error(f"Error starting execution capture: {e}")
            raise
    
    def capture_execution_step(self, step_type: str, description: str, 
                             command: str = None, success: bool = True,
                             error_message: str = None, files_affected: List[str] = None,
                             duration_seconds: float = None):
        """Capture a detailed execution step"""
        if not self.current_run_id:
            logger.warning("No active run to capture step for")
            return
        
        try:
            self.step_counter += 1
            
            self.history_db.log_execution_step(
                run_id=self.current_run_id,
                step_number=self.step_counter,
                step_type=step_type,
                step_description=description,
                success=success,
                command_executed=command,
                duration_seconds=duration_seconds,
                files_affected=files_affected,
                error_message=error_message
            )
            
            # If files were affected, log the changes
            if files_affected and success:
                for file_path in files_affected:
                    self._log_file_change(file_path)
            
            logger.debug(f"Captured step {self.step_counter}: {description}")
            
        except Exception as e:
            logger.error(f"Error capturing execution step: {e}")
    
    def capture_verification_result(self, verification_type: str, target: str,
                                  passed: bool, test_command: str = None,
                                  expected_result: str = None, actual_result: str = None,
                                  confidence_score: float = None):
        """Capture verification/validation results"""
        if not self.current_run_id:
            logger.warning("No active run to capture verification for")
            return
        
        try:
            self.history_db.log_verification_result(
                run_id=self.current_run_id,
                verification_type=verification_type,
                verification_target=target,
                passed=passed,
                test_command=test_command,
                confidence_score=confidence_score
            )
            
            # Auto-run verification if test command provided
            if test_command and not passed:
                self._auto_verify(test_command, target)
            
            logger.debug(f"Captured verification: {verification_type} for {target} - {'PASSED' if passed else 'FAILED'}")
            
        except Exception as e:
            logger.error(f"Error capturing verification result: {e}")
    
    def capture_execution_outcome(self, success: bool, exit_code: int = None,
                                stdout: str = None, stderr: str = None,
                                error_message: str = None, output_files: List[str] = None):
        """Capture final execution outcome and complete the run"""
        if not self.current_run_id:
            logger.warning("No active run to complete")
            return
        
        try:
            # Calculate duration
            duration_minutes = None
            if self.start_time:
                duration = datetime.now() - self.start_time
                duration_minutes = int(duration.total_seconds() / 60)
            
            # Complete the run in database
            self.history_db.complete_execution_run(
                run_id=self.current_run_id,
                success=success,
                exit_code=exit_code,
                duration_minutes=duration_minutes
            )
            
            # Log final step
            outcome_desc = "Task completed successfully" if success else f"Task failed: {error_message}"
            self._log_step("completion", outcome_desc, success, error_message)
            
            # Capture output files
            if output_files:
                for file_path in output_files:
                    self._log_file_change(file_path, operation="created")
            
            # Run final verifications
            self._run_final_verifications(output_files)
            
            # Generate completion summary
            summary = self._generate_execution_summary()
            logger.info(f"Completed execution capture for run {self.current_run_id}: {summary}")
            
            # Reset state
            self.current_run_id = None
            self.step_counter = 0
            self.start_time = None
            self.file_snapshots = {}
            
        except Exception as e:
            logger.error(f"Error capturing execution outcome: {e}")
    
    def _analyze_task_complexity(self, prompt: str) -> Dict[str, Any]:
        """Analyze task complexity and type"""
        prompt_lower = prompt.lower()
        
        # Determine task type
        task_type = "simple"
        complexity = 1
        
        # Keywords that indicate different task types
        research_keywords = ['analyze', 'research', 'investigate', 'study', 'examine']
        multi_step_keywords = ['create and', 'build then', 'first.*then', 'step by step']
        cross_project_keywords = ['across projects', 'multiple repos', 'both.*and']
        automation_keywords = ['automate', 'script', 'workflow', 'pipeline']
        
        if any(keyword in prompt_lower for keyword in research_keywords):
            task_type = "research"
            complexity = 4
        elif any(re.search(keyword, prompt_lower) for keyword in multi_step_keywords):
            task_type = "multi_step"
            complexity = 6
        elif any(keyword in prompt_lower for keyword in cross_project_keywords):
            task_type = "cross_project"
            complexity = 8
        elif any(keyword in prompt_lower for keyword in automation_keywords):
            task_type = "automation"
            complexity = 7
        
        # Adjust complexity based on prompt characteristics
        if len(prompt) > 500:
            complexity += 2
        if prompt.count('\n') > 5:
            complexity += 1
        if any(keyword in prompt_lower for keyword in ['fix', 'debug', 'error']):
            complexity += 2
        
        complexity = min(complexity, 10)  # Cap at 10
        
        return {
            'type': task_type,
            'complexity': complexity,
            'indicators': {
                'length': len(prompt),
                'lines': prompt.count('\n'),
                'has_research': any(kw in prompt_lower for kw in research_keywords),
                'has_multi_step': any(re.search(kw, prompt_lower) for kw in multi_step_keywords),
                'has_debugging': any(kw in prompt_lower for kw in ['fix', 'debug', 'error'])
            }
        }
    
    def _enhance_prompt(self, original_prompt: str, task_analysis: Dict[str, Any]) -> str:
        """Enhance the prompt with additional context and clarity"""
        enhanced = original_prompt
        
        # Add context based on task type
        if task_analysis['type'] == 'multi_step':
            if 'step by step' not in original_prompt.lower():
                enhanced += "\n\nPlease approach this task step by step, documenting each phase."
        
        elif task_analysis['type'] == 'research':
            if 'analyze' not in original_prompt.lower():
                enhanced += "\n\nPlease provide a thorough analysis with supporting evidence."
        
        elif task_analysis['complexity'] >= 7:
            enhanced += "\n\nThis is a complex task - please ensure comprehensive error handling and validation."
        
        # Add safety considerations for file operations
        if any(keyword in original_prompt.lower() for keyword in ['delete', 'remove', 'modify']):
            enhanced += "\n\nPlease create backups before making destructive changes."
        
        # Add verification suggestions
        if task_analysis['complexity'] >= 5:
            enhanced += "\n\nPlease verify the solution works as expected before completing."
        
        return enhanced
    
    def _log_prompt_enhancement(self, original: str, enhanced: str, task_analysis: Dict[str, Any]):
        """Log prompt enhancement details"""
        try:
            # Calculate enhancement type
            enhancement_type = "clarification"
            if "step by step" in enhanced and "step by step" not in original:
                enhancement_type = "structure_addition"
            elif "backup" in enhanced:
                enhancement_type = "safety_improvement"
            elif "verify" in enhanced:
                enhancement_type = "validation_addition"
            
            # For now, we'll store this in the execution steps
            self._log_step("prompt_enhancement", 
                          f"Enhanced prompt: {enhancement_type}", 
                          True,
                          f"Original length: {len(original)}, Enhanced length: {len(enhanced)}")
            
        except Exception as e:
            logger.error(f"Error logging prompt enhancement: {e}")
    
    def _take_file_snapshots(self, working_directory: str):
        """Take snapshots of existing files before execution"""
        try:
            work_path = Path(working_directory)
            if work_path.exists():
                for file_path in work_path.rglob('*'):
                    if file_path.is_file() and file_path.stat().st_size < 1024*1024:  # < 1MB
                        try:
                            with open(file_path, 'rb') as f:
                                content = f.read()
                                self.file_snapshots[str(file_path)] = {
                                    'hash': hashlib.md5(content).hexdigest(),
                                    'size': len(content),
                                    'mtime': file_path.stat().st_mtime
                                }
                        except (OSError, PermissionError):
                            continue  # Skip files we can't read
        except Exception as e:
            logger.warning(f"Error taking file snapshots: {e}")
    
    def _log_file_change(self, file_path: str, operation: str = "modified"):
        """Log a file change with before/after details"""
        try:
            abs_path = str(Path(file_path).resolve())
            
            # Determine file type
            file_type = "unknown"
            if file_path.endswith(('.py', '.js', '.java', '.cpp', '.c')):
                file_type = "source"
            elif file_path.endswith(('.json', '.yaml', '.yml', '.ini', '.cfg')):
                file_type = "config"
            elif file_path.endswith(('.md', '.txt', '.rst')):
                file_type = "documentation"
            elif file_path.endswith(('.csv', '.json', '.xml')):
                file_type = "data"
            
            # Get before/after hashes
            before_hash = self.file_snapshots.get(abs_path, {}).get('hash')
            after_hash = None
            lines_added = 0
            lines_removed = 0
            
            if os.path.exists(abs_path):
                try:
                    with open(abs_path, 'rb') as f:
                        content = f.read()
                        after_hash = hashlib.md5(content).hexdigest()
                    
                    # Calculate line changes for text files
                    if file_type in ['source', 'config', 'documentation']:
                        lines_added, lines_removed = self._calculate_line_changes(abs_path)
                        
                except (OSError, PermissionError):
                    pass
            
            self.history_db.log_file_change(
                run_id=self.current_run_id,
                file_path=abs_path,
                operation=operation,
                file_type=file_type,
                before_hash=before_hash,
                after_hash=after_hash,
                lines_added=lines_added,
                lines_removed=lines_removed
            )
            
        except Exception as e:
            logger.error(f"Error logging file change: {e}")
    
    def _calculate_line_changes(self, file_path: str) -> Tuple[int, int]:
        """Calculate lines added/removed using git diff if available"""
        try:
            # Try git diff first
            result = subprocess.run(
                ['git', 'diff', '--no-index', '/dev/null', file_path],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode in [0, 1]:  # 0 or 1 are normal for git diff
                added = len([line for line in result.stdout.splitlines() if line.startswith('+')])
                removed = len([line for line in result.stdout.splitlines() if line.startswith('-')])
                return max(0, added - 1), max(0, removed - 1)  # Subtract header lines
                
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
            pass
        
        # Fallback: just count total lines as added
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = len(f.readlines())
                return lines, 0
        except (OSError, UnicodeDecodeError):
            return 0, 0
    
    def _log_step(self, step_type: str, description: str, success: bool, details: str = None):
        """Helper to log execution steps"""
        self.capture_execution_step(
            step_type=step_type,
            description=description,
            success=success,
            command=details
        )
    
    def _auto_verify(self, test_command: str, target: str):
        """Attempt to auto-run verification command"""
        try:
            logger.info(f"Auto-running verification: {test_command}")
            result = subprocess.run(
                test_command.split(),
                capture_output=True, text=True, timeout=30
            )
            
            self._log_step("auto_verification", 
                          f"Auto-verification of {target}",
                          result.returncode == 0,
                          f"Command: {test_command}, Exit code: {result.returncode}")
            
        except Exception as e:
            logger.warning(f"Auto-verification failed: {e}")
    
    def _run_final_verifications(self, output_files: List[str] = None):
        """Run final verifications on the execution results"""
        if not output_files:
            return
        
        try:
            for file_path in output_files:
                if os.path.exists(file_path):
                    # Basic file existence verification
                    self.capture_verification_result(
                        verification_type="file_existence",
                        target=file_path,
                        passed=True,
                        confidence_score=1.0
                    )
                    
                    # Syntax verification for code files
                    if file_path.endswith('.py'):
                        self._verify_python_syntax(file_path)
                    elif file_path.endswith('.json'):
                        self._verify_json_syntax(file_path)
                        
        except Exception as e:
            logger.error(f"Error running final verifications: {e}")
    
    def _verify_python_syntax(self, file_path: str):
        """Verify Python file syntax"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                compile(f.read(), file_path, 'exec')
            
            self.capture_verification_result(
                verification_type="syntax_check",
                target=file_path,
                passed=True,
                test_command=f"python -m py_compile {file_path}",
                confidence_score=0.9
            )
        except SyntaxError as e:
            self.capture_verification_result(
                verification_type="syntax_check",
                target=file_path,
                passed=False,
                test_command=f"python -m py_compile {file_path}",
                confidence_score=0.8
            )
        except Exception as e:
            logger.warning(f"Could not verify Python syntax for {file_path}: {e}")
    
    def _verify_json_syntax(self, file_path: str):
        """Verify JSON file syntax"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json.load(f)
            
            self.capture_verification_result(
                verification_type="syntax_check",
                target=file_path,
                passed=True,
                confidence_score=0.95
            )
        except json.JSONDecodeError:
            self.capture_verification_result(
                verification_type="syntax_check",
                target=file_path,
                passed=False,
                confidence_score=0.9
            )
        except Exception as e:
            logger.warning(f"Could not verify JSON syntax for {file_path}: {e}")
    
    def _generate_execution_summary(self) -> str:
        """Generate a summary of the execution"""
        try:
            if not self.current_run_id:
                return "No active run"
            
            summary = self.history_db.get_run_summary(self.current_run_id)
            
            if 'error' in summary:
                return f"Error generating summary: {summary['error']}"
            
            steps = summary.get('steps', [])
            verifications = summary.get('verifications', [])
            file_changes = summary.get('file_changes', [])
            
            total_steps = len(steps)
            successful_steps = len([s for s in steps if s['success']])
            total_verifications = len(verifications)
            passed_verifications = len([v for v in verifications if v['passed']])
            files_changed = len(file_changes)
            
            return (f"Steps: {successful_steps}/{total_steps}, "
                   f"Verifications: {passed_verifications}/{total_verifications}, "
                   f"Files: {files_changed}")
            
        except Exception as e:
            return f"Error: {e}"

class EnhancedClaudeTaskExecutor:
    """Enhanced executor that integrates with history capture middleware"""
    
    def __init__(self, task: Dict, execution_id: int, db, socketio=None):
        # Initialize the original executor
        from claude_queue_executor import ClaudeTaskExecutor
        self.original_executor = ClaudeTaskExecutor(task, execution_id, db, socketio)
        
        # Initialize history middleware
        self.history_middleware = HistoryCaptureMiddleware()
        self.history_middleware.initialize()
        
        # Start history capture
        self.run_id = self.history_middleware.start_execution_capture(task)
    
    def execute(self) -> Dict[str, Any]:
        """Execute with comprehensive history capture"""
        try:
            # Capture execution start
            self.history_middleware.capture_execution_step(
                step_type="execution_start",
                description="Starting Claude CLI execution",
                success=True
            )
            
            # Execute the original task
            result = self.original_executor.execute()
            
            # Capture intermediate steps based on stdout analysis
            self._analyze_and_capture_execution_details(result)
            
            # Capture final outcome
            self.history_middleware.capture_execution_outcome(
                success=result.get('success', False),
                exit_code=result.get('exit_code'),
                stdout=result.get('stdout'),
                stderr=result.get('stderr'),
                error_message=result.get('error_message'),
                output_files=[f['path'] for f in result.get('output_files', [])]
            )
            
            # Add history information to result
            result['history_run_id'] = self.run_id
            result['history_summary'] = self.history_middleware._generate_execution_summary()
            
            return result
            
        except Exception as e:
            # Capture execution failure
            self.history_middleware.capture_execution_outcome(
                success=False,
                error_message=str(e)
            )
            
            raise
    
    def _analyze_and_capture_execution_details(self, result: Dict[str, Any]):
        """Analyze execution output and capture detailed steps"""
        try:
            stdout = result.get('stdout', '')
            stderr = result.get('stderr', '')
            output_files = result.get('output_files', [])
            
            # Analyze stdout for file operations
            if 'created' in stdout.lower() or 'wrote' in stdout.lower():
                self.history_middleware.capture_execution_step(
                    step_type="file_creation",
                    description="Created or modified files",
                    success=True,
                    files_affected=[f['path'] for f in output_files]
                )
            
            # Analyze for error patterns
            if stderr:
                if 'permission denied' in stderr.lower():
                    self.history_middleware.capture_execution_step(
                        step_type="error_handling",
                        description="Permission denied error encountered",
                        success=False,
                        error_message="Permission denied - may need elevated privileges"
                    )
                elif 'syntax error' in stderr.lower():
                    self.history_middleware.capture_execution_step(
                        step_type="error_handling",
                        description="Syntax error in generated code",
                        success=False,
                        error_message="Syntax error detected"
                    )
            
            # Capture verification for successful executions
            if result.get('success') and output_files:
                for file_info in output_files:
                    self.history_middleware.capture_verification_result(
                        verification_type="file_creation",
                        target=file_info['path'],
                        passed=True,
                        confidence_score=0.9
                    )
            
        except Exception as e:
            logger.error(f"Error analyzing execution details: {e}")

def main():
    """Test the history middleware"""
    logging.basicConfig(level=logging.INFO)
    
    # Test the middleware
    middleware = HistoryCaptureMiddleware("test_middleware.db")
    middleware.initialize()
    
    # Simulate a task execution
    test_task = {
        'prompt': 'Create a simple Python script that prints "Hello World" and save it to hello.py',
        'working_directory': '/tmp/test',
        'model_type': 'standard'
    }
    
    try:
        run_id = middleware.start_execution_capture(test_task)
        print(f"Started capture: {run_id}")
        
        # Simulate steps
        middleware.capture_execution_step("analysis", "Analyzing request", True)
        middleware.capture_execution_step("code_generation", "Generating Python code", True, 
                                        files_affected=["hello.py"])
        middleware.capture_verification_result("syntax_check", "hello.py", True, confidence_score=0.95)
        
        # Complete execution
        middleware.capture_execution_outcome(True, 0, output_files=["hello.py"])
        
        print("History capture test completed successfully!")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    main()