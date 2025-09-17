# File Generation Coding Task Template

**Task Type**: CODING
**Queue**: Coding Queue
**Purpose**: Second stage of two-stage approach - Convert JSON output to markdown files

## Task Structure

```
SHORTCODE: GEN[N] - GENERATE MARKDOWN FILES FROM [PLANNING_TASK_ID]

PROJECT_CONTEXT: [project_name]

AGENT_TYPE: base-template-generator

PROMPT:
Generate markdown files from planning task JSON output.

**MANDATORY REQUIREMENTS:**
1. Load JSON output from planning task ID: [PLANNING_TASK_ID]
2. Use the json_to_markdown_generator.py script located in ClaudeQueue/templates/
3. Execute: python templates/json_to_markdown_generator.py [PLANNING_TASK_ID]
4. Verify all expected markdown files were created in ../[TARGET_PROJECT]/
5. Report file paths and sizes of created files

**Expected Output Files:**
- medical_analyzer_article_analysis.md
- hansenhealth_integration_opportunities.md
- implementation_roadmap.md
- claudequeue_task_breakdown.md

**Success Criteria:**
- All 4 markdown files created successfully
- Each file contains structured content with timestamps
- File sizes > 0 bytes
- Files saved in correct project directory

**Error Handling:**
- If JSON extraction fails, report the issue and suggest manual JSON provision
- If file generation fails, attempt to debug and retry once
- Report any missing or empty files

Execute the python script and report success/failure with file details.
```

## Usage Instructions

### Step 1: Planning Task Execution
Execute planning task with structured JSON output format:
```json
{
    "article_analysis": {...},
    "integration_opportunities": {...},
    "implementation_roadmap": {...},
    "task_breakdown": {...},
    "report_metadata": {...}
}
```

### Step 2: File Generation Task
Create coding task using this template:
- Replace [PLANNING_TASK_ID] with actual task ID
- Replace [TARGET_PROJECT] with destination project name
- Replace [N] with sequential generation number

### Template Variables
- `[PLANNING_TASK_ID]`: ID of completed planning task with JSON output
- `[TARGET_PROJECT]`: Destination project (HansenHealth, HomeAssistant, etc.)
- `[N]`: Sequential generation task number (1, 2, 3...)
- `[project_name]`: Project context key from config.py

## Example Usage

```
SHORTCODE: GEN1 - GENERATE MARKDOWN FILES FROM PLAN8

PROJECT_CONTEXT: medical

AGENT_TYPE: base-template-generator

PROMPT:
Generate markdown files from planning task JSON output.

**MANDATORY REQUIREMENTS:**
1. Load JSON output from planning task ID: 33
2. Use the json_to_markdown_generator.py script located in ClaudeQueue/templates/
3. Execute: python templates/json_to_markdown_generator.py 33
4. Verify all expected markdown files were created in ../HansenHealth/
5. Report file paths and sizes of created files

[... rest of template as above ...]
```

## Integration Notes

- Works with existing ClaudeQueue database structure
- Compatible with all project contexts in config.py
- Handles path resolution automatically via project configuration
- Includes comprehensive error reporting and retry logic
- Designed to work with json_to_markdown_generator.py script

## Success Indicators

✅ **Task completes with exit_code 0**
✅ **All 4 markdown files created**
✅ **Files contain proper content with timestamps**
✅ **File sizes reported and verified > 0**
✅ **Files saved in correct project directory**

---
**Created**: September 2025
**Purpose**: Two-Stage Task Approach Implementation
**Compatible**: All Hansen projects via dynamic discovery