"""
Image processing and manipulation service.
"""

import logging
import platform
import os
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image

logger = logging.getLogger(__name__)


class ImageService:
    """Service for image processing operations."""

    def __init__(self, settings=None):
        """Initialize the image service."""
        self.settings = settings
        self._poppler_path = self._detect_poppler()

    def _detect_poppler(self) -> Optional[str]:
        """Detect poppler installation path."""
        system = platform.system()

        if system == "Darwin":  # macOS
            for path in ["/opt/homebrew/bin", "/usr/local/bin"]:
                if os.path.exists(os.path.join(path, "pdftoppm")):
                    return path
        elif system == "Windows":
            # Check common Windows paths
            import shutil
            if shutil.which("pdftoppm"):
                return os.path.dirname(shutil.which("pdftoppm"))

        # Linux or fallback - assume it's in PATH
        import shutil
        if shutil.which("pdftoppm"):
            return None  # In PATH, no need to specify

        return None

    def check_poppler_installation(self) -> bool:
        """Check if poppler is installed."""
        import subprocess
        try:
            result = subprocess.run(
                ["pdftoppm", "-h"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0 or "Usage" in str(result.stderr)
        except (subprocess.SubprocessError, FileNotFoundError):
            return False

    def get_poppler_path(self) -> Optional[str]:
        """Get the poppler installation path."""
        return self._poppler_path

    def resize_image(
            self,
            image: Image.Image,
            max_dimension: int = 2048
    ) -> Image.Image:
        """
        Resize image to fit within max dimension while maintaining aspect ratio.

        Args:
            image: PIL Image object
            max_dimension: Maximum width or height

        Returns:
            Resized image
        """
        if max(image.size) <= max_dimension:
            return image

        ratio = max_dimension / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)

        return image.resize(new_size, Image.Resampling.LANCZOS)

    def optimize_for_api(self, image: Image.Image) -> Image.Image:
        """
        Optimize image for API submission.

        Args:
            image: PIL Image object

        Returns:
            Optimized image
        """
        # Convert RGBA to RGB if needed
        if image.mode == 'RGBA':
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[3])
            image = background
        elif image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')

        # Resize if needed
        image = self.resize_image(image)

        return image