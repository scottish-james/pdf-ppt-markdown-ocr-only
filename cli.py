"""
Command-line interface for document to markdown conversion.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List, Optional
import json

from src.core.converter import BatchConverter, ConversionOptions, ConversionStatus
from src.core.pdf_processor import PDFProcessor
from src.core.powerpoint_processor import PowerPointProcessor
from src.services.openai_service import OpenAIService
from src.services.image_service import ImageService
from src.services.libreoffice_service import LibreOfficeService
from src.utils.logger import setup_logging
from src.utils.report_generator import ReportGenerator
from config.settings import Settings, ConfigurationManager


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        description='Convert documents to Markdown using AI-powered text extraction',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s document.pdf
  %(prog)s /path/to/folder --batch
  %(prog)s /path/to/folder --batch --recursive --workers 4
  %(prog)s document.pptx --output converted.md --dpi 300
  %(prog)s --check
        """
    )

    # Make input optional when --check is used
    parser.add_argument(
        'input',
        type=str,
        nargs='?',  # Make it optional
        help='Input file or directory path'
    )

    # Optional arguments
    parser.add_argument(
        '-o', '--output',
        type=str,
        help='Output file or directory path'
    )

    parser.add_argument(
        '--batch',
        action='store_true',
        help='Process entire directory'
    )

    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Process directories recursively'
    )

    parser.add_argument(
        '--types',
        nargs='+',
        default=['pdf', 'pptx', 'ppt'],
        help='File types to process (default: pdf pptx ppt)'
    )

    # Processing options
    parser.add_argument(
        '--dpi',
        type=int,
        default=200,
        help='DPI for image conversion (default: 200)'
    )

    parser.add_argument(
        '--workers',
        type=int,
        default=1,
        help='Number of parallel workers (default: 1)'
    )

    parser.add_argument(
        '--max-dimension',
        type=int,
        default=2048,
        help='Maximum image dimension for API (default: 2048)'
    )

    # Configuration
    parser.add_argument(
        '--api-key',
        type=str,
        help='OpenAI API key (overrides environment variable)'
    )

    parser.add_argument(
        '--model',
        type=str,
        default='gpt-4o',
        help='OpenAI model to use (default: gpt-4o)'
    )

    parser.add_argument(
        '--config',
        type=str,
        help='Path to configuration file'
    )

    # Output options
    parser.add_argument(
        '--json',
        action='store_true',
        help='Output results as JSON'
    )

    parser.add_argument(
        '--report',
        action='store_true',
        help='Generate detailed conversion report'
    )

    # Utility
    parser.add_argument(
        '--check',
        action='store_true',
        help='Check system dependencies'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )

    return parser


def check_dependencies() -> bool:
    """Check and report on system dependencies."""
    print("System Dependency Check\n" + "=" * 40)

    all_good = True

    # Check Python packages
    packages = {
        'openai': 'OpenAI API client',
        'pdf2image': 'PDF to image conversion',
        'PIL': 'Image processing',
        'tqdm': 'Progress bars'
    }

    print("\nPython Packages:")
    for package, description in packages.items():
        try:
            if package == 'PIL':
                import PIL
            else:
                __import__(package)
            print(f"  ✓ {package:<15} {description}")
        except ImportError:
            print(f"  ✗ {package:<15} {description}")
            all_good = False

    # Check system dependencies
    print("\nSystem Dependencies:")
    settings = Settings()

    # Check Poppler
    image_service = ImageService(settings)
    if image_service.check_poppler_installation():
        print(f"  ✓ Poppler        PDF processing")
    else:
        print(f"  ✗ Poppler        PDF processing (install poppler-utils)")
        all_good = False

    # Check LibreOffice
    libreoffice_service = LibreOfficeService(settings)
    if libreoffice_service.is_available():
        print(f"  ✓ LibreOffice    PowerPoint conversion")
    else:
        print(f"  ✗ LibreOffice    PowerPoint conversion (install libreoffice)")
        all_good = False

    # Check API configuration
    print("\nAPI Configuration:")
    if settings.openai_api_key:
        # Mask the API key for security
        masked_key = settings.openai_api_key[:7] + "..." + settings.openai_api_key[-4:]
        print(f"  ✓ OpenAI API key configured ({masked_key})")
    else:
        print(f"  ✗ OpenAI API key not found (set OPENAI_API_KEY)")
        all_good = False

    print("\n" + "=" * 40)
    if all_good:
        print("All dependencies satisfied")
    else:
        print("Some dependencies missing - see above for details")

    return all_good


def initialize_services(args: argparse.Namespace) -> tuple:
    """Initialize all required services."""
    # Load settings
    if args.config:
        settings = Settings.load(Path(args.config))
    else:
        settings = ConfigurationManager.get_settings()

    # Override settings with command-line arguments
    if args.api_key:
        settings.openai_api_key = args.api_key
    if args.model:
        settings.openai_model = args.model
    settings.dpi = args.dpi
    settings.max_image_dimension = args.max_dimension
    settings.max_workers = args.workers

    # Initialize services
    openai_service = OpenAIService(settings=settings)
    image_service = ImageService(settings=settings)
    libreoffice_service = LibreOfficeService(settings=settings)

    # Create conversion options
    options = ConversionOptions(
        dpi=settings.dpi,
        max_image_dimension=settings.max_image_dimension,
        verbose=args.verbose or args.debug
    )

    # Initialize processors
    processors = []

    # Add PDF processor
    pdf_processor = PDFProcessor(
        openai_service=openai_service,
        image_service=image_service,
        options=options
    )
    processors.append(pdf_processor)

    # Add PowerPoint processor if LibreOffice is available
    if settings.libreoffice_path:
        ppt_processor = PowerPointProcessor(
            openai_service=openai_service,
            image_service=image_service,
            libreoffice_service=libreoffice_service,
            options=options
        )
        processors.append(ppt_processor)

    # Create batch converter
    converter = BatchConverter(processors=processors, options=options)

    return converter, settings


def process_single_file(
        converter: BatchConverter,
        input_path: Path,
        output_path: Optional[Path]
) -> int:
    """Process a single file."""
    # Determine output path
    if output_path is None:
        output_path = input_path.parent
    elif output_path.suffix:
        # Output is a file
        output_dir = output_path.parent
        output_dir.mkdir(parents=True, exist_ok=True)
    else:
        # Output is a directory
        output_dir = output_path
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{input_path.stem}.md"

    # Convert the file
    result = converter.convert_file(input_path, output_path.parent)

    # Report result
    if result.status == ConversionStatus.SUCCESS:
        print(f"Success: Converted to {result.output_path}")
        return 0
    else:
        print(f"Failed: {result.error_message}", file=sys.stderr)
        return 1


def process_directory(
        converter: BatchConverter,
        input_dir: Path,
        output_dir: Optional[Path],
        args: argparse.Namespace
) -> int:
    """Process a directory of files."""
    # Set output directory
    if output_dir is None:
        output_dir = input_dir / "markdown_output"

    # Convert files
    results = converter.convert_directory(
        input_dir=input_dir,
        output_dir=output_dir,
        recursive=args.recursive,
        file_extensions=args.types
    )

    if not results:
        print("No files found to convert", file=sys.stderr)
        return 1

    # Generate report if requested
    if args.report:
        report_gen = ReportGenerator()
        report_path = output_dir / "conversion_report.md"
        report_gen.generate_markdown_report(results, report_path)
        print(f"Report saved to: {report_path}")

    # Output results
    if args.json:
        output = {
            'total': len(results),
            'successful': sum(1 for r in results if r.status == ConversionStatus.SUCCESS),
            'failed': sum(1 for r in results if r.status == ConversionStatus.FAILED),
            'results': [
                {
                    'file': str(r.source_path),
                    'status': r.status.value,
                    'output': str(r.output_path) if r.output_path else None,
                    'error': r.error_message
                }
                for r in results
            ]
        }
        print(json.dumps(output, indent=2))
    else:
        # Print summary
        successful = sum(1 for r in results if r.status == ConversionStatus.SUCCESS)
        failed = sum(1 for r in results if r.status == ConversionStatus.FAILED)

        print(f"\nConversion Summary:")
        print(f"  Total files: {len(results)}")
        print(f"  Successful:  {successful}")
        print(f"  Failed:      {failed}")
        print(f"  Output:      {output_dir}")

    return 0 if failed == 0 else 1


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    # Setup logging
    if args.debug:
        log_level = logging.DEBUG
    elif args.verbose:
        log_level = logging.INFO
    else:
        log_level = logging.WARNING

    setup_logging(level=log_level)

    # Check dependencies if requested
    if args.check:
        sys.exit(0 if check_dependencies() else 1)

    # If not checking dependencies, input is required
    if not args.input:
        parser.error("input is required unless using --check")

    try:
        # Initialize services
        converter, settings = initialize_services(args)

        # Process input
        input_path = Path(args.input)
        output_path = Path(args.output) if args.output else None

        if args.batch or input_path.is_dir():
            # Process directory
            if not input_path.is_dir():
                print(f"Error: {input_path} is not a directory", file=sys.stderr)
                sys.exit(1)

            exit_code = process_directory(converter, input_path, output_path, args)
        else:
            # Process single file
            if not input_path.is_file():
                print(f"Error: {input_path} is not a file", file=sys.stderr)
                sys.exit(1)

            exit_code = process_single_file(converter, input_path, output_path)

        sys.exit(exit_code)

    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()