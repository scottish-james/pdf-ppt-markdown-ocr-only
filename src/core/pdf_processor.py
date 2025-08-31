"""
PDF document processor implementation with progress updates.
"""

import time
from pathlib import Path
from typing import List, Optional
import logging
from tqdm import tqdm

from PIL import Image

from .converter import DocumentProcessor, ConversionResult, ConversionStatus, ConversionOptions
from ..services.image_service import ImageService
from ..services.openai_service import OpenAIService
from ..utils.validators import FileValidator

logger = logging.getLogger(__name__)


class PDFProcessor(DocumentProcessor):
    """Processor for PDF documents."""

    def __init__(
            self,
            openai_service: OpenAIService,
            image_service: ImageService,
            options: ConversionOptions = None
    ):
        """
        Initialize the PDF processor.

        Args:
            openai_service: Service for OpenAI API interactions
            image_service: Service for image processing
            options: Conversion configuration options
        """
        self.openai_service = openai_service
        self.image_service = image_service
        super().__init__(options)

    def _validate_dependencies(self) -> None:
        """Validate that pdf2image and poppler are available."""
        try:
            import pdf2image
            self._pdf2image_available = True
        except ImportError:
            self._pdf2image_available = False
            logger.warning("pdf2image not available. Install with: pip install pdf2image")

        # Check for poppler
        if not self.image_service.check_poppler_installation():
            logger.warning("Poppler not found. PDF processing may fail.")

    def can_process(self, file_path: Path) -> bool:
        """Check if this processor can handle the given file."""
        if not self._pdf2image_available:
            return False

        return file_path.suffix.lower() in ['.pdf'] and file_path.exists()

    def get_supported_extensions(self) -> List[str]:
        """Get list of supported file extensions."""
        return ['pdf']

    def process(self, file_path: Path, output_dir: Path) -> ConversionResult:
        """
        Process a PDF document and convert it to markdown.

        Args:
            file_path: Path to the PDF file
            output_dir: Directory for output files

        Returns:
            ConversionResult object with conversion details
        """
        start_time = time.time()

        try:
            # Print status
            print(f"\n📄 Processing: {file_path.name}")
            print(f"   Output directory: {output_dir}")

            # Validate input file
            if not FileValidator.validate_file_exists(file_path):
                raise ValueError(f"File not found: {file_path}")

            file_size_mb = file_path.stat().st_size / (1024 * 1024)
            print(f"   File size: {file_size_mb:.2f} MB")

            if not FileValidator.validate_file_size(file_path, max_size_mb=100):
                raise ValueError(f"File too large: {file_path}")

            # Convert PDF to images
            print(f"   Converting PDF to images (DPI: {self.options.dpi})...")
            images = self._pdf_to_images(file_path)

            if not images:
                raise ValueError("No images extracted from PDF")

            print(f"   ✓ Extracted {len(images)} pages")

            # Process images with OpenAI
            print(f"   Processing with OpenAI Vision API...")
            markdown_content = self._process_images(images, file_path.name)

            # Save output
            output_path = output_dir / f"{file_path.stem}.md"
            output_path.write_text(markdown_content, encoding='utf-8')

            processing_time = time.time() - start_time

            print(f"   ✓ Conversion complete in {processing_time:.2f} seconds")
            print(f"   ✓ Output saved to: {output_path}")

            return ConversionResult(
                source_path=file_path,
                output_path=output_path,
                status=ConversionStatus.SUCCESS,
                page_count=len(images),
                processing_time=processing_time,
                metadata={
                    'file_size': file_path.stat().st_size,
                    'output_size': len(markdown_content)
                }
            )

        except Exception as e:
            print(f"   ✗ Error: {e}")
            logger.error(f"Failed to process PDF {file_path}: {e}")
            return ConversionResult(
                source_path=file_path,
                output_path=None,
                status=ConversionStatus.FAILED,
                error_message=str(e),
                processing_time=time.time() - start_time
            )

    def _pdf_to_images(self, pdf_path: Path) -> List[Image.Image]:
        """
        Convert PDF pages to images.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            List of PIL Image objects
        """
        from pdf2image import convert_from_path

        images = convert_from_path(
            str(pdf_path),
            dpi=self.options.dpi,
            fmt='PNG',
            thread_count=4,
            poppler_path=self.image_service.get_poppler_path()
        )

        # Resize images if needed
        processed_images = []
        for img in images:
            if max(img.size) > self.options.max_image_dimension:
                img = self.image_service.resize_image(
                    img,
                    max_dimension=self.options.max_image_dimension
                )
            processed_images.append(img)

        return processed_images

    def _process_images(self, images: List[Image.Image], filename: str) -> str:
        """
        Process images through OpenAI Vision API with progress bar.

        Args:
            images: List of PIL Image objects
            filename: Original filename for metadata

        Returns:
            Markdown content
        """
        markdown_sections = []

        # Add header
        markdown_sections.append(f"# {filename}\n\n")
        markdown_sections.append("*Converted from PDF using AI-powered text extraction*\n\n")

        # Process each page with progress bar
        with tqdm(total=len(images), desc="   Processing pages", unit="page") as pbar:
            for i, image in enumerate(images, 1):
                page_markdown = self.openai_service.image_to_markdown(
                    image=image,
                    page_number=i,
                    context="PDF document page"
                )

                if page_markdown:
                    markdown_sections.append(f"## Page {i}\n\n{page_markdown}")
                else:
                    markdown_sections.append(f"## Page {i}\n\n*[Page content could not be extracted]*")

                pbar.update(1)

        return "\n\n---\n\n".join(markdown_sections)