#!/usr/bin/env python3
"""
Diagnostic script to check which files are missing.
"""

import os
from pathlib import Path


def check_files():
    """Check which files exist and which are missing."""

    print("DocVision File Structure Check")
    print("=" * 50)

    # Define all required files
    required_files = {
        "Root": [
            "cli.py",
            "setup.py",
            "requirements.txt",
            ".env",
            "README.md"
        ],
        "src": [
            "src/__init__.py"
        ],
        "src/core": [
            "src/core/__init__.py",
            "src/core/converter.py",
            "src/core/pdf_processor.py",
            "src/core/powerpoint_processor.py"
        ],
        "src/services": [
            "src/services/__init__.py",
            "src/services/openai_service.py",
            "src/services/image_service.py",
            "src/services/libreoffice_service.py"
        ],
        "src/utils": [
            "src/utils/__init__.py",
            "src/utils/logger.py",
            "src/utils/validators.py",
            "src/utils/file_handler.py",
            "src/utils/report_generator.py"
        ],
        "src/models": [
            "src/models/__init__.py"
        ],
        "config": [
            "config/__init__.py",
            "config/settings.py",
            "config/prompts.py"
        ]
    }

    missing_files = []
    existing_files = []

    for category, files in required_files.items():
        print(f"\n{category}:")
        for file_path in files:
            path = Path(file_path)
            if path.exists():
                print(f"  ✓ {file_path}")
                existing_files.append(file_path)
            else:
                print(f"  ✗ {file_path} - MISSING")
                missing_files.append(file_path)

    print("\n" + "=" * 50)
    print(f"Summary: {len(existing_files)}/{len(existing_files) + len(missing_files)} files present")

    if missing_files:
        print(f"\nMissing {len(missing_files)} files:")
        for f in missing_files:
            print(f"  - {f}")

        print("\nThese files need to be created.")

        # Check if it's just the .env file
        if missing_files == ['.env']:
            print("\nOnly .env is missing. Create it with:")
            print("  echo 'OPENAI_API_KEY=sk-your-key-here' > .env")
    else:
        print("\nAll required files are present!")
        print("\nNow check if your .env has the correct API key:")
        print("  cat .env")
        print("\nThen try:")
        print("  python cli.py --check")

    # Check for import issues
    print("\n" + "=" * 50)
    print("Testing imports...")

    try:
        import sys
        sys.path.insert(0, os.path.abspath('.'))

        # Test critical imports
        try:
            from src.services.openai_service import OpenAIService
            print("✓ OpenAI service imports correctly")
        except ImportError as e:
            print(f"✗ OpenAI service import failed: {e}")

        try:
            from src.core.converter import BatchConverter
            print("✓ Core converter imports correctly")
        except ImportError as e:
            print(f"✗ Core converter import failed: {e}")

        try:
            from config.settings import Settings
            print("✓ Settings import correctly")
        except ImportError as e:
            print(f"✗ Settings import failed: {e}")

    except Exception as e:
        print(f"Import test failed: {e}")

    print("\n" + "=" * 50)
    print("Diagnostic complete!")


if __name__ == "__main__":
    check_files()
