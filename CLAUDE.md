# ClaudeQueue - Autonomous Task Execution System

## 🚀 PROJECT CONTEXT
**Primary Goal**: Reliable autonomous execution of complex analysis and development tasks using Claude Code with agent orchestration.

### Core ClaudeQueue Components
1. **Two-Queue System** (Coding Queue + Planning Queue)
2. **Agent Integration** (Specialized agents for different task types)
3. **Task Orchestration** (Complex multi-step workflows)
4. **Output Analysis** (Automated result processing and summaries)
5. **Web Dashboard** (Real-time task monitoring and management)

## 🎯 CLAUDEQUEUE INTEGRATION - AUTONOMOUS TASK EXECUTION

### Core Integration Pattern
ClaudeQueue provides reliable autonomous execution for complex analysis and development tasks.

**Key Success**: 4-minute autonomous navigation fix + HTML categorizer enhancement
**Agents**: SIMPLE_NAVIGATION_ORCHESTRATOR executed 3 phases flawlessly

### Task Submission Best Practices

#### ✅ Use CLAUDEQUEUE_TASK_SUBMITTER Agent
**Location**: `C:\Users\julia\.claude\agents\ClaudeQueue\CLAUDEQUEUE_TASK_SUBMITTER.md`
**Problem Solved**: JSON escaping failures in curl commands
**Pattern**: Create JSON file → Submit via file reference → Parse response

```bash
# Discovery: Check ClaudeQueue Status
curl -s http://localhost:7600 | grep -o "Running.*[0-9]"
netstat -ano | findstr :7600
```

#### Agent Task Submission Template
```json
{
  "prompt": "[AGENT_INSTRUCTION_WITH_CONTEXT]",
  "shortcode": "[AUTO_GENERATED_3-4_CHARS+NUM]",
  "priority": 2,
  "model_type": "standard",
  "queue_type": "coding",
  "agent_type": "auto",
  "skip_permissions": true,
  "project_context": "[PROJECT_TYPE]"
}
```

### ClaudeQueue Output Summary System

#### Real-Time Analysis Dashboard
**Location**: http://localhost:8080/claudequeue-summary (via HansenHealth integration)
**API**: `/api/claudequeue-tasks` (JSON endpoint)

#### One-Line Summary Format
```
[CODE] | [DESCRIPTION] | [DURATION] | [VERDICT] | [KEY_FINDING]
CKA1 | ClaudeKit Analysis | 201s | REJECT | Architecture mismatch, existing agents superior
VCA1 | VS Code Extension | 145s | COMPLEMENT | IDE integration valuable, use alongside CLI
```

**Verdict Categories**: ACCEPT, REJECT, CONSIDER, PENDING

## 🎯 AGENT CREATION EXCELLENCE - 80% SUCCESS RATE

### The 20% vs 80% Problem
**Issue**: Agents work only 20% of the time when missing proper metadata
**Solution**: Always use complete YAML frontmatter

#### ✅ Proper Agent Format (80% Success Rate)
```yaml
---
name: AGENT_NAME
description: Specific purpose and capabilities
model: sonnet
color: [blue|green|red|purple|cyan|etc]
auto_execute: true
trigger_words: ["keyword1", "keyword2", "specific phrases", "task types"]
---
```

#### ❌ Broken Agent Format (20% Success Rate)
```markdown
# Agent Name
*Some description*
## Purpose
...
```

### Agent Directory Structure
```bash
# Discovery: Find all agent directories
find /c/Users/julia/.claude/agents -type d

# Current structure:
# /shared/ - General purpose agents
# /Single_Use/ - One-time orchestrators
# /ClaudeQueue/ - ClaudeQueue-specific agents
```

### Agent Discovery Commands
```bash
# Find agents by capability
ls /c/Users/julia/.claude/agents/*/*.md | xargs grep -l "trigger_words"

# Check agent metadata quality
grep -H "auto_execute:" /c/Users/julia/.claude/agents/*/*.md

# Find ClaudeQueue-specific agents
ls /c/Users/julia/.claude/agents/ClaudeQueue/*.md
```

## 🔧 CLAUDEQUEUE TECHNICAL ARCHITECTURE

### Queue System Discovery
```bash
# Check ClaudeQueue server status
curl -s http://localhost:7600 | head -20

# Monitor active tasks
curl -s http://localhost:7600/api/status 2>/dev/null || echo "API endpoint check needed"

# Check queue processes
netstat -ano | findstr :7600
tasklist | findstr python
```

### Task Lifecycle
```
1. Task Creation → JSON formatted submission
2. Queue Assignment → Coding vs Planning queue
3. Agent Selection → Auto-detect or manual specification
4. Execution → Autonomous Claude Code execution
5. Result Processing → Parse output for verdict
6. Summary Generation → One-line result format
```

## 📊 OUTPUT ANALYSIS PATTERNS

### Analysis Result Processing
**Pattern**: Convert complex analysis into actionable one-word verdicts
**Implementation**: Automated parsing from ClaudeQueue outputs

#### Verdict Logic Framework
```python
# Dynamic verdict classification (not hardcoded rules)
def classify_analysis_result(output_text):
    # Look for recommendation keywords in conclusion
    # Parse technical feasibility assessment
    # Check integration complexity vs benefit ratio
    # Return: ACCEPT | REJECT | CONSIDER | PENDING
```

### Summary Data Structure
```python
# Dynamic data format for analysis results
analysis_result = {
    'shortcode': auto_generated_code,
    'description': extracted_from_prompt,
    'duration': calculated_seconds,
    'verdict': classified_recommendation,
    'summary': key_finding_one_line,
    'completed_at': iso_timestamp
}
```

## 🎭 PLAYWRIGHT MCP SERVER SELECTION

### Quick Decision (Use When Claude Hesitates)
```bash
# mcp__playwright (original) → Simple clicks, accessibility snapshots, validation
# mcp__playwright-enhanced → iframes, code generation, HTTP monitoring, PDF export

# Decision: Need iframes/codegen/HTTP? → enhanced | Simple testing? → original
```

**Note**: VISUALISATION_EXPERT_AGENT uses original for readability checks only

## 📱 MOBILE-FIRST HTML AUTOMATION

### MOBILE_POLISH_AGENT + MCP Integration
```bash
# Quick mobile-optimized HTML generation
"Create mobile dashboard for my health data"
"Make polished responsive page with charts"

# Auto-uses:
# - mcp__context → /websites/tailwindcss (responsive utilities)
# - mcp__context → /chartjs/chart.js (mobile-friendly charts)
# - mcp__playwright → mobile viewport validation (375px)
# - VISUALISATION_EXPERT_AGENT → contrast/readability checks
```

**Result**: Minimal input → Maximum mobile polish (auto-responsive, WCAG compliant)

## 🔍 CLAUDEQUEUE AGENTS - SPECIALIZED CAPABILITIES

### ClaudeQueue-Specific Agents
**Location**: `/c/Users/julia/.claude/agents/ClaudeQueue/`

- **CLAUDEQUEUE_TASK_SUBMITTER** → Reliable task submission with JSON handling
- **CLAUDE_CODE_ENHANCEMENT_ANALYST** → Tool/framework analysis specialist
- **VSCODE_EXTENSION_ANALYST** → IDE integration assessment
- **SIMPLE_NAVIGATION_ORCHESTRATOR** → Multi-phase workflow coordination

### Agent Integration Patterns
```bash
# Discover ClaudeQueue agent capabilities
for agent in /c/Users/julia/.claude/agents/ClaudeQueue/*.md; do
    echo "=== $(basename "$agent") ==="
    grep -A 3 "trigger_words:" "$agent" 2>/dev/null || echo "No trigger words"
done
```

## 🚨 CLAUDEQUEUE RELIABILITY PATTERNS

### JSON Submission Issues
**Common Problem**: Curl JSON escaping failures
**Solution Pattern**:
```bash
# WRONG - Direct JSON in curl (escaping issues)
curl -d '{"prompt": "Complex\nmultiline\nprompt"}'

# RIGHT - File-based submission
echo '{"prompt": "Complex\nmultiline\nprompt"}' > task.json
curl -d @task.json http://localhost:7600/api/quick-add
rm task.json
```

### Task Monitoring
```bash
# Check task queue status
curl -s http://localhost:7600 | grep -E "(Running|Pending|Completed)"

# Monitor specific task progress
# (Task ID returned from submission response)
curl -s http://localhost:7600/api/task-status/[TASK_ID] 2>/dev/null || echo "Status endpoint check needed"
```

## 🔄 AUTONOMOUS WORKFLOW PATTERNS

### Successful Autonomous Patterns
1. **Navigation System Fix**:
   - SIMPLE_NAVIGATION_ORCHESTRATOR
   - 3 phases: Bug fix → Enhancement → Testing
   - 4-minute execution time
   - Zero manual intervention

2. **Tool Analysis Workflows**:
   - CLAUDE_CODE_ENHANCEMENT_ANALYST
   - Comprehensive GitHub repository analysis
   - Clear ACCEPT/REJECT/CONSIDER recommendations

### Orchestrator Design Principles
- **Single Responsibility**: One orchestrator per workflow
- **Phase-Based Execution**: Clear sequential steps
- **Safety Measures**: Backup and rollback capabilities
- **Agent Coordination**: Use existing specialized agents
- **Status Reporting**: Clear progress indicators

## 🔍 DISCOVERY PATTERNS FOR CLAUDEQUEUE

### System State Discovery
```bash
# ClaudeQueue server health
netstat -ano | findstr :7600
curl -s http://localhost:7600 | grep -c "ClaudeQueue"

# Agent ecosystem health
ls /c/Users/julia/.claude/agents/*/*.md | wc -l
grep -c "auto_execute: true" /c/Users/julia/.claude/agents/*/*.md

# Recent task activity
# (Depends on ClaudeQueue database structure - discover current schema)
find /c/Users/julia/OneDrive/Julian/PycharmProjects/ClaudeQueue -name "*.db" -o -name "*.json" | head -5
```

### Context Discovery Commands
```bash
# Find current ClaudeQueue configuration
find . -name "config*.py" -o -name "settings*.json" -o -name ".env" | head -3

# Check ClaudeQueue-integrated projects
ls /c/Users/julia/OneDrive/Julian/PycharmProjects/ | grep -v ClaudeQueue

# Discover agent trigger patterns
grep -h "trigger_words:" /c/Users/julia/.claude/agents/*/*.md | sort | uniq -c
```

## 🚨 DEATH SPIRAL PREVENTION PROTOCOL

### 🔍 **WEB DEBUG CHECKLIST - MANDATORY FOR ALL WEB ISSUES**

**CRITICAL**: Use this exact order for ANY web-related debugging:

#### 1. **Browser Console Check FIRST** (Always)
```bash
# For ALL web issues, start here:
mcp__playwright__navigate → Check console for errors
mcp__playwright__console_logs → Look for JavaScript errors
```
**Never skip this step. Browser console reveals what server logs hide.**

#### 2. **User Preference Enforcement**
- **Julian's Pattern**: "Cache clearing NEVER works" - Don't suggest it
- **Frustration Indicators**: Watch for typos, shorter responses, explicit directions
- **Pivot Triggers**: "no change", "still not working", "can you use mcp"

#### 3. **Iteration Limits - HARD STOPS**
```
MAX_ITERATIONS_SAME_APPROACH = 2
MAX_TIME_PER_APPROACH = 5 minutes

if iterations >= 2 OR time > 5min:
    STOP → Force comprehensive diagnosis
```

#### 4. **Phantom Fix Detection**
```
if agent_reports_success AND user_says_no_change:
    IMMEDIATE_VERIFICATION_REQUIRED:
    ├── Check actual file locations vs intended
    ├── Verify which server is running (ports/processes)
    ├── Compare file timestamps (did files actually change?)
    ├── Browser console check (for web issues)
    └── Generate diagnostic report
```

#### 5. **VERIFY Protocol - 6 Steps**
For EVERY change made:
1. ✅ Execute change
2. ✅ Verify file actually changed (mcp__filesystem__)
3. ✅ Check running process (bash/netstat)
4. ✅ Test with browser tools (mcp__playwright__)
5. ✅ Inspect console errors
6. ✅ Confirm user sees change

#### 6. **JavaScript-in-Python Pattern Detection**
```
Common Issue: Double backslashes in template literals
BROKEN:  await fetch(\\`/api/task/\\${taskId}\\`, {
FIXED:   await fetch(`/api/task/${taskId}`, {

Auto-validate JavaScript syntax in all Python templates
```

### 🚨 **DEATH SPIRAL TRIGGERS**

#### User Feedback Degradation Pattern:
1. "no change unfortunately" → Polite feedback
2. "still the same" → Getting shorter
3. "still not change" → **TYPO = STRESS INDICATOR**
4. "can you use mcp please" → **EXPLICIT DIRECTION = IMMEDIATE PIVOT**

#### Automatic Escalation:
- **2 failed attempts** → Force different approach
- **5 minutes elapsed** → Comprehensive diagnostic mode
- **User frustration detected** → Stop current approach immediately
- **Phantom fix detected** → Emergency verification protocol

### 🎯 **TOOL SELECTION HIERARCHY**

#### Web Issues:
1. **mcp__playwright__** (browser console) - ALWAYS FIRST
2. **mcp__filesystem__** (verify file changes)
3. **Bash** (server process verification)
4. **Last resort**: Server restart (only after above)

#### Server Issues:
1. **Bash** (logs first)
2. **mcp__filesystem__** (config verification)
3. **mcp__playwright__** (if UI involved)

### 💾 **PERMANENT USER PATTERNS**
- **Julian**: Cache clearing never works
- **Julian**: Browser console shows issues server logs miss
- **Julian**: Typos in feedback = high stress = immediate pivot needed
- **Julian**: "can you use mcp" = death spiral detected, pivot now

## 🚨 CLAUDEQUEUE ANTI-PATTERNS

### ❌ Don't Document (Goes Stale)
- Specific task IDs ("CKA1", "VCA1")
- Current queue lengths or task counts
- Exact execution times from specific runs
- Hardcoded server endpoints or ports
- Static agent file listings

### ✅ DO Document (Dynamic Guidance)
- Task submission patterns and templates
- Agent creation best practices
- Workflow orchestration principles
- Output analysis frameworks
- Discovery commands for current state
- **Death spiral prevention patterns**

## 💡 KEY CLAUDEQUEUE LEARNINGS

### Autonomous Execution Success Factors
- **Agent Quality Critical**: Proper YAML metadata = 80% vs 20% success rate
- **JSON Escaping Matters**: File-based submission prevents curl issues
- **Orchestrator Simplicity**: Simple workflows execute more reliably
- **Agent Reuse**: Leverage existing specialized agents vs creating new ones

### Task Analysis and Summary
- **One-Line Format Scales**: Rapid assessment of multiple analyses
- **Verdict Categories Work**: ACCEPT/REJECT/CONSIDER/PENDING provide clear decisions
- **Automated Classification**: Parse outputs for consistent recommendations
- **Dashboard Integration**: Visual monitoring enhances workflow

### Agent Ecosystem Evolution
- **Specialized Directories**: ClaudeQueue agents separate from general-purpose
- **Auto-Execute Capability**: Enables truly autonomous workflows
- **Trigger Word Importance**: Proper keywords improve agent discovery
- **Integration Orchestration**: Simple orchestrators coordinate complex workflows

---

**Maintained By**: Julian Hansen
**AI Assistant**: Use this document as primary context for ClaudeQueue development and autonomous task execution
**Focus**: Reliable task orchestration, agent integration, autonomous workflow patterns