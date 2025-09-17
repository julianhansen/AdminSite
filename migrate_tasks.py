#!/usr/bin/env python3
"""
Task Migration Script: HomeAssistant → ClaudeQueue
Migrates existing tasks from HomeAssistant database to new ClaudeQueue database
with enhanced two-queue system fields
"""

import sqlite3
from pathlib import Path
import json

def migrate_tasks():
    print("=== ClaudeQueue Task Migration ===")
    
    # Source and destination paths
    source_db = Path("../HomeAssistant/data/claude_queue.db")
    dest_db = Path("data/claude_queue.db")
    
    print(f"Source DB: {source_db.absolute()}")
    print(f"Destination DB: {dest_db.absolute()}")
    
    if not source_db.exists():
        print("[ERROR] Source database not found!")
        return False
    
    if not dest_db.exists():
        print("[ERROR] Destination database not found!")
        return False
    
    # Connect to both databases
    try:
        source_conn = sqlite3.connect(source_db)
        source_conn.row_factory = sqlite3.Row
        
        dest_conn = sqlite3.connect(dest_db)
        
        # Get all tasks from source
        cursor = source_conn.execute("SELECT * FROM tasks ORDER BY id ASC")
        tasks = cursor.fetchall()
        
        print(f"[INFO] Found {len(tasks)} tasks to migrate")
        
        migrated_count = 0
        
        for task in tasks:
            # Convert to dict for easier handling
            task_dict = dict(task)
            
            # Add new fields with defaults
            task_dict['queue_type'] = 'coding'  # Default all old tasks to coding queue
            task_dict['shortcode'] = None       # No shortcode for old tasks
            task_dict['agent_type'] = 'auto'    # Default agent type
            
            # Insert into destination database
            columns = [
                'name', 'description', 'prompt', 'project_context', 'priority', 'status',
                'schedule_type', 'schedule_config', 'next_run_time', 'last_run_time',
                'model_type', 'working_directory', 'timeout_minutes', 'max_retries',
                'skip_permissions', 'parent_task_id', 'conversation_context',
                'queue_type', 'shortcode', 'agent_type', 'tags', 'template_id',
                'created_at', 'updated_at', 'created_by'
            ]
            
            # Prepare values, handling missing columns gracefully
            values = []
            for col in columns:
                value = task_dict.get(col)
                values.append(value)
            
            # Create parameterized query
            placeholders = ', '.join(['?' for _ in columns])
            query = f"""
                INSERT INTO tasks ({', '.join(columns)})
                VALUES ({placeholders})
            """
            
            try:
                dest_conn.execute(query, values)
                migrated_count += 1
                print(f"[OK] Migrated task {task['id']}: {task['name'][:50]}...")
            except Exception as e:
                print(f"[ERROR] Failed to migrate task {task['id']}: {e}")
        
        # Also migrate executions if they exist
        try:
            exec_cursor = source_conn.execute("SELECT * FROM executions ORDER BY id ASC")
            executions = exec_cursor.fetchall()
            
            print(f"[INFO] Found {len(executions)} executions to migrate")
            
            for execution in executions:
                exec_dict = dict(execution)
                
                # Insert execution
                exec_columns = [
                    'task_id', 'started_at', 'completed_at', 'status', 'exit_code',
                    'tokens_used', 'cost_estimate', 'execution_time_seconds',
                    'stdout_log', 'stderr_log', 'error_message', 'result_summary',
                    'output_files', 'claude_version', 'model_used', 'retry_attempt'
                ]
                
                exec_values = [exec_dict.get(col) for col in exec_columns]
                exec_placeholders = ', '.join(['?' for _ in exec_columns])
                exec_query = f"""
                    INSERT INTO executions ({', '.join(exec_columns)})
                    VALUES ({exec_placeholders})
                """
                
                try:
                    dest_conn.execute(exec_query, exec_values)
                    print(f"[OK] Migrated execution {execution['id']}")
                except Exception as e:
                    print(f"[ERROR] Failed to migrate execution {execution['id']}: {e}")
                    
        except Exception as e:
            print(f"[INFO] No executions table to migrate: {e}")
        
        # Commit all changes
        dest_conn.commit()
        
        # Close connections
        source_conn.close()
        dest_conn.close()
        
        print(f"[SUCCESS] Migration completed! {migrated_count} tasks migrated successfully")
        print("[INFO] Restart the ClaudeQueue application to see the migrated tasks")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Migration failed: {e}")
        return False

if __name__ == "__main__":
    migrate_tasks()