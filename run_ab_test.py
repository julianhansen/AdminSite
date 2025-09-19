#!/usr/bin/env python3
"""
Simple A/B Test Runner for ClaudeQueue
Run this to test your text expansions empirically!
"""

import subprocess
import sys
import time
from pathlib import Path

def run_ab_test():
    """Run a complete A/B test cycle"""

    print("=" * 80)
    print("CLAUDEQUEUE A/B TESTING - BRANCH-BASED COMPARISON")
    print("=" * 80)
    print("\nThis will:")
    print("1. Create separate Git branches for each variant")
    print("2. Submit identical tasks with different text expansions")
    print("3. Let Claude execute each variant on its own branch")
    print("4. Compare results to find the best approach")
    print("\n" + "=" * 80)

    # Step 1: Check Git status
    print("\n[1/4] Checking Git status...")
    result = subprocess.run(["git", "status", "--short"], capture_output=True, text=True)
    if result.stdout.strip():
        print("⚠️  You have uncommitted changes:")
        print(result.stdout)
        response = input("\nCommit these changes first? (y/n): ")
        if response.lower() == 'y':
            message = input("Commit message: ")
            subprocess.run(["git", "add", "-A"])
            subprocess.run(["git", "commit", "-m", message])

    # Step 2: Run the A/B test
    print("\n[2/4] Starting A/B test...")
    print("Choose a test scenario:")
    print("0: Fix navigation menu on mobile")
    print("1: Add dark mode toggle")
    print("2: Implement user authentication")
    print("3: Debug API 404 errors")
    print("4: Create data export feature")
    print("5: Optimize database queries")

    choice = input("\nSelect test (0-5): ").strip()
    if not choice.isdigit() or int(choice) > 5:
        choice = "0"

    # Run the test
    result = subprocess.run(
        [sys.executable, "test_ab_text_expansions.py", "--prompt-index", choice],
        capture_output=True,
        text=True
    )

    print(result.stdout)
    if result.stderr:
        print("Errors:", result.stderr)

    # Extract test ID from output
    test_id = None
    for line in result.stdout.split('\n'):
        if 'Test ID:' in line:
            test_id = line.split('Test ID:')[1].strip()
            break

    if not test_id:
        print("❌ Could not find test ID in output")
        return

    print(f"\n✅ Test submitted with ID: {test_id}")

    # Step 3: Monitor progress
    print("\n[3/4] Monitoring task execution...")
    print("Check progress at: http://localhost:7600")
    print("\nBranches created:")
    print(f"  • ab-test/{test_id}/variant-a")
    print(f"  • ab-test/{test_id}/variant-b")

    print("\nWaiting for tasks to complete...")
    print("(This typically takes 2-5 minutes per variant)")

    # Step 4: Provide next steps
    print("\n[4/4] Next steps:")
    print("\n1. Wait for tasks to complete at http://localhost:7600")
    print(f"\n2. Analyze results:")
    print(f"   python analyze_ab_results.py {test_id}")
    print(f"\n3. Compare branch changes:")
    print(f"   git diff main ab-test/{test_id}/variant-a")
    print(f"   git diff main ab-test/{test_id}/variant-b")
    print(f"\n4. Merge the winner (if Variant A wins):")
    print(f"   git checkout main")
    print(f"   git merge ab-test/{test_id}/variant-a")
    print(f"\n5. Clean up test branches:")
    print(f"   git branch -D ab-test/{test_id}/variant-a")
    print(f"   git branch -D ab-test/{test_id}/variant-b")

    print("\n" + "=" * 80)
    print("A/B TEST STARTED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    try:
        run_ab_test()
    except KeyboardInterrupt:
        print("\n\nTest cancelled by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)