#!/usr/bin/env python3
"""
ClaudeQueue Todo Command Installation Script
Sets up the /todo command for global access
"""

import os
import sys
import shutil
from pathlib import Path

def install_todo_command():
    """Install the /todo command for global access"""

    print("🔧 Installing ClaudeQueue /todo command...")

    # Get current script directory
    tools_dir = Path(__file__).parent
    project_root = tools_dir.parent

    # Verify required files exist
    required_files = [
        tools_dir / "todo_cli.py",
        tools_dir / "todo.bat",
        tools_dir / "todo.sh"
    ]

    for file_path in required_files:
        if not file_path.exists():
            print(f"❌ Error: Required file not found: {file_path}")
            return False

    # Check if we're on Windows
    is_windows = os.name == 'nt'

    if is_windows:
        # Windows installation
        return install_windows(tools_dir)
    else:
        # Unix/Linux installation
        return install_unix(tools_dir)

def install_windows(tools_dir):
    """Install on Windows"""

    # Option 1: Add to PATH via batch file in a common location
    user_scripts_dir = Path.home() / "bin"
    user_scripts_dir.mkdir(exist_ok=True)

    # Copy batch file to user bin directory
    target_bat = user_scripts_dir / "todo.bat"

    # Create a wrapper that calls the original script
    wrapper_content = f'''@echo off
REM ClaudeQueue Todo Command - Global Wrapper
"{tools_dir}\\todo.bat" %*
'''

    try:
        with open(target_bat, 'w') as f:
            f.write(wrapper_content)

        print(f"✅ Installed to: {target_bat}")

        # Check if user bin is in PATH
        user_bin_str = str(user_scripts_dir)
        path_env = os.environ.get('PATH', '')

        if user_bin_str not in path_env:
            print(f"⚠️  Please add {user_bin_str} to your PATH environment variable")
            print("   1. Open System Properties > Environment Variables")
            print("   2. Add to PATH environment variable")
            print(f"   3. Add: {user_bin_str}")
            print("   4. Restart your command prompt")
        else:
            print("✅ Directory already in PATH")

        print("\nTo use: todo \"Task description\" workflow_type priority")
        print("Example: todo \"Fix authentication bug\" coding 1")

        return True

    except Exception as e:
        print(f"❌ Installation failed: {e}")
        return False

def install_unix(tools_dir):
    """Install on Unix/Linux"""

    # Try to install to user's local bin directory
    user_bin = Path.home() / ".local" / "bin"
    user_bin.mkdir(parents=True, exist_ok=True)

    # Copy shell script to user bin
    target_script = user_bin / "todo"

    # Create wrapper that calls the original script
    wrapper_content = f'''#!/bin/bash
# ClaudeQueue Todo Command - Global Wrapper
"{tools_dir}/todo.sh" "$@"
'''

    try:
        with open(target_script, 'w') as f:
            f.write(wrapper_content)

        # Make executable
        target_script.chmod(0o755)

        print(f"✅ Installed to: {target_script}")

        # Check if user bin is in PATH
        user_bin_str = str(user_bin)
        path_env = os.environ.get('PATH', '')

        if user_bin_str not in path_env:
            shell = os.environ.get('SHELL', '/bin/bash')

            if 'bash' in shell:
                profile_file = Path.home() / ".bashrc"
            elif 'zsh' in shell:
                profile_file = Path.home() / ".zshrc"
            else:
                profile_file = Path.home() / ".profile"

            print(f"⚠️  Please add {user_bin_str} to your PATH")
            print(f"   Add this line to {profile_file}:")
            print(f"   export PATH=\"$PATH:{user_bin_str}\"")
            print("   Then restart your terminal or run: source " + str(profile_file))
        else:
            print("✅ Directory already in PATH")

        print("\nTo use: todo \"Task description\" workflow_type priority")
        print("Example: todo \"Fix authentication bug\" coding 1")

        return True

    except Exception as e:
        print(f"❌ Installation failed: {e}")
        return False

def main():
    """Main installation function"""

    print("ClaudeQueue Todo Command Installer")
    print("==================================")

    if install_todo_command():
        print("\n🎉 Installation completed successfully!")
        print("\nYou can now use the /todo command from anywhere:")
        print("  todo \"description\" workflow_type priority")
        print("\nWorkflow types: planning, coding, both")
        print("Priority levels: 1 (high) to 5 (low)")
    else:
        print("\n❌ Installation failed. Please check the errors above.")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())