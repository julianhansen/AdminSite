#!/usr/bin/env python3
"""
A/B Test Submission Script for ClaudeQueue
Submit identical tasks with different text expansions for empirical comparison
"""

import json
import argparse
import requests
import time
import sys
from pathlib import Path
from typing import Dict, List, Optional
import subprocess
import tempfile

# Add project to path
sys.path.append(str(Path(__file__).parent))

from core.ab_testing import ABTestManager, TEXT_EXPANSION_VARIANTS
from core.branch_manager import BranchManager
from core.ab_metrics import metrics_aggregator

def submit_ab_test(
    base_prompt: str,
    test_name: Optional[str] = None,
    test_description: Optional[str] = None,
    variants: Optional[Dict] = None,
    iterations: int = 1,
    project_context: str = "general",
    priority: int = 2
) -> str:
    """Submit an A/B test with multiple task iterations"""

    # Default to text expansion variants if none provided
    if variants is None:
        variants = TEXT_EXPANSION_VARIANTS

    if test_name is None:
        test_name = f"A/B Test - {time.strftime('%Y-%m-%d %H:%M')}"

    if test_description is None:
        test_description = f"Testing {len(variants)} variants with base prompt"

    # Initialize managers
    ab_manager = ABTestManager()
    branch_manager = BranchManager()

    # Create the A/B test
    test_id = ab_manager.create_test(
        name=test_name,
        description=test_description,
        variants=variants
    )

    print(f"\n✅ Created A/B test: {test_id}")
    print(f"   Name: {test_name}")
    print(f"   Variants: {list(variants.keys())}")
    print(f"   Iterations per variant: {iterations}")

    # Create branches for variants
    print("\n📦 Creating Git branches for variants...")
    branch_results = branch_manager.create_test_branches(test_id, list(variants.keys()))
    for variant, success in branch_results.items():
        status = "✅" if success else "❌"
        print(f"   {status} Branch for variant {variant}")

    # Submit tasks for each variant and iteration
    submitted_tasks = []
    base_url = "http://localhost:7600"

    print(f"\n🚀 Submitting tasks to ClaudeQueue...")

    for variant_name, variant_config in variants.items():
        for iteration in range(iterations):
            # Prepare task with variant's text expansion
            task_prompt = f"{variant_config['expansion']}\n\n{base_prompt}"

            task_data = {
                "prompt": task_prompt,
                "shortcode": f"AB{variant_name}{iteration+1}",
                "priority": priority,
                "model_type": "standard",
                "queue_type": "coding",
                "agent_type": "auto",
                "skip_permissions": True,
                "project_context": project_context,
                "ab_test_id": test_id,
                "ab_variant": variant_name
            }

            # Save to temporary file to avoid JSON escaping issues
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(task_data, f)
                temp_file = f.name

            try:
                # Submit using curl (more reliable for complex JSON)
                cmd = f'curl -X POST -H "Content-Type: application/json" -d @{temp_file} {base_url}/api/quick-add'
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

                if result.returncode == 0:
                    response = json.loads(result.stdout)
                    if response.get('success'):
                        task_id = response.get('task_id')
                        submitted_tasks.append({
                            'task_id': task_id,
                            'variant': variant_name,
                            'iteration': iteration + 1,
                            'shortcode': response.get('shortcode')
                        })

                        # Create metrics collector for this task
                        metrics_aggregator.create_collector(test_id, task_id, variant_name)

                        print(f"   ✅ Variant {variant_name}, Iteration {iteration+1}: Task {task_id} ({response.get('shortcode')})")
                    else:
                        print(f"   ❌ Variant {variant_name}, Iteration {iteration+1}: {response.get('error')}")
                else:
                    print(f"   ❌ Variant {variant_name}, Iteration {iteration+1}: Submission failed")

            except Exception as e:
                print(f"   ❌ Variant {variant_name}, Iteration {iteration+1}: Error - {str(e)}")

            finally:
                # Clean up temp file
                Path(temp_file).unlink(missing_ok=True)

            # Small delay between submissions
            time.sleep(1)

    # Summary
    print(f"\n📊 A/B Test Submission Summary")
    print(f"   Test ID: {test_id}")
    print(f"   Total tasks submitted: {len(submitted_tasks)}")
    print(f"   Tasks per variant: {iterations}")

    # Save test configuration for later analysis
    test_config = {
        'test_id': test_id,
        'test_name': test_name,
        'base_prompt': base_prompt,
        'variants': variants,
        'submitted_tasks': submitted_tasks,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }

    config_file = Path(f"ab-test-{test_id}.json")
    with open(config_file, 'w') as f:
        json.dump(test_config, f, indent=2)

    print(f"\n💾 Test configuration saved to: {config_file}")
    print(f"\n🔍 Monitor progress at: http://localhost:7600")
    print(f"📈 View results later with: python analyze_ab_results.py {test_id}")

    return test_id


def main():
    parser = argparse.ArgumentParser(description='Submit A/B test to ClaudeQueue')

    parser.add_argument(
        'prompt',
        help='Base prompt to test (will be prefixed with variant text expansions)'
    )

    parser.add_argument(
        '--name',
        help='Name for the A/B test',
        default=None
    )

    parser.add_argument(
        '--description',
        help='Description of the test',
        default=None
    )

    parser.add_argument(
        '--iterations',
        type=int,
        default=3,
        help='Number of iterations per variant (default: 3)'
    )

    parser.add_argument(
        '--project',
        choices=['homeassistant', 'medical', 'hansenemail', 'general'],
        default='general',
        help='Project context (default: general)'
    )

    parser.add_argument(
        '--priority',
        type=int,
        choices=[1, 2, 3, 4, 5],
        default=2,
        help='Task priority 1-5 (default: 2)'
    )

    parser.add_argument(
        '--variants-file',
        help='JSON file containing custom variants (optional)',
        default=None
    )

    parser.add_argument(
        '--test-expansions',
        action='store_true',
        help='Use default text expansion variants for testing'
    )

    args = parser.parse_args()

    # Load custom variants if provided
    variants = None
    if args.variants_file:
        with open(args.variants_file) as f:
            variants = json.load(f)
    elif args.test_expansions or not variants:
        # Use default text expansion variants
        variants = TEXT_EXPANSION_VARIANTS

    # Submit the A/B test
    test_id = submit_ab_test(
        base_prompt=args.prompt,
        test_name=args.name,
        test_description=args.description,
        variants=variants,
        iterations=args.iterations,
        project_context=args.project,
        priority=args.priority
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())