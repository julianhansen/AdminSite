"""
ClaudeQueue Comprehensive History Logging Database
Created: September 2025

Purpose: Extended database schema for complete run documentation and history tracking
- Captures original vs enhanced prompts
- Logs detailed execution context and outcomes
- Tracks verification and validation results
- Records performance metrics and analytics
- Maintains comprehensive audit trail
"""

import sqlite3
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import hashlib
import uuid

logger = logging.getLogger(__name__)

class HistoryDatabaseManager:
    """Enhanced database manager for comprehensive history logging"""
    
    def __init__(self, db_path: str = "claude_queue_history.db"):
        self.db_path = db_path
        self.connection = None
        self.schema_version = "2.0.0"
        
    def initialize_database(self):
        """Initialize enhanced database schema with history logging"""
        try:
            self.connect()
            self._create_history_schema()
            self._create_history_indices()
            self._migrate_existing_data()
            self._set_schema_version()
            self.commit()
            logger.info(f"History database initialized successfully: {self.db_path}")
            
        except Exception as e:
            logger.error(f"Error initializing history database: {e}")
            if self.connection:
                self.rollback()
            raise
        finally:
            self.close()
    
    def connect(self):
        """Connect to database with enhanced settings"""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.execute("PRAGMA synchronous = NORMAL")
        self.connection.row_factory = sqlite3.Row  # Enable column access by name
        
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def commit(self):
        """Commit transaction"""
        if self.connection:
            self.connection.commit()
    
    def rollback(self):
        """Rollback transaction"""
        if self.connection:
            self.connection.rollback()
    
    def _create_history_schema(self):
        """Create enhanced database schema for comprehensive history logging"""
        
        # Core execution runs - comprehensive documentation
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS execution_runs (
                run_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,  -- Groups related runs
                user_request TEXT NOT NULL,  -- Original user prompt
                enhanced_prompt TEXT,  -- AI-enhanced/detailed version
                task_type TEXT NOT NULL,  -- 'simple', 'research', 'multi_step', 'cross_project', 'automation'
                complexity_score INTEGER NOT NULL DEFAULT 1,  -- 1-10 complexity rating
                estimated_duration_minutes INTEGER,
                actual_duration_minutes INTEGER,
                
                -- Execution context
                working_directory TEXT,
                project_context TEXT,  -- JSON: related projects, dependencies
                system_state TEXT,  -- JSON: system conditions at start
                environment_variables TEXT,  -- JSON: relevant env vars
                
                -- Status and outcomes
                status TEXT NOT NULL DEFAULT 'pending',  -- 'pending', 'running', 'completed', 'failed', 'cancelled'
                exit_code INTEGER,
                success_rate REAL,  -- 0.0-1.0 success measurement
                
                -- Resource usage
                cpu_time_seconds REAL,
                memory_peak_mb INTEGER,
                disk_io_mb INTEGER,
                network_requests INTEGER DEFAULT 0,
                
                -- Timestamps
                created_at REAL DEFAULT (julianday('now')),
                started_at REAL,
                completed_at REAL,
                last_updated REAL DEFAULT (julianday('now'))
            )
        ''')
        
        # Prompt enhancement tracking
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS prompt_enhancements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                original_prompt TEXT NOT NULL,
                enhanced_prompt TEXT NOT NULL,
                enhancement_type TEXT NOT NULL,  -- 'clarification', 'context_addition', 'safety_improvement'
                enhancement_reason TEXT,
                confidence_improvement REAL,  -- How much this improved execution confidence
                created_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # Detailed execution steps and outcomes
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS execution_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                step_number INTEGER NOT NULL,
                step_type TEXT NOT NULL,  -- 'analysis', 'file_operation', 'api_call', 'verification'
                step_description TEXT NOT NULL,
                command_executed TEXT,
                expected_outcome TEXT,
                actual_outcome TEXT,
                success BOOLEAN NOT NULL,
                duration_seconds REAL,
                error_message TEXT,
                files_affected TEXT,  -- JSON: list of files
                created_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # Verification and validation results
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS verification_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                verification_type TEXT NOT NULL,  -- 'syntax_check', 'functionality_test', 'integration_test'
                verification_target TEXT NOT NULL,  -- What was being verified
                test_command TEXT,
                expected_result TEXT,
                actual_result TEXT,
                passed BOOLEAN NOT NULL,
                confidence_score REAL,  -- 0.0-1.0
                evidence TEXT,  -- JSON: supporting evidence
                performed_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # File system impact tracking
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS file_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT,  -- 'source', 'config', 'documentation', 'data'
                operation TEXT NOT NULL,  -- 'created', 'modified', 'deleted', 'moved'
                before_hash TEXT,  -- File hash before change
                after_hash TEXT,  -- File hash after change
                size_before INTEGER,
                size_after INTEGER,
                line_changes_added INTEGER DEFAULT 0,
                line_changes_removed INTEGER DEFAULT 0,
                backup_created BOOLEAN DEFAULT FALSE,
                backup_path TEXT,
                created_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # Performance metrics and analytics
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                metric_category TEXT NOT NULL,  -- 'execution', 'resource', 'quality', 'user_satisfaction'
                metric_name TEXT NOT NULL,
                metric_value REAL NOT NULL,
                metric_unit TEXT,
                measurement_time REAL DEFAULT (julianday('now')),
                context_data TEXT,  -- JSON: additional context
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # Token usage and cost tracking
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS token_usage_detailed (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                operation_type TEXT NOT NULL,  -- 'initial_analysis', 'code_generation', 'verification'
                model_name TEXT NOT NULL,
                tokens_input INTEGER NOT NULL,
                tokens_output INTEGER NOT NULL,
                tokens_total INTEGER NOT NULL,
                cost_estimate REAL,
                api_calls_count INTEGER DEFAULT 1,
                latency_ms INTEGER,
                created_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # Error and issue tracking
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS execution_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                issue_type TEXT NOT NULL,  -- 'error', 'warning', 'performance', 'quality'
                severity TEXT NOT NULL,  -- 'low', 'medium', 'high', 'critical'
                issue_category TEXT,  -- 'syntax', 'logic', 'permission', 'dependency'
                description TEXT NOT NULL,
                stack_trace TEXT,
                resolution_attempted TEXT,
                resolved BOOLEAN DEFAULT FALSE,
                resolution_method TEXT,
                detected_at REAL DEFAULT (julianday('now')),
                resolved_at REAL,
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # Success patterns and learning
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS success_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_name TEXT UNIQUE NOT NULL,
                pattern_type TEXT NOT NULL,  -- 'task_approach', 'error_resolution', 'optimization'
                pattern_description TEXT NOT NULL,
                success_indicators TEXT,  -- JSON: list of success indicators
                failure_indicators TEXT,  -- JSON: list of failure indicators
                usage_count INTEGER DEFAULT 0,
                success_rate REAL DEFAULT 0.0,
                last_used REAL,
                created_at REAL DEFAULT (julianday('now')),
                updated_at REAL DEFAULT (julianday('now'))
            )
        ''')
        
        # Cross-run relationships and dependencies
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS run_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_run_id TEXT NOT NULL,
                child_run_id TEXT NOT NULL,
                relationship_type TEXT NOT NULL,  -- 'dependency', 'follow_up', 'fix', 'enhancement'
                relationship_strength REAL DEFAULT 1.0,  -- 0.0-1.0
                created_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (parent_run_id) REFERENCES execution_runs (run_id),
                FOREIGN KEY (child_run_id) REFERENCES execution_runs (run_id),
                UNIQUE(parent_run_id, child_run_id, relationship_type)
            )
        ''')
        
        # User feedback and satisfaction
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS user_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                feedback_type TEXT NOT NULL,  -- 'satisfaction', 'quality', 'suggestion'
                rating INTEGER,  -- 1-5 or 1-10 scale
                feedback_text TEXT,
                categories TEXT,  -- JSON: list of feedback categories
                actionable_items TEXT,  -- JSON: specific improvement suggestions
                provided_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
        # System configuration snapshot
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS system_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                snapshot_type TEXT NOT NULL,  -- 'before', 'after', 'error'
                system_info TEXT NOT NULL,  -- JSON: system information
                process_list TEXT,  -- JSON: running processes
                network_config TEXT,  -- JSON: network configuration
                environment_vars TEXT,  -- JSON: environment variables
                disk_usage TEXT,  -- JSON: disk usage statistics
                taken_at REAL DEFAULT (julianday('now')),
                FOREIGN KEY (run_id) REFERENCES execution_runs (run_id)
            )
        ''')
        
    def _create_history_indices(self):
        """Create indices for optimal query performance"""
        
        indices = [
            # Execution runs indices
            "CREATE INDEX IF NOT EXISTS idx_execution_runs_session ON execution_runs(session_id)",
            "CREATE INDEX IF NOT EXISTS idx_execution_runs_status ON execution_runs(status)",
            "CREATE INDEX IF NOT EXISTS idx_execution_runs_type ON execution_runs(task_type)",
            "CREATE INDEX IF NOT EXISTS idx_execution_runs_complexity ON execution_runs(complexity_score)",
            "CREATE INDEX IF NOT EXISTS idx_execution_runs_created ON execution_runs(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_execution_runs_duration ON execution_runs(actual_duration_minutes)",
            
            # Prompt enhancements indices
            "CREATE INDEX IF NOT EXISTS idx_prompt_enhancements_run ON prompt_enhancements(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_prompt_enhancements_type ON prompt_enhancements(enhancement_type)",
            
            # Execution steps indices
            "CREATE INDEX IF NOT EXISTS idx_execution_steps_run ON execution_steps(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_execution_steps_type ON execution_steps(step_type)",
            "CREATE INDEX IF NOT EXISTS idx_execution_steps_success ON execution_steps(success)",
            
            # Verification results indices
            "CREATE INDEX IF NOT EXISTS idx_verification_results_run ON verification_results(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_verification_results_type ON verification_results(verification_type)",
            "CREATE INDEX IF NOT EXISTS idx_verification_results_passed ON verification_results(passed)",
            
            # File changes indices
            "CREATE INDEX IF NOT EXISTS idx_file_changes_run ON file_changes(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_file_changes_file ON file_changes(file_path)",
            "CREATE INDEX IF NOT EXISTS idx_file_changes_operation ON file_changes(operation)",
            
            # Performance metrics indices
            "CREATE INDEX IF NOT EXISTS idx_performance_metrics_run ON performance_metrics(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_performance_metrics_category ON performance_metrics(metric_category)",
            "CREATE INDEX IF NOT EXISTS idx_performance_metrics_name ON performance_metrics(metric_name)",
            
            # Token usage indices
            "CREATE INDEX IF NOT EXISTS idx_token_usage_run ON token_usage_detailed(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_token_usage_model ON token_usage_detailed(model_name)",
            "CREATE INDEX IF NOT EXISTS idx_token_usage_operation ON token_usage_detailed(operation_type)",
            
            # Issues indices
            "CREATE INDEX IF NOT EXISTS idx_execution_issues_run ON execution_issues(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_execution_issues_type ON execution_issues(issue_type)",
            "CREATE INDEX IF NOT EXISTS idx_execution_issues_severity ON execution_issues(severity)",
            "CREATE INDEX IF NOT EXISTS idx_execution_issues_resolved ON execution_issues(resolved)",
            
            # Success patterns indices
            "CREATE INDEX IF NOT EXISTS idx_success_patterns_type ON success_patterns(pattern_type)",
            "CREATE INDEX IF NOT EXISTS idx_success_patterns_rate ON success_patterns(success_rate)",
            "CREATE INDEX IF NOT EXISTS idx_success_patterns_usage ON success_patterns(usage_count)",
            
            # Relationships indices
            "CREATE INDEX IF NOT EXISTS idx_run_relationships_parent ON run_relationships(parent_run_id)",
            "CREATE INDEX IF NOT EXISTS idx_run_relationships_child ON run_relationships(child_run_id)",
            "CREATE INDEX IF NOT EXISTS idx_run_relationships_type ON run_relationships(relationship_type)",
            
            # User feedback indices
            "CREATE INDEX IF NOT EXISTS idx_user_feedback_run ON user_feedback(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_feedback_type ON user_feedback(feedback_type)",
            "CREATE INDEX IF NOT EXISTS idx_user_feedback_rating ON user_feedback(rating)",
            
            # System snapshots indices
            "CREATE INDEX IF NOT EXISTS idx_system_snapshots_run ON system_snapshots(run_id)",
            "CREATE INDEX IF NOT EXISTS idx_system_snapshots_type ON system_snapshots(snapshot_type)"
        ]
        
        for index_sql in indices:
            self.connection.execute(index_sql)
    
    def _migrate_existing_data(self):
        """Migrate data from existing database if it exists"""
        try:
            # Check if old database exists
            old_db_path = "claude_queue.db"
            if os.path.exists(old_db_path):
                logger.info("Migrating data from existing database...")
                # This would contain migration logic
                # For now, we'll create the tables and let them be populated by new runs
        except Exception as e:
            logger.warning(f"Migration warning: {e}")
    
    def _set_schema_version(self):
        """Set current schema version"""
        self.connection.execute('''
            CREATE TABLE IF NOT EXISTS schema_info (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at REAL DEFAULT (julianday('now'))
            )
        ''')
        
        self.connection.execute('''
            INSERT OR REPLACE INTO schema_info (key, value, updated_at)
            VALUES ('version', ?, julianday('now'))
        ''', (self.schema_version,))
    
    def start_execution_run(self, user_request: str, enhanced_prompt: str = None, 
                           task_type: str = "simple", complexity_score: int = 1,
                           working_directory: str = None) -> str:
        """Start a new execution run and return run_id"""
        run_id = str(uuid.uuid4())
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + run_id[:8]
        
        try:
            self.connect()
            
            self.connection.execute('''
                INSERT INTO execution_runs (
                    run_id, session_id, user_request, enhanced_prompt, 
                    task_type, complexity_score, working_directory,
                    status, started_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'running', julianday('now'))
            ''', (run_id, session_id, user_request, enhanced_prompt, 
                  task_type, complexity_score, working_directory))
            
            self.commit()
            logger.info(f"Started execution run {run_id}")
            return run_id
            
        except Exception as e:
            logger.error(f"Error starting execution run: {e}")
            if self.connection:
                self.rollback()
            raise
        finally:
            self.close()
    
    def complete_execution_run(self, run_id: str, success: bool, 
                             exit_code: int = None, duration_minutes: int = None):
        """Complete an execution run with results"""
        try:
            self.connect()
            
            status = 'completed' if success else 'failed'
            success_rate = 1.0 if success else 0.0
            
            self.connection.execute('''
                UPDATE execution_runs 
                SET status = ?, success_rate = ?, exit_code = ?,
                    actual_duration_minutes = ?, completed_at = julianday('now'),
                    last_updated = julianday('now')
                WHERE run_id = ?
            ''', (status, success_rate, exit_code, duration_minutes, run_id))
            
            self.commit()
            logger.info(f"Completed execution run {run_id} with status {status}")
            
        except Exception as e:
            logger.error(f"Error completing execution run: {e}")
            if self.connection:
                self.rollback()
            raise
        finally:
            self.close()
    
    def log_execution_step(self, run_id: str, step_number: int, step_type: str,
                          step_description: str, success: bool, 
                          command_executed: str = None, duration_seconds: float = None,
                          files_affected: List[str] = None, error_message: str = None):
        """Log a detailed execution step"""
        try:
            self.connect()
            
            files_json = json.dumps(files_affected) if files_affected else None
            
            self.connection.execute('''
                INSERT INTO execution_steps (
                    run_id, step_number, step_type, step_description,
                    command_executed, success, duration_seconds,
                    files_affected, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (run_id, step_number, step_type, step_description,
                  command_executed, success, duration_seconds,
                  files_json, error_message))
            
            self.commit()
            
        except Exception as e:
            logger.error(f"Error logging execution step: {e}")
        finally:
            self.close()
    
    def log_verification_result(self, run_id: str, verification_type: str,
                               verification_target: str, passed: bool,
                               test_command: str = None, confidence_score: float = None):
        """Log verification/validation results"""
        try:
            self.connect()
            
            self.connection.execute('''
                INSERT INTO verification_results (
                    run_id, verification_type, verification_target,
                    test_command, passed, confidence_score
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (run_id, verification_type, verification_target,
                  test_command, passed, confidence_score))
            
            self.commit()
            
        except Exception as e:
            logger.error(f"Error logging verification result: {e}")
        finally:
            self.close()
    
    def log_file_change(self, run_id: str, file_path: str, operation: str,
                       file_type: str = None, before_hash: str = None,
                       after_hash: str = None, lines_added: int = 0,
                       lines_removed: int = 0):
        """Log file system changes"""
        try:
            self.connect()
            
            # Get file sizes
            size_before = None
            size_after = None
            if os.path.exists(file_path):
                size_after = os.path.getsize(file_path)
            
            self.connection.execute('''
                INSERT INTO file_changes (
                    run_id, file_path, file_type, operation,
                    before_hash, after_hash, size_before, size_after,
                    line_changes_added, line_changes_removed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (run_id, file_path, file_type, operation,
                  before_hash, after_hash, size_before, size_after,
                  lines_added, lines_removed))
            
            self.commit()
            
        except Exception as e:
            logger.error(f"Error logging file change: {e}")
        finally:
            self.close()
    
    def get_run_summary(self, run_id: str) -> Dict[str, Any]:
        """Get comprehensive summary of a run"""
        try:
            self.connect()
            
            # Get basic run info
            run_info = self.connection.execute('''
                SELECT * FROM execution_runs WHERE run_id = ?
            ''', (run_id,)).fetchone()
            
            if not run_info:
                return {"error": "Run not found"}
            
            # Get steps
            steps = self.connection.execute('''
                SELECT * FROM execution_steps WHERE run_id = ? ORDER BY step_number
            ''', (run_id,)).fetchall()
            
            # Get verifications
            verifications = self.connection.execute('''
                SELECT * FROM verification_results WHERE run_id = ?
            ''', (run_id,)).fetchall()
            
            # Get file changes
            file_changes = self.connection.execute('''
                SELECT * FROM file_changes WHERE run_id = ?
            ''', (run_id,)).fetchall()
            
            # Get issues
            issues = self.connection.execute('''
                SELECT * FROM execution_issues WHERE run_id = ?
            ''', (run_id,)).fetchall()
            
            return {
                "run_info": dict(run_info),
                "steps": [dict(row) for row in steps],
                "verifications": [dict(row) for row in verifications],
                "file_changes": [dict(row) for row in file_changes],
                "issues": [dict(row) for row in issues]
            }
            
        except Exception as e:
            logger.error(f"Error getting run summary: {e}")
            return {"error": str(e)}
        finally:
            self.close()
    
    def get_history_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive analytics for recent history"""
        try:
            self.connect()
            
            cutoff = datetime.now() - timedelta(days=days)
            cutoff_julian = (cutoff - datetime(1900, 1, 1)).days + 2415021
            
            # Success rate by task type
            success_by_type = self.connection.execute('''
                SELECT task_type, 
                       COUNT(*) as total_runs,
                       AVG(success_rate) as avg_success_rate,
                       AVG(actual_duration_minutes) as avg_duration
                FROM execution_runs 
                WHERE created_at >= ?
                GROUP BY task_type
                ORDER BY total_runs DESC
            ''', (cutoff_julian,)).fetchall()
            
            # Most common issues
            common_issues = self.connection.execute('''
                SELECT issue_type, issue_category, COUNT(*) as frequency
                FROM execution_issues ei
                JOIN execution_runs er ON ei.run_id = er.run_id
                WHERE er.created_at >= ?
                GROUP BY issue_type, issue_category
                ORDER BY frequency DESC
                LIMIT 10
            ''', (cutoff_julian,)).fetchall()
            
            # Performance trends
            performance_trends = self.connection.execute('''
                SELECT DATE(created_at) as date,
                       AVG(actual_duration_minutes) as avg_duration,
                       AVG(success_rate) as avg_success_rate,
                       COUNT(*) as run_count
                FROM execution_runs
                WHERE created_at >= ?
                GROUP BY DATE(created_at)
                ORDER BY date
            ''', (cutoff_julian,)).fetchall()
            
            return {
                "success_by_type": [dict(row) for row in success_by_type],
                "common_issues": [dict(row) for row in common_issues],
                "performance_trends": [dict(row) for row in performance_trends],
                "period_days": days
            }
            
        except Exception as e:
            logger.error(f"Error getting history analytics: {e}")
            return {"error": str(e)}
        finally:
            self.close()

def main():
    """Test the history database system"""
    logging.basicConfig(level=logging.INFO)
    
    # Initialize database
    db = HistoryDatabaseManager("test_history.db")
    
    try:
        # Create schema
        print("Initializing history database...")
        db.initialize_database()
        
        # Test creating a run
        print("Testing run creation...")
        run_id = db.start_execution_run(
            user_request="Fix the authentication bug in the login system",
            enhanced_prompt="Analyze and fix authentication bug: check token validation, session management, and error handling in login system",
            task_type="multi_step",
            complexity_score=7,
            working_directory="/home/user/project"
        )
        
        # Test logging steps
        print("Testing step logging...")
        db.log_execution_step(run_id, 1, "analysis", "Analyzing login system code", True, duration_seconds=45.2)
        db.log_execution_step(run_id, 2, "file_operation", "Fixed token validation logic", True, 
                             files_affected=["auth.py", "utils.py"], duration_seconds=120.5)
        
        # Test verification
        print("Testing verification logging...")
        db.log_verification_result(run_id, "functionality_test", "login system", True, 
                                  test_command="python test_auth.py", confidence_score=0.95)
        
        # Complete the run
        print("Completing run...")
        db.complete_execution_run(run_id, success=True, duration_minutes=15)
        
        # Get summary
        print("Getting run summary...")
        summary = db.get_run_summary(run_id)
        print(f"Run summary: {json.dumps(summary, indent=2, default=str)}")
        
        print("History database testing completed successfully!")
        
    except Exception as e:
        print(f"Error: {e}")
        logging.error(f"Database operation failed: {e}")

if __name__ == '__main__':
    main()