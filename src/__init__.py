"""
Document to Markdown Converter Package

A professional-grade document conversion tool that transforms PDF and PowerPoint
files into clean, structured Markdown using OpenAI's GPT-4 Vision API.
"""

__version__ = "1.0.0"
__author__ = "James Taylor"
__email__ = "james_j_taylor@outlook.com"

# Make key components available at package level
from .core.converter import (
    BatchConverter,
    DocumentProcessor,
    ConversionResult,
    ConversionStatus,
    ConversionOptions,
    DocumentType
)

__all__ = [
    "BatchConverter",
    "DocumentProcessor",
    "ConversionResult",
    "ConversionStatus",
    "ConversionOptions",
    "DocumentType",
    "__version__"
]