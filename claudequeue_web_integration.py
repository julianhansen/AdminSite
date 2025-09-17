#!/usr/bin/env python3
"""
ClaudeQueue Web Integration Helper
Provides Flask routes and API endpoints for the ClaudeQueue task summary dashboard
"""

from flask import Flask, render_template, jsonify, request
import sqlite3
import json
from datetime import datetime
import os

# This can be integrated into existing ClaudeQueue Flask app
def register_claudequeue_routes(app):
    """Register ClaudeQueue web routes to existing Flask app"""

    @app.route('/claudequeue-summary')
    def claudequeue_summary():
        """Render the ClaudeQueue task summary page"""
        return render_template('task_summary.html')

    @app.route('/api/claudequeue-tasks')
    def api_claudequeue_tasks():
        """API endpoint to fetch ClaudeQueue task data"""
        try:
            # Connect to ClaudeQueue database (adjust path as needed)
            db_path = 'claude_queue_history.db'
            if not os.path.exists(db_path):
                return jsonify([])  # Return empty array if no database

            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            # Query for recent tasks with analysis results
            cursor.execute("""
                SELECT task_id, prompt, created_at, completed_at, status, output,
                       shortcode, priority, agent_type, verdict, summary
                FROM tasks
                WHERE created_at > datetime('now', '-30 days')
                ORDER BY created_at DESC
                LIMIT 100
            """)

            tasks = []
            for row in cursor.fetchall():
                task_id, prompt, created_at, completed_at, status, output, shortcode, priority, agent_type, verdict, summary = row

                # Calculate duration if completed
                duration_seconds = None
                if created_at and completed_at:
                    start = datetime.fromisoformat(created_at)
                    end = datetime.fromisoformat(completed_at)
                    duration_seconds = int((end - start).total_seconds())

                # Extract key finding from output or summary
                key_finding = summary or "Analysis in progress..."
                if output and len(output) > 100:
                    # Try to extract conclusion from output
                    lines = output.split('\n')
                    for line in lines:
                        if any(word in line.lower() for word in ['conclusion', 'recommendation', 'result', 'verdict']):
                            key_finding = line.strip()[:200]
                            break

                # Determine verdict if not set
                if not verdict:
                    if status == 'completed':
                        if any(word in output.lower() for word in ['accept', 'approve', 'recommend']):
                            verdict = 'accept'
                        elif any(word in output.lower() for word in ['reject', 'not recommend', 'avoid']):
                            verdict = 'reject'
                        elif any(word in output.lower() for word in ['consider', 'maybe', 'potential']):
                            verdict = 'consider'
                        else:
                            verdict = 'consider'
                    else:
                        verdict = 'pending'

                task_data = {
                    'task_id': task_id,
                    'shortcode': shortcode or f"T{task_id}",
                    'description': extract_task_description(prompt),
                    'duration_seconds': duration_seconds,
                    'verdict': verdict,
                    'key_finding': key_finding[:150],  # Truncate for display
                    'created_at': created_at,
                    'status': status,
                    'view_url': f"http://localhost:7600/tasks/{task_id}"
                }
                tasks.append(task_data)

            conn.close()
            return jsonify(tasks)

        except Exception as e:
            print(f"Error fetching ClaudeQueue tasks: {e}")
            return jsonify([])

def extract_task_description(prompt):
    """Extract a concise task description from the full prompt"""
    if not prompt:
        return "Unknown Task"

    # Take first line or first 80 characters
    lines = prompt.strip().split('\n')
    first_line = lines[0]

    # Common task description patterns
    patterns = [
        "analyze", "review", "implement", "fix", "create", "update", "test",
        "research", "compare", "evaluate", "optimize", "debug"
    ]

    # If first line contains action words, use it
    if any(pattern in first_line.lower() for pattern in patterns):
        return first_line[:80] + ("..." if len(first_line) > 80 else "")

    # Otherwise, try to find a summary line
    for line in lines[:5]:  # Check first 5 lines
        if any(pattern in line.lower() for pattern in patterns):
            return line[:80] + ("..." if len(line) > 80 else "")

    # Fallback to first line
    return first_line[:80] + ("..." if len(first_line) > 80 else "")

# Standalone Flask app for testing (can be removed when integrated)
if __name__ == '__main__':
    app = Flask(__name__, template_folder='templates')
    register_claudequeue_routes(app)

    print("ClaudeQueue Web Integration starting on http://localhost:8082")
    print("Available routes:")
    print("  - /claudequeue-summary (Task Summary Dashboard)")
    print("  - /api/claudequeue-tasks (JSON API)")

    app.run(host='0.0.0.0', port=8082, debug=True)