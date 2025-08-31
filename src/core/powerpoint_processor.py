"""
PowerPoint document processor with correct prompt usage.
"""

import time
import tempfile
from pathlib import Path
from typing import List, Optional
import logging
from tqdm import tqdm

from PIL import Image

from .converter import DocumentProcessor, ConversionResult, ConversionStatus, ConversionOptions
from ..services.openai_service import OpenAIService
from ..services.image_service import ImageService
from ..services.libreoffice_service import LibreOfficeService
from ..utils.validators import FileValidator

logger = logging.getLogger(__name__)


class PowerPointProcessor(DocumentProcessor):
    """Processor for PowerPoint documents."""

    def __init__(
            self,
            openai_service: OpenAIService,
            image_service: ImageService,
            libreoffice_service: LibreOfficeService,
            options: ConversionOptions = None
    ):
        """Initialize the PowerPoint processor."""
        self.openai_service = openai_service
        self.image_service = image_service
        self.libreoffice_service = libreoffice_service
        self.options = options or ConversionOptions()
        super().__init__(options)
        self._available = self.libreoffice_service.is_available()

    def _validate_dependencies(self) -> None:
        """Validate that LibreOffice is available."""
        if not self.libreoffice_service.is_available():
            logger.warning("LibreOffice not available. PowerPoint processing disabled.")

    def can_process(self, file_path: Path) -> bool:
        """Check if this processor can handle the given file."""
        if not self._available:
            return False

        valid_extensions = ['.pptx', '.ppt', '.odp', '.pptm', '.ppsx', '.pps']
        return (
                file_path.suffix.lower() in valid_extensions and
                file_path.exists() and
                file_path.is_file()
        )

    def get_supported_extensions(self) -> List[str]:
        """Get list of supported file extensions."""
        return ['pptx', 'ppt', 'odp', 'pptm', 'ppsx', 'pps']

    def process(self, file_path: Path, output_dir: Path) -> ConversionResult:
        """Process a PowerPoint document and convert it to markdown."""
        start_time = time.time()

        try:
            print(f"\n📊 Processing PowerPoint: {file_path.name}")
            print(f"   Output directory: {output_dir}")

            # Validate input
            if not FileValidator.validate_file_exists(file_path):
                raise ValueError(f"File not found: {file_path}")

            file_size_mb = file_path.stat().st_size / (1024 * 1024)
            print(f"   File size: {file_size_mb:.2f} MB")

            # Create output directory
            output_dir.mkdir(parents=True, exist_ok=True)

            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)

                # Convert PowerPoint to PDF
                print(f"   Converting PowerPoint to PDF...")
                pdf_path = self.libreoffice_service.convert_to_pdf(file_path, temp_path)

                if not pdf_path or not pdf_path.exists():
                    raise ValueError("Failed to convert PowerPoint to PDF")

                pdf_size_mb = pdf_path.stat().st_size / (1024 * 1024)
                print(f"   ✓ PDF created ({pdf_size_mb:.2f} MB)")

                # Convert PDF to images
                print(f"   Converting to images (DPI: {self.options.dpi})...")
                images = self._pdf_to_images(pdf_path)
                print(f"   ✓ Extracted {len(images)} slides")

                # Process with PowerPoint-specific prompts
                print(f"   Processing with OpenAI Vision API...")
                markdown_content = self._process_slides(images, file_path.name)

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
                        'original_format': 'powerpoint',
                        'slides_processed': len(images)
                    }
                )

        except Exception as e:
            print(f"   ✗ Error: {e}")
            logger.error(f"Failed to process PowerPoint {file_path}: {e}")

            return ConversionResult(
                source_path=file_path,
                output_path=None,
                status=ConversionStatus.FAILED,
                error_message=str(e),
                processing_time=time.time() - start_time
            )

    def _pdf_to_images(self, pdf_path: Path) -> List[Image.Image]:
        """Convert PDF pages to images."""
        from pdf2image import convert_from_path

        images = convert_from_path(
            str(pdf_path),
            dpi=self.options.dpi,
            fmt='PNG',
            thread_count=4,
            poppler_path=self.image_service.get_poppler_path()
        )

        # Resize if needed
        processed_images = []
        for img in images:
            if max(img.size) > self.options.max_image_dimension:
                img = self.image_service.resize_image(
                    img,
                    max_dimension=self.options.max_image_dimension
                )
            processed_images.append(img)

        return processed_images

    def _process_slides(self, images: List[Image.Image], filename: str) -> str:
        """
        Process PowerPoint slides with appropriate prompts.
        """
        markdown_sections = []

        # Add header
        markdown_sections.append(f"# {filename}\n\n")
        markdown_sections.append("*Converted from PowerPoint presentation*\n\n")

        # Process each slide with PowerPoint-specific prompt
        with tqdm(total=len(images), desc="   Processing slides", unit="slide") as pbar:
            for i, image in enumerate(images, 1):
                slide_markdown = self.openai_service.image_to_markdown(
                    image=image,
                    page_number=i,
                    context="powerpoint"  # <-- This triggers PowerPoint-specific prompt
                )

                if slide_markdown:
                    markdown_sections.append(f"<!-- Slide {i} -->\n\n{slide_markdown}")
                else:
                    markdown_sections.append(f"<!-- Slide {i} -->\n\n*[Slide content could not be extracted]*")

                pbar.update(1)

        return "\n\n---\n\n".join(markdown_sections)
