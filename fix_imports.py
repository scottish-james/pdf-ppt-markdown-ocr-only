#!/usr/bin/env python3
"""
Script to fix import issues in the project.
"""

import os
import re
from pathlib import Path


def fix_imports():
    """Fix import statements in all Python files."""

    print("Fixing import statements...")
    print("=" * 50)

    # Files that need import fixes
    fixes_needed = {
        "src/services/openai_service.py": [
            ("from ..config.settings import Settings", "from config.settings import Settings"),
            ("from ..config.prompts import PromptManager", "from config.prompts import PromptManager"),
        ],
        "src/services/image_service.py": [
            # Add any needed fixes here
        ],
        "src/services/libreoffice_service.py": [
            # Add any needed fixes here
        ],
        "src/utils/report_generator.py": [
            # This file might need fixing too if it references config
        ]
    }

    for file_path, replacements in fixes_needed.items():
        if not Path(file_path).exists():
            print(f"✗ {file_path} not found")
            continue

        if not replacements:
            continue

        print(f"Fixing {file_path}...")

        with open(file_path, 'r') as f:
            content = f.read()

        original_content = content
        for old_import, new_import in replacements:
            content = content.replace(old_import, new_import)

        if content != original_content:
            with open(file_path, 'w') as f:
                f.write(content)
            print(f"  ✓ Fixed imports in {file_path}")
        else:
            print(f"  - No changes needed in {file_path}")

    # Also check if config files reference src incorrectly
    print("\nChecking config files...")

    # Check all Python files for incorrect imports
    print("\nScanning all Python files for import issues...")

    for root, dirs, files in os.walk('.'):
        # Skip virtual environment
        if '.venv' in root or 'venv' in root:
            continue

        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)

                with open(file_path, 'r') as f:
                    content = f.read()

                # Check for problematic imports
                if 'from ..config' in content and 'src/' in file_path:
                    print(f"  ⚠️  {file_path} has '../config' import (config is at root level)")

                    # Auto-fix
                    fixed_content = content.replace('from ..config.', 'from config.')
                    with open(file_path, 'w') as f:
                        f.write(fixed_content)
                    print(f"     ✓ Fixed!")

    print("\n" + "=" * 50)
    print("Import fixes complete!")
    print("\nNow try running:")
    print("  python cli.py --check")


if __name__ == "__main__":
    fix_imports()