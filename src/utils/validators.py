"""
Input validation utilities.
"""

from pathlib import Path
from typing import List, Optional


class FileValidator:
    """Utilities for file validation."""

    @staticmethod
    def validate_file_exists(file_path: Path) -> bool:
        """Check if a file exists."""
        return file_path.exists() and file_path.is_file()

    @staticmethod
    def validate_file_size(file_path: Path, max_size_mb: float = 100) -> bool:
        """
        Validate file size is within limits.

        Args:
            file_path: Path to file
            max_size_mb: Maximum size in megabytes

        Returns:
            True if file size is acceptable
        """
        if not file_path.exists():
            return False

        size_mb = file_path.stat().st_size / (1024 * 1024)
        return size_mb <= max_size_mb

    @staticmethod
    def validate_file_extension(
            file_path: Path,
            allowed_extensions: List[str]
    ) -> bool:
        """
        Validate file has an allowed extension.

        Args:
            file_path: Path to file
            allowed_extensions: List of allowed extensions (without dots)

        Returns:
            True if extension is allowed
        """
        extension = file_path.suffix.lower().lstrip('.')
        return extension in allowed_extensions

    @staticmethod
    def validate_directory(dir_path: Path, create: bool = False) -> bool:
        """
        Validate directory exists or create it.

        Args:
            dir_path: Path to directory
            create: Whether to create if missing

        Returns:
            True if directory exists or was created
        """
        if dir_path.exists():
            return dir_path.is_dir()

        if create:
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                return True
            except Exception:
                return False

        return False