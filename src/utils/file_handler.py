"""
File I/O operations and utilities.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import shutil


class FileHandler:
    """Utilities for file operations."""

    @staticmethod
    def read_json(file_path: Path) -> Dict[str, Any]:
        """Read JSON file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    @staticmethod
    def write_json(data: Dict[str, Any], file_path: Path) -> None:
        """Write JSON file."""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def read_text(file_path: Path) -> str:
        """Read text file."""
        return file_path.read_text(encoding='utf-8')

    @staticmethod
    def write_text(content: str, file_path: Path) -> None:
        """Write text file."""
        file_path.write_text(content, encoding='utf-8')

    @staticmethod
    def copy_file(source: Path, destination: Path) -> None:
        """Copy file to destination."""
        shutil.copy2(source, destination)

    @staticmethod
    def find_files(
            directory: Path,
            pattern: str = "*",
            recursive: bool = False
    ) -> List[Path]:
        """
        Find files matching pattern.

        Args:
            directory: Directory to search
            pattern: Glob pattern
            recursive: Whether to search recursively

        Returns:
            List of matching file paths
        """
        if recursive:
            return list(directory.rglob(pattern))
        return list(directory.glob(pattern))

    @staticmethod
    def ensure_directory(path: Path) -> Path:
        """Ensure directory exists."""
        path.mkdir(parents=True, exist_ok=True)
        return path
