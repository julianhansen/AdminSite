#!/bin/bash
# ClaudeQueue Todo CLI Command Wrapper
# Usage: ./todo.sh "description" workflow_type priority

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set Python interpreter (try virtual environment first, then system Python)
PYTHON_EXE=""

if [[ -f "$SCRIPT_DIR/../.venv/bin/python" ]]; then
    PYTHON_EXE="$SCRIPT_DIR/../.venv/bin/python"
elif [[ -f "$SCRIPT_DIR/../.venv/bin/python3" ]]; then
    PYTHON_EXE="$SCRIPT_DIR/../.venv/bin/python3"
elif command -v python3 &> /dev/null; then
    PYTHON_EXE="python3"
elif command -v python &> /dev/null; then
    PYTHON_EXE="python"
else
    echo "Error: Python not found. Please install Python or activate the virtual environment."
    exit 1
fi

# Execute the Python CLI script with all arguments
"$PYTHON_EXE" "$SCRIPT_DIR/todo_cli.py" "$@"