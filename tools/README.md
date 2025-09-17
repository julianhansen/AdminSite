# ClaudeQueue Todo CLI Command

A command-line interface for adding tasks to ClaudeQueue with automatic routing to appropriate Claude workers.

## Features

- **Auto-routing**: Automatically routes tasks to appropriate Claude workers based on workflow type
- **File Creation**: Creates task files with timestamp naming convention for manual processing
- **Priority Support**: 5-level priority system (1=High, 5=Low)
- **Workflow Types**: Supports planning, coding, and combined workflows
- **Agent Integration**: Follows agent-first methodology per CLAUDE.md

## Installation

1. Run the installer:
```bash
python tools/install_todo_command.py
```

2. Add the tools directory to your PATH (if not done automatically)

## Usage

### Basic Syntax
```bash
todo "Task description" workflow_type priority
```

### Examples

```bash
# High priority coding task
todo "Fix authentication bug in login system" coding 1

# Medium priority planning task
todo "Research new deployment strategies" planning 2

# Normal priority combined workflow
todo "Implement user dashboard with analytics" both 3

# Low priority maintenance task
todo "Update documentation for API endpoints" coding 5
```

### Workflow Types

- **`planning`** - Analysis, research, strategic thinking (no code writing)
- **`coding`** - Implementation, debugging, technical solutions
- **`both`** - Planning first, then coding implementation (creates two tasks)

### Priority Levels

- **1** - High Priority (urgent)
- **2** - Medium-High Priority
- **3** - Normal Priority (default)
- **4** - Medium-Low Priority
- **5** - Low Priority (when convenient)

## How It Works

### Auto-Routing (Server Available)
1. Detects if ClaudeQueue server is running on localhost:7600
2. Routes task to appropriate Claude worker via API
3. Creates backup files for record keeping
4. Returns confirmation of successful routing

### File Creation (Server Unavailable)
1. Creates files in `C:/Users/julia/ClaudeQueue/pending/` directory
2. Uses timestamp naming: `{timestamp}_{workflow}_{priority}_task.txt`
3. For 'both' workflow: creates separate planning and coding files
4. Stores reference copy in `C:/Users/julia/ClaudeQueue/todos/` directory

### Generated Claude Prompts

The CLI automatically generates optimized Claude prompts that include:

- Priority level indication
- Workflow type context and constraints
- Agent-first methodology instructions
- Specific requirements based on workflow type
- Integration with existing ClaudeQueue patterns

## Files Created

### Pending Directory (`C:/Users/julia/ClaudeQueue/pending/`)
- Contains task files ready for processing
- Format: `{timestamp}_{workflow}_priority{priority}_task.txt`
- Compatible with existing ClaudeQueue file processing

### Todos Directory (`C:/Users/julia/ClaudeQueue/todos/`)
- Contains reference files with task metadata
- Format: `{timestamp}_{workflow}.txt`
- Includes task summary and full prompt

## Integration

### ClaudeQueue Server Integration
- Uses `/api/quick-add` endpoint for task submission
- Supports auto-detection of server availability
- Falls back to file creation if server unavailable
- Maintains compatibility with existing queue system

### Agent System Integration
- Generates prompts that prioritize existing agents
- References COORDINATOR_AGENT for task routing
- Includes agent discovery paths in prompts
- Follows agent-first methodology per CLAUDE.md

## Error Handling

- Validates workflow types and priority ranges
- Provides clear error messages for invalid inputs
- Handles server connectivity issues gracefully
- Creates directories automatically if missing
- Supports both Windows and Unix/Linux systems

## Troubleshooting

### Command Not Found
1. Verify installation completed successfully
2. Check that tools directory is in your PATH
3. Restart your terminal/command prompt
4. Run installer again if needed

### Server Connection Issues
- Command will fallback to file creation automatically
- Check if ClaudeQueue server is running on port 7600
- Verify firewall settings allow localhost connections

### File Permission Errors
- Ensure write permissions to ClaudeQueue directories
- Run command prompt as administrator if needed (Windows)
- Check directory ownership and permissions (Unix/Linux)

## Development

### Files Structure
- `todo_cli.py` - Main CLI implementation
- `todo.bat` - Windows batch wrapper
- `todo.sh` - Unix/Linux shell wrapper
- `install_todo_command.py` - Installation script

### Testing
```bash
# Test basic functionality
python tools/todo_cli.py "Test task" coding 3

# Test with server integration
python tools/todo_cli.py "Test server routing" planning 1

# Test both workflow
python tools/todo_cli.py "Test combined workflow" both 2
```

## Support

For issues or feature requests, check the ClaudeQueue project documentation or create an issue in the project repository.