#!/usr/bin/env python3
import sqlite3

conn = sqlite3.connect('data/claude_queue.db')
cursor = conn.cursor()

# Check task status
cursor.execute('SELECT id, shortcode, status, created_at FROM tasks WHERE id = 33')
task = cursor.fetchone()

if task:
    print(f'PLAN8 Status: {task[2]}')
    print(f'Created: {task[3]}')
else:
    print('Task not found')
    conn.close()
    exit()

# Check execution data
cursor.execute('SELECT stdout_log, stderr_log, exit_code, status FROM executions WHERE task_id = 33 ORDER BY started_at DESC LIMIT 1')
exec_data = cursor.fetchone()

if exec_data:
    print(f'Execution Status: {exec_data[3]}')
    print(f'Exit Code: {exec_data[2]}')
    print(f'Output Length: {len(exec_data[0]) if exec_data[0] else 0} chars')
    print(f'Error Length: {len(exec_data[1]) if exec_data[1] else 0} chars')

    if exec_data[0] and len(exec_data[0]) > 0:
        print('\nFirst 200 chars of output:')
        print(exec_data[0][:200] + ('...' if len(exec_data[0]) > 200 else ''))
else:
    print('No execution data found')

conn.close()