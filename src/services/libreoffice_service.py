"""
LibreOffice integration service for document conversion.
"""

import logging
import subprocess
import platform
import os
import shutil
from pathlib import Path
from typing import Optional
import tempfile

logger = logging.getLogger(__name__)


class LibreOfficeService:
    """Service for LibreOffice document operations."""

    def __init__(self, settings=None):
        """Initialize the LibreOffice service."""
        self.settings = settings
        self.soffice_path = self._detect_libreoffice()

    def _detect_libreoffice(self) -> Optional[str]:
        """Detect LibreOffice installation."""
        system = platform.system()

        possible_paths = []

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
                "/snap/bin/libreoffice",
                "/usr/bin/libreoffice"
            ]

        for path in possible_paths:
            if os.path.exists(path):
                logger.debug(f"Found LibreOffice at: {path}")
                return path

        # Try using which/where
        return shutil.which("soffice")

    def is_available(self) -> bool:
        """Check if LibreOffice is available."""
        return self.soffice_path is not None

    def convert_to_pdf(self, input_path: Path, output_dir: Path) -> Optional[Path]:
        """
        Convert a document to PDF using LibreOffice.

        Args:
            input_path: Path to input document
            output_dir: Directory for output PDF

        Returns:
            Path to generated PDF or None if failed
        """
        if not self.soffice_path:
            logger.error("LibreOffice not available")
            return None

        try:
            # Ensure output directory exists
            output_dir.mkdir(parents=True, exist_ok=True)

            # Build command
            cmd = [
                self.soffice_path,
                "--headless",
                "--convert-to", "pdf",
                "--outdir", str(output_dir),
                str(input_path)
            ]

            # Run conversion
            logger.info(f"Converting {input_path.name} to PDF")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120
            )

            if result.returncode != 0:
                logger.error(f"LibreOffice conversion failed: {result.stderr}")
                return None

            # Find generated PDF
            expected_pdf = output_dir / f"{input_path.stem}.pdf"
            if expected_pdf.exists():
                return expected_pdf

            # Sometimes LibreOffice names files differently
            pdf_files = list(output_dir.glob("*.pdf"))
            if pdf_files:
                return pdf_files[0]

            logger.error("No PDF file was generated")
            return None

        except subprocess.TimeoutExpired:
            logger.error("LibreOffice conversion timed out")
            return None
        except Exception as e:
            logger.error(f"LibreOffice conversion error: {e}")
            return None