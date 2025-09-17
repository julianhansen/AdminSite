#!/usr/bin/env python3
"""
Debug script to check database field visibility
"""

import sqlite3
from pathlib import Path
from core.database import get_db

def debug_database():
    print("=== ClaudeQueue Database Debug ===")
    
    # Test direct SQLite connection
    db_path = Path("data/claude_queue.db")
    print(f"Database path: {db_path.absolute()}")
    print(f"Database exists: {db_path.exists()}")
    
    if db_path.exists():
        print(f"Database size: {db_path.stat().st_size} bytes")
    
    print("\n1. Testing direct SQLite connection:")
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        
        cursor = conn.execute("SELECT id, name, queue_type, shortcode, agent_type FROM tasks ORDER BY id DESC LIMIT 5")
        rows = cursor.fetchall()
        
        print(f"Found {len(rows)} tasks")
        for row in rows:
            print(f"ID:{row['id']} | queue_type:{repr(row['queue_type'])} | shortcode:{repr(row['shortcode'])} | agent_type:{repr(row['agent_type'])}")
            # Convert to dict to see what happens
            row_dict = dict(row)
            print(f"  dict keys: {list(row_dict.keys())}")
            print(f"  queue_type in dict: {'queue_type' in row_dict}")
            
        conn.close()
    except Exception as e:
        print(f"Direct SQLite error: {e}")
    
    print("\n2. Testing ClaudeQueue DB class:")
    try:
        db = get_db()
        tasks = db.get_tasks(limit=3)
        print(f"Found {len(tasks)} tasks via DB class")
        for task in tasks:
            print(f"ID:{task.get('id')} | keys: {len(task.keys())} | queue_type: {repr(task.get('queue_type'))}")
            print(f"  All keys: {list(task.keys())}")
            
    except Exception as e:
        print(f"DB class error: {e}")

if __name__ == "__main__":
    debug_database()