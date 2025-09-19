#!/usr/bin/env python3
"""
Example A/B Test: Text Expansion Comparison
Tests the two different text expansion approaches to see which performs better
"""

import sys
from pathlib import Path

# Add project to path
sys.path.append(str(Path(__file__).parent))

from submit_ab_test import submit_ab_test
from core.ab_testing import TEXT_EXPANSION_VARIANTS

# Example test prompts that would benefit from good planning
TEST_PROMPTS = [
    "Fix the navigation menu not responding to clicks on mobile devices",
    "Add a dark mode toggle to the settings page",
    "Implement user authentication with email and password",
    "Debug why the API is returning 404 errors for valid endpoints",
    "Create a data export feature that saves user data as CSV",
    "Optimize the database queries that are causing slow page loads"
]

def run_text_expansion_test(prompt_index: int = 0):
    """Run A/B test comparing text expansion variants"""

    # Select test prompt
    if prompt_index >= len(TEST_PROMPTS):
        prompt_index = 0

    test_prompt = TEST_PROMPTS[prompt_index]

    print("=" * 80)
    print("A/B TEST: Text Expansion Comparison")
    print("=" * 80)
    print(f"\nBase Prompt: {test_prompt}")
    print("\nVariants being tested:")

    for variant_name, variant_config in TEXT_EXPANSION_VARIANTS.items():
        print(f"\n  Variant {variant_name}: {variant_config['name']}")
        print(f"    Focus: {', '.join(variant_config['focus'])}")
        # Show first 150 chars of expansion
        expansion_preview = variant_config['expansion'][:150] + "..."
        print(f"    Expansion: {expansion_preview}")

    print("\n" + "-" * 80)

    # Submit the A/B test
    test_id = submit_ab_test(
        base_prompt=test_prompt,
        test_name=f"Text Expansion Test - {test_prompt[:30]}...",
        test_description="Comparing discovery-focused vs prevention-focused text expansions",
        variants=TEXT_EXPANSION_VARIANTS,
        iterations=2,  # Run each variant twice for statistical significance
        project_context="general",
        priority=2
    )

    print("\n" + "=" * 80)
    print("A/B TEST SUBMITTED SUCCESSFULLY")
    print("=" * 80)
    print(f"\nTest ID: {test_id}")
    print(f"\nWhat happens next:")
    print("1. Claude will execute both variants of the task")
    print("2. Metrics will be collected automatically:")
    print("   - Time to completion")
    print("   - Death spirals detected")
    print("   - Auto-fixes applied")
    print("   - Manual interventions needed")
    print("   - Discovery hits")
    print("   - Verification failures")
    print("\n3. Each variant's changes will be saved in separate Git branches")
    print("\n4. After tasks complete, analyze results with:")
    print(f"   python analyze_ab_results.py {test_id}")
    print("\n5. The analysis will show which text expansion approach works better")
    print("\n" + "=" * 80)

    return test_id

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Run A/B test for text expansions')
    parser.add_argument(
        '--prompt-index',
        type=int,
        default=0,
        help=f'Index of test prompt to use (0-{len(TEST_PROMPTS)-1})'
    )

    args = parser.parse_args()

    # Show available prompts if index is out of range
    if args.prompt_index < 0 or args.prompt_index >= len(TEST_PROMPTS):
        print("Available test prompts:")
        for i, prompt in enumerate(TEST_PROMPTS):
            print(f"  {i}: {prompt}")
        print(f"\nPlease use --prompt-index between 0 and {len(TEST_PROMPTS)-1}")
        sys.exit(1)

    # Run the test
    test_id = run_text_expansion_test(args.prompt_index)

    sys.exit(0)