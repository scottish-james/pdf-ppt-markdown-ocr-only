#!/usr/bin/env python3
"""
Test conversion to see what's happening.
"""

import sys
from pathlib import Path
import time


def test_conversion(file_path):
    """Test the conversion process step by step."""

    print("Testing Document Conversion")
    print("=" * 50)

    file_path = Path(file_path)
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return

    print(f"File: {file_path}")
    print(f"Size: {file_path.stat().st_size / (1024 * 1024):.2f} MB")
    print(f"Type: {file_path.suffix}")

    print("\n" + "=" * 50)
    print("Step 1: Checking dependencies...")

    # Check LibreOffice
    from src.services.libreoffice_service import LibreOfficeService
    from config.settings import Settings

    settings = Settings()
    libreoffice = LibreOfficeService(settings)

    if libreoffice.is_available():
        print("✓ LibreOffice is available")
        print(f"  Path: {libreoffice.soffice_path}")
    else:
        print("✗ LibreOffice not found")
        return

    # Check OpenAI
    if settings.openai_api_key:
        print("✓ OpenAI API key configured")
    else:
        print("✗ OpenAI API key not found")
        return

    print("\n" + "=" * 50)
    print("Step 2: Testing LibreOffice conversion...")

    if file_path.suffix.lower() in ['.pptx', '.ppt']:
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            print(f"Converting {file_path.name} to PDF...")
            start = time.time()

            pdf_path = libreoffice.convert_to_pdf(file_path, temp_path)

            if pdf_path:
                elapsed = time.time() - start
                pdf_size = pdf_path.stat().st_size / (1024 * 1024)
                print(f"✓ PDF created: {pdf_path.name}")
                print(f"  Size: {pdf_size:.2f} MB")
                print(f"  Time: {elapsed:.2f} seconds")

                # Test PDF to images
                print("\n" + "=" * 50)
                print("Step 3: Testing PDF to images...")

                try:
                    from pdf2image import convert_from_path

                    print("Converting PDF to images...")
                    start = time.time()

                    images = convert_from_path(
                        str(pdf_path),
                        dpi=200,
                        fmt='PNG'
                    )

                    elapsed = time.time() - start
                    print(f"✓ Created {len(images)} images")
                    print(f"  Time: {elapsed:.2f} seconds")

                    # Test OpenAI
                    print("\n" + "=" * 50)
                    print("Step 4: Testing OpenAI API...")

                    from src.services.openai_service import OpenAIService

                    try:
                        openai_service = OpenAIService(settings=settings)

                        print("Testing API connection...")
                        if openai_service.validate_api_key():
                            print("✓ OpenAI API key is valid")

                            # Estimate cost
                            cost_estimate = openai_service.estimate_cost(len(images))
                            print(f"  Estimated cost: ${cost_estimate['estimated_cost']:.2f}")
                            print(f"  Pages to process: {len(images)}")

                            # Try processing one page
                            print("\nTesting with first page...")
                            start = time.time()

                            result = openai_service.image_to_markdown(
                                images[0],
                                page_number=1,
                                context="PowerPoint slide"
                            )

                            if result:
                                elapsed = time.time() - start
                                print(f"✓ Successfully processed first page")
                                print(f"  Time: {elapsed:.2f} seconds")
                                print(f"  Result length: {len(result)} characters")
                                print(f"\nFirst 200 characters of output:")
                                print(result[:200] + "...")
                            else:
                                print("✗ Failed to process page")
                        else:
                            print("✗ OpenAI API key is invalid")

                    except Exception as e:
                        print(f"✗ OpenAI error: {e}")

                except ImportError:
                    print("✗ pdf2image not installed")
                except Exception as e:
                    print(f"✗ PDF to images failed: {e}")
            else:
                print("✗ Failed to create PDF")
    else:
        print("This test is for PowerPoint files only")

    print("\n" + "=" * 50)
    print("Test complete!")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_conversion.py <file.pptx>")
        sys.exit(1)

    test_conversion(sys.argv[1])