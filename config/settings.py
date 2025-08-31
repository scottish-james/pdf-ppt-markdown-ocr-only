"""
Application configuration and settings management.
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
import json
import logging

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


@dataclass
class Settings:
    """Application settings and configuration."""

    # API Configuration
    openai_api_key: Optional[str] = field(default=None)
    openai_model: str = field(default="gpt-4o")
    max_tokens_per_request: int = field(default=4000)
    temperature: float = field(default=0.1)
    api_timeout: int = field(default=30)

    # Processing Configuration
    dpi: int = field(default=200)
    max_image_dimension: int = field(default=2048)
    batch_size: int = field(default=10)
    max_file_size_mb: int = field(default=100)

    # System Dependencies
    libreoffice_path: Optional[str] = field(default=None)
    poppler_path: Optional[str] = field(default=None)

    # Output Configuration
    output_format: str = field(default="markdown")
    preserve_structure: bool = field(default=True)
    include_metadata: bool = field(default=True)

    # Logging
    log_level: str = field(default="INFO")
    log_file: Optional[str] = field(default=None)

    # Performance
    max_workers: int = field(default=1)
    enable_caching: bool = field(default=False)
    cache_dir: Optional[Path] = field(default=None)

    def __post_init__(self):
        """Post-initialization setup."""
        self._load_environment()
        self._detect_system_dependencies()
        self._validate_settings()

    def _load_environment(self):
        """Load settings from environment variables."""
        load_dotenv()

        # Override with environment variables if present
        self.openai_api_key = os.getenv("OPENAI_API_KEY", self.openai_api_key)
        self.openai_model = os.getenv("OPENAI_MODEL", self.openai_model)
        self.log_level = os.getenv("LOG_LEVEL", self.log_level)

        # Parse numeric environment variables
        if os.getenv("MAX_WORKERS"):
            self.max_workers = int(os.getenv("MAX_WORKERS"))
        if os.getenv("DPI"):
            self.dpi = int(os.getenv("DPI"))

    def _detect_system_dependencies(self):
        """Detect system dependencies like LibreOffice and Poppler."""
        # Detect LibreOffice
        if not self.libreoffice_path:
            self.libreoffice_path = self._find_libreoffice()

        # Detect Poppler
        if not self.poppler_path:
            self.poppler_path = self._find_poppler()

    def _find_libreoffice(self) -> Optional[str]:
        """Find LibreOffice installation."""
        import platform
        import shutil

        possible_paths = []
        system = platform.system()

        if system == "Darwin":  # macOS
            possible_paths = [
                "/Applications/LibreOffice.app/Contents/MacOS/soffice",
                "/opt/homebrew/bin/soffice",
                "/usr/local/bin/soffice"
            ]
        elif system == "Windows":
            possible_paths = [
                r"C:\Program Files\LibreOffice\program\soffice.exe",
                r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
            ]
        else:  # Linux
            possible_paths = [
                "/usr/bin/soffice",
                "/usr/local/bin/soffice",
                "/snap/bin/libreoffice"
            ]

        for path in possible_paths:
            if os.path.exists(path):
                return path

        # Try using which/where
        return shutil.which("soffice")

    def _find_poppler(self) -> Optional[str]:
        """Find Poppler installation."""
        import platform

        system = platform.system()

        if system == "Darwin":  # macOS
            for path in ["/opt/homebrew/bin", "/usr/local/bin"]:
                if os.path.exists(os.path.join(path, "pdftoppm")):
                    return path

        # Default: assume it's in PATH
        return None

    def _validate_settings(self):
        """Validate settings and warn about potential issues."""
        if not self.openai_api_key:
            logger.warning("OpenAI API key not configured")

        if not self.libreoffice_path:
            logger.warning("LibreOffice not found - PowerPoint conversion unavailable")

        if self.max_workers > 10:
            logger.warning(f"High worker count ({self.max_workers}) may cause API rate limits")

    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary."""
        return {
            k: str(v) if isinstance(v, Path) else v
            for k, v in self.__dict__.items()
            if not k.startswith('_')
        }

    def save(self, path: Path):
        """Save settings to JSON file."""
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path: Path) -> "Settings":
        """Load settings from JSON file."""
        with open(path, 'r') as f:
            data = json.load(f)
        return cls(**data)


class ConfigurationManager:
    """Manages application configuration."""

    _instance: Optional[Settings] = None

    @classmethod
    def get_settings(cls) -> Settings:
        """Get the singleton settings instance."""
        if cls._instance is None:
            cls._instance = Settings()
        return cls._instance

    @classmethod
    def reload(cls):
        """Reload settings from environment."""
        cls._instance = Settings()
        return cls._instance