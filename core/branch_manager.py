#!/usr/bin/env python3
"""
Git Branch Management for A/B Testing
Manages separate branches for test variants to isolate changes
"""

import subprocess
import logging
from pathlib import Path
from typing import Optional, List, Tuple

logger = logging.getLogger(__name__)

class BranchManager:
    """Manages Git branches for A/B test variants"""

    def __init__(self, repo_path: Optional[Path] = None):
        if repo_path is None:
            self.repo_path = Path.cwd()
        else:
            self.repo_path = Path(repo_path)

    def _run_git_command(self, *args) -> Tuple[bool, str]:
        """Run a git command and return success status and output"""
        try:
            result = subprocess.run(
                ["git"] + list(args),
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            return True, result.stdout.strip()
        except subprocess.CalledProcessError as e:
            logger.error(f"Git command failed: {' '.join(args)}\nError: {e.stderr}")
            return False, e.stderr.strip()

    def get_current_branch(self) -> str:
        """Get the current branch name"""
        success, output = self._run_git_command("branch", "--show-current")
        return output if success else "unknown"

    def create_test_branches(self, test_id: str, variants: List[str]) -> Dict[str, bool]:
        """Create branches for each test variant"""
        results = {}
        base_branch = self.get_current_branch()

        for variant in variants:
            branch_name = f"ab-test/{test_id}/variant-{variant.lower()}"

            # Check if branch exists
            success, _ = self._run_git_command("rev-parse", "--verify", branch_name)
            if success:
                logger.info(f"Branch {branch_name} already exists")
                results[variant] = True
                continue

            # Create new branch from current branch
            success, _ = self._run_git_command("checkout", "-b", branch_name, base_branch)
            if success:
                logger.info(f"Created branch {branch_name}")
                results[variant] = True

                # Return to base branch
                self._run_git_command("checkout", base_branch)
            else:
                logger.error(f"Failed to create branch {branch_name}")
                results[variant] = False

        # Create analysis branch
        analysis_branch = f"ab-test/{test_id}/analysis"
        success, _ = self._run_git_command("checkout", "-b", analysis_branch, base_branch)
        if success:
            logger.info(f"Created analysis branch {analysis_branch}")
            self._run_git_command("checkout", base_branch)

        return results

    def checkout_variant_branch(self, test_id: str, variant: str) -> bool:
        """Checkout the branch for a specific variant"""
        branch_name = f"ab-test/{test_id}/variant-{variant.lower()}"

        # Save any uncommitted changes
        self._run_git_command("stash", "push", "-m", f"Auto-stash for A/B test {test_id}")

        # Checkout variant branch
        success, _ = self._run_git_command("checkout", branch_name)
        if success:
            logger.info(f"Checked out branch {branch_name}")
        else:
            logger.error(f"Failed to checkout branch {branch_name}")

        return success

    def commit_test_changes(self, test_id: str, variant: str, task_id: int, message: Optional[str] = None):
        """Commit changes for a test execution"""
        if message is None:
            message = f"A/B test {test_id}, variant {variant}, task {task_id}"

        # Add all changes
        self._run_git_command("add", "-A")

        # Commit with test metadata
        commit_message = f"{message}\n\nA/B-Test-ID: {test_id}\nA/B-Variant: {variant}\nTask-ID: {task_id}"
        success, _ = self._run_git_command("commit", "-m", commit_message)

        if success:
            logger.info(f"Committed changes for test {test_id}, variant {variant}")
        else:
            logger.warning(f"No changes to commit for test {test_id}, variant {variant}")

        return success

    def get_variant_changes(self, test_id: str, variant: str) -> str:
        """Get all changes made in a variant branch"""
        branch_name = f"ab-test/{test_id}/variant-{variant.lower()}"
        base_branch = self.get_current_branch()

        # Get diff between variant branch and base
        success, output = self._run_git_command("diff", f"{base_branch}...{branch_name}")

        return output if success else ""

    def merge_to_analysis_branch(self, test_id: str, variant: str):
        """Merge variant changes to analysis branch for comparison"""
        analysis_branch = f"ab-test/{test_id}/analysis"
        variant_branch = f"ab-test/{test_id}/variant-{variant.lower()}"

        # Checkout analysis branch
        self._run_git_command("checkout", analysis_branch)

        # Create a subdirectory for this variant
        variant_dir = Path(self.repo_path) / f"ab-test-results/{test_id}/{variant}"
        variant_dir.mkdir(parents=True, exist_ok=True)

        # Get changes from variant branch
        changes = self.get_variant_changes(test_id, variant)

        # Save changes to a file
        changes_file = variant_dir / "changes.diff"
        changes_file.write_text(changes)

        # Commit
        self._run_git_command("add", str(changes_file))
        self._run_git_command(
            "commit", "-m",
            f"Added changes from variant {variant} for test {test_id}"
        )

        logger.info(f"Merged variant {variant} to analysis branch for test {test_id}")

    def cleanup_test_branches(self, test_id: str, keep_analysis: bool = True):
        """Clean up branches after test completion"""
        branches_to_delete = []

        # Get all branches for this test
        success, output = self._run_git_command("branch", "--list", f"ab-test/{test_id}/*")
        if success:
            branches = [line.strip().replace("* ", "") for line in output.split("\n") if line.strip()]

            for branch in branches:
                if keep_analysis and "analysis" in branch:
                    continue
                branches_to_delete.append(branch)

        # Switch to main/master before deleting branches
        self._run_git_command("checkout", "main")
        if not success:
            self._run_git_command("checkout", "master")

        # Delete branches
        for branch in branches_to_delete:
            success, _ = self._run_git_command("branch", "-D", branch)
            if success:
                logger.info(f"Deleted branch {branch}")
            else:
                logger.warning(f"Could not delete branch {branch}")

    def get_test_branches(self, test_id: Optional[str] = None) -> List[str]:
        """Get all A/B test branches, optionally filtered by test ID"""
        pattern = f"ab-test/{test_id}/*" if test_id else "ab-test/*"

        success, output = self._run_git_command("branch", "--list", pattern)
        if success:
            return [line.strip().replace("* ", "") for line in output.split("\n") if line.strip()]
        return []

    def stash_current_changes(self, message: Optional[str] = None):
        """Stash any uncommitted changes"""
        if message is None:
            message = "Auto-stash before A/B test"

        success, _ = self._run_git_command("stash", "push", "-m", message)
        return success

    def restore_stashed_changes(self):
        """Restore the most recent stashed changes"""
        success, _ = self._run_git_command("stash", "pop")
        return success

from typing import Dict

if __name__ == "__main__":
    # Example usage
    manager = BranchManager()

    # Create test branches
    test_id = "AB_20250918_120000_1234"
    variants = ["A", "B"]

    print(f"Current branch: {manager.get_current_branch()}")
    print(f"Creating branches for test {test_id}")

    results = manager.create_test_branches(test_id, variants)
    print(f"Branch creation results: {results}")

    # List test branches
    branches = manager.get_test_branches(test_id)
    print(f"Test branches: {branches}")