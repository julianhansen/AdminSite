#!/usr/bin/env python3
"""
ClaudeQueue Task Execution Engine
Created: September 2025

Purpose: Execute Claude tasks using Claude CLI with proper error handling and monitoring
Follows HomeAssistant project patterns for subprocess management

Dependencies:
- subprocess (for Claude CLI execution)
- threading (for timeout handling)
- json (for result parsing)
"""

import subprocess
import threading
import time
import json
import os
import signal
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import datetime
import logging
import psutil
import tempfile
import shutil

logger = logging.getLogger(__name__)

class ClaudeTaskExecutor:
    """Executes Claude tasks using Claude CLI"""
    
    def __init__(self, task_id: int, prompt: str, project_context: str = 'general', 
                 permissions_mode: str = 'skip', db=None, socketio=None, **kwargs):
        """Initialize task executor with modular parameters"""
        self.task_id = task_id
        self.prompt = prompt
        self.project_context = project_context
        self.permissions_mode = permissions_mode
        self.db = db
        self.socketio = socketio
        
        # Execution state
        self.process = None
        self.start_time = None
        self.end_time = None
        self.cancelled = False
        self.retry_count = 0
        
        # Results
        self.stdout = ""
        self.stderr = ""
        self.exit_code = None
        self.error_message = None
        self.result_files = []
        
        # Configuration from kwargs or defaults
        self.timeout_seconds = kwargs.get('timeout_minutes', 30) * 60
        self.working_directory = kwargs.get('working_directory') or str(Path.cwd())
        self.model_type = kwargs.get('model_type', 'standard')
        self.skip_permissions = (permissions_mode == 'skip')
    
    def is_running(self) -> bool:
        """Check if execution is currently running"""
        if self.process is None:
            return False
        
        try:
            return self.process.poll() is None and not self.cancelled
        except:
            return False
    
    def execute(self) -> bool:
        """Execute the task synchronously and return success status"""
        execution_id = None  # Initialize to ensure it's always available
        try:
            self.start_time = datetime.datetime.now()

            # Create execution record if db available
            if self.db:
                execution_id = self.db.create_execution(
                    task_id=self.task_id,
                    model_used=self.model_type
                )

                self.db.update_execution(
                    execution_id,
                    status='running'
                )
            
            # Emit start event
            if self.socketio:
                self.socketio.emit('execution_started', {
                    'task_id': self.task_id,
                    'timestamp': self.start_time.isoformat()
                })
            
            # Prepare Claude CLI command
            command = self._build_claude_command()
            logger.info(f"Executing command: {' '.join(command[:3])}... (task {self.task_id})")
            
            # Create working directory if needed
            work_dir = Path(self.working_directory)
            work_dir.mkdir(parents=True, exist_ok=True)
            
            # Execute with timeout
            result = self._execute_with_timeout(command, work_dir)
            
            # Process results
            self._process_results(result)
            
            # Determine success
            success = self.exit_code == 0 and not self.cancelled
            
            # Update execution record with results
            if self.db and execution_id is not None:
                self.db.update_execution(
                    execution_id,
                    completed_at=self.end_time.isoformat() if self.end_time else None,
                    status='completed' if success else 'failed',
                    exit_code=self.exit_code,
                    stdout_log=self.stdout,
                    stderr_log=self.stderr,
                    error_message=self.error_message,
                    result_summary=self._generate_result_summary(),
                    output_files=self.result_files,
                    execution_time_seconds=self._get_execution_time_seconds()
                )

                # Track token usage (estimated)
                self._track_token_usage(execution_id)
            
            # Update task status to match execution result
            if self.db:
                task_status = 'completed' if success else 'failed'
                self.db.update_task_status(self.task_id, task_status)
            
            return success
            
        except Exception as e:
            logger.error(f"Execution error for task {self.task_id}: {e}")
            self.error_message = str(e)
            
            # Update execution as failed
            if self.db and execution_id is not None:
                self.db.update_execution(
                    execution_id,
                    completed_at=datetime.datetime.now().isoformat(),
                    status='failed',
                    error_message=str(e)
                )
            
            return False
    
    def execute_async(self):
        """Execute the task asynchronously (for background execution)"""
        try:
            success = self.execute()
            
            # Emit completion event
            if self.socketio:
                self.socketio.emit('execution_completed', {
                    'task_id': self.task_id,
                    'success': success,
                    'timestamp': datetime.datetime.now().isoformat()
                })
            
            return success
        except Exception as e:
            logger.error(f"Async execution error: {e}")
            if self.socketio:
                self.socketio.emit('execution_error', {
                    'task_id': self.task_id,
                    'error': str(e),
                    'timestamp': datetime.datetime.now().isoformat()
                })
    
    def cancel(self):
        """Cancel the running execution"""
        self.cancelled = True
        
        if self.process and self.process.poll() is None:
            try:
                # Try graceful shutdown first
                if hasattr(self.process, 'terminate'):
                    self.process.terminate()
                    
                    # Wait a bit for graceful shutdown
                    try:
                        self.process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        # Force kill if still running
                        if hasattr(self.process, 'kill'):
                            self.process.kill()
                            self.process.wait(timeout=2)
                
                logger.info(f"Cancelled execution for task {self.task_id}")
                
            except Exception as e:
                logger.error(f"Error cancelling execution for task {self.task_id}: {e}")
    
    def _build_claude_command(self) -> List[str]:
        """Build Claude CLI command"""
        import platform
        import shutil
        
        # Find claude executable - handle Windows .cmd extension
        claude_cmd = 'claude'
        if platform.system() == 'Windows':
            # Try to find the actual executable
            claude_path = shutil.which('claude')
            if claude_path:
                claude_cmd = claude_path
            else:
                # Fallback to claude.cmd for Windows
                claude_cmd = 'claude.cmd'
        
        command = [claude_cmd]
        
        # Add model selection if Opus
        if self.model_type == 'opus':
            command.extend(['--model', 'claude-3-opus-20240229'])
        
        # Add skip permissions flag if enabled
        if self.skip_permissions:
            command.append('--dangerously-skip-permissions')
        
        # Add the prompt
        command.append(self.prompt)
        
        return command
    
    def _execute_with_timeout(self, command: List[str], work_dir: Path) -> Dict[str, Any]:
        """Execute command with timeout handling"""
        try:
            # Create environment
            env = os.environ.copy()
            
            # Start process
            self.process = subprocess.Popen(
                command,
                cwd=str(work_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                bufsize=1,
                universal_newlines=True
            )
            
            # Wait with timeout
            try:
                stdout, stderr = self.process.communicate(timeout=self.timeout_seconds)
                self.exit_code = self.process.returncode
                self.stdout = stdout
                self.stderr = stderr
                self.end_time = datetime.datetime.now()
                
                return {
                    'success': True,
                    'stdout': stdout,
                    'stderr': stderr,
                    'exit_code': self.exit_code
                }
                
            except subprocess.TimeoutExpired:
                logger.warning(f"Task {self.task_id} timed out after {self.timeout_seconds}s")
                
                # Kill the process
                self.process.kill()
                stdout, stderr = self.process.communicate()
                
                self.exit_code = -1
                self.stdout = stdout
                self.stderr = stderr + f"\n[TIMEOUT] Process killed after {self.timeout_seconds} seconds"
                self.error_message = f"Task timed out after {self.timeout_seconds} seconds"
                self.end_time = datetime.datetime.now()
                
                return {
                    'success': False,
                    'stdout': stdout,
                    'stderr': self.stderr,
                    'exit_code': -1,
                    'timeout': True
                }
                
        except Exception as e:
            self.error_message = str(e)
            self.exit_code = -2
            self.end_time = datetime.datetime.now()
            
            return {
                'success': False,
                'error': str(e),
                'exit_code': -2
            }
    
    def _process_results(self, result: Dict[str, Any]):
        """Process execution results"""
        if self.cancelled:
            self.exit_code = -3
            self.error_message = "Task was cancelled"
            return
        
        # Check for common Claude CLI errors
        if self.stderr:
            if "permission denied" in self.stderr.lower():
                self.error_message = "Permission denied - consider using --dangerously-skip-permissions"
            elif "authentication" in self.stderr.lower():
                self.error_message = "Authentication error - check Claude CLI setup"
            elif "rate limit" in self.stderr.lower():
                self.error_message = "Rate limit exceeded - try again later"
            elif "token limit" in self.stderr.lower():
                self.error_message = "Token limit exceeded - reduce prompt size"
        
        # Look for created/modified files in working directory
        self._detect_output_files()
    
    def _detect_output_files(self):
        """Detect files created or modified during execution"""
        try:
            work_dir = Path(self.working_directory)
            cutoff_time = self.start_time if self.start_time else datetime.datetime.now()
            
            for file_path in work_dir.rglob('*'):
                if file_path.is_file():
                    # Check if file was modified after task start
                    mtime = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
                    if mtime >= cutoff_time:
                        # Skip common temporary files
                        if not any(pattern in file_path.name.lower() 
                                 for pattern in ['.tmp', '.temp', '~', '.log', '.cache']):
                            self.result_files.append({
                                'path': str(file_path),
                                'relative_path': str(file_path.relative_to(work_dir)),
                                'size': file_path.stat().st_size,
                                'modified': mtime.isoformat()
                            })
                            
        except Exception as e:
            logger.warning(f"Error detecting output files: {e}")
    
    def _generate_result_summary(self) -> str:
        """Generate a summary of execution results"""
        if self.cancelled:
            return "Task was cancelled by user"
        
        if self.exit_code == 0:
            file_count = len(self.result_files)
            if file_count > 0:
                return f"Task completed successfully. Created/modified {file_count} files."
            else:
                return "Task completed successfully."
        elif self.exit_code == -1:
            return f"Task timed out after {self.timeout_seconds} seconds"
        elif self.exit_code == -2:
            return f"Execution failed with error: {self.error_message}"
        else:
            return f"Task failed with exit code {self.exit_code}"
    
    def _get_execution_time_seconds(self) -> Optional[int]:
        """Get execution time in seconds"""
        if self.start_time and self.end_time:
            return int((self.end_time - self.start_time).total_seconds())
        return None
    
    def _track_token_usage(self, execution_id: int):
        """Estimate and track token usage"""
        if not self.db:
            return
            
        try:
            # This is a rough estimation - would need actual Claude API response for accuracy
            input_tokens = self._estimate_tokens(self.prompt)
            output_tokens = self._estimate_tokens(self.stdout)
            total_tokens = input_tokens + output_tokens
            
            # Rough cost estimation (would need actual pricing)
            if self.model_type == 'opus':
                cost = (input_tokens * 0.000015) + (output_tokens * 0.000075)  # Opus pricing
            else:
                cost = (input_tokens * 0.000003) + (output_tokens * 0.000015)  # Sonnet pricing
            
            # Insert token usage record
            with self.db.get_connection() as conn:
                conn.execute("""
                    INSERT INTO token_usage (
                        execution_id, tokens_input, tokens_output, tokens_total,
                        cost_estimate, model_name, model_version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    execution_id, input_tokens, output_tokens, total_tokens,
                    cost, self.model_type, 'claude-3'
                ))
            
            # Update execution with token info
            self.db.update_execution(
                execution_id,
                tokens_used=total_tokens,
                cost_estimate=cost
            )
            
        except Exception as e:
            logger.warning(f"Error tracking token usage: {e}")
    
    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation (4 characters ≈ 1 token)"""
        if not text:
            return 0
        return max(1, len(text) // 4)


class ClaudeProcessManager:
    """Manages multiple Claude processes and system resources"""
    
    def __init__(self):
        self.active_processes = {}
        self.max_memory_mb = 2048  # 2GB limit
        self.max_cpu_percent = 80
    
    def register_process(self, execution_id: int, process: subprocess.Popen):
        """Register a new process for monitoring"""
        self.active_processes[execution_id] = {
            'process': process,
            'started': datetime.datetime.now(),
            'pid': process.pid
        }
    
    def unregister_process(self, execution_id: int):
        """Remove process from monitoring"""
        if execution_id in self.active_processes:
            del self.active_processes[execution_id]
    
    def monitor_resources(self) -> Dict[str, Any]:
        """Monitor system resources and return status"""
        try:
            # Get system stats
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Monitor active processes
            process_stats = []
            for execution_id, info in self.active_processes.items():
                try:
                    process = psutil.Process(info['pid'])
                    process_stats.append({
                        'execution_id': execution_id,
                        'pid': info['pid'],
                        'cpu_percent': process.cpu_percent(),
                        'memory_mb': process.memory_info().rss / 1024 / 1024,
                        'status': process.status(),
                        'runtime_seconds': (datetime.datetime.now() - info['started']).total_seconds()
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    # Process no longer exists
                    continue
            
            return {
                'system': {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'memory_available_gb': memory.available / 1024 / 1024 / 1024,
                    'disk_percent': disk.percent,
                    'disk_free_gb': disk.free / 1024 / 1024 / 1024
                },
                'processes': process_stats,
                'active_count': len(self.active_processes)
            }
            
        except Exception as e:
            logger.error(f"Resource monitoring error: {e}")
            return {
                'error': str(e),
                'active_count': len(self.active_processes)
            }
    
    def check_resource_limits(self) -> Dict[str, Any]:
        """Check if system is approaching resource limits"""
        stats = self.monitor_resources()
        warnings = []
        
        if 'system' in stats:
            system = stats['system']
            
            if system['cpu_percent'] > self.max_cpu_percent:
                warnings.append(f"High CPU usage: {system['cpu_percent']:.1f}%")
            
            if system['memory_percent'] > 90:
                warnings.append(f"High memory usage: {system['memory_percent']:.1f}%")
            
            if system['disk_percent'] > 95:
                warnings.append(f"Low disk space: {system['disk_percent']:.1f}% used")
            
            # Check individual processes
            total_process_memory = sum(p['memory_mb'] for p in stats['processes'])
            if total_process_memory > self.max_memory_mb:
                warnings.append(f"Claude processes using {total_process_memory:.0f}MB memory")
        
        return {
            'warnings': warnings,
            'safe_to_execute': len(warnings) == 0,
            'stats': stats
        }
    
    def kill_hanging_processes(self, max_runtime_hours: int = 2) -> List[int]:
        """Kill processes that have been running too long"""
        killed = []
        max_runtime = datetime.timedelta(hours=max_runtime_hours)
        
        for execution_id, info in list(self.active_processes.items()):
            runtime = datetime.datetime.now() - info['started']
            if runtime > max_runtime:
                try:
                    process = psutil.Process(info['pid'])
                    process.terminate()
                    time.sleep(2)
                    if process.is_running():
                        process.kill()
                    killed.append(execution_id)
                    self.unregister_process(execution_id)
                    logger.warning(f"Killed hanging process {execution_id} (runtime: {runtime})")
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    self.unregister_process(execution_id)
        
        return killed

# Global process manager instance
process_manager = ClaudeProcessManager()