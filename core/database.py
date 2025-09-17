#!/usr/bin/env python3
"""
ClaudeQueue Database Models and Schema
Created: September 2025

Purpose: SQLite database management for Claude task automation system
Follows HomeAssistant project patterns for consistency

Dependencies:
- sqlite3 (built-in)
- json (for JSON column support)
- datetime (for timestamp handling)
"""

import sqlite3
import json
import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ClaudeQueueDB:
    """Database manager for ClaudeQueue system"""
    
    def __init__(self, db_path: str = None):
        """Initialize database connection"""
        if db_path is None:
            # Use absolute path to ensure we use ClaudeQueue's database
            project_root = Path(__file__).parent.parent
            db_path = project_root / "data" / "claude_queue.db"
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        
        # Initialize database
        self._init_database()
        self._migrate_database()
    
    def _init_database(self):
        """Initialize database schema"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.executescript("""
                -- Tasks table for managing Claude automation tasks
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    prompt TEXT NOT NULL,
                    project_context TEXT DEFAULT 'homeassistant' CHECK (project_context IN ('homeassistant', 'medical', 'hansenemail', 'general')),
                    priority INTEGER DEFAULT 3 CHECK (priority BETWEEN 1 AND 5),
                    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'scheduled', 'running', 'completed', 'failed', 'cancelled')),
                    
                    -- Scheduling information
                    schedule_type TEXT DEFAULT 'manual' CHECK (schedule_type IN ('manual', 'time_window', 'interval', 'cron')),
                    schedule_config TEXT, -- JSON: {"window_start": "09:00", "window_end": "17:00", "days": ["mon", "tue"]}
                    next_run_time TIMESTAMP,
                    last_run_time TIMESTAMP,
                    
                    -- Execution settings
                    model_type TEXT DEFAULT 'standard' CHECK (model_type IN ('standard', 'opus')),
                    working_directory TEXT,
                    timeout_minutes INTEGER DEFAULT 30,
                    max_retries INTEGER DEFAULT 2,
                    skip_permissions BOOLEAN DEFAULT 0,
                    
                    -- Conversation continuity
                    parent_task_id INTEGER, -- Reference to parent task for conversations
                    conversation_context TEXT, -- JSON: previous messages and context
                    
                    -- Two-queue system support
                    queue_type TEXT DEFAULT 'coding' CHECK (queue_type IN ('coding', 'planning')),
                    shortcode TEXT UNIQUE, -- Short reference code (e.g., CQA1, HMHA2)
                    agent_type TEXT DEFAULT 'auto' CHECK (agent_type IN ('auto', 'coder', 'planner', 'researcher')),
                    
                    -- Metadata
                    tags TEXT, -- JSON array of tags
                    template_id TEXT, -- Reference to task templates
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by TEXT DEFAULT 'system',
                    
                    FOREIGN KEY (parent_task_id) REFERENCES tasks (id) ON DELETE SET NULL
                );
                
                -- Execution history for tracking task runs
                CREATE TABLE IF NOT EXISTS executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    
                    -- Execution details
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    status TEXT DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed', 'timeout', 'cancelled')),
                    exit_code INTEGER,
                    
                    -- Resource usage
                    tokens_used INTEGER,
                    cost_estimate REAL,
                    execution_time_seconds INTEGER,
                    
                    -- Results and outputs
                    stdout_log TEXT,
                    stderr_log TEXT,
                    error_message TEXT,
                    result_summary TEXT,
                    output_files TEXT, -- JSON array of created/modified files
                    
                    -- Metadata
                    claude_version TEXT,
                    model_used TEXT,
                    retry_attempt INTEGER DEFAULT 0,
                    
                    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
                );
                
                -- Activity patterns for learning user behavior
                CREATE TABLE IF NOT EXISTS activity_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    
                    -- Pattern identification
                    pattern_type TEXT NOT NULL CHECK (pattern_type IN ('time_of_day', 'day_of_week', 'user_activity', 'system_activity')),
                    pattern_key TEXT NOT NULL, -- e.g., 'morning_coding', 'weekend_maintenance'
                    
                    -- Pattern data
                    pattern_data TEXT NOT NULL, -- JSON: time ranges, frequency data, triggers
                    confidence_score REAL DEFAULT 0.5 CHECK (confidence_score BETWEEN 0.0 AND 1.0),
                    sample_count INTEGER DEFAULT 0,
                    
                    -- Learning metadata
                    first_observed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_triggered TIMESTAMP,
                    
                    -- Unique constraint for pattern identification
                    UNIQUE(pattern_type, pattern_key)
                );
                
                -- Configuration table for system settings
                CREATE TABLE IF NOT EXISTS configuration (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    value_type TEXT DEFAULT 'string' CHECK (value_type IN ('string', 'integer', 'float', 'boolean', 'json')),
                    
                    -- Metadata
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Unique constraint for configuration keys
                    UNIQUE(category, key)
                );
                
                -- Task templates for reusable task configurations
                CREATE TABLE IF NOT EXISTS task_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    
                    -- Template data
                    prompt_template TEXT NOT NULL,
                    default_config TEXT, -- JSON: default values for priority, model, etc.
                    
                    -- Categories and tags
                    category TEXT DEFAULT 'general',
                    tags TEXT, -- JSON array
                    
                    -- Usage tracking
                    usage_count INTEGER DEFAULT 0,
                    last_used TIMESTAMP,
                    
                    -- Metadata
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by TEXT DEFAULT 'system'
                );
                
                -- Token usage tracking for budgeting
                CREATE TABLE IF NOT EXISTS token_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id INTEGER NOT NULL,
                    
                    -- Usage details
                    tokens_input INTEGER DEFAULT 0,
                    tokens_output INTEGER DEFAULT 0,
                    tokens_total INTEGER DEFAULT 0,
                    cost_estimate REAL DEFAULT 0.0,
                    
                    -- Model information
                    model_name TEXT,
                    model_version TEXT,
                    
                    -- Timestamp
                    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    
                    FOREIGN KEY (execution_id) REFERENCES executions (id) ON DELETE CASCADE
                );
                
                -- Indexes for performance
                CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks (status);
                CREATE INDEX IF NOT EXISTS idx_tasks_next_run ON tasks (next_run_time) WHERE next_run_time IS NOT NULL;
                CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks (priority);
                CREATE INDEX IF NOT EXISTS idx_tasks_queue_type ON tasks (queue_type);
                CREATE INDEX IF NOT EXISTS idx_tasks_shortcode ON tasks (shortcode) WHERE shortcode IS NOT NULL;
                CREATE INDEX IF NOT EXISTS idx_executions_task_id ON executions (task_id);
                CREATE INDEX IF NOT EXISTS idx_executions_started_at ON executions (started_at);
                CREATE INDEX IF NOT EXISTS idx_activity_patterns_type ON activity_patterns (pattern_type);
                CREATE INDEX IF NOT EXISTS idx_configuration_category ON configuration (category);
                CREATE INDEX IF NOT EXISTS idx_token_usage_execution ON token_usage (execution_id);
                
                -- Triggers for updating timestamps
                CREATE TRIGGER IF NOT EXISTS update_tasks_timestamp 
                    AFTER UPDATE ON tasks 
                    BEGIN 
                        UPDATE tasks SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END;
                
                CREATE TRIGGER IF NOT EXISTS update_configuration_timestamp 
                    AFTER UPDATE ON configuration 
                    BEGIN 
                        UPDATE configuration SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END;
                
                CREATE TRIGGER IF NOT EXISTS update_templates_timestamp 
                    AFTER UPDATE ON task_templates 
                    BEGIN 
                        UPDATE task_templates SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END;
                """)
                
                # Insert default configuration
                self._insert_default_config(conn)
                
                logger.info("Database schema initialized successfully")
                
        except Exception as e:
            logger.error(f"Database initialization error: {e}")
            raise
    
    def _migrate_database(self):
        """Apply database migrations for existing installations"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check if project_context column exists
                cursor.execute("PRAGMA table_info(tasks)")
                columns = [column[1] for column in cursor.fetchall()]
                
                if 'project_context' not in columns:
                    logger.info("Adding project_context column to tasks table")
                    cursor.execute("""
                        ALTER TABLE tasks 
                        ADD COLUMN project_context TEXT DEFAULT 'homeassistant' 
                        CHECK (project_context IN ('homeassistant', 'medical', 'hansenemail', 'general'))
                    """)
                    conn.commit()
                    logger.info("Database migration completed: added project_context column")
                
                # Add conversation continuity columns
                if 'parent_task_id' not in columns:
                    logger.info("Adding conversation continuity columns to tasks table")
                    cursor.execute("ALTER TABLE tasks ADD COLUMN parent_task_id INTEGER")
                    cursor.execute("ALTER TABLE tasks ADD COLUMN conversation_context TEXT")
                    conn.commit()
                    logger.info("Database migration completed: added conversation continuity columns")
                
                # Add two-queue system columns
                if 'queue_type' not in columns:
                    logger.info("Adding two-queue system columns to tasks table")
                    cursor.execute("ALTER TABLE tasks ADD COLUMN queue_type TEXT DEFAULT 'coding' CHECK (queue_type IN ('coding', 'planning'))")
                    cursor.execute("ALTER TABLE tasks ADD COLUMN shortcode TEXT")
                    cursor.execute("ALTER TABLE tasks ADD COLUMN agent_type TEXT DEFAULT 'auto' CHECK (agent_type IN ('auto', 'coder', 'planner', 'researcher'))")
                    # Add indexes
                    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_queue_type ON tasks (queue_type)")
                    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_shortcode ON tasks (shortcode) WHERE shortcode IS NOT NULL")
                    conn.commit()
                    logger.info("Database migration completed: added two-queue system columns")
                
        except Exception as e:
            logger.error(f"Database migration error: {e}")
            # Don't raise - migrations should be optional
    
    def _insert_default_config(self, conn):
        """Insert default configuration values"""
        default_configs = [
            ('system', 'max_concurrent_tasks', '3', 'integer', 'Maximum concurrent task executions'),
            ('system', 'default_timeout_minutes', '30', 'integer', 'Default task timeout in minutes'),
            ('system', 'enable_learning', 'true', 'boolean', 'Enable activity pattern learning'),
            ('scheduling', 'random_delay_max_minutes', '15', 'integer', 'Maximum random delay for scheduled tasks'),
            ('scheduling', 'check_interval_seconds', '60', 'integer', 'How often to check for scheduled tasks'),
            ('claude', 'default_model', 'standard', 'string', 'Default Claude model to use'),
            ('claude', 'token_budget_daily', '100000', 'integer', 'Daily token usage budget'),
            ('claude', 'cost_budget_daily', '10.0', 'float', 'Daily cost budget in USD'),
            ('ui', 'theme', 'dark', 'string', 'UI theme preference'),
            ('ui', 'auto_refresh_interval', '30', 'integer', 'Auto refresh interval in seconds'),
        ]
        
        for category, key, value, value_type, description in default_configs:
            conn.execute("""
                INSERT OR IGNORE INTO configuration (category, key, value, value_type, description)
                VALUES (?, ?, ?, ?, ?)
            """, (category, key, value, value_type, description))
    
    def get_connection(self):
        """Get database connection with row factory"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    
    # Task management methods
    def create_task(self, name: str, prompt: str, **kwargs) -> int:
        """Create a new task"""
        with self.get_connection() as conn:
            # Prepare task data
            task_data = {
                'name': name,
                'prompt': prompt,
                'description': kwargs.get('description', ''),
                'project_context': kwargs.get('project_context', 'homeassistant'),
                'priority': kwargs.get('priority', 3),
                'schedule_type': kwargs.get('schedule_type', 'manual'),
                'schedule_config': json.dumps(kwargs.get('schedule_config', {})) if kwargs.get('schedule_config') else None,
                'model_type': kwargs.get('model_type', 'standard'),
                'working_directory': kwargs.get('working_directory'),
                'timeout_minutes': kwargs.get('timeout_minutes', 30),
                'max_retries': kwargs.get('max_retries', 2),
                'skip_permissions': 1 if kwargs.get('skip_permissions', False) else 0,
                'tags': json.dumps(kwargs.get('tags', [])),
                'template_id': kwargs.get('template_id'),
                'created_by': kwargs.get('created_by', 'user'),
                'parent_task_id': kwargs.get('parent_task_id'),
                'conversation_context': json.dumps(kwargs.get('conversation_context', {})) if kwargs.get('conversation_context') else None,
                # Two-queue system fields
                'queue_type': kwargs.get('queue_type', 'coding'),
                'shortcode': kwargs.get('shortcode'),
                'agent_type': kwargs.get('agent_type', 'auto'),
                'next_run_time': None,  # Default to None for immediate tasks
                'status': 'pending'  # Default status for immediate tasks
            }
            
            # Calculate next run time if scheduled
            if kwargs.get('schedule_type') != 'manual' and kwargs.get('schedule_config'):
                task_data['next_run_time'] = self._calculate_next_run_time(
                    kwargs['schedule_type'], kwargs['schedule_config']
                )
                task_data['status'] = 'scheduled'
            
            cursor = conn.execute("""
                INSERT INTO tasks (
                    name, prompt, description, project_context, priority, schedule_type, schedule_config,
                    model_type, working_directory, timeout_minutes, max_retries,
                    skip_permissions, tags, template_id, created_by, parent_task_id, conversation_context,
                    queue_type, shortcode, agent_type, next_run_time, status
                ) VALUES (
                    :name, :prompt, :description, :project_context, :priority, :schedule_type, :schedule_config,
                    :model_type, :working_directory, :timeout_minutes, :max_retries,
                    :skip_permissions, :tags, :template_id, :created_by, :parent_task_id, :conversation_context,
                    :queue_type, :shortcode, :agent_type, :next_run_time, :status
                )
            """, task_data)
            
            return cursor.lastrowid
    
    def get_task(self, task_id: int) -> Optional[Dict]:
        """Get task by ID"""
        with self.get_connection() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return dict(row) if row else None
    
    def get_tasks(self, status: str = None, queue_type: str = None, limit: int = 100) -> List[Dict]:
        """Get tasks with optional filtering"""
        with self.get_connection() as conn:
            query = "SELECT * FROM tasks"
            params = []
            conditions = []
            
            if status:
                conditions.append("status = ?")
                params.append(status)
            
            if queue_type:
                conditions.append("queue_type = ?")
                params.append(queue_type)
            
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            
            query += " ORDER BY priority DESC, created_at DESC LIMIT ?"
            params.append(limit)
            
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
    
    def get_task_by_shortcode(self, shortcode: str) -> Optional[Dict]:
        """Get task by shortcode"""
        with self.get_connection() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE shortcode = ?", (shortcode,)).fetchone()
            return dict(row) if row else None
    
    def update_task_status(self, task_id: int, status: str, **kwargs) -> bool:
        """Update task status and optional fields"""
        with self.get_connection() as conn:
            update_fields = ['status = ?']
            params = [status]
            
            if 'next_run_time' in kwargs:
                update_fields.append('next_run_time = ?')
                params.append(kwargs['next_run_time'])
            
            if 'last_run_time' in kwargs:
                update_fields.append('last_run_time = ?')
                params.append(kwargs['last_run_time'])
            
            params.append(task_id)
            
            cursor = conn.execute(
                f"UPDATE tasks SET {', '.join(update_fields)} WHERE id = ?",
                params
            )
            
            return cursor.rowcount > 0
    
    def get_scheduled_tasks(self, current_time: datetime.datetime = None) -> List[Dict]:
        """Get tasks that are ready to run"""
        if current_time is None:
            current_time = datetime.datetime.now()
        
        with self.get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM tasks 
                WHERE status = 'scheduled' 
                AND next_run_time IS NOT NULL 
                AND next_run_time <= ?
                ORDER BY priority DESC, next_run_time ASC
            """, (current_time.isoformat(),)).fetchall()
            
            return [dict(row) for row in rows]
    
    # Execution tracking methods
    def create_execution(self, task_id: int, **kwargs) -> int:
        """Create execution record"""
        with self.get_connection() as conn:
            execution_data = {
                'task_id': task_id,
                'claude_version': kwargs.get('claude_version'),
                'model_used': kwargs.get('model_used'),
                'retry_attempt': kwargs.get('retry_attempt', 0)
            }
            
            cursor = conn.execute("""
                INSERT INTO executions (task_id, claude_version, model_used, retry_attempt)
                VALUES (:task_id, :claude_version, :model_used, :retry_attempt)
            """, execution_data)
            
            return cursor.lastrowid
    
    def update_execution(self, execution_id: int, **kwargs) -> bool:
        """Update execution record"""
        with self.get_connection() as conn:
            update_fields = []
            params = []
            
            for field in ['completed_at', 'status', 'exit_code', 'tokens_used', 'cost_estimate',
                         'execution_time_seconds', 'stdout_log', 'stderr_log', 'error_message',
                         'result_summary', 'output_files']:
                if field in kwargs:
                    update_fields.append(f"{field} = ?")
                    value = kwargs[field]
                    if field == 'output_files' and isinstance(value, list):
                        value = json.dumps(value)
                    params.append(value)
            
            if not update_fields:
                return False
            
            params.append(execution_id)
            
            cursor = conn.execute(
                f"UPDATE executions SET {', '.join(update_fields)} WHERE id = ?",
                params
            )
            
            return cursor.rowcount > 0
    
    # Configuration methods
    def get_config(self, category: str, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT value, value_type FROM configuration WHERE category = ? AND key = ?",
                (category, key)
            ).fetchone()
            
            if not row:
                return default
            
            value, value_type = row
            
            # Convert based on type
            if value_type == 'integer':
                return int(value)
            elif value_type == 'float':
                return float(value)
            elif value_type == 'boolean':
                return value.lower() in ('true', '1', 'yes', 'on')
            elif value_type == 'json':
                return json.loads(value)
            else:
                return value
    
    def set_config(self, category: str, key: str, value: Any, value_type: str = None) -> bool:
        """Set configuration value"""
        if value_type is None:
            if isinstance(value, bool):
                value_type = 'boolean'
            elif isinstance(value, int):
                value_type = 'integer'
            elif isinstance(value, float):
                value_type = 'float'
            elif isinstance(value, (dict, list)):
                value_type = 'json'
            else:
                value_type = 'string'
        
        # Convert value to string for storage
        if value_type == 'json':
            value_str = json.dumps(value)
        elif value_type == 'boolean':
            value_str = 'true' if value else 'false'
        else:
            value_str = str(value)
        
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT OR REPLACE INTO configuration (category, key, value, value_type)
                VALUES (?, ?, ?, ?)
            """, (category, key, value_str, value_type))
            
            return cursor.rowcount > 0
    
    def _calculate_next_run_time(self, schedule_type: str, schedule_config: dict) -> str:
        """Calculate next run time based on schedule configuration"""
        # This is a simplified implementation - would need more sophisticated scheduling logic
        now = datetime.datetime.now()
        
        if schedule_type == 'interval':
            interval_minutes = schedule_config.get('interval_minutes', 60)
            next_time = now + datetime.timedelta(minutes=interval_minutes)
        elif schedule_type == 'time_window':
            # For now, just schedule for tomorrow at window start
            window_start = schedule_config.get('window_start', '09:00')
            hour, minute = map(int, window_start.split(':'))
            next_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_time <= now:
                next_time += datetime.timedelta(days=1)
        else:
            # Default to 1 hour from now
            next_time = now + datetime.timedelta(hours=1)
        
        return next_time.isoformat()

    def get_execution_history(self, task_id: int = None, limit: int = 50) -> List[Dict]:
        """Get execution history"""
        with self.get_connection() as conn:
            if task_id:
                rows = conn.execute("""
                    SELECT e.*, t.name as task_name 
                    FROM executions e 
                    JOIN tasks t ON e.task_id = t.id 
                    WHERE e.task_id = ? 
                    ORDER BY e.started_at DESC 
                    LIMIT ?
                """, (task_id, limit)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT e.*, t.name as task_name 
                    FROM executions e 
                    JOIN tasks t ON e.task_id = t.id 
                    ORDER BY e.started_at DESC 
                    LIMIT ?
                """, (limit,)).fetchall()
            
            return [dict(row) for row in rows]
    
    def get_system_stats(self) -> Dict:
        """Get system statistics"""
        with self.get_connection() as conn:
            stats = {}
            
            # Task counts by status
            task_counts = conn.execute("""
                SELECT status, COUNT(*) as count 
                FROM tasks 
                GROUP BY status
            """).fetchall()
            stats['tasks_by_status'] = {row['status']: row['count'] for row in task_counts}
            
            # Recent executions
            recent_executions = conn.execute("""
                SELECT status, COUNT(*) as count 
                FROM executions 
                WHERE started_at > datetime('now', '-24 hours')
                GROUP BY status
            """).fetchall()
            stats['recent_executions'] = {row['status']: row['count'] for row in recent_executions}
            
            # Token usage today
            token_usage = conn.execute("""
                SELECT 
                    COALESCE(SUM(tokens_total), 0) as total_tokens,
                    COALESCE(SUM(cost_estimate), 0.0) as total_cost
                FROM token_usage 
                WHERE recorded_at > datetime('now', 'start of day')
            """).fetchone()
            
            if token_usage:
                stats['daily_usage'] = {
                    'tokens': token_usage['total_tokens'],
                    'cost': float(token_usage['total_cost'])
                }
            else:
                stats['daily_usage'] = {'tokens': 0, 'cost': 0.0}
            
            return stats

# Utility function to get database instance
_db_instance = None

def get_db() -> ClaudeQueueDB:
    """Get singleton database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = ClaudeQueueDB()
    return _db_instance