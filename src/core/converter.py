"""
Base converter module defining interfaces and abstract classes.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class DocumentType(Enum):
    """Supported document types."""
    POWERPOINT = "powerpoint"
    PDF = "pdf"
    UNKNOWN = "unknown"


class ConversionStatus(Enum):
    """Status of document conversion."""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ConversionResult:
    """Result of a document conversion operation."""
    source_path: Path
    output_path: Optional[Path]
    status: ConversionStatus
    page_count: int = 0
    error_message: Optional[str] = None
    processing_time: float = 0.0
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ConversionOptions:
    """Configuration options for document conversion."""
    dpi: int = 200
    max_image_dimension: int = 2048
    api_timeout: int = 30
    batch_size: int = 10
    output_format: str = "markdown"
    preserve_formatting: bool = True
    extract_images: bool = False
    verbose: bool = False


class DocumentProcessor(ABC):
    """Abstract base class for document processors."""

    def __init__(self, options: ConversionOptions = None):
        """
        Initialize the document processor.

        Args:
            options: Conversion configuration options
        """
        self.options = options or ConversionOptions()
        self._validate_dependencies()

    @abstractmethod
    def _validate_dependencies(self) -> None:
        """Validate that required dependencies are available."""
        pass

    @abstractmethod
    def can_process(self, file_path: Path) -> bool:
        """
        Check if this processor can handle the given file.

        Args:
            file_path: Path to the document

        Returns:
            True if the processor can handle this file type
        """
        pass

    @abstractmethod
    def process(self, file_path: Path, output_dir: Path) -> ConversionResult:
        """
        Process a document and convert it to the target format.

        Args:
            file_path: Path to the input document
            output_dir: Directory for output files

        Returns:
            ConversionResult object with conversion details
        """
        pass

    @abstractmethod
    def get_supported_extensions(self) -> List[str]:
        """
        Get list of supported file extensions.

        Returns:
            List of file extensions (without dots)
        """
        pass


class BatchConverter:
    """Manages batch conversion of multiple documents."""

    def __init__(self, processors: List[DocumentProcessor], options: ConversionOptions = None):
        """
        Initialize the batch converter.

        Args:
            processors: List of document processors
            options: Conversion configuration options
        """
        self.processors = processors
        self.options = options or ConversionOptions()
        self._processor_map = self._build_processor_map()

    def _build_processor_map(self) -> Dict[str, DocumentProcessor]:
        """Build a mapping of file extensions to processors."""
        mapping = {}
        for processor in self.processors:
            for ext in processor.get_supported_extensions():
                mapping[ext.lower()] = processor
        return mapping

    def get_processor_for_file(self, file_path: Path) -> Optional[DocumentProcessor]:
        """
        Get the appropriate processor for a file.

        Args:
            file_path: Path to the document

        Returns:
            Appropriate DocumentProcessor or None
        """
        extension = file_path.suffix.lower().lstrip('.')
        processor = self._processor_map.get(extension)

        if processor and processor.can_process(file_path):
            return processor

        # Fallback: try each processor
        for proc in self.processors:
            if proc.can_process(file_path):
                return proc

        return None

    def convert_file(self, file_path: Path, output_dir: Path) -> ConversionResult:
        """
        Convert a single file.

        Args:
            file_path: Path to the input document
            output_dir: Directory for output files

        Returns:
            ConversionResult object
        """
        processor = self.get_processor_for_file(file_path)

        if not processor:
            logger.warning(f"No processor available for {file_path}")
            return ConversionResult(
                source_path=file_path,
                output_path=None,
                status=ConversionStatus.SKIPPED,
                error_message="No suitable processor found"
            )

        try:
            return processor.process(file_path, output_dir)
        except Exception as e:
            logger.error(f"Failed to process {file_path}: {e}")
            return ConversionResult(
                source_path=file_path,
                output_path=None,
                status=ConversionStatus.FAILED,
                error_message=str(e)
            )

    def convert_directory(
            self,
            input_dir: Path,
            output_dir: Path,
            recursive: bool = False,
            file_extensions: Optional[List[str]] = None
    ) -> List[ConversionResult]:
        """
        Convert all eligible files in a directory.

        Args:
            input_dir: Input directory path
            output_dir: Output directory path
            recursive: Whether to process subdirectories
            file_extensions: Specific extensions to process (None for all)

        Returns:
            List of ConversionResult objects
        """
        results = []

        # Create output directory
        output_dir.mkdir(parents=True, exist_ok=True)

        # Find files to process
        pattern = "**/*" if recursive else "*"
        for file_path in input_dir.glob(pattern):
            if not file_path.is_file():
                continue

            # Check extension filter
            if file_extensions:
                ext = file_path.suffix.lower().lstrip('.')
                if ext not in file_extensions:
                    continue

            # Check if we can process this file
            if not self.get_processor_for_file(file_path):
                continue

            result = self.convert_file(file_path, output_dir)
            results.append(result)

        return results
