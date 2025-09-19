# A/B Testing Framework for ClaudeQueue

## 🎯 Overview

The A/B Testing Framework enables empirical comparison of different approaches (text expansions, agent configurations, etc.) by running identical tasks with different variants and measuring performance metrics.

## 🚀 Quick Start

### Test Your Text Expansions

```bash
# Run a simple test comparing text expansion approaches
python test_ab_text_expansions.py

# Or choose a specific test prompt (0-5)
python test_ab_text_expansions.py --prompt-index 2

# After tasks complete, analyze results
python analyze_ab_results.py AB_20250918_120000_1234
```

### Submit Custom A/B Test

```bash
# Basic usage with default text expansions
python submit_ab_test.py "Fix the bug in user authentication"

# With custom parameters
python submit_ab_test.py "Implement new feature" \
  --name "Feature Implementation Test" \
  --iterations 3 \
  --priority 1 \
  --project medical
```

## 📊 How It Works

### 1. Test Creation
- Define variants (e.g., different text expansions)
- Create test configuration
- Generate unique test ID

### 2. Task Submission
- Submit identical base task with each variant
- Each variant gets its own Git branch
- Tasks are tagged with test ID and variant

### 3. Metrics Collection
During execution, the system automatically tracks:
- **Time Metrics**: Total time, planning time, execution time, verification time
- **Death Spiral Metrics**: Spirals detected, severity, iterations
- **Auto-Recovery Metrics**: Fixes applied, success rate, patterns used
- **Verification Metrics**: Pass/fail rates, error types
- **Discovery Metrics**: Existing solutions found, duplicates prevented
- **Intervention Metrics**: Manual interventions needed, user corrections

### 4. Results Analysis
- Aggregate metrics by variant
- Calculate performance scores
- Determine winner with confidence level
- Generate recommendations

## 🏗️ Architecture

### Core Components

#### `core/ab_testing.py`
- `ABTestManager`: Manages test lifecycle
- Database schema for tests and results
- Variant assignment logic

#### `core/branch_manager.py`
- `BranchManager`: Git branch operations
- Creates branches per variant
- Isolates changes for comparison

#### `core/ab_metrics.py`
- `ABMetricsCollector`: Tracks performance metrics
- Integrates with existing monitoring systems
- `MetricsAggregator`: Combines results across runs

#### `submit_ab_test.py`
- Command-line interface for test submission
- Handles ClaudeQueue integration
- Creates test configuration

#### `analyze_ab_results.py`
- `ABResultsAnalyzer`: Statistical analysis
- Performance scoring algorithm
- Winner determination with confidence

## 📈 Metrics Explained

### Performance Score Calculation
Each variant gets a weighted score based on:
- **Success Rate** (30%): How often tasks complete successfully
- **Speed** (20%): Average completion time
- **Death Spiral Prevention** (15%): Fewer spirals = better
- **Auto Recovery** (10%): Successful automatic fixes
- **Discovery Effectiveness** (15%): Finding existing solutions
- **Minimal Intervention** (10%): Less manual work needed

### Confidence Levels
- **High (>70%)**: Clear winner, significant difference
- **Moderate (30-70%)**: Winner shows promise, more testing recommended
- **Low (<30%)**: Results inconclusive, need more iterations

## 🔬 Example: Text Expansion Comparison

### Variant A: Discovery & Verification Focus
```
"Please start planning with COORDINATOR_AGENT using discovery-first
protocol to prevent duplicates. Include autonomous verification
(auto_verify.py) and death spiral detection..."
```

### Variant B: Proactive Prevention Focus
```
"Plan using COORDINATOR_AGENT with mandatory pre-checks:
1) DISCOVERY_AGENT for existing solutions,
2) death_spiral_engine.py for pattern detection..."
```

### Running the Test
```bash
# Submit test with both variants
python test_ab_text_expansions.py

# Monitor progress
# Watch http://localhost:7600 for task execution

# Analyze results after completion
python analyze_ab_results.py AB_20250918_120000_1234
```

### Sample Output
```
A/B TEST RESULTS ANALYSIS
Test: Text Expansion Comparison
ID: AB_20250918_120000_1234
================================================================================

📊 VARIANT COMPARISON:
+---------+------+--------------+--------------+-------+----------+
| Variant | Runs | Success Rate | Avg Duration | Score | Status   |
+---------+------+--------------+--------------+-------+----------+
| A       | 3    | 100.0%       | 145.2s       | 72.5  |          |
| B       | 3    | 66.7%        | 187.3s       | 58.3  | 🏆 WINNER|
+---------+------+--------------+--------------+-------+----------+

🎯 RESULTS:
  Winner: Variant A
  Confidence: 68.2%

💡 RECOMMENDATIONS:
  • Moderate confidence (68.2%). Variant A shows promise but more testing recommended.
  • Winning approach focuses on: discovery, verification, death_spiral
```

## 🎨 Custom Variants

Create custom variants for testing:

```python
# custom_variants.json
{
  "minimal": {
    "name": "Minimal Approach",
    "expansion": "Analyze and complete this task.",
    "focus": ["simplicity"]
  },
  "comprehensive": {
    "name": "Comprehensive Approach",
    "expansion": "Use all available agents and verification...",
    "focus": ["thoroughness", "verification"]
  }
}
```

Use with:
```bash
python submit_ab_test.py "Your task" --variants-file custom_variants.json
```

## 🌳 Git Branch Structure

Each test creates branches:
```
main/master
├── ab-test/[test-id]/variant-a    # Changes from variant A
├── ab-test/[test-id]/variant-b    # Changes from variant B
└── ab-test/[test-id]/analysis     # Comparison data
```

## 🔧 Integration with Existing Systems

The A/B testing framework automatically integrates with:
- **Death Spiral Engine**: Tracks spiral patterns per variant
- **Auto Recovery**: Measures fix success rates
- **Verification System**: Records verification failures
- **ClaudeQueue**: Task submission and tracking
- **Git**: Branch management for change isolation

## 📝 Best Practices

1. **Run Multiple Iterations**: At least 3 per variant for statistical significance
2. **Use Identical Base Prompts**: Ensure fair comparison
3. **Wait for Completion**: Let all tasks finish before analyzing
4. **Check Confidence**: High confidence (>70%) indicates clear winner
5. **Review Branch Diffs**: Examine actual code changes in variant branches

## 🚦 Interpreting Results

### Winner Selection
The variant with highest performance score wins, considering:
- Overall success rate
- Speed of completion
- Fewer death spirals
- Better auto-recovery
- Less manual intervention

### When to Trust Results
- **3+ runs per variant**: Minimum for basic confidence
- **10+ runs per variant**: Strong statistical significance
- **High confidence + clear difference**: Ready to adopt winner

### Acting on Results
1. If clear winner: Update your text expansion to use winning approach
2. If inconclusive: Run more iterations or refine variants
3. If both perform poorly: Consider entirely different approaches

## 🛠️ Troubleshooting

### No results appearing
- Check ClaudeQueue is running: `http://localhost:7600`
- Verify tasks were submitted: Check ClaudeQueue dashboard
- Tasks may still be running: Wait for completion

### Git branch errors
- Ensure you're in a Git repository
- Commit any uncommitted changes before testing
- Clean up old test branches: `git branch -D ab-test/*`

### Database errors
- Check `data/claude_queue.db` exists
- Run `python core/ab_testing.py` to initialize tables
- Verify SQLite is installed

## 📚 Advanced Usage

### Programmatic Integration
```python
from core.ab_testing import ABTestManager
from core.ab_metrics import ABMetricsCollector

# Create test
manager = ABTestManager()
test_id = manager.create_test(
    name="My Test",
    description="Testing something",
    variants=my_variants
)

# Track metrics during execution
collector = ABMetricsCollector(test_id, task_id, "A")
collector.track_death_spiral("medium")
collector.track_verification("pass")
metrics = collector.finalize(success=True)

# Analyze results
from analyze_ab_results import ABResultsAnalyzer
analyzer = ABResultsAnalyzer(test_id)
analyzer.print_report()
```

### Custom Metrics
Add custom metrics in `ab_metrics.py`:
```python
collector.metrics['custom_metric'] = value
```

## 🎯 Next Steps

1. **Start Simple**: Run the example text expansion test
2. **Analyze Results**: Use the analyzer to understand performance
3. **Iterate**: Refine your approaches based on data
4. **Scale Up**: Test other aspects like agent configurations
5. **Automate**: Integrate A/B testing into your regular workflow

The A/B Testing Framework transforms guesswork into data-driven decisions, helping you optimize your Claude Code workflows with empirical evidence.