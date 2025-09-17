#!/usr/bin/env python3
"""
ClaudeQueue Todo CLI Command
A command-line interface for adding tasks to ClaudeQueue with auto-routing
"""

import argparse
import sys
import time
import json
from pathlib import Path
from typing import Optional, Dict, Any
import requests

class ClaudeQueueTodoCLI:
    """CLI interface for ClaudeQueue todo management"""

    def __init__(self):
        self.base_url = "http://localhost:7600"
        self.todos_dir = Path("C:/Users/julia/ClaudeQueue/todos")
        self.pending_dir = Path("C:/Users/julia/ClaudeQueue/pending")

    def generate_claude_prompt(self, task_description: str, workflow_type: str, priority: int) -> str:
        """Generate optimized Claude prompt based on workflow type and priority"""

        priority_text = {
            1: 'HIGH PRIORITY',
            2: 'Medium-High Priority',
            3: 'Normal Priority',
            4: 'Medium-Low Priority',
            5: 'Low Priority'
        }

        workflow_context = {
            'planning': 'This is a PLANNING task - focus on research, analysis, and strategic thinking. Do not write code.',
            'coding': 'This is a CODING task - focus on implementation, debugging, and technical solutions.',
            'both': 'This is a PLANNING + CODING task - start with planning/analysis, then move to implementation.'
        }

        prompt = f"{priority_text[priority]} Task\n\n"
        prompt += f"{workflow_context[workflow_type]}\n\n"
        prompt += f"Task Description:\n{task_description}\n\n"

        if workflow_type in ['coding', 'both']:
            prompt += "Requirements:\n"
            prompt += "- **AGENT-FIRST**: Check if specialized agents exist for this type of work (DEPLOYMENT_SUBAGENT, DATABASE_ARCHITECTURE_SUBAGENT, etc.)\n"
            prompt += "- Use COORDINATOR_AGENT to route to appropriate specialist if available\n"
            prompt += "- Follow existing code patterns and conventions\n"
            prompt += "- Test your changes thoroughly\n"
            prompt += "- Provide clear implementation steps\n"
            prompt += "- Handle error cases appropriately\n\n"

        if workflow_type in ['planning', 'both']:
            prompt += "Analysis Requirements:\n"
            prompt += "- **AGENT-FIRST**: Start with COORDINATOR_AGENT to identify if specialized agents exist for this task\n"
            prompt += "- Check C:\\Users\\julia\\.claude\\agents\\shared\\ for relevant agents (DEPLOYMENT_SUBAGENT, VERIFICATION_FINISHUP_AGENT, etc.)\n"
            prompt += "- Consider multiple approaches\n"
            prompt += "- Identify potential challenges\n"
            prompt += "- Provide actionable recommendations\n"
            prompt += "- Consider system-wide impacts\n\n"

        prompt += "Context: This system follows agent-first methodology per CLAUDE.md - use existing agents rather than manual work when available.\n\n"
        prompt += "Please provide a complete solution with clear explanations."

        return prompt

    def check_server_health(self) -> bool:
        """Check if ClaudeQueue server is running"""
        try:
            response = requests.get(f"{self.base_url}/api/status", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def auto_route_to_claude_worker(self, task_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Auto-route task to appropriate Claude worker via API"""
        try:
            # Use the existing quick-add API endpoint
            api_payload = {
                'prompt': task_data['claude_prompt'],
                'project_context': 'claudequeue',
                'priority': task_data['priority'],
                'model_type': 'standard',
                'skip_permissions': True,
                'queue_type': task_data['workflow_type'] if task_data['workflow_type'] != 'both' else 'coding',
                'agent_type': 'auto'
            }

            response = requests.post(f"{self.base_url}/api/quick-add",
                                   json=api_payload,
                                   timeout=10)

            if response.status_code == 200:
                return response.json()
            else:
                return {'success': False, 'error': f'API error: {response.status_code}'}

        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Connection error: {str(e)}'}

    def create_todo_files(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create todo files with timestamp naming convention"""
        try:
            timestamp = int(time.time())
            workflow_type = task_data['workflow_type']
            priority = task_data['priority']
            content = task_data['claude_prompt']

            # Create directories if they don't exist
            self.todos_dir.mkdir(parents=True, exist_ok=True)
            self.pending_dir.mkdir(parents=True, exist_ok=True)

            files_created = []

            if workflow_type == 'both':
                # Create two files - planning first, then coding
                planning_filename = f"{timestamp}_planning_priority{priority}_task.txt"
                coding_filename = f"{timestamp + 1}_coding_priority{priority}_task.txt"

                # Create planning task file
                planning_path = self.pending_dir / planning_filename
                with open(planning_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                files_created.append(str(planning_path))

                # Create coding task file (1 second later timestamp)
                time.sleep(1)  # Ensure different timestamp
                coding_path = self.pending_dir / coding_filename
                with open(coding_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                files_created.append(str(coding_path))

            else:
                # Create single file
                filename = f"{timestamp}_{workflow_type}_priority{priority}_task.txt"
                file_path = self.pending_dir / filename

                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                files_created.append(str(file_path))

            # Also save to todos directory for reference
            todo_filename = f"{timestamp}_{workflow_type}.txt"
            todo_path = self.todos_dir / todo_filename

            # Create summary for todos directory
            todo_content = f"Task: {task_data['description']}\n"
            todo_content += f"Workflow: {workflow_type}\n"
            todo_content += f"Priority: {priority}\n"
            todo_content += f"Created: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            todo_content += f"Files: {', '.join([Path(f).name for f in files_created])}\n\n"
            todo_content += "Full Prompt:\n"
            todo_content += content

            with open(todo_path, 'w', encoding='utf-8') as f:
                f.write(todo_content)

            return {
                'success': True,
                'message': f'Todo files created successfully',
                'files_created': files_created,
                'todo_file': str(todo_path)
            }

        except Exception as e:
            return {'success': False, 'error': f'File creation error: {str(e)}'}

    def add_todo(self, description: str, workflow_type: str, priority: int) -> Dict[str, Any]:
        """Main method to add a todo task"""

        # Validate inputs
        if workflow_type not in ['planning', 'coding', 'both']:
            return {'success': False, 'error': 'Invalid workflow type. Must be: planning, coding, or both'}

        if not 1 <= priority <= 5:
            return {'success': False, 'error': 'Priority must be between 1-5'}

        # Generate Claude prompt
        claude_prompt = self.generate_claude_prompt(description, workflow_type, priority)

        task_data = {
            'description': description,
            'workflow_type': workflow_type,
            'priority': priority,
            'claude_prompt': claude_prompt
        }

        # Try auto-routing to Claude worker first (if server is available)
        if self.check_server_health():
            print("[ROUTING] ClaudeQueue server detected - attempting auto-routing...")

            # For 'both' workflow, create planning task first
            if workflow_type == 'both':
                # Create planning task first
                planning_data = task_data.copy()
                planning_data['workflow_type'] = 'planning'

                planning_result = self.auto_route_to_claude_worker(planning_data)
                if planning_result and planning_result.get('success'):
                    print(f"[SUCCESS] Planning task routed successfully: {planning_result.get('message', '')}")

                # Create coding task second
                coding_data = task_data.copy()
                coding_data['workflow_type'] = 'coding'

                coding_result = self.auto_route_to_claude_worker(coding_data)
                if coding_result and coding_result.get('success'):
                    print(f"[SUCCESS] Coding task routed successfully: {coding_result.get('message', '')}")

                    # Still create files for record keeping
                    file_result = self.create_todo_files(task_data)
                    return {
                        'success': True,
                        'message': 'Both tasks routed to ClaudeQueue and files created',
                        'planning_result': planning_result,
                        'coding_result': coding_result,
                        'file_result': file_result
                    }
            else:
                # Single workflow type
                route_result = self.auto_route_to_claude_worker(task_data)
                if route_result and route_result.get('success'):
                    print(f"[SUCCESS] Task routed successfully: {route_result.get('message', '')}")

                    # Still create files for record keeping
                    file_result = self.create_todo_files(task_data)
                    return {
                        'success': True,
                        'message': 'Task routed to ClaudeQueue and files created',
                        'route_result': route_result,
                        'file_result': file_result
                    }

        print("[FILES] Server not available - creating files for later processing...")

        # Fallback: Create files only
        return self.create_todo_files(task_data)

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='ClaudeQueue Todo CLI - Add tasks with auto-routing',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  /todo "Fix authentication bug" coding 1
  /todo "Research new deployment options" planning 2
  /todo "Implement user dashboard" both 3

Workflow Types:
  planning - Analysis, research, strategic thinking
  coding   - Implementation, debugging, technical solutions
  both     - Planning first, then coding implementation

Priority Levels:
  1 - High Priority (urgent)
  2 - Medium-High Priority
  3 - Normal Priority (default)
  4 - Medium-Low Priority
  5 - Low Priority (when convenient)
        """
    )

    parser.add_argument('description', type=str, help='Task description')
    parser.add_argument('workflow_type', choices=['planning', 'coding', 'both'],
                       help='Workflow type for task routing')
    parser.add_argument('priority', type=int, choices=[1, 2, 3, 4, 5],
                       help='Priority level (1=High, 5=Low)')

    # Parse arguments
    try:
        args = parser.parse_args()
    except SystemExit:
        return 1

    # Initialize CLI
    cli = ClaudeQueueTodoCLI()

    # Add the todo
    print(f"[TODO] Adding todo task...")
    print(f"   Description: {args.description}")
    print(f"   Workflow: {args.workflow_type}")
    print(f"   Priority: {args.priority}")
    print()

    result = cli.add_todo(args.description, args.workflow_type, args.priority)

    if result['success']:
        print(f"[SUCCESS] {result['message']}")

        if 'files_created' in result:
            print("\n[FILES] Files created:")
            for file_path in result['files_created']:
                print(f"   {file_path}")

        if 'todo_file' in result:
            print(f"\n[REFERENCE] Todo reference: {result['todo_file']}")

    else:
        print(f"[ERROR] Error: {result['error']}")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())